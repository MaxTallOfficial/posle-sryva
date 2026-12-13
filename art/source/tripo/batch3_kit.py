"""Пачка 3 (бункеры 2–4, приёмники карт): плоские вещи строятся заново ровными, краска берётся с сырой модели.

Src.bake — ортогональная «развёртка» куска поверхности сырой модели (луч → UV → пиксель её базовой карты),
slab — коробка с фаской с проекцией кусков атласа по сторонам. Вход всегда art/concept/tripo/<id>/<id>.glb.
"""
import bpy, bmesh, os, sys, tempfile
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from fix56_kit import start, empty, ART
from fix_kit import cbox, tex_mat, finish
from split_kit import node
from b6_kit import Atlas


class Src:
    def __init__(self, ident):
        self.id = ident
        self.root, self.body, bm, mat = start(ident)
        b = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        im = b.inputs['Base Color'].links[0].from_node.image
        w, h = im.size
        px = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(px)
        self.px = px.reshape(h, w, 4)[:, :, :3].copy()        # строка 0 — низ
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.faces.ensure_lookup_table()
        self.bm = bm
        self.uvl = bm.loops.layers.uv.active
        self.bvh = BVHTree.FromBMesh(bm)

    def bake(self, tl, tr, br, bl, d, W, Hh):
        """четырёхугольник над моделью (мир) + направление луча → Hh×W×3, строка 0 — верх"""
        tl, tr, br, bl, d = (Vector(v) for v in (tl, tr, br, bl, d))
        out = np.zeros((Hh, W, 3), np.float32)
        miss = np.zeros((Hh, W), bool)
        ph, pw = self.px.shape[:2]
        faces, uvl = self.bm.faces, self.uvl
        for j in range(Hh):
            t = (j + 0.5) / Hh
            a, b = tl.lerp(bl, t), tr.lerp(br, t)
            for i in range(W):
                hit, _, idx, _ = self.bvh.ray_cast(a.lerp(b, (i + 0.5) / W), d)
                if hit is None:
                    miss[j, i] = True
                    continue
                L = faces[idx].loops
                q = barycentric_transform(hit, L[0].vert.co, L[1].vert.co, L[2].vert.co,
                                          L[0][uvl].uv.to_3d(), L[1][uvl].uv.to_3d(), L[2][uvl].uv.to_3d())
                out[j, i] = self.px[int(q.y * ph) % ph, int(q.x * pw) % pw]
        if miss.any():
            out[miss] = np.median(out[~miss], axis=0)
        print('BAKE', self.id, (W, Hh), 'miss', int(miss.sum()))
        return out

    def clear(self):
        """убрать всё сырое, кроме корня"""
        self.bm.free()
        for o in list(bpy.data.objects):
            if o is not self.root:
                bpy.data.objects.remove(o)


def atlas_mat(ident, A, rough, metal=0.0, name=None):
    """атлас b6_kit.Atlas → новый материал с JPEG"""
    S = A.S
    im = bpy.data.images.new(f'{ident}_tex', S, S)
    px = np.ones((S, S, 4), np.float32)
    px[:, :, :3] = np.clip(A.A[::-1], 0, 1)
    im.pixels.foreach_set(px.ravel())
    path = os.path.join(tempfile.mkdtemp(), f'{ident}_tex.jpg')
    im.filepath_raw = path
    im.file_format = 'JPEG'
    im.save()
    bpy.data.images.remove(im)
    return tex_mat(name or ident, path, rough, metal)


def newbm():
    b = bmesh.new()
    b.loops.layers.uv.new('UVMap')
    return b


def slab(bm, A, lo, hi, ch, front, back=None, side=None, top=None, edge=None, frame=None):
    """коробка lo..hi с фаской: грани получают куски атласа по своей стороне (проекция по габариту frame или lo/hi)"""
    faces = list(cbox(bm, lo, hi, ch))
    bm.normal_update()
    lo, hi = frame or (lo, hi)
    W, D, Hh = (hi[i] - lo[i] for i in range(3))
    back, side = back or front, side or front
    top, edge = top or side, edge or side
    for f in faces:
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        if abs(n[a]) < 0.93:
            name = edge
            a = 2 if abs(n.z) > 0.3 else 1
        else:
            name = None
        if a == 1:
            nm = name or (front if n.y < 0 else back)
            fn = (lambda p: ((p.x - lo[0]) / W, (hi[2] - p.z) / Hh)) if n.y <= 0 else \
                 (lambda p: ((hi[0] - p.x) / W, (hi[2] - p.z) / Hh))
        elif a == 0:
            nm = name or side
            fn = lambda p: ((p.y - lo[1]) / D, (hi[2] - p.z) / Hh)
        else:
            nm = name or top
            fn = lambda p: ((p.x - lo[0]) / W, (p.y - lo[1]) / D)
        A.proj(bm, [f], nm, fn)
    return faces


def part(bm, name, mat, root, pivot=(0, 0, 0)):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    return node(bm, name, [mat], root, Vector(pivot))


def save(ident, size_check=True):
    bpy.context.view_layer.update()
    P = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
    lo = [min(p[i] for p in P) for i in range(3)]
    hi = [max(p[i] for p in P) for i in range(3)]
    print('SIZE', ident, [round(hi[i] - lo[i], 3) for i in range(3)], 'lo', [round(v, 3) for v in lo])
    finish(f'{ART}/export/{ident}.glb')
    print('EXPORTED', ident)

"""Пересборка вещей приёмки 56 из простых форм: фактура — вырезки из concept.png (четырёхугольник картинки →
прямоугольник атласа, так изометрическая грань ложится ровно). Выход — art/export/<id>.glb через done().
Подключение: from fix56_build import *"""
import bpy, bmesh, math, os, random, tempfile
import numpy as np
from mathutils import Matrix, Vector
from fix56_kit import ART, V, done, empty, node, reshade, dark_mat
from fix_kit import uvr, tex_mat, tube, cyl


def begin(ident):
    """пустая сцена с корнем <id>"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = bpy.data.objects.new(ident, None)
    bpy.context.scene.collection.objects.link(root)
    random.seed(56)
    return root


def atlas(ident, size, parts, painted=None, rough=0.75, name=None):
    """parts: {имя: ((x0, y0, x1, y1) в атласе, [TL, TR, BR, BL] в concept.png, яркость или (r, g, b))}.
    painted: {имя: (прямоугольник, fn(w, h) -> массив h×w×3)}. Возвращает (материал, прямоугольники)."""
    ci = bpy.data.images.load(f'{ART}/concept/tripo/{ident}/concept.png')
    Wc, Hc = ci.size
    cpx = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, Wc, 4)[::-1]
    AW, AH = size
    at = np.zeros((AH, AW, 4), np.float32)
    at[..., 3] = 1
    rects = {'_size': size}
    for nm, (r, q, k) in parts.items():
        x0, y0, x1, y1 = r
        s = np.linspace(0, 1, x1 - x0)[None, :, None]
        t = np.linspace(0, 1, y1 - y0)[:, None, None]
        tl, tr, br, bl = [np.array(p, np.float32) for p in q]
        p = (tl * (1 - s) + tr * s) * (1 - t) + (bl * (1 - s) + br * s) * t
        xs = np.clip(p[..., 0].round().astype(int), 0, Wc - 1)
        ys = np.clip(p[..., 1].round().astype(int), 0, Hc - 1)
        cc = cpx[ys, xs, :3] * np.array(k, np.float32)
        at[y0:y1, x0:x1, :3] = np.clip(cc, 0, 1)
        rects[nm] = r
    for nm, (r, fn) in (painted or {}).items():
        x0, y0, x1, y1 = r
        at[y0:y1, x0:x1, :3] = fn(x1 - x0, y1 - y0)
        rects[nm] = r
    out = os.path.join(tempfile.mkdtemp(), f'{name or ident}_atlas.png')
    im = bpy.data.images.new(f'{name or ident}_atlas', AW, AH)
    im.pixels[:] = at[::-1].ravel()
    im.filepath_raw = out
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(ci)
    bpy.data.images.remove(im)
    return tex_mat(f'{name or ident}', out, rough=rough), rects


def rbox(lo, hi, bev=0.0, seg=1, jitter=0.0):
    """коробка с фаской -> bmesh"""
    lo, hi = Vector(lo), Vector(hi)
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=hi - lo, verts=bm.verts)
    bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=bm.verts)
    if jitter:
        for v in bm.verts:
            v.co += Vector([random.uniform(-jitter, jitter) for _ in range(3)])
    if bev:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=seg, affect='EDGES', profile=0.5,
                        clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def new_bm():
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    return bm


def join(dst, src):
    """влить bmesh src в dst (с UV и номерами материалов)"""
    me = bpy.data.meshes.new('_t')
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)
    return dst


def uv_box(bm, rects, names, lo=None, hi=None, sub=None):
    """развёртка по главной оси нормали, в размер коробки lo..hi (по умолчанию — границы bm).
    names: {'front','back','left','right','top','bottom'} -> прямоугольник атласа (чего нет — берётся 'all').
    sub: {сторона: (s0, t0, s1, t1)} — часть прямоугольника."""
    P = [v.co for v in bm.verts]
    lo = Vector(lo) if lo is not None else Vector([min(p[i] for p in P) for i in range(3)])
    hi = Vector(hi) if hi is not None else Vector([max(p[i] for p in P) for i in range(3)])
    d = [max(hi[i] - lo[i], 1e-6) for i in range(3)]
    lay = bm.loops.layers.uv.active
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        side = (('left', 'right'), ('front', 'back'), ('bottom', 'top'))[a][n[a] > 0]
        nm = names.get(side, names.get('all'))
        s0, t0, s1, t1 = (sub or {}).get(side, (sub or {}).get('all', (0, 0, 1, 1)))
        for l in f.loops:
            x, y, z = [(l.vert.co[i] - lo[i]) / d[i] for i in range(3)]
            if side == 'front':
                s, t = x, 1 - z
            elif side == 'back':
                s, t = 1 - x, 1 - z
            elif side == 'right':
                s, t = y, 1 - z
            elif side == 'left':
                s, t = 1 - y, 1 - z
            elif side == 'top':
                s, t = (x, 1 - y) if d[0] >= d[1] else (y, x)
            else:
                s, t = (x, y) if d[0] >= d[1] else (y, x)
            if side in ('left', 'right') and d[2] < d[1] and d[0] > d[2]:
                pass
            l[lay].uv = uvr(rects, nm, s0 + s * (s1 - s0), t0 + t * (t1 - t0))
    return bm


def uv_one(bm, rects, name, s=0.5, t=0.5, faces=None):
    """все грани — в одну точку атласа (ровный цвет)"""
    lay = bm.loops.layers.uv.active
    for f in (faces or bm.faces):
        for l in f.loops:
            l[lay].uv = uvr(rects, name, s, t)


def lathe(c, profile, sides, rects, name, caps=True, vspan=(0, 1), axis='z'):
    """тело вращения: profile = [(радиус, высота)] вдоль оси axis от точки c. UV: s по окружности, t по длине."""
    bm = new_bm()
    lay = bm.loops.layers.uv.active
    c = Vector(c)
    ax = {'x': (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))),
          'y': (Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))),
          'z': (Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)))}[axis]
    a, u, w = ax
    R = [[bm.verts.new(c + a * h + (u * math.cos(2 * math.pi * k / sides) + w * math.sin(2 * math.pi * k / sides)) * r)
          for k in range(sides)] for r, h in profile]
    L = [0.0]
    for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
        L.append(L[-1] + math.hypot(r1 - r0, h1 - h0))
    v0, v1 = vspan
    for i in range(len(R) - 1):
        for k in range(sides):
            f = bm.faces.new((R[i][k], R[i][(k + 1) % sides], R[i + 1][(k + 1) % sides], R[i + 1][k]))
            for l, (ss, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                m = ss / sides * 2
                l[lay].uv = uvr(rects, name, m if m <= 1 else 2 - m, v0 + (v1 - v0) * (1 - L[ii] / L[-1]))
    if caps:
        for ring, rev, t in ((R[0], True, v1), (R[-1], False, v0)):
            f = bm.faces.new(list(reversed(ring)) if rev else ring)
            for l in f.loops:
                k = ring.index(l.vert)
                l[lay].uv = uvr(rects, name, 0.5 + 0.4 * math.cos(2 * math.pi * k / sides),
                                (v0 + v1) / 2 + 0.4 * (v1 - v0) * math.sin(2 * math.pi * k / sides))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def mesh(bm, name, mats, root, pivot=(0, 0, 0)):
    return node(bm, name, mats if isinstance(mats, list) else [mats], root, pivot)


def finish_build(ident, root, angle=40):
    reshade(angle)
    bpy.context.view_layer.update()
    P = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
    lo = [min(p[i] for p in P) for i in range(3)]
    hi = [max(p[i] for p in P) for i in range(3)]
    print('SIZE', ident, [round(hi[i] - lo[i], 3) for i in range(3)], 'z0', round(lo[2], 3))
    done(ident)

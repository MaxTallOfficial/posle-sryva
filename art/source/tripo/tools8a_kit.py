"""Общие куски для пачки 8А (tool_shovel_2, tool_shovel_2p, tool_pick_3, tool_cutter_2p, bobber_2, wpn_steel_blade):
правка пропорций плавной деформацией сетки Tripo по высоте, разбор на узлы поломки, точки, начало в grip_r.

warp(bm, keys, c): keys — [(z_старое, z_новое, sx, sy[, dx, dy])] по возрастанию z; для каждой вершины z, масштабы
  по X и Y вокруг оси c (x, y) и сдвиг берутся линейно между соседними ключами. Сетка не рвётся (одни и те же
  вершины), текстура едет вместе с гранями.
section(bm, z): середина и размеры сечения на высоте z (по рёбрам, как в finish.py).
split_z(bm, z, near): рез плоскостью z только у граней near(центр) — для отделения головы от рукояти и рукояти пополам.
nodes_out(root, parts, pts, origin, mat): части {имя: (bmesh, шарнир)} → объекты, точки → пустышки, всё сдвинуто
  так, что точка origin (обычно grip_r) — начало координат.
Подключение: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from tools8a_kit import *
"""
import bpy, bmesh, os
from mathutils import Vector
from split_kit import load, cut, take, cap, node, empty


def _lerp_keys(keys, z):
    if z <= keys[0][0]: k = keys[0]; return _pad(k, z - k[0])
    if z >= keys[-1][0]: k = keys[-1]; return _pad(k, z - k[0])
    for a, b in zip(keys, keys[1:]):
        if a[0] <= z <= b[0]:
            t = (z - a[0]) / max(b[0] - a[0], 1e-9); A, B = _pad(a, 0), _pad(b, 0)
            return [A[i] + (B[i] - A[i]) * t for i in range(5)]


def _pad(k, dz):
    k = list(k) + [0.0] * (6 - len(k))
    return [k[1] + dz, k[2], k[3], k[4], k[5]]


def warp(bm, keys, c=(0.0, 0.0), verts=None):
    c = Vector(c)
    for v in (verts if verts is not None else bm.verts):
        z1, sx, sy, dx, dy = _lerp_keys(keys, v.co.z)
        v.co = Vector((c.x + (v.co.x - c.x) * sx + dx, c.y + (v.co.y - c.y) * sy + dy, z1))


def section(bm, z, sel=lambda p: True):
    Q = []
    for e in bm.edges:
        p, q = e.verts[0].co, e.verts[1].co
        if (p.z - z) * (q.z - z) < 0:
            r = p.lerp(q, (z - p.z) / (q.z - p.z))
            if sel(r): Q.append(r)
    if not Q: return None, None
    lo = Vector([min(q[i] for q in Q) for i in range(3)]); hi = Vector([max(q[i] for q in Q) for i in range(3)])
    return (lo + hi) / 2, hi - lo


def bbox(bm, sel=lambda p: True):
    P = [v.co for v in bm.verts if sel(v.co)]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


def split_z(bm, z, near=lambda c: True):
    cut(bm, (0, 0, z), (0, 0, 1), lambda c: near(c) and abs(c.z - z) < 0.06)


def islands(bm):
    seen, out = set(), []
    for f in bm.faces:
        if f in seen: continue
        st, F = [f], []; seen.add(f)
        while st:
            x = st.pop(); F.append(x)
            for e in x.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        out.append(F)
    return out


def nodes_out(root, parts, pts, origin, mats):
    """parts: {имя: (bmesh, шарнир в мире)}; 'Body' — главная сетка (шарнир не нужен). pts: {имя: Vector}"""
    O = pts[origin].copy() if origin else Vector((0, 0, 0))
    objs = {}
    for o in list(bpy.data.objects):
        if o is not root: bpy.data.objects.remove(o)
    for name, (b, piv) in parts.items():
        bmesh.ops.translate(b, vec=-O, verts=b.verts)
        objs[name] = node(b, name, mats, root, Vector(piv) - O)
    for n, p in pts.items(): empty(n, root, p - O)
    return objs


# --- текстура ---------------------------------------------------------------------------------------------------------
def tex_image(mat):
    return next(n.image for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage' and n.image)


def tex_pixels(img):
    import numpy as np
    W, H = img.size; px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px)
    return px.reshape(H, W, 4)


def raster(bm, faces, W, H):
    """маска пикселей текстуры под UV граней faces"""
    import numpy as np
    uvl = bm.loops.layers.uv.active; m = np.zeros((H, W), bool)
    for f in faces:
        P = np.array([(l[uvl].uv.x * W, l[uvl].uv.y * H) for l in f.loops])
        for i in range(1, len(P) - 1):
            A, B, C = P[0], P[i], P[i + 1]
            x0, x1 = int(max(min(A[0], B[0], C[0]) - 1, 0)), int(min(max(A[0], B[0], C[0]) + 2, W))
            y0, y1 = int(max(min(A[1], B[1], C[1]) - 1, 0)), int(min(max(A[1], B[1], C[1]) + 2, H))
            if x1 <= x0 or y1 <= y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            d = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
            if abs(d) < 1e-9: continue
            l1 = ((B[1] - C[1]) * (gx - C[0]) + (C[0] - B[0]) * (gy - C[1])) / d
            l2 = ((C[1] - A[1]) * (gx - C[0]) + (A[0] - C[0]) * (gy - C[1])) / d
            m[y0:y1, x0:x1] |= (l1 >= -0.03) & (l2 >= -0.03) & (1 - l1 - l2 >= -0.03)
    return m


def save_tex(mat, px, path):
    """пиксели → новая картинка path (JPEG) и подмена во всех узлах-картинках материала"""
    H, W = px.shape[:2]
    ni = bpy.data.images.new(os.path.basename(path).rsplit('.', 1)[0], W, H); ni.pixels.foreach_set(px.ravel())
    ni.filepath_raw = path; ni.file_format = 'JPEG'; ni.save()
    ni2 = bpy.data.images.load(path)
    for n in mat.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeTexImage': n.image = ni2
    return ni2


def decimate_to(target):
    """упростить все сетки до target треугольников ДО выгрузки: сетка ещё сварена (швы UV — только в данных петель),
    поэтому collapse не рвёт её по швам, как decimate.py по уже выгруженному .glb"""
    ms = [o for o in bpy.data.objects if o.type == 'MESH']
    tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    total = sum(tri(o) for o in ms)
    if total <= target: return
    r = target / total * 0.995
    for o in ms:
        md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = r; md.use_collapse_triangulate = True
        with bpy.context.temp_override(object=o, active_object=o):
            bpy.ops.object.modifier_apply(modifier='dec')
    print('DECIMATE', total, '->', sum(tri(o) for o in ms))

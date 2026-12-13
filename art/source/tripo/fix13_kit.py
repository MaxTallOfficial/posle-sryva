"""Общие куски правок приёмки 13 (reports/models-2026-12-12/Приёмка-13.md), скрипты <id>_fix.py.

Вход всегда art/concept/tripo/<id>/<id>.glb (не меняется, запуск повторяем), выход — art/export/<id>.glb.
Запуск: art/source/lib/brun.sh art/source/tripo/<id>_fix.py

Сырые модели этой партии перекошены в плане (сдвиг из-за изометрии картинки): стороны стоят параллелограммом —
deskew() выравнивает по средней нормали граней. Новые детали берут фактуру вырезками из concept.png (второй материал).
"""
import bpy, bmesh, math, os, sys, tempfile
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from split_kit import load, cut, take, cap, node
from fix56_kit import raw, reshade, empty, ART
from fix56_build import atlas, new_bm, uv_box, uv_one, lathe
from fix_kit import tube, cyl, box, cbox, uvr, finish, tex_mat


def start(ident):
    """(root, bmesh всей сетки в мире, материал модели, {точка: место}); прежние объекты, кроме корня, убраны"""
    root, body, bm = load(raw(ident), ident)
    bpy.context.view_layer.update()
    mat = body.data.materials[0]
    pts = {o.name: o.matrix_world.translation.copy() for o in bpy.data.objects if o.type == 'EMPTY' and o is not root}
    for o in list(bpy.data.objects):
        if o is not root:
            bpy.data.objects.remove(o)
    bm.normal_update()
    return root, bm, mat, pts


# --- геометрия --------------------------------------------------------------------------------------------------------
def bounds(bm):
    P = [v.co for v in bm.verts]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


def pw(v, knots):
    """кусочно-линейная карта оси: knots [(было, стало)] по возрастанию; за краями — сдвиг"""
    if v <= knots[0][0]:
        return knots[0][1] + (v - knots[0][0])
    for (a, A), (b, B) in zip(knots, knots[1:]):
        if v <= b:
            return A + (B - A) * (v - a) / max(b - a, 1e-9)
    return knots[-1][1] + (v - knots[-1][0])


def warp(bm, fn):
    for v in bm.verts:
        v.co = Vector(fn(v.co.copy()))
    bm.normal_update()


def shear_of(bm, a, b, th=0.9):
    """k: плоскости, перпендикулярные оси a, наклонены как a = k·b + c"""
    bm.normal_update()
    s = A = 0.0
    for f in bm.faces:
        n = f.normal
        if abs(n[a]) > th:
            w = f.calc_area()
            s += -n[b] / n[a] * w
            A += w
    return s / A if A else 0.0


def shear_outline(bm, a, b, n=24, skip=0.12):
    """k по контуру: наклон крайних значений оси a вдоль оси b (когда внутри есть вырезы и нормали обманывают)"""
    lo, hi = bounds(bm)
    w = (hi[b] - lo[b])
    S = []
    for side in (max, min):
        P = []
        for i in range(n):
            u0 = lo[b] + w * (skip + (1 - 2 * skip) * i / n)
            u1 = u0 + w * (1 - 2 * skip) / n
            q = [v.co[a] for v in bm.verts if u0 <= v.co[b] < u1]
            if q:
                P.append(((u0 + u1) / 2, side(q)))
        # медиана наклонов всех пар — выбросы (болты, кромки) не мешают
        K = sorted((y1 - y0) / (x1 - x0) for i, (x0, y0) in enumerate(P) for x1, y1 in P[i + 1:] if x1 - x0 > w * 0.2)
        if K:
            S.append(K[len(K) // 2])
    print('OUTLINE shear', [round(k, 4) for k in S])
    return sum(S) / len(S)


def deskew(bm, a, b, k=None, th=0.9):
    k = shear_of(bm, a, b, th) if k is None else k

    def fn(co):
        co[a] -= k * co[b]
        return co
    warp(bm, fn)
    print('DESKEW', 'XYZ'[a], 'by', 'XYZ'[b], round(k, 4))
    return k


def join(dst, src, mi=None):
    """влить bmesh src в dst (с UV); mi — номер материала всех граней src"""
    if mi is not None:
        for f in src.faces:
            f.material_index = mi
    me = bpy.data.meshes.new('_t')
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)
    dst.normal_update()
    return dst


def cut_off(bm, pred, planes=(), name=''):
    """ровные резы planes [(точка, нормаль, near)], затем грани pred(центр) → новый bmesh (из bm убираются)"""
    for co, no, near in planes:
        cut(bm, co, no, near or (lambda c: True))
    part = take(bm, lambda c, f: pred(c))
    print('PART', name, 'faces', len(part.faces))
    return part


def ray_z(bm, x, y, up=False):
    t = BVHTree.FromBMesh(bm)
    hit = t.ray_cast(Vector((x, y, -100 if up else 100)), Vector((0, 0, 1 if up else -1)))
    return hit[0].z if hit[0] is not None else None


def ray(bm, o, d):
    t = BVHTree.FromBMesh(bm)
    hit = t.ray_cast(Vector(o), Vector(d).normalized())
    return hit[0]


def extrude_profile(pts, axis, a0, a1):
    """призма: профиль pts — список точек по двум другим осям (по порядку), вытянут вдоль axis от a0 до a1"""
    bm = new_bm()
    o = [i for i in range(3) if i != axis]

    def V(p, a):
        c = [0, 0, 0]
        c[axis] = a
        c[o[0]], c[o[1]] = p
        return bm.verts.new(c)
    A = [V(p, a0) for p in pts]
    B = [V(p, a1) for p in pts]
    n = len(pts)
    for i in range(n):
        bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(list(reversed(A)))
    bm.faces.new(B)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    return bm


def prism(lo, hi, ch=0.0):
    """коробка lo..hi с фаской ch — новый bmesh с UV-слоем"""
    bm = new_bm()
    if ch > 0:
        cbox(bm, lo, hi, ch)
    else:
        box(bm, lo, hi)
    bm.normal_update()
    return bm


def rod(path, r, sides=10, rfn=None):
    bm = new_bm()
    tube(bm, [Vector(p) for p in path], r, sides, True, rfn)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    return bm


def torus(center, R, r, ax_u, ax_v, n=10, m=6, stretch=1.0):
    """звено: тор в плоскости (ax_u, ax_v), вытянут вдоль ax_v в stretch раз"""
    bm = new_bm()
    c, u, v = Vector(center), Vector(ax_u).normalized(), Vector(ax_v).normalized()
    w = u.cross(v)
    rings = []
    for i in range(n):
        a = math.tau * i / n
        d = u * math.cos(a) + v * math.sin(a) * stretch
        rad = (u * math.cos(a) * stretch + v * math.sin(a)).normalized()
        p = c + d * R
        rings.append([bm.verts.new(p + (rad * math.cos(math.tau * k / m) + w * math.sin(math.tau * k / m)) * r)
                      for k in range(m)])
    for i in range(n):
        for k in range(m):
            bm.faces.new((rings[i][k], rings[(i + 1) % n][k], rings[(i + 1) % n][(k + 1) % m], rings[i][(k + 1) % m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    return bm


# --- фактура ----------------------------------------------------------------------------------------------------------
def concept(ident, parts, painted=None, cell=256, cols=4, rough=0.7):
    """атлас из вырезок concept.png. parts: {имя: (x0, y0, x1, y1) или [TL, TR, BR, BL] (+ необязательно яркость)};
    painted: {имя: fn(w, h) → h×w×3}. Возвращает (материал, прямоугольники). Карта сохраняется в JPEG."""
    names = list(parts) + list(painted or {})
    rows = (len(names) + cols - 1) // cols
    W, Hh = cell * cols, cell * max(rows, 1)
    Hh = next(p for p in (256, 512, 1024, 2048) if p >= Hh)
    place = {n: ((i % cols) * cell, (i // cols) * cell, (i % cols + 1) * cell, (i // cols + 1) * cell)
             for i, n in enumerate(names)}
    P = {}
    for n, q in parts.items():
        k = 1.0
        if isinstance(q, dict):
            q, k = q['q'], q.get('k', 1.0)
        if len(q) == 4 and not isinstance(q[0], (tuple, list)):
            x0, y0, x1, y1 = q
            q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        P[n] = (place[n], q, k)
    mat, R = atlas(ident, (W, Hh), P, painted={n: (place[n], fn) for n, fn in (painted or {}).items()},
                   rough=rough, name=f'{ident}_new')
    tex = next(x for x in mat.node_tree.nodes if x.bl_idname == 'ShaderNodeTexImage')
    im = tex.image
    path = os.path.join(tempfile.mkdtemp(), f'{ident}_new.jpg')
    im.pixels[0]                                    # прочитать до смены формата
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    sc.view_settings.view_transform = 'Standard'
    im.save_render(path, scene=sc)
    tex.image = bpy.data.images.load(path)
    bpy.data.images.remove(im)
    return mat, R


def paint(part, R, name, mi=1, sub=None):
    """развернуть все грани part в прямоугольник name (проекция по сторонам габарита) и назначить материал mi"""
    uv_box(part, R, {'all': name}, sub=sub)
    for f in part.faces:
        f.material_index = mi
    return part


# --- выгрузка ---------------------------------------------------------------------------------------------------------
def finish13(ident, root, angle=38):
    reshade(angle)
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        used = {p.material_index for p in o.data.polygons}
        if len(o.data.materials) > 1:
            keep = [o.data.materials[i] for i in sorted(used)]
            remap = {old: new for new, old in enumerate(sorted(used))}
            idx = [remap[p.material_index] for p in o.data.polygons]
            o.data.materials.clear()
            for m in keep:
                o.data.materials.append(m)
            for p, i in zip(o.data.polygons, idx):
                p.material_index = i
    P = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
    lo = [min(p[i] for p in P) for i in range(3)]
    hi = [max(p[i] for p in P) for i in range(3)]
    print('SIZE', ident, [round(hi[i] - lo[i], 3) for i in range(3)], 'lo', [round(v, 3) for v in lo])
    finish(f'{ART}/export/{ident}.glb')
    if any(o.animation_data and o.animation_data.nla_tracks for o in bpy.data.objects):
        # одноимённые дорожки разных узлов — один клип
        bpy.ops.export_scene.gltf(filepath=f'{ART}/export/{ident}.glb', export_format='GLB', export_yup=True,
                                  export_image_format='AUTO', export_animation_mode='NLA_TRACKS')
    print('EXPORTED', ident)


# --- каноничная батарея -------------------------------------------------------------------------------------------------
def canon_battery(parent, M, name='bat_lithium', size=1024):
    """bat_lithium из art/export/items_p2f.glb (та же, что везде), один объект с матрицей M (мир; начало батареи —
    середина дна, лицо с полоской заряда смотрит в -Y, габарит 0,21 × 0,12 × 0,15). Общий атлас ужимается до size."""
    before = set(bpy.data.objects)
    mats0 = set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=f'{ART}/export/items_p2f.glb')
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    top = next(o for o in new if o.name.split('.0')[0] == 'bat_lithium')
    inv = top.matrix_world.inverted()

    def under(o):
        while o.parent:
            if o.parent is top:
                return True
            o = o.parent
        return False
    parts = [o for o in new if o.type == 'MESH' and under(o)]
    bm = bmesh.new()
    mats = []
    for o in parts:
        me = o.data.copy()
        me.transform(inv @ o.matrix_world)
        idx = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            idx.append(mats.index(m))
        for p in me.polygons:
            p.material_index = idx[p.material_index]
        for i, u in enumerate(me.uv_layers):
            u.name = 'UVMap' if i == 0 else f'uv{i}'
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    bm.transform(M)
    for o in new:
        bpy.data.objects.remove(o)
    out = []
    for m in mats:
        tex = next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage' and 'albedo' in n.image.name), None)
        if tex is None:
            out.append(m)
            continue
        im = tex.image.copy()
        im.scale(size, size)
        path = os.path.join(tempfile.mkdtemp(), 'bat_lithium.jpg')
        sc = bpy.context.scene
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 90
        sc.view_settings.view_transform = 'Standard'
        im.save_render(path, scene=sc)
        bpy.data.images.remove(im)
        out.append(tex_mat('bat_lithium', path, 0.55, 0.0))
    o = node(bm, name, out, parent, M.translation)
    o.data.update()
    return o


# --- плитки и мировые UV ------------------------------------------------------------------------------------------------
def concept_px(ident):
    """concept.png как массив h×w×3 (строка 0 — верх)"""
    ci = bpy.data.images.load(f'{ART}/concept/tripo/{ident}/concept.png')
    W, Hc = ci.size
    C = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, W, 4)[::-1, :, :3].copy()
    bpy.data.images.remove(ci)
    return C


def quad(C, q, w, h):
    """вырезка четырёхугольника [TL, TR, BR, BL] → h×w×3"""
    s = np.linspace(0, 1, w)[None, :, None]
    t = np.linspace(0, 1, h)[:, None, None]
    tl, tr, br, bl = [np.array(p, np.float32) for p in q]
    p = (tl * (1 - s) + tr * s) * (1 - t) + (bl * (1 - s) + br * s) * t
    return C[p[..., 1].round().astype(int), p[..., 0].round().astype(int)]


def img_mat(name, t, rough, metal=0.0, k=1.0, contrast=1.0, size=None):
    """массив h×w×3 → материал с JPEG (повторяющаяся плитка)"""
    w, h = size or (t.shape[1], t.shape[0])
    ys = (np.linspace(0, 1, h) * (t.shape[0] - 1)).astype(int)
    xs = (np.linspace(0, 1, w) * (t.shape[1] - 1)).astype(int)
    t = t[ys][:, xs]
    m = t.mean(axis=(0, 1))
    t = np.clip((m + (t - m) * contrast) * k, 0, 1)
    im = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = t[::-1]
    im.pixels[:] = px.ravel()
    path = os.path.join(tempfile.mkdtemp(), name + '.jpg')
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    sc.view_settings.view_transform = 'Standard'
    im.save_render(path, scene=sc)
    bpy.data.images.remove(im)
    return tex_mat(name, path, rough, metal)


def mirrored(t, nx=2, ny=2):
    """бесшовная укладка вырезки: соседние копии отражены"""
    r = np.concatenate([t if i % 2 == 0 else t[:, ::-1] for i in range(nx)], axis=1)
    return np.concatenate([r if j % 2 == 0 else r[::-1] for j in range(ny)], axis=0)


def world_uv(bm, mi, scale, sv=None, off=(0.0, 0.0)):
    """проекция по главной оси нормали в мировых метрах: плитка scale × sv м; материал mi"""
    sv = sv or scale
    lay = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        u, v = [i for i in range(3) if i != a]
        for l in f.loops:
            l[lay].uv = (l.vert.co[u] / scale + off[0], l.vert.co[v] / sv + off[1])
        f.material_index = mi
    return bm


def bevel(bm, w, angle=40):
    es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle)]
    bmesh.ops.bevel(bm, geom=es, offset=w, segments=1, affect='EDGES', profile=0.5)
    bm.normal_update()
    return bm


def boolean(base, ops, bevel_w=0.0, angle=50):
    """base (bmesh, замкнутый) с операциями ops [(bmesh, 'UNION'|'DIFFERENCE')] и фаской по рёбрам → новый bmesh"""
    def obj(bm, name):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o
    o0 = obj(base, '_base')
    extra = []
    for i, (b, op) in enumerate(ops):
        o = obj(b, f'_cut{i}')
        m = o0.modifiers.new(f'm{i}', 'BOOLEAN')
        m.operation, m.object, m.solver = op, o, 'EXACT'
        extra.append(o)
    if bevel_w:
        bv = o0.modifiers.new('bevel', 'BEVEL')
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = bevel_w, 1, 'ANGLE', math.radians(angle)
    me = bpy.data.meshes.new_from_object(o0.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = new_bm()
    out.from_mesh(me)
    if not out.loops.layers.uv.active:
        out.loops.layers.uv.new('UVMap')
    for o in [o0] + extra:
        bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    out.normal_update()
    return out


def slim(o, target):
    """упростить одну сетку до target треугольников (батарея-эталон остаётся как есть, режем только свою часть)"""
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n <= target:
        return
    md = o.modifiers.new('dec', 'DECIMATE')
    md.ratio, md.use_collapse_triangulate = target / n * 0.995, True
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier='dec')

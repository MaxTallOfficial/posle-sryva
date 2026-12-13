"""Общие куски правок приёмки 56 (reports/models-2026-12-12/Приёмка-56.md), скрипты <id>_fix.py.

Вход всегда art/concept/tripo/<id>/<id>.glb (не меняется, запуск повторяем), выход — art/export/<id>.glb.
Запуск: art/source/lib/brun.sh art/source/tripo/<id>_fix.py
"""
import bpy, bmesh, math, os, subprocess, sys, tempfile
from mathutils import Matrix, Vector
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from split_kit import load, cut, take, cap, node, set_body, mirror
from split_kit import empty as _empty
from fix_kit import finish

ART = os.path.dirname(os.path.dirname(H))


def empty(name, parent, pivot):
    """пустышка-точка; одноимённая из исходной модели убирается (иначе выйдет name.001)"""
    old = bpy.data.objects.get(name)
    if old and old.type == 'EMPTY':
        bpy.data.objects.remove(old)
    return _empty(name, parent, pivot)


def raw(ident):
    p = f'{ART}/concept/tripo/{ident}/{ident}.glb'
    with open(p, 'rb') as f:
        data = f.read()
    if data.startswith(b'version https://git-lfs'):
        data = subprocess.run(['git', '-C', os.path.dirname(p), 'lfs', 'smudge'], input=data, capture_output=True, check=True).stdout
        p = os.path.join(tempfile.mkdtemp(), f'{ident}.glb')
        open(p, 'wb').write(data)
    return p


def start(ident):
    """(root, body, сваренный bmesh в мире, материал)"""
    root, body, bm = load(raw(ident), ident)
    bpy.context.view_layer.update()
    remember(body)
    return root, body, bm, body.data.materials[0]


def done(ident):
    restore_normals()
    finish(f'{ART}/export/{ident}.glb')
    print('EXPORTED', ident)


def box(lo, hi):
    """предикат: центр грани внутри коробки"""
    return lambda c: all(lo[i] <= c[i] <= hi[i] for i in range(3))


def split(bm, pred, planes=(), name=''):
    """planes — [(точка, нормаль, near(c))]: сначала ровные резы, затем грани pred(центр) → новый bmesh"""
    for co, no, near in planes:
        cut(bm, co, no, near)
    part = take(bm, lambda c, f: pred(c))
    print('PART', name, 'faces', len(part.faces))
    assert part.faces, f'пустая часть {name}'
    return part


def near_box(lo, hi, m=0.04):
    return lambda c: all(lo[i] - m <= c[i] <= hi[i] + m for i in range(3))


def bsplit(bm, lo, hi, sides, name=''):
    """часть коробкой: режем перечисленными гранями коробки (x X y Y z Z), берём всё внутри"""
    planes = []
    for s in sides:
        a = 'xyz'.index(s.lower()); co = [0, 0, 0]; no = [0, 0, 0]; no[a] = 1
        co[a] = lo[a] if s.islower() else hi[a]
        planes.append((co, no, near_box(lo, hi)))
    return split(bm, box(lo, hi), planes, name)


def bounds(b):
    P = [v.co for v in b.verts]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


def cyl_wheel(bm, x_in, yc, zc, r, name):
    """колесо с осью X: всё дальше плоскости x = x_in (по знаку x_in) внутри круга (yc, zc, r). Центр и радиус
    уточняются по внешней стороне колеса. Возвращает (bmesh, центр)."""
    s = 1 if x_in > 0 else -1
    P = [v.co for v in bm.verts if s * v.co.x > abs(x_in) and abs(v.co.y - yc) < r * 1.3 and v.co.z < zc + r * 1.25]
    xm = max(s * p.x for p in P)
    Q = [p for p in P if s * p.x > xm - 0.09]
    y0, y1 = min(p.y for p in Q), max(p.y for p in Q); z1 = max(p.z for p in Q)
    yc, r2 = (y0 + y1) / 2, max((y1 - y0) / 2, z1 / 2)
    if 0.75 * r < r2 < 1.25 * r:
        r, zc = r2, r2
    inside = lambda c: s * c.x > abs(x_in) and (c.y - yc) ** 2 + (c.z - zc) ** 2 < (r * 1.035) ** 2
    near = lambda c: (c.y - yc) ** 2 + (c.z - zc) ** 2 < (r * 1.15) ** 2 and abs(c.x - x_in) < 0.06
    W = split(bm, inside, [((x_in, 0, 0), (1, 0, 0), near)], name)
    C = Vector((s * (abs(x_in) + xm) / 2, yc, zc))
    print('WHEEL', name, 'r', round(r, 3), 'C', [round(v, 3) for v in C])
    return W, C


def contact_wheel(bm, sx, sy, ztop, name):
    """маленький ролик в вилке: место по пятну на земле. Возвращает bmesh шины (для worker_kit.new_wheel)"""
    P = [v.co for v in bm.verts if v.co.z < 0.012 and sx * v.co.x > 0.08 and sy * v.co.y > 0]
    x0, x1 = min(p.x for p in P), max(p.x for p in P); yc = sum(p.y for p in P) / len(P)
    print('CONTACT', name, 'x', round(x0, 3), round(x1, 3), 'y', round(yc, 3))
    return bsplit(bm, (x0 - 0.008, yc - 0.135, -0.02), (x1 + 0.008, yc + 0.135, ztop), 'xXZ', name)


def scale_all(sx=1.0, sy=1.0, sz=1.0):
    """масштаб всей собранной вещи: сетки и начала узлов (поворотов у узлов нет)"""
    restore_normals()
    S = Matrix.Diagonal((sx, sy, sz, 1))
    for o in bpy.data.objects:
        o.location = S @ o.location
        if o.type == 'MESH':
            o.data.transform(S)
    bpy.context.view_layer.update()


def V(x, y, z):
    return Vector((x, y, z))


def mx(p):
    return Vector((-p[0], p[1], p[2]))


def capall(parts):
    for n, b in parts.items():
        cap(b, name=n)


# --- цельные вещи без разбора: масштаб, гранёность, точки ------------------------------------------------------------
def whole(ident):
    """(root, body) без сварки вершин: сетка остаётся как в исходной"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=raw(ident))
    bpy.context.view_layer.update()
    root, body = bpy.data.objects[ident], bpy.data.objects['Body']
    body.data.transform(body.matrix_world)
    body.parent = None
    body.matrix_world = Matrix()
    body.parent = root
    return root, body


def stretch(body, sx=1.0, sy=1.0, sz=1.0):
    body.data.transform(Matrix.Diagonal((sx, sy, sz, 1)))
    body.data.update()


def faceted(body, angle=30):
    """гранёный камень: мягкое затенение только между гранями с углом меньше angle"""
    me = body.data
    if me.has_custom_normals:
        a = me.attributes.get('custom_normal')
        if a:
            me.attributes.remove(a)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle))
    bm.to_mesh(me); bm.free()


def dims(body):
    P = [v.co for v in body.data.vertices]
    lo = Vector([min(p[i] for p in P) for i in range(3)])
    hi = Vector([max(p[i] for p in P) for i in range(3)])
    return lo, hi


def top_at(body, x, y):
    """высота поверхности под точкой (x, y)"""
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromPolygons([v.co for v in body.data.vertices], [tuple(p.vertices) for p in body.data.polygons])
    hit = t.ray_cast(Vector((x, y, 100)), Vector((0, 0, -1)))
    assert hit[0] is not None, f'нет поверхности под {x}, {y}'
    return hit[0].z


def put(root, name, p):
    print('POINT', name, [round(v, 3) for v in p])
    return empty(name, root, p)


def end(ident, body):
    lo, hi = dims(body)
    print('SIZE', ident, [round(v, 3) for v in hi - lo])
    done(ident)


# --- двери, ворота, крышки -------------------------------------------------------------------------------------------
def dark_mat():
    m = bpy.data.materials.get('Inside')
    if m:
        return m
    m = bpy.data.materials.new('Inside')
    b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    b.inputs['Base Color'].default_value = (0.025, 0.018, 0.013, 1)
    b.inputs['Roughness'].default_value = 1.0
    b.inputs['Specular IOR Level'].default_value = 0.0
    return m


def extrude_close(bm, steps, mat=None, name='', min_ring=6, flat=False):
    """открытые петли после выреза: протянуть по шагам [(сжатие к центру, сдвиг)] и закрыть; mat — номер материала
    новых граней (ниша внутри проёма тёмная, толщина створки — фактурой края)"""
    from split_kit import open_loops
    uvl = bm.loops.layers.uv.active
    for ring, ok in open_loops(bm):
        if not ok or len(ring) < min_ring:
            continue
        uvs = [next(iter(v.link_loops))[uvl].uv.copy() for v in ring]
        c = sum((v.co for v in ring), Vector()) / len(ring)
        cur = ring
        for k, off in steps:
            new = [bm.verts.new(c + (v.co - c) * k + Vector(off)) for v in cur]
            if flat:            # ровное дно: все точки нового кольца на одной глубине по Y
                yb = max(v.co.y for v in cur) + off[1]
                for v in new:
                    v.co.y = yb
            n = len(cur)
            for i in range(n):
                j = (i + 1) % n
                f = bm.faces.new((cur[j], cur[i], new[i], new[j]))
                for l, u in zip(f.loops, (uvs[j], uvs[i], uvs[i], uvs[j])):
                    l[uvl].uv = u
                if mat is not None:
                    f.material_index = mat
            cur = new
            c = c + Vector(off)
    before = set(bm.faces)
    cap(bm, name=name)
    if mat is not None:
        for f in bm.faces:
            if f not in before:
                f.material_index = mat


def door_cut(bm, rect, ys, name, depth=0.14, thick=0.05):
    """створка заподлицо: rect = (x0, x1, z0, z1) на переднем фасаде (вид с -Y), ys = (y0, y1) — слой поверхности.
    В стене остаётся тёмная ниша depth, у створки толщина thick. Возвращает bmesh створки."""
    x0, x1, z0, z1 = rect
    near = lambda c: x0 - 0.12 < c.x < x1 + 0.12 and z0 - 0.12 < c.z < z1 + 0.12 and ys[0] - 0.02 < c.y < ys[1] + 0.02
    for x in (x0, x1):
        cut(bm, (x, 0, 0), (1, 0, 0), lambda c: near(c) and abs(c.x - x) < 0.3)
    for z in (z0, z1):
        if z > 0.001:
            cut(bm, (0, 0, z), (0, 0, 1), lambda c: near(c) and abs(c.z - z) < 0.3)
    part = take(bm, lambda c, f: x0 < c.x < x1 and z0 < c.z < z1 and ys[0] < c.y < ys[1])
    print('PART', name, 'faces', len(part.faces))
    assert part.faces
    extrude_close(bm, [(1.0, (0, depth, 0))], 1, name='body', flat=True)
    extrude_close(part, [(1.0, (0, thick, 0))], None, name=name, flat=True)
    return part


def leaf_cut(bm, quad, ymax, name):
    """створка по четырёхугольнику в плоскости фасада: quad = [(x, z)] по обходу, берём всё ближе ymax.
    Возвращает bmesh створки (петли не закрыты)."""
    def inside(x, z):
        s = [(b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0]) for a, b in zip(quad, quad[1:] + quad[:1])]
        return all(v > 0 for v in s) or all(v < 0 for v in s)
    lo = (min(p[0] for p in quad) - 0.15, min(p[1] for p in quad) - 0.15)
    hi = (max(p[0] for p in quad) + 0.15, max(p[1] for p in quad) + 0.15)
    near = lambda c: lo[0] < c.x < hi[0] and lo[1] < c.z < hi[1] and c.y < ymax + 0.05
    for a, b in zip(quad, quad[1:] + quad[:1]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        no = Vector((dz / L, 0, -dx / L))
        co = Vector((a[0], 0, a[1]))
        t = lambda c: ((c.x - a[0]) * dx + (c.z - a[1]) * dz) / L
        cut(bm, co, no, lambda c: near(c) and abs((c - co).dot(no)) < 0.25 and -0.2 < t(c) < L + 0.2)
    part = take(bm, lambda c, f: c.y < ymax and inside(c.x, c.z) and not (c.z < 0.16 and abs(f.normal.z) > 0.7))
    print('PART', name, 'faces', len(part.faces))
    assert part.faces
    return part


def reshade(angle=40):
    """после резов свои нормали Tripo дают полосы: убираем, острые рёбра — по углу"""
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        a = o.data.attributes.get('custom_normal')
        if a:
            o.data.attributes.remove(a)
        bm = bmesh.new(); bm.from_mesh(o.data)
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle))
        bm.to_mesh(o.data); bm.free()


# --- нормали исходной модели ------------------------------------------------------------------------------------------
# load() сваривает вершины, и свои нормали Tripo усредняются: на стенах после этого белые полосы. Перед выгрузкой
# берём нормали заново с исходной поверхности; новые грани (заплаты, ниши, новые детали) остаются со своими.
_REF = {}


def remember(body):
    from mathutils.bvhtree import BVHTree
    me, mw = body.data, body.matrix_world.copy()
    R = mw.to_3x3()
    me.calc_loop_triangles()
    P = [mw @ v.co for v in me.vertices]
    T = [tuple(t.vertices) for t in me.loop_triangles]
    CN = [(R @ Vector(n.vector)).normalized() for n in me.corner_normals]
    N = [tuple(CN[i] for i in t.loops) for t in me.loop_triangles]
    _REF['o'] = (P, T, N, BVHTree.FromPolygons(P, T))


def mirror_ref():
    """после зеркала вещи по X образец нормалей тоже зеркалим"""
    from mathutils.bvhtree import BVHTree
    P, T, N, tree = _REF['o']
    mx_ = lambda v: Vector((-v.x, v.y, v.z))
    P = [mx_(p) for p in P]
    T = [(t[0], t[2], t[1]) for t in T]
    N = [(mx_(n[0]), mx_(n[2]), mx_(n[1])) for n in N]
    _REF['o'] = (P, T, N, BVHTree.FromPolygons(P, T))


def restore_normals():
    if 'o' not in _REF:
        return
    from mathutils.interpolate import poly_3d_calc
    from mathutils.geometry import normal
    P, T, N, tree = _REF.pop('o')
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        me, mw = o.data, o.matrix_world
        R = mw.to_3x3(); Ri = R.inverted()
        out = [Vector((0, 0, 0))] * len(me.loops)
        hit = 0
        for p in me.polygons:
            n, c = (R @ p.normal).normalized(), mw @ p.center
            for li in p.loop_indices:
                v = mw @ me.vertices[me.loops[li].vertex_index].co
                loc, tn, i, d = tree.find_nearest(v.lerp(c, 0.04))
                if loc is None or d > 0.0015 or n.dot(tn) < 0.6:
                    continue
                tri = [P[k] for k in T[i]]
                fn = normal(*tri)
                w = poly_3d_calc(tri, v - fn * (v - tri[0]).dot(fn))
                m = sum((N[i][k] * w[k] for k in range(3)), Vector())
                if m.length > 0.3:
                    out[li] = Ri @ m.normalized(); hit += 1
        print('NORMALS', o.name, f'{hit}/{len(me.loops)}')
        if hit:
            me.normals_split_custom_set(out)

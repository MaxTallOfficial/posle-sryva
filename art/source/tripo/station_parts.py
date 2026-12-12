"""Подвижные части станков, которые Tripo слил в одну сетку (ревизия 2026-12-13): зовёт export_stations.py.

split(key, objs) режет копию модели art/concept/tripo/<key>/<key>.glb в памяти (исходник не меняется) и добавляет
в objs узлы с началом координат в оси вращения. NEST — кто чей ребёнок после сборки иерархии по договору.
Код игры берёт ось по габариту собственной сетки узла (game/src/stations.ts partAxis): spin — самая тонкая сторона,
rock — самая длинная. Поэтому у патрона, вала и штурвала узел — это тонкое кольцо или длинная ось, а остальное —
его дети: крутятся вместе, а габарит узла задаёт верную ось."""
import bpy, bmesh, math
from mathutils import Matrix, Vector

NEST = {
    'workbench_1': {'vise_jaw': 'vise'},
    'workbench_2': {'drill_bit': 'drill_spindle', 'drill_wheel': 'drill_lever'},
    'loom_1': {'heddle_front': 'heddles', 'heddle_back': 'heddles'},
    'stonecutter_1': {'disc': 'base'},
    'stonecutter_2': {'disc': 'bridge_head'},
    'smelter_3': {'arm_swing': 'arm_lift', 'electrodes': 'arm_swing', 'lid': 'arm_swing', 'skip_bucket': 'skip',
                  'mouth_glow': 'tap'},
    'stonecutter_3': {'head_drop': 'head_carriage', 'disc': 'head_drop'},
    'workbench_3': {'grinder_2': 'grinder'},
}


# ---------- общее ----------
def steel(name, color):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[c ** 2.2 for c in color], 1)
    b.inputs['Roughness'].default_value = 0.7
    return m


def flatten(o):
    """Вершины в координаты мира, объект — в нуле."""
    o.data.transform(o.matrix_world)
    o.matrix_world = Matrix()


def find(objs, name):
    for o in objs:
        if o.name.rsplit('.', 1)[-1] == name:
            return o
    raise KeyError(name)


def add_object(objs, name, bm=None, mats=()):
    me = None
    if bm is not None:
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for m in mats:
            me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    objs.append(o)
    return o


def point(objs, name, at):
    for o in objs:
        if o.name.rsplit('.', 1)[-1] == name:
            return o
    o = add_object(objs, name)
    o.empty_display_size = 0.1
    o.matrix_world = Matrix.Translation(Vector(at))
    return o


def origin(o, at):
    o.data.transform(Matrix.Translation(-Vector(at)))
    o.matrix_world = Matrix.Translation(Vector(at))


def bbox(o):
    p = [o.matrix_world @ v.co for v in o.data.vertices]
    return (Vector([min(v[i] for v in p) for i in range(3)]), Vector([max(v[i] for v in p) for i in range(3)]))


def strip_materials(o):
    """Только используемые материалы: узел из одной сетки, иначе игра не найдёт его ось."""
    used = sorted({p.material_index for p in o.data.polygons})
    mats = [o.data.materials[i] for i in used]
    idx = [used.index(p.material_index) for p in o.data.polygons]
    o.data.materials.clear()
    for m in mats:
        o.data.materials.append(m)
    for p, i in zip(o.data.polygons, idx):
        p.material_index = i


def inbox(p, b):
    return b[0] <= p.x <= b[1] and b[2] <= p.y <= b[3] and b[4] <= p.z <= b[5]


def by_center(b):
    return lambda f: inbox(f.calc_center_median(), b)


def by_verts(b):
    return lambda f: all(inbox(v.co, b) for v in f.verts)


def islands(o, b, faces=None):
    """Номера граней связных кусков, целиком лежащих в рамке b (faces — только куски с таким числом граней)."""
    key = {v.index: tuple(round(c, 4) for c in v.co) for v in o.data.vertices}
    top = {}

    def root(a):
        while top.setdefault(a, a) != a:
            top[a] = top[top[a]]
            a = top[a]
        return a

    for p in o.data.polygons:
        first = root(key[p.vertices[0]])
        for i in p.vertices[1:]:
            top[root(key[i])] = first
    groups = {}
    for p in o.data.polygons:
        groups.setdefault(root(key[p.vertices[0]]), []).append(p)
    out = set()
    for g in groups.values():
        if all(inbox(o.data.vertices[i].co, b) for p in g for i in p.vertices) and (faces is None or len(g) in faces):
            out |= {p.index for p in g}
    return out


def bisect(o, axis, at, b):
    """Разрез плоскостью только по граням, задевающим рамку b."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    faces = [f for f in bm.faces if any(inbox(v.co, b) for v in f.verts) or inbox(f.calc_center_median(), b)]
    geom = list({v for f in faces for v in f.verts} | {e for f in faces for e in f.edges}) + faces
    no = [0, 0, 0]
    co = [0, 0, 0]
    no[axis], co[axis] = 1, at
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    bm.to_mesh(o.data)
    bm.free()


def take(objs, o, name, pick):
    """Грани pick (функция от BMFace или набор номеров) уходят из o в новый объект name."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    chosen = {f.index for f in bm.faces if (f.index in pick if isinstance(pick, set) else pick(f))}
    bm.free()
    if not chosen:
        raise RuntimeError(f'нечего отделять: {name}')
    new = o.copy()
    new.data = o.data.copy()
    new.name = name
    bpy.context.scene.collection.objects.link(new)
    for obj, drop in ((new, lambda i: i not in chosen), (o, lambda i: i in chosen)):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if drop(f.index)], context='FACES')
        bm.to_mesh(obj.data)
        bm.free()
    strip_materials(new)
    objs.append(new)
    return new


def cap(o, axis, at, b, shade=None):
    """Крышка по открытым краям разреза в плоскости axis=at (рамка b). shade — материал; иначе цвет соседней грани."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    rim = [v for e in bm.edges if len(e.link_faces) == 1 for v in e.verts
           if all(abs(w.co[axis] - at) < 2e-4 for w in e.verts) and inbox(v.co, b)]
    if rim:
        bmesh.ops.remove_doubles(bm, verts=list(set(rim)), dist=3e-4)
    edges = [e for e in bm.edges if len(e.link_faces) == 1
             and all(abs(v.co[axis] - at) < 2e-4 and inbox(v.co, b) for v in e.verts)]
    if not edges:
        bm.free()
        return
    uv = bm.loops.layers.uv.active
    near = {v: (e.link_faces[0].material_index, e.link_loops[0][uv].uv.copy() if uv else None)
            for e in edges for v in e.verts}
    res = bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=True, use_dissolve=False)
    faces = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
    slot = None
    if shade:
        o.data.materials.append(shade)
        slot = len(o.data.materials) - 1
    for f in faces:
        mat, at_uv = next((near[v] for v in f.verts if v in near), (0, None))
        f.material_index = slot if slot is not None else mat
        if uv and at_uv is not None:
            for loop in f.loops:
                loop[uv].uv = at_uv
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()


def cylinder(objs, name, center, radius, depth, axis, material, sides=24, hole=0.0, teeth=0.0):
    """Диск, кольцо (hole > 0) или храповик (teeth > 0) с осью axis; начало координат в центре."""
    bm = bmesh.new()
    u, v = [(1, 2), (2, 0), (0, 1)][axis]

    def vert(r, a, h):
        p = [0.0, 0.0, 0.0]
        p[u], p[v], p[axis] = r * math.cos(a), r * math.sin(a), h
        return bm.verts.new(p)

    n = sides
    outer = [[vert(radius + (teeth if i % 2 == 0 else 0), 2 * math.pi * (i + (0.35 if teeth and i % 2 else 0)) / n, h)
              for i in range(n)] for h in (-depth / 2, depth / 2)]
    if hole:
        inner = [[vert(hole, 2 * math.pi * i / n, h) for i in range(n)] for h in (-depth / 2, depth / 2)]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((outer[0][i], outer[0][j], outer[1][j], outer[1][i]))
        if hole:
            bm.faces.new((inner[0][j], inner[0][i], inner[1][i], inner[1][j]))
            bm.faces.new((outer[0][j], outer[0][i], inner[0][i], inner[0][j]))
            bm.faces.new((outer[1][i], outer[1][j], inner[1][j], inner[1][i]))
    if not hole:
        bm.faces.new(list(reversed(outer[0])))
        bm.faces.new(outer[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = add_object(objs, name, bm, [material])
    o.matrix_world = Matrix.Translation(Vector(center))
    return o


def join(objs, parts, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.context.view_layer.update()
    for o in parts[1:]:
        objs.remove(o)
    bpy.ops.object.join()
    parts[0].name = name
    return parts[0]


# ---------- станки ----------
def workbench_1(objs, body):
    point(objs, 'ready', (-0.3, -1.05, 2.15))


def workbench_2(objs, body):
    flatten(body)
    # сверлилка: патрон со сверлом, ось штурвала и сам штурвал — отдельные куски сетки
    bit = take(objs, body, 'drill_bit', islands(body, (0.62, 0.8, -0.05, 0.15, 1.63, 1.97)))
    lo, hi = bbox(bit)
    axis = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 1.83)
    cylinder(objs, 'drill_spindle', axis, 0.068, 0.034, 2, steel('wb2_collar', (0.33, 0.31, 0.29)), 16, hole=0.04)
    origin(bit, axis)
    wheel = take(objs, body, 'drill_wheel', islands(body, (0.95, 1.14, -0.06, 0.33, 1.88, 2.26)))
    lo, hi = bbox(wheel)
    hub = (0.9, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2)
    shaft = take(objs, body, 'drill_lever', islands(body, (0.76, 1.02, 0.05, 0.22, 1.98, 2.16), {50}))
    origin(shaft, hub)
    origin(wheel, hub)
    # винт тисков: Т-рукоять с шарами на правом краю столешницы, крутится вокруг оси винта (вдоль X)
    vise = take(objs, body, 'vise', islands(body, (1.385, 1.52, -0.87, -0.735, 1.0, 1.45)))
    origin(vise, (1.43, -0.79, 1.37))
    bulb = take(objs, body, 'lamp', islands(body, (-0.1, 0.05, 0.13, 0.27, 2.55, 2.81)))
    origin(bulb, (-0.03, 0.2, 2.8))


def forge(objs, body):
    flatten(body)
    zone = (-2.05, -0.74, -0.65, 0.98, 0.5, 1.82)
    bisect(body, 2, 0.93, zone)
    main = by_center((-2.02, -0.76, -0.62, 0.96, 0.93, 1.8))
    folds = by_center((-1.92, -1.2, 0.96, 1.2, 0.93, 1.75))  # задние складки перед дощатой стенкой
    bellows = take(objs, body, 'bellows', lambda f: main(f) or (folds(f) and f.calc_area() < 0.03
                                                               and max(v.co.z for v in f.verts) < 1.76))
    cap(bellows, 2, 0.93, zone)
    cap(body, 2, 0.93, zone)
    strip_materials(bellows)
    origin(bellows, (-1.38, 0.36, 0.93))
    point(objs, 'anvil', (0.41, -0.8, 1.03))
    point(objs, 'forge_glow', (-0.62, 0.05, 1.25))


def kitchen(objs, body):
    flatten(body)
    pot = (-0.8, 0.46, -0.64, 0.52, 1.7, 2.12)
    bisect(body, 2, 1.815, pot)
    lid = take(objs, body, 'pot_lid', by_center((-0.8, 0.46, -0.64, 0.52, 1.815, 2.12)))
    dark = steel('kitchen_pot_inside', (0.09, 0.085, 0.08))
    cap(body, 2, 1.815, pot, dark)
    cap(lid, 2, 1.815, pot, dark)
    strip_materials(lid) if len({p.material_index for p in lid.data.polygons}) == 1 else None
    origin(lid, (-0.17, -0.06, 1.815))
    # половник висит на крюке перед кладкой (кладка y ≈ −0,65): отрезается перед стеной, крюк остаётся
    zone = (-0.24, 0.14, -0.95, -0.645, 0.38, 1.2)
    bisect(body, 1, -0.663, zone)
    bisect(body, 2, 1.19, zone)
    ladle = take(objs, body, 'ladle', by_center((-0.24, 0.14, -0.95, -0.663, 0.38, 1.19)))
    cap(ladle, 1, -0.663, (-0.25, 0.15, -0.68, -0.65, 0.37, 1.21))
    bm = bmesh.new()
    bm.from_mesh(body.data)
    stump = [f for f in bm.faces if inbox(f.calc_center_median(), (-0.22, 0.12, -0.664, -0.645, 0.39, 0.75))
             and abs(f.normal.y) < 0.8]
    # тонкое кольцо — остаток чаши на кладке
    stump += [f for f in bm.faces if f not in stump and f.calc_area() < 0.0025
              and inbox(f.calc_center_median(), (-0.15, 0.05, -0.672, -0.648, 0.49, 0.67))]
    bmesh.ops.delete(bm, geom=stump, context='FACES')
    bm.to_mesh(body.data)
    bm.free()
    origin(ladle, (-0.05, -0.72, 1.17))


def loom_1(objs, body):
    flatten(body)
    # батан: брус, бердо, два ремня и тяга — целые куски; качается на ремнях вокруг их верха
    sley = islands(body, (-0.82, 0.66, -0.45, -0.24, 0.9, 1.22))
    sley |= islands(body, (-0.6, 0.42, -0.44, -0.05, 1.1, 1.75), {44, 16})
    sley |= islands(body, (0.6, 0.94, -0.37, -0.12, 1.1, 1.17), {48})
    batan = take(objs, body, 'batan', sley)
    origin(batan, (-0.07, -0.09, 1.72))
    # челнок слит с тканью: берём всё над ней, а под ним стелим полосу той же ткани (полосы идут вдоль Y,
    # поэтому кусок за челноком, растянутый по Y, повторяет рисунок без искажений)
    cloth_z = lambda y: 0.887 + (y + 0.76) * 0.055
    X0, X1, Y0, Y1 = -0.40, 0.28, -0.935, -0.545  # прямоугольник ткани под челноком
    zone = (X0 - 0.06, X1 + 0.06, Y0 - 0.02, -0.48, 0.84, 0.94)
    for axis, at in ((0, X0), (0, X1), (1, Y0), (1, Y1), (1, -0.495)):
        bisect(body, axis, at, zone)
    patch = body.copy()
    patch.data = body.data.copy()
    bpy.context.scene.collection.objects.link(patch)
    bm = bmesh.new()
    bm.from_mesh(patch.data)
    bm.normal_update()
    strip = by_center((X0, X1, Y1, -0.495, 0.86, 0.94))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not (strip(f) and abs(f.normal.z) > 0.9)], context='FACES')
    for v in bm.verts:
        rel = v.co.z - cloth_z(v.co.y)  # ткань двухслойная: слои держим на своей высоте
        v.co.y = Y0 + (v.co.y - Y1) / (-0.495 - Y1) * (Y1 - Y0)
        v.co.z = cloth_z(v.co.y) + rel
    bm.to_mesh(patch.data)
    bm.free()

    def boat_face(f):
        return (all(((v.co.x + 0.068) / 0.29) ** 2 + ((v.co.y + 0.762) / 0.158) ** 2 < 1 and v.co.z < 1.05 for v in f.verts)
                and max(v.co.z - cloth_z(v.co.y) for v in f.verts) > 0.013)

    boat = take(objs, body, 'shuttle', boat_face)
    bm = bmesh.new()
    bm.from_mesh(body.data)  # остатки ткани и дно челнока под новой полосой
    under = by_center((X0, X1, Y0, Y1, 0.84, 0.94))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if under(f)], context='FACES')
    bm.to_mesh(body.data)
    bm.free()
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    patch.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    lo, hi = bbox(boat)
    origin(boat, (lo + hi) / 2)
    point(objs, 'heddles', (-0.085, 0.0, 1.17))
    # храповик товарного вала на правом торце: крутится вместе с валом
    dark = steel('loom_ratchet', (0.27, 0.25, 0.24))
    brass = steel('loom_ratchet_hub', (0.55, 0.42, 0.2))
    at = (0.83, -0.97, 0.775)
    wheel = cylinder(objs, 'cloth_roller', at, 0.11, 0.035, 0, dark, 24, teeth=0.03)
    hubs = cylinder(objs, 'hub', (at[0] + 0.03, at[1], at[2]), 0.035, 0.03, 0, brass, 10)
    spoke = []
    for i in range(3):
        a = math.pi * i / 3
        bar = cylinder(objs, f'spoke{i}', (at[0] + 0.022, at[1], at[2]), 0.018, 0.014, 0, brass, 6)
        bar.data.transform(Matrix.Rotation(a, 4, 'X') @ Matrix.Diagonal((1, 5.6, 1, 1)))
        spoke.append(bar)
    join(objs, [wheel, hubs] + spoke, 'cloth_roller')
    strip_materials(wheel)


def stonecutter_1(objs, body):
    flatten(body)
    cx, cz = -0.483, 1.125  # ось круга

    def disc(f):
        for v in f.verts:
            r = math.hypot(v.co.x - cx, v.co.z - cz)
            y0, y1 = (-0.56, -0.27) if r < 0.2 else (-0.475, -0.325)
            if r > 0.645 or not y0 <= v.co.y <= y1:
                return False
        return True

    wheel = take(objs, body, 'disc', disc)
    # низ круга под столом остался в корпусе — убираем
    bm = bmesh.new()
    bm.from_mesh(body.data)
    low = by_verts((-1.14, 0.17, -0.482, -0.34, 0.40, 0.905))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if low(f)
                               and math.hypot(f.calc_center_median().x - cx, f.calc_center_median().z - cz) < 0.70],
                     context='FACES')
    bm.to_mesh(body.data)
    bm.free()
    # в половине, что была в прорези, стенки стола слиты с камнем: круг собирается из чистой верхней половины,
    # повёрнутой на 180° вокруг своей оси
    bm = bmesh.new()
    bm.from_mesh(wheel.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cz),
                           plane_no=(0, 0, 1), clear_inner=True)
    half = bm.verts[:] + bm.edges[:] + bm.faces[:]
    copy = bmesh.ops.duplicate(bm, geom=half)['geom']
    bmesh.ops.rotate(bm, cent=(cx, 0, cz), matrix=Matrix.Rotation(math.pi, 3, 'Y'),
                     verts=[g for g in copy if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
    bm.to_mesh(wheel.data)
    bm.free()
    origin(wheel, (cx, -0.40, cz))


def stonecutter_2(objs, body):
    flatten(body)
    cx, cz = -0.236, 1.37  # общая ось кругов
    planes = ((-0.77, -0.60), (-0.44, -0.34), (0.095, 0.235))

    def disc(f):
        return all(math.hypot(v.co.x - cx, v.co.z - cz) <= 0.485 and v.co.z >= 0.86
                   and any(y0 <= v.co.y <= y1 for y0, y1 in planes) for v in f.verts)

    wheels = take(objs, body, 'disc', disc)
    # голова: кожух, моторы и тележка — всё над столом и под балкой
    head = take(objs, body, 'bridge_head', by_verts((-0.86, 0.46, -0.86, 0.37, 0.95, 2.27)))
    # обрывки головы, оставшиеся висеть в корпусе
    left = islands(body, (-1.0, 0.6, -0.9, 0.50, 0.96, 2.36))
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.faces.ensure_lookup_table()
    under = by_center((-0.66, 0.20, -0.82, -0.36, 1.98, 2.232))  # торец мотора, сваренный с балкой
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in left or under(f)], context='FACES')
    bm.to_mesh(body.data)
    bm.free()
    print('SCRAPS', len(left))
    # верх кругов скрыт кожухом и слит с ним: круги собираются из чистой нижней половины, повёрнутой на 180°
    bm = bmesh.new()
    bm.from_mesh(wheels.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cz),
                           plane_no=(0, 0, 1), clear_outer=True)
    copy = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])['geom']
    bmesh.ops.rotate(bm, cent=(cx, 0, cz), matrix=Matrix.Rotation(math.pi, 3, 'Y'),
                     verts=[g for g in copy if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
    bm.to_mesh(wheels.data)
    bm.free()
    origin(wheels, (cx, -0.12, cz))
    origin(head, (cx, -0.12, 2.22))


def toolbox_old(objs, body):
    """Съёмный лоток: его у Tripo нет. Металл — кусок передней стенки ящика."""
    flatten(body)
    uv = body.data.uv_layers.active.data
    wall = max((p for p in body.data.polygons if p.normal.y < -0.9), key=lambda p: p.area)
    pts = [uv[i].uv.copy() for i in wall.loop_indices]
    mid = sum(pts, Vector((0, 0))) / len(pts)
    rad = min(abs((b - a).cross(mid - a)) / (b - a).length for a, b in zip(pts, pts[1:] + pts[:1])) * 0.9
    X, Y0, Y1, Z, H, T = 0.430, -0.152, 0.145, 0.205, 0.062, 0.012  # под кромкой корпуса (z 0,278)
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new(body.data.uv_layers.active.name)

    def box(x0, x1, y0, y1, z0, z1):
        vs = bmesh.ops.create_cube(bm, size=1)['verts']
        for v in vs:
            v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
        for f in {f for v in vs for f in v.link_faces}:
            f.normal_update()
            a, b = [i for i in range(3) if i != max(range(3), key=lambda k: abs(f.normal[k]))]
            lo = [min(v.co[k] for v in f.verts) for k in (a, b)]
            size = [max(v.co[k] for v in f.verts) - lo[n] for n, k in enumerate((a, b))]
            for loop in f.loops:
                st = [(loop.vert.co[k] - lo[n]) / max(size[n], 1e-6) - 0.5 for n, k in enumerate((a, b))]
                loop[layer].uv = mid + Vector(st) * rad * 1.4

    box(-X, X, Y0, Y1, Z, Z + T)                                  # дно
    for y0, y1 in ((Y0, Y0 + T), (Y1 - T, Y1)):
        box(-X, X, y0, y1, Z, Z + H)                               # длинные стенки
    for x0, x1 in ((-X, -X + T), (-0.15, -0.15 + T), (0.15 - T, 0.15), (X - T, X)):
        box(x0, x1, Y0, Y1, Z, Z + H - (0 if abs(x0) > 0.3 else 0.02))  # торцы и перегородки
    for x in (-X + T, X - 2 * T):
        box(x, x + T, -0.02, 0.01, Z + H, Z + H + 0.022)           # стойки ручки
    box(-X + T, X - T, -0.02, 0.01, Z + H + 0.014, Z + H + 0.034)  # ручка
    tray = add_object(objs, 'tray', bm, [body.data.materials[0]])
    origin(tray, (0, 0, 0.237))


def yard_pole(objs, body):
    """Дверца щитка — накладка на лицевой стороне коробки (yard_pole_box.py), петли справа. За ней — начинка."""
    flatten(body)
    face = by_verts((0.06, 0.59, -0.81, -0.768, 0.84, 1.67))
    door = take(objs, body, 'door', face)
    dark = steel('yp_inside', (0.12, 0.11, 0.1))
    steelm = steel('yp_fuse', (0.55, 0.53, 0.48))
    red = steel('yp_switch', (0.55, 0.16, 0.1))
    bm = bmesh.new()
    bm.from_mesh(door.data)  # тыльная сторона дверцы
    door.data.materials.append(dark)
    vs = [bm.verts.new((x, -0.793, z)) for x, z in ((0.07, 0.85), (0.07, 1.66), (0.58, 1.66), (0.58, 0.85))]
    back = bm.faces.new(vs)
    back.material_index = len(door.data.materials) - 1
    bm.to_mesh(door.data)
    bm.free()
    origin(door, (0.58, -0.785, 1.255))

    def block(x0, x1, z0, z1, depth, mat):
        bm = bmesh.new()
        bm.from_mesh(body.data)
        if mat.name not in [m.name for m in body.data.materials]:
            body.data.materials.append(mat)
        cube = bmesh.ops.create_cube(bm, size=1)['verts']
        y1 = -0.779  # лицо коробки y = −0,780
        for v in cube:
            v.co = Vector((x0 if v.co.x < 0 else x1, y1 - depth if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
        for f in {f for v in cube for f in v.link_faces}:
            f.material_index = [m.name for m in body.data.materials].index(mat.name)
        bm.to_mesh(body.data)
        bm.free()

    block(0.09, 0.56, 0.87, 1.64, 0.004, dark)
    for x in (0.14, 0.27, 0.40):
        block(x, x + 0.09, 1.36, 1.54, 0.009, steelm)
    block(0.22, 0.43, 1.00, 1.18, 0.009, steelm)
    block(0.30, 0.35, 1.07, 1.20, 0.012, red)


def uv_near(o, at):
    """UV грани o, ближайшей к точке at: пятно фактуры модели для деталей, построенных заново."""
    f = min(o.data.polygons, key=lambda f: (f.center - Vector(at)).length)
    uv = o.data.uv_layers.active.data
    return sum((uv[i].uv for i in f.loop_indices), Vector((0, 0))) / f.loop_total


def paint_from(o, like, at, spread=0.004):
    """Деталь o берёт материал модели like и пятно атласа у точки at (своих карт нет)."""
    mid = uv_near(like, at)
    o.data.materials.clear()
    o.data.materials.append(like.data.materials[0])
    uv = (o.data.uv_layers.active or o.data.uv_layers.new(name=like.data.uv_layers.active.name)).data
    for p in o.data.polygons:
        p.material_index = 0
        for n, i in enumerate(p.loop_indices):
            a = 2 * math.pi * n / p.loop_total
            uv[i].uv = mid + Vector((math.cos(a), math.sin(a))) * spread


def glow(name, color, strength=3.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = steel(name, color)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*[c ** 2.2 for c in color], 1)
    b.inputs['Emission Strength'].default_value = strength
    return m


def smelter_3(objs, body):
    """Стрела с электродами и крышкой, котёл на цапфах, барабан лебёдки, скип с бадьёй, свечение."""
    flatten(body)
    P = Vector((0.0, 0.43, 0.0))                      # ось котла и крышки (верх кладки)
    COL = Vector((-1.26, 0.66, 3.24))                 # ось колонны, низ втулки стрелы
    rad = lambda p: math.hypot(p.x - P.x, p.y - P.y)
    spout = lambda p: p.y < -0.17 and abs(p.x) < 0.25 and p.z < 1.93      # носок — часть котла, не крышки
    metal = uv_near(body, (-1.26, 0.45, 3.6))         # пятно чугуна балки
    bisect(body, 2, 1.81, (-0.72, 0.72, -0.3, 1.15, 1.7, 1.92))
    bisect(body, 2, COL.z, (-1.55, -0.98, 0.2, 1.15, 3.12, 3.36))
    bisect(body, 0, -0.71, (-0.82, -0.6, 0.15, 1.0, 1.9, 2.55))          # фланец колена у трубы
    rods = (Vector((-0.24, 0.46, 0)), Vector((0.03, 0.31, 0)), Vector((0.24, 0.56, 0)))

    def upper(f):
        c = f.calc_center_median()
        if c.z > COL.z:
            return c.x < 0.75
        return c.z > 1.81 and -0.71 < c.x < 0.72 and not spout(c) and c.y > -0.45

    group = take(objs, body, 'group', upper)
    sleeve = take(objs, group, 'arm_lift', lambda f: f.calc_center_median().x < -1.04 and f.calc_center_median().z < 4.02)

    def electrode(f):
        c = f.calc_center_median()
        return 1.96 < c.z < 3.43 and min(math.hypot(c.x - r.x, c.y - r.y) for r in rods) < 0.155

    electrodes = take(objs, group, 'electrodes', electrode)
    lid = take(objs, group, 'lid', lambda f: (c := f.calc_center_median()).z < 3.43
               and (rad(c) < 0.70 if c.z < 2.05 else -0.72 < c.x < 0.60))
    rest = take(objs, group, 'rest', lambda f: f.calc_center_median().z < 3.43)   # опора троса и прочее — в корпус
    group.name = 'arm_swing'
    dark = steel('sm3_inside', (0.1, 0.085, 0.075))

    def pot(f):
        c = f.calc_center_median()
        if spout(c) and 1.55 < c.z and c.y < -0.17:
            return True
        if not 0.6 < c.z < 1.812:
            return False
        if c.z < 1.36:
            return rad(c) < 0.585 and abs(c.x) < 0.56
        return rad(c) < 0.70 and abs(c.x) < 0.585

    tap = take(objs, body, 'tap', pot)
    cap(tap, 2, 1.81, (-0.75, 0.75, -0.3, 1.2, 1.79, 1.83), dark)
    cap(lid, 2, 1.81, (-0.75, 0.75, -0.3, 1.2, 1.79, 1.83), dark)
    for o in (sleeve, body):
        cap(o, 2, COL.z, (-1.55, -0.98, 0.2, 1.15, 3.22, 3.26))
    cap(lid, 0, -0.71, (-0.72, -0.7, 0.15, 1.0, 1.9, 2.55), dark)
    cap(body, 0, -0.71, (-0.72, -0.7, 0.15, 1.0, 1.9, 2.55), dark)
    for o in (lid, electrodes):
        strip_materials(o)
    # колонна продолжается внутри втулки: стрела поднимается на 0,5 м и не повисает в воздухе
    ring = [v.co for v in body.data.vertices if 3.05 < v.co.z < 3.2 and v.co.x < -1.0 and v.co.y > 0.2]
    lo = [min(v[i] for v in ring) for i in range(2)]
    hi = [max(v[i] for v in ring) for i in range(2)]
    post = cylinder(objs, 'post', ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 3.58),
                    min(hi[0] - lo[0], hi[1] - lo[1]) * 0.55, 0.72, 2, dark, 4)
    post.data.transform(Matrix.Rotation(math.pi / 4, 4, 'Z'))
    paint_from(post, body, (-1.26, 0.45, 3.6))
    join(objs, [body, post, rest], body.name)
    origin(sleeve, COL)
    origin(group, (COL.x, COL.y, 3.6))
    origin(electrodes, (0.01, 0.45, 3.3))
    origin(lid, (0.0, 0.43, 1.81))
    origin(tap, (0.0, 0.43, 1.58))                     # цапфы, ось X

    # лебёдка: барабан Tripo — рваный комок между щёк, строится заново с канатом (пятно каната с модели)
    u = Vector((0.906, -0.423, 0.0))
    at = Vector((0.755, -0.272, 0.33))
    rope_uv_at = at + Vector((u.y, -u.x, 0)) * 0.11
    f = min(body.data.polygons, key=lambda f: (f.center - rope_uv_at).length)
    uvs = body.data.uv_layers.active.data
    rope = sum((uvs[i].uv for i in f.loop_indices), Vector((0, 0))) / f.loop_total

    def drum_face(f):
        c = f.calc_center_median() - at
        along = c.dot(u)
        return abs(along) < 0.068 and (c - u * along).length < 0.135 and c.z > -0.11

    old = take(objs, body, 'old_drum', drum_face)
    objs.remove(old)
    bpy.data.objects.remove(old)
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new(body.data.uv_layers.active.name)
    turn = Vector((0, 0, 1)).rotation_difference(u).to_matrix()
    profile = [(-0.085, 0.03)] + [(-0.072 + 0.0096 * i, 0.112 if i % 2 else 0.096) for i in range(16)] + [(0.085, 0.03)]
    rings = [[bm.verts.new(at + turn @ Vector((r * math.cos(2 * math.pi * k / 14), r * math.sin(2 * math.pi * k / 14), h)))
              for k in range(14)] for h, r in profile]
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for k in range(14):
            face = bm.faces.new((a[k], a[(k + 1) % 14], b[(k + 1) % 14], b[k]))
            for loop, (du, dv) in zip(face.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                loop[layer].uv = rope + Vector(((du - 0.5) * 0.004, (dv - 0.5) * 0.004 + (0.003 if i % 2 else 0)))
    # выступ вала: по нему видно, что барабан крутится
    peg = bmesh.ops.create_cube(bm, size=1)['verts']
    for v in peg:
        v.co = at + turn @ Vector((v.co.x * 0.035 + 0.03, v.co.y * 0.035, v.co.z * 0.20))
    for face in {f for v in peg for f in v.link_faces}:
        for loop in face.loops:
            loop[layer].uv = metal
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    drum = add_object(objs, 'winch_drum', bm, [body.data.materials[0]])
    origin(drum, at)

    # скип: бадья Tripo над рельсами — отдельным узлом; тележка у Tripo слита с рельсами рваными клочьями,
    # поэтому она снимается целиком и строится заново: две оси, четыре колеса, рама
    rail = lambda y: 0.37 + (1.84 if y > -0.92 else 1.2) * (y + 0.92)      # верхняя грань рельса

    def above(lift, x0=0.655, x1=0.975):
        return lambda f: all(x0 < v.co.x < x1 and v.co.y < -0.73 and v.co.z < 0.73 and v.co.z - rail(v.co.y) > lift
                             for v in f.verts)

    pick_tub, pick_cart = above(0.03), above(-0.01)
    bucket = take(objs, body, 'skip_bucket', lambda f: pick_tub(f) and f.calc_center_median().z > 0.36)
    old = take(objs, body, 'old_cart', pick_cart)
    objs.remove(old)
    bpy.data.objects.remove(old)
    parts = []
    for y, z in ((-1.035, 0.29), (-0.925, 0.43)):
        parts.append(cylinder(objs, 'axle', (0.815, y, z), 0.018, 0.25, 0, dark, 8))
        for x in (0.70, 0.93):
            parts.append(cylinder(objs, 'wheel', (x, y, z), 0.062, 0.035, 0, dark, 12))
            parts.append(cylinder(objs, 'cap', (x + (0.022 if x > 0.8 else -0.022), y, z), 0.022, 0.016, 0, dark, 8))
    for x in (0.745, 0.885):
        bar = cylinder(objs, 'bar', (x, -0.98, 0.36), 0.022, 0.17, 2, dark, 8)
        bar.data.transform(Matrix.Rotation(math.radians(-38), 4, 'X'))
        parts.append(bar)
    for o in parts:
        paint_from(o, body, (-1.26, 0.45, 3.6))
    skip = join(objs, parts, 'skip')
    skip.data.transform(skip.matrix_world)             # origin() ждёт вершины в мировых координатах
    skip.matrix_world = Matrix.Identity(4)
    origin(skip, (0.81, -0.8, 0.6))                    # skip_low: игра ведёт узел к skip_high
    origin(bucket, (0.81, -0.86, 0.38))

    # свечение: расплав под крышкой и в носке
    melt = glow('sm3_arc_glow', (1.0, 0.55, 0.16))
    cylinder(objs, 'arc_glow', (0.0, 0.43, 1.816), 0.47, 0.008, 2, melt, 20)
    cylinder(objs, 'mouth_glow', (0.0, -0.30, 1.80), 0.085, 0.012, 2, melt, 10)


def stonecutter_3(objs, body):
    """Каретка с головкой и кругом, ролики, кран с ручкой, шланг, кабель, коробка привода."""
    flatten(body)

    def part(name, box, faces=None):
        return take(objs, body, name, islands(body, box, faces))

    disc = part('disc', (-0.45, 0.71, -0.035, 0.19, 0.66, 1.81))
    origin(disc, (0.12, 0.08, 1.24))
    drop = part('head_drop', (-0.67, 0.91, -0.035, 0.41, 1.20, 2.07))
    origin(drop, (0.12, 0.2, 1.8))
    carriage = part('head_carriage', (-0.52, 0.75, -0.06, 0.70, 1.44, 2.45))
    origin(carriage, (0.12, 0.35, 2.0))
    hose = part('hose_water', (-1.07, -0.42, 0.40, 0.70, 1.60, 2.10))
    origin(hose, (-1.02, 0.58, 1.66))                  # конец у крана: тянется за кареткой
    cable = part('cable_power', (0.66, 1.44, 0.28, 0.47, 1.74, 2.07))
    origin(cable, (1.37, 0.38, 1.98))                  # конец у башни
    drive = part('drive_box', (1.19, 1.90, 0.14, 0.68, 1.30, 2.12))
    origin(drive, (1.52, 0.38, 1.34))
    for i, x in enumerate((-1.30, -0.92, -0.53, -0.14, 0.24, 0.61)):
        roller = part(f'roller_{i + 1}', (x - 0.14, x + 0.14, -0.50, -0.10, 0.50, 0.73))
        lo, hi = bbox(roller)
        origin(roller, (lo + hi) / 2)

    # кран: у Tripo только колено — ручка-рычаг с шаром перед ним, поворачивается на 90° вокруг Y
    at = Vector((-1.065, 0.47, 1.585))
    brass = (-1.3, -0.42, 0.62)
    stem = cylinder(objs, 'stem', (at.x, at.y + 0.04, at.z), 0.028, 0.08, 1, steel('sc3_tmp', (0.4, 0.3, 0.2)), 10)
    nut = cylinder(objs, 'nut', at, 0.045, 0.035, 1, steel('sc3_tmp', (0.4, 0.3, 0.2)), 8)
    bar = cylinder(objs, 'bar', (at.x + 0.085, at.y - 0.015, at.z), 0.019, 0.19, 0, steel('sc3_tmp', (0.4, 0.3, 0.2)), 8)
    knob = cylinder(objs, 'knob', (at.x + 0.19, at.y - 0.015, at.z), 0.036, 0.055, 0, steel('sc3_tmp', (0.4, 0.3, 0.2)), 10)
    for o in (stem, nut, bar, knob):
        o.data.materials.clear()
        o.data.materials.append(body.data.materials[0])
        paint_from(o, body, brass)
    join(objs, [nut, stem, bar, knob], 'water_valve')


def workbench_3(objs, body):
    """Два круга точила (правый ведёт левый), маховик тисков с воротком, лампочка."""
    flatten(body)
    right = islands(body, (-0.575, -0.365, -0.875, -0.375, 0.835, 1.325))
    right -= islands(body, (-0.57, -0.38, -0.49, -0.36, 1.02, 1.29))          # задний упор — неподвижен
    right -= islands(body, (-0.57, -0.40, -0.61, -0.52, 1.26, 1.34))          # скоба кожуха
    left = islands(body, (-1.095, -0.895, -0.875, -0.395, 0.835, 1.335))
    left -= islands(body, (-1.07, -0.90, -0.63, -0.57, 1.25, 1.35))
    left -= islands(body, (-1.08, -0.89, -0.47, -0.37, 1.02, 1.14))
    left -= islands(body, (-0.92, -0.89, -0.44, -0.40, 1.09, 1.13))
    wheel = take(objs, body, 'grinder', right)
    # номера граней после первого выреза другие: левый круг ищется заново
    left = islands(body, (-1.095, -0.895, -0.875, -0.395, 0.835, 1.335))
    left -= islands(body, (-1.07, -0.90, -0.63, -0.57, 1.25, 1.35))
    left -= islands(body, (-1.08, -0.89, -0.47, -0.37, 1.02, 1.14))
    left -= islands(body, (-0.92, -0.89, -0.44, -0.40, 1.09, 1.13))
    wheel2 = take(objs, body, 'grinder_2', left)
    origin(wheel, (-0.47, -0.63, 1.082))                # общая ось X: игра крутит grinder, второй круг — дочерний
    origin(wheel2, (-0.995, -0.63, 1.082))
    vise = take(objs, body, 'vise', islands(body, (0.97, 1.17, -1.06, -0.935, 0.50, 1.01)))
    origin(vise, (1.07, -0.97, 0.90))                   # ось винта вдоль Y
    lamp = take(objs, body, 'lamp', islands(body, (0.0, 0.22, 0.06, 0.27, 1.78, 2.02)))
    origin(lamp, (0.115, 0.165, 1.90))


def workbench_4(objs, body):
    """Рука лупы (поворот вокруг вертикали у основания), маховик тисков с воротком, точка лампы под навесом."""
    flatten(body)
    dark = steel('wb4_cut', (0.16, 0.15, 0.14))
    mag_box = (0.98, 1.31, -0.28, 0.10, 0.95, 1.16)
    vise_box = (0.90, 1.25, -1.05, -0.82, 0.45, 0.99)
    bisect(body, 2, 1.06, mag_box)
    bisect(body, 1, -0.868, vise_box)

    def arm(f):
        return all(0.45 < v.co.x < 1.295 and -0.86 < v.co.y < 0.07 and 1.0595 < v.co.z < 1.75 for v in f.verts)

    mag = take(objs, body, 'magnifier', arm)

    def screw(f):
        c = f.calc_center_median()
        return c.y < -0.868 and 0.93 < c.x < 1.20 and 0.50 < c.z < 0.97

    vise = take(objs, body, 'vise', screw)
    for o in (body, mag):
        cap(o, 2, 1.06, mag_box, dark)
    for o in (body, vise):
        cap(o, 1, -0.868, vise_box, dark)
    low = [v.co for v in mag.data.vertices if v.co.z < 1.0605]
    origin(mag, sum(low, Vector()) / len(low))
    origin(vise, (1.05, -0.90, 0.85))
    point(objs, 'lamp', (0.2, -0.35, 1.92))             # лампочки на картинке нет: только место света


PARTS = {f.__name__: f for f in (workbench_1, workbench_2, forge, kitchen, loom_1, stonecutter_1, stonecutter_2,
                                   toolbox_old, yard_pole, smelter_3, stonecutter_3,
                                   workbench_3, workbench_4)}


def split(key, objs):
    if key not in PARTS:
        return
    body = next(o for o in objs if o.name == 'Body')
    bpy.context.view_layer.update()
    PARTS[key](objs, body)
    bpy.context.view_layer.update()
    print('PARTS', key, {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons)
                         for o in objs if o.type == 'MESH' and o is not body})

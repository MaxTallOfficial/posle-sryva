"""Подвижные узлы и пустышки старых станков и метательных (сборки build_*.py, не из Tripo): правка готового .glb на месте.

    art/source/lib/brun.sh art/source/tripo/old_nodes_fix.py <id> [<id>…]

Повторный запуск ничего не меняет (узлы уже есть). После пересборки станка скриптом build_<id>.py — запустить снова.
Модель берётся из art/export/<id>.glb (или SRC=<папка>) и пишется в art/export/<id>.glb."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
EXPORT = ROOT + '/art/export'
sys.path.insert(0, HERE)
import station_parts as SP

WOOD, RUBBER, IRON, STEEL, ENAMEL = (0.45, 0.31, 0.18), (0.11, 0.11, 0.12), (0.22, 0.23, 0.25), (0.55, 0.57, 0.6), (0.86, 0.86, 0.83)


# ---------- общее ----------
def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in before]


def short(o):
    parts = o.name.split('.')
    if len(parts) > 1 and parts[-1].isdigit():
        parts = parts[:-1]
    return parts[-1]


def get(objs, name):
    hit = [o for o in objs if short(o) == name]
    return next((o for o in hit if o.type == 'MESH'), hit[0] if hit else None)


def root_of(objs):
    return next(o for o in objs if o.parent is None)


def reparent(o, parent):
    w = o.matrix_world.copy()
    o.parent = parent
    bpy.context.view_layer.update()
    o.matrix_world = w
    bpy.context.view_layer.update()


def mesh_obj(S, name, bm, mat, at=(0, 0, 0)):
    """Новый узел: геометрия bm в координатах мира, начало координат в at."""
    me = bpy.data.meshes.new(S.ident + '.' + name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    me.uv_layers.new(name='UVMap')
    me.transform(Matrix.Translation(-Vector(at)))
    o = bpy.data.objects.new(S.ident + '.' + name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    bpy.context.view_layer.update()
    reparent(o, S.root)
    S.objs.append(o)
    return o


def empty(S, name, at):
    o = bpy.data.objects.new(S.ident + '.' + name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    bpy.context.view_layer.update()
    reparent(o, S.root)
    S.objs.append(o)
    return o


def box_bm(size, center, bm=None):
    bm = bm or bmesh.new()
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ Matrix.Diagonal((*size, 1.0)), verts=r['verts'])
    return bm


def cyl_bm(radius, depth, center, axis, sides=24, bm=None):
    bm = bm or bmesh.new()
    turn = [Matrix.Rotation(math.pi / 2, 4, 'Y'), Matrix.Rotation(math.pi / 2, 4, 'X'), Matrix()][axis]
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=radius, radius2=radius, depth=depth,
                          matrix=Matrix.Translation(center) @ turn)
    return bm


def belt_bm(c1, r1, c2, r2, put, width, thick=0.016):
    """Ремень по двум шкивам: c — центры (u, v) в плоскости ремня, put(u, v, w) — точка мира, w — поперёк."""
    d = Vector(c2) - Vector(c1)
    base, lean = math.atan2(d.y, d.x), math.acos(max(-1.0, min(1.0, (r1 - r2) / d.length)))
    path = []
    for c, r, a0, a1 in ((c1, r1, base + lean, base + 2 * math.pi - lean), (c2, r2, base - lean, base + lean)):
        for i in range(17):
            a = a0 + (a1 - a0) * i / 16
            path.append((Vector(c), r, Vector((math.cos(a), math.sin(a)))))
    bm = bmesh.new()
    rings = []
    for c, r, n in path:
        lo, hi = c + n * r, c + n * (r + thick)
        rings.append([bm.verts.new(put(p.x, p.y, w)) for p, w in
                      ((lo, -width / 2), (hi, -width / 2), (hi, width / 2), (lo, width / 2))])
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def comps(o):
    """Связные куски сетки: [(номера граней, низ, верх)] в координатах мира. Швы по UV не разрывают кусок."""
    w = o.matrix_world
    co = [w @ v.co for v in o.data.vertices]
    key = [tuple(round(x, 4) for x in c) for c in co]
    up = {}

    def top(k):
        while up.setdefault(k, k) != k:
            up[k] = up[up[k]]
            k = up[k]
        return k

    for f in o.data.polygons:
        a = top(key[f.vertices[0]])
        for v in f.vertices[1:]:
            up[top(key[v])] = a
    out = {}
    for f in o.data.polygons:
        faces, pts = out.setdefault(top(key[f.vertices[0]]), (set(), []))
        faces.add(f.index)
        pts += [co[v] for v in f.vertices]
    return [(faces, Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))
            for faces, pts in out.values()]


def faces_in(o, b, pick=None):
    """Грани кусков, лежащих целиком в рамке b = (x0, x1, y0, y1, z0, z1)."""
    got = set()
    for faces, lo, hi in comps(o):
        if all(b[2 * i] <= lo[i] and hi[i] <= b[2 * i + 1] for i in range(3)) and (pick is None or pick(lo, hi)):
            got |= faces
    return got


def take(S, o, name, faces, at):
    part = SP.take(S.objs, o, S.ident + '.' + name, faces)
    SP.flatten(part)
    SP.origin(part, at)
    return part


class Station:
    def __init__(self, ident, src):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.ident = ident
        self.objs = imp(src)
        self.root = root_of(self.objs)

    def get(self, name):
        return get(self.objs, name)

    def flat(self, name):
        o = self.get(name)
        SP.flatten(o)
        bpy.context.view_layer.update()
        return o

    def save(self):
        bpy.ops.object.select_all(action='DESELECT')
        for o in self.objs:
            o.hide_set(False)
            o.select_set(True)
        path = '%s/%s.glb' % (EXPORT, self.ident)
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=False, export_image_format='AUTO', export_extras=False,
                                  export_animations=False)
        tris = sum(len(p.vertices) - 2 for o in self.objs if o.type == 'MESH' for p in o.data.polygons)
        print('DONE', self.ident, 'tris', tris, 'bytes', os.path.getsize(path))


# ---------- ammo_press_2: ремень уже есть, но слит с основанием ----------
def ammo_press_2(S):
    base = S.flat('base')
    faces = faces_in(base, (0.39, 0.49, 0.18, 0.95, 0.33, 1.68), lambda lo, hi: hi.z - lo.z > 0.9)
    assert faces, 'ремень не найден'
    take(S, base, 'belt', faces, (0.44, 0.57, 1.0))


# ---------- sawmill_3: мотор осью спереди назад, шкивы и ремень к валу пил ----------
def sawmill_3(S):
    base, saws = S.flat('base'), S.get('saws')
    motor = faces_in(base, (-0.37, 0.17, 0.28, 0.72, 0.22, 0.72))
    assert motor, 'мотор не найден'
    turn = (Matrix.Translation((-0.06, 0.62, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
            @ Matrix.Translation((0.1, -0.5, 0)))
    for i in {v for f in base.data.polygons if f.index in motor for v in f.vertices}:
        base.data.vertices[i].co = turn @ base.data.vertices[i].co
    steel, iron, rubber = SP.steel('saw_steel', STEEL), SP.steel('saw_iron', IRON), SP.steel('saw_belt', RUBBER)
    # тумба под лапой мотора: раньше лапа висела над плитой
    mesh_obj(S, 'motor_stand', box_bm((0.3, 0.34, 0.24), (-0.06, 0.62, 0.12)), iron)
    pulley = mesh_obj(S, 'motor_pulley', cyl_bm(0.085, 0.05, (-0.06, 0.34, 0.5), 1,
                                                bm=cyl_bm(0.025, 0.05, (-0.06, 0.37, 0.5), 1)), steel, (-0.06, 0.34, 0.5))
    SP.join(S.objs, [S.get('Details'), pulley, S.get('motor_stand')], S.get('Details').name)
    w = saws.matrix_world.copy()
    shaft = cyl_bm(0.035, 0.2, (-0.1, 0.27, 1.0), 1, 12)
    wheel = mesh_obj(S, 'saw_pulley', cyl_bm(0.15, 0.05, (-0.1, 0.34, 1.0), 1, bm=shaft), steel, tuple(w.translation))
    SP.join(S.objs, [saws, wheel], saws.name)
    mesh_obj(S, 'belt', belt_bm((-0.06, 0.5), 0.087, (-0.1, 1.0), 0.152, lambda u, v, a: (u, 0.34 + a, v), 0.045),
             rubber, (-0.08, 0.34, 0.75))


# ---------- ящик для руды: кучка переезжает в ящик и становится частью ore_fill ----------
def ore_box(S, at, size, pile_box, wood):
    base = S.flat('base')
    faces = faces_in(base, pile_box)
    assert faces, 'кучка не найдена'
    ox, oy = at
    sx, sy, sz = size
    fill = take(S, base, 'ore_fill', faces, (ox, oy, 0.0))
    lo, hi = SP.bbox(fill)
    k = Matrix.Diagonal((min(1.0, (sx - 0.12) / (hi.x - lo.x)), min(1.0, (sy - 0.12) / (hi.y - lo.y)),
                         (sz + 0.05) / (hi.z - lo.z), 1.0))
    mid = Vector(((lo.x + hi.x) / 2 - ox, (lo.y + hi.y) / 2 - oy, lo.z))
    fill.data.transform(k @ Matrix.Translation(-mid))
    fill.location = (ox, oy, 0.04)
    bpy.context.view_layer.update()
    bm = box_bm((sx - 0.06, sy - 0.06, 0.04), (ox, oy, 0.02))
    for i in range(3):  # три доски по высоте с щелями
        z = 0.075 + i * (sz - 0.05) / 3
        h = (sz - 0.05) / 3 - 0.014
        for s in (-1, 1):
            box_bm((sx, 0.045, h), (ox, oy + s * (sy / 2 - 0.022), z - 0.04 + h / 2), bm)
            box_bm((0.045, sy - 0.09, h), (ox + s * (sx / 2 - 0.022), oy, z - 0.04 + h / 2), bm)
    for a in (-1, 1):
        for b in (-1, 1):
            box_bm((0.07, 0.07, sz + 0.03), (ox + a * (sx / 2 - 0.03), oy + b * (sy / 2 - 0.03), (sz + 0.03) / 2), bm)
    crate = mesh_obj(S, 'crate', bm, wood)
    SP.join(S.objs, [S.get('Details'), crate], S.get('Details').name)
    empty(S, 'ore_box', (ox, oy, sz))


def mine_headframe_1(S):
    ox, oy = 1.62, -0.95
    details = S.flat('Details')
    pick = faces_in(details, (1.3, 2.4, -1.25, -0.2, 0.05, 1.1))
    if pick:  # кирка стояла на кучке — кладём перед ящиком
        move = (Matrix.Translation((1.3, -1.55, 0.06)) @ Vector((0.62, 0.62, 0.42)).rotation_difference(Vector((1, 0, 0)))
                .to_matrix().to_4x4() @ Matrix.Translation((-(ox - 0.06), -(oy - 0.06), -0.3)))
        verts = {v for f in details.data.polygons if f.index in pick for v in f.vertices}
        for i in verts:
            details.data.vertices[i].co = move @ details.data.vertices[i].co
        low = min(details.data.vertices[i].co.z for i in verts)
        for i in verts:
            details.data.vertices[i].co.z -= low
    ore_box(S, (ox, oy), (0.9, 0.75, 0.45), (1.05, 2.2, -1.5, -0.4, -0.1, 0.65), SP.steel('ore_wood', WOOD))
    # мотор на кронштейне, шкив на барабане ворота и ремень между ними
    enamel, iron = SP.steel('hf_enamel', ENAMEL), SP.steel('hf_iron', IRON)
    steel, rubber = SP.steel('hf_steel', STEEL), SP.steel('hf_belt', RUBBER)
    winch = S.get('winch')
    wheel = mesh_obj(S, 'drum_pulley', cyl_bm(0.17, 0.06, (0.555, -1.1, 0.92), 0), steel, tuple(winch.matrix_world.translation))
    SP.join(S.objs, [winch, wheel], winch.name)
    y, z = -0.62, 0.33
    body = cyl_bm(0.15, 0.3, (0.34, y, z), 0)
    for i in range(4):
        cyl_bm(0.16, 0.02, (0.24 + i * 0.066, y, z), 0, bm=body)
    mesh_obj(S, 'motor', body, enamel, (0.34, y, z))
    metal = cyl_bm(0.025, 0.12, (0.53, y, z), 0, 12)
    cyl_bm(0.07, 0.05, (0.555, y, z), 0, bm=metal)
    hub = mesh_obj(S, 'motor_pulley', metal, steel)
    stand = box_bm((0.36, 0.34, 0.03), (0.34, y, 0.015))
    box_bm((0.3, 0.2, 0.03), (0.34, y, 0.185), stand)
    for a in (-1, 1):
        box_bm((0.04, 0.2, 0.17), (0.34 + a * 0.12, y, 0.1), stand)
    bracket = mesh_obj(S, 'bracket', stand, iron)
    SP.join(S.objs, [S.get('Details'), hub, bracket], S.get('Details').name)
    mesh_obj(S, 'belt', belt_bm((y, z), 0.072, (-1.1, 0.92), 0.172, lambda u, v, a: (0.555 + a, u, v), 0.045),
             rubber, (0.555, -0.86, 0.62))


def mine_headframe_2(S):
    ore_box(S, (-1.15, -1.6), (1.0, 0.8, 0.5), (-1.75, -0.55, -2.2, -1.0, -0.1, 0.7), SP.steel('ore_wood', WOOD))


# ---------- chemlab: дверь, пузырьки, капля ----------
def cut_doorway(base, y0, y1, z1):
    """Проём в ядре стены и кафеле за дверью (в кладке он уже был)."""
    target = set()  # большие треугольники стены и кафеля в плоскости двери
    for f in base.data.polygons:
        p = [base.data.vertices[v].co for v in f.vertices]
        if (all(-2.08 <= c.x <= -1.88 for c in p) and min(c.y for c in p) < y1 and max(c.y for c in p) > y0
                and min(c.z for c in p) < z1 and max(c.z for c in p) > 0.15):
            target.add(f.index)
    assert target, 'стена за дверью не найдена'
    bm = bmesh.new()
    bm.from_mesh(base.data)
    bm.faces.ensure_lookup_table()
    wall = {bm.faces[i] for i in target}
    mat = next(iter(wall)).material_index
    for axis, at in ((1, y0), (1, y1), (2, z1)):
        geom = list(wall) + list({e for f in wall for e in f.edges}) + list({v for f in wall for v in f.verts})
        no = Vector((0, 0, 0))
        no[axis] = 1
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=no * at, plane_no=no, dist=1e-5)
        wall = {f for f in wall if f.is_valid} | {g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)}
        # грани, разрезанные плоскостью, остаются в наборе по обе стороны
        for e in [g for g in res['geom_cut'] if isinstance(g, bmesh.types.BMEdge)]:
            wall |= set(e.link_faces)
    gone = [f for f in wall if f.is_valid and y0 < f.calc_center_median().y < y1 and f.calc_center_median().z < z1]
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    bm.to_mesh(base.data)
    bm.free()
    return mat


def chemlab(S):
    base, details = S.flat('base'), S.flat('Details')
    frame = (-2.17, -2.0, 0.96, 1.74, 0.08, 2.24)
    hinge = (-2.08, 1.72, 0.1)
    slab = faces_in(base, frame)
    assert slab, 'дверь не найдена'
    door = take(S, base, 'door', slab, hinge)
    trim = faces_in(details, frame)
    if trim:
        handle = take(S, details, 'door_trim', trim, hinge)
        SP.join(S.objs, [door, handle], door.name)
    cut_doorway(base, 0.985, 1.715, 2.26)
    lining = box_bm((0.19, 0.035, 2.16), (-1.975, 0.9675, 1.18))
    box_bm((0.19, 0.035, 2.16), (-1.975, 1.7325, 1.18), lining)
    box_bm((0.19, 0.8, 0.035), (-1.975, 1.35, 2.2775), lining)
    jamb = mesh_obj(S, 'jamb', lining, SP.steel('lab_jamb', (0.42, 0.43, 0.42)))
    SP.join(S.objs, [S.get('Details'), jamb], S.get('Details').name)
    glow = SP.glow('lab_bubble', (0.78, 0.62, 1.0), 1.5)
    mouths = ((-0.92, 0.10, 1.69), (-1.62, 0.04, 1.35), (-0.36, 0.02, 1.29), (-1.27, 0.22, 1.47), (0.04, 0.16, 1.31))
    for n, (x, y, z) in enumerate(mouths, 1):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.03, matrix=Matrix.Translation((x, y, z + 0.05)))
        mesh_obj(S, 'bubble_%d' % n, bm, glow, (x, y, z + 0.05))
    old = S.get('drip')
    at = old.matrix_world.translation.copy()
    S.objs.remove(old)
    bpy.data.objects.remove(old)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.022)
    for v in bm.verts:
        if v.co.z > 0:
            k = v.co.z / 0.022
            v.co.x *= 1 - k * 0.8
            v.co.y *= 1 - k * 0.8
            v.co.z *= 1.9
        v.co += at
    mesh_obj(S, 'drip', bm, SP.steel('lab_drop', (0.62, 0.45, 0.85)), tuple(at))


# ---------- станки сборки: рука с ур. 3, гермодверь с ур. 4 ----------
def compact_atlas(objs, label, size=1024):
    """Перенесённые куски берут из чужого атласа только свои пятна: новая маленькая карта."""
    meshes = [o for o in objs if o.type == 'MESH']
    old = meshes[0].data.materials[0]
    tex = {n.image.name: n.image for n in old.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image}
    albedo = next(i for n, i in tex.items() if 'albedo' in n)
    W = albedo.size[0]
    px = np.array(albedo.pixels[:], dtype=np.float32).reshape(W, W, 4)
    faces = []  # (объект, грань, рамка в пикселях)
    for o in meshes:
        uv = o.data.uv_layers.active.data
        for f in o.data.polygons:
            if o.data.materials[f.material_index] != old:
                continue
            p = np.array([uv[i].uv[:] for i in f.loop_indices])
            lo, hi = np.floor(p.min(0) * W) - 2, np.ceil(p.max(0) * W) + 2
            faces.append((o, f, [int(max(0, lo[0])), int(max(0, lo[1])), int(min(W, hi[0])), int(min(W, hi[1]))]))
    boxes = []  # [рамка, номера граней]
    for n, (_, _, r) in enumerate(faces):
        box, mine = list(r), [n]
        merged = True
        while merged:
            merged = False
            for other in boxes:
                a = other[0]
                if box[0] < a[2] and a[0] < box[2] and box[1] < a[3] and a[1] < box[3]:
                    box = [min(box[0], a[0]), min(box[1], a[1]), max(box[2], a[2]), max(box[3], a[3])]
                    mine += other[1]
                    boxes.remove(other)
                    merged = True
                    break
        boxes.append([box, mine])
    scale = 1.0
    while True:
        x = y = row = 0
        places = []
        for box, mine in sorted(boxes, key=lambda b: b[0][1] - b[0][3]):
            w, h = max(1, round((box[2] - box[0]) * scale)), max(1, round((box[3] - box[1]) * scale))
            if x + w > size:
                x, y, row = 0, y + row, 0
            places.append((box, mine, x, y, w, h))
            x, row = x + w, max(row, h)
        if y + row <= size and all(p[4] <= size for p in places):
            break
        scale *= 0.92
    out = np.zeros((size, size, 4), dtype=np.float32)
    out[..., 3] = 1
    for box, mine, x, y, w, h in places:
        ix = (box[0] + (np.arange(w) + 0.5) * (box[2] - box[0]) / w).astype(int)
        iy = (box[1] + (np.arange(h) + 0.5) * (box[3] - box[1]) / h).astype(int)
        out[y:y + h, x:x + w] = px[np.ix_(iy, ix)]
    maps = {albedo.name: out}
    for name, img in tex.items():
        if img == albedo:
            continue
        N = img.size[0]
        src = np.array(img.pixels[:], dtype=np.float32).reshape(N, N, 4)
        half = size // 2
        ix = np.arange(half) * 2 + 1
        small = np.zeros((half, half, 4), dtype=np.float32)
        small[...] = (0.5, 0.5, 1.0, 1.0)
        for box, mine, x, y, w, h in places:
            cx, cy = ix[(ix >= x) & (ix < x + w)], ix[(ix >= y) & (ix < y + h)]
            sx = ((box[0] + (cx - x + 0.5) * (box[2] - box[0]) / w) * N / W).astype(int).clip(0, N - 1)
            sy = ((box[1] + (cy - y + 0.5) * (box[3] - box[1]) / h) * N / W).astype(int).clip(0, N - 1)
            small[np.ix_(cy // 2, cx // 2)] = src[np.ix_(sy, sx)]
        maps[name] = small
    mat = old.copy()
    mat.name = label
    for node in mat.node_tree.nodes:
        if node.type == 'TEX_IMAGE' and node.image:
            data = maps[node.image.name]
            img = bpy.data.images.new(label + ('_albedo' if node.image == albedo else '_normal'), data.shape[1], data.shape[0], alpha=False)
            img.colorspace_settings.name = node.image.colorspace_settings.name
            img.pixels.foreach_set(data.ravel())
            img.file_format = 'PNG'
            img.pack()
            node.image = img
    for box, mine, x, y, w, h in places:
        for n in mine:
            o, f, _ = faces[n]
            uv = o.data.uv_layers.active.data
            for i in f.loop_indices:
                u = uv[i].uv
                uv[i].uv = ((x + (u.x * W - box[0]) * w / (box[2] - box[0])) / size,
                            (y + (u.y * W - box[1]) * h / (box[3] - box[1])) / size)
    for o in meshes:
        for i, m in enumerate(o.data.materials):
            if m == old:
                o.data.materials[i] = mat
    print('ATLAS', label, 'рамок', len(places), 'масштаб', round(scale, 2))


def drop(objs, keep):
    for o in objs:
        if o not in keep:
            bpy.data.objects.remove(o)


def add_arm(S, at, target):
    """Рука на тумбе с ур. 3: основание в at (x, y), сварочный наконечник смотрит на target."""
    donor = imp(EXPORT + '/assembly_rig_3.glb')
    arm = [get(donor, 'arm_%d' % n) for n in (1, 2, 3)]
    base = get(donor, 'base')
    SP.flatten(base)
    for a in arm:
        reparent(a, a.parent)
    reparent(arm[0], None)
    faces = faces_in(base, (0.2, 1.4, 0.1, 1.35, 0.0, 0.75))
    assert faces, 'тумба руки не найдена'
    stand = SP.take(donor, base, S.ident + '.arm_pedestal', faces)
    reparent(stand, None)
    drop([o for o in donor if o != stand], set(arm))
    aim = math.atan2(target[1] - at[1], target[0] - at[0])
    turn = aim - math.atan2(-0.492 - 0.72, -0.388 - 0.8)
    move = Matrix.Translation((at[0], at[1], 0)) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Translation((-0.8, -0.72, 0))
    arm[0].matrix_world = move @ arm[0].matrix_world
    stand.matrix_world = move @ stand.matrix_world
    bpy.context.view_layer.update()
    SP.flatten(stand)
    SP.origin(stand, (at[0], at[1], 0.0))
    # концевое звено опущено к точке сварки (было на высоте 1,8 м)
    pivot = arm[2].matrix_world.translation.copy()
    side = Vector((-math.sin(aim), math.cos(aim), 0))
    arm[2].matrix_world = (Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(26), 4, side)
                           @ Matrix.Translation(-pivot) @ arm[2].matrix_world)
    bpy.context.view_layer.update()
    compact_atlas(arm + [stand], S.ident + '_arm')
    for n, a in enumerate(arm, 1):
        a.name = '%s.arm_%d' % (S.ident, n)
    reparent(arm[0], S.root)
    reparent(stand, S.root)
    S.objs += arm + [stand]


def add_hermo(S):
    donor = imp(EXPORT + '/assembly_rig_4.glb')
    hatch, wheel, base, details = (get(donor, n) for n in ('hatch', 'hermo_wheel', 'base', 'Details'))
    frame_box = (-0.13, 0.21, -1.25, 0.12, 0.1, 2.3)
    parts = []
    for o, label in ((base, 'hermo_frame'), (details, 'hermo_trim')):
        SP.flatten(o)
        faces = faces_in(o, frame_box)
        if faces:
            parts.append(SP.take(donor, o, S.ident + '.' + label, faces))
    assert parts, 'рама гермодвери не найдена'
    for o in [hatch, wheel] + parts:
        reparent(o, None)
    drop([o for o in donor if o not in [hatch, wheel] + parts], set())
    compact_atlas([hatch, wheel] + parts, S.ident + '_hermo')
    hatch.name, wheel.name = S.ident + '.hatch', S.ident + '.hermo_wheel'
    for o in [hatch, wheel] + parts:
        reparent(o, S.root)
        S.objs.append(o)
    SP.join(S.objs, [S.get('Details')] + parts, S.get('Details').name)


def assembly_rig_4(S):
    add_arm(S, (2.3, 1.0), (1.8, -0.15))


def lighten(o, ratio):
    """Перенесённые части реже: ур. 5 вместе с ними выходил за бюджет треугольников."""
    mod = o.modifiers.new('d', 'DECIMATE')
    mod.ratio = ratio
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)


def assembly_rig_5(S):
    add_arm(S, (2.1, 0.65), (1.8, -0.6))
    add_hermo(S)
    for name in ('arm_1', 'arm_2', 'arm_3', 'arm_pedestal', 'hatch', 'hermo_wheel'):
        lighten(S.get(name), 0.6)


# ---------- метательные (общий items_p2d.glb): пустышки-двойники и чека с рычагом ЭМИ ----------
def items_p2d(S):
    by = bpy.data.objects
    # пустышка с тем же именем, что и сетка, перевешивается под неё: по имени находится подвижная часть
    for name in ('thr_charge.switch', 'thr_emp_trap.plate', 'thr_smoke.pin', 'thr_thermite.cap'):
        reparent(by[name + '.001'], by[name])
    S.ident, S.root = 'thr_emp', by['thr_emp']
    steel, dark = SP.steel('thr_pin_steel', (0.72, 0.73, 0.75)), SP.steel('thr_lever_steel', (0.34, 0.35, 0.37))
    # рычаг вдоль верха рукояти (ось y, радиус 0.022, центр z = 0.034), шарнир у горловины
    lever = box_bm((0.016, 0.068, 0.004), (0, 0.161, 0.0605))
    box_bm((0.016, 0.004, 0.012), (0, 0.126, 0.0565), lever)
    mesh_obj(S, 'lever', lever, dark, (0, 0.126, 0.06))
    # чека: стержень сквозь горловину и кольцо сбоку
    pin = cyl_bm(0.0028, 0.062, (0.002, 0.113, 0.053), 0, 10)
    ring = [(Vector((0.047 + 0.015 * math.cos(a), 0.113, 0.053 + 0.015 * math.sin(a))), a)
            for a in (math.tau * i / 20 for i in range(20))]
    rows = [[pin.verts.new(c + Vector((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b))) * 0.0028)
             for b in (math.tau * j / 8 for j in range(8))] for c, a in ring]
    for one, two in zip(rows, rows[1:] + rows[:1]):
        for j in range(8):
            pin.faces.new((one[j], one[(j + 1) % 8], two[(j + 1) % 8], two[j]))
    bmesh.ops.recalc_face_normals(pin, faces=pin.faces)
    mesh_obj(S, 'pin', pin, steel, (0.0, 0.113, 0.053))
    S.ident = 'items_p2d'


DONE = {'items_p2d': 'lever', 'ammo_press_2': 'belt', 'sawmill_3': 'belt', 'mine_headframe_1': 'ore_fill', 'mine_headframe_2': 'ore_fill',
        'chemlab': 'door', 'assembly_rig_4': 'arm_1', 'assembly_rig_5': 'arm_1'}


def main(ids):
    for ident in ids:
        src = '%s/%s.glb' % (os.environ.get('SRC', EXPORT), ident)
        S = Station(ident, src)
        if S.get(DONE[ident]):
            print('SKIP', ident, 'узлы уже есть')
            continue
        globals()[ident](S)
        S.save()


main(sys.argv[sys.argv.index('--') + 1:])

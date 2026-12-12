"""Вездеход: модель Tripo → узлы и достройки по разбору 2026-12-13.
Вход art/concept/tripo/veh_rover/veh_rover.glb (finish.py), клетка экранирования — из прежней выгрузки; повторяемо.
Запуск: art/source/lib/brun.sh art/source/tripo/veh_rover_fix.py
"""
import bpy, bmesh, math, os, sys, tempfile
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from machine_kit import Part, wheel, piston, pinned, thin
from station_parts import steel, add_object, origin, take, bisect, flatten, bbox

K = 'veh_rover'
objs = []


def E(name, at, parent):
    o = add_object(objs, f'{K}.{name}')
    o.empty_display_size = 0.15
    o.location = Vector(at)
    adopt(o, parent)
    return o


def adopt(o, parent):
    bpy.context.view_layer.update()
    w = o.matrix_world.copy()
    o.parent = parent
    o.matrix_parent_inverse = Matrix()
    bpy.context.view_layer.update()
    o.matrix_basis = parent.matrix_world.inverted() @ w
    bpy.context.view_layer.update()


def obj(part, name, at, parent):
    o = part.build(objs, f'{K}.{name}', at)
    adopt(o, parent)
    return o


# --- прежняя выгрузка: пустышки и клетка экранирования ---------------------
OLD_REV = 'b07a6ea'


def old_parts():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tmp = tempfile.mkdtemp()
    bpy.ops.import_scene.gltf(filepath=pinned(OLD_REV, 'art/export/veh_rover.glb', os.path.join(tmp, 'old.glb')))
    bpy.context.view_layer.update()
    pts, meshes, px = {}, {}, {}
    for o in bpy.context.scene.objects:
        name = o.name.split('.', 1)[-1]
        if o.type == 'EMPTY' and name in ('enter_l', 'enter_r', 'exhaust', 'fx_dust_l', 'fx_dust_r', 'light_bar',
                                          'light_l', 'light_r', 'seat', 'seat_2', 'trunk', 'use'):
            pts[name] = o.matrix_world.copy()
        if name not in ('shield', 'mast_l', 'mast_r'):
            continue
        me, M = o.data, o.matrix_world
        faces = []
        uv = me.uv_layers.active.data
        for f in me.polygons:
            mat = me.materials[f.material_index]
            img = next((n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image
                        and n.outputs['Color'].links), None)
            col = (0.6, 0.4, 0.25)
            if img:
                if img.name not in px:
                    px[img.name] = (img.size[0], img.size[1], img.pixels[:])
                w, h, data = px[img.name]
                c = sum((uv[i].uv for i in f.loop_indices), Vector((0, 0))) / f.loop_total
                k = (int(c.y % 1 * (h - 1)) * w + int(c.x % 1 * (w - 1))) * 4
                col = data[k:k + 3]
            faces.append(([M @ me.vertices[i].co for i in f.vertices], col))
        meshes[name] = (faces, M.translation.copy())
    return pts, meshes


POINTS, OLD = old_parts()

# --- кузов ---------------------------------------------------------------
loaded = N.load(K)
rubber = steel('rover_rubber', (0.30, 0.26, 0.23))
hub = steel('rover_hub', (0.50, 0.44, 0.40))
dark = steel('rover_frame', (0.29, 0.25, 0.23))
iron = steel('rover_arm', (0.38, 0.33, 0.29))
chrome = steel('rover_cyl', (0.80, 0.73, 0.66))
cable = steel('rover_cable', (0.24, 0.21, 0.19))
black = steel('rover_black', (0.13, 0.12, 0.11))
alu = steel('rover_dural', (0.64, 0.59, 0.55))
inside = steel('rover_inside', (0.11, 0.10, 0.10))
body = max((o for o in loaded.values() if o.type == 'MESH'), key=N.tris)
world = body.matrix_world.copy()
body.parent = None
body.matrix_world = world
flatten(body)
for o in list(bpy.context.scene.objects):
    if o is not body:
        bpy.data.objects.remove(o)

WHEELS = ((-2.73, -1), (-2.45, 1), (2.48, -1), (2.58, 1))   # y колеса Tripo, сторона


def running_gear(f):
    c = f.calc_center_median()
    if c.z < 1.72 or (c.z < 1.86 and abs(c.x) < 1.15):
        return True
    for y, s in WHEELS:
        if c.x * s > 0.68 and math.hypot(c.y - y, c.z - 1.12) < 1.23:
            return True
    if -2.2 < c.y < -1.6 and c.z < 2.02 and abs(c.x) > 1.0:
        return True                                     # передние цилиндр и кабель
    if 1.0 < c.y < 1.65 and c.z < 2.38 and abs(c.x) > 1.18:
        return True                                     # задний кабель
    return False


bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if running_gear(f)], context='FACES')
bm.to_mesh(body.data)
bm.free()

# Tripo перекосил кабину (≈10°) и сузил зад багажника: выпрямить
TH, CY = math.radians(10), -1.5


def straight(q):
    yb = -0.27 + 0.17 * q.x
    cab = min(1.0, max(0.0, (yb + 0.04 - q.y) / 0.08))
    out = q.copy()
    if cab > 0:
        a = TH * cab
        out.x = q.x * math.cos(a) + (q.y - CY) * math.sin(a)
        out.y = CY - q.x * math.sin(a) + (q.y - CY) * math.cos(a)
    if cab < 1 and q.x > 0:
        k = 1.25 / (1.25 - 0.106 * min(3.4, max(0.0, q.y)))
        out.x = out.x * (1 + (k - 1) * min(1.0, q.x / 0.6))
    return out


N.deform(body, straight)
body.name = body.data.name = f'{K}.base'
thin(body, 0.76)

if os.environ.get('ROVER_STAGE') == 'body':
    bpy.ops.export_scene.gltf(filepath=os.environ['ROVER_OUT'], export_format='GLB', export_yup=True)
    raise SystemExit

# --- подрезка низа и колёсных ниш ----------------------------------------
R = 1.12
HUBS = {'fl': (-1.52, -2.6), 'fr': (1.52, -2.6), 'rl': (-1.52, 2.5), 'rr': (1.52, 2.5)}
bisect(body, 2, 1.9, (-3, 3, -4, 4, 1.4, 2.4))


def trim(f):
    c = f.calc_center_median()
    step = abs(c.x) > 1.25 and -1.75 < c.y < -0.4 and c.z > 1.68
    if c.z < 1.9 and not step:
        return True
    return abs(c.x) > 0.6 and -3.18 < c.y < 3.36 and any(math.hypot(c.y - y, c.z - R) < 1.46 for y in (-2.6, 2.5))


bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if trim(f)], context='FACES')
bm.to_mesh(body.data)
bm.free()


def hit(o, frm, d):
    ok, p, _, _ = o.ray_cast(Vector(frm), Vector(d))
    return p if ok else None


bpy.context.view_layer.update()

# --- двери -----------------------------------------------------------------
DOORS = {'door_l': (-1, -1.74, -0.57), 'door_r': (1, -1.87, -0.74)}
ZD = (2.02, 3.82)
doors = {}
for name, (s, y0, y1) in DOORS.items():
    box = (s * 1.75 - 0.65, s * 1.75 + 0.65, y0 - 0.02, y1 + 0.02, ZD[0] - 0.02, ZD[1] + 0.02)
    for axis, at in ((1, y0), (1, y1), (2, ZD[0]), (2, ZD[1])):
        bisect(body, axis, at, box)
    wall = hit(body, (s * 3, (y0 + y1) / 2, 2.4), (-s, 0, 0))
    wx = abs(wall.x) if wall else 1.45
    d = take(objs, body, f'{K}.{name}',
             lambda f: (lambda c: c.x * s > 1.15 and y0 < c.y < y1 and ZD[0] < c.z < ZD[1])(f.calc_center_median()))
    origin(d, (s * wx, y0, (ZD[0] + ZD[1]) / 2))
    doors[name] = (d, wx, s, y0, y1)

# --- задняя дверь багажника -------------------------------------------------
TX, TZ = (-1.1, 1.27), (2.21, 3.71)
box = (TX[0] - 0.05, TX[1] + 0.05, 3.0, 4.0, TZ[0] - 0.05, TZ[1] + 0.05)
for axis, at in ((0, TX[0]), (0, TX[1]), (2, TZ[0]), (2, TZ[1])):
    bisect(body, axis, at, box)
back = hit(body, (0.1, 6, 3.0), (0, -1, 0))
BY = back.y if back else 3.45
tdoor = take(objs, body, f'{K}.trunk_door',
             lambda f: (lambda c: c.y > 3.0 and TX[0] < c.x < TX[1] and TZ[0] < c.z < TZ[1])(f.calc_center_median()))
p = Part()
for z in (2.55, 3.38):
    p.box((TX[0] + 0.1, BY + 0.03, z), (0.26, 0.05, 0.16), iron, bevel=0.012)
    p.cyl((TX[0] - 0.02, BY + 0.06, z - 0.13), (TX[0] - 0.02, BY + 0.06, z + 0.13), 0.05, iron, 10)
p.box((TX[1] - 0.22, BY + 0.05, 2.95), (0.08, 0.08, 0.36), black, bevel=0.015)
hinges = p.build(objs, f'{K}.hinges')
bpy.ops.object.select_all(action='DESELECT')
hinges.select_set(True)
tdoor.select_set(True)
bpy.context.view_layer.objects.active = tdoor
bpy.ops.object.join()
objs.remove(hinges)
origin_at = Vector((TX[0] - 0.02, BY + 0.06, (TZ[0] + TZ[1]) / 2))
origin(tdoor, origin_at)

# --- корень и основа --------------------------------------------------------
root = add_object(objs, K)
base = body
bpy.context.view_layer.update()
base.parent = root
for o in (doors['door_l'][0], doors['door_r'][0], tdoor):
    adopt(o, base)

# --- достройки кузова -------------------------------------------------------
p = Part()
# днище, изнанка дверей и ниш
p.box((0, -1.75, 1.95), (2.1, 3.0, 0.08), dark)
p.box((0, 1.55, 1.95), (2.1, 3.7, 0.08), dark)
p.box((0, -0.05, 1.94), (2.6, 2.55, 0.08), dark)
for name, (d, wx, s, y0, y1) in doors.items():
    p.box((s * (wx - 0.2), (y0 + y1) / 2, (ZD[0] + ZD[1]) / 2), (0.05, y1 - y0 + 0.16, ZD[1] - ZD[0] + 0.1), inside)
p.box((sum(TX) / 2, BY - 0.22, sum(TZ) / 2), (TX[1] - TX[0] + 0.1, 0.05, TZ[1] - TZ[0] + 0.1), inside)
for y, lo, hi in ((-2.6, -3.2, -1.45), (2.5, 1.35, 3.38)):
    for s in (-1, 1):
        pts = [(y + 1.5 * math.cos(a), R + 1.5 * math.sin(a)) for a in (math.radians(28 + i * 15.5) for i in range(9))]
        for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
            a0, a1 = min(hi, max(lo, y0)), min(hi, max(lo, y1))
            if abs(a0 - a1) < 0.02:
                continue
            v = [p.bm.verts.new((s * x, yy, zz)) for x, yy, zz in ((1.0, a0, z0), (1.36, a0, z0), (1.36, a1, z1), (1.0, a1, z1))]
            p.face(v, inside)
        p.box((s * 0.98, (lo + hi) / 2, 2.28), (0.05, hi - lo, 0.72), inside)
# ровные нижние кромки спереди и сзади с клёпками
for y, d in ((-3.3, -1), (3.42, 1)):
    wall = hit(base, (0.3, d * 6, 2.05), (0, -d, 0))
    y = wall.y - d * 0.04 if wall else y
    p.box((0.04, y, 1.95), (2.5, 0.14, 0.17), alu, bevel=0.025)
    for i in range(6):
        p.revolve((-1.05 + i * 0.43, y + d * 0.07, 1.95), (0, d, 0), [(0, 0.045), (0.035, 0.028)], alu, 8)
    # боковые стенки под кузовом багажника там, где стояли шланги
for s in (-1, 1):
    wall = hit(base, (s * 3, 0.6, 2.5), (-s, 0, 0))
    wx = abs(wall.x) if wall else 1.25
    p.box((s * (wx - 0.06), 0.75, 2.15), (0.06, 1.3, 0.52), alu, bevel=0.012)
    for y, z in ((0.25, 1.98), (1.2, 1.98), (0.72, 1.98)):
        p.revolve((s * (wx - 0.03), y, z), (s, 0, 0), [(0, 0.045), (0.035, 0.028)], alu, 8)
# углы передней панели под стеклом, срезанные вместе с колёсами Tripo
wall = hit(base, (0.3, -6, 2.3), (0, 1, 0))
for s in (-1, 1):
    p.box((s * 0.98, (wall.y if wall else -3.3) + 0.07, 2.17), (0.78, 0.07, 0.5), alu, bevel=0.012)
# крышка топливной горловины справа, между дверью и задней аркой
wall = hit(base, (3, 0.55, 2.85), (-1, 0, 0))
fx = wall.x if wall else 1.3
p.revolve((fx - 0.05, 0.55, 2.85), (1, 0, 0), [(0, 0.21), (0.09, 0.21), (0.1, 0.12), (0.18, 0.12)], alu, 16)
p.revolve((fx + 0.13, 0.55, 2.85), (1, 0, 0), [(0, 0.16), (0.09, 0.16), (0.13, 0.1), (0.13, 0)], iron, 16, smooth=False)
p.box((fx + 0.28, 0.55, 2.85), (0.03, 0.06, 0.22), black, bevel=0.008)
# по две чёрные ручки на силовых модулях
for x in (-0.9, -0.27, 0.39, 1.02):
    for y in (-1.66, -1.08):
        top = hit(base, (x, y, 7), (0, 0, -1))
        z = top.z if top else 4.5
        p.tube([(x - 0.15, y, z - 0.03), (x - 0.15, y, z + 0.1), (x + 0.15, y, z + 0.1), (x + 0.15, y, z - 0.03)],
               0.028, black, 8, smooth_path=False)
# рама
for s in (-1, 1):
    p.box((s * 0.55, -0.05, 1.68), (0.24, 5.9, 0.36), dark, bevel=0.04)
for y in (-2.95, -2.6, -0.45, 0.45, 2.5, 2.9):
    p.box((0, y, 1.66), (1.2, 0.22, 0.28), dark, bevel=0.03)
p.box((0, 0, 1.72), (0.9, 0.75, 0.42), iron, bevel=0.07)
for y in (-0.45, 0.45):
    p.cyl((-0.9, y, 1.38), (0.9, y, 1.38), 0.09, dark, 10)
    for s in (-1, 1):
        p.box((s * 0.55, y, 1.5), (0.2, 0.2, 0.3), dark, bevel=0.03)
# шланги к ступицам
for key, (hx, hy) in HUBS.items():
    s = 1 if hx > 0 else -1
    f = 1 if hy < 0 else -1                             # к середине машины
    c = -1.02 if hy < 0 else 0.92
    p.tube([(s * 1.3, c, 2.12), (s * 1.46, c, 1.75), (s * 1.4, c - f * 0.05, 1.3), (s * 0.98, hy + f * 0.95, 0.98),
            (s * 0.96, hy + f * 0.45, 1.0), (s * 1.04, hy + f * 0.22, R + 0.12)], 0.065, cable, 8, steps=4)
    p.box((s * 1.28, c, 2.14), (0.14, 0.18, 0.16), iron, bevel=0.025)
extra = p.build(objs, f'{K}.Details')
adopt(extra, base)

# --- ходовая ----------------------------------------------------------------
for key, (hx, hy) in HUBS.items():
    s = 1 if hx > 0 else -1
    f = 1 if hy < 0 else -1
    piv = Vector((s * 0.78, -0.45 if hy < 0 else 0.45, 1.38))
    hubp = Vector((s * 1.0, hy, R))
    p = Part()
    p.bar(piv, hubp, 0.17, 0.3, iron, 0.045)
    p.cyl(piv - Vector((0.16, 0, 0)), piv + Vector((0.16, 0, 0)), 0.2, dark, 14)
    p.cyl(piv + Vector((s * 0.15, 0, 0)), piv + Vector((s * 0.22, 0, 0)), 0.09, hub, 10)
    p.cyl((s * 0.92, hy, R), (s * 1.12, hy, R), 0.25, dark, 14)
    cy_y = hy + f * 1.3
    t = (cy_y - piv.y) / (hubp.y - piv.y)
    on = piv.lerp(hubp, t)
    low = Vector((s * 1.18, cy_y, on.z + 0.06))
    p.bar(on, low, 0.14, 0.16, iron, 0.02)
    arm = obj(p, f'arm_{key}', piv, base)
    holder = arm
    if hy < 0:
        holder = E(f'steer_{key}', (hx, hy, R), arm)
    p = Part()
    wheel(p, (hx, hy, R), R, 0.92, rubber, hub, iron, s, lugs=12, sides=22)
    p.cyl((s * 1.05, hy, R), (hx, hy, R), 0.2, dark, 12)
    obj(p, f'wheel_{key}', (hx, hy, R), holder)
    top = Vector((s * 1.34, hy + f * 1.38, 2.18))
    p = Part()
    piston(p, top, low, 0.11, iron, chrome, dark)
    obj(p, f'cyl_{key}', top, base)
    p = Part()
    p.box(top + Vector((-s * 0.07, 0, 0.06)), (0.2, 0.26, 0.2), iron, bevel=0.03)
    m = p.build(objs, f'{K}.mount_{key}')
    adopt(m, base)
for name, s in (('steer_l', -1), ('steer_r', 1)):
    a, b = Vector((s * 0.14, -3.05, 1.36)), Vector((s * 1.0, -2.9, 1.14))
    p = Part()
    piston(p, a, b, 0.12, chrome, chrome, dark, 0.55)
    obj(p, name, a, base)
p = Part()
p.box((0, -3.02, 1.4), (0.5, 0.26, 0.34), iron, bevel=0.05)
m = p.build(objs, f'{K}.steer_box')
adopt(m, base)

# --- экранирование (состояние, включает игра) -------------------------------
copper = steel('rover_copper', (0.72, 0.46, 0.30))
gold = steel('rover_gold', (0.86, 0.68, 0.30))
silver = steel('rover_silver', (0.74, 0.74, 0.76))
coal = steel('rover_coal', (0.20, 0.19, 0.19))


def tone(c):
    r, g, b = c[:3]
    if r > 0.55 and g > 0.45 and b < g * 0.65:
        return gold
    if r > g * 1.18 and r > 0.25:
        return copper
    return silver if r > 0.45 else coal


def fit_y(y):
    a, b = (-2.925, -1.105, -0.055, 0.345), (-2.95, -1.9, -0.65, -0.3)
    i = 0 if y < a[1] else 1 if y < a[2] else 2
    return b[i] + (y - a[i]) * (b[i + 1] - b[i]) / (a[i + 1] - a[i])


def moved(name, v):
    z = 2.04 + (v.z - 2.04) * 1.3 if name == 'shield' else v.z + 0.66
    return Vector((v.x * 1.15, fit_y(v.y), z))


made = {}
for name in ('shield', 'mast_l', 'mast_r'):
    faces, at = OLD[name]
    p = Part()
    seen = {}
    for verts, col in faces:
        vs = []
        for v in verts:
            q = moved(name, v)
            k = tuple(round(c, 4) for c in q)
            if k not in seen:
                seen[k] = p.bm.verts.new(q)
            vs.append(seen[k])
        if len(set(vs)) == len(vs) and not p.bm.faces.get(vs):
            p.face(vs, tone(col))
    made[name] = obj(p, name, moved(name, at), base if name == 'shield' else made['shield'])
    mm = made[name].modifiers.new('d', 'DECIMATE')
    mm.ratio = 0.5 if name != 'shield' else 0.7
    bpy.context.view_layer.objects.active = made[name]
    bpy.ops.object.modifier_apply(modifier=mm.name)
for name, (d, wx, s, y0, y1) in doors.items():
    p = Part()
    x = s * (wx + 0.1)
    for y in (y0 + 0.06, y1 - 0.06):
        p.box((x, y, (ZD[0] + ZD[1]) / 2), (0.05, 0.09, ZD[1] - ZD[0] - 0.08), copper)
    for z in (ZD[0] + 0.08, 2.75, ZD[1] - 0.08):
        p.box((x, (y0 + y1) / 2, z), (0.05, y1 - y0 - 0.1, 0.09), copper)
    for y in (y0 + 0.06, y1 - 0.06):
        for z in (ZD[0] + 0.08, ZD[1] - 0.08):
            p.cyl((x, y, z), (x + s * 0.06, y, z), 0.04, gold, 8)
    obj(p, 'shield_door_' + name[-1], d.matrix_world.translation, d)

# --- точки ------------------------------------------------------------------
tail = E('tailgate', (0, BY, TZ[0]), base)
for name, M in POINTS.items():
    e = add_object(objs, f'{K}.{name}')
    e.empty_display_size = 0.15
    e.matrix_world = M
    at = e.matrix_world.translation.copy()
    if name in ('light_l', 'light_r'):
        at.y = -3.45
    if name == 'light_bar':
        at = Vector((0, -2.75, 4.15))
    if name in ('enter_l', 'enter_r', 'use'):
        at.x = math.copysign(2.25, at.x)
    bpy.context.view_layer.update()
    loc, rot, sc = M.decompose()
    e.matrix_world = Matrix.LocRotScale(at, rot, sc)
    adopt(e, root)

bpy.context.view_layer.update()
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
print('NODES', {o.name.split('.', 1)[-1]: N.tris(o) for o in ms})
N.save(K)

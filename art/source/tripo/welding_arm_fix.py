"""Сварочный манипулятор: модель Tripo → Turntable → Arm_1 → Arm_2 → Arm_3 → Torch, Track_L/R и достройки по разбору 2026-12-13.
Вход art/concept/tripo/welding_arm/welding_arm.glb (finish.py); повторяемо.
Запуск: art/source/lib/brun.sh art/source/tripo/welding_arm_fix.py
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from machine_kit import Part, grille, join, fit
from station_parts import steel, add_object, origin, take, flatten, bisect

K = 'welding_arm'
objs = []


def adopt(o, parent):
    bpy.context.view_layer.update()
    w = o.matrix_world.copy()
    o.parent = parent
    o.matrix_parent_inverse = Matrix()
    o.matrix_basis = parent.matrix_world.inverted() @ w
    bpy.context.view_layer.update()


loaded = N.load(K)
iron = steel('arm_iron', (0.36, 0.31, 0.28))
wheel_steel = steel('arm_sprocket', (0.54, 0.47, 0.42))
dark = steel('arm_dark', (0.13, 0.11, 0.10))
slat = steel('arm_slat', (0.38, 0.31, 0.26))
chrome = steel('arm_chrome', (0.66, 0.62, 0.58))

body = max((o for o in loaded.values() if o.type == 'MESH'), key=N.tris)
world = body.matrix_world.copy()
body.parent = None
body.matrix_world = world
flatten(body)
for o in list(bpy.context.scene.objects):
    if o is not body:
        bpy.data.objects.remove(o)
body.name = body.data.name = f'{K}.base'
bpy.context.view_layer.update()


def hit(frm, d):
    ok, p, _, _ = body.ray_cast(Vector(frm), Vector(d))
    return p if ok else None


# опорные поверхности по целой модели, до разборки
back = {}


def back_y(x, z):
    k = (round(x, 3), round(z, 3))
    if k not in back:
        p = hit((x, 4, z), (0, -1, 0))
        back[k] = p.y if p and p.y > 1.2 else 1.42
    return back[k]


rear = grille(objs, f'{K}.grille', back_y, 0.0, 0.335, 0.6, 0.27, 5, (iron, dark, slat))
face = {}
for s in (-1, 1):
    p = hit((s * 3, 1.08, 0.235), (-s, 0, 0))
    face[s] = abs(p.x) if p else 0.68

# --- суставы на виде сбоку (y, z) --------------------------------------------
J1, J2, J3, J4, TIP = (0.02, 0.9), (0.41, 1.61), (-0.31, 2.03), (-0.93, 1.36), (-1.5, 0.8)


def seg(c, a, b):
    a, b, p = Vector(a), Vector(b), Vector((c.y, c.z))
    t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
    return (p - a - (b - a) * t).length


def disc(c, j, r):
    return math.hypot(c.y - j[0], c.z - j[1]) < r


def owner(c):
    if c.z < 0.53 and abs(c.x) > 0.47:
        return 'Track_L' if c.x < 0 else 'Track_R'
    table = c.z > 0.6 and math.hypot(c.x + 0.05, c.y - 0.36) < 0.43
    if not (table or (c.z > 0.74 and c.y < 0.95)):
        return None
    for name, j, r in (('Torch', J4, 0.135), ('Arm_3', J3, 0.165), ('Arm_2', J2, 0.18), ('Arm_1', J1, 0.165)):
        if disc(c, j, r):
            return name
    if c.z < 0.8 or (seg(c, (0.3, 0.8), (0.47, 1.1)) < 0.12 and c.y > 0.2):   # кронштейн и гильза цилиндра
        return 'Turntable'
    d = {'Arm_1': seg(c, J1, J2), 'Arm_2': seg(c, J2, J3), 'Arm_3': seg(c, J3, J4), 'Torch': seg(c, J4, TIP)}
    return min(d, key=d.get)


# ровный срез под поворотным столом
bisect(body, 2, 0.6, (-0.55, 0.45, -0.1, 0.82, 0.5, 0.72))
# шток цилиндра заново: прежний рвался на границе узлов при повороте первого звена
ROD = ((0.35, 0.91), (0.575, 1.31))
rod_faces = [p.center.copy() for p in body.data.polygons if seg(p.center, (0.485, 1.14), (0.55, 1.25)) < 0.085
             and p.center.y > 0.4 and not disc(p.center, J2, 0.18) and abs(p.center.x) < 0.14]
RX = (min(c.x for c in rod_faces) + max(c.x for c in rod_faces)) / 2
bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda c: seg(c, (0.485, 1.14), (0.55, 1.25)) < 0.085 and c.y > 0.4
                                                  and not disc(c, J2, 0.18) and abs(c.x - RX) < 0.08 and seg(c, J1, J2) > 0.12)(f.calc_center_median())],
                 context='FACES')
bm.to_mesh(body.data)
bm.free()

who = {}
for p in body.data.polygons:
    who[p.index] = owner(p.center)
tag = body.data.attributes.new('owner', 'INT', 'FACE')
names = ['Track_L', 'Track_R', 'Turntable', 'Arm_1', 'Arm_2', 'Arm_3', 'Torch']
for i, n in who.items():
    tag.data[i].value = names.index(n) + 1 if n else 0
parts = {}
for k, name in enumerate(names):
    bm = bmesh.new()
    bm.from_mesh(body.data)
    layer = bm.faces.layers.int['owner']
    chosen = {f.index for f in bm.faces if f[layer] == k + 1}
    bm.free()
    parts[name] = take(objs, body, f'{K}.{name}', chosen)

# начала координат — оси поворота
AXIS = {'Turntable': (-0.05, 0.36, 0.62), 'Arm_1': (-0.04, *J1), 'Arm_2': (-0.05, *J2), 'Arm_3': (-0.1, *J3),
        'Torch': (-0.13, *J4), 'Track_L': (-0.62, 0.56, 0.26), 'Track_R': (0.62, 0.56, 0.26)}

# --- ведущие зубчатые колёса на задних концах гусениц ------------------------
for s, name in ((-1, 'Track_L'), (1, 'Track_R')):
    c = Vector((s * (face[s] - 0.005), 1.08, 0.245))
    a = Vector((s, 0, 0))
    p = Part()
    p.revolve(c, a, [(0, 0.178), (0.05, 0.178), (0.05, 0.165), (0.058, 0.165)], wheel_steel, 24, smooth=False)
    for i in range(12):
        t = i * math.tau / 12
        out = Vector((0, math.cos(t), math.sin(t)))
        R = Matrix((a, out.cross(a), out)).transposed().to_4x4()
        p.box(c + a * 0.028 + out * 0.192, (0.05, 0.048, 0.05), wheel_steel, R, 0.01)
    for i in range(5):
        t = i * math.tau / 5 + 0.3
        q = c + a * 0.056 + Vector((0, math.cos(t), math.sin(t))) * 0.112
        p.revolve(q, a, [(0, 0.034), (0.006, 0.034)], dark, 10, smooth=False)
    p.revolve(c + a * 0.055, a, [(0, 0.062), (0.035, 0.055), (0.05, 0.03), (0.05, 0)], iron, 14, smooth=False)
    sp = p.build(objs, f'{K}.sprocket')
    join(objs, parts[name], sp)

p = Part()
p.cyl((RX, *ROD[0]), (RX, *ROD[1]), 0.045, chrome, 16)
p.cyl((RX, 0.54, 1.245), (RX, 0.575, 1.31), 0.07, iron, 14)
p.cyl((RX - 0.085, 0.578, 1.315), (RX + 0.085, 0.578, 1.315), 0.05, iron, 12)
join(objs, parts['Arm_1'], p.build(objs, f'{K}.rod'))
p = Part()
d = Vector((0, ROD[1][0] - ROD[0][0], ROD[1][1] - ROD[0][1])).normalized()
top = Vector((RX, 0.468, 1.118))
p.revolve(top, d, [(-0.05, 0.085), (0.012, 0.085), (0.03, 0.055), (0.03, 0)], iron, 16, smooth=False)
join(objs, parts['Turntable'], p.build(objs, f'{K}.gland'))

for name, at in AXIS.items():
    origin(parts[name], at)

# --- корень -------------------------------------------------------------------
root = add_object(objs, K)
bpy.context.view_layer.update()
body.parent = root
bpy.context.view_layer.update()
join(objs, body, rear)
for child, parent in (('Track_L', None), ('Track_R', None), ('Turntable', None), ('Arm_1', 'Turntable'),
                      ('Arm_2', 'Arm_1'), ('Arm_3', 'Arm_2'), ('Torch', 'Arm_3')):
    adopt(parts[child], parts[parent] if parent else body)

bpy.context.view_layer.update()
for o in bpy.context.scene.objects:
    if o.type == 'MESH' and 'owner' in o.data.attributes:
        o.data.attributes.remove(o.data.attributes['owner'])
print('NODES', {o.name.split('.', 1)[-1]: N.tris(o) for o in bpy.context.scene.objects if o.type == 'MESH'})
fit(10000)   # лимит faces.py для machine
N.save(K)

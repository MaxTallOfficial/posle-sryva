"""Багги: модель Tripo → узлы и достройки по разбору 2026-12-13 (бензиновый мотор, коробка, цепь, сплошная ось).
Вход art/concept/tripo/veh_buggy/veh_buggy.glb (finish.py), пустышки — из прежней выгрузки; повторяемо.
Запуск: art/source/lib/brun.sh art/source/tripo/veh_buggy_fix.py
"""
import bpy, bmesh, math, os, sys, tempfile
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from machine_kit import Part, pinned, thin
from station_parts import steel, add_object, origin, take, flatten

K = 'veh_buggy'
OLD_REV = 'b07a6ea'
objs = []


def adopt(o, parent):
    bpy.context.view_layer.update()
    w = o.matrix_world.copy()
    o.parent = parent
    o.matrix_parent_inverse = Matrix()
    o.matrix_basis = parent.matrix_world.inverted() @ w
    bpy.context.view_layer.update()


def E(name, at, parent):
    o = add_object(objs, f'{K}.{name}')
    o.empty_display_size = 0.15
    o.matrix_world = Matrix.Translation(Vector(at))
    adopt(o, parent)
    return o


def obj(part, name, at, parent):
    o = part.build(objs, f'{K}.{name}', at)
    adopt(o, parent)
    return o


# --- пустышки прежней выгрузки ----------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=pinned(OLD_REV, 'art/export/veh_buggy.glb', os.path.join(tempfile.mkdtemp(), 'old.glb')))
bpy.context.view_layer.update()
POINTS = {o.name.split('.', 1)[-1]: o.matrix_world.copy() for o in bpy.context.scene.objects
          if o.type == 'EMPTY' and o.name.split('.', 1)[-1] in ('enter_l', 'enter_r', 'exhaust', 'fx_dust_l', 'fx_dust_r', 'fx_smoke',
                                                               'light_l', 'light_r', 'seat', 'seat_2', 'trunk', 'use')}

loaded = N.load(K)
frame = steel('buggy_frame', (0.52, 0.46, 0.41))
iron = steel('buggy_iron', (0.33, 0.29, 0.27))
fin = steel('buggy_fin', (0.45, 0.41, 0.38))
black = steel('buggy_black', (0.17, 0.15, 0.14))
grey = steel('buggy_grey', (0.56, 0.54, 0.52))
dural = steel('buggy_tank', (0.60, 0.55, 0.50))

body = max((o for o in loaded.values() if o.type == 'MESH'), key=N.tris)
world = body.matrix_world.copy()
body.parent = None
body.matrix_world = world
flatten(body)
for o in list(bpy.context.scene.objects):
    if o is not body:
        bpy.data.objects.remove(o)
body.name = body.data.name = f'{K}.base'


def drop(pick):
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if pick(f.calc_center_median())], context='FACES')
    bm.to_mesh(body.data)
    bm.free()


def near(c, a, b, r, z0, z1):
    """Точка c не дальше r от отрезка a-b на виде сверху и по высоте z0..z1."""
    if not z0 < c.z < z1:
        return False
    a, b, p = Vector((*a, 0)), Vector((*b, 0)), Vector((c.x, c.y, 0))
    t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
    return (p - a - (b - a) * t).length < r


thin(body, 0.69)

# --- колёса ------------------------------------------------------------------
W = {'fl': (-1.06, -1.65, 0.45, 0.47), 'fr': (0.99, -1.65, 0.45, 0.47),
     'rl': (-1.14, 1.07, 0.49, 0.5), 'rr': (1.09, 1.07, 0.49, 0.5)}
wheels = {}
for key, (x, y, z, r) in W.items():
    s = 1 if x > 0 else -1
    lim = 0.86 if y < 0 else 0.9
    w = take(objs, body, f'{K}.wheel_{key}',
             lambda f, s=s, y=y, z=z, r=r, lim=lim: (lambda c: c.x * s > lim and math.hypot(c.y - y, c.z - z) < r)(f.calc_center_median()))
    origin(w, (x, y, z))
    wheels[key] = w

drop(lambda c: abs(c.x) > 0.93 and 0.35 < c.y < 1.78 and c.z < 1.08)            # крошки от задних колёс

# --- руль и поперечная тяга ---------------------------------------------------
steering = take(objs, body, f'{K}.steering',
                lambda f: (lambda c: math.hypot(c.x, c.z - 1.28) < 0.38 and -1.08 < c.y < -0.76)(f.calc_center_median()))
origin(steering, (0, -0.93, 1.28))
tie = take(objs, body, f'{K}.tie_rod',
           lambda f: (lambda c: 0.09 < abs(c.x) < 0.66 and -1.92 < c.y < -1.68 and 0.34 < c.z < 0.49)(f.calc_center_median()))
origin(tie, (0, -1.77, 0.42))

# --- передние рычаги -----------------------------------------------------------
ARMS_F = {'fl': ((-0.69, -1.25), (-0.73, -1.66)), 'fr': ((0.38, -1.46), (0.70, -1.72))}
arms = {}
for key, (a, b) in ARMS_F.items():
    arm = take(objs, body, f'{K}.arm_{key}', lambda f, a=a, b=b: near(f.calc_center_median(), a, b, 0.11, 0.3, 0.58))
    origin(arm, (*a, 0.45))
    arms[key] = arm

# --- прочь: задние тяги, моторы с сервоприводами, валы, конец пола ------------------
drop(lambda c: near(c, (-0.72, 0.24), (-0.99, 0.66), 0.15, 0.24, 0.7) or near(c, (0.72, 0.24), (0.99, 0.66), 0.15, 0.24, 0.7))
drop(lambda c: abs(c.x) < 0.45 and 0.52 < c.y < 1.84 and 0.47 < c.z < 1.04)          # моторы
drop(lambda c: 0.3 < abs(c.x) < 0.98 and 0.9 < c.y < 1.22 and 0.5 < c.z < 0.8)       # валы (и низ двух ног корзины)
drop(lambda c: abs(c.x) < 0.42 and 1.2 < c.y < 1.84 and c.z < 0.54)                  # пол перед осью

# --- корень ---------------------------------------------------------------------
root = add_object(objs, K)
bpy.context.view_layer.update()
body.parent = root
bpy.context.view_layer.update()
for o in (steering, tie, *arms.values()):
    adopt(o, body)
for key in ('fl', 'fr'):
    x, y, z, _ = W[key]
    steer = E(f'steer_{key}', (x, y, z), body)
    adopt(wheels[key], steer)

AY, AZ = 1.38, 0.5                                        # новая задняя ось: колёса сдвинуты назад, за коробку
for key in ('rl', 'rr'):
    wheels[key].matrix_world.translation += Vector((0, AY - W[key][1], 0))
    adopt(wheels[key], body)

# --- достройки ----------------------------------------------------------------------
p = Part()
# ноги корзины вместо срезанных вместе с валами
for s in (-1, 1):
    p.cyl((s * 0.52, 1.05, 0.46), (s * 0.52, 1.05, 1.14), 0.055, frame, 12)
# плоский бак с крышкой между сиденьем и двигателем, шланг
p.box((0, 0.555, 0.72), (0.66, 0.14, 0.42), dural, bevel=0.04)
p.revolve((-0.2, 0.555, 0.92), (0, 0, 1), [(0, 0.055), (0.04, 0.055), (0.04, 0.075), (0.09, 0.075), (0.1, 0)], iron, 14, smooth=False)
for s in (-1, 1):
    p.box((s * 0.24, 0.55, 0.49), (0.08, 0.14, 0.08), iron, bevel=0.012)
p.tube([(0.24, 0.6, 0.56), (0.31, 0.68, 0.56), (0.3, 0.78, 0.64), (0.19, 0.8, 0.66)], 0.025, black, 8, steps=4)
# двигатель: картер и ребристый цилиндр
p.box((-0.01, 0.81, 0.6), (0.42, 0.3, 0.24), iron, bevel=0.05)
p.cyl((-0.01, 0.81, 0.7), (-0.01, 0.81, 1.0), 0.105, iron, 16)
for i in range(6):
    z = 0.745 + i * 0.044
    p.box((-0.01, 0.81, z), (0.34, 0.27, 0.018), fin, bevel=0.006)
p.box((-0.01, 0.81, 1.015), (0.22, 0.2, 0.05), iron, bevel=0.018)
p.cyl((-0.01, 0.81, 1.04), (-0.01, 0.81, 1.085), 0.028, grey, 8)
p.revolve((-0.22, 0.81, 0.6), (-1, 0, 0), [(0, 0.1), (0.05, 0.1), (0.07, 0.05), (0.07, 0)], fin, 16, smooth=False)
for s in (-1, 1):
    p.box((s * 0.17, 0.81, 0.485), (0.1, 0.34, 0.05), iron, bevel=0.01)
# выхлоп назад
p.tube([(-0.13, 0.9, 0.86), (-0.3, 0.98, 0.86), (-0.34, 1.2, 0.74), (-0.34, 1.62, 0.66), (-0.34, 1.98, 0.66)], 0.045, black, 10, steps=4)
p.cyl((-0.34, 1.9, 0.66), (-0.34, 2.08, 0.66), 0.062, iron, 12)
# коробка за двигателем
p.box((0.01, 1.06, 0.66), (0.38, 0.22, 0.28), fin, bevel=0.05)
p.cyl((0.18, 1.06, 0.7), (0.33, 1.06, 0.7), 0.04, grey, 10)
p.box((0.01, 1.06, 0.49), (0.3, 0.18, 0.07), iron, bevel=0.01)
# подшипники оси на раме
for s in (-1, 1):
    p.box((s * 0.6, AY, 0.47), (0.16, 0.2, 0.15), frame, bevel=0.03)
# лонжероны там, где сняты прежние задние тяги
for s in (-1, 1):
    p.bar((s * 0.665, -0.1, 0.45), (s * 0.64, 0.98, 0.45), 0.11, 0.1, frame, 0.018)
# косынки с двумя болтами: четыре ноги дуги и четыре ноги корзины
for x, y in ((0.70, -0.94), (0.69, -0.14), (0.52, 1.05), (0.51, 1.94)):
    for s in (-1, 1):
        p.box((s * (x + 0.05), y, 0.545), (0.09, 0.24, 0.13), grey, bevel=0.016)
        for dy in (-0.065, 0.065):
            p.revolve((s * (x + 0.095), y + dy, 0.545), (s, 0, 0), [(0, 0.028), (0.03, 0.022)], iron, 8)
obj(p, 'Details', (0, 0, 0), body)

# задние рычаги
for key, s in (('rl', -1), ('rr', 1)):
    piv, hub = Vector((s * 0.68, 0.34, 0.45)), Vector((s * 0.8, AY, AZ - 0.03))
    p = Part()
    p.bar(piv, hub, 0.11, 0.1, frame, 0.02)
    p.cyl(piv - Vector((0.09, 0, 0)), piv + Vector((0.09, 0, 0)), 0.075, iron, 12)
    p.cyl(hub - Vector((0.07, 0, 0)), hub + Vector((0.07, 0, 0)), 0.1, iron, 14)
    arms[key] = obj(p, f'arm_{key}', piv, body)

# пружины на каждом рычаге
def spring(p, a, b, r=0.065, turns=5):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    v = d.cross(u)
    n = turns * 8
    path = [a + (b - a) * (0.08 + 0.84 * i / n) + (u * math.cos(i / 8 * math.tau) + v * math.sin(i / 8 * math.tau)) * r
            for i in range(n + 1)]
    p.tube(path, 0.015, grey, 5, smooth_path=False)
    p.cyl(a, b, 0.024, iron, 8)
    p.cyl(a, a + d * 0.07, r * 1.1, iron, 12)
    p.cyl(b - d * 0.07, b, r * 1.1, iron, 12)


SPRINGS = {'fl': ((-0.72, -1.5, 0.5), (-0.66, -1.16, 0.86)), 'fr': ((0.57, -1.61, 0.5), (0.46, -1.26, 0.86)),
           'rl': ((-0.775, 1.12, 0.52), (-0.66, 0.78, 0.98)), 'rr': ((0.775, 1.12, 0.52), (0.66, 0.78, 0.98))}
for key, (low, top) in SPRINGS.items():
    p = Part()
    spring(p, low, top)
    m = p.build(objs, f'{K}.spring_{key}', Vector(low))
    adopt(m, arms[key])
    p = Part()
    p.box(Vector(top) + Vector((0, 0, 0.02)), (0.12, 0.12, 0.08), frame, bevel=0.015)
    p.bar((math.copysign(0.66, top[0]), top[1], top[2] + 0.02), Vector(top) + Vector((0, 0, 0.02)), 0.07, 0.06, frame, 0.01)
    if key[0] == 'f':                                       # стойка кронштейна от рамы
        p.cyl((math.copysign(0.5 if key == 'fl' else 0.42, top[0]), top[1] + 0.04, 0.45),
              (top[0], top[1], top[2]), 0.028, frame, 8)
    m = p.build(objs, f'{K}.bracket_{key}')
    adopt(m, body)

# задняя сплошная ось с большой звёздочкой
CX = 0.3
BIG, SMALL = (AY, AZ, 0.19), (1.06, 0.70, 0.095)


def sprocket(p, x, y, z, r, teeth, m):
    p.revolve((x - 0.028, y, z), (1, 0, 0), [(0, r * 0.92), (0.056, r * 0.92)], m, teeth * 2, smooth=False)
    for i in range(teeth):
        t = i * math.tau / teeth
        out = Vector((0, math.cos(t), math.sin(t)))
        R = Matrix((Vector((1, 0, 0)), out.cross(Vector((1, 0, 0))), out)).transposed().to_4x4()
        p.box(Vector((x, y, z)) + out * r * 0.98, (0.03, r * 0.17, r * 0.2), m, R)
    p.revolve((x - 0.045, y, z), (1, 0, 0), [(0, r * 0.32), (0.09, r * 0.32)], iron, 12, smooth=False)
    for i in range(5):
        t = i * math.tau / 5
        q = Vector((x + 0.028, y + math.cos(t) * r * 0.6, z + math.sin(t) * r * 0.6))
        p.revolve(q, (1, 0, 0), [(0, r * 0.11), (0.006, r * 0.11)], black, 8, smooth=False)


p = Part()
p.cyl((-1.04, AY, AZ), (1.0, AY, AZ), 0.055, fin, 16)
for s in (-1, 1):
    p.cyl((s * 0.86, AY, AZ), (s * 0.95, AY, AZ), 0.095, iron, 14)
sprocket(p, CX, *BIG, 18, frame)
obj(p, 'rear_axle', (0, AY, AZ), body)
p = Part()
sprocket(p, CX, *SMALL, 10, frame)
obj(p, 'sprocket_out', (CX, SMALL[0], SMALL[1]), body)

# цепь: две внешние касательные и дуги
(y1, z1, r1), (y2, z2, r2) = SMALL, BIG
d = math.hypot(y2 - y1, z2 - z1)
base_a = math.atan2(z2 - z1, y2 - y1)
off = math.acos((r1 - r2) / d)


def arc(cy, cz, r, a0, a1, n=24):
    return [Vector((CX, cy + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


path = arc(y1, z1, r1 + 0.012, base_a + off, base_a + math.tau - off) + arc(y2, z2, r2 + 0.012, base_a - off, base_a + off)
path.append(path[0])
length = [0.0]
for a, b in zip(path, path[1:]):
    length.append(length[-1] + (b - a).length)


def at(s):
    s %= length[-1]
    i = next(i for i in range(len(path) - 1) if length[i + 1] >= s)
    return path[i].lerp(path[i + 1], (s - length[i]) / max(1e-6, length[i + 1] - length[i]))


p = Part()
links = int(length[-1] / 0.055) // 2 * 2
step = length[-1] / links
for i in range(links):
    a, b = at(i * step), at((i + 1) * step)
    p.bar(a - (b - a) * 0.08, b + (b - a) * 0.08, 0.052 if i % 2 else 0.034, 0.02, black, up=(1, 0, 0))
obj(p, 'chain', (CX, (y1 + y2) / 2, (z1 + z2) / 2), body)

# --- точки -------------------------------------------------------------------------
for name, M in POINTS.items():
    e = add_object(objs, f'{K}.{name}')
    e.empty_display_size = 0.15
    loc, rot, sc = M.decompose()
    if name == 'exhaust':
        loc = Vector((-0.34, 2.12, 0.66))
    if name == 'fx_smoke':
        loc = Vector((0, 0.81, 1.15))
    e.matrix_world = Matrix.LocRotScale(loc, rot, sc)
    adopt(e, root)

bpy.context.view_layer.update()
print('NODES', {o.name.split('.', 1)[-1]: N.tris(o) for o in bpy.context.scene.objects if o.type == 'MESH'})
N.save(K)

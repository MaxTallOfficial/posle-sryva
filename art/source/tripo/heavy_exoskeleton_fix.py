"""Тяжёлый экзоскелет: модель Tripo → Rig (arm_l/r, leg_l/r), Lamp и достройки по разбору 2026-12-13
(четыре шланга к цилиндрам, кабели предплечий, решётка на задней плите).
Вход art/concept/tripo/heavy_exoskeleton/heavy_exoskeleton.glb (finish.py); повторяемо.
Запуск: art/source/lib/brun.sh art/source/tripo/heavy_exoskeleton_fix.py
"""
import bpy, math, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from machine_kit import Part, grille, join, thin
from station_parts import steel, add_object, origin, take, flatten, bisect

K = 'heavy_exoskeleton'
objs = []

loaded = N.load(K)
hose = steel('exo_hose', (0.17, 0.14, 0.13))
fit = steel('exo_fitting', (0.50, 0.44, 0.40))
frame = steel('exo_frame', (0.33, 0.27, 0.23))
dark = steel('exo_dark', (0.10, 0.08, 0.07))
slat = steel('exo_slat', (0.42, 0.34, 0.28))

body = max((o for o in loaded.values() if o.type == 'MESH'), key=N.tris)
world = body.matrix_world.copy()
body.parent = None
body.matrix_world = world
flatten(body)
for o in list(bpy.context.scene.objects):
    if o is not body:
        bpy.data.objects.remove(o)
body.name = body.data.name = f'{K}.base'
thin(body, 0.49)
bpy.context.view_layer.update()


def hit(frm, d):
    ok, p, _, _ = body.ray_cast(Vector(frm), Vector(d))
    return p if ok else None


# --- шланги, кабели и решётка: по целой модели, до разборки --------------------
def hoses(points):
    p = Part()
    p.tube(points, 0.034, hose, 7, 4)
    for a, b in ((points[0], points[1]), (points[-1], points[-2])):
        a = Vector(a)
        d = (Vector(b) - a).normalized()
        p.cyl(a - d * 0.015, a + d * 0.06, 0.048, fit, 8)
    return p


h = []
for pts in (
    [(-0.17, 0.5, 2.02), (-0.5, 0.56, 1.78), (-0.86, 0.38, 1.66), (-1.08, 0.14, 1.84), (-1.08, -0.11, 1.74)],
    [(0.42, 0.52, 2.0), (0.62, 0.55, 1.72), (0.86, 0.36, 1.62), (1.02, 0.2, 1.82), (1.02, 0.02, 1.71)],
    [(-0.12, 0.3, 1.55), (-0.34, 0.42, 1.2), (-0.7, 0.24, 1.02), (-0.72, -0.16, 1.1), (-0.53, -0.31, 0.93)],
    [(0.2, 0.3, 1.55), (0.38, 0.42, 1.2), (0.54, 0.22, 1.02), (0.52, -0.18, 1.1), (0.3, -0.31, 0.93)],
):
    h.append(hoses(pts).build(objs, f'{K}.hose{len(h)}'))

cables = []
for track in (((-1.03, 1.5), (-1.0, 1.39), (-1.02, 1.27), (-1.05, 1.16), (-1.06, 1.09)),
              ((0.98, 1.48), (0.96, 1.37), (0.96, 1.26), (0.95, 1.15), (0.93, 1.07))):
    pts = []
    for i, (x, z) in enumerate(track):
        q = hit((x, -3, z), (0, 1, 0))
        y = q.y if q else pts[-1][1]
        pts.append((x, y - (0.012 if i in (0, len(track) - 1) else 0.04), z))
    p = Part()
    p.tube(pts, 0.014, hose, 5, 4)
    for end in (pts[0], pts[-1]):
        e = Vector(end)
        p.cyl(e + Vector((0, -0.016, 0)), e + Vector((0, 0.04, 0)), 0.026, fit, 8)
    cables.append(p.build(objs, f'{K}.cable{len(cables)}'))


def back_y(x, z):
    p = hit((x, 4, z), (0, -1, 0))
    return p.y if p and p.y > 0.6 else 0.74


rear = grille(objs, f'{K}.grille', back_y, 0.15, 2.19, 0.54, 0.36, 5, (frame, dark, slat))


# --- разборка -------------------------------------------------------------------
def limb(c):
    x, y, z = c
    if z > 2.32 and y < 0.02 and -0.36 < x < 0.18:
        return 'Lamp'
    if (x < -0.67 and z < 2.12) or (x < -0.8 and z < 2.3 and y < 0.34):
        if z > 1.19 or x < -0.81:
            return 'arm_l'
    if (x > 0.56 and z < 2.02) or (x > 0.69 and z < 2.3 and y < 0.34):
        if z > 1.19 or x > 0.56:
            return 'arm_r'
    if y < 0.3 and (z < 1.3 or (z < 1.45 and (x < -0.5 or x > 0.32))):
        if x < -0.37:
            return 'leg_l'
        if x > 0.17:
            return 'leg_r'
    return None


# ровные срезы по осям суставов
for axis, at, b in ((0, -0.67, (-0.9, -0.5, -0.9, 0.35, 1.7, 2.15)), (0, 0.56, (0.4, 0.8, -0.9, 0.35, 1.7, 2.05)),
                    (0, -0.37, (-0.5, -0.25, -0.7, 0.3, 0.9, 1.45)), (0, 0.17, (0.05, 0.3, -0.7, 0.3, 0.9, 1.45)),
                    (2, 2.32, (-0.4, 0.2, -0.4, 0.05, 2.2, 2.45))):
    bisect(body, axis, at, b)
who = [limb(p.center) for p in body.data.polygons]
parts, left = {}, list(range(len(who)))
for name in ('Lamp', 'arm_l', 'arm_r', 'leg_l', 'leg_r'):
    chosen = {i for i, k in enumerate(left) if who[k] == name}
    left = [k for i, k in enumerate(left) if i not in chosen]
    parts[name] = take(objs, body, f'{K}.{name}', chosen)

join(objs, parts['arm_l'], cables[0])
join(objs, parts['arm_r'], cables[1])
join(objs, body, rear, *h)
for name, at in (('Lamp', (-0.09, -0.09, 2.32)), ('arm_l', (-0.68, 0.04, 2.04)), ('arm_r', (0.57, 0.04, 1.99)),
                 ('leg_l', (-0.45, 0.02, 1.27)), ('leg_r', (0.23, 0.02, 1.27))):
    origin(parts[name], at)

root = add_object(objs, K)
rig = add_object(objs, f'{K}.Rig')
bpy.context.view_layer.update()
rig.parent = root
for o in (body, parts['Lamp']):
    w = o.matrix_world.copy()
    o.parent = root
    o.matrix_world = w
for name in ('arm_l', 'arm_r', 'leg_l', 'leg_r'):
    w = parts[name].matrix_world.copy()
    parts[name].parent = rig
    parts[name].matrix_world = w
bpy.context.view_layer.update()
print('NODES', {o.name.split('.', 1)[-1]: N.tris(o) for o in bpy.context.scene.objects if o.type == 'MESH'})
N.save(K)

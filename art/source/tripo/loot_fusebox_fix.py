"""Щиток: выровнять, короб 0,6 × 0,75 (с трубами 1,0), глубина 0,25 с плоской задней стенкой, дверца `door`.

art/source/lib/brun.sh art/source/tripo/loot_fusebox_fix.py IN.glb OUT.glb   (после finish.py)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import loot_kit as k

body, out = k.load()
k.straighten(body)
k.ground(body)

# короб расширяется вставками между значком и ручкой / петлями: значок, ручка и петли не растягиваются;
# по высоте короб 0,75, трубы по 0,125 (у нижней убран прямой отрезок)
for v in body.data.vertices:
    x, y, z = v.co
    x -= 0.008
    x += 0.066 * np.interp(x, [-0.155, -0.115, 0.098, 0.130], [-1, 0, 0, 1])
    y -= 0.0375 * (np.clip(z, 0.18, 0.87) - 0.5)  # передняя стенка заваливалась на 2°
    z = np.interp(z, [0, 0.09, 0.148, 0.183, 0.863, 0.994], [0, 0.09, 0.092, 0.125, 0.875, 1.0])
    v.co = (x, y, z)
body.data.update()

front = [f for f in body.data.polygons if f.normal.y < -0.9]
face = float(np.median([f.center.y for f in front if abs(f.center.x) < 0.1 and 0.25 < f.center.z < 0.42]))
wall = float(np.median([f.center.y for f in front if 0.16 < abs(f.center.x) < 0.27 and 0.846 < f.center.z < 0.874]))
cut = wall - 0.004
back = face + 0.25
print('DOOR face', round(face, 3), 'box front', round(wall, 3))

# задняя стенка: всё дальше 0,25 от дверцы срезано, дыры (короб и обе трубы) затянуты плоскостью
k.bisect(body, (0, back, 0), (0, 1, 0), clear='outer')
paint = k.Paint('loot_fusebox', {'metal': k.sample(body, lambda c, n: abs(n.x) > 0.9 and 0.2 < c.z < 0.8),
                                 'inside': (0.075, 0.065, 0.06)})
body.data.materials.append(paint.mat)
bm = bmesh.new()
bm.from_mesh(body.data)
rim = [e for e in bm.edges if e.is_boundary and all(abs(v.co.y - back) < 1e-4 for v in e.verts)]
filled = bmesh.ops.holes_fill(bm, edges=rim, sides=0)['faces']
uv = bm.loops.layers.uv.active
for f in filled:
    f.material_index = 1
    for loop in f.loops:
        loop[uv].uv = paint.uv('metal', loop.vert.co.x + 0.5, loop.vert.co.z)
bm.to_mesh(body.data)
bm.free()

# дверца — выступающая плита перед передней стенкой вместе с ручкой и петлями
k.bisect(body, (0, cut, 0), (0, 1, 0), only=lambda f: 0.12 < f.calc_center_median().z < 0.88)
door = k.take(body, lambda c, n: c.y < cut and 0.13 < c.z < 0.87, 'door')
p = k.coords(door)
slab = p[np.abs(p[:, 1] - cut) < 1e-4]
x0, z0 = slab[:, 0].min(), slab[:, 2].min()
x1, z1 = slab[:, 0].max(), slab[:, 2].max()
print('DOOR rect', round(float(x0), 3), round(float(x1), 3), round(float(z0), 3), round(float(z1), 3))

# изнанка дверцы — ровно по контуру среза (прямоугольник по крайним точкам торчал бы за дверцей)
door.data.materials.append(paint.mat)
bm = bmesh.new()
bm.from_mesh(door.data)
rim = [e for e in bm.edges if e.is_boundary and all(abs(v.co.y - cut) < 1e-4 for v in e.verts)]
uv = bm.loops.layers.uv.active
for f in bmesh.ops.holes_fill(bm, edges=rim, sides=0)['faces']:
    f.material_index = len(door.data.materials) - 1
    for loop in f.loops:
        loop[uv].uv = paint.uv('inside', loop.vert.co.x + 0.5, loop.vert.co.z)
bm.to_mesh(door.data)
bm.free()
def walls(axis, sign):
    """Где стенка короба: по граням, смотрящим наружу вдоль оси."""
    return float(np.median([f.center[axis] for f in body.data.polygons if f.normal[axis] * sign > 0.9
                            and cut + 0.04 < f.center.y < back - 0.04 and f.center[axis] * sign > 0.2 * (1 + axis // 2)]))


left, right = walls(0, -1), walls(0, 1)
low = min(v.co.z for v in body.data.vertices if 0.15 < abs(v.co.x) < 0.3)
top = max(v.co.z for v in body.data.vertices if 0.15 < abs(v.co.x) < 0.3)
print('INFO walls', round(left, 3), round(right, 3), round(low, 3), round(top, 3))
hole = k.mesh('hole', k.box(paint, 'inside', (left + 0.045, cut + 0.002, low + 0.045), (right - 0.045, back - 0.012, top - 0.045),
                            skip=('-y',)), paint.mat)
hole.data.uv_layers[0].name = body.data.uv_layers[0].name
body = k.join([body, hole], 'Body')

shift = Matrix.Translation((0, -(face + back) / 2, 0))
body.data.transform(shift)
door.data.transform(shift)
k.pivot(door, Vector((float(x0), cut - (face + back) / 2, float(z0 + z1) / 2)))
k.save(out)

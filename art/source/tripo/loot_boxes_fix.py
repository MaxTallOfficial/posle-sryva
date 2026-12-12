"""Коробки: 0,6 × 0,5 × 0,75, верхняя повёрнута на 10°, открывается клапанами `flap_f/b/l/r`, внутри темно.

art/source/lib/brun.sh art/source/tripo/loot_boxes_fix.py IN.glb OUT.glb   (после finish.py)"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
import numpy as np
from mathutils import Matrix, Vector
import loot_kit as k

JOIN, TOP, CUT = 0.443, 0.747, 0.688   # верх нижней коробки, ровный верх верхней, срез крышки

body, out = k.load()
k.straighten(body)
k.ground(body)
lo, hi = k.bounds(body)
body.data.transform(Matrix.Diagonal((0.6 / (hi.x - lo.x), 0.5 / (hi.y - lo.y), 0.75 / (hi.z - lo.z), 1)))

paint = k.Paint('loot_boxes', {
    'inside': (0.085, 0.06, 0.04),
    'board': k.sample(body, lambda c, n: n.z > 0.9 and abs(c.x) > 0.06),
    'tape': k.sample(body, lambda c, n: n.y < -0.8 and abs(c.x) < 0.025 and 0.34 < c.z < 0.43)})

# верх: всё выше стыка — отдельно, крышка и стенки врозь
upper = body.copy()
upper.data = body.data.copy()
upper.name = 'upper'
k.bpy.context.scene.collection.objects.link(upper)
k.bisect(body, (0, 0, JOIN - 0.006), (0, 0, 1), clear='outer')
k.bisect(upper, (0, 0, JOIN + 0.006), (0, 0, 1), clear='inner')
k.bisect(upper, (0, 0, CUT), (0, 0, 1))
lid = k.take(upper, lambda c, n: c.z > CUT, 'lid')
rim = 0
for v in upper.data.vertices:
    if abs(v.co.z - CUT) < 1e-4:
        v.co.z, rim = TOP, rim + 1
x0, y0, _ = k.coords(upper).min(0)
x1, y1, _ = k.coords(upper).max(0)
x0, x1, y0, y1 = float(x0), float(x1), float(y0), float(y1)
print('INFO upper', [round(v, 3) for v in (x0, x1, y0, y1)], 'rim', rim)
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

# стенки верхней коробки снизу встают на нижнюю
for v in upper.data.vertices:
    if v.co.z < JOIN + 0.012:
        v.co.z = JOIN - 0.004

# верх нижней коробки, открывшийся после среза, — ровный картон со скотчем
bm = bmesh.new()
bm.from_mesh(body.data)
edges = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - (JOIN - 0.006)) < 1e-4 for v in e.verts)]
filled = bmesh.ops.holes_fill(bm, edges=edges, sides=0)['faces']
body.data.materials.append(paint.mat)
uv = bm.loops.layers.uv.active
for f in filled:
    f.material_index = 1
    for loop in f.loops:
        loop[uv].uv = paint.uv('board', (loop.vert.co.x + 0.3) / 0.6, (loop.vert.co.y + 0.25) / 0.5)
bm.to_mesh(body.data)
bm.free()
z = JOIN - 0.0045
tape = k.mesh('tape', [k.quad(paint, 'tape', (-0.031, -0.245, z), (0.031, -0.245, z), (0.031, 0.245, z), (-0.031, 0.245, z))],
              paint.mat)
inner = k.mesh('inner', k.box(paint, 'inside', (x0 + 0.02, y0 + 0.02, JOIN + 0.004), (x1 - 0.02, y1 - 0.02, TOP - 0.006),
                              skip=('+z',)), paint.mat)
for extra in (tape, inner):
    extra.data.uv_layers[0].name = body.data.uv_layers[0].name

# крышка: передний и задний клапаны — прежний верх, разрезанный по середине и выровненный
for v in lid.data.vertices:
    v.co.z = TOP + 0.002 + (v.co.z - CUT) * 0.02
k.bisect(lid, (0, cy, 0), (0, 1, 0))
front = k.take(lid, lambda c, n: c.y < cy, 'flap_f')
back = lid
back.name = 'flap_b'
# боковые клапаны короче и лежат под ними
zs = TOP - 0.004
side = {}
for name, a, b in (('flap_l', x0 + 0.004, x0 + 0.13), ('flap_r', x1 - 0.13, x1 - 0.004)):
    side[name] = k.mesh(name, [k.quad(paint, 'board', (a, y0 + 0.008, zs), (b, y0 + 0.008, zs),
                                      (b, y1 - 0.008, zs), (a, y1 - 0.008, zs))], paint.mat)

turn = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(10), 4, 'Z') @ Matrix.Translation((-cx, -cy, 0))
parts = {'flap_f': (front, (cx, y0, TOP)), 'flap_b': (back, (cx, y1, TOP)),
         'flap_l': (side['flap_l'], (x0, cy, zs)), 'flap_r': (side['flap_r'], (x1, cy, zs))}
for o in [upper, inner] + [p[0] for p in parts.values()]:
    o.data.transform(turn)
body = k.join([body, upper, tape, inner], 'Body')
for name, (o, at) in parts.items():
    o.name = name
    k.pivot(o, turn @ Vector(at), math.radians(10))
k.save(out)

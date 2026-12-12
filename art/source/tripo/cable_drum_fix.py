"""Катушка кабеля (cable_drum, в игре cable_reel): шесть витков заново, свободный конец спереди, отверстие с тёмной
втулкой, точка hit на конце кабеля ~0,6 м. Вход art/concept/tripo/cable_drum/cable_drum.glb (finish.py); повторяемо.
Запуск: art/source/lib/brun.sh art/source/tripo/cable_drum_fix.py
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from machine_kit import Part, join
from station_parts import steel

K, OUT = 'cable_drum', 'cable_reel'
loaded = N.load(K)
body = loaded['Body']
body.data.transform(body.matrix_world)
body.matrix_world = Matrix()
body.data.transform(Matrix.Diagonal((0.8 / (max(v.co.x for v in body.data.vertices) * 2), 1, 1, 1)))

C = Vector((0, 0, 0.65))
rad = lambda c: math.hypot(c.y, c.z - C.z)
bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
inner = min(abs(v.co.x) for v in bm.verts if rad(v.co) > 0.55 and v.co.z > C.z)
coil = [f for f in bm.faces if abs(f.calc_center_median().x) < inner - 0.012]
rim = sorted(rad(v.co) for f in coil for v in f.verts if v.co.z > C.z and abs(v.co.y) < 0.1)
outer = rim[int(len(rim) * 0.97)]
bmesh.ops.delete(bm, geom=coil, context='FACES')
bm.to_mesh(body.data)
bm.free()

copper = steel('cable_copper', (0.70, 0.38, 0.23))
cut = steel('cable_copper_cut', (0.82, 0.52, 0.34))
iron = steel('drum_dark', (0.14, 0.11, 0.09))
for m, metal, rough in ((copper, 0.35, 0.42), (cut, 0.35, 0.4)):
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Metallic'].default_value, b.inputs['Roughness'].default_value = metal, rough
r = inner / 6
R = outer - r
p = Part()
for i in range(6):
    x = -inner + r * (2 * i + 1)
    ring = [Vector((x, R * math.sin(t), C.z + R * math.cos(t))) for t in (k * math.tau / 20 for k in range(20))]
    rows = []
    for k, q in enumerate(ring):
        n = (q - Vector((x, 0, C.z))).normalized()
        rows.append([p.bm.verts.new(q + (n * math.cos(s) + Vector((1, 0, 0)) * math.sin(s)) * r * 1.02)
                     for s in (j * math.tau / 6 for j in range(6))])
    for a, b in zip(rows, rows[1:] + rows[:1]):
        for j in range(6):
            p.face([a[j], a[(j + 1) % 6], b[(j + 1) % 6], b[j]], copper, True)
p.cyl((-inner - 0.01, 0, C.z), (inner + 0.01, 0, C.z), R - r * 0.3, iron, 12)
p.cyl((-inner - 0.04, 0, C.z), (inner + 0.04, 0, C.z), 0.13, iron, 10)
# свободный конец: с третьего витка спереди вниз, над землёй
x, f = -inner + r * 5, -outer
path = [(x, f + r, 0.80), (x, f - 0.02, 0.70), (x, f - 0.07, 0.56), (x + 0.015, f - 0.06, 0.34), (x + 0.03, f - 0.08, 0.14)]
p.tube(path, r * 0.9, copper, 7, 3)
end = Vector(path[-1])
d = (end - Vector(path[-2])).normalized()
p.cyl(end - d * 0.01, end + d * 0.006, r * 0.93, cut, 7)
made = []
p.build(made, f'{K}.coil')
join(made, body, made[0])

root = bpy.data.objects[K]
root.name = OUT
e = bpy.data.objects.new('hit', None)
bpy.context.scene.collection.objects.link(e)
e.parent = root
e.location = (x + 0.005, f - 0.07 - r * 0.9, 0.6)
body.name = 'Body'
N.save(OUT)

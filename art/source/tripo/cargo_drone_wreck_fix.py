"""cargo_drone_wreck: убран серый круглый купол на задней грани (в деталях его нет), дыра закрыта. Пропорции концепта
сохранены, винты и захват на месте.
art/source/lib/brun.sh art/source/tripo/cargo_drone_wreck_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
import bmesh
import numpy as np
from fix56_kit import *

ID = 'cargo_drone_wreck'
root, body, bm, mat = start(ID)
C = (0.0, 1.92)
gone = [f for f in bm.faces if math.hypot(f.calc_center_median().x - C[0], f.calc_center_median().z - C[1]) < 0.68
        and f.calc_center_median().y > 1.05]                  # купол вместе с юбкой, по самую обшивку
print('PART dome faces', len(gone))
bmesh.ops.delete(bm, geom=gone, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# заплата по форме задней обшивки: кольца от края дыры к центру, цвет — с обшивки рядом
from split_kit import open_loops
uvl = bm.loops.layers.uv.active
src = min((f for f in bm.faces if f.normal.y > 0.8), key=lambda f: (f.calc_center_median() - Vector((0, 1.25, 2.75))).length)
uv = sum((l[uvl].uv for l in src.loops), Vector((0, 0))) / len(src.loops)
(ring, closed), = open_loops(bm)
assert closed
# поверхность задней обшивки вокруг дыры: квадратика по вершинам кольца 0,55…1,0 м
bm.normal_update()
S = np.array([v.co for v in bm.verts if v.normal.y > 0.85 and 0.55 < math.hypot(v.co.x, v.co.z - C[1]) < 1.05 and v.co.y > 1.1])
basis = lambda x, z: np.stack([np.ones_like(x), x, z - C[1], x * x, (z - C[1]) ** 2], -1)
coef = np.linalg.lstsq(basis(S[:, 0], S[:, 2]), S[:, 1], rcond=None)[0]
back = lambda x, z: float(basis(np.float64(x), np.float64(z)) @ coef)
print('CAP rms', float(np.sqrt(np.mean((basis(S[:, 0], S[:, 2]) @ coef - S[:, 1]) ** 2))))
inside = lambda co: math.hypot(co.x, co.z - C[1]) < 0.85 and co.y > 1.05
for v in bm.verts:
    if inside(v.co):
        v.co.y = back(v.co.x, v.co.z)
mid = Vector((0, back(0, C[1]), C[1]))
rings = [ring]
for t in (0.3, 0.65):
    rings.append([bm.verts.new((v.co.x * (1 - t), back(v.co.x * (1 - t), v.co.z + (C[1] - v.co.z) * t), v.co.z + (C[1] - v.co.z) * t))
                  for v in ring])
centre = bm.verts.new(mid)
new = []
n = len(ring)
for a_, b_ in zip(rings, rings[1:]):
    new += [bm.faces.new((a_[(i + 1) % n], a_[i], b_[i], b_[(i + 1) % n])) for i in range(n)]
new += [bm.faces.new((rings[-1][(i + 1) % n], rings[-1][i], centre)) for i in range(n)]
for f in new:
    f.normal_update()
if sum(f.normal.y for f in new) < 0:
    bmesh.ops.reverse_faces(bm, faces=new)
for f in new:
    f.smooth = True
    for l in f.loops:
        l[uvl].uv = uv
print('CAP back ring', n, 'faces', len(new))
set_body(body, bm)
restore_normals()
# нормали заплатанной области — по той же поверхности, без следа купола
me = body.data
N = [Vector(n.vector) for n in me.corner_normals]
for p in me.polygons:
    for li in p.loop_indices:
        co = me.vertices[me.loops[li].vertex_index].co
        if inside(co) and p.normal.y > 0.5:
            dx = (back(co.x + 0.01, co.z) - back(co.x - 0.01, co.z)) / 0.02
            dz = (back(co.x, co.z + 0.01) - back(co.x, co.z - 0.01)) / 0.02
            N[li] = Vector((-dx, 1, -dz)).normalized()
me.normals_split_custom_set(N)
P = [v.co for v in body.data.vertices]
print('SIZE', ID, [round(max(p[i] for p in P) - min(p[i] for p in P), 3) for i in range(3)])
done(ID)

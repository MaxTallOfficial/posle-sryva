"""Насадка-болгарка: диск отдельным узлом Disc (вращение вокруг Y), точка Stub, глубина ×0,85 (приёмка 56).
art/source/lib/brun.sh art/source/tripo/att_cutter_1_fix.py"""
import os, sys, math
import bpy, bmesh
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body, bm, mat = start('att_cutter_1')
C = V(-0.071, -0.155, 0.549)          # центр круга диска (гайка Tripo сидит на 3 см ниже — ставим новую)
R = 0.153
inslab = lambda c: -0.215 < c.y < -0.122 and math.hypot(c.x - C.x, c.z - C.z) < R
near = lambda c: -0.23 < c.y < -0.11 and math.hypot(c.x - C.x, c.z - C.z) < R + 0.03
uvl = bm.loops.layers.uv.active
nut_uv = min((l for f in bm.faces for l in f.loops), key=lambda l: (l.vert.co - V(C.x, -0.205, 0.518)).length)[uvl].uv.copy()
cut(bm, (0, 0, C.z), (0, 0, 1), lambda c: near(c) and abs(c.z - C.z) < 0.05)
disc = split(bm, lambda c: inslab(c) and c.z > C.z, name='Disc')
# нижняя половина диска спрятана в кожухе и слита с ним: видимые остатки выше кромки убираем, диск достраиваем поворотом верхней
drop = [f for f in bm.faces if inslab(f.calc_center_median()) and 0.468 < f.calc_center_median().z <= C.z
        and math.hypot(f.calc_center_median().x - C.x, f.calc_center_median().z - C.z) < 0.148]
print('DROP', len(drop))
bmesh.ops.delete(bm, geom=drop, context='FACES')
dup = bmesh.ops.duplicate(disc, geom=list(disc.verts) + list(disc.edges) + list(disc.faces))['geom']
bmesh.ops.rotate(disc, verts=[v for v in dup if isinstance(v, bmesh.types.BMVert)], cent=C, matrix=Matrix.Rotation(math.pi, 3, 'Y'))
bmesh.ops.remove_doubles(disc, verts=disc.verts, dist=0.002)
from fix_kit import cyl
side, caps, _, _ = cyl(disc, (C.x, -0.17, C.z), (C.x, -0.207, C.z), 0.03, 6)
for f in side + caps:
    for l in f.loops:
        l[disc.loops.layers.uv.active].uv = nut_uv
capall({'body': bm, 'Disc': disc})
set_body(body, bm)
node(disc, 'Disc', [mat], root, C)
empty('Stub', root, V(0, 0, 0))
scale_all(sy=0.85)
done('att_cutter_1')

"""Старый коровник: створки ворот отдельными узлами gate_l, gate_r (петли у косяков), за ними тёмный проём,
высота ×0,82, точка use (приёмка 56).
art/source/lib/brun.sh art/source/tripo/cowshed_old_fix.py"""
import os, sys, math
import bpy, bmesh
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body, bm, mat = start('cowshed_old')
body.data.materials.append(dark_mat())
gl = leaf_cut(bm, [(-1.83, -0.12), (-0.02, -0.12), (-0.02, 2.99), (-1.83, 2.98)], -6.45, 'gate_l')
extrude_close(gl, [(1.0, (0, 0.07, 0))], None, name='gate_l', flat=True)
gr = leaf_cut(bm, [(0.20, -0.12), (1.91, -0.12), (2.21, 2.63), (0.62, 2.76)], -5.95, 'gate_r')
capall({'gate_r': gr})

# всё, что осталось в проёме (обрывки косяков и дна), убираем и ставим ровную тёмную нишу
X0, X1, Z1, YB = -1.83, 2.10, 2.99, -5.45
cut(bm, (X1, 0, 0), (1, 0, 0), lambda c: abs(c.x - X1) < 0.3 and c.z < Z1 + 0.1 and c.y < YB)
hole = [f for f in bm.faces if X0 + 0.005 < f.calc_center_median().x < X1 - 0.005 and f.calc_center_median().z < Z1 - 0.005
        and f.calc_center_median().y < YB]
print('HOLE', len(hole))
bmesh.ops.delete(bm, geom=hole, context='FACES')
yw = lambda x: -6.83 + 0.148 * x + 0.04
P = lambda x, y, z: bm.verts.new((x, y, z))
x0, x1, z0, z1 = X0 - 0.03, X1 + 0.03, 0.005, Z1 + 0.02
a, b, c, d = P(x0, yw(x0), z0), P(x1, yw(x1), z0), P(x1, yw(x1), z1), P(x0, yw(x0), z1)
e, f_, g, h = P(x0, YB, z0), P(x1, YB, z0), P(x1, YB, z1), P(x0, YB, z1)
uvl = bm.loops.layers.uv.active
for q in ((e, f_, g, h), (a, e, h, d), (f_, b, c, g), (d, h, g, c), (a, b, f_, e)):
    fc = bm.faces.new(q)
    fc.material_index = 1
    for l in fc.loops:
        l[uvl].uv = (0.5, 0.5)

set_body(body, bm)
node(gl, 'gate_l', [mat], root, V(-1.80, -6.98, 0))
node(gr, 'gate_r', [mat], root, V(2.08, -6.62, 0))
put(root, 'use', V(0.1, -8.3, 0))
scale_all(sz=0.82)
done('cowshed_old')

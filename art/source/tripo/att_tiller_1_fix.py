"""Насадка-культиватор: вал с зубьями отдельным узлом Tines (ось — локальный X узла, вдоль вала), точка Stub (приёмка 56).
art/source/lib/brun.sh art/source/tripo/att_tiller_1_fix.py"""
import os, sys, math
import bpy, bmesh
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body, bm, mat = start('att_tiller_1')
zc = 0.47
yaw = math.atan2(0.141, 0.85)          # вал в сырой модели повёрнут на 9 градусов вокруг вертикали
M = Matrix.Rotation(-yaw, 4, 'Z')
bm.transform(M)                        # на время резов вал — вдоль X
def tines(c):
    x = abs(c.x)
    if c.z > 0.515 or (x > 0.178 and c.z > 0.22):
        return True
    if x < 0.08 and c.z > 0.255:
        return True
    return c.z > 0.425 and not 0.105 < x < 0.178
for x in (-0.178, -0.105, -0.08, 0.08, 0.105, 0.178):
    cut(bm, (x, 0, 0), (1, 0, 0), lambda c: c.z > 0.22 and abs(c.x - x) < 0.05)
cut(bm, (0, 0, 0.515), (0, 0, 1), lambda c: 0.09 < abs(c.x) < 0.19 and abs(c.z - 0.515) < 0.05)
cut(bm, (0, 0, 0.425), (0, 0, 1), lambda c: abs(c.x) < 0.19 and abs(c.z - 0.425) < 0.05)
T = split(bm, tines, name='Tines')
capall({'body': bm, 'Tines': T})
lo, hi = bounds(T)
A = V(0, 0, zc)
ya = [v.co.y for v in T.verts if abs(v.co.z - zc) < 0.02 and abs(v.co.x) > 0.4]
A.y = sum(ya) / len(ya)
bm.transform(M.inverted())
set_body(body, bm)
# узел: начало на оси вала, поворот = повороту вала, сетка в местных координатах узла
o = node(T, 'Tines', [mat], root, V(0, 0, 0))
o.data.transform(Matrix.Translation(-A))
o.location = M.inverted() @ A
o.rotation_euler = (0, 0, yaw)
empty('Stub', root, V(0, 0, 0))
done('att_tiller_1')

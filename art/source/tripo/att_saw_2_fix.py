"""att_saw_2: пильный диск — узел Disc (ось Y через ступицу), толщина насадки 0,23 → 0,2, точка Stub.
art/source/lib/brun.sh art/source/tripo/att_saw_2_fix.py"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

ID = 'att_saw_2'
root, body, bm, mat = start(ID)
H = V(0.004, 0.0, 0.618)                                        # ступица
rad = lambda c: math.hypot(c.x - H.x, c.z - H.z)
for y in (-0.06, 0.056):
    cut(bm, (0, y, 0), (0, 1, 0), lambda c, y=y: rad(c) < 0.2 and c.z > 0.4 and abs(c.y - y) < 0.05)
D = split(bm, lambda c: -0.06 < c.y < 0.056 and c.z > 0.24 and rad(c) < 0.345, name='Disc')
capall({'body': bm, 'Disc': D})
set_body(body, bm)
node(D, 'Disc', [mat], root, V(H.x, -0.012, H.z))
empty('Stub', root, V(0, 0, 0))
P = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
scale_all(sy=0.2 / (max(p.y for p in P) - min(p.y for p in P)))
done(ID)

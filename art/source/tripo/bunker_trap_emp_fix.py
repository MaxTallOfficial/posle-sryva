"""bunker_trap_emp: диск высотой 0,145 вместо 0,06 — поджат по высоте, низ на нуле; медное кольцо — узел ring
(под свечение). art/source/lib/brun.sh art/source/tripo/bunker_trap_emp_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

ID = 'bunker_trap_emp'
root, body, bm, mat = start(ID)
RING = lambda c: 0.14 < math.hypot(c.x, c.y) < 0.3 and c.z > 0.1315
ring = split(bm, RING, [((0, 0, 0.1315), (0, 0, 1), lambda c: math.hypot(c.x, c.y) < 0.32)], 'ring')
set_body(body, bm)
node(ring, 'ring', [mat], root, (0, 0, 0.1315))
bpy.context.view_layer.update()
top = max(o.matrix_world.translation.z + v.co.z for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices)
scale_all(sz=0.06 / top)
done(ID)

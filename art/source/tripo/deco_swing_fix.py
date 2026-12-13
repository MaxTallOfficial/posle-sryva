"""deco_swing: скамья (сиденье, спинка, 4 тяги) — отдельный узел bench, ось качания — ось верхней перекладины;
ширина 2,28 -> 1,8 м.
art/source/lib/brun.sh art/source/tripo/deco_swing_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

ID = 'deco_swing'
root, body, bm, mat = start(ID)
lo_, hi_ = (-0.765, -0.8, 0.3), (0.745, 0.8, 1.66)
B = bsplit(bm, lo_, hi_, 'Z', 'bench')
capall({'bench': B, 'body': bm})
axis = [v.co for v in bm.verts if abs(v.co.x) < 0.45 and v.co.z > 1.68]
c = sum(axis, Vector()) / len(axis)
node(B, 'bench', [mat], root, (0, c.y, c.z))
set_body(body, bm)
print('AXIS', [round(v, 3) for v in (0, c.y, c.z)])
W = max(v.co.x for v in body.data.vertices) - min(v.co.x for v in body.data.vertices)
scale_all(sx=1.8 / W)
done(ID)

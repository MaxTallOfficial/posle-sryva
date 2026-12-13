"""mine_entrance_blocked — заваленный вход 4,5 × 2 × 4 м. У Tripo глубина 3,6: плита стены сжата по Y сильнее,
куча камней — слабее и придвинута к плите; зад ровный. Точка use — перед серединой кучи."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

root, bm, mat, pts = start('mine_entrance_blocked')
knots = [(-1.82, -1.0), (-0.4, 0.02), (0.6, 0.3), (1.82, 1.0)]
warp(bm, lambda co: Vector((co.x, pw(co.y, knots), co.z)))
lo, hi = bounds(bm)
for v in bm.verts:      # задняя грань — ровная
    if v.co.y > hi.y - 0.04:
        v.co.y = hi.y
fit_size(bm, (4.5, 2.0, 4.0))
tripo_export('mine_entrance_blocked', root, {'Body': (bm, (0, 0, 0))}, [mat], {'use': (0, -1.4, 0)}, angle=38)

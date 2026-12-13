"""bunker_wall_3: плита чистая, только толстая (0,62 вместо 0,4) и чуть выше нормы — поджата до 3 × 0,4 × 3,
фаски остаются. art/source/lib/brun.sh art/source/tripo/bunker_wall_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

ID = 'bunker_wall_3'
root, body, bm, mat = start(ID)
x0, y0, z0, x1, y1, z1 = *[min(v.co[i] for v in bm.verts) for i in range(3)], *[max(v.co[i] for v in bm.verts) for i in range(3)]
scale_all(3.0 / (x1 - x0), 0.4 / (y1 - y0), 3.0 / (z1 - z0))
bm.free()
done(ID)

"""Упавшая берёза: ствол 0,5 м (Y, Z ×0,61 от 0,82), нижние сучья утоплены — ствол лежит на земле; точки hit_l, hit_r (приёмка 56).
art/source/lib/brun.sh art/source/tripo/log_fallen_birch_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('log_fallen_birch')
k = 0.5 / 0.82
stretch(body, sy=k, sz=k)
z0 = 0.05 * k
for v in body.data.vertices:
    v.co.z = max(v.co.z - z0, 0.0)
body.data.update()
for n, x in (('hit_l', -0.9), ('hit_r', 0.9)):
    y = min(v.co.y for v in body.data.vertices if abs(v.co.x - x) < 0.12 and 0.2 < v.co.z < 0.3 and v.co.y > -0.3)
    put(root, n, V(x, y, 0.35 if 0.35 < 0.5 else 0.25))
end('log_fallen_birch', body)

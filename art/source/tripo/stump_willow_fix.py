"""Пень ивы: Z ×1,6, точка hit на переднем крае среза (приёмка 56).
art/source/lib/brun.sh art/source/tripo/stump_willow_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('stump_willow')
stretch(body, sz=1.6)
lo, hi = dims(body)
top = [v.co for v in body.data.vertices if v.co.z > hi.z - 0.06 and abs(v.co.x) < 0.12]
y = min(p.y for p in top) + 0.03
put(root, 'hit', V(0, y, top_at(body, 0, y)))
end('stump_willow', body)

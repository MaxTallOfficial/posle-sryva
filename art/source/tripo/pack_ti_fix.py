"""Титановый рюкзак: лямки подтянуты к раме, ширина ×0,87 (приёмка 56).
art/source/lib/brun.sh art/source/tripo/pack_ti_fix.py"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('pack_ti')
for v in body.data.vertices:
    if v.co.y > 0.052:
        v.co.y = 0.052 + (v.co.y - 0.052) * 0.22
    v.co.x *= 0.87
body.data.update()
end('pack_ti', body)

"""crop_rapeseed_ripe: куст был плоским веером. Боковые ветки со стручками продублированы вперёд и назад (повёрнуты на 90° вокруг
стебля) — ветки идут в 5 сторон; куст 0,5 × 0,5 м. Сухие листья не менялись.
art/source/lib/brun.sh art/source/tripo/crop_rapeseed_ripe_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b4_kit import *

ID = 'crop_rapeseed_ripe'
CORE = (-0.003, 0.055, 0.03)
root, body = load(ID)
L = branch(body, [(-0.36, 0, 0.78)], core=CORE, name='L', within=lambda p: p[2] > 0.36 and p[0] < -0.02)
R = branch(body, [(0.36, 0, 0.78)], core=CORE, name='R', within=lambda p: p[2] > 0.36 and p[0] > 0.015)
new = [piece(body, L, around((-0.003, 0.055, 0.47), 90, 0.9, 0.03), 'front', root, ratio=0.45),
       piece(body, R, around((-0.003, 0.055, 0.47), 90, 0.9, -0.03), 'back', root, ratio=0.45)]
join(body, new)
fit_radial(body, (-0.003, 0.055), 0.032, 0.5, 0.5)
export(ID)

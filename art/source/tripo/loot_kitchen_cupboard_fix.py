"""Кухонный шкафчик: ящик drawer и дверцы door_l, door_r на внешних петлях, за ними полость с полкой.
art/source/lib/brun.sh art/source/tripo/loot_kitchen_cupboard_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

root, body, mat = prep('loot_kitchen_cupboard')
green = lk.sample(body, lambda c, n: abs(n.x) > 0.8 and 0.3 < c.z < 0.6)
atlas = Atlas('loot_kitchen_cupboard', {'back': [v * 0.85 for v in green], 'inside': (0.14, 0.105, 0.07), 'tray': (0.45, 0.31, 0.19)})
s = 0.9775 / 784
X = lambda u: (u - 392) * s
Z = lambda v: 0.425 - (v - 392) * s
D = SIZE['loot_kitchen_cupboard'][1] / 2
YL = -0.203
bm = newbm(body)
dr = (X(113), X(653), Z(234), Z(106))
drawer = carve_front(bm, atlas, 'drawer', *dr, YL, cavity=D - 0.05)
dl = carve_front(bm, atlas, 'door_l', X(107), X(388.5), Z(646), Z(240), YL)
dd = carve_front(bm, atlas, 'door_r', X(388.5), X(669), Z(646), Z(240), YL)
hollow(bm, atlas, D - 0.05)
x0, x1, z0, z1 = dr
a, b, t, h = x0 + 0.015, x1 - 0.015, 0.012, z0 + 0.1
yb, yf = YL + 0.31, YL - 0.004
for lo, hi in (((a, yf, z0 + 0.012), (a + t, yb, h)), ((b - t, yf, z0 + 0.012), (b, yb, h)),
               ((a, yf, z0 + 0.012), (b, yb, z0 + 0.024)), ((a, yb - t, z0 + 0.012), (b, yb, h))):
    add_box(drawer, atlas, 'tray', lo, hi)
add_box(bm, atlas, 'tray', (X(120), YL + 0.04, 0.32), (X(655), D - 0.06, 0.335))
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
add_part(root, mats, drawer, 'drawer', ((x0 + x1) / 2, YL - 0.07, z0))
add_part(root, mats, dl, 'door_l', (X(111), YL - 0.04, Z(646)))
add_part(root, mats, dd, 'door_r', (X(665), YL - 0.04, Z(646)))
points(root, use=(0, -D - 0.6, 0), loot=(0, -0.05, 0.75))
done('loot_kitchen_cupboard')

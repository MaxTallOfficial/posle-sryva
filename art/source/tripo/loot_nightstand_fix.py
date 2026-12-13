"""Тумбочка: ширина 0,45 и глубина 0,4 м; ящик drawer (выдвигается вперёд, с лотком) и дверца door на правой петле, за ними полость.
art/source/lib/brun.sh art/source/tripo/loot_nightstand_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

root, body, mat = prep('loot_nightstand')
wood = lk.sample(body, lambda c, n: n.y < -0.8 and 0.15 < c.z < 0.35)
atlas = Atlas('loot_nightstand', {'back': [v * 0.85 for v in wood], 'inside': [v * 0.34 for v in wood], 'tray': [v * 0.62 for v in wood]})
s = 0.6325 / 784
X = lambda u: (u - 392) * s
Z = lambda v: 0.275 - (v - 392) * s
bm = newbm(body)
dr = (X(167), X(599), Z(232), Z(111))
do = (X(167), X(612), Z(613), Z(246))
y_dr = front_y(body, X(260), Z(200)) + 0.028
y_do = front_y(body, X(300), Z(520)) + 0.028
print('Y', round(y_dr, 3), round(y_do, 3))
D = SIZE['loot_nightstand'][1] / 2
drawer = carve_front(bm, atlas, 'drawer', *dr, y_dr, cavity=D - 0.04)
door = carve_front(bm, atlas, 'door', *do, y_do, cavity=D - 0.05)
# лоток ящика: бока, дно, задняя стенка
x0, x1, z0, z1 = dr
a, b, t, h = x0 + 0.012, x1 - 0.012, 0.009, z0 + 0.075
yb, yf = y_dr + 0.24, y_dr - 0.004
for lo, hi in (((a, yf, z0 + 0.008), (a + t, yb, h)), ((b - t, yf, z0 + 0.008), (b, yb, h)),
               ((a, yf, z0 + 0.008), (b, yb, z0 + 0.018)), ((a, yb - t, z0 + 0.008), (b, yb, h))):
    add_box(drawer, atlas, 'tray', lo, hi)
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
add_part(root, mats, drawer, 'drawer', ((x0 + x1) / 2, y_dr - 0.03, z0))
add_part(root, mats, door, 'door', (X(597), y_do - 0.03, do[2]))
points(root, use=(0, -D - 0.5, 0), loot=(0, 0.02, 0.3))
done('loot_nightstand')

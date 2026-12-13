"""Военный кофр: ширина 0,80; створки door_l, door_r на внешних кромках, уголки остаются корпусу; внутри полость; трафарет без букв.
art/source/lib/brun.sh art/source/tripo/loot_mil_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('loot_mil_2')
olive = tone(body, lambda c, n: n.y > 0.9 and 0.3 < c.z < 0.8)
atlas = Atlas('loot_mil_2', {'back': [v * 0.85 for v in olive], 'inside': [v * 0.42 for v in olive], 'white': (0.80, 0.80, 0.74)})
yf = front_y(body, -0.12, 0.6)
print('YF', round(yf, 3))
X0, XM, X1, Z0, Z1 = -0.295, 0.008, 0.305, 0.072, 1.03
CX, ZB, ZT = 0.222, 0.165, 0.968     # уголки: |x| > CX и z < ZB или z > ZT
corner = lambda c: abs(c.x) > CX and (c.z < ZB or c.z > ZT)
extra = [((-CX, 0, 0), (1, 0, 0)), ((CX, 0, 0), (1, 0, 0)), ((0, 0, ZB), (0, 0, 1)), ((0, 0, ZT), (0, 0, 1))]
thin(body, 0.72)
bm = newbm(body)
doors = {}
for name, x0, x1 in (('door_l', X0, XM), ('door_r', XM, X1)):
    d = carve(bm, (x0, x1, Z0, Z1), yf + 0.042, but=corner, extra=extra)
    a, b = max(x0, -CX) + 0.003, min(x1, CX) - 0.003
    add_box(d, atlas, 'back', (x0 + 0.004, yf + 0.018, ZB + 0.002), (x1 - 0.004, yf + 0.042, ZT - 0.002))
    add_box(d, atlas, 'back', (a, yf + 0.018, Z0 + 0.004), (b, yf + 0.042, ZB))
    add_box(d, atlas, 'back', (a, yf + 0.018, ZT), (b, yf + 0.042, Z1 - 0.004))
    doors[name] = d
cavity_box(bm, atlas, (X0, yf + 0.004, Z0), (X1, 0.2, Z1))
mark(doors['door_l'], atlas, -0.135, 0.27, 0.07)
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
add_part(root, mats, doors['door_l'], 'door_l', (X0, yf - 0.012, 0.55))
add_part(root, mats, doors['door_r'], 'door_r', (X1, yf - 0.012, 0.55))
points(root, use=(0, -0.85, 0), loot=(0, 0, 0.7))
done('loot_mil_2')

"""Шкаф управления: глубина 0,5 м; двери door_l, door_r на внешних петлях, внутри монтажная панель; трафаретный номер на правой двери.
art/source/lib/brun.sh art/source/tripo/loot_control_cabinet_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

root, body, mat = prep('loot_control_cabinet')
steel = lk.sample(body, lambda c, n: abs(n.x) > 0.8 and 0.5 < c.z < 1.5)
atlas = Atlas('loot_control_cabinet', {'back': [v * 0.85 for v in steel], 'inside': [v * 0.45 for v in steel],
                                       'panel': [v * 0.95 for v in steel], 'white': (0.82, 0.81, 0.76), 'dark': (0.10, 0.10, 0.10),
                                       'brass': (0.55, 0.42, 0.22)})
s = 2.185 / 784
X = lambda u: (u - 392) * s
Z = lambda v: 0.95 - (v - 392) * s
D = SIZE['loot_control_cabinet'][1] / 2
YL = -0.132
bm = newbm(body)
dl = carve_front(bm, atlas, 'door_l', X(182), X(398.5), Z(685), Z(76), YL)
dr = carve_front(bm, atlas, 'door_r', X(398.5), X(603), Z(685), Z(76), YL)
hollow(bm, atlas, D - 0.04)
add_box(bm, atlas, 'panel', (X(215), D - 0.075, Z(640)), (X(570), D - 0.041, Z(120)), bevel=0.006)
for z in (1.45, 1.1, 0.75):
    add_box(bm, atlas, 'dark', (X(235), D - 0.1, z), (X(550), D - 0.074, z + 0.05))
    for i in range(6):
        add_box(bm, atlas, 'brass' if i % 3 == 0 else 'white', (X(245) + i * 0.135, D - 0.125, z + 0.06), (X(245) + i * 0.135 + 0.08, D - 0.074, z + 0.17))
stencil(dr, atlas, 'white', '07-Щ', 0.13, X(500), Z(195))
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
add_part(root, mats, dl, 'door_l', (X(190), YL - 0.02, Z(685)))
add_part(root, mats, dr, 'door_r', (X(592), YL - 0.02, Z(685)))
points(root, use=(0, -D - 0.7, 0), loot=(0, -0.02, 1.1))
done('loot_control_cabinet')

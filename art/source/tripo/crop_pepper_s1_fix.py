"""crop_pepper_s1 (приёмка 2026-12-14): все листья лежали в одной плоскости (глубина 0,048 против 0,18).
Вторая и четвёртая пары листьев с черешками повёрнуты вокруг стебля на 80°, план растянут до 0,18 × 0,18, высота 0,15.
art/source/lib/brun.sh art/source/tripo/crop_pepper_s1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from b4_kit import *
from sprout_kit import axis

ID = 'crop_pepper_s1'
root, body = load(ID)
c = tuple(axis(coords(body.data)))


def region(*poly):
    """маска вершин внутри многоугольника на виде спереди; точки — пиксели кадра 1000 px = 0,2 м, центр (0; 0,075)"""
    P = coords(body.data)
    V_ = np.array([((x - 500) * 0.0002, 0.075 + (500 - y) * 0.0002) for x, y in poly])
    x, z = P[:, 0], P[:, 2]
    inside = np.zeros(len(P), bool)
    for (x1, z1), (x2, z2) in zip(V_, np.roll(V_, -1, axis=0)):
        if z1 != z2:
            inside ^= ((z1 > z) != (z2 > z)) & (x < x1 + (z - z1) / (z2 - z1) * (x2 - x1))
    print('REGION', int(inside.sum()))
    return inside


# вторая пара (на боковых веточках) и четвёртая (верхушка); маски берутся до поворотов
mid_l = region((120, 440), (362, 440), (362, 525), (425, 566), (405, 592), (340, 548), (120, 548))
mid_r = region((630, 468), (885, 468), (885, 585), (655, 582), (592, 628), (560, 632), (553, 612), (628, 560))
top_l = region((280, 170), (478, 170), (474, 300), (494, 355), (478, 378), (440, 335), (280, 325))
top_r = region((512, 110), (690, 110), (690, 320), (540, 332), (505, 375), (497, 352), (512, 290), (508, 200))
turn(body, mid_l, c, 80, 0.016, 0.028)
turn(body, mid_r, c, 80, 0.015, 0.028)
turn(body, top_l, c, -80, 0.003, 0.011)
turn(body, top_r, c, -80, 0.003, 0.011)
fit_radial(body, c, 0.006, 0.18, 0.18)
export(ID)

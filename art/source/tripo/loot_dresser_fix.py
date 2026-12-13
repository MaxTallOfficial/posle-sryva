"""Комод: глубина 0,45 м; три ящика drawer_1…3 (сверху вниз), каждый с лотком и своей нишей.
art/source/lib/brun.sh art/source/tripo/loot_dresser_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

root, body, mat = prep('loot_dresser')
paint = lk.sample(body, lambda c, n: n.y < -0.8 and 0.2 < c.z < 0.75)
atlas = Atlas('loot_dresser', {'back': [v * 0.8 for v in paint], 'inside': (0.13, 0.095, 0.065), 'tray': (0.45, 0.31, 0.19)})
s = 1.0925 / 784
X = lambda u: (u - 392) * s
Z = lambda v: 0.425 - (v - 392) * s
D = SIZE['loot_dresser'][1] / 2
bm = newbm(body)
# задняя стенка корпуса наклонена: полость не глубже её самого переднего места, иначе дно вылезает сзади
bpy.context.view_layer.update()
_back = [h for h in (ray(bm, (x / 100, 2, z / 100), (0, -1, 0)) for x in range(-36, 37, 6) for z in range(20, 77, 4)) if h]
DEEP = min(D - 0.035, min(h.y for h in _back) - 0.02)
print('BACK', round(min(h.y for h in _back), 3), 'cavity', round(DEEP, 3))
rects = [(X(102), X(676), Z(289), Z(146)), (X(101), X(680), Z(443), Z(300)), (X(100), X(685), Z(603), Z(452))]
parts = []
for i, r in enumerate(rects, 1):
    x0, x1, z0, z1 = r
    y = front_y(body, (x0 + x1) / 2, z0 + 0.04) + 0.032
    print('Y', i, round(y, 3))
    d = carve_front(bm, atlas, f'drawer_{i}', *r, y, cavity=DEEP)
    a, b, t, h = x0 + 0.015, x1 - 0.015, 0.012, z0 + (z1 - z0) * 0.68
    yb, yf = min(y + 0.29, DEEP - 0.008), y - 0.004
    for lo, hi in (((a, yf, z0 + 0.012), (a + t, yb, h)), ((b - t, yf, z0 + 0.012), (b, yb, h)),
                   ((a, yf, z0 + 0.012), (b, yb, z0 + 0.024)), ((a, yb - t, z0 + 0.012), (b, yb, h))):
        add_box(d, atlas, 'tray', lo, hi)
    parts.append((d, f'drawer_{i}', ((x0 + x1) / 2, y - 0.035, z0)))
set_body(body, bm)
body.data.materials.append(atlas.mat)
for d, name, piv in parts:
    add_part(root, [mat, atlas.mat], d, name, piv)
points(root, use=(0, -D - 0.6, 0), loot=(0, -0.03, 0.9))
done('loot_dresser')

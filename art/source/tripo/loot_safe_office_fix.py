"""Офисный сейф: кривой корпус собран заново ровным бруском 0,50×0,45×1,20; передние дверцы door и door_low — с модели.
art/source/lib/brun.sh art/source/tripo/loot_safe_office_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('loot_safe_office', shear=True)
yf = front_y(body, 0.0, 0.53)
yd = front_y(body, -0.08, 0.58)
print('YF frame', [round(front_y(body, x, z), 3) for x, z in ((0.228, 0.3), (0.228, 0.9), (0, 0.53))],
      'door', [round(front_y(body, x, z), 3) for x, z in ((-0.1, 0.55), (-0.1, 1.05), (-0.1, 0.2), (0.1, 0.4))])
steel = tone(body, lambda c, n: n.y < -0.9 and 0.2 < c.z < 1.1 and abs(c.x) > 0.21)
base = tone(body, lambda c, n: c.z < 0.05 and abs(n.z) < 0.5)
atlas = Atlas('loot_safe_office', {'wall': steel, 'base': base, 'back': [v * 0.85 for v in steel], 'inside': [v * 0.4 for v in steel]})
HW = 0.203
rects = {'door': (-HW, HW, 0.462, 1.158), 'door_low': (-HW, HW, 0.102, 0.42)}
bm = newbm(body)
doors = {}
for name, rc in rects.items():
    hinge = lambda c, rc=rc: -0.235 < c.x <= rc[0] and rc[2] < c.z < rc[3] and c.y < yd - 0.007
    d = carve(bm, rc, yd + 0.032, also=hinge,
              extra=[((0, yd - 0.007, 0), (0, 1, 0))])
    add_box(d, atlas, 'back', (rc[0] + 0.004, yd + 0.026, rc[2] + 0.004), (rc[1] - 0.004, yd + 0.044, rc[3] - 0.004))
    doors[name] = d
bm.free()
bm = bmesh.new()
bm.loops.layers.uv.new('UVMap')
front = min(yf, yd - 0.001)
framed_box(bm, atlas, (-0.25, front, 0.062), (0.25, 0.225, 1.2), [(a - 0.003, b + 0.003, c - 0.003, d + 0.003) for a, b, c, d in rects.values()],
           0.34, bevel=0.012)
add_box(bm, atlas, 'base', (-0.242, front + 0.012, 0.0), (0.242, 0.217, 0.064), bevel=0.006)
add_box(bm, atlas, 'back', (-HW, front + 0.02, 0.8), (HW, front + 0.34, 0.815))
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
for name, rc in rects.items():
    add_part(root, mats, doors[name], name, (-HW, yd - 0.014, (rc[2] + rc[3]) / 2))
points(root, use=(0, -0.73, 0), loot=(0, 0.0, 0.8))
done('loot_safe_office')

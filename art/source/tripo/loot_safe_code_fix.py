"""Сейф с кодовым замком: толстая дверь door на левых петлях; диск dial (с делениями) и ручка wheel построены заново и ездят с дверью.
art/source/lib/brun.sh art/source/tripo/loot_safe_code_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('loot_safe_code')
yf = front_y(body, -0.1, 0.22)
fy = front_y(body, -0.238, 0.42)
print('YF door', round(yf, 3), 'frame', round(fy, 3))
paint = tone(body, lambda c, n: n.y < -0.9 and abs(c.y - yf) < 0.004 and -0.18 < c.x < -0.08 and 0.18 < c.z < 0.3)
steel = tone(body, lambda c, n: c.y < yf - 0.012 and -0.1 < c.x < 0.15 and 0.22 < c.z < 0.64)
atlas = Atlas('loot_safe_code', {'face': bake_tile(body, mat, (-0.19, 0.212, 0.185, 0.648), yf), 'door': paint, 'back': [v * 0.85 for v in paint], 'inside': [v * 0.4 for v in paint],
                                 'steel': steel, 'steel_dark': [v * 0.7 for v in steel], 'tick': (0.10, 0.10, 0.09)}, roughness=0.6)
X0, X1, Z0, Z1 = -0.222, 0.24, 0.155, 0.668
HINGE = ((0.19, 0.32), (0.505, 0.638))
hinge = lambda c: -0.28 < c.x <= X0 and c.y < fy - 0.004 and any(a < c.z < b for a, b in HINGE)
bm = newbm(body)
cut_faces(bm, lambda f: min(v.co.x for v in f.verts) < -0.19 and min(v.co.y for v in f.verts) < fy,
          [((0, fy - 0.004, 0), (0, 1, 0))] + [((0, 0, z), (0, 0, 1)) for h in HINGE for z in h])
door = carve(bm, (X0, X1, Z0, Z1), yf + 0.02, also=hinge)
HV = [v.co for f in door.faces for v in f.verts if v.co.x < X0 - 0.008]
hx = sum(v.x for v in HV) / len(HV)
# прежние диск, ручка и вмятины вокруг них: середина двери заново ровной плитой
heal(door, atlas, 'face', (-0.19, 0.212, 0.185, 0.648), yf + 0.03)
add_box(door, atlas, 'door', (X0 + 0.004, yf + 0.012, Z0 + 0.004), (X1 - 0.004, yf + 0.07, Z1 - 0.004), bevel=0.004)
cavity_box(bm, atlas, (X0, yf + 0.004, Z0), (X1, 0.24, Z1))


def cyl(b, tile, x, z, y0, y1, r, n=24):
    tube_bm(b, atlas, tile, [(x, y0, z), (x, y1 + 0.004, z), (x, y1, z)], r, n=n, rfn=lambda i: r - (0.004 if i == 2 else 0))


dial = bmesh.new()
dial.loops.layers.uv.new('UVMap')
DX, DZ = 0.022, 0.546
cyl(dial, 'steel_dark', DX, DZ, yf + 0.002, yf - 0.018, 0.094)
cyl(dial, 'steel', DX, DZ, yf - 0.016, yf - 0.03, 0.074)
cyl(dial, 'steel', DX, DZ, yf - 0.028, yf - 0.058, 0.03, 16)
for k in range(24):
    a = 2 * math.pi * k / 24
    u, w = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
    r0, r1 = (0.044 if k % 6 == 0 else 0.054), 0.068
    c = Vector((DX, yf - 0.0312, DZ))
    ngon(dial, atlas, 'tick', [c + u * r0 - w * 0.0028, c + u * r1 - w * 0.0028, c + u * r1 + w * 0.0028, c + u * r0 + w * 0.0028], up=(0, -1, 0))
wheel = bmesh.new()
wheel.loops.layers.uv.new('UVMap')
WX, WZ = 0.025, 0.362
cyl(wheel, 'steel', WX, WZ, yf + 0.002, yf - 0.066, 0.043, 16)
cyl(wheel, 'steel_dark', WX, WZ, yf + 0.002, yf - 0.012, 0.055, 16)
for ang in (270, 153, 30):
    d = Vector((math.cos(math.radians(ang)), 0, math.sin(math.radians(ang))))
    c = Vector((WX, yf - 0.042, WZ))
    tube_bm(wheel, atlas, 'steel', [c + d * 0.03, c + d * 0.125], 0.017, n=10)
    tube_bm(wheel, atlas, 'steel', [c + d * 0.112, c + d * 0.15], 0.023, n=10)
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
D = add_part(root, mats, door, 'door', (hx, fy - 0.014, 0.41))
bpy.context.view_layer.update()
add_part(D, mats, dial, 'dial', (DX, yf - 0.012, DZ))
add_part(D, mats, wheel, 'wheel', (WX, yf - 0.03, WZ))
points(root, use=(0, -0.8, 0), loot=(0, 0.02, 0.4))
done('loot_safe_code')

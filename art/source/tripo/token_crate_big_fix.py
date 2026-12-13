"""Большой ящик с жетонами: 0,90×0,60×0,60, полосы на всех сторонах, крышка lid; штурвал wheel построен заново под ободом крышки.
art/source/lib/brun.sh art/source/tripo/token_crate_big_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('token_crate_big')
ZS0, ZS1, ZL = 0.028, 0.166, 0.467
T = texels(body, mat, lambda c, n: n.y < -0.8 and ZS0 + 0.012 < c.z < ZS1 - 0.012)
warm = T[:, 0] - T[:, 2] > 0.18
yellow, dark = np.median(T[warm], 0), np.median(T[~warm], 0)
green = tone(body, lambda c, n: n.y > 0.8 and 0.22 < c.z < 0.42)
xl = wall(body, (-10, 0, 0.3), (1, 0, 0))
xr = wall(body, (10, 0, 0.3), (-1, 0, 0))
yf = wall(body, (-0.3, -10, 0.3), (0, 1, 0))
yb = wall(body, (0.0, 10, 0.3), (0, -1, 0))
ylid = wall(body, (-0.3, -10, 0.52), (0, 1, 0))
hx, hy = (xr - xl) / 2, yb
print('WALLS', [round(v, 3) for v in (xl, xr, yf, yb, ylid)])
CX, CZ, CR = 0.005, 0.368, 0.165
inwheel = lambda c: (c.x - CX) ** 2 + (c.z - CZ) ** 2 < CR ** 2
steel = tone(body, lambda c, n: c.y < yf - 0.015 and inwheel(c))
atlas = Atlas('token_crate_big', {'stripes': stripes(yellow, dark, 2 * hx + 2 * hy, ZS1 - ZS0, 0.198, 0.52, 0.65),
                                  'inside': [v * 0.45 for v in green], 'rim': [v * 0.75 for v in green],
                                  'front': bake_tile(body, mat, (-0.375, 0.38, ZS1 + 0.008, ZL), yf, tol=0.008), 'lidfront': bake_tile(body, mat, (-0.375, 0.38, ZL, 0.54), ylid, tol=0.008),
                                  'steel': steel}, roughness=0.65)
bm = newbm(body)
stripe_walls(bm, atlas, hx, hy, ZS0, ZS1, yf + 0.03)
lid = lid_split(bm, ZL)
# прежний штурвал: стенка и обод крышки за ним заново ровными плитами
heal(bm, atlas, 'front', (-0.375, 0.38, ZS1 + 0.008, ZL), yf + 0.04)
heal(lid, atlas, 'lidfront', (-0.375, 0.38, ZL, 0.54), ylid + 0.04)
outer = (xl + 0.008, xr - 0.008, yf + 0.008, yb - 0.008)
rim_well(bm, atlas, outer, (xl + 0.04, xr - 0.04, yf + 0.04, yb - 0.04), ZL, 0.05, c=0.03)
ngon(lid, atlas, 'inside', octa(*outer, 0.03, ZL + 0.001), up=(0, 0, -1))
wheel = bmesh.new()
wheel.loops.layers.uv.new('UVMap')
W = Vector((CX, yf - 0.036, 0.314))
R = 0.122
ring = [W + Vector((math.cos(a) * R, 0, math.sin(a) * R)) for a in (2 * math.pi * k / 28 for k in range(28))]
tube_bm(wheel, atlas, 'steel', ring, 0.02, n=8, closed=True)
for k in range(4):
    d = Vector((math.cos(k * math.pi / 2), 0, math.sin(k * math.pi / 2)))
    tube_bm(wheel, atlas, 'steel', [W + d * 0.02, W + d * (R - 0.008)], 0.014, n=8)
tube_bm(wheel, atlas, 'steel', [W + Vector((0, -0.022, 0)), W + Vector((0, 0.014, 0))], 0.036, n=16)
tube_bm(wheel, atlas, 'steel', [W + Vector((0, 0.01, 0)), W + Vector((0, 0.04, 0))], 0.022, n=10)
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
add_part(root, mats, lid, 'lid', (0, yb + 0.006, ZL))
add_part(root, mats, wheel, 'wheel', tuple(W))
points(root, use=(0, -0.8, 0), loot=(0, 0, 0.65))
done('token_crate_big')

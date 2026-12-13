"""Малый ящик с жетонами: 0,50×0,35×0,30, полосы на всех четырёх сторонах, крышка lid на задней кромке, внутри полость.
art/source/lib/brun.sh art/source/tripo/token_crate_small_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('token_crate_small')
ZS0, ZS1, ZL = 0.055, 0.13, 0.206
T = texels(body, mat, lambda c, n: n.y < -0.8 and ZS0 + 0.008 < c.z < ZS1 - 0.008)
warm = T[:, 0] - T[:, 2] > 0.18
yellow, dark = np.median(T[warm], 0), np.median(T[~warm], 0)
green = tone(body, lambda c, n: n.y > 0.8 and 0.15 < c.z < 0.19)
print('COLORS', yellow.round(2), dark.round(2), [round(v, 2) for v in green])
xl = wall(body, (-10, 0, 0.17), (1, 0, 0))
xr = wall(body, (10, 0, 0.04), (-1, 0, 0))
yf = wall(body, (-0.18, -10, 0.18), (0, 1, 0))
yb = wall(body, (0.0, 10, 0.17), (0, -1, 0))
hx, hy = (xr - xl) / 2, yb
print('WALLS', [round(v, 3) for v in (xl, xr, yf, yb)])
atlas = Atlas('token_crate_small', {'stripes': stripes(yellow, dark, 2 * hx + 2 * hy, ZS1 - ZS0, 0.163, 0.47, 0.55),
                                    'inside': [v * 0.45 for v in green], 'rim': [v * 0.75 for v in green]})
bm = newbm(body)
stripe_walls(bm, atlas, hx, hy, ZS0, ZS1, yf + 0.02)
lid = lid_split(bm, ZL)
outer = (xl + 0.006, xr - 0.006, yf + 0.006, yb - 0.006)
rim_well(bm, atlas, outer, (xl + 0.024, xr - 0.024, yf + 0.022, yb - 0.022), ZL, 0.03)
ngon(lid, atlas, 'inside', octa(*outer, 0.02, ZL + 0.001), up=(0, 0, -1))
set_body(body, bm)
body.data.materials.append(atlas.mat)
add_part(root, [mat, atlas.mat], lid, 'lid', (0, yb + 0.004, ZL))
points(root, use=(0, -0.58, 0), loot=(0, 0, 0.35))
done('token_crate_small')

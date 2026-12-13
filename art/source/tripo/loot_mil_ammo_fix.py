"""Патронный ящик: крышка lid на левой петле, внутри полость; задняя стенка гладкая; белый трафарет без букв.
art/source/lib/brun.sh art/source/tripo/loot_mil_ammo_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('loot_mil_ammo')
olive = tone(body, lambda c, n: abs(n.y) > 0.9 and c.z < 0.06)
atlas = Atlas('loot_mil_ammo', {'wall': olive, 'inside': [v * 0.45 for v in olive], 'rim': [v * 0.75 for v in olive], 'back': bake_tile(body, mat, (-0.205, 0.21, 0.028, 0.325), wall(body, (0.0, 10, 0.035), (0, -1, 0)), side=1, tol=0.04),
                                'white': (0.80, 0.80, 0.74)})
xl = wall(body, (-10, 0, 0.18), (1, 0, 0))
xr = wall(body, (10, 0.11, 0.2), (-1, 0, 0))
yf = wall(body, (-0.2, -10, 0.2), (0, 1, 0))
yb = wall(body, (0.0, 10, 0.035), (0, -1, 0))
print('WALLS', [round(v, 3) for v in (xl, xr, yf, yb)])
bm = newbm(body)
ZL = 0.345
heal(bm, atlas, 'back', (-0.205, 0.21, 0.028, 0.325), yb - 0.025, side=1)     # задняя стенка гладкая, без панели
latch = lambda c: c.x > xr - 0.004 and abs(c.y) < 0.06
lid = lid_split(bm, ZL, keep=latch)
outer = (xl + 0.005, xr - 0.005, yf + 0.005, yb - 0.005)
inner = (xl + 0.024, xr - 0.024, yf + 0.022, yb - 0.022)
rim_well(bm, atlas, outer, inner, ZL, 0.03)
ngon(lid, atlas, 'inside', octa(*outer, 0.02, ZL + 0.001), up=(0, 0, -1))
mark(bm, atlas, 0.0, 0.205, 0.07)
set_body(body, bm)
body.data.materials.append(atlas.mat)
add_part(root, [mat, atlas.mat], lid, 'lid', (xl - 0.022, 0.0, ZL + 0.004))
points(root, use=(0, -0.68, 0), loot=(0, 0, 0.5))
done('loot_mil_ammo')

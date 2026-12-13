"""sign_kitchen (приёмка 13 и fix_ru): цепи построены заново, верха обеих на одной высоте 0,55 (ось качания проходит
через них), всё в узле sign; поварёшка слегка сжата по высоте, толщина 0,06.
art/source/lib/brun.sh art/source/tripo/sign_kitchen_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import *

ID = 'sign_kitchen'
TOP, KZ = 0.55, 0.86
root, bm, mat, pts = start(ID)

chains = []
for x0, x1 in ((-0.36, -0.23), (0.21, 0.31)):
    # верх поварёшки под цепью: луч сверху сбоку от звеньев
    xs = [v.co.x for v in bm.verts if x0 < v.co.x < x1 and v.co.z > 0.56]
    cx = (min(xs) + max(xs)) / 2
    zs = max(ray_z(bm, cx + d, 0.0) for d in (-0.055, 0.055))
    chains.append((cx, zs))
    print('INFO chain', round(cx, 4), 'surface', round(zs, 4))
for cx, zs in chains:
    z = zs + 0.034
    cut(bm, (0, 0, z), (0, 0, 1), lambda c, cx=cx: abs(c.x - cx) < 0.06 and c.z > 0.15)
    take(bm, lambda c, f, cx=cx, z=z: abs(c.x - cx) < 0.05 and c.z > z).free()
cap(bm, name='chain_stubs')

lo, hi = bounds(bm)
sx = 0.8 / (hi.x - lo.x)
cxm = (lo.x + hi.x) / 2
warp(bm, lambda c: ((c.x - cxm) * sx, c.y * 0.75, c.z * KZ))

mr, R = concept(ID, {'chain': (452, 640, 472, 690)}, cols=1, cell=128, rough=0.5)
LH, W = 0.064, 0.046                                  # звено: высота и ширина снаружи
for cx, zs in chains:
    cx = (cx - cxm) * sx
    z_lo = zs * KZ + 0.034 * KZ + 0.012
    z_hi = TOP - LH / 2
    n = max(2, round((z_hi - z_lo) / 0.043) + 1)
    p = (z_hi - z_lo) / (n - 1)
    print('INFO links', n, 'pitch', round(p, 4))
    for i in range(n):
        z = z_hi - i * p
        u = (1, 0, 0) if i % 2 == 0 else (0, 1, 0)
        t = torus((cx, 0, z), W / 2 - 0.0065, 0.0065, u, (0, 0, 1), 12, 6,
                  stretch=(LH / 2 - 0.0065) / (W / 2 - 0.0065))
        join(bm, paint(t, R, 'chain'))
node(bm, 'sign', [mat, mr], root, (0, 0, TOP))
finish13(ID, root)

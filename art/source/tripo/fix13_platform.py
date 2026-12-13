"""Грузовые платформы носильщика att_platform_1…3 (приёмка 13), зовут att_platform_<n>_fix.py.
- настил в плане был параллелограммом — выровнен;
- высота по записи: сжаты по Z настил и борта, рельсы и огрызок построены заново (двутавры 7/6 см);
- рельсы — между осями ровно 0,87 м, огрызок крепления один, под серединой настила (у 2-го уровня модель
  несла два огрызка по бокам);
- ширина 1,3, глубина 1,7. Число желобков и вырезов — как на принятой картинке."""
from statistics import median
from fix13_kit import *


def rail(x, y0, y1, h):
    """двутавр вдоль Y: подошва, стенка, головка"""
    wb, wt, ww, tf = 0.092, 0.074, 0.028, h * 0.26
    pr = [(-wb / 2, 0), (wb / 2, 0), (wb / 2, tf), (ww / 2, tf), (ww / 2, h - tf), (wt / 2, h - tf),
          (wt / 2, h), (-wt / 2, h), (-wt / 2, h - tf), (-ww / 2, h - tf), (-ww / 2, tf), (-wb / 2, tf)]
    return extrude_profile([(x + a, z) for a, z in pr], 1, y0, y1)


def platform(ident, H, rail_h, deck_h, rail_quad, stub_quad, flat=False, backing=False):
    root, bm, mat, pts = start(ident)
    deskew(bm, 1, 0, shear_outline(bm, 1, 0))          # передний и задний торцы — прямо
    z_top = median([ray_z(bm, x, y) for x in (-0.25, 0.0, 0.25) for y in (-0.3, 0.0, 0.3) if ray_z(bm, x, y)])
    z_bot = median([ray_z(bm, x, y, True) for x in (-0.22, 0.22) for y in (-0.3, 0.0, 0.3) if ray_z(bm, x, y, True)])
    print('DECK', round(z_bot, 4), round(z_top, 4))
    z_cut = z_bot - 0.012
    cut(bm, (0, 0, z_cut), (0, 0, 1))
    under = take(bm, lambda c, f: c.z < z_cut)         # рельсы и огрызки — долой
    under.free()
    cap(bm, name='deck_bottom')
    lo, hi = bounds(bm)
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    sx, sy = 1.3 / (hi.x - lo.x), 1.7 / (hi.y - lo.y)
    zk = [(z_bot, rail_h), (z_top, rail_h + deck_h), (hi.z, H)]
    warp(bm, lambda c: ((c.x - cx) * sx, (c.y - cy) * sy, pw(c.z, zk)))
    if flat:
        flatten(bm, rail_h, rail_h + deck_h, H)
    mr, R = concept(ident, {'rail': rail_quad, 'stub': stub_quad}, cols=2, cell=256, rough=0.6)
    if backing:                                        # щели между листами не просвечивают насквозь
        join(bm, paint(prism((-0.6, -0.8, rail_h + 0.004), (0.6, 0.8, rail_h + 0.022)), R, 'stub'))
    for x in (-0.435, 0.435):
        join(bm, paint(rail(x, -0.81, 0.81, rail_h + 0.006), R, 'rail'))
    pin = rod([(0, 0, 0.0), (0, 0, rail_h + 0.004)], 0.055, 14)
    collar = rod([(0, 0, rail_h - 0.022), (0, 0, rail_h + 0.006)], 0.082, 16)
    join(bm, paint(pin, R, 'stub'))
    join(bm, paint(collar, R, 'stub'))
    node(bm, 'Body', [mat, mr], root, (0, 0, 0))
    finish13(ident, root)


def flatten(bm, z0, z1, H):
    """3-й уровень чистый: настил, кромки и боковые рамы — в плоскости"""
    bm.normal_update()
    xs = sorted(abs(v.co.x) for v in bm.verts if v.co.z > z1 + 0.06)
    inner, outer = xs[int(len(xs) * 0.04)], xs[int(len(xs) * 0.96)]
    print('FRAME x', round(inner, 3), round(outer, 3))

    def fn(c):
        if abs(c.z - z1) < 0.022:
            c.z = z1
        elif abs(c.z - z0) < 0.022:
            c.z = z0
        if c.z > z1 + 0.035:
            s = 1 if c.x > 0 else -1
            mid = (inner + outer) / 2
            if abs(c.x) > mid and abs(abs(c.x) - outer) < 0.035:
                c.x = s * outer
            elif abs(c.x) <= mid and abs(abs(c.x) - inner) < 0.035:
                c.x = s * inner
        if c.z > H - 0.03:
            c.z = H
        return c
    warp(bm, fn)

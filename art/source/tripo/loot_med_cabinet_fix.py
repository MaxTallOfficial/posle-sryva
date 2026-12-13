"""Медицинский шкаф: глубина 0,40; четыре дверцы на внешних кромках, стекло тёмное непрозрачное с одной трещиной, внутри пустые полки.
art/source/lib/brun.sh art/source/tripo/loot_med_cabinet_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('loot_med_cabinet')
yl = front_y(body, -0.14, 0.7)
yu = front_y(body, -0.34, 1.25)
print('Y low', round(yl, 3), 'up', round(yu, 3))
enamel = tone(body, lambda c, n: n.y > 0.9 and 0.4 < c.z < 1.4)
glass = solid((0.15, 0.18, 0.19), 0.12)
g = np.clip(1 - np.abs((np.arange(256)[None, :] + np.arange(256)[:, None]) % 512 - 190) / 46, 0, 1)
glass = np.clip(glass + g[..., None] * 0.055, 0, 1).astype(np.float32)
atlas = Atlas('loot_med_cabinet', {'back': [v * 0.9 for v in enamel], 'inside': [v * 0.55 for v in enamel], 'shelf': [v * 0.75 for v in enamel],
                                   'glass': glass, 'crack': (0.78, 0.82, 0.82)}, roughness=0.55)
# имя: (x0, x1, z0, z1), y лица, сторона петли
XL, XR, XM = -0.363, 0.354, -0.004
DOORS = {'door_l': ((XL, XM, 0.812, 1.678), yu, -1), 'door_r': ((XM, XR, 0.812, 1.678), yu, 1),
         'door_low_l': ((XL, XM, 0.182, 0.808), yl, -1), 'door_low_r': ((XM, XR, 0.182, 0.808), yl, 1)}
PANES = {'door_l': (-0.308, -0.058, 0.868, 1.622), 'door_r': (0.05, 0.296, 0.868, 1.622)}
bm = newbm(body)
parts = {}
for name, (rc, y, s) in DOORS.items():
    hinge = lambda c, rc=rc, y=y, s=s: rc[2] < c.z < rc[3] and c.y < y - 0.008 and (-0.39 < c.x <= rc[0] if s < 0 else rc[1] <= c.x < 0.39)
    d = carve(bm, rc, y + 0.03, also=hinge)
    if name in PANES:
        x0, x1, z0, z1 = PANES[name]
        near = lambda f: any(x0 - 0.05 < v.co.x < x1 + 0.05 and z0 - 0.05 < v.co.z < z1 + 0.05 for v in f.verts)
        cut_faces(d, near, [((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))])
        print('DROP', name, drop(d, lambda c, n: x0 < c.x < x1 and z0 < c.z < z1 and c.y > y - 0.012))
        G = y + 0.012
        ngon(d, atlas, 'glass', [(x0 - 0.008, G, z0 - 0.008), (x1 + 0.008, G, z0 - 0.008), (x1 + 0.008, G, z1 + 0.008), (x0 - 0.008, G, z1 + 0.008)], up=(0, -1, 0))
        for ax, at, a, b in (((0, x0, z0, z1)), (0, x1, z0, z1), (2, z0, x0, x1), (2, z1, x0, x1)):
            P = [(at, y, a), (at, y, b), (at, G, b), (at, G, a)] if ax == 0 else [(a, y, at), (b, y, at), (b, G, at), (a, G, at)]
            ngon(d, atlas, 'back', P)
        add_box(d, atlas, 'back', (rc[0] + 0.004, y + 0.018, rc[2] + 0.004), (rc[1] - 0.004, y + 0.032, rc[3] - 0.004))
    else:
        add_box(d, atlas, 'back', (rc[0] + 0.004, y + 0.018, rc[2] + 0.004), (rc[1] - 0.004, y + 0.032, rc[3] - 0.004))
    parts[name] = d
# одна длинная трещина по правому стеклу
crack = [(0.268, 1.585), (0.236, 1.505), (0.214, 1.49), (0.188, 1.39), (0.19, 1.345), (0.146, 1.255), (0.12, 1.235), (0.094, 1.13), (0.07, 1.075)]
for (ax, az), (bx, bz) in zip(crack, crack[1:]):
    t = Vector((bx - ax, 0, bz - az)).normalized()
    w = Vector((-t.z, 0, t.x)) * 0.0028
    a, b = Vector((ax, yu + 0.0105, az)), Vector((bx, yu + 0.0105, bz))
    ngon(parts['door_r'], atlas, 'crack', [a - w, b - w, b + w, a + w], up=(0, -1, 0))
# прежние полки и вмятины за стеклом — долой
print('DROP inside', drop(bm, lambda c, n: XL < c.x < XR and 0.19 < c.z < 1.67 and c.y < 0.166 and not (0.79 < c.z < 0.83)))
for z0, z1, y, shelves in ((0.812, 1.678, yu, (1.1, 1.4)), (0.182, 0.808, yl, (0.49,))):
    cavity_box(bm, atlas, (XL, y + 0.004, z0), (XR, 0.168, z1))
    for z in shelves:
        add_box(bm, atlas, 'shelf', (XL + 0.004, y + 0.05, z), (XR - 0.004, 0.164, z + 0.016))
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
for name, (rc, y, s) in DOORS.items():
    add_part(root, mats, parts[name], name, (rc[0] if s < 0 else rc[1], y - 0.014, (rc[2] + rc[3]) / 2))
points(root, use=(0, -0.8, 0), loot=(0, 0, 1.2))
done('loot_med_cabinet')

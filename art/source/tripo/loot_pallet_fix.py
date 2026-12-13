"""Поддон с коробками: ширина 1,2 м; верхняя передняя левая коробка box_top отделена по швам (своя коробка, картон с concept.png), лента остаётся на корпусе, под коробкой — соседние стенки.
art/source/lib/brun.sh art/source/tripo/loot_pallet_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

root, body, mat = prep('loot_pallet')
atlas = Atlas('loot_pallet', {'face': crop('loot_pallet', [(176, 236), (241, 248), (241, 345), (176, 334)], gain=1.12),
                              'side': crop('loot_pallet', [(176, 340), (241, 352), (241, 440), (176, 432)], gain=1.0),
                              'top': crop('loot_pallet', [(176, 236), (241, 248), (241, 345), (176, 334)], gain=1.28),
                              'deep': (0.30, 0.20, 0.11)})
D = SIZE['loot_pallet'][1] / 2
XS, YS, ZS = -0.006, 0.0, 0.860
SA, SB = -0.362, -0.233
bm = newbm(body)
yf = ray(body, (-0.47, -10, 1.0), (0, 1, 0)).y
ys = ray(body, (-0.30, -10, 1.0), (0, 1, 0)).y
zt = ray(body, (-0.47, -0.17, 3), (0, 0, -1)).z
zs = ray(body, (-0.30, -0.17, 3), (0, 0, -1)).z
print('BOX front', round(yf, 3), 'strap', round(ys, 3), 'top', round(zt, 3), 'strap', round(zs, 3))
region = lambda f: (min(v.co.x for v in f.verts) < XS and min(v.co.y for v in f.verts) < YS + 0.01 and max(v.co.z for v in f.verts) > ZS - 0.01)
for co, no in (((XS, 0, 0), (1, 0, 0)), ((0, YS, 0), (0, 1, 0)), ((0, 0, ZS), (0, 0, 1)), ((SA, 0, 0), (1, 0, 0)), ((SB, 0, 0), (1, 0, 0))):
    bisect_where(bm, region, co, no)
inbox = lambda c: c.x < XS and c.y < YS and c.z > ZS and not SA < c.x < SB
bmesh.ops.delete(bm, geom=[f for f in bm.faces if inbox(f.calc_center_median())], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# соседние стенки под вынутой коробкой: низ, задняя, правая
def wall(tile, *q):
    paint_faces(bm, [bm.faces.new([bm.verts.new(p) for p in q])], atlas, tile)
x0 = -0.565
wall('top', (x0, yf + 0.012, ZS), (XS, yf + 0.012, ZS), (XS, YS, ZS), (x0, YS, ZS))
wall('side', (x0, YS, ZS), (XS, YS, ZS), (XS, YS, zt - 0.02), (x0, YS, zt - 0.02))
wall('side', (XS, yf + 0.012, ZS), (XS, YS, ZS), (XS, YS, zt - 0.02), (XS, yf + 0.012, zt - 0.02))
box = bmesh.new()
lo = (x0, max(yf, ys + 0.014), ZS + 0.004)
hi = (XS - 0.004, YS - 0.004, min(zt + 0.02, zs - 0.008))
add_box(box, atlas, 'face', lo, hi, mi=1, bevel=0.022)
box.normal_update()
paint_faces(box, [f for f in box.faces if f.normal.z > 0.6], atlas, 'top')
paint_faces(box, [f for f in box.faces if abs(f.normal.x) > 0.6], atlas, 'side')
set_body(body, bm)
body.data.materials.append(atlas.mat)
add_part(root, [mat, atlas.mat], box, 'box_top', ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, ZS))
points(root, use=(0, -D - 0.6, 0), loot=(0, 0, 1.25))
done('loot_pallet')

"""Катушки трансформатора: размер 1,8 × 0,8 × 1,4 м (катушки слегка овальные). Перепонки и сросшиеся стойки убраны: от модели остаются три катушки, балки и стойки построены заново (ржавый металл — с concept.png), между катушками и балками чисто.
art/source/lib/brun.sh art/source/tripo/transformer_coils_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

root, body, mat = prep('transformer_coils', straight=False)
atlas = Atlas('transformer_coils', {
    'beam': crop('transformer_coils', [(48, 86), (498, 178), (498, 213), (48, 120)], gain=0.95),
    'top': crop('transformer_coils', [(100, 42), (540, 128), (492, 164), (58, 78)], gain=0.9),
    'post': crop('transformer_coils', [(88, 140), (128, 150), (128, 192), (88, 182)], gain=0.85),
    'low': crop('transformer_coils', [(34, 434), (535, 528), (535, 570), (34, 476)], gain=0.9)})
bm = newbm(body)
CX = (-0.603, -0.003, 0.589)
for z in (0.28, 1.066):
    bisect_where(bm, lambda f: True, (0, 0, z), (0, 0, 1))
coil = lambda c: 0.28 < c.z < 1.066 and min(abs(c.x - x) for x in CX) < 0.296
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not coil(f.calc_center_median())], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
print('COILS faces', len(bm.faces))
for x in CX:
    add_box(bm, atlas, 'post', (x - 0.11, -0.135, 0.2), (x + 0.11, 0.135, 1.24), bevel=0.018)
add_box(bm, atlas, 'beam', (-0.86, -0.25, 1.19), (0.86, 0.25, 1.4), bevel=0.028)
add_box(bm, atlas, 'low', (-0.9, -0.31, 0.0), (0.9, 0.31, 0.245), bevel=0.028)
# верх балок — своя плитка
bm.normal_update()
paint_faces(bm, [f for f in bm.faces if f.material_index == 1 and f.normal.z > 0.9 and f.calc_center_median().z > 0.2], atlas, 'top')
body.data.materials.append(atlas.mat)
set_body(body, bm)
empty('hit', root, (CX[1], front_y(body, CX[1], 0.7), 0.7))
done('transformer_coils')

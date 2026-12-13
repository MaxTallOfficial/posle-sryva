"""Оружейный ящик: ширина 1,3 м; крышка lid (верх по шву защёлок) на задних петлях, внутри ложемент; белый трафарет на передней стенке.
art/source/lib/brun.sh art/source/tripo/loot_mil_weapon_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

root, body, mat = prep('loot_mil_weapon')
olive = lk.sample(body, lambda c, n: n.y < -0.8 and 0.05 < c.z < 0.18)
atlas = Atlas('loot_mil_weapon', {'back': [v * 0.7 for v in olive], 'inside': (0.10, 0.11, 0.085), 'foam': (0.15, 0.15, 0.15),
                                  'white': (0.83, 0.82, 0.76), 'metal': (0.24, 0.22, 0.20)})
D = SIZE['loot_mil_weapon'][1] / 2
ZC = 0.24
bm = newbm(body)
bisect_where(bm, lambda f: True, (0, 0, ZC), (0, 0, 1))
lid = take(bm, lambda c, f: c.z > ZC)
print('PART lid faces', len(lid.faces))
edges = open_edges(lid)
cap_ = fill(lid, edges)
paint_faces(lid, cap_, atlas, 'back')
bmesh.ops.recalc_face_normals(lid, faces=lid.faces[:])
hole = open_edges(bm, lambda p: abs(p.z - ZC) < 0.003)
W, T = 0.565, 0.13
clamp = lambda p: Vector((min(max(p.x, -W), W), min(max(p.y, -T), T), ZC))
rim, new = extrude(bm, hole, clamp)
paint_faces(bm, rim, atlas, 'back')
wall, new2 = extrude(bm, new, lambda p: Vector((p.x, p.y, 0.05)))
floor = fill(bm, new2)
paint_faces(bm, wall + floor, atlas, 'inside')
for x in (-0.36, 0.02, 0.34):
    add_box(bm, atlas, 'foam', (x - 0.03, -T, 0.05), (x + 0.03, T, 0.11), bevel=0.01)
stencil(bm, atlas, 'white', 'КЗ-047  •  012', 0.062, 0.0, 0.085)
# петли заново: лента от верхней петли по задней стенке вниз до бочонка на шве — крышка откидывается без зазора
ybk = max(v.co.y for v in lid.verts if abs(v.co.z - ZC) < 0.004 and 0.15 < abs(v.co.x) < 0.5)
ytop = ray(lid, (0.33, 10, 0.33), (0, -1, 0)).y
xs = [v.co.x for v in lid.verts if v.co.z > 0.375 and v.co.y > 0.05]
for x in (sum(x for x in xs if x < 0) / max(1, sum(x < 0 for x in xs)), sum(x for x in xs if x > 0) / max(1, sum(x > 0 for x in xs))):
    print('HINGE x', round(x, 3), 'back', round(ybk, 3), round(ytop, 3))
    add_box(lid, atlas, 'metal', (x - 0.045, min(ybk, ytop) - 0.004, ZC + 0.008), (x + 0.045, max(ybk, ytop) + 0.012, 0.365), bevel=0.004)
    add_box(lid, atlas, 'metal', (x - 0.06, ybk - 0.004, ZC - 0.016), (x + 0.06, ybk + 0.03, ZC + 0.016), bevel=0.012)
    add_box(bm, atlas, 'metal', (x - 0.045, ybk - 0.008, ZC - 0.07), (x + 0.045, ybk + 0.012, ZC - 0.012), bevel=0.004)
set_body(body, bm)
body.data.materials.append(atlas.mat)
add_part(root, [mat, atlas.mat], lid, 'lid', (0, ybk + 0.013, ZC))
points(root, use=(0, -D - 0.5, 0), loot=(0, 0, 0.5))
done('loot_mil_weapon')

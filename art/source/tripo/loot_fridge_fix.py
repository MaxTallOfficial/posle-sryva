"""Холодильник: дверцы door_top (морозилка) и door на правых петлях, за ними белёсая камера с полками.
art/source/lib/brun.sh art/source/tripo/loot_fridge_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

root, body, mat = prep('loot_fridge')
enamel = lk.sample(body, lambda c, n: n.y < -0.8 and 0.6 < c.z < 1.2)
atlas = Atlas('loot_fridge', {'back': [v * 0.92 for v in enamel], 'inside': (0.50, 0.53, 0.52), 'shelf': (0.36, 0.38, 0.38), 'plinth': (0.24, 0.17, 0.12)})
D = SIZE['loot_fridge'][1] / 2
YL = -0.145
ZS, ZB = 1.317, 0.127
bm = newbm(body)
# где на самом деле боковые стенки: корпус кзади уже переднего торца, полость держим внутри них
bpy.context.view_layer.update()
_side = lambda d: [h for h in (ray(bm, (-d * 2, y, z), (d, 0, 0)) for y in (-0.1, 0.0, 0.1, 0.2) for z in (0.3, 0.8, 1.2, 1.5)) if h]
xil = max(h.x for h in _side(1)) + 0.025
xir = min(h.x for h in _side(-1)) - 0.025
print('WALLS', round(xil, 3), round(xir, 3))
top = carve_front(bm, atlas, 'door_top', -0.4, 0.4, ZS, 1.8, YL)
low = carve_front(bm, atlas, 'door', -0.4, 0.4, ZB, ZS, YL)
# камера: весь торец корпуса вытянут назад, спереди — рама дверного проёма и перемычка
hole = open_edges(bm)
xs = [v.co.x for e in hole for v in e.verts if 0.4 < v.co.z < 1.2]
xl, xr = min(xs), max(xs)
zt = max(v.co.z for e in hole for v in e.verts)
print('HOLE', round(xl, 3), round(xr, 3), round(zt, 3))
# двумя шагами: сразу за торцом заходим внутрь стенок, дальше прямо назад
side, mid = extrude(bm, hole, lambda p: Vector((min(max(p.x, xil), xir), max(p.y, YL) + 0.02, min(max(p.z, ZB + 0.02), zt - 0.09))))
side2, new = extrude(bm, mid, lambda p: Vector((p.x, 0.2, p.z)))
side += side2
cap_ = fill(bm, new)
paint_faces(bm, side + cap_, atlas, 'inside')
# верх цоколя перед проёмом: кромку среза кладём ровно и красим под цоколь, пол внутри — отдельной плитой
ledge = [f for f in side if f.is_valid and min(v.co.y for v in f.verts) < YL - 0.006 and max(v.co.z for v in f.verts if v.co.y < YL - 0.006) < ZB + 0.1]
for v in {v for f in ledge for v in f.verts}:
    if v.co.y < YL - 0.006:
        v.co.z = min(v.co.z, ZB - 0.004)
paint_faces(bm, ledge, atlas, 'plinth')
add_box(bm, atlas, 'inside', (xil - 0.005, YL + 0.004, ZB + 0.012), (xir + 0.005, 0.2, ZB + 0.032), bevel=0.004)
bmesh.ops.recalc_face_normals(bm, faces=list({*side, *cap_, *(f for e in hole if e.is_valid for f in e.link_faces)}))
for lo, hi in (((xl + 0.004, YL, ZB), (xl + 0.05, YL + 0.03, zt - 0.04)), ((xr - 0.05, YL, ZB), (xr - 0.004, YL + 0.03, zt - 0.04)),
               ((xl + 0.03, YL, ZB), (xr - 0.03, YL + 0.03, ZB + 0.045)), ((xl + 0.03, YL, ZS - 0.03), (xr - 0.03, YL + 0.03, ZS + 0.03)),
               ((xl + 0.04, YL, zt - 0.065), (xr - 0.04, YL + 0.03, zt - 0.015))):
    add_box(bm, atlas, 'back', lo, hi, bevel=0.008)
for z in (0.55, 0.93):
    add_box(bm, atlas, 'shelf', (xil + 0.004, YL + 0.04, z), (xir - 0.004, 0.198, z + 0.018))
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
x_hinge = max((body.matrix_world @ v.co).x for v in body.data.vertices if abs(v.co.y - YL) < 0.01 and 0.3 < v.co.z < 1.2)
add_part(root, mats, top, 'door_top', (x_hinge, YL - 0.02, ZS))
add_part(root, mats, low, 'door', (x_hinge, YL - 0.02, ZB))
points(root, use=(0, -D - 0.6, 0), loot=(0, 0.02, 1.1))
done('loot_fridge')

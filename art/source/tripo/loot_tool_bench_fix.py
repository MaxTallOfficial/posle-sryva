"""Верстак: глубина 0,65; тумба собрана заново (ровная задняя стенка без надреза), ящики drawer_1…3 с коробами, фасады с модели.
art/source/lib/brun.sh art/source/tripo/loot_tool_bench_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('loot_tool_bench')
yd = front_y(body, -0.6, 0.745)
yu = front_y(body, -0.73, 0.5)
yb = wall(body, (-0.4, 10, 0.5), (0, -1, 0))
print('Y', round(yd, 3), round(yu, 3), round(yb, 3))
grey = tone(body, lambda c, n: n.y < -0.9 and -0.745 < c.x < -0.715 and 0.1 < c.z < 0.75)
side = tone(body, lambda c, n: n.x < -0.8 and c.x < -0.6 and 0.1 < c.z < 0.7)
atlas = Atlas('loot_tool_bench', {'wall': side, 'front': grey, 'inside': [v * 0.45 for v in grey], 'tray': [v * 0.7 for v in grey]})
X0, X1 = -0.711, -0.13
rows = ((0.562, 0.773), (0.33, 0.553), (0.071, 0.318))
bm = newbm(body)
drawers = []
for z0, z1 in rows:
    d = carve(bm, (X0, X1, z0, z1), yu + 0.02)
    drawers.append(d)
# старая тумба — долой; всё ниже столешницы левее полки
under = lambda f: min(v.co.x for v in f.verts) < -0.09 and min(v.co.z for v in f.verts) < 0.79
cut_faces(bm, under, [((-0.09, 0, 0), (1, 0, 0)), ((0, 0, 0.788), (0, 0, 1))])
print('DROP', drop(bm, lambda c, n: c.x < -0.09 and c.z < 0.788))
# косой надрез у стыка полки с тумбой: полка ровная до самой стенки
top = ray(body, (0.25, 0.0, 0.5), (0, 0, -1)).z
for v in bm.verts:
    if -0.1 < v.co.x < 0.06 and top < v.co.z < 0.45:
        v.co.z = top
print('SHELF', round(top, 3))
tmp = bmesh.new()
tmp.loops.layers.uv.new('UVMap')
framed_box(tmp, atlas, (-0.757, yu, 0.0), (-0.087, yb, 0.798), [(X0 - 0.003, X1 + 0.003, a - 0.003, b + 0.003) for a, b in rows],
           yb - yu - 0.05, bevel=0.008)
# рамка спереди — цветом фасада
tmp.normal_update()
paint_faces(tmp, [f for f in tmp.faces if f.normal.y < -0.9 and abs(f.calc_center_median().y - yu) < 1e-4], atlas, 'front')
add_bm(bm, tmp)
tmp.free()
for (z0, z1), d in zip(rows, drawers):
    y0, y1 = yd + 0.005, yd + 0.44
    add_box(d, atlas, 'tray', (X0 + 0.004, y0, z0 + 0.004), (X1 - 0.004, y0 + 0.02, z1 - 0.004))
    add_box(d, atlas, 'tray', (X0 + 0.02, y0 + 0.02, z0 + 0.014), (X1 - 0.02, y1, z0 + 0.028))
    for x in (X0 + 0.02, X1 - 0.036):
        add_box(d, atlas, 'tray', (x, y0 + 0.02, z0 + 0.028), (x + 0.016, y1, z1 - 0.06))
    add_box(d, atlas, 'tray', (X0 + 0.036, y1 - 0.016, z0 + 0.028), (X1 - 0.036, y1, z1 - 0.06))
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
for i, ((z0, z1), d) in enumerate(zip(rows, drawers), 1):
    add_part(root, mats, d, f'drawer_{i}', ((X0 + X1) / 2, yd, (z0 + z1) / 2))
points(root, use=(-0.42, -0.93, 0), loot=(-0.42, 0, 0.85))
done('loot_tool_bench')

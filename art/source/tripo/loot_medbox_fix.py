"""Настенная аптечка: перекос убран, глубина 0,18 м; дверца door на левой петле, крест перерисован чёткий (зелёный квадрат, белый крест с равными толстыми плечами); низ на 1,0 м, как в finish.json.
art/source/lib/brun.sh art/source/tripo/loot_medbox_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

root, body, mat = prep('loot_medbox', shear=True)
enamel = lk.sample(body, lambda c, n: abs(n.x) > 0.8 and 0.1 < c.z < 0.4)
atlas = Atlas('loot_medbox', {'back': [v * 0.95 for v in enamel], 'inside': (0.40, 0.38, 0.33), 'shelf': (0.52, 0.50, 0.44),
                              'green': solid((0.27, 0.49, 0.22), 0.1), 'white': solid((0.93, 0.92, 0.87), 0.06)})
s = 0.575 / 800
X = lambda u: (u - 400) * s
Z = lambda v: 0.25 - (v - 400) * s
D = SIZE['loot_medbox'][1] / 2
F = [front_y(body, X(u), Z(v)) for u in (170, 620) for v in (140, 660)]
print('Y front', [round(y, 3) for y in F])
YL = max(F) + 0.022
bm = newbm(body)
door = carve_front(bm, atlas, 'door', X(106), X(679), Z(708), Z(92), YL, cavity=D - 0.025)
add_box(bm, atlas, 'shelf', (X(120), YL + 0.012, 0.24), (X(665), D - 0.028, 0.255))
# крест: сетка клеток по поверхности дверцы
tree = BVHTree.FromBMesh(door)
S, L, W = 0.116, 0.087, 0.030
cuts = [-S, -L, -W, W, L, S]
sign = bmesh.new()
sign.loops.layers.uv.new('UVMap')
cz = 0.257
for i in range(5):
    for j in range(5):
        xa, xb, za, zb = cuts[i], cuts[i + 1], cuts[j], cuts[j + 1]
        cross = (i == 2 and 1 <= j <= 3) or (j == 2 and 1 <= i <= 3)
        n = 2
        V = [[sign.verts.new(on_front(tree, xa + (xb - xa) * a / n, cz + za + (zb - za) * b / n, 0.0022)) for b in range(n + 1)] for a in range(n + 1)]
        faces = [sign.faces.new((V[a][b], V[a + 1][b], V[a + 1][b + 1], V[a][b + 1])) for a in range(n) for b in range(n)]
        paint_faces(sign, faces, atlas, 'white' if cross else 'green')
add_bm(door, sign)
set_body(body, bm)
body.data.materials.append(atlas.mat)
add_part(root, [mat, atlas.mat], door, 'door', (X(118), YL - 0.03, Z(708)))
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.parent is root:
        o.location.z += 1.0
points(root, floor=(0, 0, 0), use=(0, -D - 0.5, 0), loot=(0, 0.0, 1.25))
done('loot_medbox')

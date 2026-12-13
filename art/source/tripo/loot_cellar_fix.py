"""Погреб: высота 0,3 м; крышка lid (доски, петли-полосы, кольцо) на петлях у заднего бруса, под ней тёмный лаз.
art/source/lib/brun.sh art/source/tripo/loot_cellar_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

root, body, mat = prep('loot_cellar')
wood = lk.sample(body, lambda c, n: n.z > 0.8 and abs(c.x) < 0.4 and -0.2 < c.y < 0.1)
atlas = Atlas('loot_cellar', {'back': [v * 0.7 for v in wood], 'inside': (0.07, 0.052, 0.035)})
s = 1.38 / 784
X = lambda u: (u - 392) * s
Y = lambda v: -(v - 392) * s
D = SIZE['loot_cellar'][1] / 2
x0, x1, y0, y1 = X(97), X(677), Y(632), Y(194)
# плоскость досок: по лучам сверху
P = [(y, ray(body, (x, y, 2), (0, 0, -1)).z) for x in (X(150), X(330), X(470), X(640)) for y in np.linspace(-0.2, 0.2, 9)]
kz, z0 = np.polyfit([p[0] for p in P], [p[1] for p in P], 1)
plane = lambda y: z0 + kz * y
print('PLANE', round(float(z0), 3), round(float(kz), 3))
bm = newbm(body)
over = lambda f: (min(v.co.x for v in f.verts) < x1 + 0.01 and max(v.co.x for v in f.verts) > x0 - 0.01
                  and min(v.co.y for v in f.verts) < y1 + 0.01 and max(v.co.y for v in f.verts) > y0 - 0.01
                  and max(v.co.z - plane(v.co.y) for v in f.verts) > -0.07)
for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))):
    bisect_where(bm, over, co, no)
ring = lambda c: math.hypot(c.x - X(398), c.y - Y(578)) < 0.138 and c.z > plane(c.y) + 0.006
inlid = lambda c: (x0 < c.x < x1 and y0 < c.y < y1 and c.z > plane(c.y) - 0.075) or ring(c)
lid = take(bm, lambda c, f: inlid(c))
print('PART lid faces', len(lid.faces))
near = lambda p: x0 - 0.02 < p.x < x1 + 0.02 and y0 - 0.02 < p.y < y1 + 0.02 and p.z > 0.05
side, new = extrude(lid, open_edges(lid, near), lambda p: Vector((p.x, p.y, min(plane(p.y) - 0.045, p.z - 0.004))))
cap_ = fill(lid, new)
paint_faces(lid, side + cap_, atlas, 'back')
bmesh.ops.recalc_face_normals(lid, faces=lid.faces[:])
hole = open_edges(bm, near)
side, new = extrude(bm, hole, lambda p: Vector((p.x, p.y, 0.035)))
cap_ = fill(bm, new)
paint_faces(bm, side + cap_, atlas, 'inside')
print('open lid', len(open_edges(lid)), 'body', len(open_edges(bm, near)))
set_body(body, bm)
body.data.materials.append(atlas.mat)
add_part(root, [mat, atlas.mat], lid, 'lid', (0, y1, plane(y1)))
points(root, use=(0, -D - 0.5, 0), loot=(0, -0.03, 0.3))
done('loot_cellar')

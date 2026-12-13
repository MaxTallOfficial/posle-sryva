"""deco_boat: корма закрыта дощатым щитом (4 доски, фактура досок с концепта), щель под бортом прижата к земле;
ширина 1,5 -> 1,3 м.
art/source/lib/brun.sh art/source/tripo/deco_boat_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
from mathutils.bvhtree import BVHTree
from b4_kit import *

ID = 'deco_boat'
root, body = load(ID)
lo, hi = bounds()
scale_all(1, 1.3 / (hi.y - lo.y), 1)


def ground(P):
    P[P[:, 2] < 0.06, 2] = 0.0
    return P


remap(body, ground)
# наклонный транец корпуса: луч с кормы
me = body.data
tree = BVHTree.FromPolygons([v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
zs, xs = [], []
for z in np.arange(0.06, 0.47, 0.04):
    for y in (-0.22, -0.14, 0.14, 0.22):
        hit = tree.ray_cast(Vector((-3, y, z)), Vector((1, 0, 0)))[0]
        if hit and hit.x < -1.2:
            zs.append(z); xs.append(hit.x)
k, x0 = np.polyfit(zs, xs, 1)
print('TRANSOM x0', round(x0, 3), 'k', round(k, 3), len(xs))
A = sample(ID, [(625 / 2048, 1040 / 2048), (940 / 2048, 1092 / 2048), (935 / 2048, 1116 / 2048), (622 / 2048, 1064 / 2048)], (256, 48))
A = 0.65 * A.mean(1, keepdims=True) + 0.35 * A          # волокно строго вдоль доски, без косых полос изометрии
A[..., 3] = 1
wood = image_mat('boat_plank', A)
b = Builder([wood], 1.0)
for i, (z0, z1, h0, h1) in enumerate(((0.0, 0.135, 0.59, 0.585), (0.142, 0.275, 0.58, 0.55), (0.282, 0.415, 0.545, 0.47),
                                       (0.422, 0.535, 0.455, 0.3))):
    f = lambda z: x0 + k * z - 0.028 - (0.004 if i % 2 else 0)       # лицо доски
    g = lambda z: x0 + k * z + 0.03
    b.hexa([(f(z0), -h0, z0), (g(z0), -h0, z0), (g(z0), h0, z0), (f(z0), h0, z0),
            (f(z1), -h1, z1), (g(z1), -h1, z1), (g(z1), h1, z1), (f(z1), h1, z1)], 0, bevel=0.012)
board = b.object('transom', root)
join(body, [board])
export(ID)

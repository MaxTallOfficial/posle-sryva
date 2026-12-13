"""mine_portal_deep — высота 4,5 м, глубина 3,0 м (по осям), низ на нуле; верх арки проёма поднят до 2/3 высоты."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *
from mathutils.bvhtree import BVHTree


def arch_top(bm):
    """верх проёма: пока луч спереди уходит внутрь (за середину глубины), это ещё проём; лучшая из проб по ширине"""
    tree = BVHTree.FromBMesh(bm)
    lo, hi = bounds(bm)
    top = []
    for i in range(-12, 13):
        z = 1.0
        while z < hi.z:
            h = tree.ray_cast(Vector((i * 0.05, lo.y - 1, z)), Vector((0, 1, 0)))[0]
            if h is None or h.y <= 0:
                break
            z += 0.005
        top.append(z)
    return max(top)


root, bm, mat, pts = start('mine_portal_deep')
fit_size(bm, (6, 3.0, 4.5), only=(1, 2))
a = arch_top(bm)
print('ARCH before', round(a, 3))
warp(bm, lambda co: (co.x, co.y, pw(co.z, [(0, 0), (a, 3.0), (4.5, 4.5)])))
print('ARCH after', round(arch_top(bm), 3))
tripo_export('mine_portal_deep', root, {'Body': (bm, (0, 0, 0))}, [mat], pts, angle=38)

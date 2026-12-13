"""Насадки-культиваторы 2 и 3 уровня: вал с дисками и зубьями — узел Tines (ось X через начало узла), глубина 0,45
(зубья вытянуты по радиусу от вала, вал не толще), точка Stub."""
import os, sys, math
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

RS = 0.045                                                     # радиус вала: внутри него не тянем


def build(ident, xc, ztop=0.545, zlow=0.22, depth=0.45):
    root, body, bm, mat = start(ident)

    def shaft_end(s):
        P = [v.co for v in bm.verts if v.co.x * s > 0.41 and abs(v.co.z - 0.455) < 0.035]
        return ((min(p.y for p in P) + max(p.y for p in P)) / 2, (min(p.z for p in P) + max(p.z for p in P)) / 2,
                sum(p.x for p in P) / len(P))

    (y0, z0, x0), (y1, z1, x1) = shaft_end(-1), shaft_end(1)
    yaw = math.atan2(y1 - y0, x1 - x0)
    print('SHAFT yaw', round(math.degrees(yaw), 2), 'y', round(y0, 3), round(y1, 3), 'z', round(z0, 3), round(z1, 3))
    bm.transform(Matrix.Rotation(-yaw, 4, 'Z'))
    ya = sum(v.co.y for v in bm.verts if abs(v.co.x) > 0.41 and abs(v.co.z - 0.455) < 0.035) / \
        sum(1 for v in bm.verts if abs(v.co.x) > 0.41 and abs(v.co.z - 0.455) < 0.035)
    A = V(0, ya, (z0 + z1) / 2)
    for x in (-xc, xc):
        cut(bm, (x, 0, 0), (1, 0, 0), lambda c, x=x: c.z > zlow and abs(c.x - x) < 0.05)
    cut(bm, (0, 0, ztop), (0, 0, 1), lambda c: abs(c.x) < xc + 0.02 and abs(c.z - ztop) < 0.05)
    T = split(bm, lambda c: (abs(c.x) > xc and c.z > zlow) or c.z > ztop, name='Tines')
    capall({'body': bm, 'Tines': T})

    R = [(v, math.hypot(v.co.y - A.y, v.co.z - A.z), v.co.y - A.y, v.co.z - A.z) for v in T.verts]

    def width(k):
        ys = [dy * ((RS + (r - RS) * k) / r if r > RS else 1.0) for v, r, dy, dz in R]
        return max(ys) - min(ys)

    a, b = 0.8, 1.8
    for _ in range(40):
        m = (a + b) / 2
        a, b = (m, b) if width(m) < depth else (a, m)
    print('STRETCH', round(a, 3))
    for v, r, dy, dz in R:
        if r > RS:
            s = (RS + (r - RS) * a) / r
            v.co.y, v.co.z = A.y + dy * s, A.z + dz * s
    # середина по глубине — в нуле
    ys = [v.co.y for m_ in (bm, T) for v in m_.verts]
    dy0 = -A.y
    for m_ in (bm, T):
        for v in m_.verts:
            v.co.y += dy0
    A.y = 0.0
    set_body(body, bm)
    node(T, 'Tines', [mat], root, A)
    empty('Stub', root, V(0, 0, 0))
    done(ident)

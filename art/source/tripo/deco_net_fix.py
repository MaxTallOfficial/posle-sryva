"""deco_net: сплошное полотно заменено решёткой из канатов (ячея около 0,22 м, провис, привязана к трём столбам, низ на
0,375 м); лишние прутки внизу удалены вместе с полотном; высота 1,77 -> 1,5 м.
art/source/lib/brun.sh art/source/tripo/deco_net_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
import bmesh
from b4_kit import *

ID = 'deco_net'
root, body = load(ID)
me = body.data
P = coords(me); inv, adj = welded(me)
seen = -np.ones(len(adj), int); n = 0
for s in range(len(adj)):
    if seen[s] >= 0:
        continue
    st = [s]; seen[s] = n
    while st:
        i = st.pop()
        for j in adj[i]:
            if seen[j] < 0:
                seen[j] = n; st.append(j)
    n += 1
vc = seen[inv]
posts, drop = [], set()
for c in range(n):
    Q = P[vc == c]
    if np.ptp(Q[:, 0]) < 0.3:
        posts.append(Q)
    else:
        drop.add(c)
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[v for v in bm.verts if vc[v.index] in drop], context='VERTS')
bm.to_mesh(me); bm.free()
lo, hi = bounds()
scale_all(1, 1, 1.5 / hi.z)
P = coords(body.data)


def post(x, z):
    """центр и радиус столба на высоте z"""
    Q = P[(np.abs(P[:, 0] - x) < 0.2)]
    zs = np.unique(np.round(Q[:, 2], 2))
    band = Q[np.abs(Q[:, 2] - z) < 0.18]
    if not len(band):
        band = Q
    c = (band[:, :2].min(0) + band[:, :2].max(0)) / 2
    return Vector((c[0], c[1], z)), float(max(np.ptp(band[:, 0]), np.ptp(band[:, 1]))) / 2


XS = sorted(float((q[:, 0].min() + q[:, 0].max()) / 2) for q in posts)
print('POSTS', [round(x, 3) for x in XS])
rope = concept_mat('net_rope', ID, [(86 / 800, 150 / 800), (118 / 800, 159 / 800), (118 / 800, 170 / 800), (86 / 800, 161 / 800)])
b = Builder([rope], 3.0)
top = lambda u: 1.31 - 0.14 * math.sin(math.pi * u)
bot = lambda u: 0.42 - 0.045 * math.sin(math.pi * u)
for xa, xb in zip(XS, XS[1:]):
    ca, ra = post(xa, 0.85); cb, rb = post(xb, 0.85)
    ya, yb = ca.y - ra * 0.7, cb.y - rb * 0.7
    x0, x1 = xa + ra * 0.6, xb - rb * 0.6

    def at(u, v):                  # u вдоль пролёта, v: 0 верх, 1 низ
        z = top(u) + (bot(u) - top(u)) * v
        y = ya + (yb - ya) * u - 0.035 * math.sin(math.pi * u) * math.sin(math.pi * min(v, 0.85))
        return Vector((x0 + (x1 - x0) * u, y, z))

    for r in range(5):
        edge = r in (0, 4)
        b.tube([at(j / 10, r / 4) for j in range(11)], 0.018 if r == 0 else 0.013 if edge else 0.011, sides=4)
    for c in range(6):
        u = c / 5
        b.tube([at(u, v / 4) for v in range(5)], 0.011, sides=4)
    for c in range(1, 5):
        for r in (1, 2, 3):
            b.ball(at(c / 5, r / 4) + Vector((0, -0.004, 0)), 0.02, sub=1) if (c + r) % 2 == 0 else None
    for c in (1, 3):               # петли понизу, как на концепте
        a_, z_ = at(c / 5, 1), at((c + 1) / 5, 1)
        m = (a_ + z_) / 2 + Vector((0, 0, -0.07))
        b.tube([a_, a_.lerp(m, 0.6) + Vector((0, 0, -0.012)), m, z_.lerp(m, 0.6) + Vector((0, 0, -0.012)), z_], 0.009, sides=4)
# обмотки на столбах
for x in XS:
    for z, turns in ((1.31, 3), (0.43, 1)):
        for t in range(turns):
            c, r = post(x, z)
            zz = z + (t - (turns - 1) / 2) * 0.034
            c, r = post(x, zz)
            b.tube([Vector((c.x + math.cos(a) * (r * 0.93 + 0.008), c.y + math.sin(a) * (r * 0.93 + 0.008), zz + 0.008 * math.sin(a)))
                    for a in (2 * math.pi * i / 10 for i in range(11))], 0.017, sides=4, caps=False)
net = b.object('net', root)
join(body, [net])
export(ID)

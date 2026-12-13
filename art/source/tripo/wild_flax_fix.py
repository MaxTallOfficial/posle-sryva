"""wild_flax: был плоским. Стебли разложены пучками по кругу вокруг основания (по 10 стеблям модели): два левых с наклоном
оставлены, остальные разведены по кругу; куст 0,6 × 0,6 м, точка use — в центре куста.
art/source/lib/brun.sh art/source/tripo/wild_flax_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
import numpy as np
from b4_kit import *

ID = 'wild_flax'
ZC = 0.12
root, body = load(ID)
me = body.data
P = coords(me); inv, adj = welded(me)
pos = np.zeros((len(adj), 3)); pos[inv] = P
# стебли = связные куски выше ZC
comp = -np.ones(len(adj), int); n = 0
for s in range(len(adj)):
    if comp[s] >= 0 or pos[s, 2] <= ZC:
        continue
    st = [s]; comp[s] = n
    while st:
        i = st.pop()
        for j in adj[i]:
            if comp[j] < 0 and pos[j, 2] > ZC:
                comp[j] = n; st.append(j)
    n += 1
# короткие куски — листья, а не стебли: достаются своему стеблю вместе с низом
keep = [c for c in range(n) if pos[comp == c][:, 2].max() > 0.24]
comp = np.array([keep.index(c) if c in keep else -1 for c in comp])
n = len(keep)
# низ — к ближайшему по сетке стеблю; отдельные острова без стебля — к ближайшему по месту
front = [i for i in range(len(adj)) if comp[i] >= 0]
while front:
    new = []
    for i in front:
        for j in adj[i]:
            if comp[j] < 0:
                comp[j] = comp[i]; new.append(j)
    front = new
done_ = np.where(comp >= 0)[0]
for i in np.where(comp < 0)[0]:
    comp[i] = comp[done_[np.argmin(np.linalg.norm(pos[done_] - pos[i], axis=1))]]
# поворот пучка по вершине стебля
tops = {c: pos[comp == c][pos[comp == c][:, 2].argmax()] for c in range(n)}
order = sorted(range(n), key=lambda c: tops[c][0])
AIM = [None, None, 90, 270, 45, 300, 115, 0, 240]     # куда смотрит стебель, слева направо по вершинам; None — как был
ang = {c: 0.0 if AIM[k] is None else AIM[k] - math.degrees(math.atan2(tops[c][1], tops[c][0])) for k, c in enumerate(order)}
for c in order:
    print('STEM', np.round(tops[c], 2).tolist(), '->', ang[c])
vc = comp[inv]
fc = np.array([vc[max(p.vertices, key=lambda v: P[v, 2])] for p in me.polygons])
pieces = []
for c in order:
    faces = {p.index for p in me.polygons if fc[p.index] == c}
    if faces:
        pieces.append(piece(body, None, around((0, 0, 0), ang[c]), f'stem{c}', root, faces=faces))
# стебель, оставшийся без низа, доращивается до корня
for o in list(pieces):
    Q = coords(o.data)
    if Q[:, 2].min() > 0.04:
        low = Vector(Q[Q[:, 2].argmin()])
        b = Builder([body.data.materials[0]])
        b.tube([(low.x * 0.12, low.y * 0.12, 0.008), (low.x * 0.62, low.y * 0.62, low.z * 0.55), low + Vector((0, 0, 0.03))], 0.008, sides=4)
        t = b.object('root_' + o.name, root)
        own = o.data.uv_layers.active.data[int(np.argmin(Q[loop_verts(o.data)][:, 2]))].uv.copy()      # цвет самого стебля
        for d in t.data.uv_layers.active.data:
            d.uv = own
        pieces.append(t)
        print('STEM доращен', np.round(low, 2).tolist())
bpy.data.objects.remove(body)
body = pieces[0]
join(body, pieces[1:])
body.name = body.data.name = 'Body'
fit_radial(body, (0, 0), 0.02, 0.6, 0.6)
lo, hi = bounds()
bpy.data.objects['use'].location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0.35)
export(ID)

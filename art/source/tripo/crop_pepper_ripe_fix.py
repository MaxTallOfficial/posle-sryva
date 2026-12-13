"""crop_pepper_ripe: куст был плоским. Нижняя левая ветка (2 перца и листья) переставлена вперёд, нижняя правая — назад
(повёрнуты на 90° вокруг стебля, к стеблю приращены черешки) — ветки идут в 4 стороны; куст 0,5 × 0,5 м.
art/source/lib/brun.sh art/source/tripo/crop_pepper_ripe_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from b4_kit import *

ID = 'crop_pepper_ripe'
CORE = (-0.002, 0.014, 0.036)
root, body = load(ID)
LL = branch(body, [(-0.13, 0, 0.06), (-0.17, 0, 0.12), (-0.14, 0, 0.25), (-0.05, 0, 0.21)], core=CORE,
            balls=[((-0.072, 0, 0.318), 0.03)], name='LL', within=lambda p: 0.022 < p[2] < 0.345 and p[0] < -0.01)
RL = branch(body, [(0.11, 0, 0.09), (0.17, 0, 0.13), (0.07, 0, 0.23)], core=CORE,
            balls=[((0.078, 0, 0.325), 0.03)], name='RL', within=lambda p: 0.022 < p[2] < 0.33 and p[0] > 0.01)
# цвет черешка — точка стебля на развёртке
uvs = body.data.uv_layers.active.data
P = coords(body.data); lv = loop_verts(body.data)
li = int(np.argmin(np.linalg.norm(P[lv] - (0.02, -0.02, 0.15), axis=1)))
stem_uv = uvs[li].uv.copy()
new, roots = [], []
for mask, name, z in ((LL, 'front', 0.31), (RL, 'back', 0.3)):
    Q = P[mask]
    top = Q[Q[:, 2] > Q[:, 2].max() - 0.03]
    r = top[np.argmin(np.hypot(top[:, 0], top[:, 1]))]                      # корень ветки
    M = around((-0.002, 0.014, z), 90)
    new.append(piece(body, mask, M, name, root))
    end = M @ Vector(r)
    b = Builder([body.data.materials[0]])
    a = Vector((-0.002, 0.014, end.z - 0.07))
    b.tube([a, a.lerp(end, 0.55) + Vector((0, 0, 0.02)), end], 0.011, sides=5)
    o = b.object('stalk_' + name, root)
    for d in o.data.uv_layers.active.data:
        d.uv = stem_uv
    new.append(o)
gone = [tuple(Vector(p)) for p in P[LL | RL]]
from mathutils.kdtree import KDTree
kd = KDTree(len(gone))
for i, p in enumerate(gone):
    kd.insert(p, i)
kd.balance()
mw = body.data
import bmesh
bm = bmesh.new(); bm.from_mesh(mw)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(kd.find(v.co)[2] < 2e-5 for v in f.verts)], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(mw); bm.free()
join(body, new)
fit_radial(body, (-0.002, 0.014), 0.036, 0.5, 0.5)
export(ID)

"""Полено ивы: на пустой задний торец перенесён торец с кольцами (зеркальная копия), Y и Z ×0,85 (приёмка 56).
art/source/lib/brun.sh art/source/tripo/pickup_log_willow_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

import bmesh
from mathutils import Matrix
root, body = whole('pickup_log_willow')
me = body.data
bm = bmesh.new(); bm.from_mesh(me)
lo, hi = dims(body)
cap_of = lambda s: [f for f in bm.faces if s * f.normal.x > 0.6 and s * f.calc_center_median().x > s * (hi.x if s > 0 else lo.x) - 0.05]
good = cap_of(1); old = cap_of(-1)
print('CAPS good', len(good), 'old', len(old))
# какой торец с кольцами: тот, что смотрит в +X (на виде справа кольца есть)
dup = bmesh.ops.duplicate(bm, geom=good)['geom']
F = [f for f in dup if isinstance(f, bmesh.types.BMFace)]
VV = list({v for f in F for v in f.verts})
ys = lambda L, i: (min(v.co[i] for f in L for v in f.verts), max(v.co[i] for f in L for v in f.verts))
for v in VV:
    v.co.x = lo.x + (hi.x - v.co.x) - 0.004
for i in (1, 2):
    a, b = ys(F, i), ys(old, i)
    for v in VV:
        v.co[i] = (b[0] + b[1]) / 2 + (v.co[i] - (a[0] + a[1]) / 2) * (b[1] - b[0]) / (a[1] - a[0]) * 1.02
bmesh.ops.reverse_faces(bm, faces=F)
bm.to_mesh(me); bm.free()
stretch(body, sy=0.85, sz=0.85)
end('pickup_log_willow', body)

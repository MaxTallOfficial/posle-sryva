"""Терминал цеха: тыл и левый бок были тёмно-бурыми (запечённая тень) — перекрашены в жёлтый со сколами как спереди,
чёрно-жёлтая полоса низа продолжена на них; глубина к записи (Y x0,85).
art/source/lib/brun.sh art/source/tripo/terminal_factory_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *
from batch1_kit import Tex
from fix_kit import uvr

BAND, HEAD = 0.237, 1.17
SIDE = lambda y: HEAD if y >= -0.07 else HEAD - (HEAD - 1.01) * min(1.0, (-0.07 - y) / 0.26)   # низ головы на боку

root, body, bm, mat = start('terminal_factory')
bm.normal_update()
lay = bm.loops.layers.uv.active


def back(f):
    c = f.calc_center_median()
    return f.normal.y > 0.6 and c.y > 0.29 and c.z < HEAD


def left(f):
    c = f.calc_center_median()
    return f.normal.x < -0.6 and c.x < -0.39 and c.z < SIDE(c.y)


def split_by(pred, co, no):
    faces = [f for f in bm.faces if pred(f)]
    geom = set(faces) | {e for f in faces for e in f.edges} | {v for f in faces for v in f.verts}
    bmesh.ops.bisect_plane(bm, geom=list(geom), dist=1e-6, plane_co=co, plane_no=Vector(no).normalized())
    bm.normal_update()


wide_back = lambda f: f.normal.y > 0.6 and f.calc_center_median().y > 0.29
wide_left = lambda f: f.normal.x < -0.6 and f.calc_center_median().x < -0.39
for z in (BAND, HEAD):
    split_by(wide_back, (0, 0, z), (0, 0, 1))
    split_by(wide_left, (0, 0, z), (0, 0, 1))
split_by(wide_left, (0, -0.07, HEAD), (0, -0.16, 0.26))
split_by(wide_left, (0, -0.07, 0), (0, 1, 0))

tx = Tex('terminal_factory')
tx.img('paint', 384, 384, [(264, 476), (730, 580), (730, 1052), (264, 948)])
tx.img('stripe', 512, 128, [(232, 975), (762, 1090), (760, 1198), (232, 1093)])
m2, R = tx.build(rough=0.7, width=1024)
body.data.materials.append(m2)
n = 0
for f in bm.faces:
    isb, isl = back(f), left(f)
    if not (isb or isl):
        continue
    f.material_index = 1
    n += 1
    band = f.calc_center_median().z < BAND
    for l in f.loops:
        co = l.vert.co
        s = (0.475 - co.x) / 0.95 if isb else (0.355 - co.y) / 0.71
        s = min(max(s, 0.01), 0.99)
        t = (BAND - co.z) / BAND if band else (HEAD - co.z) / (HEAD - BAND)
        l[lay].uv = uvr(R, 'stripe' if band else 'paint', s, min(max(t, 0.01), 0.99))
print('PAINT faces', n)
set_body(body, bm)
lo = [min(v.co[i] for v in body.data.vertices) for i in range(3)]
hi = [max(v.co[i] for v in body.data.vertices) for i in range(3)]
scale_all(sy=0.6 / (hi[1] - lo[1]))
done('terminal_factory')

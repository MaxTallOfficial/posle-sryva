"""Секция штакетника пересобрана (приёмка 56): столб слева, 2 жерди, 12 острых досок, 4 × 0,15 × 1,4 м, без
раскосов сзади; правые концы жердей висят — так задумано. Фактура — вид спереди с картинки (мох внизу на месте).
art/source/lib/brun.sh art/source/tripo/fence_picket_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_build import *

root = begin('fence_picket')


def q(x0, y0, x1, y1):       # координаты с уменьшенной вдвое картинки (левая верхняя часть)
    return [(2 * x0, 2 * y0), (2 * x1, 2 * y0), (2 * x1, 2 * y1), (2 * x0, 2 * y1)]


mat, R = atlas('fence_picket', (1024, 1024), {
    'p0': ((0, 0, 96, 768), q(238, 352, 289, 802), 1.08),
    'p1': ((96, 0, 192, 768), q(432, 352, 483, 802), 1.08),
    'p2': ((192, 0, 288, 768), q(622, 352, 673, 802), 1.08),
    'p3': ((288, 0, 384, 768), q(908, 352, 959, 802), 1.08),
    'tip': ((384, 0, 480, 96), q(240, 312, 287, 354), 1.08),
    'post': ((480, 0, 672, 768), q(95, 308, 203, 802), 1.1),
    'rail': ((0, 768, 1024, 864), q(206, 403, 232, 465), 1.1),
    'rail2': ((0, 864, 1024, 960), q(206, 652, 232, 715), 1.1),
    'cap': ((672, 0, 768, 96), q(100, 290, 200, 306), 1.05),
})
bm = new_bm()
# столб 0,15 × 0,15 у левого конца
b = rbox((-2.0, -0.075, 0), (-1.85, 0.075, 1.4), bev=0.016)
uv_box(b, R, {'all': 'post', 'top': 'cap'})
join(bm, b)
for nm, z in (('rail', 1.02), ('rail2', 0.33)):
    b = rbox((-1.86, -0.042, z - 0.05), (2.0, 0.012, z + 0.05), bev=0.008)
    uv_box(b, R, {'all': nm})
    join(bm, b)
lay = bm.loops.layers.uv.active
n, x0, x1 = 12, -1.82, 2.0
step = (x1 - x0) / n
for i in range(n):
    cx = x0 + step * (i + 0.5) - 0.012
    w = 0.165 + random.uniform(-0.006, 0.006)
    top = 1.385 + random.uniform(-0.012, 0.012)
    tex = f'p{(i * 3 + i // 4) % 4}'
    out = [(-w / 2, 0.015), (w / 2, 0.015), (w / 2, top - 0.11), (0, top), (-w / 2, top - 0.11)]
    front = [bm.verts.new((cx + x, -0.075, z)) for x, z in out]
    back = [bm.verts.new((cx + x, -0.042, z)) for x, z in out]
    faces = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
    for k in range(5):
        j = (k + 1) % 5
        faces.append(bm.faces.new((front[j], front[k], back[k], back[j])))
    for f in faces:
        f.normal_update()
        for l in f.loops:
            p = l.vert.co
            s = (p.x - cx) / w + 0.5
            if abs(f.normal.y) < 0.5:
                s = 0.04 if p.x < cx else 0.96
            l[lay].uv = uvr(R, tex, s, 1 - min(p.z / (top - 0.02), 1.0))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
mesh(bm, 'Body', mat, root)
finish_build('fence_picket', root)

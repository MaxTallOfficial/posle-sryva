"""Главные ворота пересобраны (приёмка 56): 2 круглых столба, 2 отдельные створки из профлиста на трубной раме
(leaf_l, leaf_r, начало узла — на оси петель у столба, открываются внутрь, в сторону +Y), по 2 петли, точки use
(перед серединой снаружи) и axe_spot (у правого столба со двора, вне дуги створки). 4,2 × 0,2 × 2,0 м (высота — по
записи), низ створок на 5 см над землёй. Фактура — вид спереди с картинки.
art/source/lib/brun.sh art/source/tripo/gate_main_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_build import *

root = begin('gate_main')
K = 4096 / 2000      # координаты сняты с картинки, уменьшенной до 2000 px по ширине


def q(x0, y0, x1, y1):
    return [(K * x0, K * y0), (K * x1, K * y0), (K * x1, K * y1), (K * x0, K * y1)]


mat, R = atlas('gate_main', (1024, 1024), {
    'sheet_l': ((0, 0, 448, 512), q(212, 240, 710, 806), 1.04),
    'sheet_r': ((448, 0, 896, 512), q(722, 240, 1220, 806), 1.04),
    'post': ((896, 0, 1024, 768), q(112, 222, 182, 840), 1.1),
    'pipe': ((0, 512, 768, 640), q(1254, 240, 1318, 830), 1.1),
    'cap': ((768, 512, 896, 640), q(1262, 204, 1310, 216), 1.0),
}, rough=0.7)

HX, TOP, BOT = 1.865, 1.88, 0.05
body = new_bm()
for sx in (-1, 1):
    c = (sx * 2.0, 0, 0)
    join(body, lathe(c, [(0.1, 0.0), (0.1, 1.975), (0.085, 2.0)], 10, R, 'post'))
mesh(body, 'Body', mat, root)

for side, sx in (('l', -1), ('r', 1)):
    bm = new_bm()
    lay = bm.loops.layers.uv.active
    xa, xb = sorted((sx * 0.012, sx * 1.80))
    # профлист: трапециевидная волна вдоль X
    n = 7
    P = (xb - xa) / n
    pts = [(xa, -0.055)]
    for i in range(n):
        x = xa + P * i
        pts += [(x + P * 0.2, -0.085), (x + P * 0.55, -0.085), (x + P * 0.75, -0.055), (x + P, -0.055)]
    lo = [bm.verts.new((x, y, BOT)) for x, y in pts]
    hi = [bm.verts.new((x, y, TOP)) for x, y in pts]
    for k in range(len(pts) - 1):
        f = bm.faces.new((lo[k], lo[k + 1], hi[k + 1], hi[k]))
        for l in f.loops:
            l[lay].uv = uvr(R, f'sheet_{side}', (l.vert.co.x - xa) / (xb - xa), 1 - (l.vert.co.z - BOT) / (TOP - BOT))
    # трубная рама за листом
    for x0, x1, z0, z1 in ((xa, xb, BOT, BOT + 0.07), (xa, xb, TOP - 0.08, TOP - 0.01), (xa, xa + 0.07, BOT, TOP - 0.01),
                           (xb - 0.07, xb, BOT, TOP - 0.01)):
        b = rbox((x0, -0.055, z0), (x1, 0.012, z1))
        uv_box(b, R, {'all': 'pipe'}, sub={'all': (0, 0, 1, 1)})
        join(bm, b)
    # петли: бочонок на оси и пластина к раме
    for z in (0.42, 1.52):
        for dz in (-0.09, 0.005):          # бочонок из двух половинок
            join(bm, lathe((sx * HX, -0.03, z + dz), [(0.036, 0), (0.036, 0.085)], 6, R, 'pipe'))
        x0, x1 = sorted((sx * 1.76, sx * HX))
        b = rbox((x0, -0.045, z - 0.035), (x1, -0.012, z + 0.035))
        uv_box(b, R, {'all': 'pipe'})
        join(bm, b)
    mesh(bm, f'leaf_{side}', mat, root, (sx * HX, -0.03, 0))

empty('use', root, V(0, -0.9, 0))
empty('axe_spot', root, V(2.3, 0.35, 0))
finish_build('gate_main', root)

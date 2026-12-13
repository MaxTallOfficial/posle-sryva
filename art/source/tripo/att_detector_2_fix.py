"""att_detector_2 (приёмка 13): бежевый блок и обе петли убраны, на спине — каноничная bat_lithium (как везде в игре),
один короткий кабель из графитовой базы в тарелку; тарелка Ø0,6 занимает верхние 2/3 высоты, стержень укорочен.
art/source/lib/brun.sh art/source/tripo/att_detector_2_fix.py"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import *

ID = 'att_detector_2'
root, bm, mat, pts = start(ID)
lay = bm.loops.layers.uv.active


def uv_of(f):
    return sum((l[lay].uv for l in f.loops), Vector((0, 0))) / len(f.loops)


bm.normal_update()
cab = max((f for f in bm.faces if f.calc_center_median().y > 0.085 and f.calc_center_median().z < 0.48),
          key=lambda f: f.calc_area())
cable_uv = uv_of(cab)

# ободок тарелки — размеры
ring = [v.co for v in bm.verts if v.co.z > 0.46 and v.co.y < 0.0]
x0 = (min(p.x for p in ring) + max(p.x for p in ring)) / 2
wid = max(p.x for p in ring) - min(p.x for p in ring)
top = max(p.z for p in ring)
bot = 0.444
zc = (top + bot) / 2
P = [v.co for v in bm.verts if 0.15 < v.co.z < 0.35]
yr = (min(p.y for p in P) + max(p.y for p in P)) / 2
xr = (min(p.x for p in P) + max(p.x for p in P)) / 2
print('INFO ring', round(x0, 4), round(wid, 4), round(top, 4), 'rod', round(xr, 4), round(yr, 4))

YC = 0.012
cut(bm, (0, YC, 0), (0, 1, 0), lambda c: c.z > 0.415)
take(bm, lambda c, f: c.y > YC and (c.z > 0.447 or (c.z > 0.415 and abs(c.x - x0) > 0.055))).free()

# цвет задней крышки — по тыльной стороне ободка
back = max((f for f in bm.faces if f.calc_center_median().z > 0.82 and abs(f.normal.z) > 0.5
            and -0.03 < f.calc_center_median().y < 0.012), key=lambda f: f.calc_area())
back_uv = uv_of(back)


def plain(p, uv):
    pl = p.loops.layers.uv.active
    for f in p.faces:
        for l in f.loops:
            l[pl].uv = uv
    return p


R = wid / 2
join(bm, plain(rod([(x0, -0.006, zc), (x0, 0.0135, zc)], R - 0.006, 40), back_uv))
join(bm, plain(rod([(x0, 0.012, zc), (x0, 0.018, zc)], R * 0.62, 32), back_uv))

sx, sz = 0.6 / wid, 0.6 / (top - bot)
zk = [(0.0, 0.0), (0.115, 0.115), (0.40, 0.275), (bot, 0.30), (top, 0.90)]


def fn(c):
    t = min(max((c.z - 0.40) / (bot - 0.40), 0.0), 1.0)
    x = (c.x - xr) * (1 - t) + (c.x - x0) * sx * t
    y = (c.y - yr) * (1 - t * 0.22)
    return (x, y, pw(c.z, zk))


warp(bm, fn)
YB = (0.018 - yr) * 0.78 - 0.001                     # задняя крышка тарелки после сжатия
ZC = pw(zc, zk)
slim(node(bm, 'Body', [mat], root, (0, 0, 0)), 2300)     # вместе с кабелем и батареей — в бюджете tool 4000
K = 0.8
zb = ZC - 0.066
M = Matrix.Translation((0, YB + 0.048 * K, zb)) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(K, 4)
canon_battery(root, M, size=512)
w = new_bm()
tube(w, [Vector(p) for p in [(0, YB + 0.04, zb + 0.004), (0, YB + 0.04, zb - 0.03), (0, YB + 0.028, zb - 0.052),
                             (0, YB - 0.006, zb - 0.062)]], 0.014, 10, True)
bmesh.ops.recalc_face_normals(w, faces=w.faces[:])
plain(w, cable_uv)
node(w, 'cable', [mat], root, (0, 0, 0))
empty('Stub', root, (0, 0, 0))
finish13(ID, root)

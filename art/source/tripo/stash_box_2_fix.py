"""Сундук хранения ур.2 stash_box_2: собран заново из простых тел (stash_kit.py), фактуры — с картинки concept.png.

Что было (2026-12-11, Tripo + finish.py, x 1,9): одна сварная сетка, крышка, петли и цепь слиты с корпусом, узлов нет.
Что сделано:
- корпус 1,9 × 1,0 × 1,1 м: стенки по 3 доски (доски с картинки между полосами), дно из досок, изнутри темнее;
- три тёмные железные полосы 0,12 м (x −0,62 / 0 / 0,62): по переду, по дну и по заду корпуса; на крышке — свои
  полосы, отдельные от корпусных: по наружной стороне, через передний край и по ТЫЛЬНОЙ (внутренней) стороне крышки;
  круглые болты на полосах; четыре угловые накладки на всю высоту; фактура полос с картинки (ржавые пятна оттуда же);
- крышка 1,9 × 1,0 × 0,06 м — узел lid: ось по заднему верхнему ребру (y = 0,5, z = 1,1), в файле открыта −100°,
  0° закрыта; петли — две, между полосами (ствол на оси, листы на задней стенке изнутри и на крышке);
- цепь — узел lid_chain: от ушка на верхнем крае правой стенки до ушка на крышке, натянута;
- точки use (0,6 м перед сундуком), bubble (над открытой крышкой).
brun.sh finish.py stash_box_2 → brun.sh stash_box_2_fix.py IN.glb OUT.glb
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stash_kit import *

ID = 'stash_box_2'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

W, D, ZT = 1.9, 1.0, 1.1
XW, YD, WT, LT, FL = W / 2, D / 2, 0.065, 0.06, 0.05
NP = 3; PH = ZT / NP
SX, SW, ST = (-0.62, 0.0, 0.62), 0.12, 0.012                     # полосы: центры, ширина, толщина
CW = 0.1                                                         # угловая накладка

# ---------------------------------------------------------------- фактуры с картинки
wA = rect(C, (380, 734), (550, 779), (380, 1124), (550, 1170), 512, 384)
wB = rect(C, (615, 796), (790, 842), (615, 1188), (790, 1237), 512, 384)
WALL = np.concatenate([wA, wB], 1)
LID = rect(C, (582, 172), (742, 207), (566, 470), (728, 505), 512, 384)
STRAP = rect(C, (555, 860), (610, 875), (555, 960), (610, 975), 64, 256)
CORN = crop(C, 190, 920, 245, 1010, 64, 256)
BOLT = crop(C, 565, 977, 591, 1003, 64, 64)
LEAF = crop(C, 860, 575, 985, 605, 256, 64)
BARR = crop(C, 860, 605, 985, 635, 256, 64)
FLOOR = rect(C, (440, 700), (900, 790), (435, 730), (890, 815), 512, 128)
IRON = np.median(crop(C, 1045, 700, 1055, 760, 10, 60).reshape(-1, 3), 0)

A = Atlas(1024)
A.put('wall', (0, 0, 1024, 384), WALL)
A.put('walli', (0, 384, 512, 576), WALL * 0.62)
A.put('lid', (512, 384, 1024, 768), LID)
A.put('floor', (0, 576, 512, 768), FLOOR * 0.8)
A.put('rim', (0, 768, 512, 800), wA[4:14] * 1.08)
A.put('end', (0, 800, 512, 832), wA[60:80] * 0.85)
A.put('strap', (512, 768, 576, 1024), STRAP)
A.put('corn', (576, 768, 640, 1024), CORN)
A.put('leaf', (640, 768, 896, 832), LEAF)
A.put('barr', (640, 832, 896, 896), BARR)
A.put('nail', (896, 768, 960, 832), BOLT)
A.fill('iron', (960, 768, 992, 800), IRON)

sx = lambda p: (p.x + XW) / W
tz = lambda p: (ZT - p.z) / ZT


def wall_fn(flip=False, along='x'):
    def g(ax, c):
        if ax == 'z+': return 'rim', (lambda p: (sx(p), 0.5))
        if ax == 'z-': return 'end', (lambda p: (sx(p), 0.5))
        if ax[0] == along: return 'end', (lambda p: ((p.y + YD) / D if along == 'x' else sx(p), tz(p)))
        if ax[0] == 'y':
            outer = (ax == 'y-') if c.y < 0 else (ax == 'y+')
            f = (lambda p: (1 - sx(p), tz(p))) if flip else (lambda p: (sx(p), tz(p)))
            if not outer: f = lambda p: (0.52 + 0.46 * sx(p), tz(p))  # изнутри — один кусок, без стыка
        else:
            outer = (ax == 'x+') if c.x > 0 else (ax == 'x-')
            f = lambda p: (0.52 + 0.9 * (p.y + YD) / W, tz(p))             # мимо стыка двух кусков
        return ('wall' if outer else 'walli'), f
    return g


def strip(Bm, lo, hi, name, axis):
    """полоса-пластина; фактура вдоль оси axis ('x', 'y', 'z')"""
    lo, hi = Vector(lo), Vector(hi); d = hi - lo; i = 'xyz'.index(axis)
    def g(ax, c):
        j = [k for k in range(3) if k != i and k != 'xyz'.index(ax[0])]
        j = j[0] if j else (i + 1) % 3
        return name, (lambda p: ((p[j] - lo[j]) / max(d[j], 1e-6), (p[i] - lo[i]) / d[i]))
    proj_box(A, Bm, cbox(Bm, lo, hi, 0.003), g)


B = newbm()
# ---------------------------------------------------------------- корпус
proj_box(A, B, cbox(B, (-XW, -YD, 0), (XW, -YD + WT, ZT), 0.012), wall_fn())
proj_box(A, B, cbox(B, (-XW, YD - WT, 0), (XW, YD, ZT), 0.012), wall_fn(True))
for s in (-1, 1):
    x0, x1 = (XW - WT, XW) if s > 0 else (-XW, -XW + WT)
    proj_box(A, B, cbox(B, (x0, -YD + WT - 0.002, 0), (x1, YD - WT + 0.002, ZT - 0.004), 0.01), wall_fn(along='y'))
proj_box(A, B, cbox(B, (-XW + WT - 0.002, -YD + WT - 0.002, 0.0), (XW - WT + 0.002, YD - WT + 0.002, FL), 0.006),
         lambda ax, c: ('floor', (lambda p: (sx(p), (p.y + YD) / D))) if ax == 'z+' else ('end', (lambda p: (sx(p), 0.5))))
BZ = [ZT - (k + 0.5) * PH for k in range(NP)]
# полосы корпуса: перед, низ, зад (концы заходят под кромку на 1 см)
for x in SX:
    strip(B, (x - SW / 2, -YD - ST, 0.0), (x + SW / 2, -YD + 0.001, ZT - 0.01), 'strap', 'z')
    strip(B, (x - SW / 2, YD - 0.001, 0.0), (x + SW / 2, YD + ST, ZT - 0.01), 'strap', 'z')
    strip(B, (x - SW / 2, -YD + 0.002, 0.0), (x + SW / 2, YD - 0.002, ST), 'strap', 'y')
    for z in BZ:
        bolt(A, B, (x, -YD - ST, z), (0, -1, 0), r=0.02, sides=6); bolt(A, B, (x, YD + ST, z), (0, 1, 0), r=0.02, sides=6)
# угловые накладки: по две пластины на угол (перед/зад и бок)
for sxn in (-1, 1):
    for syn in (-1, 1):
        X, Y = sxn * XW, syn * YD
        xa, xb = sorted((X - sxn * CW, X + sxn * ST)); ya, yb = sorted((Y, Y + syn * ST))
        strip(B, (xa, ya - 0.001, 0), (xb, yb + 0.001, ZT), 'corn', 'z')          # на переде / заде
        xa, xb = sorted((X, X + sxn * ST)); ya, yb = sorted((Y - syn * CW, Y))
        strip(B, (xa - 0.001, ya, 0), (xb + 0.001, yb, ZT), 'corn', 'z')          # на боку
        for z in BZ:
            bolt(A, B, (X - sxn * CW / 2, Y + syn * ST, z), (0, syn, 0), r=0.018, sides=6)
            bolt(A, B, (X + sxn * ST, Y - syn * CW / 2, z), (sxn, 0, 0), r=0.018, sides=6)

# ---------------------------------------------------------------- петли — между полосами
HX = (-0.31, 0.31); HR = 0.024
for hx in HX:
    plate(A, B, (hx - 0.08, YD - WT - 0.008, ZT - 0.12), (hx + 0.08, YD - WT + 0.002, ZT - 0.002), 0.002, 'leaf',
          lambda ax, c: ('leaf', (lambda p: ((p.x - hx + 0.08) / 0.16, (ZT - p.z) / 0.12))))
    plate(A, B, (hx - 0.08, YD - WT - 0.008, ZT - 0.004), (hx + 0.08, YD + 0.004, ZT + 0.004), 0.002, 'leaf',
          lambda ax, c: ('barr', (lambda p: ((p.x - hx + 0.08) / 0.16, 0.5))))
    for xa, xb in ((hx - 0.08, hx - 0.029), (hx - 0.025, hx + 0.025), (hx + 0.029, hx + 0.08)):
        A.proj(B, T(cyl(B, (xa, YD, ZT), (xb, YD, ZT), HR, 8)), 'barr',
               lambda p: ((p.x - hx + 0.08) / 0.16, 0.5 + 0.4 * (p.z - ZT) / HR))
CX = XW - WT / 2
P0 = eye(A, B, (CX, -YD + 0.22, ZT), (0, 0, 1), (0, 1, 0))

# ---------------------------------------------------------------- крышка (закрытая)
LD = newbm()
proj_box(A, LD, cbox(LD, (-XW, -YD, ZT), (XW, YD, ZT + LT), 0.01),
         lambda ax, c: ('lid', (lambda p: (sx(p), (p.y + YD) / D))) if ax == 'z-' else
         ('wall', (lambda p: (sx(p), (p.y + YD) / D))) if ax == 'z+' else
         ('end', (lambda p: (sx(p) if ax[0] == 'y' else (p.y + YD) / D, 0.5))))
for x in SX:                                                     # полосы крышки: верх, передний край, низ (тыльная сторона)
    strip(LD, (x - SW / 2, -YD + 0.002, ZT + LT - 0.001), (x + SW / 2, YD, ZT + LT + ST), 'strap', 'y')
    strip(LD, (x - SW / 2, -YD - ST, ZT - ST - 0.002), (x + SW / 2, -YD + 0.004, ZT + LT + ST + 0.002), 'strap', 'z')
    strip(LD, (x - SW / 2, -YD + 0.002, ZT - ST), (x + SW / 2, YD - WT - 0.01, ZT + 0.001), 'strap', 'y')
    for y in (-YD + 0.2, YD - 0.25):
        bolt(A, LD, (x, y, ZT + LT + ST), (0, 0, 1), r=0.02, sides=6); bolt(A, LD, (x, y, ZT - ST), (0, 0, -1), r=0.02, sides=6)
for hx in HX:
    plate(A, LD, (hx - 0.08, YD - 0.14, ZT - 0.008), (hx + 0.08, YD - 0.004, ZT + 0.001), 0.002, 'leaf',
          lambda ax, c: ('leaf', (lambda p: ((p.x - hx + 0.08) / 0.16, (YD - p.y) / 0.14))))
Q = Vector((CX, -YD + 0.3, ZT))
eye(A, LD, Q, (0, 0, -1), (0, 1, 0))
P1 = opened(Q + Vector((0, 0, -0.042)), YD, ZT)

CH = newbm()
nl = chain(A, CH, P0, P1, (1, 0, 0))
print('CHAIN', [round(v, 3) for v in P0], [round(v, 3) for v in P1], 'len', round((P1 - P0).length, 3), 'links', nl)

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
top = opened(Vector((0, -YD, ZT)), YD, ZT).z
finish(root, mat, {'Body': (B, (0, 0, 0)), 'lid': (LD, (0, YD, ZT)), 'lid_chain': (CH, P0)},
       {'use': (0, -YD - 0.6, 0), 'bubble': (0, 0, top + 0.35)}, OUT)

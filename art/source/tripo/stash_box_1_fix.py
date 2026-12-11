"""Ящик хранения ур.1 stash_box_1: собран заново из простых тел (stash_kit.py), фактуры — с картинки concept.png.

Что было (2026-12-11, Tripo + finish.py, x 1,6): одна сварная сетка 3588 тр. — корпус ниже нужного (около 0,73 м),
крышка, петли и цепь слиты с корпусом, узлов нет.
Что сделано (fix_ru 01_buildings.json):
- корпус 1,6 × 0,9 × 1,0 м: четыре стенки по 4 доски 0,25 м (доски как на картинке, высота досок не растянута),
  дно из досок, кромка; доски — выпрямленные куски передней стенки картинки, изнутри темнее;
- крышка 1,6 × 0,9 × 0,05 м — не масштабирована (длина 0,9 = глубина ящика), изнутри доски крышки с картинки и две
  поперечные планки на гвоздях; узел lid: ось по заднему верхнему ребру (y = 0,45, z = 1,0), в файле открыта −100°
  (стоит, откинута на 10° назад, верх ≈ 1,89 м), 0° — закрыта;
- петли — две, на заднем верхнем ребре: ствол на оси, лист на стенке изнутри и лист на крышке (поднялись вместе с
  задней стенкой до 1,0 м); фактура петель с картинки;
- цепь — узел lid_chain: от ушка на верхнем крае правой стенки (у переднего угла) до ушка на крышке, натянута, держит
  открытую крышку; у закрытого ящика узел прячется;
- шляпки гвоздей — круглые тела (8 граней) с круглой шляпкой с картинки, не растянуты;
- точки: use — 0,6 м перед ящиком на земле, bubble — над открытой крышкой.
brun.sh finish.py stash_box_1 → brun.sh stash_box_1_fix.py IN.glb OUT.glb (IN нужен только ради корня и материала)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stash_kit import *

ID = 'stash_box_1'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

W, D, ZT = 1.6, 0.9, 1.0
XW, YD, WT, LT, FL = W / 2, D / 2, 0.06, 0.05, 0.05             # полуширина, полуглубина, стенка, крышка, дно
NP = 4; PH = ZT / NP                                             # досок в стенке и высота доски

# ---------------------------------------------------------------- фактуры с картинки
f1 = rect(C, (255, 773), (880, 922), (255, 873), (880, 1025), 1024, 100)
f2 = rect(C, (255, 873), (880, 1025), (255, 978), (880, 1135), 1024, 100)
f3 = rect(C, (255, 978), (880, 1135), (255, 1088), (880, 1250), 1024, 100)
WALL = stack(f1, f2, f3, f2[:, ::-1])
LID = rect(C, (637, 165), (1022, 246), (605, 560), (987, 643), 512, 400)
BAT = rect(C, (540, 262), (600, 275), (520, 447), (582, 457), 128, 400)
LEAF = crop(C, 905, 640, 1020, 672, 256, 72)
BARR = crop(C, 905, 672, 1020, 700, 256, 64)
NAIL = crop(C, 899, 993, 919, 1013, 64, 64)
FLOOR = rect(C, (480, 790), (900, 850), (475, 835), (890, 885), 512, 128)
IRON = np.median(crop(C, 1097, 645, 1105, 690, 8, 40).reshape(-1, 3), 0)

A = Atlas(1024)
A.put('wall', (0, 0, 1024, 400), WALL)
A.put('walli', (0, 400, 512, 600), WALL * 0.62)
A.put('lid', (512, 400, 1024, 800), LID)
A.put('floor', (0, 600, 512, 800), FLOOR * 0.8)
A.put('rim', (0, 800, 512, 840), f1[4:14] * 1.08)
A.put('end', (0, 840, 512, 880), f2[40:60] * 0.85)
A.put('bat', (512, 800, 640, 1024), BAT)
A.put('leaf', (640, 800, 896, 872), LEAF)
A.put('barr', (640, 872, 896, 936), BARR)
A.put('nail', (896, 800, 960, 864), NAIL)
A.fill('iron', (960, 800, 992, 832), IRON)
A.put('ironsh', (896, 864, 960, 928), NAIL * 0.8)

sx = lambda p: (p.x + XW) / W
tz = lambda p: (ZT - p.z) / ZT


def wall_fn(outer_name, inner_name, along, flip=False):
    """стенка: наружная/внутренняя большая грань — доски, кромка — rim, торцы — end"""
    def g(ax, c):
        if ax == 'z+': return 'rim', (lambda p: (sx(p), 0.5))
        if ax == 'z-': return 'end', (lambda p: (sx(p), 0.5))
        if ax[0] == along: return 'end', (lambda p: ((p.y + YD) / D if along == 'x' else sx(p), tz(p)))
        if ax[0] == 'y':
            outer = (ax == 'y-') if c.y < 0 else (ax == 'y+')
            f = (lambda p: (1 - sx(p), tz(p))) if flip else (lambda p: (sx(p), tz(p)))
        else:
            outer = (ax == 'x+') if c.x > 0 else (ax == 'x-')
            f = lambda p: ((p.y + YD) / W + 0.2, tz(p))
        return (outer_name if outer else inner_name), f
    return g


B = newbm()
# ---------------------------------------------------------------- корпус
proj_box(A, B, cbox(B, (-XW, -YD, 0), (XW, -YD + WT, ZT), 0.012), wall_fn('wall', 'walli', 'x'))
proj_box(A, B, cbox(B, (-XW, YD - WT, 0), (XW, YD, ZT), 0.012), wall_fn('wall', 'walli', 'x', True))
for s in (-1, 1):
    x0, x1 = (XW - WT, XW) if s > 0 else (-XW, -XW + WT)
    proj_box(A, B, cbox(B, (x0, -YD + WT - 0.002, 0), (x1, YD - WT + 0.002, ZT - 0.004), 0.01), wall_fn('wall', 'walli', 'y'))
proj_box(A, B, cbox(B, (-XW + WT - 0.002, -YD + WT - 0.002, 0.0), (XW - WT + 0.002, YD - WT + 0.002, FL), 0.006),
         lambda ax, c: ('floor', (lambda p: (sx(p), (p.y + YD) / D))) if ax == 'z+' else ('end', (lambda p: (sx(p), 0.5))))
# гвозди: перед и зад — у концов каждой доски, бока — у переднего и заднего края
for k in range(NP):
    z = ZT - (k + 0.5) * PH
    for x in (-XW + 0.035, XW - 0.035):
        bolt(A, B, (x, -YD, z), (0, -1, 0)); bolt(A, B, (x, YD, z), (0, 1, 0))
    for s in (-1, 1):
        for y in (-YD + WT + 0.03, YD - WT - 0.03): bolt(A, B, (s * XW, y, z), (s, 0, 0))

# ---------------------------------------------------------------- петли (ствол и лист на стенке — корпус)
HX = (-0.45, 0.45); HR = 0.022
for hx in HX:
    plate(A, B, (hx - 0.075, YD - WT - 0.008, ZT - 0.12), (hx + 0.075, YD - WT + 0.002, ZT - 0.002), 0.002, 'leaf',
          lambda ax, c: ('leaf', (lambda p: ((p.x - hx + 0.075) / 0.15, (ZT - p.z) / 0.12))))
    plate(A, B, (hx - 0.075, YD - WT - 0.008, ZT - 0.004), (hx + 0.075, YD + 0.004, ZT + 0.004), 0.002, 'leaf',
          lambda ax, c: ('barr', (lambda p: ((p.x - hx + 0.075) / 0.15, 0.5))))
    for k, (xa, xb) in enumerate(((hx - 0.075, hx - 0.027), (hx - 0.023, hx + 0.023), (hx + 0.027, hx + 0.075))):
        A.proj(B, T(cyl(B, (xa, YD, ZT), (xb, YD, ZT), HR, 8)), 'barr',
               lambda p: ((p.x - hx + 0.075) / 0.15, 0.5 + 0.4 * (p.z - ZT) / HR))
    for xx in (hx - 0.045, hx + 0.045): bolt(A, B, (xx, YD - WT - 0.008, ZT - 0.07), (0, -1, 0), r=0.011, h=0.006)

# ушко цепи на верхнем крае правой стенки
CX = XW - WT / 2
P0 = eye(A, B, (CX, -YD + 0.2, ZT), (0, 0, 1), (0, 1, 0))

# ---------------------------------------------------------------- крышка (закрытая)
LD = newbm()
proj_box(A, LD, cbox(LD, (-XW, -YD, ZT), (XW, YD, ZT + LT), 0.01),
         lambda ax, c: ('lid', (lambda p: (0.03 + 0.94 * sx(p), (p.y + YD) / D))) if ax == 'z-' else
         ('wall', (lambda p: (sx(p), (p.y + YD) / D))) if ax == 'z+' else
         ('end', (lambda p: (sx(p) if ax[0] == 'y' else (p.y + YD) / D, 0.5))))
BX, BW = 0.5, 0.13                                               # планки: центр по x и ширина
for s in (-1, 1):
    x = s * BX; y0, y1 = -YD + WT + 0.03, YD - WT - 0.05
    plate(A, LD, (x - BW / 2, y0, ZT - 0.035), (x + BW / 2, y1, ZT + 0.002), 0.008, 'bat',
          lambda ax, c: ('bat', (lambda p: ((p.x - x + BW / 2) / BW, (p.y - y0) / (y1 - y0)))))
    for y in (y0 + 0.07, y1 - 0.07): bolt(A, LD, (x, y, ZT - 0.035), (0, 0, -1))
for hx in HX:                                                    # лист петли на крышке
    plate(A, LD, (hx - 0.075, YD - 0.13, ZT - 0.008), (hx + 0.075, YD - 0.004, ZT + 0.001), 0.002, 'leaf',
          lambda ax, c: ('leaf', (lambda p: ((p.x - hx + 0.075) / 0.15, (YD - p.y) / 0.13))))
    for xx in (hx - 0.045, hx + 0.045): bolt(A, LD, (xx, YD - 0.075, ZT - 0.008), (0, 0, -1), r=0.011, h=0.006)
Q = Vector((CX, -YD + 0.27, ZT))                                 # ушко цепи на крышке (закрытой)
eye(A, LD, Q, (0, 0, -1), (0, 1, 0))
P1 = opened(Q + Vector((0, 0, -0.042)), YD, ZT)

# ---------------------------------------------------------------- цепь (в открытом положении)
CH = newbm()
nl = chain(A, CH, P0, P1, (1, 0, 0))
print('CHAIN', [round(v, 3) for v in P0], [round(v, 3) for v in P1], 'len', round((P1 - P0).length, 3), 'links', nl)

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
top = opened(Vector((0, -YD, ZT)), YD, ZT).z
finish(root, mat, {'Body': (B, (0, 0, 0)), 'lid': (LD, (0, YD, ZT)), 'lid_chain': (CH, P0)},
       {'use': (0, -YD - 0.6, 0), 'bubble': (0, 0, top + 0.35)}, OUT)

"""Стальной контейнер хранения ур.3 stash_box_3: собран заново из простых тел (stash_kit.py), фактуры — с картинки.

Что было (2026-12-11, Tripo + finish.py, x 2,2): одна сварная сетка, крышка, петли, стойка, замок слиты с корпусом;
накладка (hasp) — на внутренней стороне крышки поверх уплотнителя, замок ~0,25 м, рёбра и на боках, и на внутренней
стороне крышки; рыжие пятна ржавчины яркие.
Что сделано (fix_ru 01_buildings.json):
- корпус 2,2 × 1,1 × 1,2 м: стальные стенки (фактура — гладкий кусок передней стенки картинки, зеркальные повторы),
  изнутри обшивка из горизонтальных досок, дно из досок вдоль глубины; четыре тёмные угловые стойки, тёмная рейка-уголок
  по верхней кромке и пояс по низу;
- рёбра — по три только спереди и сзади (на боках и на крышке рёбер нет); среднее переднее — ниже замка;
- ушко (скоба) посередине передней стенки под кромкой, висячий замок шириной 0,2 м, дужка открыта и продета в ушко;
- крышка 2,2 × 1,1 × 0,07 м — узел lid: ось по заднему верхнему ребру (y = 0,55, z = 1,2), в файле открыта −100°,
  0° закрыта; изнутри гладкая сталь и тканевый уплотнитель по всему краю (без накладки поверх); плоская стальная
  накладка с прорезью — на петле у верхнего края открытой крышки (бывший передний край), на НАРУЖНОЙ задней стороне,
  висит вниз прижатой;
- две стальные петли на заднем ребре; складная стойка — узел lid_stay: две плоские полосы с шарниром посередине от
  ушка на верхней рейке правой стенки до ушка на крышке;
- ржавчина приглушена (mute_rust) на раме, стенках, замке, петлях;
- точки use (0,6 м перед контейнером), bubble (над крышкой).
brun.sh finish.py stash_box_3 → brun.sh stash_box_3_fix.py IN.glb OUT.glb
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stash_kit import *

ID = 'stash_box_3'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

W, D, ZT = 2.2, 1.1, 1.2
FR = 0.018                                                       # рама выступает наружу
XW, YD = W / 2 - FR, D / 2 - FR                                  # стенки (рама — до 1,1 × 0,55)
XO, YO = W / 2, D / 2
WT, LT, FL = 0.04, 0.07, 0.05

# ---------------------------------------------------------------- фактуры с картинки (ржавчина приглушена)
m = lambda x: mute_rust(x, 0.7)
PAN = m(rect(C, (665, 866), (790, 892), (665, 1204), (790, 1232), 256, 512))
PANEL = np.concatenate([PAN, PAN[:, ::-1], PAN, PAN[:, ::-1]], 1)
FRAME = m(crop(C, 180, 785, 215, 1065, 64, 256))
RIB = m(rect(C, (800, 905), (842, 910), (800, 1205), (842, 1215), 64, 256))
BOLT = m(crop(C, 965, 895, 990, 920, 64, 64))
LIN = rect(C, (390, 585), (1000, 675), (385, 690), (995, 790), 512, 128)
SEAL = rect(C, (450, 150), (740, 206), (447, 178), (737, 234), 512, 48)
LIDIN = m(rect(C, (600, 300), (740, 325), (595, 470), (735, 495), 256, 256))
LOCK = m(rect(C, (518, 995), (605, 1003), (510, 1078), (598, 1088), 128, 112))
LEAF = m(rect(C, (905, 595), (1040, 600), (905, 628), (1040, 632), 256, 64))
BARR = m(rect(C, (900, 628), (1040, 632), (900, 662), (1040, 666), 256, 64))
HASP = m(crop(C, 758, 215, 828, 382, 64, 160))
DARK = np.median(FRAME.reshape(-1, 3), 0)

A = Atlas(1024)
A.put('panel', (0, 0, 1024, 512), PANEL)
A.put('lidin', (0, 512, 512, 768), np.concatenate([LIDIN, LIDIN[:, ::-1]], 1))
A.put('lin', (512, 512, 1024, 640), LIN * 0.85)
A.put('floor', (512, 640, 1024, 768), LIN * 0.7)
A.put('frame', (0, 768, 64, 1024), FRAME)
A.put('rib', (64, 768, 128, 1024), RIB)
A.put('hasp', (128, 768, 192, 928), HASP)
A.put('seal', (192, 768, 704, 816), SEAL)
A.put('leaf', (192, 816, 448, 880), LEAF)
A.put('barr', (448, 816, 704, 880), BARR)
A.put('lock', (192, 880, 320, 992), LOCK)
A.put('nail', (320, 880, 384, 944), BOLT)
A.fill('iron', (384, 880, 416, 912), DARK)
A.fill('dark', (416, 880, 448, 912), DARK * 0.85)

sx = lambda p: (p.x + XO) / W
tz = lambda p: (ZT - p.z) / ZT


def box_fn(lo, hi, name):
    lo, hi = Vector(lo), Vector(hi); d = hi - lo
    def g(ax, c):
        if ax[0] == 'z': return name, (lambda p: ((p.x - lo.x) / d.x, (p.y - lo.y) / d.y))
        if ax[0] == 'y': return name, (lambda p: ((p.x - lo.x) / d.x, (hi.z - p.z) / d.z))
        return name, (lambda p: ((p.y - lo.y) / d.y, (hi.z - p.z) / d.z))
    return g


def bx(Bm, lo, hi, name, ch=0.006):
    proj_box(A, Bm, cbox(Bm, lo, hi, ch), box_fn(lo, hi, name))


def wall(lo, hi, outer_ax):
    def g(ax, c):
        if ax[0] == 'z': return 'frame', (lambda p: (0.5, sx(p)))
        if ax == outer_ax:
            return 'panel', ((lambda p: (sx(p), tz(p))) if ax[0] == 'y' else (lambda p: (0.25 + 0.5 * (p.y + YO) / D, tz(p))))
        if ax[0] == outer_ax[0]:
            return 'lin', ((lambda p: (sx(p), tz(p))) if ax[0] == 'y' else (lambda p: ((p.y + YO) / D * 0.5, tz(p))))
        return 'frame', (lambda p: (0.5, tz(p)))
    proj_box(A, B, cbox(B, lo, hi, 0.004), g)


B = newbm()
# ---------------------------------------------------------------- корпус
wall((-XW, -YD, 0), (XW, -YD + WT, ZT), 'y-')
wall((-XW, YD - WT, 0), (XW, YD, ZT), 'y+')
wall((XW - WT, -YD + WT - 0.002, 0), (XW, YD - WT + 0.002, ZT), 'x+')
wall((-XW, -YD + WT - 0.002, 0), (-XW + WT, YD - WT + 0.002, ZT), 'x-')
proj_box(A, B, cbox(B, (-XW + WT - 0.002, -YD + WT - 0.002, 0.0), (XW - WT + 0.002, YD - WT + 0.002, FL), 0.004),
         lambda ax, c: ('floor', (lambda p: ((p.y + YD) / D, (p.x + XW) / W))) if ax == 'z+' else ('dark', (lambda p: (0.5, 0.5))))
# угловые стойки
CP = 0.1
for sxn in (-1, 1):
    for syn in (-1, 1):
        x0, x1 = sorted((sxn * XO, sxn * (XO - CP))); y0, y1 = sorted((syn * YO, syn * (YO - CP)))
        bx(B, (x0, y0, 0), (x1, y1, ZT), 'frame', 0.008)
        for z in (0.07, ZT - 0.08):
            bolt(A, B, (sxn * (XO - CP / 2), syn * YO, z), (0, syn, 0), r=0.018, sides=6)
            bolt(A, B, (sxn * XO, syn * (YO - CP / 2), z), (sxn, 0, 0), r=0.018, sides=6)
# рейка-уголок по верху и пояс по низу (между стойками)
RW, RH = 0.075, 0.07
for z0, z1, top in ((ZT - RH, ZT + 0.004, True), (0.0, RH, False)):
    for syn in (-1, 1):
        y0, y1 = sorted((syn * YO, syn * (YO - (RW if top else FR + 0.01))))
        bx(B, (-XO + CP - 0.004, y0, z0), (XO - CP + 0.004, y1, z1), 'frame', 0.006)
    for sxn in (-1, 1):
        x0, x1 = sorted((sxn * XO, sxn * (XO - (RW if top else FR + 0.01))))
        bx(B, (x0, -YO + CP - 0.004, z0), (x1, YO - CP + 0.004, z1), 'frame', 0.006)
# рёбра: по три спереди и сзади
RX = (-0.62, 0.0, 0.62)
for syn in (-1, 1):
    for x in RX:
        z0, z1 = 0.16, ZT - 0.16
        if syn < 0 and x == 0.0: z0, z1 = 0.16, ZT - 0.62                # среднее переднее — под замком
        y0, y1 = sorted((syn * YD, syn * (YD + 0.026)))
        proj_box(A, B, cbox(B, (x - 0.045, y0, z0), (x + 0.045, y1, z1), 0.014),
                 lambda ax, c: ('rib', (lambda p: ((p.x - x + 0.045) / 0.09, (z1 - p.z) / (z1 - z0)))))
# ушко на передней стенке и висячий замок
SZ = ZT - RH - 0.11                                              # центр пластины ушка
bx(B, (-0.075, -YO - 0.012, SZ - 0.05), (0.075, -YD + 0.002, SZ + 0.05), 'leaf', 0.004)
for xx in (-0.05, 0.05): bolt(A, B, (xx, -YO - 0.012, SZ), (0, -1, 0), r=0.013, h=0.006, sides=6)
LY = -YO - 0.05                                                  # плоскость дужки
A.proj(B, ring(B, (0, -YO - 0.012 - 0.022, SZ), (0, 1, 0), (0, 0, 1), 0.03, 0.026, 0.008), 'iron', lambda p: (0.5, 0.5))
LW, LH, LD_ = 0.2, 0.17, 0.07                                    # корпус замка
LZ1 = SZ - 0.13                                                  # верх корпуса
proj_box(A, B, cbox(B, (-LW / 2, LY - LD_ / 2, LZ1 - LH), (LW / 2, LY + LD_ / 2, LZ1), 0.012),
         lambda ax, c: ('lock', (lambda p: ((p.x + LW / 2) / LW, (LZ1 - p.z) / LH))) if ax == 'y-' else ('iron', (lambda p: (0.5, 0.5))))
RS = 0.06                                                        # дужка: левая нога в корпусе, дуга через ушко, правая открыта
path = [Vector((-RS, LY, LZ1 - 0.01)), Vector((-RS, LY, SZ - 0.03))]
for k in range(1, 10):
    t = math.pi - math.pi * k / 9; path.append(Vector((RS * math.cos(t), LY, SZ - 0.03 + RS * math.sin(t))))
path.append(Vector((RS + 0.012, LY, LZ1 + 0.045)))
sf, cp, L, rr = tube(B, path, 0.013, 6, True)
A.proj(B, sf + cp, 'iron', lambda p: (0.5, 0.5))
# петли на заднем ребре
HX = (-0.55, 0.55); HR = 0.026
for hx in HX:
    bx(B, (hx - 0.09, YO, ZT - 0.13), (hx + 0.09, YO + 0.008, ZT - 0.004), 'leaf', 0.002)
    for xa, xb in ((hx - 0.09, hx - 0.032), (hx - 0.028, hx + 0.028), (hx + 0.032, hx + 0.09)):
        A.proj(B, T(cyl(B, (xa, YO, ZT + 0.004), (xb, YO, ZT + 0.004), HR, 8)), 'barr',
               lambda p: ((p.x - hx + 0.09) / 0.18, 0.5 + 0.4 * (p.z - ZT) / HR))
    for xx in (hx - 0.055, hx + 0.055): bolt(A, B, (xx, YO + 0.008, ZT - 0.07), (0, 1, 0), r=0.012, h=0.006, sides=6)
HZ = ZT + 0.004                                                  # ось петель
SXs = XO - RW / 2                                                # стойка над правой рейкой
P0 = eye(A, B, (SXs, -YO + 0.28, ZT + 0.004), (0, 0, 1), (0, 1, 0), 'iron')

# ---------------------------------------------------------------- крышка (закрытая)
LD = newbm()
Z0 = HZ
def lid_fn(ax, c):
    if ax == 'z-': return 'lidin', (lambda p: (sx(p), (p.y + YO) / D))
    if ax == 'z+': return 'panel', (lambda p: (sx(p), (p.y + YO) / D))
    return 'frame', (lambda p: (0.5, sx(p) if ax[0] == 'y' else (p.y + YO) / D))
proj_box(A, LD, cbox(LD, (-XO, -YO, Z0), (XO, YO, Z0 + LT), 0.012), lid_fn)
# тёмная окантовка крышки изнутри (рама) и уплотнитель по краю
for (lo, hi) in (((-XO, -YO, Z0 - 0.02), (XO, -YO + 0.05, Z0 + 0.001)), ((-XO, YO - 0.05, Z0 - 0.02), (XO, YO, Z0 + 0.001)),
                 ((-XO, -YO + 0.051, Z0 - 0.02), (-XO + 0.05, YO - 0.051, Z0 + 0.001)), ((XO - 0.05, -YO + 0.051, Z0 - 0.02), (XO, YO - 0.051, Z0 + 0.001))):
    bx(LD, lo, hi, 'frame', 0.005)
SI, SWd = 0.045, 0.075                                            # уплотнитель: отступ от края и ширина
for (lo, hi, al) in (((-XO + SI, -YO + SI, Z0 - 0.042), (XO - SI, -YO + SI + SWd, Z0 + 0.001), 'x'),
                     ((-XO + SI, YO - SI - SWd, Z0 - 0.042), (XO - SI, YO - SI, Z0 + 0.001), 'x'),
                     ((-XO + SI, -YO + SI + SWd - 0.001, Z0 - 0.042), (-XO + SI + SWd, YO - SI - SWd + 0.001, Z0 + 0.001), 'y'),
                     ((XO - SI - SWd, -YO + SI + SWd - 0.001, Z0 - 0.042), (XO - SI, YO - SI - SWd + 0.001, Z0 + 0.001), 'y')):
    lo, hi = Vector(lo), Vector(hi); d = hi - lo
    proj_box(A, LD, cbox(LD, lo, hi, 0.017),
             (lambda lo, d, al: lambda ax, c: ('seal', (lambda p: (((p.x - lo.x) / d.x) if al == 'x' else ((p.y - lo.y) / d.y),
                                                                   0.5 + 0.45 * ((p.y - lo.y) / d.y - 0.5 if al == 'x' else (p.x - lo.x) / d.x - 0.5)))))(lo, d, al))
for hx in HX:                                                    # лист петли на крышке (снаружи)
    bx(LD, (hx - 0.09, YO - 0.15, Z0 + LT - 0.001), (hx + 0.09, YO - 0.004, Z0 + LT + 0.008), 'leaf', 0.002)
    for xx in (hx - 0.055, hx + 0.055): bolt(A, LD, (xx, YO - 0.08, Z0 + LT + 0.008), (0, 0, 1), r=0.012, h=0.006, sides=6)
# накладка: шарнир у переднего края крышки (у открытой — верхний край) снаружи, пластина прижата к наружной стороне
A.proj(LD, T(cyl(LD, (-0.06, -YO + 0.012, Z0 + LT + 0.012), (0.06, -YO + 0.012, Z0 + LT + 0.012), 0.014, 8)), 'barr',
       lambda p: ((p.x + 0.06) / 0.12, 0.5))
HL = 0.26
proj_box(A, LD, cbox(LD, (-0.045, -YO + 0.012, Z0 + LT - 0.001), (0.045, -YO + 0.012 + HL, Z0 + LT + 0.01), 0.003),
         lambda ax, c: ('hasp', (lambda p: ((p.x + 0.045) / 0.09, 0.15 + 0.85 * (p.y + YO - 0.012) / HL))) if ax == 'z+'
         else ('iron', (lambda p: (0.5, 0.5))))
Q = Vector((SXs, -YO + 0.32, Z0))                                # ушко стойки на крышке
eye(A, LD, Q, (0, 0, -1), (0, 1, 0), 'iron')
P1 = opened(Q + Vector((0, 0, -0.042)), YO, HZ)

# ---------------------------------------------------------------- стойка: две полосы и шарнир посередине
ST_ = newbm(); M = P0.lerp(P1, 0.5) + Vector((0, -0.04, 0))
for a_, b_ in ((P0, M), (M, P1)):
    d = (b_ - a_); n = d.normalized(); side = Vector((1, 0, 0)); up = n.cross(side).normalized()
    c4 = [a_ + side * sx_ * 0.008 + up * su * 0.02 for sx_, su in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    v0 = [ST_.verts.new(p) for p in c4]; v1 = [ST_.verts.new(p + d) for p in c4]
    G = [ST_.faces.new(list(reversed(v0))), ST_.faces.new(v1)] + [ST_.faces.new((v0[i], v0[(i + 1) % 4], v1[(i + 1) % 4], v1[i])) for i in range(4)]
    bmesh.ops.recalc_face_normals(ST_, faces=G); A.proj(ST_, G, 'frame', lambda p: (0.5, 0.5))
A.proj(ST_, T(cyl(ST_, M - Vector((0.014, 0, 0)), M + Vector((0.014, 0, 0)), 0.02, 8)), 'iron', lambda p: (0.5, 0.5))
print('STAY', [round(v, 3) for v in P0], [round(v, 3) for v in P1], 'len', round((P1 - P0).length, 3))

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
top = opened(Vector((0, -YO, HZ)), YO, HZ).z
finish(root, mat, {'Body': (B, (0, 0, 0)), 'lid': (LD, (0, YO, HZ)), 'lid_stay': (ST_, P0)},
       {'use': (0, -YO - 0.6, 0), 'bubble': (0, 0, top + 0.35)}, OUT)

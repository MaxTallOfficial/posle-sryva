"""garage_1 — бокс гаражного кооператива 8 × 10 × 3,5 м: створки gate_l / gate_r на петлях, полый бокс с ямой.

Что было (2026-12-11, после Tripo и finish.py): одна сетка 14 534 тр., 5,35 × 10 × 3,53 — бокс узкий (по записи 8 м),
повёрнут вокруг вертикали на ~5°, крыша с уклоном 0,2 м вбок и вперёд; площадка 0,25 м толщиной и ~2 м в глубину
(по записи 0,1 и 3,3); ворота 3,1 × 2,0 м сбоку от середины (по записи 5,6 × 2,8 по центру); створки и шины
срослись со стеной; бокс сплошной — открытым воротам нечего показать.
Что сделано (fix_ru «После картинки»): бокс построен заново по записи, текстура — с картинки concept.png
(грани выпрямлены по углам на картинке):
- стены из блоков 0,3 м, бокс от 3,3 м за передним краем до заднего, во всю ширину; крыша — плоский рубероид
  с бортом, верх 3,5 м; передняя стена — с картинки, проём ворот 1,2…6,8 м от левого края, 2,8 м высотой
  (полоса кладки над воротами сжата, рама ворот и кладка слева — с картинки, справа — та же кладка зеркально;
  фонарь и шины с рисунка стены убраны);
- внутри бокса: тёмные стены, пол на уровне площадки, тёмная смотровая яма 1 × 4 м — видно, когда створки открыты;
- створки gate_l / gate_r — отдельные узлы, оси на внешних петлях, ход 90° наружу; лицо — с картинки;
- площадка 8 × 3,3 × 0,1 м перед боксом, во всю ширину (рисунок — с картинки, шины с него убраны);
- фонарь над серединой ворот на 3,1 м (кронштейн, колпак), не горит;
- стопка из трёх шин без дисков 0,8 × 0,3 м с грунтозацепами, 7,15…7,95 м от левого края, вплотную к фасаду,
  правой створке не мешает;
- точки use (перед воротами), ready, bubble, veh_slot (над ямой в боксе).
Запуск: brun.sh finish.py garage_1 → brun.sh garage_1_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load
from fix_kit import cbox, tube, cyl
from b6_kit import TRIPO, concept, rect, crop, blur, Atlas, newbm, axis_of, outward, build

ID = 'garage_1'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

# ---------------------------------------------------------------- размеры (x — слева направо, −y — перед)
XW = 3.95; XR = 4.0                     # стены, крыша
YF, YB = -1.7, 4.95                     # перед и зад стен
WT = 0.3; ZW = 3.3; ZT = 3.5            # стена, верх стен, верх крыши
GX, GZ0, GZ1 = 2.8, 0.1, 2.9            # проём ворот, низ и верх
PADY = -5.0

# ---------------------------------------------------------------- текстура с картинки
FRs = rect(C, (184, 492), (868, 562), (184, 862), (868, 932), 1368, 740)       # передняя стена с рисунка
# фонарь с рисунка стены — кладкой правее (два блока)
x0, x1, sh = int(131 * 2), int(232 * 2), 440
FRs[0:200, x0:x1] = FRs[0:200, x0 + sh:x1 + sh]

def u_left(xm):                         # кладка и рама слева от проёма: метры → пиксели FRs
    if xm <= 0.98: return xm / 0.98 * 78 * 2
    return (78 + (xm - 0.98) / 0.22 * 19) * 2
def u_src(xm):
    if xm <= 1.2: return u_left(xm)
    if xm <= 4.0: return (97 + (xm - 1.2) / 2.8 * 209) * 2
    if xm <= 6.8: return (306 + (xm - 4.0) / 2.8 * 216) * 2
    return u_left(8.0 - xm)             # справа — кладка слева зеркально
def v_src(t):                           # t: 0 — верх стены (3,3), 1 — низ (0,1)
    if t <= 0.09: return t
    if t <= 0.125: return 0.205 + (t - 0.09) / 0.035 * 0.035
    return 0.24 + (t - 0.125) / 0.875 * 0.76
FW, FH = 1024, 410
UX = np.array([u_src(8.0 * (i + 0.5) / FW) for i in range(FW)]); VY = np.array([v_src((j + 0.5) / FH) * 740 for j in range(FH)])
xi = np.clip(UX.astype(int), 0, 1367); yi = np.clip(VY.astype(int), 0, 739)
FRONT = FRs[yi][:, xi]

SIDE = rect(C, (868, 562), (1142, 322), (868, 932), (1142, 655), 1024, 505)   # правый бок, столбец 0 — перед
ROOF = rect(C, (650, 188), (1152, 282), (178, 462), (882, 528), 1024, 864)     # строка 0 — зад
RIM = rect(C, (178, 465), (460, 492), (182, 492), (460, 520), 512, 26)
RIM = np.concatenate([RIM, RIM[:, ::-1]], 1)
PAD = rect(C, (184, 862), (868, 932), (95, 953), (779, 1023), 1024, 422)       # строка 0 — у стены
PAD[:240, 780:] = PAD[:240, 520:764]                                            # шины с рисунка площадки
LL = rect(C, (281, 591), (488, 609), (281, 864), (488, 883), 400, 400)
LR = rect(C, (492, 610), (706, 630), (492, 884), (706, 905), 400, 400)
LB = blur(LL[:, ::-1], 6) * 0.8
TREAD = crop(C, 728, 855, 862, 895, 256, 64); TREAD = np.concatenate([TREAD, TREAD], 1)
TTOP = crop(C, 726, 765, 866, 835, 128, 128)
SHADE = crop(C, 318, 556, 410, 590, 128, 48)

A = Atlas(2048)
A.put('front', (0, 0, 1024, 410), FRONT)
A.put('side', (0, 420, 1024, 925), SIDE)
A.put('side_in', (0, 935, 1024, 1440), SIDE * 0.5)
A.put('pad', (0, 1450, 1024, 1872), PAD)
A.put('roof', (1024, 0, 2048, 864), ROOF)
A.put('rim', (1024, 874, 2048, 900), RIM)
A.put('leafL', (1024, 910, 1424, 1310), LL)
A.put('leafR', (1434, 910, 1834, 1310), LR)
A.put('leafB', (1024, 1320, 1424, 1720), LB)
A.put('tread', (1434, 1320, 1946, 1384), TREAD)
A.put('ttop', (1434, 1394, 1562, 1522), TTOP)
A.put('shade', (1572, 1394, 1700, 1442), SHADE)
A.fill('frame', (1850, 910, 1880, 940), np.median(FRs[420:700, 160:190].reshape(-1, 3), 0))   # рама ворот слева
A.fill('floor', (1890, 910, 1920, 940), np.median(PAD.reshape(-1, 3), 0) * 0.55)
A.fill('pit', (1930, 910, 1960, 940), (0.07, 0.065, 0.06))
A.fill('metal', (1970, 910, 2000, 940), np.median(SHADE.reshape(-1, 3), 0))
A.fill('dark', (2010, 910, 2040, 940), (0.16, 0.15, 0.15))
A.fill('padside', (1850, 950, 1880, 980), np.median(PAD.reshape(-1, 3), 0) * 0.8)
A.fill('rubber', (1890, 950, 1920, 980), np.median(TTOP.reshape(-1, 3), 0) * 0.8)
A.fill('leafE', (1930, 950, 1960, 980), np.median(LL.reshape(-1, 3), 0) * 0.7)

solid = lambda nm: (lambda p: (0.5, 0.5))
sx = lambda p: (p.x + XW) / (2 * XW)
tz = lambda p: (ZW - p.z) / (ZW - GZ0)
sy = lambda p: (p.y - YF) / (YB - YF)

def paint(B, faces, fn):
    for f in faces:
        nm, g = fn(f, f.calc_center_median(), axis_of(f))
        A.proj(B, [f], nm, g)

B = newbm()
# ---------------------------------------------------------------- стены
def wall_uv(f, c, ax):
    inside = -XW + WT - 0.01 < c.x < XW - WT + 0.01 and YF + WT - 0.01 < c.y < YB - WT + 0.01
    if ax == 'y-':
        if c.y < YF + 0.01: return 'front', lambda p: (sx(p), tz(p))
        return 'side_in', lambda p: (sx(p), tz(p))
    if ax == 'y+':
        if c.y > YB - 0.01: return 'side', lambda p: (1 - sx(p), tz(p))
        return 'side_in', lambda p: (sx(p), tz(p))
    if ax in ('x+', 'x-'):
        if abs(c.x) < GX + 0.01 and c.y < YF + WT + 0.01: return 'frame', solid(0)       # откосы проёма
        if abs(c.x) > XW - 0.01:
            return 'side', (lambda p: (sy(p), tz(p))) if ax == 'x+' else (lambda p: (1 - sy(p), tz(p)))
        return 'side_in', lambda p: (sy(p), tz(p))
    if ax == 'z-' and abs(c.x) < GX + 0.01 and c.y < YF + WT + 0.01: return 'frame', solid(0)  # низ перемычки
    return 'dark', solid(0)

W = []
W += cbox(B, (-XW, YF, 0), (-GX, YF + WT, ZW), 0.03)            # перед слева
W += cbox(B, (GX, YF, 0), (XW, YF + WT, ZW), 0.03)              # перед справа
W += cbox(B, (-GX, YF, GZ1), (GX, YF + WT, ZW), 0.03)            # перемычка над воротами
W += cbox(B, (-XW, YF + WT, 0), (-XW + WT, YB - WT, ZW), 0.03)   # левая
W += cbox(B, (XW - WT, YF + WT, 0), (XW, YB - WT, ZW), 0.03)     # правая
W += cbox(B, (-XW, YB - WT, 0), (XW, YB, ZW), 0.03)              # задняя
paint(B, W, wall_uv)
# пол бокса и яма
FL = cbox(B, (-XW + WT, YF, 0), (XW - WT, YB - WT, GZ0), 0.0001)          # от фасада: порог под воротами
paint(B, FL, lambda f, c, ax: ('floor', solid(0)))
PT = cbox(B, (-0.5, YF + 1.2, GZ0 - 0.02), (0.5, YF + 5.2, GZ0 + 0.004), 0.0001)
paint(B, PT, lambda f, c, ax: ('pit', solid(0)))
# крыша
RF = cbox(B, (-XR, YF - 0.05, ZW), (XR, YB + 0.05, ZT), 0.04)
def roof_uv(f, c, ax):
    if ax == 'z+': return 'roof', lambda p: ((p.x + XR) / (2 * XR), (YB + 0.05 - p.y) / (YB - YF + 0.1))
    if ax == 'z-': return 'dark', solid(0)
    if ax[0] == 'y': return 'rim', lambda p: ((p.x + XR) / (2 * XR), (ZT - p.z) / (ZT - ZW))
    return 'rim', lambda p: ((p.y - YF) / (YB - YF), (ZT - p.z) / (ZT - ZW))
paint(B, RF, roof_uv)
# площадка
PD = cbox(B, (-XW, PADY, 0), (XW, YF - 0.001, GZ0), 0.03)
paint(B, PD, lambda f, c, ax: ('pad', lambda p: (sx(p), (YF - p.y) / (YF - PADY))) if ax == 'z+' else ('padside', solid(0)))
# фонарь: плашка, кронштейн, колпак
LY = YF
lamp = []
s, cp, L, R = cyl(B, (0, LY + 0.005, 3.17), (0, LY - 0.03, 3.17), 0.07, 12); lamp += s + cp
s, cp, L, R = tube(B, [(0, LY - 0.02, 3.17), (0, LY - 0.2, 3.17), (0, LY - 0.25, 3.14), (0, LY - 0.25, 3.08)], 0.025, 8); lamp += s + cp
paint(B, lamp, lambda f, c, ax: ('metal', solid(0)))
s, cp, L, R = cyl(B, (0, LY - 0.25, 3.10), (0, LY - 0.25, 2.96), 0.05, 20, r1=0.24)
for f in s:
    for l in f.loops:
        p = l.vert.co; an = math.atan2(p.y - (LY - 0.25), p.x)
        l[B.loops.layers.uv.active].uv = A.uv('shade', 0.5 + 0.5 * math.cos(an), (3.10 - p.z) / 0.14)
paint(B, cp, lambda f, c, ax: ('dark', solid(0)))

# ---------------------------------------------------------------- шины: три без дисков, Ø0,9, стопка 0,75 м, грунтозацепы (приёмка 2026-12-12)
SR, SH = 0.45 / 0.40, 0.25 / 0.30          # профиль ниже задан в долях шины 0,8 × 0,3
NS = 48
PROF = [(0.19, 0.05, 0), (0.24, 0.0, 0), (0.32, 0.008, 0), (0.385, 0.06, 1), (0.40, 0.15, 2), (0.385, 0.24, 1),
        (0.32, 0.292, 0), (0.24, 0.30, 0), (0.19, 0.25, 0)]        # плечи круглее: между шинами видна щель
TX, TY = 3.55, -2.2
uvl = B.loops.layers.uv.active
for k in range(3):
    z0 = GZ0 + 0.3 * SH * k; ph = k
    ox, oy = ((0.0, 0.0), (-0.035, 0.02), (0.02, -0.025))[k]          # стопка сложена неровно
    V = []
    for i in range(NS):
        an = 2 * math.pi * (i + 0.7 * k) / NS; ring = []
        for r, z, kn in PROF:
            if kn == 1: r -= 0.04 * ((i // 2 + ph + (z > 0.15)) % 2)          # грунтозацепы на плечах вразбежку
            if kn == 2: r -= 0.0
            ring.append(B.verts.new((TX + ox + r * SR * math.cos(an), TY + oy + r * SR * math.sin(an), z0 + z * SH)))
        V.append(ring)
    npf = len(PROF)
    for i in range(NS):
        j = (i + 1) % NS
        for q in range(npf):
            q2 = (q + 1) % npf
            f = B.faces.new((V[i][q], V[j][q], V[j][q2], V[i][q2]))
            tread = 2 <= q <= 5
            for l in f.loops:
                ii = V[i].index(l.vert) if l.vert in V[i] else None
                col = i if ii is not None else (i + 1)
                qq = (V[i] if ii is not None else V[j]).index(l.vert)
                if tread: l[uvl].uv = A.uv('tread', col / NS, (qq - 2) / 4)
                else:
                    p = l.vert.co; l[uvl].uv = A.uv('ttop', 0.5 + (p.x - TX - ox) / 0.9, 0.5 + (p.y - TY - oy) / 0.9)
bmesh.ops.recalc_face_normals(B, faces=B.faces[:])

# ---------------------------------------------------------------- створки
def leaf(x0, x1, name):
    G = newbm(); F = cbox(G, (x0, YF - 0.06, GZ0 + 0.01), (x1, YF - 0.002, GZ1 - 0.01), 0.008)
    def uvf(f, c, ax):
        if ax == 'y-': return name, lambda p: ((p.x - x0) / (x1 - x0), (GZ1 - p.z) / (GZ1 - GZ0))
        if ax == 'y+': return 'leafB', lambda p: ((x1 - p.x) / (x1 - x0), (GZ1 - p.z) / (GZ1 - GZ0))
        return 'leafE', solid(0)
    for f in F:
        nm, g = uvf(f, f.calc_center_median(), axis_of(f)); A.proj(G, [f], nm, g)
    return G
GL = leaf(-GX, -0.008, 'leafL'); GR = leaf(0.008, GX, 'leafR')

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
pts = {'use': (0.0, -3.6, GZ0), 'ready': (-2.4, -4.2, GZ0), 'bubble': (0.0, 1.6, 4.4), 'veh_slot': (0.0, 1.6, GZ0)}
build(root, mat, {'Body': (B, (0, 0, 0)), 'gate_l': (GL, (-GX, YF - 0.03, GZ0)), 'gate_r': (GR, (GX, YF - 0.03, GZ0))}, pts, OUT)

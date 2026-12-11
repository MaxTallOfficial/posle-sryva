"""Сборочный стенд 3 (assembly_rig_3): собран заново из простых тел, фактуры — с картинки (concept.png).
Узлы: arm_1 → arm_2 → arm_3 (рука), trolley → hoist → chain, hook (таль). Точки core_socket, slot_1, fx_weld, use,
bubble, ready.

Что было (2026-12-11, после Tripo и finish.py): одна сетка; крыша перекошена и оторвана от стоек, левой стены нет
(видны только щит и инструменты без стены), яма без дна (сквозь неё видно землю), рука манипулятора оплывшая,
таль, крюк и рука слиты со всем остальным, точек нет. Чинить по частям нечего — собрано заново по layout_en и fix_ru.
Что сделано (x — слева направо, −y — перед; размер 5,5 × 3,9 × 4,0):
- пол: цоколь из блоков 0,25 м, доски плитками 1,1 × 0,6 м (вырезка досок за ямой), яма 3,7 × 1,0 м (0,9–4,6 м
  от левого края, 1,45–2,45 м от переднего), бортик из бетона 0,25 м, дно ямы тёмное; лестница у левого конца;
- стены: задняя во всю ширину и левая от задней до левой стойки — цоколь из блоков до 0,7 м, выше панели
  (вырезка панелей задней стены); на левой стене изнутри щит насадок (вырезка щита картинки, ровно, без перекоса),
  поверх — пильный диск с зубьями и серый абразивный диск, наполовину закрытый кожухом;
- стойки 0,3 м на тумбах из блоков до 3,4 м, балка 0,35 м между ними, верх 3,3 м; крыша из четырёх панелей на 3,3–3,4
  от задней стены до балки; вывеска 2,5 × 0,45 м (3,55–4,0) на двух ножках 0,1 м по переднему краю крыши;
- таль: тележка на балке (trolley, едет по X) → жёлтая электроталь (hoist) → цепь (chain) и крюк (hook), низ крюка
  на 2,0 м; пульт на своём кабеле на 1,3 м, кнопки тёмные (красной нет); кабель щитка — вверх по задней стене,
  под крышей к правой стойке и петлями вдоль балки к тали;
- щиток с пятью платами (вырезка картинки) на задней стене, один кабель к сварочному аппарату на колёсах;
- стол справа спереди с тисками и открытым мягким ящиком (core_socket в нём);
- рука: тумба с мотором поворота (в Body) у переднего левого угла; arm_1 (поворот вокруг Z, повёрнут на 45° к яме)
  с плечевым мотором и первым звеном вверх; arm_2 (локоть, ось Y узла) — звено вперёд-вниз и мотор запястья;
  arm_3 — свисающее звено с кольцом-фланцем, центр фланца на 1,4 м над передним левым углом ямы; высота руки 2,4 м.
brun.sh finish.py assembly_rig_3 → brun.sh assembly_rig_3_fix.py IN.glb OUT.glb (IN — ради корня и материала)
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, check_open
from fix_kit import cbox, box, cyl, tube
from b6_kit import TRIPO, concept, crop, rect, blur, Atlas, newbm, axis_of, tri_count

ID = 'assembly_rig_3'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

XL, YF = 2.75, 1.95                      # полуширина, полуглубина
FZ = 0.25                                # пол
PIT = (-1.85, 1.85, -0.5, 0.5); BRD = 0.25
ZB, ZW = 0.7, 3.3                        # верх цоколя стен, верх стен (низ крыши)
PX, PY = -1.85, -1.15                    # тумба руки

# ---------------------------------------------------------------- атлас с картинки
A = Atlas(2048)
fill = lambda nm, box_, c: A.fill(nm, box_, np.array(c, np.float32))
A.put('wall', (0, 0, 512, 512), crop(C, 700, 400, 787, 660, 512, 512))
A.put('peg', (512, 0, 1024, 512), crop(C, 247, 360, 533, 647, 512, 512))
A.put('lwo', (1024, 0, 1280, 512), crop(C, 107, 353, 160, 740, 256, 512))
BLK = rect(C, (120, 912), (520, 990), (120, 960), (520, 1040), 768, 128)          # передняя грань цоколя вдоль кромки
A.put('block', (1280, 0, 2048, 128), BLK)
A.put('block2', (1280, 128, 1664, 256), BLK[:, :256])
A.put('plank', (1664, 128, 2048, 384), rect(C, (320, 888), (545, 933), (320, 935), (545, 980), 384, 256))
A.put('roof', (1280, 384, 1664, 640), rect(C, (865, 205), (1065, 173), (830, 290), (1030, 258), 384, 256))
A.put('beam', (0, 512, 1024, 576), crop(C, 240, 262, 960, 298, 1024, 64))
A.put('post', (1024, 512, 1088, 1024), crop(C, 995, 400, 1045, 735, 64, 512))
A.put('pillar', (1088, 512, 1280, 768), crop(C, 960, 767, 1067, 900, 192, 256))
A.put('sign', (0, 576, 1024, 768), crop(C, 400, 165, 793, 250, 1024, 192))
A.put('yellow', (1664, 384, 1920, 640), crop(C, 213, 593, 267, 647, 256, 256))
A.put('motor', (1280, 640, 1536, 896), crop(C, 167, 527, 233, 593, 256, 256))
A.put('hoist', (1536, 640, 1792, 896), crop(C, 545, 400, 670, 465, 256, 256))
A.put('chain', (1920, 384, 1984, 640), crop(C, 587, 487, 607, 647, 64, 256))
A.put('shield', (192, 768, 512, 1024), crop(C, 727, 460, 920, 580, 320, 256))
A.put('welder', (512, 768, 768, 1024), crop(C, 780, 593, 953, 740, 256, 256))
A.put('table', (768, 768, 1280, 832), crop(C, 585, 888, 950, 904, 512, 64))
A.put('leg', (768, 832, 832, 1024), crop(C, 567, 905, 597, 1000, 64, 192))
A.put('vise', (832, 832, 1024, 1024), crop(C, 600, 813, 707, 893, 192, 192))
A.put('case', (1792, 640, 2048, 896), crop(C, 790, 765, 925, 840, 256, 256))
A.put('casebox', (1280, 896, 1536, 1024), crop(C, 780, 860, 930, 905, 256, 128))
A.put('pit', (0, 1024, 512, 1280), blur(crop(C, 400, 770, 600, 820, 512, 256), 3) * 0.7)
A.put('conc', (512, 1024, 1024, 1152), crop(C, 965, 790, 1060, 830, 512, 128))
A.put('saw', (1024, 1024, 1280, 1280), crop(C, 267, 400, 347, 480, 256, 256))
A.put('abr', (1280, 1024, 1536, 1280), crop(C, 273, 547, 353, 627, 256, 256))
fill('dark', (1536, 1024, 1600, 1088), (0.27, 0.26, 0.24))
fill('steel', (1600, 1024, 1664, 1088), (0.5, 0.49, 0.47))
fill('cable', (1664, 1024, 1728, 1088), (0.06, 0.06, 0.06))
fill('rust', (1728, 1024, 1792, 1088), np.median(crop(C, 995, 400, 1045, 735, 8, 8).reshape(-1, 3), 0))

# ---------------------------------------------------------------- помощники
def bx(b, lo, hi, tex, ch=0.0):
    """коробка; tex — имя куска или словарь {'z+': …, 'x': …, '*': …}; развёртка по граням"""
    lo, hi = Vector(lo), Vector(hi); d = hi - lo
    F = cbox(b, lo, hi, ch) if ch else box(b, lo, hi)
    for f in F:
        ax = axis_of(f)
        nm = tex if isinstance(tex, str) else tex.get(ax, tex.get(ax[0], tex.get('*')))
        if ax[0] == 'z': fn = lambda p: ((p.x - lo.x) / d.x, (hi.y - p.y) / d.y)
        elif ax == 'x+': fn = lambda p: ((p.y - lo.y) / d.y, (hi.z - p.z) / d.z)
        elif ax == 'x-': fn = lambda p: ((hi.y - p.y) / d.y, (hi.z - p.z) / d.z)
        elif ax == 'y-': fn = lambda p: ((p.x - lo.x) / d.x, (hi.z - p.z) / d.z)
        else: fn = lambda p: ((hi.x - p.x) / d.x, (hi.z - p.z) / d.z)
        A.proj(b, [f], nm, fn)
    return F

def basis(ax):
    e1 = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized()
    return e1, ax.cross(e1)

def cy(b, p0, p1, r, n, side, cap=None):
    p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length; ax = (p1 - p0) / L; e1, e2 = basis(ax)
    s, c, _, _ = cyl(b, p0, p1, r, n)
    A.proj(b, list(s), side, lambda p: (abs(math.atan2((p - p0).dot(e2), (p - p0).dot(e1))) / math.pi, (p - p0).dot(ax) / L))
    A.proj(b, list(c), cap or side, lambda p: (0.5 + (p - p0).dot(e1) / (2 * r), 0.5 - (p - p0).dot(e2) / (2 * r)))

def tb(b, path, r, n, tex):
    s, c, _, _ = tube(b, [Vector(p) for p in path], r, n, True)
    A.proj(b, list(s) + list(c), tex, lambda p: (0.5, 0.5))

def ring(b, c, R, r, M, tex, nu=10, nv=5):
    """тор в плоскости XY матрицы M (3×3), центр c"""
    c = Vector(c)
    V = [[b.verts.new(c + M @ Vector(((R + r * math.cos(2 * math.pi * j / nv)) * math.cos(2 * math.pi * i / nu),
                                      (R + r * math.cos(2 * math.pi * j / nv)) * math.sin(2 * math.pi * i / nu),
                                      r * math.sin(2 * math.pi * j / nv)))) for j in range(nv)] for i in range(nu)]
    F = [b.faces.new((V[i][j], V[(i + 1) % nu][j], V[(i + 1) % nu][(j + 1) % nv], V[i][(j + 1) % nv]))
         for i in range(nu) for j in range(nv)]
    A.proj(b, F, tex, lambda p: (0.5, 0.5))

def link(b, p0, p1, w, h, tex):
    """брус в плоскости XZ от p0 до p1: ширина w по Y, толщина h поперёк"""
    p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length; d = (p1 - p0) / L; nrm = Vector((-d.z, 0, d.x))
    F = box(b, (-h / 2, -w / 2, 0), (h / 2, w / 2, L))
    M = Matrix((nrm, (0, 1, 0), d)).transposed()
    vs = {v for f in F for v in f.verts}
    for v in vs: v.co = p0 + M @ v.co
    A.proj(b, F, tex, lambda p: (0.5 + (p - p0).dot(nrm) / (2 * h), 1 - (p - p0).dot(d) / L))

# ---------------------------------------------------------------- Body
B = newbm()
px0, px1, py0, py1 = PIT
# цоколь: четыре куска вокруг ямы с бортиком, перед и зад — по три в ширину
xs = (-XL, -XL / 3, XL / 3, XL)
for y0, y1 in ((-YF, py0 - BRD), (py1 + BRD, YF)):
    for i in range(3): bx(B, (xs[i], y0, 0), (xs[i + 1], y1, FZ - 0.01), {'z': 'plank', '*': 'block'})
for x0, x1 in ((-XL, px0 - BRD), (px1 + BRD, XL)):
    bx(B, (x0, py0 - BRD, 0), (x1, py1 + BRD, FZ - 0.01), {'z': 'plank', '*': 'block'})
# доски плитками
TX_, TY_ = 1.1, 0.6
def planks(x0, x1, y0, y1):
    x = x0
    while x < x1 - 1e-6:
        xe = min(x + TX_, x1); y = y0
        while y < y1 - 1e-6:
            ye = min(y + TY_, y1); bx(B, (x, y, FZ - 0.01), (xe, ye, FZ), {'z': 'plank', '*': 'plank'}); y = ye
        x = xe
planks(-XL, XL, -YF, py0 - BRD); planks(-XL, XL, py1 + BRD, YF - 0.15)
planks(-XL, px0 - BRD, py0 - BRD, py1 + BRD); planks(px1 + BRD, XL, py0 - BRD, py1 + BRD)
# бортик ямы (он же стенки ямы) и дно
for lo, hi in (((px0 - BRD, py0 - BRD), (px1 + BRD, py0)), ((px0 - BRD, py1), (px1 + BRD, py1 + BRD)),
               ((px0 - BRD, py0), (px0, py1)), ((px1, py0), (px1 + BRD, py1))):
    bx(B, (lo[0], lo[1], 0.03), (hi[0], hi[1], FZ + 0.02), {'z+': 'conc', '*': 'pit'})
bx(B, (px0, py0, 0), (px1, py1, 0.03), 'pit')
# лестница в яму у левого конца
for yy in (-0.2, 0.2):
    tb(B, [(-1.80, yy, 0.03), (-1.80, yy, 0.72), (-1.84, yy, 0.80), (-1.92, yy, 0.83), (-2.0, yy, 0.80),
           (-2.04, yy, 0.72), (-2.04, yy, FZ + 0.02)], 0.018, 6, 'steel')
for zz in (0.14, 0.32, 0.52):
    cy(B, (-1.80, -0.2, zz), (-1.80, 0.2, zz), 0.012, 6, 'steel')
# стены: задняя (6 панелей) и левая (2 панели) — цоколь из блоков, выше панели
WB = 0.15
for i in range(6):
    x0 = -XL + i * 2 * XL / 6; x1 = x0 + 2 * XL / 6
    bx(B, (x0, YF - WB, FZ - 0.01), (x1, YF, ZB), 'block2')
    bx(B, (x0, YF - WB, ZB), (x1, YF, ZW), {'y+': 'lwo', '*': 'wall'})
for i in range(2):
    y0 = 0.15 + i * (YF - WB - 0.15) / 2; y1 = y0 + (YF - WB - 0.15) / 2
    bx(B, (-XL, y0, FZ - 0.01), (-XL + WB, y1, ZB), 'block2')
    bx(B, (-XL, y0, ZB), (-XL + WB, y1, ZW), {'x-': 'lwo', '*': 'wall'})
# щит насадок на левой стене изнутри, пильный и абразивный диски
GY0, GY1, GZ0, GZ1 = 0.2, YF - WB - 0.05, 1.0, 2.6
bx(B, (-XL + WB, GY0, GZ0), (-XL + WB + 0.02, GY1, GZ1), {'x+': 'peg', '*': 'dark'})
gy = lambda u: GY0 + u * (GY1 - GY0); gz = lambda v: GZ1 - v * (GZ1 - GZ0)
XW_ = -XL + WB + 0.02
cy(B, (XW_, gy(0.21), gz(0.28)), (XW_ + 0.012, gy(0.21), gz(0.28)), 0.22, 20, 'steel', 'saw')
cy(B, (XW_, gy(0.23), gz(0.79)), (XW_ + 0.03, gy(0.23), gz(0.79)), 0.2, 20, 'steel', 'abr')
zc = gz(0.79); yc = gy(0.23)
KV = []                                                               # кожух: полукруглая призма на верхней половине диска
for x in (XW_, XW_ + 0.07):
    KV.append([B.verts.new((x, yc + 0.24 * math.cos(math.pi * k / 10), zc + 0.24 * math.sin(math.pi * k / 10))) for k in range(11)])
KF = [B.faces.new((KV[0][k], KV[0][k + 1], KV[1][k + 1], KV[1][k])) for k in range(10)]
KF += [B.faces.new(KV[0][::-1]), B.faces.new(KV[1]), B.faces.new((KV[0][10], KV[0][0], KV[1][0], KV[1][10]))]
bmesh.ops.recalc_face_normals(B, faces=KF)
A.proj(B, KF, 'steel', lambda p: (0.5, 0.5))
# стойки, тумбы, балка, крыша, вывеска
for s in (-1, 1):
    bx(B, (s * 2.55 - 0.22, -0.22, FZ - 0.01), (s * 2.55 + 0.22, 0.22, 0.85), 'pillar', 0.02)
    bx(B, (s * 2.55 - 0.15, -0.15, 0.85), (s * 2.55 + 0.15, 0.15, 3.4), 'post', 0.015)
bx(B, (-XL, -0.17, 2.95), (XL, 0.17, ZW), {'x': 'post', '*': 'beam'}, 0.015)
for i in range(4):
    x0 = -XL - 0.05 + i * (2 * XL + 0.1) / 4
    bx(B, (x0, 0.0, ZW), (x0 + (2 * XL + 0.1) / 4, YF + 0.05, 3.4), {'z+': 'roof', '*': 'beam'})
for s in (-1, 1): bx(B, (s * 0.9 - 0.03, 0.06, 3.4), (s * 0.9 + 0.03, 0.14, 3.55), 'dark')
bx(B, (-1.25, 0.06, 3.55), (1.25, 0.14, 4.0), {'y-': 'sign', 'y+': 'sign', '*': 'steel'}, 0.012)
# щиток, кабели, сварочный аппарат
bx(B, (1.0, YF - WB - 0.14, 1.55), (1.75, YF - WB, 2.25), {'y-': 'shield', '*': 'steel'})
YC = YF - WB - 0.05
tb(B, [(1.6, YC, 2.25), (1.6, YC, 3.2), (1.75, YC - 0.05, 3.25), (2.25, YC - 0.1, 3.25), (2.3, 0.3, 3.25),
       (2.3, 0.22, 3.15), (2.3, 0.22, 2.95), (2.3, 0.1, 2.9), (2.3, -0.22, 2.92)], 0.02, 6, 'cable')
fest = [(2.3, -0.22, 2.92)]
X0f, X1f, NL = 2.3, 0.5, 4
for i in range(NL * 6):
    t = (i + 1) / (NL * 6); x = X0f + (X1f - X0f) * t
    fest.append((x, -0.22, 2.92 - 0.2 * math.sin(math.pi * ((t * NL) % 1.0)) ** 1.2))
tb(B, fest, 0.02, 6, 'cable')
bx(B, (1.6, 1.05, 0.33), (2.15, 1.6, 0.88), {'y-': 'welder', '*': 'dark'}, 0.02)
for yy in (1.15, 1.5): cy(B, (2.15, yy, 0.37), (2.21, yy, 0.37), 0.12, 12, 'dark', 'motor')
tb(B, [(1.25, YF - WB - 0.07, 1.55), (1.3, 1.65, 1.2), (1.6, 1.5, 0.95), (1.8, 1.35, 0.88)], 0.018, 6, 'cable')
# стол, тиски, мягкий ящик
TX0, TX1, TY0, TY1, TZ = 0.3, 2.0, -1.75, -1.15, 1.0
bx(B, (TX0, TY0, TZ), (TX1, TY1, TZ + 0.06), 'plank', 0.01)
for x in (TX0 + 0.06, TX1 - 0.06):
    for y in (TY0 + 0.06, TY1 - 0.06): bx(B, (x - 0.035, y - 0.035, FZ), (x + 0.035, y + 0.035, TZ), 'leg')
for y in (TY0 + 0.06, TY1 - 0.06): bx(B, (TX0 + 0.09, y - 0.02, 0.42), (TX1 - 0.09, y + 0.02, 0.48), 'plank')
bx(B, (0.45, -1.6, TZ + 0.06), (0.75, -1.3, TZ + 0.15), 'vise', 0.01)
for y0 in (-1.62, -1.42): bx(B, (0.5, y0, TZ + 0.15), (0.7, y0 + 0.07, TZ + 0.27), 'vise')
cy(B, (0.6, -1.7, TZ + 0.2), (0.6, -1.62, TZ + 0.2), 0.012, 6, 'steel')
cy(B, (0.53, -1.7, TZ + 0.2), (0.67, -1.7, TZ + 0.2), 0.01, 6, 'steel')
CB = (1.3, 1.8, -1.65, -1.3, TZ + 0.06, TZ + 0.18)
bx(B, (CB[0], CB[2], CB[4]), (CB[1], CB[3], CB[5]), {'z+': 'case', '*': 'casebox'}, 0.01)
F = bx(B, (CB[0], CB[3], CB[5]), (CB[1], CB[3] + 0.04, CB[5] + 0.35), {'y-': 'case', '*': 'casebox'}, 0.01)
bmesh.ops.rotate(B, verts=list({v for f in F for v in f.verts}), cent=(0, CB[3], CB[5]),
                 matrix=Matrix.Rotation(math.radians(-12), 3, 'X'))
# тумба руки с мотором поворота
cy(B, (PX, PY, FZ), (PX, PY, FZ + 0.07), 0.35, 16, 'dark', 'motor')
cy(B, (PX, PY, FZ + 0.07), (PX, PY, 0.6), 0.2, 12, 'dark')
cy(B, (PX, PY, 0.6), (PX, PY, 0.78), 0.26, 16, 'dark', 'motor')

# ---------------------------------------------------------------- рука (в плоскости руки: x — вдоль, z — вверх)
S0, E, W, FL = Vector((0, 0, 0.98)), Vector((0.15, 0, 2.2)), Vector((0.9, 0, 1.85)), 1.4
ym = lambda p, h: (Vector((p.x, -h, p.z)), Vector((p.x, h, p.z)))
A1 = newbm(); bx(A1, (-0.12, -0.12, 0.78), (0.12, 0.12, 0.84), 'dark')
cy(A1, *ym(S0, 0.17), 0.2, 16, 'dark', 'motor'); link(A1, S0, E, 0.2, 0.17, 'yellow')
A2 = newbm(); cy(A2, *ym(E, 0.16), 0.2, 16, 'dark', 'motor'); link(A2, E, W, 0.18, 0.15, 'yellow')
cy(A2, *ym(W, 0.13), 0.13, 12, 'dark', 'motor')
A3 = newbm(); link(A3, W, Vector((W.x, 0, FL + 0.03)), 0.14, 0.12, 'yellow')
cy(A3, (W.x, 0, FL + 0.03), (W.x, 0, FL - 0.03), 0.16, 16, 'steel', 'motor')

# ---------------------------------------------------------------- таль
ZT, ZH, ZC_, ZK = 2.95, 2.9, 2.55, 2.38                               # тележка, таль, низ тали, верх крюка
TR = newbm()
for s in (-1, 1):
    bx(TR, (-0.25, s * 0.2 - 0.02, 2.88), (0.25, s * 0.2 + 0.02, 3.1), 'hoist')
    for x in (-0.15, 0.15): cy(TR, (x, s * 0.18, 3.08), (x, s * 0.175 - s * 0.03, 3.08), 0.07, 10, 'dark', 'motor')
bx(TR, (-0.25, -0.22, 2.86), (0.25, 0.22, 2.9), 'hoist')
tb(TR, [(0.5, -0.22, 2.92), (0.42, -0.2, 2.86), (0.34, -0.12, 2.8)], 0.02, 6, 'cable')
HO = newbm()
bx(HO, (-0.2, -0.17, ZC_), (0.2, 0.17, ZH), 'hoist', 0.02)
cy(HO, (0.2, 0, 2.72), (0.42, 0, 2.72), 0.12, 12, 'yellow', 'motor')
tb(HO, [(0.32, 0, 2.6), (0.32, 0, 1.43)], 0.008, 5, 'cable')
bx(HO, (0.28, -0.04, 1.18), (0.36, 0.04, 1.43), 'yellow', 0.008)
for zz in (1.37, 1.3, 1.24): cy(HO, (0.32, -0.04, zz), (0.32, -0.055, zz), 0.014, 8, 'dark')
CH = newbm()
for i in range(3):
    zc = ZC_ - 0.03 - i * 0.055
    M = Matrix.Rotation(math.radians(90), 3, 'X') @ Matrix.Diagonal((0.65, 1, 1))
    if i % 2: M = Matrix.Rotation(math.radians(90), 3, 'Z') @ M
    ring(CH, (0, 0, zc), 0.035, 0.009, M, 'chain')
HK = newbm()
bx(HK, (-0.06, -0.05, ZK - 0.1), (0.06, 0.05, ZK), 'dark', 0.01)
hc = Vector((0.07, 0, 2.105)); hp = [(0, 0, ZK - 0.1), (0, 0, hc.z)]
for k in range(1, 9):
    t = math.pi + k * math.radians(210) / 8
    hp.append((hc.x + 0.07 * math.cos(t), 0, hc.z + 0.08 * math.sin(t)))
tb(HK, hp, 0.022, 8, 'steel')

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')

# ---------------------------------------------------------------- выгрузка
for o in list(bpy.data.objects):
    if o is not root: bpy.data.objects.remove(o)
root.location = (0, 0, 0)
def mk(name, b, parent, loc, rotz=0.0, shift=Vector((0, 0, 0))):
    bmesh.ops.translate(b, vec=-shift, verts=b.verts)
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    check_open(name, b)
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.parent = parent; o.location = loc; o.rotation_euler = (0, 0, rotz); return o
def pt(name, parent, loc):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    e.parent = parent; e.location = loc; return e
mk('Body', B, root, (0, 0, 0))
P1 = Vector((0, 0, 0.78))
o1 = mk('arm_1', A1, root, (PX, PY, 0.78), math.radians(45), P1)
o2 = mk('arm_2', A2, o1, E - P1, 0, E)
o3 = mk('arm_3', A3, o2, W - E, 0, W)
ot = mk('trolley', TR, root, (0, 0, ZT), 0, Vector((0, 0, ZT)))
oh = mk('hoist', HO, ot, (0, 0, ZH - ZT), 0, Vector((0, 0, ZH)))
mk('chain', CH, oh, (0, 0, ZC_ - ZH), 0, Vector((0, 0, ZC_)))
ok = mk('hook', HK, oh, (0, 0, ZK - ZH), 0, Vector((0, 0, ZK)))
pt('slot_1', ok, (0, 0, 2.0 - ZK)); pt('fx_weld', ok, (0, -0.25, 1.6 - ZK))
pt('core_socket', root, ((CB[0] + CB[1]) / 2, (CB[2] + CB[3]) / 2, CB[5] - 0.02))
pt('use', root, (1.15, -0.95, FZ)); pt('ready', root, (-0.6, -1.7, FZ)); pt('bubble', root, (0, 0, 4.4))
mat.use_backface_culling = False
bpy.context.view_layer.update()
ms = [o for o in bpy.data.objects if o.type == 'MESH']
print('TRIS', {o.name: tri_count(o) for o in ms}, sum(tri_count(o) for o in ms))
P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(min(p[i] for p in P), 3) for i in range(3)], [round(max(p[i] for p in P), 3) for i in range(3)])
print('FLANGE', [round(c, 3) for c in o3.matrix_world @ Vector((0, 0, FL - W.z))])
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')
print('EXPORTED', OUT)

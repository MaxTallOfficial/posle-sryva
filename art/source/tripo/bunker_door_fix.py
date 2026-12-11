"""bunker_door — дверь бункера в раме 1,5 × 0,4 × 2,4 м.

Что было: у Tripo рама перекошена (стоит с наклоном), полотно слито с рамой, низ полотна косой,
рычаг длинный, сзади ни рычага, ни полосы. ТЗ (fix_ru): рычаг 0,24 м от оси до конца ручки, ось в 0,1 м
от правого края полотна на высоте 1,0 м, ручка горизонтально к петлям; такой же рычаг сзади (сзади он
у левого края), полоса 0,1 м на ~1,15 м и сзади; нижняя петля центром в 0,3 м от низа полотна, верхняя
около 1,9 м; низ полотна параллелен земле, щель с рамой одинакова; полотно — узел door, ось по левой
передней кромке через центры петель; рычаги на полотне.

Что сделано: дверь построена заново. Рама — стойки 0,16 и перемычка 0,16 с фаской, проём 1,18 × 2,24;
полотно 1,15 × 2,21 × 0,06 со щелью 0,015 по всему контуру (и над полом), утоплено на 0,07 от переда рамы.
Притвор 0,035 за полотном по бокам и сверху, чтобы щель не светилась насквозь.
Петли — ствол Ø0,068 на левой передней кромке и пластина с двумя болтами, центры на 0,315 и 1,9 м.
Рычаги спереди и сзади: розетка, ступица, ручка 0,24 м к петлям. Узел door с началом на оси петель.
Текстура — с картинки: перед рамы и полотна выпрямлены по углам, петли, рычаг и старая полоса
закрашены соседними участками той же картинки, новая полоса 0,1 м — из куска старой; бока — с бока рамы.

Запуск: brun.sh bunker_door_fix.py IN.glb OUT.glb (IN — выход finish.py)
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load
from fix_kit import cbox, tube
from b6_kit import TRIPO, concept, rect, crop, Atlas, newbm, axis_of, outward, build, dump

ID = 'bunker_door'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

W, H = 1.5, 2.4
FY0, FY1 = -0.2, 0.2                    # рама
JW, HW = 0.16, 0.16                     # стойка, перемычка
OX, OZ = W / 2 - JW, H - HW             # проём ±0.59 × 0..2.24
G = 0.015
LX, LZ0, LZ1 = OX - G, G, OZ - G         # полотно ±0.575 × 0.015..2.225
LY0, LY1 = -0.13, -0.07                 # перед и зад полотна
HX, HY, HR = -OX, LY0 - 0.034, 0.034    # ось петель
HINGES = (LZ0 + 0.3, 1.9)
AXX, AXZ, ARM = LX - 0.1, 1.0, 0.24     # рычаг
ST0, ST1 = 1.10, 1.20                   # полоса

# ---------------------------------------------------------------- текстура с картинки (800 пикс/м)
FR = rect(C, (333, 152), (845, 282), (334, 1072), (845, 1160), 1200, 1920)
SIDE = rect(C, (845, 282), (920, 225), (845, 1155), (920, 1105), 160, 1200)
METAL = np.clip(crop(FR, 640, 1050, 880, 1110, 240, 120) * 1.1, 0, 1)          # ручка рычага на картинке
band = FR[906:968, 200:1080].copy()                                           # кусок старой полосы


def clone(x0, y0, x1, y1, dy, dx=0, fe=12, match=True, lim=None):
    """закрасить прямоугольник куском той же картинки со сдвигом (dx, dy): внутри целиком, снаружи
    мягкий край fe (не дальше lim); match — подогнать яркость по кайме"""
    X0, Y0, X1, Y1 = lim or (0, 0, FR.shape[1], FR.shape[0])
    ea, eb, fa, fb = max(x0 - fe, X0), min(x1 + fe, X1), max(y0 - fe, Y0), min(y1 + fe, Y1)
    src = FR[fa + dy:fb + dy, ea + dx:eb + dx].copy()
    if match:
        o = lambda ya, yb, xa, xb: FR[ya:yb, xa:xb].reshape(-1, 3).mean(0)
        src += (o(fa, y0, ea, eb) + o(y1, fb, ea, eb)) / 2 - (o(fa + dy, y0 + dy, ea + dx, eb + dx) + o(y1 + dy, fb + dy, ea + dx, eb + dx)) / 2
    gx, gy = np.arange(ea, eb), np.arange(fa, fb)
    kx = 1 - np.clip(np.maximum(x0 - gx, gx - (x1 - 1)) / fe, 0, 1); ky = 1 - np.clip(np.maximum(y0 - gy, gy - (y1 - 1)) / fe, 0, 1)
    k = np.minimum(ky[:, None], kx[None, :])[..., None]
    FR[fa:fb, ea:eb] = FR[fa:fb, ea:eb] * (1 - k) + src * k


LEAF = (182, 100, 1086, 1890)
clone(150, 850, 1110, 1022, -180)                              # старая полоса
clone(580, 975, 830, 1215, 0, dx=-300, match=False, lim=LEAF)  # рычаг — тем же рядом левее
clone(820, 975, 1082, 1215, 0, dx=-280, match=False, lim=LEAF)
clone(100, 255, 320, 600, 350)                                  # верхняя петля
clone(100, 1385, 320, 1740, -350)                               # нижняя петля

LF = crop(FR, 180, 100, 1090, 1890, 640, 1232)
r0 = int((LZ1 - ST1) / (LZ1 - LZ0) * 1232); r1 = int((LZ1 - ST0) / (LZ1 - LZ0) * 1232)
LF[r0:r1] = crop(band, 0, 0, band.shape[1], band.shape[0], 640, r1 - r0)
FF = np.zeros((960, 600, 3), np.float32); FF[:] = crop(FR, 0, 0, 1200, 1920, 600, 960)  # перед рамы 400 пикс/м
FF[:, :64] = crop(FR, 0, 0, 160, 1920, 64, 960)
FF[:, 536:] = crop(FR, 1100, 0, 1200, 1920, 64, 960)
FF[:64] = crop(FR, 0, 0, 1200, 96, 600, 64)

if os.environ.get('DBG'): dump(FR, os.environ['DBG'] + '_fr.ppm')
A = Atlas(2048)
A.put('leafF', (0, 0, 640, 1232), LF)
A.put('leafB', (640, 0, 1280, 1232), LF[:, ::-1])
A.put('frameF', (1280, 0, 1880, 960), FF)
A.put('frameB', (1280, 970, 1880, 1930), FF[:, ::-1])
A.put('side', (1890, 0, 2040, 1200), SIDE)
A.put('metal', (0, 1250, 170, 1730), METAL)
A.fill('dark', (200, 1250, 264, 1314), (0.10, 0.10, 0.09))

B, D = newbm(), newbm()                  # рама, полотно (door)


def frame_uv(bm, faces):
    for f in faces:
        ax = axis_of(f)
        if ax == 'y-': A.proj(bm, [f], 'frameF', lambda p: ((p.x + W / 2) / W, (H - p.z) / H))
        elif ax == 'y+': A.proj(bm, [f], 'frameB', lambda p: ((W / 2 - p.x) / W, (H - p.z) / H))
        elif ax[0] == 'x': A.proj(bm, [f], 'side', lambda p: ((p.y - FY0) / 0.4, (H - p.z) / H))
        else: A.proj(bm, [f], 'side', lambda p: ((p.y - FY0) / 0.4, (p.x + W / 2) / W))


def metal_uv(bm, faces, c, s):
    c = Vector(c)
    for f in faces:
        ax = axis_of(f)[0]; i, j = {'x': (1, 2), 'y': (0, 2), 'z': (0, 1)}[ax]
        A.proj(bm, [f], 'metal', lambda p: (0.5 + (p[i] - c[i]) / s, 0.5 - (p[j] - c[j]) / s))


def cylY(bm, x, z, y0, y1, r, n=16):
    s, cp, _, _ = tube(bm, [Vector((x, y0, z)), Vector((x, y1, z))], r, n, True, lambda i: r)
    return outward(bm, s + cp)


def cylZ(bm, x, y, z0, z1, r, n=16):
    s, cp, _, _ = tube(bm, [Vector((x, y, z0)), Vector((x, y, z1))], r, n, True, lambda i: r)
    return outward(bm, s + cp)


# ---------------------------------------------------------------- рама
frame_uv(B, outward(B, cbox(B, (-W / 2, FY0, 0), (-OX, FY1, OZ), 0.012)))
frame_uv(B, outward(B, cbox(B, (OX, FY0, 0), (W / 2, FY1, OZ), 0.012)))
frame_uv(B, outward(B, cbox(B, (-W / 2, FY0, OZ), (W / 2, FY1, H), 0.012)))
SW = 0.035                                                                    # притвор за полотном — щель не светится
frame_uv(B, outward(B, cbox(B, (-OX - 0.01, LY1 + 0.002, 0), (-OX + SW, LY1 + 0.04, OZ + 0.01), 0.004)))
frame_uv(B, outward(B, cbox(B, (OX - SW, LY1 + 0.002, 0), (OX + 0.01, LY1 + 0.04, OZ + 0.01), 0.004)))
frame_uv(B, outward(B, cbox(B, (-OX + SW, LY1 + 0.002, OZ - SW), (OX - SW, LY1 + 0.04, OZ + 0.01), 0.004)))

# ---------------------------------------------------------------- полотно
for f in outward(D, cbox(D, (-LX, LY0, LZ0), (LX, LY1, LZ1), 0.008)):
    ax = axis_of(f)
    if ax == 'y-': A.proj(D, [f], 'leafF', lambda p: ((p.x + LX) / (2 * LX), (LZ1 - p.z) / (LZ1 - LZ0)))
    elif ax == 'y+': A.proj(D, [f], 'leafB', lambda p: ((LX - p.x) / (2 * LX), (LZ1 - p.z) / (LZ1 - LZ0)))
    elif ax[0] == 'x': A.proj(D, [f], 'side', lambda p: (0.4 + (p.y - LY0) / 0.4, (H - p.z) / H))
    else: A.proj(D, [f], 'side', lambda p: (0.4 + (p.y - LY0) / 0.4, (p.x + W / 2) / W))

# петли: ствол на оси, пластина на переде полотна, два болта
for hz in HINGES:
    F = cylZ(D, HX, HY, hz - 0.11, hz + 0.11, HR)
    F += cylZ(D, HX, HY, hz + 0.11, hz + 0.125, HR * 0.55, 10) + cylZ(D, HX, HY, hz - 0.125, hz - 0.11, HR * 0.55, 10)
    F += outward(D, cbox(D, (HX, LY0 - 0.014, hz - 0.105), (-LX + 0.14, LY0 + 0.001, hz + 0.105), 0.005))
    for bz in (hz - 0.055, hz + 0.055):
        F += cylY(D, -LX + 0.095, bz, LY0 - 0.012, LY0 - 0.026, 0.016, 8)
    metal_uv(D, F, (HX + 0.06, HY, hz), 0.3)


# рычаги: розетка, ступица, ручка к петлям; сзади — зеркально
def lever(sgn, y0):
    out = lambda d: y0 - sgn * d
    F = cylY(D, AXX, AXZ, out(-0.001), out(0.014), 0.072, 20)
    F += cylY(D, AXX, AXZ, out(0.014), out(0.05), 0.042, 16)
    F += cylY(D, AXX, AXZ, out(0.05), out(0.06), 0.026, 12)
    ya, yb = sorted((out(0.022), out(0.048)))
    F += outward(D, cbox(D, (AXX - ARM + 0.024, ya, AXZ - 0.024), (AXX, yb, AXZ + 0.024), 0.006))
    F += cylY(D, AXX - ARM + 0.024, AXZ, out(0.022), out(0.048), 0.024, 14)
    metal_uv(D, F, (AXX - ARM / 2, y0, AXZ), 0.32)


lever(1, LY0)
lever(-1, LY1)

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
build(root, mat, {'Body': (B, (0, 0, 0)), 'door': (D, (HX, HY, LZ0))}, {'use': (0.2, -0.6, 0.0)}, OUT)

"""Трансформатор подстанции построен заново (приёмка 56: брак) по концепту и записи (layout_en): две балки, бак с фасками
и крышкой на болтах, два крепёжных ребра спереди, по блоку глубоких рёбер охлаждения слева и справа, три изолятора из
стопок дисков с отдельными медными клеммами (их ничто не соединяет), бачок на двух кронштейнах, одна изогнутая труба,
знак молнии и номер. 4,5 × 3 × 4,2 м. Фактура — вырезки с concept.png.
art/source/lib/brun.sh art/source/tripo/substation_transformer_fix.py"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_build import *

SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '7': 'abc', '4': 'fgbc'}


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def dark(w, h):
    return np.zeros((h, w, 3), np.float32) + np.array((0.17, 0.15, 0.135), np.float32)


def sign(w, h):
    a = np.zeros((h, w, 3), np.float32) + np.array((0.86, 0.66, 0.16), np.float32)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = x / w, y / h

    def poly(pts):
        inside = np.zeros_like(x, bool)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            hit = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-9) + x0)
            inside ^= hit
        return inside

    a[poly([(0.53, 0.28), (0.39, 0.62), (0.5, 0.62), (0.43, 0.88), (0.64, 0.52), (0.52, 0.52), (0.6, 0.28)])] = 0.1
    return a


def number(w, h):
    a = np.zeros((h, w, 3), np.float32) + np.array((0.80, 0.77, 0.70), np.float32)
    boxes = {'a': (0, 0, 20, 6), 'g': (0, 17, 20, 23), 'd': (0, 34, 20, 40), 'f': (0, 0, 6, 22), 'b': (14, 0, 20, 22),
             'e': (0, 18, 6, 40), 'c': (14, 18, 20, 40)}
    for i, ch in enumerate('0214'):
        ox, oy = w // 2 - 58 + i * 30, h // 2 - 20
        for s in SEG[ch]:
            x0, y0, x1, y1 = boxes[s]
            a[oy + y0:oy + y1, ox + x0:ox + x1] = (0.15, 0.13, 0.12)
    return a


root = begin('substation_transformer')
mat, R = atlas('substation_transformer', (2048, 1024), {
    'front': ((0, 0, 640, 640), [(238, 562), (738, 668), (738, 1046), (238, 962)], 1.04),
    'paint': ((640, 0, 896, 640), [(240, 575), (410, 612), (410, 985), (240, 950)], 1.04),
    'lid': ((896, 0, 1280, 256), [(842, 462), (962, 505), (905, 578), (795, 540)], 1.04),
    'cyl': ((1280, 0, 1664, 640), [(682, 94), (668, 184), (848, 214), (866, 128)], 1.06),
    'porc': ((1664, 0, 2048, 192), [(284, 333), (386, 344), (382, 368), (284, 357)], 1.05),
    'copper': ((1664, 192, 1792, 384), rect(318, 138, 350, 184), 1.05),
    'rust': ((896, 256, 1280, 384), [(712, 1150), (893, 1065), (893, 1088), (712, 1180)], 1.08),
    'pipe': ((1792, 192, 1920, 512), rect(1000, 385, 1032, 445), 1.08),
    'bolt': ((896, 384, 1024, 512), rect(188, 488, 205, 500), 1.05),
}, painted={'dark': ((1024, 384, 1088, 448), dark), 'sign': ((0, 640, 256, 896), sign),
            'number': ((256, 640, 512, 768), number)}, rough=0.65)

bm = new_bm()


def add(lo, hi, name='paint', bev=0.02, seg=1, names=None, sub=None):
    b = rbox(lo, hi, bev=bev, seg=seg)
    uv_box(b, R, names or {'all': name}, sub=sub)
    join(bm, b)


def patch(name='paint', w=0.3, h=0.3):
    """случайный кусок фактуры, чтобы повторы не бросались в глаза"""
    s, t = random.uniform(0, 1 - w), random.uniform(0, 1 - h)
    return {'all': (s, t, s + w, t + h)}


def bolt(p, axis='z', r=0.048, h=0.038):
    join(bm, lathe(p, [(r, 0.0), (r, h)], 6, R, 'bolt', axis=axis))


# балки: коробчатый профиль с полками, с торцов тёмное окно
for x in (-0.82, 0.82):
    add((x - 0.13, -1.49, 0.03), (x + 0.13, 1.49, 0.17), 'rust', bev=0.008)
    add((x - 0.18, -1.5, 0.0), (x + 0.18, 1.5, 0.045), 'rust', bev=0.008)
    add((x - 0.18, -1.5, 0.158), (x + 0.18, 1.5, 0.2), 'rust', bev=0.008)
    for y in (-1.493, 1.493):
        add((x - 0.075, y - 0.004, 0.06), (x + 0.075, y + 0.004, 0.142), 'dark', bev=0.0)

# бак и крышка
add((-1.35, -1.15, 0.2), (1.35, 1.15, 2.38), bev=0.08, seg=2,
    names={'all': 'paint', 'front': 'front', 'top': 'lid', 'bottom': 'dark'})
add((-1.39, -1.22, 2.34), (1.39, 1.19, 2.52), bev=0.045, names={'all': 'paint', 'top': 'lid'},
    sub={'all': (0.1, 0.1, 0.9, 0.3), 'top': (0, 0, 1, 1)})
for x in (-1.27, -0.42, 0.42, 1.27):
    bolt((x, -1.12, 2.52))
    bolt((x, 1.09, 2.52))
for y in (-0.38, 0.38):
    bolt((-1.27, y, 2.52))
    bolt((1.27, y, 2.52))

# два крепёжных ребра на передней стенке и башмаки на балках
for x in (-1.17, 1.17):
    add((x - 0.085, -1.21, 0.2), (x + 0.085, -1.14, 2.36), bev=0.015, sub=patch(w=0.18, h=0.9))
    add((x - 0.14, -1.29, 0.2), (x + 0.14, -1.13, 0.46), bev=0.03, sub=patch())
    bolt((x, -1.29, 0.33), axis='y', r=0.06, h=-0.04)
    for z in (0.66, 2.12):
        bolt((x, -1.21, z), axis='y', h=-0.035)

# блоки охлаждения: тёмная сердцевина, 12 пластин поперёк глубины, спереди и сзади — вертикальные брусья
for s in (-1, 1):
    def X(a, b):
        return (min(s * a, s * b), max(s * a, s * b))
    x0, x1 = X(1.33, 2.09)
    add((x0, -1.05, 0.48), (x1, 1.05, 2.22), 'dark', bev=0.0)
    for k in range(11):
        y = -0.98 + k * 0.196
        x0, x1 = X(1.33, 2.25)
        add((x0, y - 0.038, 0.4), (x1, y + 0.038, 2.3), bev=0.016, sub=patch(w=0.35, h=0.8))
    for y in (-1.15, 1.15):
        for a, b in ((1.36, 1.45), (1.56, 1.65), (1.76, 1.85), (1.96, 2.05), (2.16, 2.25)):
            x0, x1 = X(a, b)
            add((x0, y - 0.04, 0.4), (x1, y + 0.04, 2.3), bev=0.014, sub=patch(w=0.15, h=0.8))
        for z0, z1 in ((0.4, 0.51), (2.19, 2.3)):
            x0, x1 = X(1.33, 2.25)
            add((x0, y - 0.045, z0), (x1, y + 0.045, z1), bev=0.014, sub=patch(w=0.6, h=0.1))
    for z0, z1 in ((0.4, 0.5), (2.2, 2.29)):      # обвязка по наружному краю
        x0, x1 = X(2.16, 2.245)
        add((x0, -1.14, z0), (x1, 1.14, z1), bev=0.012, sub=patch(w=0.6, h=0.1))

# три изолятора в передней половине крышки
for x in (-0.8, 0.0, 0.8):
    y = -0.6
    add((x - 0.31, y - 0.31, 2.5), (x + 0.31, y + 0.31, 2.63), bev=0.025, sub=patch(), names={'all': 'paint', 'top': 'lid'})
    for dx in (-0.23, 0.23):
        for dy in (-0.23, 0.23):
            bolt((x + dx, y + dy, 2.63), r=0.045)
    prof = [(0.2, 2.63), (0.2, 2.7)]
    for k in range(5):
        z = 2.7 + k * 0.215
        r = 0.335 - 0.008 * k
        prof += [(0.17, z), (r - 0.02, z + 0.035), (r, z + 0.075), (r - 0.035, z + 0.115), (0.19, z + 0.175), (0.17, z + 0.2)]
    prof += [(0.17, 3.82)]
    join(bm, lathe((x, y, 0), prof, 16, R, 'porc'))
    join(bm, lathe((x, y, 0), [(0.19, 3.8), (0.19, 3.92), (0.17, 3.94)], 12, R, 'paint', vspan=(0.1, 0.3)))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        bolt((x + 0.14 * math.cos(a), y + 0.14 * math.sin(a), 3.93), r=0.032, h=0.03)
    join(bm, lathe((x, y, 0), [(0.085, 3.92), (0.085, 4.175), (0.068, 4.2)], 12, R, 'copper'))

# расширительный бачок на двух кронштейнах у заднего края
CY, CZ = 0.72, 3.3
join(bm, lathe((0, CY, CZ), [(0.29, -1.27), (0.29, 1.2)], 20, R, 'cyl', axis='x', caps=False))
for x0, x1 in ((-1.35, -1.24), (1.19, 1.3)):
    join(bm, lathe((0, CY, CZ), [(0.3, x0), (0.335, x0 + 0.02), (0.335, x1 - 0.02), (0.3, x1)], 20, R, 'cyl', axis='x'))
join(bm, lathe((0, CY, CZ), [(0.305, -1.05), (0.305, -0.98)], 20, R, 'cyl', axis='x', caps=False))
for k in range(8):
    a = k * math.pi / 4
    bolt((1.3, CY + 0.25 * math.cos(a), CZ + 0.25 * math.sin(a)), axis='x', r=0.035, h=0.035)
for x in (-0.72, 0.72):
    add((x - 0.15, CY - 0.25, 2.5), (x + 0.15, CY + 0.25, 2.6), bev=0.02, sub=patch())
    add((x - 0.09, CY - 0.13, 2.58), (x + 0.09, CY + 0.13, 3.08), bev=0.02, sub=patch(w=0.2, h=0.5))
    for z in (2.72, 2.94):
        bolt((x, CY - 0.13, z), axis='y', r=0.038, h=-0.03)
    for dy in (-0.19, 0.19):
        bolt((x, CY + dy, 2.6), r=0.035, h=0.03)

# одна изогнутая труба: из низа бачка у правого торца вниз в крышку
path = [Vector(p) for p in ((1.02, CY - 0.05, 3.06), (1.02, CY - 0.09, 2.95), (1.02, CY - 0.19, 2.88),
                            (1.02, CY - 0.31, 2.84), (1.02, CY - 0.39, 2.76), (1.02, CY - 0.41, 2.64), (1.02, CY - 0.41, 2.5))]
side, ends, L, rings = tube(bm, path, 0.078, 10, True)
lay = bm.loops.layers.uv.active
for i, f in enumerate(side + ends):
    for k, l in enumerate(f.loops):
        l[lay].uv = uvr(R, 'pipe', 0.2 + 0.6 * ((i % 10) / 10 + (0.1 if k in (1, 2) else 0)),
                        max(0.0, min(1.0, (l.vert.co.z - 2.5) / 0.6)))
join(bm, lathe((1.02, CY - 0.41, 0), [(0.155, 2.51), (0.155, 2.58)], 14, R, 'pipe'))
for k in range(5):
    a = k * math.tau / 5
    bolt((1.02 + 0.115 * math.cos(a), CY - 0.41 + 0.115 * math.sin(a), 2.58), r=0.025, h=0.025)

# знак молнии и номер слева на передней стенке
f = bm.faces.new([bm.verts.new(p) for p in ((-0.98, -1.156, 1.38), (-0.46, -1.156, 1.38), (-0.72, -1.156, 1.84))])
for l, (s, t) in zip(f.loops, ((0, 1), (1, 1), (0.5, 0))):
    l[lay].uv = uvr(R, 'sign', s, t)
f = bm.faces.new([bm.verts.new(p) for p in ((-0.98, -1.156, 1.08), (-0.46, -1.156, 1.08), (-0.46, -1.156, 1.3),
                                            (-0.98, -1.156, 1.3))])
for l, (s, t) in zip(f.loops, ((0, 1), (1, 1), (1, 0), (0, 0))):
    l[lay].uv = uvr(R, 'number', s, t)

mesh(bm, 'Body', mat, root)
finish_build('substation_transformer', root, angle=45)

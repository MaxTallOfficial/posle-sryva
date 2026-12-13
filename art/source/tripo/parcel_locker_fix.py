"""Постамат пересобран (приёмка 56: корпус перекошен, сетка дверец не та): скруглённый тёплый белый корпус
1,8 × 0,8 × 2,2 м на графитовом цоколе, 4 × 5 дверец, экран с трещиной на месте четырёх средних (3-й и 4-й ряды снизу,
центр экрана 1,3 м — fix_ru), 16 дверец. cell_door — отдельный узел (петли слева), за ним тёмная ячейка. Фактура —
дверца, экран, бока с наклейкой и цоколь с картинки; номера ячеек и знак корпорации нарисованы.
art/source/lib/brun.sh art/source/tripo/parcel_locker_fix.py"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_build import *

SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc',
       '8': 'abcdefg', '9': 'abfgcd'}


def numbers(w, h):
    """16 бирок с номерами: сетка 4 × 4"""
    a = np.zeros((h, w, 3), np.float32) + np.array((0.82, 0.78, 0.70), np.float32)
    cw, ch = w // 4, h // 4
    for i in range(16):
        ox, oy = (i % 4) * cw, (i // 4) * ch
        for d, ch_ in enumerate(f'{i + 1:02d}'):
            x, y = ox + cw // 2 - 20 + d * 24, oy + ch // 2 - 14
            boxes = {'a': (0, 0, 16, 4), 'g': (0, 12, 16, 16), 'd': (0, 24, 16, 28), 'f': (0, 0, 4, 16),
                     'b': (12, 0, 16, 16), 'e': (0, 12, 4, 28), 'c': (12, 12, 16, 28)}
            for s in SEG[ch_]:
                x0, y0, x1, y1 = boxes[s]
                a[y + y0:y + y1, x + x0:x + x1] = (0.16, 0.14, 0.13)
    return a


def logo(w, h):
    """знак корпорации: кольцо с дугой-крышей на графите"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = (x - w / 2) / h, (y - h * 0.58) / h
    r = np.hypot(x, y)
    a = np.zeros((h, w, 3), np.float32) + np.array((0.23, 0.21, 0.20), np.float32)
    ring = (np.abs(r - 0.24) < 0.055)
    roof = (np.abs(r - 0.43) < 0.05) & (y < -0.22)
    a[ring | roof] = (0.30, 0.62, 0.62)
    return a


root = begin('parcel_locker')
warm = (1.08, 1.15, 1.27)
mat, R = atlas('parcel_locker', (1024, 1024), {
    'door': ((0, 0, 256, 256), [(203, 180), (361, 209), (361, 384), (203, 358)], 1.08),
    'screen': ((256, 0, 640, 256), [(411, 595), (679, 642), (678, 830), (411, 791)], 1.05),
    'graphite': ((640, 0, 768, 128), [(385, 846), (690, 899), (690, 912), (385, 860)], 1.0),
    'side_r': ((0, 256, 256, 896), [(925, 340), (1062, 278), (1062, 1045), (925, 1125)], warm),
    'side_l': ((256, 256, 512, 896), [(925, 790), (1062, 725), (1062, 1035), (925, 1110)], warm),
    'white': ((512, 256, 1024, 640), [(470, 75), (1000, 180), (885, 245), (330, 140)], (1.04, 1.1, 1.2)),
    'plinth': ((512, 640, 1024, 768), [(200, 1068), (880, 1192), (880, 1222), (200, 1106)], 1.05),
}, painted={'numbers': ((0, 896, 384, 1024), numbers), 'logo': ((640, 128, 768, 200), logo)}, rough=0.6)

body = new_bm()
b = rbox((-0.9, -0.4, 0), (0.9, 0.4, 0.14), bev=0.022)
uv_box(b, R, {'all': 'plinth'})
join(body, b)
b = rbox((-0.89, -0.362, 0.13), (0.89, 0.39, 2.2), bev=0.1, seg=3)
uv_box(b, R, {'all': 'white', 'left': 'side_l', 'right': 'side_r'})
join(body, b)


def quad(bm, x0, x1, z0, z1, y, name, st=(0, 0, 1, 1)):
    lay = bm.loops.layers.uv.active
    f = bm.faces.new([bm.verts.new(p) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))])
    s0, t0, s1, t1 = st
    for l, (s, t) in zip(f.loops, ((s0, t1), (s1, t1), (s1, t0), (s0, t0))):
        l[lay].uv = uvr(R, name, s, t, pad=1)
    return f


# тёмная подложка в щелях между дверцами и дно открытой ячейки
W, H, Z0 = 0.4, 0.36, 0.22
quad(body, -0.812, 0.812, Z0 - 0.012, Z0 + 5 * H + 0.012, -0.364, 'graphite')
# экран на месте четырёх средних дверец
b = rbox((-W + 0.006, -0.4, Z0 + 2 * H + 0.006), (W - 0.006, -0.362, Z0 + 4 * H - 0.006), bev=0.014)
uv_box(b, R, {'all': 'graphite'})
join(body, b)
quad(body, -0.3, 0.3, 1.09, 1.53, -0.402, 'screen')
quad(body, -0.085, 0.085, 0.965, 1.055, -0.402, 'logo')

CELL = (2, 1)          # столбец, ряд снизу
door_bm, num = None, 0
for row in range(4, -1, -1):
    for col in range(4):
        if col in (1, 2) and row in (2, 3):
            continue
        x0, z0 = -2 * W + col * W + 0.006, Z0 + row * H + 0.006
        x1, z1 = x0 + W - 0.012, z0 + H - 0.012
        b = rbox((x0, -0.398, z0), (x1, -0.368, z1), bev=0.012)
        uv_box(b, R, {'all': 'graphite', 'front': 'door'})
        t = new_bm()
        quad(t, x0 + 0.02, x0 + 0.095, z1 - 0.062, z1 - 0.022, -0.4, 'numbers',
             ((num % 4) / 4 + 0.03, (num // 4) / 4 + 0.03, (num % 4 + 1) / 4 - 0.03, (num // 4 + 1) / 4 - 0.03))
        join(b, t)
        num += 1
        if (col, row) == CELL:
            door_bm, hinge = b, (x0, -0.37, (z0 + z1) / 2)
            cell = new_bm()
            f = quad(cell, x0, x1, z0, z1, -0.3655, 'graphite')
            f.material_index = 1
            join(body, cell)
        else:
            join(body, b)
print('DOORS', num)
mesh(body, 'Body', [mat, dark_mat()], root)
mesh(door_bm, 'cell_door', mat, root, hinge)
finish_build('parcel_locker', root, angle=50)

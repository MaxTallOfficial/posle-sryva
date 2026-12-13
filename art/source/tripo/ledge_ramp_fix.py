"""ledge_ramp — деревянный въезд 3 × 6 м. У Tripo низ висит в воздухе, настил почти горизонтален, стойки одной
высоты, поэтому построен заново по записи: настил из досок поперёк, ровный подъём от земли до 1,5 м, 8 поперечных
планок, 2 продольные балки, три пары стоек на 2, 4 и 6 м от переда (выше с каждой парой). Фактура — с картинки."""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

random.seed(3)
m = Model('ledge_ramp')
T = Tex(m.ident)
GRAIN = [(1124, 420), (1124, 606), (1162, 620), (1162, 434)]
T.img('plank1', 1024, 128, GRAIN, k=(1.27, 1.27, 1.25), nx=2)
T.img('plank2', 1024, 128, GRAIN, k=(1.17, 1.16, 1.14), nx=2)
T.img('beam', 1024, 128, GRAIN, k=0.86, nx=2)
T.img('post', 128, 512, [(1122, 410), (1160, 425), (1160, 625), (1122, 612)])
T.img('strip', 1024, 96, [(50, 908), (394, 1018), (388, 1032), (42, 920)])
T.solid('bolt', (0.36, 0.34, 0.33), 0.06)
m.textures(T)
top = lambda y: 0.05 + 1.415 * (y + 3) / 6


def slope(bm):
    """уложить деталь по наклону настила (z относительно верха настила), ниже земли не уходить"""
    for v in bm.verts:
        v.co.z = max(v.co.z + top(v.co.y), 0.0)
    bm.normal_update()
    return bm


for i in range(20):
    y0 = -3 + i * 0.3
    dx = random.uniform(-0.012, 0.0)
    b = box((-1.49 - dx, y0 + 0.006, -0.08), (1.49 + dx, y0 + 0.294, random.uniform(-0.008, 0)), 0.012)
    uv_box(b, m.R, {'all': 'plank1' if i % 3 else 'plank2'})
    m.add(slope(b))
for x in (-1.36, 1.36):
    b = box((x - 0.1, -2.72, -0.3), (x + 0.1, 3.0, -0.075), 0.015)
    uv_box(b, m.R, {'all': 'beam'})
    m.add(slope(b))
    # клин у земли, чтобы балка начиналась от самого переда
    m.add(prism([(-2.98, 0.0), (-2.72, 0.0), (-2.72, top(-2.72) - 0.07)], 0, x - 0.1, x + 0.1), 'beam')
for y in (-1.0, 1.0, 2.87):
    for sx in (-1, 1):
        x = sx * 1.37
        h = top(y) - 0.075
        m.add(box((x - 0.115, y - 0.12, 0), (x + 0.115, y + 0.12, h - 0.02), 0.02), 'post')
        m.add(box((sx * 1.46 - 0.035, y - 0.15, h - 0.21), (sx * 1.46 + 0.035, y + 0.15, h - 0.01), 0.012), 'beam')
        m.add(rod([(sx * 1.48, y, h - 0.11), (sx * 1.515, y, h - 0.11)], 0.04, 10, 0.025), 'bolt')
for i in range(8):
    y = -2.86 + i * 5.72 / 7
    b = box((-1.5, y - 0.11, -0.02), (1.5, y + 0.11, 0.035), 0.012)
    uv_box(b, m.R, {'all': 'strip'})
    m.add(slope(b))
    for x in (-1.36, 1.36):
        m.add(slope(rod([(x, y, 0.025), (x, y, 0.055)], 0.045, 8, 0.025)), 'bolt')
m.export()

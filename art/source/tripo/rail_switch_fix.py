"""rail_switch — железнодорожная стрелка 4,5 × 9 м. У Tripo рычаг вдвое выше нужного, путь уже, остряки и рычаг слиты
со всем, поэтому построена заново по записи: колея 1,5, прямой путь у левого края и ответвление к заднему правому
углу (четыре конца рельсов сзади), два остряка — узел blades, 12 шпал (три свежие), переводная стойка с рычагом
1,1 м и жёлтым противовесом — узел lever (ось на крышке коробки), тяга вдоль шпалы. Фактуры — с картинки."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

m = Model('rail_switch')
T = Tex(m.ident)
T.img('dark', 1024, 128, [(190, 1065), (290, 1083), (290, 1108), (190, 1090)], nx=3)
T.img('light', 1024, 128, [(560, 832), (790, 870), (790, 884), (560, 846)], nx=3)
T.img('top', 128, 1024, [(266, 872), (278, 879), (170, 1040), (158, 1033)], ny=3)
T.img('box', 256, 128, [(810, 812), (918, 832), (918, 862), (810, 842)])
T.img('lid', 128, 128, [(830, 778), (912, 790), (910, 798), (828, 786)])
T.solid('rust', (0.45, 0.29, 0.18), 0.09, cells=24)
T.solid('iron', (0.34, 0.28, 0.23), 0.07)
T.solid('steel', (0.55, 0.50, 0.45), 0.05)
T.solid('yellow', (0.86, 0.63, 0.16), 0.05)
T.solid('grip', (0.47, 0.30, 0.19), 0.05)
m.textures(T)


def s(y):
    t = min(max((y + 1) / 5.5, 0), 1)
    return t * t * (3 - 2 * t)


L = lambda y: -1.75 + 2.3 * s(y)     # левый рельс ответвления
B = lambda y: -0.25 + 2.3 * s(y)     # правый (переходит из прямого переднего)
RAIL_Z = 0.12
PROFILE = [(-0.075, 0), (0.075, 0), (0.075, 0.025), (0.022, 0.036), (0.022, 0.095), (0.045, 0.105), (0.045, 0.145),
           (0.032, 0.155), (-0.032, 0.155), (-0.045, 0.145), (-0.045, 0.105), (-0.022, 0.095), (-0.022, 0.036), (-0.075, 0.025)]


def ys(y0, y1, step=0.3):
    n = max(int((y1 - y0) / step), 1)
    return [y0 + (y1 - y0) * i / n for i in range(n + 1)]


def rail(fn, y0, y1, to='Body', taper=False, step=0.3):
    Y = ys(y0, y1, step)
    n = len(Y) - 1
    bm = sweep([(fn(y), y, RAIL_Z) for y in Y], PROFILE,
               scale=(lambda i: (0.2 + 0.8 * min(i / n * 1.6, 1), 0.93 + 0.07 * min(i / n * 2, 1))) if taper else None)
    lay = bm.loops.layers.uv.active
    for f in bm.faces:
        head = f.normal.z > 0.6 and f.calc_center_median().z > RAIL_Z + 0.13
        for l in f.loops:
            x, y, z = l.vert.co
            l[lay].uv = uvr(m.R, 'top' if head else 'rust', 0.5 + (x - fn(y)) / 0.09 if head else (y * 0.7) % 1.0,
                            (y * 0.33) % 1.0 if head else (z - RAIL_Z) / 0.16)
    m.add(bm, to=to)


rail(lambda y: -1.75, -4.5, 4.5, step=4.5)
rail(lambda y: -0.25, -4.5, -1.0, step=3.5)
rail(B, -1.0, 4.5)
rail(L, 1.0, 4.5)
rail(lambda y: -0.25, 1.0, 4.5, step=3.5)

m.node('blades', (-1.0, -1.0, RAIL_Z))
rail(lambda y: L(y) + 0.17 * (1 - (y + 1) / 2), -1.0, 1.0, to='blades', taper=True)
rail(lambda y: -0.25 - 0.075 * (1 - (y + 1) / 2), -1.0, 1.0, to='blades', taper=True)
for x in (-1.75 + 0.17, -0.325):
    m.add(box((x - 0.06, -1.08, 0.125), (x + 0.06, -0.98, 0.175), 0.008), 'iron', to='blades')

# шпалы и подкладки с болтами
for i in range(12):
    y = -4.125 + 0.75 * i
    x1 = min(max(B(y) + 0.5, 0.25), 2.25)
    if i == 4:
        x1 = 1.15
    b = box((-2.25, y - 0.15, 0), (x1, y + 0.15, RAIL_Z), 0.022)
    m.add(b, 'light' if i in (4, 5, 6) else 'dark')
    xs = [-1.75, -0.25 if y < -1 else B(y)]
    if y > -1:
        xs += [L(y), -0.25]
    xs.sort()
    groups = [[xs[0]]]
    for x in xs[1:]:
        (groups[-1].append(x) if x - groups[-1][-1] < 0.3 else groups.append([x]))
    for g in groups:
        x0, x2 = g[0] - 0.14, g[-1] + 0.14
        m.add(box((x0, y - 0.11, RAIL_Z - 0.002), (x2, y + 0.11, RAIL_Z + 0.016), 0.005), 'iron')
        for bx in (x0 + 0.04, x2 - 0.04):
            m.add(rod([(bx, y, RAIL_Z + 0.01), (bx, y, RAIL_Z + 0.048)], 0.032, 8, 0.018), 'steel')

# переводная стойка и тяга
SX, SY = 0.75, -1.125
m.add(box((SX - 0.2, SY - 0.145, RAIL_Z - 0.002), (SX + 0.2, SY + 0.145, RAIL_Z + 0.03), 0.008), 'iron')
m.add(box((SX - 0.17, SY - 0.125, RAIL_Z + 0.02), (SX + 0.17, SY + 0.125, 0.48), 0.014), 'box')
m.add(box((SX - 0.185, SY - 0.14, 0.475), (SX + 0.185, SY + 0.14, 0.52), 0.012), 'lid')
for bx in (-0.14, 0.14):
    for by in (-0.1, 0.1):
        m.add(rod([(SX + bx, SY + by, 0.515), (SX + bx, SY + by, 0.54)], 0.022, 8, 0.012), 'steel')
for by in (-0.055, 0.055):
    m.add(box((SX - 0.06, SY + by - 0.014, 0.515), (SX + 0.06, SY + by + 0.014, 0.61), 0.008), 'iron')
ry = -1.02
m.add(rod([(SX - 0.16, ry, 0.165), (-1.62, ry, 0.165)], 0.024, 8), 'steel')
for x in (0.36, 0.02):
    m.add(box((x - 0.04, ry - 0.055, RAIL_Z - 0.002), (x + 0.04, ry + 0.055, 0.198), 0.008), 'iron')

m.node('lever', (SX, SY, 0.575))
m.add(rod([(SX, SY - 0.075, 0.575), (SX, SY + 0.075, 0.575)], 0.028, 10), 'steel', to='lever')
m.add(box((SX - 0.035, SY - 0.022, 0.545), (SX + 0.035, SY + 0.022, 0.96), 0.01), 'iron', to='lever')
m.add(rod([(SX, SY, 0.93), (SX, SY, 0.97)], 0.038, 10, 0.038), 'steel', to='lever')
m.add(rod([(SX, SY, 0.965), (SX, SY, 1.1)], 0.034, 10, 0.05), 'grip', to='lever')
m.add(rod([(SX, SY - 0.11, 0.75), (SX, SY - 0.02, 0.75)], 0.13, 18), 'yellow', to='lever')
m.add(rod([(SX, SY - 0.135, 0.75), (SX, SY - 0.105, 0.75)], 0.035, 10), 'steel', to='lever')
m.export(points={'use': (1.6, SY, 0)})

"""Химик, уровень 2 (worker_chemist_2): узлы Arm_L/R, Leg_L/R → Knee_L/R, HeadPivot; точки BatterySlot, SteamOut.

Что было не так (приёмка 2026-12-13): сетка цельная; лишняя П-образная медная трубка на спине слева — убрана,
стенка бака закрыта; короб на спине был глухой — в нём ниша гнезда с тёмным металлом и рамкой; задние стороны
наплечных щитков и голеней/бёдер были серыми — накладки с синей клёпаной пластиной (вырезка с передней стороны
самой модели); колбы — стекло (FlaskGlass).
brun.sh worker_chemist_2_fix.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worker2_kit import *
import math

ident = 'worker_chemist_2'
root, body, bm, mat, src = start(ident)
blue = front_patch(body, -0.286, -0.139, 0.122, 0.343, 'blue_plate')     # пластина голени спереди
mats = [mat, dark_mat(), glass_mat('FlaskGlass', (0.74, 0.84, 0.88, 0.38)), blue]

# лишняя П-образная трубка (от щитка вниз до муфты верхнего витка): всё дальше стенки бака (дуга вокруг оси
# (0; 0,27)) слева сзади вычитается булевыми призмами. Выше — срезы красятся в металл бака; у змеевика — в медь,
# виток кончается заглушкой сразу за муфтой (y = 0,437)
uv_can, uv_copper = src.at((-0.1, 0.55, 1.12)), src.at((0.0, 0.62, 0.89))
for z0, z1, r, x1, y0, uv in ((1.105, 1.50, 0.298, -0.125, 0.447, uv_can), (0.99, 1.106, 0.297, -0.06, 0.437, uv_copper)):
    c = cutter(bm); a0 = math.acos(x1 / r); a1 = math.pi - math.asin((y0 - 0.27) / r)
    arc = [(r * math.cos(a0 + (a1 - a0) * i / 7), 0.27 + r * math.sin(a0 + (a1 - a0) * i / 7)) for i in range(8)]
    prism(c, arc + [(-0.62, y0), (-0.62, 0.78), (x1, 0.78)], z0, z1, uv)
    boolean_cut(bm, mats, c)

recess(bm, mats, (-0.085, 0.47, 1.20), (0.085, 0.72, 1.36))
rim(bm, -0.085, 0.085, 1.20, 1.36, 0.025, 0.545, 0.60, src.at((0.39, 0.2, 1.3)), src.at((0.0, 0.59, 1.44)))
for sx in (-1, 1):                                                   # наплечные щитки сзади
    x0, x1 = sorted((sx * 0.232, sx * 0.475))
    slab(bm, x0, x1, (1.29, 1.475), 3, turn=True, back=0.437)


def side(sx, a, b, levels):
    x0, x1 = sorted((sx * a, sx * b))
    return lambda part: slab(part, x0, x1, levels, 3)


extra = {}
for S, sx in (('L', -1), ('R', 1)):
    extra[f'Leg_{S}'] = side(sx, 0.148, 0.258, (0.535, 0.575, 0.618))
    extra[f'Knee_{S}'] = side(sx, 0.145, 0.282, (0.135, 0.19, 0.245, 0.32))
# щиток у этого химика выдвинут вперёд: рука режется перед ним, ось плеча — у его лицевой стенки
chemist_parts(ident, root, body, bm, mats, extra, arm_cut=(0.06, 1.27), arm_pivot=(0.09, 1.31))
empty('BatterySlot', root, (0, 0.55, 1.28))
done(ident, root, body, bm, mats)

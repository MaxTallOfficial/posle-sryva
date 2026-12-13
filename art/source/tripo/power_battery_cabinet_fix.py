"""power_battery_cabinet (приёмка 13, записи layout_en / forbid): корпус построен заново 0,9 × 0,5 × 1,4 — спина и левый
бок гладкие (отражённые гнёзда, второй рычаг и кабель убраны), три гнезда 0,25 × 0,3 с зазором 0,04 и по два медных
штыря, рычаг на правом боку ручкой вверх (узел lever, ось вдоль X), один бронекабель из правого бока уходит в землю.
Фактуры — вырезки картинки. art/source/lib/brun.sh art/source/tripo/power_battery_cabinet_fix.py"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import *

ID = 'power_battery_cabinet'
root, old, mat, pts = start(ID)
old.free()
C = concept_px(ID)
paint_px = quad(C, [(585, 1140), (1085, 1310), (1085, 1590), (585, 1420)], 256, 256)
paint_m = img_mat('cab_paint', mirrored(paint_px, 1, 2), 0.6, 0.15, k=1.1, contrast=1.15, size=(256, 512))
lid_m = img_mat('cab_lid', quad(C, [(880, 285), (1370, 440), (1170, 525), (690, 366)], 256, 128), 0.55, 0.15,
                k=1.05, size=(256, 256))
steel = img_mat('cab_steel', mirrored(quad(C, [(1322, 830), (1346, 822), (1346, 1060), (1322, 1070)], 32, 160), 4, 1),
                0.45, 0.45, size=(128, 128))
dark = img_mat('cab_dark', quad(C, [(626, 800), (650, 808), (650, 900), (626, 890)], 16, 32), 0.85, size=(16, 16), k=1.15)
copper = img_mat('cab_copper', quad(C, [(640, 738), (668, 730), (668, 760), (640, 770)], 16, 16), 0.35, 0.3, size=(16, 16), k=1.3)
MATS = [paint_m, lid_m, steel, dark, copper]
PAINT, LID, STEEL, DARK, COPPER = range(5)
FY = -0.235
SX = (-0.29, 0.0, 0.29)


def uvm(bm, mi):
    return world_uv(bm, mi, 0.9, 1.8 if mi == PAINT else 0.9, (0.5, 0.5 if mi == LID else 0.0))


# корпус с гнёздами
cuts = [(prism((x - 0.125, FY - 0.1, 0.95), (x + 0.125, FY + 0.09, 1.25), 0), 'DIFFERENCE') for x in SX]
body = boolean(prism((-0.433, FY, 0.09), (0.433, 0.235, 1.31), 0), cuts, 0.016)
uvm(body, PAINT)
for f in body.faces:
    m = f.calc_center_median()
    if 0.945 < m.z < 1.255 and FY + 0.015 < m.y < 0.0 and any(abs(m.x - x) < 0.127 for x in SX):
        f.material_index = DARK


def add(lo, hi, mi, ch=0.01):
    join(body, uvm(prism(lo, hi, ch), mi))


def bolt(p, axis, r=0.016):
    a = Vector(p)
    join(body, uvm(rod([a, a + Vector(axis) * 0.014], r, 6), STEEL))


add((-0.45, -0.25, 0.0), (0.45, 0.25, 0.1), PAINT, 0.028)                  # цоколь
add((-0.45, -0.25, 1.295), (0.45, 0.25, 1.388), LID, 0.032)                   # крышка
add((-0.36, -0.17, 1.38), (0.36, 0.17, 1.394), LID, 0.005)
for x in (-0.31, 0.31):
    for y in (-0.125, 0.125):
        bolt((x, y, 1.386), (0, 0, 1))
for x in SX:
    for lo, hi in (((x - 0.143, FY - 0.012, 1.25), (x + 0.143, FY + 0.006, 1.268)),
                   ((x - 0.143, FY - 0.012, 0.932), (x + 0.143, FY + 0.006, 0.95)),
                   ((x - 0.143, FY - 0.012, 0.948), (x - 0.125, FY + 0.006, 1.252)),
                   ((x + 0.125, FY - 0.012, 0.948), (x + 0.143, FY + 0.006, 1.252))):
        add(lo, hi, STEEL, 0.004)
    by = FY + 0.09                                                          # гнездо мелкое: штыри видно с игровой камеры
    for dx in (-0.055, 0.055):                                             # штыри 4 см на задней стенке
        add((x + dx - 0.015, by - 0.052, 1.06), (x + dx + 0.015, by + 0.004, 1.13), COPPER, 0.004)
for x in (-0.39, 0.39):
    for z in (0.16, 0.87):
        bolt((x, FY, z), (0, -1, 0))
for y in (-0.185, 0.185):
    for z in (0.16, 1.22):
        bolt((0.433, y, z), (1, 0, 0))
        bolt((-0.433, y, z), (-1, 0, 0))

# плита рубильника и сальник кабеля
add((0.43, -0.09, 0.86), (0.455, 0.09, 1.14), STEEL, 0.008)
for y in (-0.065, 0.065):
    for z in (0.885, 1.115):
        bolt((0.453, y, z), (1, 0, 0), 0.012)
join(body, uvm(rod([(0.43, 0.02, 0.27), (0.462, 0.02, 0.27)], 0.072, 14), STEEL))
join(body, uvm(rod([(0.46, 0.02, 0.27), (0.483, 0.02, 0.27)], 0.052, 14), STEEL))
path = [(0.45, 0.02, 0.27), (0.487, 0.02, 0.268), (0.512, 0.02, 0.245), (0.524, 0.02, 0.2), (0.524, 0.02, 0.11),
        (0.522, 0.02, 0.05), (0.522, 0.02, 0.0)]
join(body, uvm(rod(path, 0.04, 10), DARK))
node(body, 'Body', MATS, root, (0, 0, 0))

# рубильник: ось на 1,0 м, ручка 0,35 вверх
lv = uvm(rod([(0.452, 0, 1.0), (0.498, 0, 1.0)], 0.062, 18), STEEL)
join(lv, uvm(rod([(0.496, 0, 1.0), (0.508, 0, 1.0)], 0.02, 8), STEEL))
join(lv, uvm(rod([(0.488, 0, 1.0), (0.488, 0, 1.2)], 0.019, 10), STEEL))
join(lv, uvm(rod([(0.488, 0, 1.19), (0.488, 0, 1.215)], 0.033, 12), STEEL))
join(lv, uvm(rod([(0.488, 0, 1.21), (0.488, 0, 1.35)], 0.029, 12, rfn=None), STEEL))
for f in lv.faces:
    f.material_index = 0
node(lv, 'lever', [steel], root, (0.47, 0, 1.0))
empty('use', root, (0, -0.75, 0))
finish13(ID, root)

"""scrap_car_s4 — рама, собранная заново (приёмка 2026-12-12): 2 швеллера 3,9 м, 5 поперечин, лист пола между
2-й и 4-й, верх 0,45 м, кирпичные стопки scrap_car. Фактура с картинки. brun.sh scrap_car_s4_fix.py IN OUT"""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from scrap_kit import *

out = scene('scrap_car_s4')
I = 'scrap_car_s4'
rust = mat(I, 'rust', (0.15, 0.269, 0.49, 0.2925), (2.0, 0.27), size=512, gain=(1.2, 1.03, 0.88))
floor = mat(I, 'floor', (0.285, 0.21, 0.36, 0.252), (0.7, 0.45))
brick = mat(I, 'brick', (0.044, 0.308, 0.093, 0.322), (0.36, 0.12))
mortar = flat('scrap_mortar', (0.16, 0.11, 0.08))
dark = flat('scrap_frame_dark', (0.17, 0.105, 0.07))
edge = flat('scrap_frame_edge', (0.70, 0.60, 0.50), 0.2)
hole = flat('scrap_hole', (0.06, 0.045, 0.035))

parts = []
for side in (-1, 1):
    parts += channel(3.9, 1.7, side, 0.18, 0.27, rust, dark, edge)
    for end in (-1, 1):                                            # концевые проушины с отверстием
        parts.append(box('lug', (0.25, 0.17, 0.29), (end * 1.825, side * 0.753, 0.305), rust, bevel=0.022, long=0,
                         edge=edge))
        parts.append(tube('lug_hole', (end * 1.845, side * 0.82, 0.305), (end * 1.845, side * 0.85, 0.305), 0.05,
                          hole, wall=0, n=10))
for x in (-1.885, -0.945, 0.0, 0.945, 1.885):
    w = 0.13 if abs(x) < 1.8 else 0.12
    parts.append(box('cross', (w, 1.58, 0.13), (x, 0, 0.372), rust, bevel=0.016, long=1, edge=edge))
parts.append(box('floor', (1.89, 1.56, 0.02), (0, 0, 0.333), floor, bevel=0.004, long=0))
for sx in (-1, 1):
    for sy in (-1, 1):
        parts += brick_stack(1.445 * sx, 0.66 * sy, brick, mortar)
assemble(parts)
point('hit', (0.9, -0.86, 0.36))
export(out)

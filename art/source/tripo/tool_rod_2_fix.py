"""Удочка tool_rod_2 (телескоп из труб): собрана заново из простых тел, фактуры — с картинки (concept.png).
Узлы rod_1…rod_4 (колена, они же кости гибкого удилища; складываются друг в друга до 0,9 м) и reel (катушка).
Точки grip_r, grip_l, tip, reel, stow.

Что было (2026-12-11, после Tripo и finish.py): сырой габарит 0,29 × 0,14 × 1,0 м, после finish.py 0,34 × 0,70 × 2,4 —
Tripo растянул картинку: трубки толстые, муфты, кольца смотрят вбок, штырь над верхним кольцом, катушка высоко
и большая, всё одной сеткой. Правки по fix_ru (высоты от комля):
1) трубки заново цилиндрами светло-серой стали (фактура — вырезки нижней и верхних трубок картинки):
   0–0,90 м Ø5 см; 0,90–1,40 Ø4,4; 1,40–1,90 Ø3,8; 1,90–2,40 Ø3,2; общая длина 2,40 м;
   каждая трубка — свой узел rod_k, начало на оси у её нижнего конца (верхние входят в нижние: складывание до 0,9 м);
2) муфт нет: у верхнего конца каждой трубки (0,90 / 1,40 / 1,90 / 2,40) короткое сварное ушко, кольцо в 2 см от трубки;
3) кольца лежат поперёк удилища: отверстие смотрит вдоль удилища вверх;
4) штыря над верхним кольцом нет: кольцо на самом конце 2,40 м, там же точка tip (центр кольца);
5) катушка с пластиной: центр крепления на 0,24 м; барабан Ø9 см, ось по Y (поперёк, к зрителю), правый край
   в 9 см от поверхности нижней трубки, ручка спереди (−Y); узел reel, начало на оси барабана;
   пластина и кронштейн — в rod_1; фактуры — вырезки щеки, пластины и ручки картинки;
6) ткань двумя полосами 0,08–0,18 и 0,30–0,40 м поверх трубки Ø5 см (вырезка обмотки картинки);
7) габарит 0,14 × 0,10 × 2,40 (по записи 0,16 × 0,10 × 2,40), низ на нуле; начало модели — в grip_r, как у tool_rod_1.
Точки: grip_r — верхняя обмотка (0,35 м), grip_l — нижняя обмотка (0,13 м), reel — центр барабана, stow — середина.
brun.sh finish.py tool_rod_2 → brun.sh tool_rod_2_fix.py IN.glb OUT.glb (IN — ради корня и материала)
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b6_kit import *
from fix_kit import cyl, box

ID = 'tool_rod_2'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)
SEG = [(0.0, 0.90, 0.025), (0.90, 1.40, 0.022), (1.40, 1.90, 0.019), (1.90, 2.40, 0.016)]   # низ, верх, радиус
ZR, RC, CY = 0.24, 0.045, -0.012                                  # катушка: центр по высоте, радиус щеки, середина по Y
XR = 0.025 + 0.092 - RC                                           # ось барабана: правый край в 9,2 см от трубки
O = Vector((0, 0, 0.35))                                          # grip_r

A = Atlas(1024)
A.put('tube1', (0, 0, 128, 1024), crop(C, 588, 680, 636, 900, 128, 1024))
A.put('tube2', (128, 0, 256, 1024), crop(C, 597, 250, 613, 600, 128, 1024))
A.put('cloth', (256, 0, 384, 256), crop(C, 584, 1110, 638, 1163, 128, 256))
FT = crop(C, 643, 978, 747, 1030, 256, 128)                       # щека: верхняя половина без нарисованной ручки,
A.put('face', (384, 0, 640, 256), np.concatenate([FT, FT[::-1]]))  # низ — её отражение
A.put('rim', (640, 0, 768, 256), crop(C, 728, 1000, 744, 1060, 128, 256))
A.put('plate', (256, 256, 320, 512), crop(C, 612, 995, 638, 1083, 64, 256))
A.put('knob', (320, 256, 384, 320), crop(C, 702, 1092, 740, 1108, 64, 64))
A.fill('dark', (384, 256, 416, 288), np.median(crop(C, 628, 632, 650, 650, 8, 8).reshape(-1, 3), 0) * 0.9)
A.fill('steel', (416, 256, 448, 288), np.median(crop(C, 590, 700, 634, 880, 8, 8).reshape(-1, 3), 0))

wrap = lambda p, cx, cy: abs(math.atan2(p.y - cy, p.x - cx)) / math.pi       # зеркальная развёртка: шва нет
T = lambda r: list(r[0]) + list(r[1])

def torus(b, c, R, r, nu=12, nv=6):
    """кольцо в плоскости XY (отверстие вдоль удилища)"""
    V = [[b.verts.new(c + Vector(((R + r * math.cos(2 * math.pi * j / nv)) * math.cos(2 * math.pi * i / nu),
                                  (R + r * math.cos(2 * math.pi * j / nv)) * math.sin(2 * math.pi * i / nu),
                                  r * math.sin(2 * math.pi * j / nv)))) for j in range(nv)] for i in range(nu)]
    return [b.faces.new((V[i][j], V[(i + 1) % nu][j], V[(i + 1) % nu][(j + 1) % nv], V[i][(j + 1) % nv]))
            for i in range(nu) for j in range(nv)]

parts = {}
for k, (z0, z1, r) in enumerate(SEG, 1):
    b = newbm(); nm = 'tube1' if k == 1 else 'tube2'
    s, cp, _, _ = cyl(b, (0, 0, z0), (0, 0, z1), r, 16)
    A.proj(b, list(s), nm, lambda p: (wrap(p, 0, 0), 1 - (p.z - z0) / (z1 - z0)))
    A.proj(b, list(cp), 'steel', lambda p: (0.5, 0.5))
    zr = z1 - 0.008                                               # кольцо и ушко у верхнего конца
    F = box(b, (r - 0.002, -0.0025, zr - 0.004), (r + 0.012, 0.0025, zr + 0.004)); A.proj(b, F, 'dark', lambda p: (0.5, 0.5))
    F = torus(b, Vector((r + 0.02, 0, zr)), 0.009, 0.0022); A.proj(b, F, 'dark', lambda p: (0.5, 0.5))
    if k == 1:
        for c0, c1 in ((0.08, 0.18), (0.30, 0.40)):              # обмотка тканью
            F = T(cyl(b, (0, 0, c0), (0, 0, c1), r + 0.0025, 16))
            A.proj(b, F, 'cloth', lambda p: (wrap(p, 0, 0), 1 - (p.z - c0) / (c1 - c0)))
        F = box(b, (0.004, -0.031, ZR - 0.045), (0.034, -0.021, ZR + 0.045))          # пластина спереди-справа
        A.proj(b, F, 'plate', lambda p: ((p.x - 0.004) / 0.03, (ZR + 0.045 - p.z) / 0.09))
        for dz in (-0.028, 0.028):                                                       # болты пластины
            F = T(cyl(b, (0.019, -0.031, ZR + dz), (0.019, -0.036, ZR + dz), 0.005, 8)); A.proj(b, F, 'dark', lambda p: (0.5, 0.5))
        F = box(b, (0.030, -0.028, ZR - 0.02), (XR, -0.022, ZR + 0.02))                 # кронштейн к оси катушки
        A.proj(b, F, 'plate', lambda p: (0.5, (ZR + 0.02 - p.z) / 0.04))
    parts[f'rod_{k}'] = (b, (0, 0, z0))

# катушка: две щеки, барабан, ступица, ручка спереди; ось по Y
R = newbm(); yf, yb = CY - 0.016, CY + 0.016                      # передняя и задняя внутренние плоскости
for y0, y1 in ((yf - 0.006, yf), (yb, yb + 0.006)):
    s, cp, _, _ = cyl(R, (XR, y0, ZR), (XR, y1, ZR), RC, 24)
    A.proj(R, list(s), 'rim', lambda p: (0.5, wrap(Vector((p.x, p.z, 0)), XR, ZR)))
    A.proj(R, list(cp), 'face', lambda p: (0.5 + (p.x - XR) / (2 * RC), 0.5 - (p.z - ZR) / (2 * RC)))
s, cp, _, _ = cyl(R, (XR, yf, ZR), (XR, yb, ZR), RC * 0.8, 16)
A.proj(R, list(s) + list(cp), 'rim', lambda p: ((p.y - yf) / (yb - yf), wrap(Vector((p.x, p.z, 0)), XR, ZR)))
F = T(cyl(R, (XR, yf - 0.006, ZR), (XR, yf - 0.012, ZR), 0.009, 10)); A.proj(R, F, 'steel', lambda p: (0.5, 0.5))
F = box(R, (XR - 0.006, yf - 0.016, ZR - 0.042), (XR + 0.006, yf - 0.010, ZR + 0.004))        # рычаг ручки
A.proj(R, F, 'plate', lambda p: (0.5, (ZR + 0.004 - p.z) / 0.046))
F = T(cyl(R, (XR, yf - 0.016, ZR - 0.036), (XR, yf - 0.050, ZR - 0.036), 0.0075, 10))         # ручка вперёд
A.proj(R, F, 'knob', lambda p: ((p.y - yf + 0.05) / 0.034, 0.5 + (p.z - ZR + 0.036) / 0.016))
parts['reel'] = (R, (XR, CY, ZR))

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
r4 = SEG[-1][2]
pts = {'grip_r': O, 'grip_l': Vector((0, 0, 0.13)), 'tip': Vector((r4 + 0.02, 0, 2.40 - 0.008)),
       'reel': Vector((XR, CY, ZR)), 'stow': Vector((0, 0, 1.2))}
for b, _ in parts.values(): bmesh.ops.translate(b, vec=-O, verts=b.verts)
build(root, mat, {n: (b, Vector(p) - O) for n, (b, p) in parts.items()}, {n: p - O for n, p in pts.items()}, OUT)

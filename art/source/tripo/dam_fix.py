"""dam (приёмка 13, записи layout_en / fix_ru): блок построен заново ровной трапецией (основание 2 м, проход 1,4 м,
высота 4), щит 2 × 2,7 садится на землю, две направляющие, рама подъёмника 0,7 м, винт Ø0,12, штурвал Ø0,6 на 4,9.
Фактуры — вырезки картинки (бетон с потёками внизу, ржавая сталь). art/source/lib/brun.sh art/source/tripo/dam_fix.py"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import *

ID = 'dam'
root, old, mat, pts = start(ID)
old.free()
C = concept_px(ID)
face = quad(C, [(48, 450), (316, 512), (316, 986), (48, 940)], 180, 512)
conc = img_mat('dam_concrete', mirrored(face, 4, 1), 0.92, contrast=0.75, k=0.96, size=(1024, 512))
rust = img_mat('dam_rust', quad(C, [(394, 668), (795, 742), (795, 1062), (394, 990)], 256, 256), 0.55, 0.35, k=1.04)
iron = img_mat('dam_iron', mirrored(quad(C, [(337, 470), (376, 478), (376, 960), (337, 952)], 40, 400), 4, 2), 0.5, 0.4,
               k=1.05, size=(256, 512))

# блок: профиль (y, z) вдоль X
blk = extrude_profile([(-1.0, 0.0), (1.0, 0.0), (0.4, 4.0), (-1.0, 4.0)], 0, -3.0, 3.0)
bevel(blk, 0.06)
world_uv(blk, 0, 5.6, 4.0, (0.5, 0.0))
lay = blk.loops.layers.uv.active
for f in blk.faces:                                  # торцы — вдоль Y, проход — светлая верхняя полоса
    n = f.normal
    if abs(n.z) > 0.7:
        for l in f.loops:
            l[lay].uv = (l.vert.co.x / 5.6 + 0.5, 0.6 + (l.vert.co.y + 1.0) / 2.0 * 0.38)
    elif abs(n.x) > 0.7:
        for l in f.loops:
            l[lay].uv = ((l.vert.co.y + 1.0) / 5.6 + 0.1, l.vert.co.z / 4.0)
body = blk                                           # материалы: 0 бетон, 1 ржавый щит, 2 сталь


def add(lo, hi, mi, ch=0.014, scale=1.4):
    join(body, world_uv(prism(lo, hi, ch), mi, scale))


def bolt(x, y, z, r=0.055):
    join(body, world_uv(rod([(x, y, z), (x, y - 0.035, z)], r, 10), 2, 0.5))
    join(body, world_uv(rod([(x, y - 0.03, z), (x, y - 0.055, z)], r * 0.55, 8), 2, 0.5))


join(body, world_uv(prism((-1.01, -1.08, 0.0), (1.01, -0.99, 2.7), 0.02), 1, 2.02, 2.7, (0.5, 0.0)))  # щит
add((-1.0, -1.1, 2.62), (1.0, -1.0, 2.7), 2)                               # верхняя кромка щита
for s in (-1, 1):
    add((s * 1.11 - 0.12, -1.15, 0.0), (s * 1.11 + 0.12, -0.99, 4.0), 2, 0.022)      # направляющая
    for z in (0.28, 2.0, 3.72):
        bolt(s * 1.11, -1.15, z)
    add((s * 1.11 - 0.15, -1.17, 4.0), (s * 1.11 + 0.15, -0.87, 4.08), 2)            # пята стойки
    add((s * 1.11 - 0.115, -1.135, 4.07), (s * 1.11 + 0.115, -0.905, 4.7), 2, 0.022)  # стойка
    bolt(s * 1.11, -1.135, 4.52, 0.065)
add((-1.0, -1.11, 4.43), (1.0, -0.93, 4.61), 2, 0.02)                      # перекладина
SY = -1.085
join(body, world_uv(rod([(0, SY, 4.40), (0, SY, 4.65)], 0.125, 16), 2, 0.8))         # гайка
add((-0.21, -1.19, 2.68), (0.21, -1.0, 2.9), 2, 0.022)                     # башмак винта на щите
for x in (-0.12, 0.12):
    bolt(x, -1.19, 2.78, 0.04)
# винт Ø0,12 с витками
prof = [(0.045, 0.0)]
h = 0.0
while h < 4.86 - 2.9 - 0.07:
    prof += [(0.045, h + 0.012), (0.064, h + 0.03), (0.064, h + 0.045), (0.045, h + 0.063)]
    h += 0.07
prof.append((0.045, 4.86 - 2.9))
screw = lathe((0, SY, 2.9), prof, 12, {'_size': (8, 8), 'a': (0, 0, 8, 8)}, 'a', caps=True)
bmesh.ops.recalc_face_normals(screw, faces=screw.faces[:])
join(body, world_uv(screw, 2, 0.6))
# штурвал Ø0,6 лежит на верхушке винта
wz = 4.862
join(body, world_uv(torus((0, SY, wz), 0.265, 0.037, (1, 0, 0), (0, 1, 0), 28, 8), 2, 1.2))
for a in (0, math.pi / 2):
    d = Vector((math.cos(a + 0.6), math.sin(a + 0.6), 0))
    join(body, world_uv(rod([Vector((0, SY, wz)) - d * 0.26, Vector((0, SY, wz)) + d * 0.26], 0.024, 8), 2, 1.2))
join(body, world_uv(rod([(0, SY, 4.82), (0, SY, 4.9)], 0.072, 14), 2, 0.5))
node(body, 'Body', [conc, rust, iron], root, (0, 0, 0))
finish13(ID, root)

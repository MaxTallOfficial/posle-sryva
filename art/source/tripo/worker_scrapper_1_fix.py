"""Разборщик, уровень 1 (worker_scrapper_1): подвижные узлы Track_L, Track_R, Arm_L → Coupling, Arm_R, HeadPivot;
точки BatterySlot, ToolMount. Без отражения: муфта слева (−X), магнит с кабелем справа (+X) — как в записи.

Что было не так (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- два замкнутых острова: гусеницы с рамой и стиральная машина с руками и головой; дыр, просвета, пропавших частей нет;
  ничего не отделено — анимировать нечем;
- габариты 1,41 × 1,70 × 1,9 против записи 1,6 × 1,6 × 1,9: руки ближе к корпусу, длиннее вперёд — по картинке, не тянул.
Что сделано:
- гусеницы отрезаны плоскостью z = 0,43 по верху траков (стойки рамы — на раме);
- руки отрезаны плоскостью x = −0,40 / +0,38 снаружи ступицы плеча (ступица на корпусе); кабель магнита отрезан той же
  плоскостью у борта и уходит с рукой;
- муфта — горизонтальное кольцо под концом левой руки, отрезано плоскостью z = 1,0 (насадка вниз), ось Z;
- голова — плоскостью z = 1,64 над крышкой машины;
- обломки в несколько граней — к соседней части.
Подвижные узлы: Track_* — без поворота (траки — прокруткой/покачиванием), Arm_L/Arm_R — ось X (ось плеча; бросок через
плечо — Arm_R), Coupling — ось Z, HeadPivot — ось Z. Гнездо батареи — открытая коробка посередине спины рамы (по записи).
brun.sh finish.py worker_scrapper_1 → brun.sh worker_scrapper_1_fix.py IN.glb OUT.glb → brun.sh decimate.py OUT.glb OUT.glb 10000
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, empty, set_body, check_open, cap, cut, flood, take, on_plane
from worker_kit import boxpart, bbox, report_open, strays
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'worker_scrapper_1'); mat = body.data.materials[0]


def mid(V):
    lo, hi = [min(p[i] for p in V) for i in range(3)], [max(p[i] for p in V) for i in range(3)]
    return Vector([(lo[i] + hi[i]) / 2 for i in range(3)])


def arm_cut(bm, x, sgn, seed, R=0.6):
    P = Vector((x, 0, 1.2)); N = Vector((sgn, 0, 0))
    cut(bm, P, N, lambda c: (c - P).length < R)
    pl = on_plane(P, N)
    ids = flood(bm, seed, lambda e: pl(e) and (e.verts[0].co - P).length < R)
    print('ARM', x, 'faces', len(ids)); assert len(ids) < 1500, 'рука не отделилась'
    A = take(bm, lambda c, f: f.index in ids)
    return A, mid([v.co for v in A.verts if abs(v.co.x - x) < 1e-4 and 1.15 < v.co.z < 1.5 and abs(v.co.y) < 0.25])


armL, SHL = arm_cut(bm, -0.40, -1, (-0.5, -0.65, 0.98))   # муфта
armR, SHR = arm_cut(bm, 0.38, 1, (0.55, -0.68, 1.0))      # магнит

cut(armL, Vector((0, 0, 1.0)), Vector((0, 0, -1)), lambda c: abs(c.z - 1.0) < 0.06 and c.y < -0.4)
coup = take(armL, lambda c, f: c.z < 1.0 and c.y < -0.4)
cl, ch = bbox(coup)
hole = mid([v.co for v in coup.verts if -0.56 < v.co.x < -0.42 and -0.83 < v.co.y < -0.665])   # отверстие кольца
CC = Vector((hole.x, hole.y, (cl.z + ch.z) / 2)); TM = Vector((CC.x, CC.y, cl.z))

trL = boxpart(bm, (-0.8, -0.7, -0.01), (-0.2, 0.9, 0.43), 'Z', 'Track_L', docap=False)
trR = boxpart(bm, (0.2, -0.7, -0.01), (0.8, 0.9, 0.43), 'Z', 'Track_R', docap=False)
head = boxpart(bm, (-0.25, -0.35, 1.64), (0.25, 0.35, 2.0), 'z', 'HeadPivot', docap=False)

P = {'body': bm, 'Arm_L': armL, 'Arm_R': armR, 'Coupling': coup, 'Track_L': trL, 'Track_R': trR, 'HeadPivot': head}
strays(P)
for n, b in P.items(): print('PART', n, 'faces', len(b.faces)); cap(b, name=n)
check_open('body', bm); report_open(bm, 'body')
hl, hh = bbox(head); HP = Vector(((hl.x + hh.x) / 2, (hl.y + hh.y) / 2, 1.64))
TC = {k: mid([v.co for v in t.verts]) for k, t in (('L', trL), ('R', trR))}

set_body(body, bm)
node(trL, 'Track_L', [mat], root, TC['L'])
node(trR, 'Track_R', [mat], root, TC['R'])
oL = node(armL, 'Arm_L', [mat], root, SHL)
oc = node(coup, 'Coupling', [mat], oL, CC)
empty('ToolMount', oc, TM)
node(armR, 'Arm_R', [mat], root, SHR)
node(head, 'HeadPivot', [mat], root, HP)
empty('BatterySlot', root, Vector((0.0, 0.62, 0.75)))
print('PIVOTS', {k: [round(c, 3) for c in v] for k, v in (('SHL', SHL), ('SHR', SHR), ('CC', CC), ('TM', TM), ('HP', HP))})
finish(OUT)

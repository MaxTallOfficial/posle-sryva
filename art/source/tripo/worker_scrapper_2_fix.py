"""Сборщик лома, уровень 2 (worker_scrapper_2): узлы Track_L/R, Arm_L → Coupling, Arm_R, HeadPivot;
точки BatterySlot (открытый лоток посреди спины), ToolMount (низ кольца муфты).

Сверх узлов по приёмке («уже на 14 % нужного»): гусеницы выровнены по курсу и раздвинуты на x = ±0.55,
между ними рама с двумя осями. Диск магнита уже отделён от рамы — не трогается.
brun.sh worker_scrapper_2_fix.py
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worker2_kit import *
import bmesh
from mathutils import Matrix

ident = 'worker_scrapper_2'
root, body, bm, mat, src = start(ident)
mats = [mat]
frame_uv = src.at((0.0, 0.545, 0.60))

trL = boxpart(bm, (-0.8, -0.8, -0.01), (-0.2, 0.95, 0.432), 'Z', 'Track_L', docap=False)
trR = boxpart(bm, (0.2, -0.8, -0.01), (0.8, 0.95, 0.432), 'Z', 'Track_R', docap=False)
head = boxpart(bm, (-0.25, -0.35, 1.632), (0.25, 0.35, 2.0), 'z', 'HeadPivot', docap=False)

armL = limb(bm, (-0.46, 0.0, 1.27), (-1, 0, 0), 0.3, (-0.56, -0.68, 0.93), 'Arm_L', 3000)
armR = limb(bm, (0.46, 0.0, 1.27), (1, 0, 0), 0.3, (0.56, -0.68, 0.93), 'Arm_R', 3500)
SHL = ring_center(armL, (-0.46, 0.0, 1.27), (-1, 0, 0)); SHR = ring_center(armR, (0.46, 0.0, 1.27), (1, 0, 0))
cut(armL, V(0, 0, 1.0), V(0, 0, -1), lambda c: abs(c.z - 1.0) < 0.07 and c.y < -0.45)
coup = take(armL, lambda c, f: c.z < 1.0 and c.y < -0.45)

P = {'body': bm, 'Arm_L': armL, 'Arm_R': armR, 'Coupling': coup, 'Track_L': trL, 'Track_R': trR, 'HeadPivot': head}
strays(P)
for n, b in P.items(): print('PART', n, 'faces', len(b.faces)); cap(b, name=n)
check_open('body', bm)


def mid(vs):
    lo = [min(p[i] for p in vs) for i in range(3)]; hi = [max(p[i] for p in vs) for i in range(3)]
    return V((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)


# гусеницы: курс вдоль Y, на ±0.55, на земле
TC = {}
for S, b, x in (('L', trL, -0.55), ('R', trR, 0.55)):
    low = lambda: [v.co for v in b.verts if v.co.z < 0.3]      # по низу: сверху в куске остались лоскуты дна короба
    y0, y1 = min(p.y for p in low()), max(p.y for p in low())
    a_, z_ = mid([p for p in low() if p.y < y0 + 0.2]), mid([p for p in low() if p.y > y1 - 0.2])
    yaw = math.atan2(z_.x - a_.x, z_.y - a_.y)
    bmesh.ops.rotate(b, cent=mid(low()), matrix=Matrix.Rotation(yaw, 3, 'Z'), verts=b.verts)
    C = mid(low())
    bmesh.ops.translate(b, vec=(x - C.x, 0, -min(v.co.z for v in b.verts)), verts=b.verts)
    half = (max(p.x for p in low()) - min(p.x for p in low())) / 2 + 0.004
    for x0, x1 in ((x + half, x + 1.0), (x - 1.0, x - half)):      # лоскуты шире гусеницы срезаются
        c = cutter(b); prism(c, ((x0, -1.3), (x1, -1.3), (x1, 1.3), (x0, 1.3)), -0.2, 1.0, frame_uv)
        boolean_cut(b, mats, c)
    c = cutter(b); prism(c, ((x - 0.4, -0.34), (x + 0.4, -0.34), (x + 0.4, 0.62), (x - 0.4, 0.62)), 0.419, 1.0, frame_uv)
    boolean_cut(b, mats, c)                                        # плоская крышка бывшего дна короба над верхней ветвью
    TC[S] = mid([v.co for v in b.verts])
    print('TRACK', S, 'yaw', round(math.degrees(yaw), 1), 'half', round(half, 3), 'w', round(max(v.co.x for v in b.verts) - min(v.co.x for v in b.verts), 3))
c = cutter(bm); prism(c, ((-1.0, -1.2), (1.0, -1.2), (1.0, 1.2), (-1.0, 1.2)), -0.2, 0.448, frame_uv)
boolean_cut(bm, mats, c)                                          # низ короба: на нём оставались лоскуты верха гусениц
add_box(bm, (-0.24, -0.14, 0.27), (0.24, 0.32, 0.46), frame_uv)   # рама ходовой и две оси к гусеницам
for y in (-0.06, 0.24):
    add_cyl(bm, V(0, y, 0.30), 'x', 0.045, 0.80, frame_uv, 10)
    for x in (-0.26, 0.26): add_cyl(bm, V(x, y, 0.30), 'x', 0.07, 0.035, frame_uv, 10)

cl, ch = bbox(coup)
ring = [v.co for v in coup.verts if v.co.y < cl.y + 0.2]           # само кольцо — передний конец
RC = mid(ring)
CC = V(RC.x, RC.y, (cl.z + ch.z) / 2); TM = V(RC.x, RC.y, cl.z)
hl, hh = bbox(head); HP = V((hl.x + hh.x) / 2, (hl.y + hh.y) / 2, 1.632)

node(trL, 'Track_L', mats, root, TC['L'])
node(trR, 'Track_R', mats, root, TC['R'])
oL = node(armL, 'Arm_L', mats, root, SHL)
oc = node(coup, 'Coupling', mats, oL, CC)
empty('ToolMount', oc, TM)
node(armR, 'Arm_R', mats, root, SHR)
node(head, 'HeadPivot', mats, root, HP)
empty('BatterySlot', root, (0.03, 0.575, 0.76))
print('JOINTS', {k: [round(c, 3) for c in v] for k, v in (('SHL', SHL), ('SHR', SHR), ('CC', CC), ('TM', TM), ('HP', HP))})
done(ident, root, body, bm, mats)

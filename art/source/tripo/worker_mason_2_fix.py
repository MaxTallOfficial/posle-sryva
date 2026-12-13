"""Каменщик, уровень 2 (worker_mason_2): узлы Track_L/R, Arm_L → Coupling, Arm_R → Gripper, HeadPivot;
точки BatterySlot, ToolMount.

Что было не так (приёмка 2026-12-13): сетка цельная, повёрнута на 4,7° и смещена; руки на картинке перепутаны
(резак был справа) — вся модель отражена по X; два лишних короба на боках рамы — срезаны, бока рамы закрыты ровными
синими клёпаными щитами (вырезка с передней стенки самой модели); гнезда батареи не было — ниша с тёмным металлом
и стальной рамкой посередине задней стенки рамы.
brun.sh worker_mason_2_fix.py
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worker2_kit import *
from split_kit import mirror
from worker_kit import mirror_x, mx

ident = 'worker_mason_2'
root, body, bm, mat, src = start(ident)
M = Matrix.Translation((0.02, 0, 0)) @ Matrix.Rotation(0.082, 4, 'Z')
bm.transform(M); body.data.transform(M)
src = UVSource(bm)
blue = front_patch(body, -0.385, 0.385, 0.485, 0.805, 'blue_side')
mats = [mat, dark_mat(), blue]

# боковые короба: всё дальше |x| = 0,425 в поясе z 0,56…0,79 вычитается, бока рамы — щиты
for sx in (-1, 1):
    c = cutter(bm)
    x0, x1 = sorted((sx * 0.424, sx * 0.62))
    prism(c, ((x0, -0.42), (x1, -0.42), (x1, 0.5), (x0, 0.5)), 0.565, 0.778, src.at((sx * 0.43, 0.2, 0.54)))
    boolean_cut(bm, mats, c)

recess(bm, mats, (-0.115, 0.46, 0.60), (0.115, 0.70, 0.74))
for sx in (-1, 1):                                  # щиты — после всех булевых вырезов (сетка снова замкнута)
    x0, x1 = sorted((sx * 0.40, sx * 0.437))
    plate(bm, (x0, -0.255, 0.49), (x1, 0.535, 0.80), '-x' if sx < 0 else '+x', 2)
rim(bm, -0.115, 0.115, 0.60, 0.74, 0.025, 0.535, 0.585, src.at((0.53, 0.05, 1.38)), src.at((0.0, 0.0, 1.74)))

tracks = {}
for nm, x0, x1 in (('a', -0.75, -0.262), ('b', 0.31, 0.75)):
    tracks[nm] = boxpart(bm, (x0, -1.0, -0.01), (x1, 0.9, 0.432), 'xXZ', 'track ' + nm, docap=False)
head = boxpart(bm, (-0.26, -0.33, 1.665), (0.26, 0.3, 1.95), 'z', 'head', docap=False)

# рука «a» (−X, с захватом) и «b» (+X, с насадкой); после отражения b — левая, a — правая
armA = limb(bm, (-0.42, 0.05, 1.38), (-1, 0, 0), 0.19, (-0.40, -0.88, 1.05), 'armA', 3000)
armB = limb(bm, (0.45, 0.05, 1.38), (1, 0, 0), 0.19, (0.52, -0.82, 1.18), 'armB', 3000)
grip = split(armA, (0, -0.74, 0), (0, -1, 0))
coup = split(armB, (0, -0.675, 0), (0, -1, 0))

P = {'body': bm, 'Track_R': tracks['a'], 'Track_L': tracks['b'], 'HeadPivot': head, 'Arm_R': armA, 'Arm_L': armB,
     'Gripper': grip, 'Coupling': coup}
strays(P)
for n, b in P.items(): cap(b, name=n)


def center(b):
    l, h = bbox(b); return (l + h) / 2


J = dict(Track_R=center(tracks['a']), Track_L=center(tracks['b']), Arm_R=V(-0.44, 0.05, 1.38), Arm_L=V(0.47, 0.05, 1.38),
         Gripper=ring_center(grip, (0, -0.74, 0), (0, -1, 0)), Coupling=ring_center(coup, (0, -0.675, 0), (0, -1, 0)),
         HeadPivot=V(center(head).x, center(head).y, 1.665))
cl, ch = bbox(coup)
tool = V(J['Coupling'].x, cl.y, J['Coupling'].z)
for b in P.values(): mirror_x(b)
J = {n: mx(p) for n, p in J.items()}
for n in ('Track_L', 'Track_R', 'HeadPivot'): node(P[n], n, mats, root, J[n])
al = node(armB, 'Arm_L', mats, root, J['Arm_L']); node(coup, 'Coupling', mats, al, J['Coupling'])
ar = node(armA, 'Arm_R', mats, root, J['Arm_R']); node(grip, 'Gripper', mats, ar, J['Gripper'])
empty('ToolMount', bpy.data.objects['Coupling'], mx(tool))
empty('BatterySlot', root, (0, 0.53, 0.67))
print('JOINTS', {n: [round(x, 3) for x in p] for n, p in J.items()}, 'tool', [round(x, 3) for x in mx(tool)])
check_open('body', bm)
done(ident, root, body, bm, mats)

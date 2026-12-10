"""Дровосек, уровень 1 (worker_woodcutter_1): подвижные узлы Wheel_FL/FR/RL/RR, Arm_1 → Arm_2 → Coupling, HeadPivot;
точки BatterySlot, ToolMount.

Что было не так (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- сетка цельная (одна замкнутая оболочка, дыр и просвета нет, частей не пропало), ни колёса, ни рука, ни муфта,
  ни голова не отделены — анимировать нечем.
Что сделано:
- колёса отрезаны от деки вертикальными плоскостями по зазору между колесом и бортом деки; начало — центр колеса;
- рука отрезана у переднего края плечевого блока каркаса (y = 0,005), предплечье — вертикальной плоскостью через
  ось локтя (диск локтя разрезан поперёк — половины вращаются вокруг одной оси), муфта — плоскостью у её фланца;
  начала: плечо — ось в плечевом блоке, локоть — центр диска, муфта — центр её отверстия;
- голова отрезана по тонкой шее над воротником (z = 1,26).
Подвижные узлы: Wheel_* — ось X; Arm_1, Arm_2 — ось X; Coupling — вращает насадку вокруг локальной Y (ось отверстия,
вперёд); HeadPivot — ось Z. Точки: BatterySlot — центр открытого ящика между задними стойками; ToolMount — перёд муфты.
brun.sh finish.py worker_woodcutter_1 → brun.sh worker_woodcutter_1_fix.py IN.glb OUT.glb → brun.sh decimate.py OUT.glb OUT.glb 10000
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, empty, set_body, check_open, cap
from worker_kit import boxpart, bbox, report_open
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'worker_woodcutter_1'); mat = body.data.materials[0]

# ---------------------------------------------------------------- колёса
WH = {'Wheel_RL': ((-0.5, 0.46, -0.01), (-0.303, 0.97, 0.45), 'X'),
      'Wheel_RR': ((0.303, 0.458, -0.01), (0.5, 0.97, 0.45), 'xy'),
      'Wheel_FL': ((-0.45, -0.23, -0.01), (-0.267, 0.075, 0.30), 'X'),
      'Wheel_FR': ((0.208, -0.23, -0.01), (0.40, 0.106, 0.30), 'xY')}
wheels = {}
for nm, (lo, hi, s) in WH.items():
    W = boxpart(bm, lo, hi, s, nm); l, h = bbox(W)
    zc = (l.z + h.z) / 2; mid = [v.co.y for v in W.verts if abs(v.co.z - zc) < 0.02]   # ось — середина шины по y на её высоте
    wheels[nm] = (W, Vector(((l.x + h.x) / 2, (min(mid) + max(mid)) / 2, zc)))
    print('WHEEL', nm, [round(x, 3) for x in l], [round(x, 3) for x in h])

# ---------------------------------------------------------------- рука: муфта, предплечье, плечо
coup = boxpart(bm, (-0.25, -1.05, 0.6), (0.2, -0.79, 1.0), 'Y', 'Coupling')
l, h = bbox(coup); CP = Vector((-0.07, (l.y + h.y) / 2, 0.75)); TM = Vector((-0.07, l.y, 0.75))
arm2 = boxpart(bm, (-0.25, -0.79, 0.6), (0.2, -0.575, 1.2), 'Y', 'Arm_2')
EL = Vector((-0.03, -0.575, 1.026))
arm1 = boxpart(bm, (-0.25, -0.575, 0.85), (0.2, 0.005, 1.2), 'Y', 'Arm_1')
SH = Vector((0.03, 0.11, 1.026))

# ---------------------------------------------------------------- голова
head = boxpart(bm, (-0.3, 0.2, 1.26), (0.3, 0.7, 1.6), 'z', 'HeadPivot')
HP = Vector((0.0, 0.43, 1.26))

cap(bm, name='body'); check_open('body', bm); report_open(bm, 'body')
set_body(body, bm)
for nm, (W, C) in wheels.items(): node(W, nm, [mat], root, C)
o1 = node(arm1, 'Arm_1', [mat], root, SH)
o2 = node(arm2, 'Arm_2', [mat], o1, EL)
oc = node(coup, 'Coupling', [mat], o2, CP)
empty('ToolMount', oc, TM)
node(head, 'HeadPivot', [mat], root, HP)
empty('BatterySlot', root, (0.03, 0.70, 0.80))
finish(OUT)

"""Повар, уровень 1 (worker_cook_1): подвижные узлы Wheel_FL/FR/RL/RR, Arm_1 → Arm_2 → Hand, HeadPivot;
точки BatterySlot, LadleBowl. Модель отражена по X.

Что было не так (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- рука с половником на левом боку (картинка нарисована зеркально, fix_ru: отразить по X);
- сетка цельная (одна замкнутая оболочка, дыр и просвета нет, частей не пропало), ни колёса, ни рука, ни кисть,
  ни голова-кастрюля не отделены — анимировать нечем;
- гнездо батареи — ниша в боку кухонного комбайна (на картинке тоже сбоку), а по записи — посередине спины: не
  переносил, в отчёте как несостыковка; точка BatterySlot — в нише.
Что сделано (координаты в скрипте — до отражения):
- рука отрезана от корпуса плоскостью вдоль диска плеча на передне-боковой фаске (нормаль (−1, −1, 0)), чуть
  снаружи корпуса — диск остаётся на корпусе, накладка плеча уходит с рукой; плечо → предплечье — плоскостью через
  локоть по биссектрисе звеньев; кисть с половником — плоскостью поперёк предплечья у кулака (ручка половника ниже
  кулака — тоже кисть);
- колёса роликов: шина сплавлена со щёчками и перемычкой вилки, срезанная — рваная, при вращении торчат осколки;
  шины вырезаны (вилки остались на раме, дыры закрыты) и построены заново — цилиндр-шина + ступица, ось X, цвет
  шины и боковины взят с исходной текстуры (worker_kit.new_wheel);
- обломки в несколько граней, попавшие при резке не в ту часть, возвращены к соседней части;
- кастрюля-голова отрезана над воротником (z = 1,07);
- всё отражено по X с разворотом граней (нормали наружу), начала узлов — тоже.
Подвижные узлы (после отражения): Wheel_* — ось X; Arm_1 — ось диска плеча (+0,71, −0,71, 0); Arm_2 — ось Y
(ось локтя); Hand — ось X (переворот половника чашей вперёд-вниз); HeadPivot — ось Z.
brun.sh finish.py worker_cook_1 → brun.sh worker_cook_1_fix.py IN.glb OUT.glb → brun.sh decimate.py OUT.glb OUT.glb 10000
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, empty, set_body, check_open, cap, cut, flood, take, on_plane, UVSource
from worker_kit import boxpart, bbox, report_open, mirror_x, mx, strays, new_wheel
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'worker_cook_1'); mat = body.data.materials[0]

# ---------------------------------------------------------------- рука целиком: рез у плеча, заливка от кулака
NS = Vector((-1, -1, 0)).normalized(); PS = Vector((-0.1, -0.115, 0.915)) + NS * 0.03
cut(bm, PS, NS, lambda c: (c - PS).length < 0.15)
pl = on_plane(PS, NS)
ids = flood(bm, (-0.35, -0.32, 0.95), lambda e: pl(e) and (e.verts[0].co - PS).length < 0.15)
print('ARM faces', len(ids), 'of', len(bm.faces)); assert len(ids) < 2000, 'рука не отделилась'
arm = take(bm, lambda c, f: f.index in ids)

# локоть: плоскость по биссектрисе звеньев; кисть: поперёк предплечья у кулака
PE = Vector((-0.228, -0.2, 0.827)); NE = Vector((1, 0, -0.14)).normalized()
cut(arm, PE, NE, lambda c: (c - PE).length < 0.1)
DW = Vector((-0.44, -0.36, 0.82)).normalized(); PW = Vector((-0.208, -0.22, 0.824)) + DW * 0.085
cut(arm, PW, DW, lambda c: (c - PW).length < 0.08 and c.x > -0.30)
hand = take(arm, lambda c, f: (c - PE).dot(NE) < 0 and ((c - PW).dot(DW) > 0 or c.x < -0.295))
fore = take(arm, lambda c, f: (c - PE).dot(NE) < 0)
upper = arm
SH = PS.copy()                                       # начало плеча — на плоскости реза, напротив болта диска
EL = Vector((-0.208, -0.22, 0.824)); WR = PW.copy()
hl, hh = bbox(hand); BOWL = Vector(((hl.x + hh.x) / 2, (hl.y + hh.y) / 2, hh.z))   # верх чаши половника

# ---------------------------------------------------------------- колёса роликов (между щёчками вилки)
WH = {'Wheel_FL': (-0.305, -0.212, -0.40, -0.12), 'Wheel_RL': (-0.315, -0.221, 0.26, 0.52),
      'Wheel_FR': (0.271, 0.359, -0.40, -0.12), 'Wheel_RR': (0.299, 0.400, 0.26, 0.52)}
wheels = {}
for nm, (x0, x1, y0, y1) in WH.items():
    wheels[nm] = boxpart(bm, (x0, y0, -0.01), (x1, y1, 0.168), 'xXZ', nm, docap=False)

# ---------------------------------------------------------------- голова-кастрюля
head = boxpart(bm, (-0.6, -0.6, 1.07), (0.6, 0.6, 1.7), 'z', 'HeadPivot', docap=False)

# обломки в 1–10 граней, попавшие не в ту часть, — к соседней части; затем заплаты
P = {'body': bm, 'Hand': hand, 'Arm_2': fore, 'Arm_1': upper, 'HeadPivot': head}
strays(P)
for n, b in P.items(): print('PART', n, 'faces', len(b.faces)); cap(b, name=n)
l, h = bbox(head); HP = Vector(((l.x + h.x) / 2, (l.y + h.y) / 2, 1.07))
WC = {}
for nm in list(wheels): wheels[nm], WC[nm] = new_wheel(wheels[nm])
check_open('body', bm); report_open(bm, 'body')

# ---------------------------------------------------------------- отражение по X
for b in [bm, hand, fore, upper, head] + list(wheels.values()): mirror_x(b)
set_body(body, bm)
for nm, W in wheels.items():
    C = WC[nm]; side = {'L': 'R', 'R': 'L'}[nm[-1]]              # колесо слева до отражения — справа после
    node(W, nm[:-1] + side, [mat], root, mx(C))
o1 = node(upper, 'Arm_1', [mat], root, mx(SH))
o2 = node(fore, 'Arm_2', [mat], o1, mx(EL))
o3 = node(hand, 'Hand', [mat], o2, mx(WR))
empty('LadleBowl', o3, mx(BOWL))
node(head, 'HeadPivot', [mat], root, mx(HP))
empty('BatterySlot', root, mx(Vector((0.25, 0.23, 0.77))))   # ниша на боку (до отражения +X), см. «Что было не так»
finish(OUT)

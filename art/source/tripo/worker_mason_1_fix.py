"""Каменщик, уровень 1 (worker_mason_1): подвижные узлы Track_L, Track_R, Arm_L → Coupling, Arm_R → Gripper, HeadPivot;
точки BatterySlot, ToolMount. Модель отражена по X.

Что было не так (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- руки перепутаны (fix_ru): захват на левой руке, пустая муфта на правой — нужно отразить;
- сетка — одна замкнутая оболочка (дыр, просвета, пропавших частей нет), ничего не отделено;
- гнездо батареи — открытая коробка на правом боку рамы (после отражения — на левом), а по записи посередине
  спины рамы: не переносил, в отчёте как несостыковка; точка BatterySlot — в коробке;
- габариты 1,27 × 1,92 × 1,9 против записи 1,5 × 1,6 × 1,9: корпус уже, руки длиннее вперёд — по картинке, не тянул.
Что сделано (координаты в скрипте — до отражения):
- гусеницы отрезаны плоскостью z = 0,40 по верху траков (стойки рамы и провода остаются на раме);
- руки отрезаны плоскостью x = ±(0,42…0,44) снаружи ступицы плеча (ступица — на корпусе, рука крутится на ней), провод
  от рамы к руке — на корпусе; муфта отрезана поперёк руки за последним хомутом (y = −0,775), захват — у ладони (y = −0,63);
- голова отрезана по кромке горловины бочки (z = 1,69), низ головы остаётся в горловине;
- обломки в несколько граней — к соседней части; всё отражено по X с разворотом граней, начала узлов — тоже.
Подвижные узлы (после отражения): Track_* — без поворота (траки — прокруткой/покачиванием), Arm_L/Arm_R — ось X
(ось плеча), Coupling — ось Y (вдоль руки, крутит насадку), Gripper — ось Y (поворот кисти), HeadPivot — ось Z.
brun.sh finish.py worker_mason_1 → brun.sh worker_mason_1_fix.py IN.glb OUT.glb → brun.sh decimate.py OUT.glb OUT.glb 10000
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, empty, set_body, check_open, cap, cut, flood, take, on_plane
from worker_kit import boxpart, bbox, report_open, mirror_x, mx, strays
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'worker_mason_1'); mat = body.data.materials[0]


def arm_cut(bm, x, sgn, seed, R=0.6):
    """рука снаружи плоскости x (sgn — сторона); начало плеча — середина сечения ступицы на плоскости"""
    P = Vector((x, 0, 1.3)); N = Vector((sgn, 0, 0))
    cut(bm, P, N, lambda c: (c - P).length < R)
    pl = on_plane(P, N)
    ids = flood(bm, seed, lambda e: pl(e) and (e.verts[0].co - P).length < R)
    print('ARM', x, 'faces', len(ids)); assert len(ids) < 1500, 'рука не отделилась'
    A = take(bm, lambda c, f: f.index in ids)
    V = [v.co for v in A.verts if abs(v.co.x - x) < 1e-4 and v.co.z > 1.25 and abs(v.co.y) < 0.2]
    lo, hi = [min(p[i] for p in V) for i in range(3)], [max(p[i] for p in V) for i in range(3)]
    return A, Vector((x, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))


def tip_cut(A, y, xside):
    """конец руки впереди плоскости y → (часть, середина сечения)"""
    P = Vector((0, y, 0)); N = Vector((0, -1, 0))
    cut(A, P, N, lambda c: abs(c.y - y) < 0.06)
    V = [v.co for v in A.verts if abs(v.co.y - y) < 1e-4]
    T = take(A, lambda c, f: c.y < y)
    lo, hi = [min(p[i] for p in V) for i in range(3)], [max(p[i] for p in V) for i in range(3)]
    return T, Vector(((lo[0] + hi[0]) / 2, y, (lo[2] + hi[2]) / 2))


# руки: до отражения +X — муфта (станет левой), −X — захват (станет правой)
armC, SHC = arm_cut(bm, 0.42, 1, (0.42, -0.85, 1.18))
armG, SHG = arm_cut(bm, -0.44, -1, (-0.42, -0.68, 1.1))
coup, CC = tip_cut(armC, -0.775, 1)
grip, GC = tip_cut(armG, -0.63, -1)
cl, ch = bbox(coup); TM = Vector((CC.x, cl.y, CC.z))      # торец муфты

# гусеницы
trL = boxpart(bm, (-0.7, -0.8, -0.01), (-0.285, 1.0, 0.40), 'Z', 'Track(-x)', docap=False)
trR = boxpart(bm, (0.27, -0.8, -0.01), (0.7, 1.0, 0.40), 'Z', 'Track(+x)', docap=False)

# голова
head = boxpart(bm, (-0.3, -0.35, 1.69), (0.3, 0.4, 2.0), 'z', 'HeadPivot', docap=False)

P = {'body': bm, 'armC': armC, 'armG': armG, 'Coupling': coup, 'Gripper': grip, 'trL': trL, 'trR': trR, 'HeadPivot': head}
strays(P)
for n, b in P.items(): print('PART', n, 'faces', len(b.faces)); cap(b, name=n)
check_open('body', bm); report_open(bm, 'body')
hl, hh = bbox(head); HP = Vector(((hl.x + hh.x) / 2, (hl.y + hh.y) / 2, 1.69))
TC = {}
for k, t in (('trL', trL), ('trR', trR)):
    l, h = bbox(t); TC[k] = Vector(((l.x + h.x) / 2, (l.y + h.y) / 2, (l.z + h.z) / 2))

for b in P.values(): mirror_x(b)
set_body(body, bm)
node(trL, 'Track_R', [mat], root, mx(TC['trL']))            # −X до отражения → правая
node(trR, 'Track_L', [mat], root, mx(TC['trR']))
oL = node(armC, 'Arm_L', [mat], root, mx(SHC))
oc = node(coup, 'Coupling', [mat], oL, mx(CC))
empty('ToolMount', oc, mx(TM))
oR = node(armG, 'Arm_R', [mat], root, mx(SHG))
node(grip, 'Gripper', [mat], oR, mx(GC))
node(head, 'HeadPivot', [mat], root, mx(HP))
empty('BatterySlot', root, mx(Vector((0.405, 0.36, 0.60))))  # коробка на боку рамы, см. «Что было не так»
print('PIVOTS SHC', [round(v, 3) for v in mx(SHC)], 'SHG', [round(v, 3) for v in mx(SHG)], 'CC', [round(v, 3) for v in mx(CC)],
      'GC', [round(v, 3) for v in mx(GC)], 'TM', [round(v, 3) for v in mx(TM)])
finish(OUT)

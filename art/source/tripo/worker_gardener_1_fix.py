"""Садовник, уровень 1 (worker_gardener_1): подвижные узлы Leg_FL/FR/RL/RR, Arm_L → Coupling, Arm_R → Can, HeadPivot;
точки BatterySlot, ToolMount, CanSpout. Модель отражена по X.

Что было не так (2026-12-11, после Tripo и finish.py с rot 0; правое = +X, справа от зрителя, смотрящего на перёд;
перёд = −Y):
- руки перепутаны (fix_ru): лейка в левой руке, пустая муфта в правой — нужно отразить;
- сетка — одна замкнутая оболочка (дыр, просвета, пропавших частей нет), ничего не отделено; шар локтя руки с лейкой
  прирос к борту тачки;
- гнездо батареи — открытая рамка на левом боку у заднего угла (после отражения — на правом), а по записи посередине
  спины рамы: не переносил, в отчёте как несостыковка; точка BatterySlot — в рамке;
- муфта — горизонтальное кольцо под концом руки (насадка вниз, к грядке), ось Z;
- ходули стоят не по прямоугольнику (пары сдвинуты по Y на 0,1 м) — как сделал Tripo, не трогал;
- габариты 1,13 × 1,91 × 1,9 против записи 1,3 × 1,6 × 1,9: руки вытянуты вперёд дальше — по картинке, не тянул.
Что сделано (координаты в скрипте — до отражения):
- ходули отрезаны плоскостью z = 0,93 под шаровыми шарнирами (шары на раме), начало — в центре шара (z = 1,05);
- руки отрезаны плоскостью x = ±(0,345…0,36) снаружи ступицы плеча (ступица на тачке); локоть руки с лейкой
  отрезан от борта плоскостью x = −0,345;
- лейка с кистью отрезана поперёк предплечья (y = −0,5), муфта-кольцо — у заднего края кольца (y = −0,45);
- голова со стойкой — плоскостью z = 1,6;
- обломки в несколько граней — к соседней части; всё отражено по X с разворотом граней, начала узлов — тоже.
Подвижные узлы (после отражения): Leg_* — оси X и Y (шар), Arm_L/Arm_R — ось X (ось плеча), Coupling — ось Z
(кольцо крутит насадку вниз), Can — ось X (наклон лейки носиком вниз), HeadPivot — ось Z.
brun.sh finish.py worker_gardener_1 → brun.sh worker_gardener_1_fix.py IN.glb OUT.glb → brun.sh decimate.py OUT.glb OUT.glb 10000
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, empty, set_body, check_open, cap, cut, flood, take, on_plane
from worker_kit import boxpart, bbox, report_open, mirror_x, mx, strays
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'worker_gardener_1'); mat = body.data.materials[0]


def mid(V):
    lo, hi = [min(p[i] for p in V) for i in range(3)], [max(p[i] for p in V) for i in range(3)]
    return Vector([(lo[i] + hi[i]) / 2 for i in range(3)])


def arm_cut(bm, x, sgn, seed, extra=(), R=0.6):
    """рука снаружи плоскости x; extra — доп. разрезы (P, n, R) там, где рука приросла; начало плеча — середина ступицы"""
    P = Vector((x, 0.15, 1.32)); N = Vector((sgn, 0, 0))
    planes = [(P, N, R)] + [(Vector(p), Vector(n).normalized(), r) for p, n, r in extra]
    bars = []
    for Q, M, r in planes:
        cut(bm, Q, M, lambda c, Q=Q, r=r: (c - Q).length < r)
        pl = on_plane(Q, M); bars.append(lambda e, pl=pl, Q=Q, r=r: pl(e) and (e.verts[0].co - Q).length < r)
    ids = flood(bm, seed, lambda e: any(b(e) for b in bars))
    print('ARM', x, 'faces', len(ids)); assert len(ids) < 2600, 'рука не отделилась'
    A = take(bm, lambda c, f: f.index in ids)
    return A, mid([v.co for v in A.verts if abs(v.co.x - x) < 1e-4 and 0.0 < v.co.y < 0.35 and 1.15 < v.co.z < 1.5])


# руки: до отражения −X — лейка (станет правой), +X — муфта (станет левой)
armK, SHK = arm_cut(bm, -0.36, -1, (-0.37, -0.62, 1.15), extra=[((-0.345, -0.14, 1.48), (-1, 0, 0), 0.1)])
armC, SHC = arm_cut(bm, 0.345, 1, (0.45, -0.62, 1.07))

# лейка с кистью: поперёк предплечья, плюс всё, что ниже предплечья впереди
cut(armK, Vector((0, -0.5, 0)), Vector((0, -1, 0)), lambda c: abs(c.y + 0.5) < 0.06 and c.z > 1.38)
WR = mid([v.co for v in armK.verts if abs(v.co.y + 0.5) < 1e-4 and v.co.z > 1.38])
can = take(armK, lambda c, f: c.y < -0.5 or (c.z < 1.38 and c.y < -0.35))
sp = min(v.co.y for v in can.verts); SPOUT = mid([v.co for v in can.verts if v.co.y < sp + 0.02])

# муфта-кольцо
cut(armC, Vector((0, -0.45, 0)), Vector((0, -1, 0)), lambda c: abs(c.y + 0.45) < 0.06 and c.z < 1.16)
coup = take(armC, lambda c, f: c.y < -0.45 and c.z < 1.16)
cl, ch = bbox(coup); CC = Vector(((cl.x + ch.x) / 2, (cl.y + ch.y) / 2, (cl.z + ch.z) / 2)); TM = Vector((CC.x, CC.y, cl.z))

# ходули (до отражения): (x0, x1, y0, y1)
LEGS = {'-x-y': (-0.54, -0.22, -0.42, -0.05), '-x+y': (-0.66, -0.30, 0.52, 0.96),
        '+x-y': (0.24, 0.62, -0.28, 0.12), '+x+y': (0.10, 0.48, 0.64, 0.96)}
legs = {}
for k, (x0, x1, y0, y1) in LEGS.items():
    legs[k] = boxpart(bm, (x0, y0, -0.01), (x1, y1, 0.93), 'Z', 'Leg' + k, docap=False)

head = boxpart(bm, (-0.25, -0.5, 1.6), (0.25, 0.0, 2.0), 'z', 'HeadPivot', docap=False)

P = {'body': bm, 'armK': armK, 'armC': armC, 'Can': can, 'Coupling': coup, 'HeadPivot': head, **legs}
strays(P)
for n, b in P.items(): print('PART', n, 'faces', len(b.faces)); cap(b, name=n)
check_open('body', bm); report_open(bm, 'body')
hl, hh = bbox(head); HP = Vector(((hl.x + hh.x) / 2, (hl.y + hh.y) / 2, 1.6))
HIP = {}
for k, L in legs.items():
    V = [v.co for v in L.verts if v.co.z > 0.88]; HIP[k] = mid(V); HIP[k].z = 1.05

for b in P.values(): mirror_x(b)
set_body(body, bm)
NAME = {'-x-y': 'Leg_FR', '-x+y': 'Leg_RR', '+x-y': 'Leg_FL', '+x+y': 'Leg_RL'}   # −X до отражения → правая
for k, L in legs.items(): node(L, NAME[k], [mat], root, mx(HIP[k]))
oL = node(armC, 'Arm_L', [mat], root, mx(SHC))
oc = node(coup, 'Coupling', [mat], oL, mx(CC))
empty('ToolMount', oc, mx(TM))
oR = node(armK, 'Arm_R', [mat], root, mx(SHK))
ok = node(can, 'Can', [mat], oR, mx(WR))
empty('CanSpout', ok, mx(SPOUT))
node(head, 'HeadPivot', [mat], root, mx(HP))
empty('BatterySlot', root, mx(Vector((-0.41, 0.65, 1.19))))   # рамка на боку у заднего угла, см. «Что было не так»
print('PIVOTS', {k: [round(c, 3) for c in mx(v)] for k, v in (('SHK', SHK), ('SHC', SHC), ('WR', WR), ('CC', CC), ('TM', TM), ('SPOUT', SPOUT), ('HP', HP))})
finish(OUT)

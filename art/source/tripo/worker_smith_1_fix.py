"""Кузнец, уровень 1 (worker_smith_1): подвижные узлы Leg_L/R → Knee_L/R, Arm_L → Elbow_L (молот),
Arm_R → Elbow_R → Tongs (губка клещей), HeadPivot; точка BatterySlot. Модель ОТРАЖЕНА по X.

Что было не так (2026-12-11, после Tripo и finish.py; перёд = −Y):
- руки нарисованы зеркально (молот справа от зрителя, клещи слева) — по записи молот в ЛЕВОЙ руке, клещи в ПРАВОЙ:
  вся модель отражена по X (нормали наружу, текстура та же; фартук и дверца печи симметричны, проверено);
- сетка цельная (одна замкнутая оболочка; дыр и просвета нет), ноги, руки, голова срослись с печью — разрезаны;
- клещи одним куском — подвижная губка (половина от заклёпки вверх) вынесена в узел Tongs;
- гнезда батареи нет: построено открытое стальное гнездо посередине задней стенки печи на 1,0 м (открыто назад);
- размеры: 1,75 × 0,94 против 1,8 × 1,2 записи (руки ближе к печи) — не тянул, в отчёте.
Подвижные узлы (после отражения): Leg_* — бедро, ось X; Knee_* — колено, ось X; Arm_* — плечо, ось X;
Elbow_* — локоть, ось X; Tongs — заклёпка клещей, ось X узла (узел повёрнут по оси заклёпки); HeadPivot — ось Z.
brun.sh finish.py worker_smith_1 → brun.sh worker_smith_1_fix.py IN.glb OUT.glb → brun.sh decimate.py OUT.glb OUT.glb 10000
"""
import bpy, bmesh, sys, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, empty, set_body, check_open, cap, cut, flood, take, on_plane, UVSource
from worker_kit import boxpart, bbox, report_open, mirror_x, mx, strays, slot_box, merge_into

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'worker_smith_1'); mat = body.data.materials[0]
src = UVSource(bm)


def ring_center(b, co, no, r=9.0):
    co, no = Vector(co), Vector(no).normalized()
    V = [v.co for v in b.verts if abs((v.co - co).dot(no)) < 2e-5 and (v.co - co).length < r]
    return sum(V, Vector()) / len(V)


def arm_split(b, sh_co, seed, el_co, el_no, hand_seed, name):
    """рука: горизонтальный рез у плеча → заливка от инструмента; локоть: рез плоскостью → заливка от кисти"""
    sh_co = Vector(sh_co); Z = Vector((0, 0, 1))
    cut(b, sh_co, Z, lambda c: (c - sh_co).length < 0.13)
    pl = on_plane(sh_co, Z)
    ids = flood(b, seed, lambda e: pl(e) and (e.verts[0].co - sh_co).length < 0.13)
    print('ARM', name, 'faces', len(ids), 'of', len(b.faces)); assert len(ids) < 5000, 'рука не отделилась'
    arm = take(b, lambda c, f: f.index in ids)
    SH = ring_center(arm, sh_co, Z, 0.13)
    el_co, el_no = Vector(el_co), Vector(el_no).normalized()
    cut(arm, el_co, el_no, lambda c: (c - el_co).length < 0.16)
    pe = on_plane(el_co, el_no)
    ids = flood(arm, hand_seed, lambda e: pe(e) and (e.verts[0].co - el_co).length < 0.16)
    print('FORE', name, 'faces', len(ids), 'of', len(arm.faces)); assert len(ids) < len(arm.faces) - 50, 'локоть не разрезан'
    fore = take(arm, lambda c, f: f.index in ids)
    EL = ring_center(fore, el_co, el_no, 0.16)
    return arm, fore, SH, EL


# ---------------------------------------------------------------- руки (до отражения: клещи на −X, молот на +X)
up_t, fore_t, SH_t, EL_t = arm_split(bm, (-0.55, 0.07, 1.42), (-0.7, -0.35, 1.8),
                                     (-0.665, -0.03, 1.02), (0.40, 1.04, 0.33), (-0.7, -0.33, 1.27), 'tongs')
up_h, fore_h, SH_h, EL_h = arm_split(bm, (0.40, 0.07, 1.35), (0.65, -0.25, 1.8),
                                     (0.5, 0.02, 1.0), (-0.58, 0.72, 0.2), (0.6, -0.27, 1.27), 'hammer')

# губка клещей: от заклёпки вверх, по одну сторону плоскости раствора
TP = Vector((-0.70, -0.33, 1.585)); TN = Vector((0.68, 0.74, 0)).normalized(); TA = Vector((0.74, -0.68, 0)).normalized()
reg = lambda c: c.x < -0.6 and c.y < -0.2 and c.z > 1.56
cut(fore_t, TP, TN, reg); cut(fore_t, (0, 0, 1.61), (0, 0, 1), reg)
tongs = take(fore_t, lambda c, f: reg(c) and c.z > 1.61 and (c - TP).dot(TN) < 0)
print('TONGS faces', len(tongs.faces))

# ---------------------------------------------------------------- ноги: рез у бедра (0,58) и у колена (0,38)
legs = {}
for S, (x0, x1) in (('A', (-0.62, -0.2)), ('B', (-0.05, 0.42))):
    leg = boxpart(bm, (x0, -0.25, -0.01), (x1, 0.3, 0.58), 'Z', 'Leg' + S, docap=False,
                  keep=lambda c: not (c.z > 0.49 and c.y < -0.13))
    HIP = ring_center(leg, (0, 0, 0.58), (0, 0, 1))
    cut(leg, (0, 0, 0.38), (0, 0, 1))
    KN = ring_center(leg, (0, 0, 0.38), (0, 0, 1))
    shin = take(leg, lambda c, f: c.z < 0.38)
    legs[S] = (leg, shin, HIP, KN)

# ---------------------------------------------------------------- голова
head = boxpart(bm, (-0.4, -0.4, 1.56), (0.3, 0.4, 2.1), 'z', 'HeadPivot', docap=False)

P = {'body': bm, 'HeadPivot': head, 'up_t': up_t, 'fore_t': fore_t, 'Tongs': tongs, 'up_h': up_h, 'fore_h': fore_h}
for S, (th, sh, _, _) in legs.items(): P['thigh' + S] = th; P['shin' + S] = sh
strays(P)
for n, b in P.items(): cap(b, name=n)
l, h = bbox(head); HP = Vector(((l.x + h.x) / 2, (l.y + h.y) / 2, 1.56))

# ---------------------------------------------------------------- гнездо батареи: середина задней стенки печи, 1,0 м
tree = BVHTree.FromBMesh(bm)
CX = (l.x + h.x) / 2
ys = []
for dx in (-0.12, 0.0, 0.12):
    for z in (0.9, 1.1):
        hit = tree.ray_cast(Vector((CX + dx, 1.5, z)), Vector((0, -1, 0)))
        ys.append(hit[0].y)
print('BACK y', [round(y, 3) for y in ys])
uv_out, uv_in = src.at((CX, max(ys), 1.0)), src.at((CX, max(ys), 0.5))
SLO, SHI = Vector((CX - 0.12, min(ys) - 0.01, 0.9)), Vector((CX + 0.12, max(ys) + 0.11, 1.1))
merge_into(bm, slot_box(bm, SLO, SHI, 0.012, '+y', uv_out, uv_in))
check_open('body', bm); report_open(bm, 'body')

# ---------------------------------------------------------------- отражение по X: клещи → справа (Arm_R), молот → слева (Arm_L)
for b in P.values(): mirror_x(b)
set_body(body, bm)
for S, (th, sh, HIP, KN) in legs.items():
    side = 'R' if HIP.x < 0 else 'L'                           # нога на −X до отражения — справа после
    o = node(th, f'Leg_{side}', [mat], root, mx(HIP)); node(sh, f'Knee_{side}', [mat], o, mx(KN))
oa = node(up_h, 'Arm_L', [mat], root, mx(SH_h)); node(fore_h, 'Elbow_L', [mat], oa, mx(EL_h))
ob = node(up_t, 'Arm_R', [mat], root, mx(SH_t)); oe = node(fore_t, 'Elbow_R', [mat], ob, mx(EL_t))
ot = node(tongs, 'Tongs', [mat], oe, mx(TP))
from mathutils import Matrix                                     # локальная ось X узла Tongs = ось заклёпки
ax = mx(TA).normalized(); up = Vector((0, 0, 1)); yv = up.cross(ax).normalized(); zv = ax.cross(yv)
RM = Matrix((ax, yv, zv)).transposed().to_4x4()
ot.data.transform(RM.inverted()); ot.rotation_mode = 'XYZ'; ot.rotation_euler = RM.to_euler()
print('TONGS_AXIS', [round(x, 3) for x in ax])
node(head, 'HeadPivot', [mat], root, mx(HP))
empty('BatterySlot', root, mx(Vector((CX, SHI.y, 1.0))))
for k, v in (('SH_h', SH_h), ('EL_h', EL_h), ('SH_t', SH_t), ('EL_t', EL_t)): print('JOINT', k, [round(x, 3) for x in mx(v)])
from fix_kit import finish
finish(OUT)

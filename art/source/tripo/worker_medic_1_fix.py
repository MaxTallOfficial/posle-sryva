"""Медик, уровень 1 (worker_medic_1): подвижные узлы Wheel_FL/FR/RL/RR, Arm_L → Elbow_L → Gripper_L (и _R), Door,
HeadPivot; точка BatterySlot. Без отражения: петли дверцы слева, как в записи.

Что было не так (2026-12-11, после Tripo и finish.py; перёд = −Y):
- сетка цельная (одна замкнутая оболочка, дыр и просвета нет), колёса, руки, голова и дверца срослись с корпусом;
- шины срослись с вилками роликов — колёса построены заново (шина + ступица, ось X), щёчки вилок с болтом остались;
- дверца — только выпуклая рамка на передней стенке, стекла нет (тёмная ниша): рамка с петлями и ручкой
  скопирована в узел Door, на корпусе рамка прижата к стенке; в дверцу добавлено полупрозрачное стекло (MedicGlass);
- гнезда батареи нет: построено открытое стальное гнездо на задней трубе рамы, посередине (открыто вверх,
  батарею вставляют сзади-сверху); точка BatterySlot — в его горловине;
- размеры: 1,18 × 0,98 против 1,3 × 0,9 записи (руки ближе к корпусу, рама глубже) — не тянул, в отчёте.
Подвижные узлы: Wheel_* — ось X; Arm_* — плечо (ось X узла); Elbow_* — ось X; Gripper_* — пальцы (ось Z узла,
поворот кисти); Door — петли, вертикальная ось Z у левой кромки; HeadPivot — ось Z.
brun.sh finish.py worker_medic_1 → brun.sh worker_medic_1_fix.py IN.glb OUT.glb → brun.sh decimate.py OUT.glb OUT.glb 10000
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, empty, set_body, check_open, cap, cut, flood, take, on_plane, UVSource
from worker_kit import boxpart, bbox, report_open, strays, new_wheel, slot_box, glass_mat, merge_into, empty_like

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'worker_medic_1'); mat = body.data.materials[0]
src = UVSource(bm)


def ring_center(b, co, no):
    """центр вершин на плоскости реза"""
    co, no = Vector(co), Vector(no).normalized()
    V = [v.co for v in b.verts if abs((v.co - co).dot(no)) < 2e-5]
    return sum(V, Vector()) / len(V)


# ---------------------------------------------------------------- руки: рез у плеча (x = ±0,415), заливка от захвата
arms = {}
for S, sx in (('L', -1), ('R', 1)):
    PS = Vector((sx * 0.415, -0.12, 1.32)); NS = Vector((sx, 0, 0))
    near = lambda c, PS=PS: (c - PS).length < 0.17
    cut(bm, PS, NS, near)
    pl = on_plane(PS, NS)
    ids = flood(bm, (sx * 0.5, -0.33, 0.7), lambda e, pl=pl, PS=PS: pl(e) and (e.verts[0].co - PS).length < 0.17)
    print('ARM', S, 'faces', len(ids), 'of', len(bm.faces)); assert len(ids) < 4000, 'рука не отделилась'
    arm = take(bm, lambda c, f: f.index in ids)
    SH = ring_center(arm, PS, NS)
    l, h = bbox(arm); print('ARMBOX', S, [round(x, 3) for x in l], [round(x, 3) for x in h])
    ZE, ZG = 0.985, 0.82                                           # локоть, запястье
    cut(arm, (0, 0, ZE), (0, 0, 1)); cut(arm, (0, 0, ZG), (0, 0, 1))
    EL = ring_center(arm, (0, 0, ZE), (0, 0, 1)); WR = ring_center(arm, (0, 0, ZG), (0, 0, 1))
    grip = take(arm, lambda c, f: c.z < ZG)
    fore = take(arm, lambda c, f: c.z < ZE)
    arms[S] = dict(upper=arm, fore=fore, grip=grip, SH=SH, EL=EL, WR=WR)

# ---------------------------------------------------------------- колёса: шина между щёчкой вилки и ступицей
WH = {'Wheel_FL': (-0.49, -0.385, -0.50, -0.26), 'Wheel_RL': (-0.495, -0.39, 0.25, 0.50),
      'Wheel_FR': (0.33, 0.433, -0.50, -0.25), 'Wheel_RR': (0.39, 0.497, 0.25, 0.50)}
wheels = {}
for nm, (x0, x1, y0, y1) in WH.items():
    wheels[nm] = boxpart(bm, (x0, y0, -0.01), (x1, y1, 0.2), 'xXZ', nm, docap=False)

# ---------------------------------------------------------------- голова
head = boxpart(bm, (-0.26, -0.32, 1.55), (0.26, 0.32, 2.0), 'z', 'HeadPivot', docap=False)

P = {'body': bm, 'HeadPivot': head}
for S, A in arms.items(): P.update({f'Arm_{S}': A['upper'], f'Elbow_{S}': A['fore'], f'Gripper_{S}': A['grip']})
strays(P)
for n, b in P.items(): cap(b, name=n)
l, h = bbox(head); HP = Vector(((l.x + h.x) / 2, (l.y + h.y) / 2, 1.55))
WC = {}
for nm in list(wheels): wheels[nm], WC[nm] = new_wheel(wheels[nm])

# ---------------------------------------------------------------- дверца: рамка со стеклом, петли, ручка
# лицо шкафа на y ≈ −0,27…−0,29, за проёмом — пустой шкаф (задняя стенка y ≈ 0). Рамка дверцы (лицо + 2,5 см стенок
# проёма), петли и ручка копируются в Door; на корпусе эти вершины утоплены до y = −0,245 — проём под дверцу.
DX0, DX1, DZ0, DZ1, YD = -0.315, 0.295, 0.905, 1.495, -0.255
HINGE = lambda c: -0.385 < c.x <= DX0 and c.y < -0.288 and (0.94 < c.z < 1.08 or 1.31 < c.z < 1.45)
indoor = lambda c: (DX0 < c.x < DX1 and DZ0 < c.z < DZ1 and c.y < YD) or HINGE(c)
bm.faces.index_update(); ids = {f.index for f in bm.faces if indoor(f.calc_center_median())}
door = bm.copy(); door.faces.index_update()
bmesh.ops.delete(door, geom=[f for f in door.faces if f.index not in ids], context='FACES')
bmesh.ops.delete(door, geom=[v for v in door.verts if not v.link_faces], context='VERTS')
bmesh.ops.translate(door, vec=(0, -0.002, 0), verts=door.verts)
for v in bm.verts:
    if DX0 - 0.002 < v.co.x < DX1 + 0.002 and DZ0 - 0.002 < v.co.z < DZ1 + 0.002 and v.co.y < YD: v.co.y = YD + 0.01
    elif HINGE(v.co): v.co.y = -0.282
dl, dh = bbox(door); print('DOOR', len(door.faces), [round(x, 3) for x in dl], [round(x, 3) for x in dh])
gb = empty_like(door)                                            # стекло в проёме рамки, в глубине лица
q = [gb.verts.new(p) for p in ((-0.27, -0.268, 0.965), (0.262, -0.268, 0.965), (0.262, -0.268, 1.445), (-0.27, -0.268, 1.445))]
gf = gb.faces.new(q); gf.material_index = 1
merge_into(door, gb)
HX, HY = -0.345, -0.30                                           # ось петель

# ---------------------------------------------------------------- гнездо батареи на задней трубе рамы
uv_out, uv_in = src.at((0.0, 0.44, 0.33)), src.at((0.0, 0.44, 0.22))
SLO, SHI = Vector((-0.12, 0.31, 0.36)), Vector((0.12, 0.45, 0.52))
slot = slot_box(bm, SLO, SHI, 0.012, '+z', uv_out, uv_in)
uvl = slot.loops.layers.uv.active
merge_into(bm, slot)
check_open('body', bm); report_open(bm, 'body')

# ---------------------------------------------------------------- узлы
set_body(body, bm)
for nm, W in wheels.items(): node(W, nm, [mat], root, WC[nm])
for S, A in arms.items():
    o1 = node(A['upper'], f'Arm_{S}', [mat], root, A['SH'])
    o2 = node(A['fore'], f'Elbow_{S}', [mat], o1, A['EL'])
    node(A['grip'], f'Gripper_{S}', [mat], o2, A['WR'])
    print('JOINTS', S, [[round(x, 3) for x in A[k]] for k in ('SH', 'EL', 'WR')])
node(head, 'HeadPivot', [mat], root, HP)
node(door, 'Door', [mat, glass_mat('MedicGlass')], root, (HX, HY, (DZ0 + DZ1) / 2))
empty('BatterySlot', root, ((SLO.x + SHI.x) / 2, (SLO.y + SHI.y) / 2, SHI.z))
from fix_kit import finish
finish(OUT)

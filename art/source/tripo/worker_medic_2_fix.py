"""Медик, уровень 2 (worker_medic_2): узлы Wheel_FL/FR/RL/RR, Arm_L → Elbow_L → Gripper_L (и _R), Door, HeadPivot;
точка BatterySlot.

Что было не так (приёмка 2026-12-13): сетка цельная, колёса срослись с вилками; гнездо батареи стояло справа —
перенесено на середину спины (на прежнем месте стенка заделана); стекло дверцы было мятой геометрией — окно
вырезано начисто, внутри две полки, дверца отдельным узлом на левых петлях с ровным стеклом (MedicGlass).
brun.sh worker_medic_2_fix.py
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worker2_kit import *
import bmesh

ident = 'worker_medic_2'
root, body, bm, mat, src = start(ident)
glass = glass_mat('MedicGlass', (0.74, 0.85, 0.87, 0.3))
mats = [mat, dark_mat(), glass]
cream = src.at((0.0, -0.31, 1.50)); inner = src.at((0.33, 0.0, 1.0)); steel = src.at((-0.41, -0.12, 1.32)); rubber = src.at((-0.40, -0.385, 0.006))

# ---------------------------------------------------------------- дверца: передний слой рамки с петлями и ручкой
def door_face(c):
    ring = -0.283 < c.x < 0.283 and 0.81 < c.z < 1.45 and c.y < -0.285 and not (abs(c.x) < 0.212 and 0.875 < c.z < 1.385)
    hinge = -0.34 < c.x <= -0.283 and c.y < -0.303 and 0.84 < c.z < 1.42
    handle = 0.17 < c.x < 0.30 and c.y < -0.318 and 0.98 < c.z < 1.30
    return ring or hinge or handle


bm.faces.index_update(); ids = {f.index for f in bm.faces if door_face(f.calc_center_median())}
door = bm.copy(); door.faces.ensure_lookup_table(); door.faces.index_update()
bmesh.ops.delete(door, geom=[f for f in door.faces if f.index not in ids], context='FACES')
bmesh.ops.delete(door, geom=[v for v in door.verts if not v.link_faces], context='VERTS')
bmesh.ops.translate(door, vec=(0, -0.004, 0), verts=door.verts)
dl, dh = bbox(door); print('DOOR', len(door.faces), [round(x, 3) for x in dl], [round(x, 3) for x in dh])

# окно шкафа: всё мятое внутри вычитается начисто
c = cutter(bm)
prism(c, ((-0.252, -0.5), (0.252, -0.5), (0.252, -0.045), (-0.252, -0.045)), 0.842, 1.418, inner)
boolean_cut(bm, mats, c)

# ---------------------------------------------------------------- гнездо батареи: вырезать справа, на середину
SLOT = ((-0.115, 0.263), (0.47, 0.263), (0.47, 0.50), (-0.115, 0.50))
slot = bm.copy()                                                  # короб — пересечение копии сетки с призмой;
c = cutter(slot); prism(c, SLOT, 0.385, 0.60, cream)              # из корпуса вычитается с запасом внутрь стенки и
boolean_cut(slot, mats, c, 'INTERSECT')                           # площадки, иначе остаётся тонкий лист старого короба
CUT = ((-0.115, 0.25), (0.47, 0.25), (0.47, 0.50), (-0.115, 0.50))
c = cutter(bm); prism(c, CUT, 0.376, 0.60, src.at((0.29, 0.255, 0.70)))
boolean_cut(bm, mats, c)
floor_uv = src.at((0.44, 0.33, 0.378)); lay = bm.loops.layers.uv.verify()
for f in bm.faces:                                                # заделка на площадке — цветом самой площадки
    if all(abs(v.co.z - 0.376) < 1e-3 for v in f.verts):
        for lp in f.loops: lp[lay].uv = floor_uv
sl, sh = bbox(slot); dx = -(sl.x + sh.x) / 2
bmesh.ops.translate(slot, vec=(dx, -0.004, -0.006), verts=slot.verts)
merge_into(bm, slot); slot.free()

# накладка крепления батареи закрывает заделку стенки
add_box(bm, (-0.315, 0.245, 0.385), (0.315, 0.262, 0.625), src.at((0.29, 0.255, 0.70)))
for x in (-0.28, 0.28):
    for z in (0.42, 0.59): add_cyl(bm, V(x, 0.264, z), 'y', 0.014, 0.012, steel, 8)

# полки в нише
for z in (1.035, 1.22):
    add_box(bm, (-0.255, -0.265, z), (0.255, -0.04, z + 0.016), steel)

# ---------------------------------------------------------------- колёса, руки, голова
WH = {'Wheel_FL': (-0.49, -0.325, -0.51, -0.262), 'Wheel_RL': (-0.49, -0.315, 0.265, 0.51),
      'Wheel_FR': (0.268, 0.45, -0.51, -0.255), 'Wheel_RR': (0.295, 0.475, 0.255, 0.51)}
wheels = {nm: boxpart(bm, (x0, y0, -0.01), (x1, y1, 0.165), 'xXZ', nm, docap=False) for nm, (x0, x1, y0, y1) in WH.items()}
head = boxpart(bm, (-0.21, -0.28, 1.562), (0.21, 0.16, 1.9), 'z', 'HeadPivot', docap=False)

P = {'body': bm, 'HeadPivot': head}; J = {}
for S, sx in (('L', -1), ('R', 1)):
    arm = limb(bm, (sx * 0.395, -0.11, 1.31), (sx, 0, 0), 0.17, (sx * 0.5, -0.36, 0.62), f'Arm_{S}', 3000)
    J[f'Arm_{S}'] = ring_center(arm, (sx * 0.395, -0.11, 1.31), (sx, 0, 0))
    fore = split(arm, (0, 0, 1.0), (0, 0, -1))
    J[f'Elbow_{S}'] = ring_center(fore, (0, 0, 1.0), (0, 0, 1))
    grip = split(fore, (0, 0, 0.775), (0, 0, -1))
    J[f'Gripper_{S}'] = ring_center(grip, (0, 0, 0.775), (0, 0, 1))
    P.update({f'Arm_{S}': arm, f'Elbow_{S}': fore, f'Gripper_{S}': grip})
strays(P)
for n, b in P.items(): cap(b, name=n)
l, h = bbox(head); J['HeadPivot'] = V((l.x + h.x) / 2, (l.y + h.y) / 2, 1.562)
for nm, old in wheels.items():                                    # колёса заново: тёмная шина и стальная ступица
    lo, hi = bbox(old); r = 0.103; C = V((lo.x + hi.x) / 2, -0.38 if 'F' in nm.split('_')[1] else 0.382, r)
    W = empty_like(old)
    add_cyl(W, C, 'x', r, 0.13, rubber, 20)
    add_cyl(W, C, 'x', r * 0.55, 0.142, steel, 14)
    add_cyl(W, C, 'x', r * 0.18, 0.162, cream, 8)
    old.free(); wheels[nm], J[nm] = W, C

# ---------------------------------------------------------------- дверца: толщина рамки и стекло
for lo, hi in (((-0.278, -0.297, 1.385), (0.278, -0.278, 1.448)), ((-0.278, -0.297, 0.812), (0.278, -0.278, 0.875)),
               ((-0.278, -0.297, 0.875), (-0.215, -0.278, 1.385)), ((0.215, -0.297, 0.875), (0.278, -0.278, 1.385))):
    add_box(door, lo, hi, cream)
q = [door.verts.new(p) for p in ((-0.222, -0.294, 0.868), (0.222, -0.294, 0.868), (0.222, -0.294, 1.392), (-0.222, -0.294, 1.392))]
gf = door.faces.new(q); gf.material_index = 2
HINGE = V(-0.30, -0.305, 1.13)

for nm in wheels: node(wheels[nm], nm, mats, root, J[nm])
for S in 'LR':
    a1 = node(P[f'Arm_{S}'], f'Arm_{S}', mats, root, J[f'Arm_{S}'])
    a2 = node(P[f'Elbow_{S}'], f'Elbow_{S}', mats, a1, J[f'Elbow_{S}'])
    node(P[f'Gripper_{S}'], f'Gripper_{S}', mats, a2, J[f'Gripper_{S}'])
node(head, 'HeadPivot', mats, root, J['HeadPivot'])
node(door, 'Door', mats, root, HINGE)
empty('BatterySlot', root, (0, (sl.y + sh.y) / 2, sh.z - 0.06))
print('JOINTS', {n: [round(x, 3) for x in p] for n, p in J.items()}, 'slotbox', [round(x, 3) for x in sl], [round(x, 3) for x in sh])
check_open('body', bm)
done(ident, root, body, bm, mats)

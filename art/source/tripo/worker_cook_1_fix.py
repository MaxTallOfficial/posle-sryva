"""worker_cook_1 — приёмка 2026-12-14 (сетка новой генерации, цельная): половник в правой руке (отражено по X),
рука переставлена вперёд и подогнута в плече и локте, чаша ниже крышки, гнездо батареи по центру спины, спина
перекрашена в белую эмаль, лишние тяги на боку срезаны; узлы Wheel_*, Arm_1 > Arm_2 > Hand, HeadPivot; точки
BatterySlot, LadleBowl. Координаты ниже — до отражения (перед = -Y).
art/source/lib/brun.sh art/source/tripo/worker_cook_1_fix.py"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import cook_kit as C
from split_kit import cut, take, cap, rotate
from worker_kit import boxpart, bbox, strays, wheel_axis

KEY = 'worker_cook_1'
root, body = C.load(KEY)
mat = body.data.materials[0]
C.paint_white(body, lambda c, n: -0.41 < c.x < 0.075 and 0.53 < c.z < 0.97 and c.y > 0.18 and n.y > 0.45)
bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)

# тяги и провода на боку у плеча (по записи — только два провода на раме)
cut(bm, (0.083, 0, 0), (1, 0, 0), lambda c: 0.04 < c.x < 0.2 and 0.45 < c.z < 0.8)
C.drop(bm, lambda c: 0.083 < c.x < 0.2 and 0.485 < c.z < 0.775, name='rods')

# ---------------------------------------------------------------- гнездо батареи
bm, mats, SLOT = C.slot(bm, mat, -0.166, 0.70)

# ---------------------------------------------------------------- рука: плечо — у диска, локоть и кисть — поперёк звеньев
SH, EL, WR = Vector((0.127, 0.0, 0.871)), Vector((0.315, 0.0, 0.772)), Vector((0.44, 0.0, 0.91))
U, F = (EL - SH).normalized(), (WR - EL).normalized()
P0 = SH + U * 0.045
cut(bm, P0, U, lambda c: (c - P0).length < 0.12 and c.x > 0.1)
arm = take(bm, lambda c, f: c.z > 0.70 and (c.x > 0.156 or (c.x > 0.1 and c.z < 0.99 and (c - P0).dot(U) > 0)))
print('PART arm faces', len(arm.faces))
cap(bm, name='shoulder'); cap(arm, name='arm')
PE, PW = EL + F * 0.04, WR - F * 0.02
cut(arm, PE, F, lambda c: (c - PE).length < 0.11)
cut(arm, PW, F, lambda c: (c - PW).length < 0.09)
hand = take(arm, lambda c, f: (c - PW).dot(F) > 0 or (c.x > 0.45 and (c - PE).dot(F) > 0))
fore = take(arm, lambda c, f: (c - PE).dot(F) > 0)
upper = arm
hl, hh = bbox(hand)
top = [v.co for v in hand.verts if v.co.z > hh.z - 0.13]
BOWL = Vector((sum(v.x for v in top) / len(top), sum(v.y for v in top) / len(top), hh.z - 0.11))

# ---------------------------------------------------------------- поза: плечо вниз, локоть согнут, рука вперёд
def turn(objs, pts, c, axis, deg):
    for b in objs:
        rotate(b, c, axis, math.radians(deg))
    M = Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ Matrix.Translation(-Vector(c))
    return [M @ p for p in pts]


aU = math.degrees(math.atan2((EL - SH).z, (EL - SH).x))
EL, WR, BOWL = turn((upper, fore, hand), (EL, WR, BOWL), SH, (0, 1, 0), aU + 66)
t1 = aU + 66
aF = math.degrees(math.atan2((WR - EL).z, (WR - EL).x))
WR, BOWL = turn((fore, hand), (WR, BOWL), EL, (0, 1, 0), aF - 56)
BOWL, = turn((hand,), (BOWL,), WR, (0, 1, 0), -(t1 + aF - 56))             # половник снова стоит
EL, WR, BOWL = turn((upper, fore, hand), (EL, WR, BOWL), SH, (0, 0, 1), -74)
BOWL, = turn((hand,), (BOWL,), WR, (0, 0, 1), 56)                            # чаша смотрит вперёд
for b in (hand,):
    b.transform(Matrix.Translation(WR) @ Matrix.Scale(0.88, 4) @ Matrix.Translation(-WR))
BOWL = WR + (BOWL - WR) * 0.88
print('ARM elbow', [round(v, 3) for v in EL], 'wrist', [round(v, 3) for v in WR], 'bowl', [round(v, 3) for v in BOWL])

# ---------------------------------------------------------------- колёса и голова
W = {'Wheel_FL': ((-0.70, -0.45, -0.02), (-0.523, -0.12, 0.228), 'XZ'), 'Wheel_RL': ((-0.70, 0.12, -0.02), (-0.518, 0.46, 0.228), 'XZ'),
     'Wheel_FR': ((0.168, -0.45, -0.02), (0.34, -0.12, 0.228), 'xZ'), 'Wheel_RR': ((0.188, 0.12, -0.02), (0.36, 0.46, 0.228), 'xZ')}
wheels = {n: boxpart(bm, lo, hi, s, n) for n, (lo, hi, s) in W.items()}
head = boxpart(bm, (-0.6, -0.45, 0.977), (0.25, 0.45, 1.7), 'z', 'HeadPivot')
parts = dict(body=bm, Arm_1=upper, Arm_2=fore, Hand=hand, HeadPivot=head, **wheels)
piv = dict(Arm_1=SH, Arm_2=EL, Hand=WR, HeadPivot=Vector((-0.166, 0.0, 0.977)), **{n: wheel_axis(b) for n, b in wheels.items()})
for n in ('body', 'Arm_1', 'Arm_2', 'Hand'):
    cap(parts[n], name=n)
C.assemble(root, mats, KEY, parts, piv, {'BatterySlot': (None, SLOT), 'LadleBowl': ('Hand', BOWL)})

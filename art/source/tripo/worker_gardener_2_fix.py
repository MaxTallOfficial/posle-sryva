"""worker_gardener_2: всё одним куском, руки перепутаны, вынос рук велик. Модель отражена по X; ходули Leg_* на
тазобедренных шарнирах с коленями Knee_*, Arm_L → Coupling, Arm_R → Can, HeadPivot; точки BatterySlot (середина
спины), ToolMount, CanSpout; прямые участки рук укорочены, габарит 1,3 × 1,6 × 1,9. Координаты — до отражения.
art/source/lib/brun.sh art/source/tripo/worker_gardener_2_fix.py"""
import os, sys
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *
from split_kit import flood, on_plane, cap
from worker_kit import strays, mirror_x, mx

ID = 'worker_gardener_2'
root, body, bm, mat = start(ID)


def mid(P):
    return Vector([(min(p[i] for p in P) + max(p[i] for p in P)) / 2 for i in range(3)])


def arm(x, sgn, seed):
    """рука снаружи плоскости x; начало узла — середина ступицы плеча"""
    P, N = V(x, 0.1, 1.33), V(sgn, 0, 0)
    cut(bm, P, N, lambda c: (c - P).length < 0.6)
    pl = on_plane(P, N)
    ids = flood(bm, seed, lambda e: pl(e) and (e.verts[0].co - P).length < 0.6)
    print('ARM', x, 'faces', len(ids), 'of', len(bm.faces))
    assert len(ids) < 2800, 'рука не отделилась'
    A = take(bm, lambda c, f: f.index in ids)
    ring = [v.co for v in A.verts if abs(v.co.x - x) < 1e-4]
    return A, mid(ring)


armC, SHC = arm(0.365, 1, (0.45, -0.75, 1.08))          # муфта
armK, SHK = arm(-0.335, -1, (-0.45, -0.7, 1.1))         # лейка

# муфта-кольцо
cut(armC, (0, -0.62, 0), (0, 1, 0), lambda c: abs(c.y + 0.62) < 0.07 and c.z < 1.25)
coup = take(armC, lambda c, f: c.y < -0.62 and c.z < 1.2)
cl, ch = bounds(coup)
CC = V((cl.x + ch.x) / 2, (cl.y + ch.y) / 2, (cl.z + ch.z) / 2)
TM = V(CC.x, CC.y, cl.z)

# лейка
cut(armK, (0, 0, 1.305), (0, 0, 1), lambda c: c.y < -0.38 and abs(c.z - 1.305) < 0.07)
cut(armK, (0, -0.42, 0), (0, 1, 0), lambda c: c.z < 1.36 and abs(c.y + 0.42) < 0.07)
can = take(armK, lambda c, f: c.y < -0.42 and c.z < 1.305)
cl, ch = bounds(can)
WR = V((cl.x + ch.x) / 2, -0.58, 1.30)
SPOUT = mid([v.co for v in can.verts if v.co.y < cl.y + 0.02])

head = bsplit(bm, (-0.25, -0.6, 1.48), (0.25, -0.02, 2.2), 'z', 'HeadPivot')

# ходули: всё ниже рамы, по четвертям; колени — на 0,45
cut(bm, (0, 0, 0.915), (0, 0, 1), lambda c: abs(c.z - 0.915) < 0.07)
legs, knees = {}, {}
for k, sx, sy in (('+x-y', 1, -1), ('-x-y', -1, -1), ('+x+y', 1, 1), ('-x+y', -1, 1)):
    L = take(bm, lambda c, f: c.z < 0.915 and c.x * sx > 0 and (c.y - 0.35) * sy > 0)
    cut(L, (0, 0, 0.45), (0, 0, 1), lambda c: abs(c.z - 0.45) < 0.07)
    knees[k] = take(L, lambda c, f: c.z < 0.45)
    legs[k] = L

P = {'body': bm, 'armC': armC, 'armK': armK, 'Coupling': coup, 'Can': can, 'HeadPivot': head,
     **{'Leg' + k: b for k, b in legs.items()}, **{'Knee' + k: b for k, b in knees.items()}}
strays(P)
for n, b in P.items():
    print('PART', n, len(b.faces))
    cap(b, name=n)

HIP = {k: mid([v.co for v in L.verts if v.co.z > 0.9]) for k, L in legs.items()}
KNEE = {k: mid([v.co for v in L.verts if abs(v.co.z - 0.45) < 1e-4]) for k, L in legs.items()}
l, h = bounds(head)
HP = V((l.x + h.x) / 2, (l.y + h.y) / 2, 1.48)


# вынос рук: прямые участки (до шарниров и кистей) сжаты по Y вдвое
def shorten(segs, k=0.5):
    return lambda y: y + sum(max(0.0, min(b - a, b - y)) * (1 - k) for a, b in segs)


fc = shorten([(-0.24, 0.02), (-0.49, -0.36)])
fk = shorten([(-0.40, -0.18), (-0.06, 0.05)])
for parts, f in (((armC, coup), fc), ((armK, can), fk)):
    for b in parts:
        for v in b.verts:
            v.co.y = f(v.co.y)
CC.y, TM.y = fc(CC.y), fc(TM.y)
WR.y, SPOUT.y = fk(WR.y), fk(SPOUT.y)

for b in P.values():
    mirror_x(b)
mirror_ref()
set_body(body, bm)
for k, name in (('+x-y', 'FL'), ('-x-y', 'FR'), ('+x+y', 'RL'), ('-x+y', 'RR')):
    o = node(legs[k], 'Leg_' + name, [mat], root, mx(HIP[k]))
    node(knees[k], 'Knee_' + name, [mat], o, mx(KNEE[k]))
oL = node(armC, 'Arm_L', [mat], root, mx(SHC))
oc = node(coup, 'Coupling', [mat], oL, mx(CC))
empty('ToolMount', oc, mx(TM))
oR = node(armK, 'Arm_R', [mat], root, mx(SHK))
ok = node(can, 'Can', [mat], oR, mx(WR))
empty('CanSpout', ok, mx(SPOUT))
node(head, 'HeadPivot', [mat], root, mx(HP))
empty('BatterySlot', root, V(0, 0.62, 1.2))
bpy.context.view_layer.update()
Q = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
size = [max(p[i] for p in Q) - min(p[i] for p in Q) for i in range(3)]
print('SIZE before', [round(s, 3) for s in size])
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:                                              # бюджет работника 10 000 треугольников
    md = o.modifiers.new('dec', 'DECIMATE')
    md.ratio, md.use_collapse_triangulate = 0.82, True
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier='dec')
scale_all(sx=1.3 / size[0], sy=1.6 / size[1], sz=1.9 / size[2])
done(ID)

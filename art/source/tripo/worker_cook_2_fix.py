"""worker_cook_2 — приёмка 2026-12-14: выдуманная вторая рука с прутом удалена целиком, оставшаяся после отражения по X
стоит на правом боку; черенок половника укорочен, половник смотрит прямо вперёд; гнёзда на боках нижнего кузова
заделаны, гнездо — по центру спины; спина и бока комбайна белые; провода и штыри у плеча убраны; корпус выровнен
(-4.26°); колёса переставлены копиями целого переднего (задние были под кузовом); узлы Wheel_*, Arm_1 > Arm_2 > Hand,
HeadPivot; точки BatterySlot, LadleBowl. Координаты ниже — после выравнивания, до отражения (перед = -Y).
art/source/lib/brun.sh art/source/tripo/worker_cook_2_fix.py"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
from mathutils.geometry import intersect_point_line
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import cook_kit as C
from split_kit import cut, take, cap, rotate, UVSource
from worker_kit import boxpart, bbox, wheel_axis, merge_into, report_open

KEY = 'worker_cook_2'
root, body = C.load(KEY)
body.data.transform(Matrix.Rotation(math.radians(-4.26), 4, 'Z'))
mat = body.data.materials[0]
b0 = bmesh.new(); b0.from_mesh(body.data)          # ровная кромка покраски над нижним пояском
cut(b0, (0, 0, 0.568), (0, 0, 1), lambda c: -0.33 < c.x < 0.23 and -0.14 < c.y < 0.52 and 0.5 < c.z < 0.65)
b0.to_mesh(body.data); b0.free()
C.paint_white(body, lambda c, n: -0.315 < c.x < 0.217 and 0.568 < c.z < 1.025 and -0.12 < c.y < 0.50 and
              (n.y > 0.35 or abs(n.x) > 0.55) and not (c.x > 0.19 and (c.y - 0.24) ** 2 + (c.z - 0.925) ** 2 < 0.078 ** 2))
bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
src = UVSource(bm)
WHITE, BLUE = (-0.295, 0.36, 0.75), (0.31, 0.22, 0.44)


def drop(pred, uv, name):
    d = take(bm, lambda c, f: pred(c)); print('DROP', name, len(d.faces)); d.free()
    cap(bm, src, uv, name=name)


# ---------------------------------------------------------------- вторая рука: плечо с диском и прут до земли
cut(bm, (-0.284, 0, 0), (1, 0, 0), lambda c: c.z > 0.5 and -0.4 < c.x < -0.2)
def flat_hole(x=None):
    """кромку дыры — в одну плоскость по X, чтобы заплата легла вровень со стенкой"""
    V = list({v for e in bm.edges if len(e.link_faces) == 1 for v in e.verts})
    xs = sorted(v.co.x for v in V)
    for v in V:
        v.co.x = xs[len(xs) // 2] if x is None else x


fake = take(bm, lambda c, f: (c.x < -0.284 and 0.515 < c.z < 1.04 and (c.x < -0.303 or (c.y - 0.23) ** 2 + (c.z - 0.93) ** 2 < 0.13 ** 2)) or (c.x < -0.415 and c.y > 0.05))
print('DROP fake_arm', len(fake.faces)); fake.free()
for v in {v for e in bm.edges if len(e.link_faces) == 1 for v in e.verts}:
    if abs(v.co.x + 0.284) < 1e-3:
        v.co.x = -0.299
cap(bm, src, WHITE, name='fake_arm')

# ---------------------------------------------------------------- рабочая рука с половником
S, E, W = Vector((0.305, 0.24, 0.92)), Vector((0.48, 0.265, 0.80)), Vector((0.475, 0.05, 0.665))
G, H = Vector((0.45, -0.06, 0.60)), Vector((0.42, 0.19, 0.60))
# провода и штыри между боком и рукой
cut(bm, (0.218, 0, 0), (1, 0, 0), lambda c: 0.17 < c.x < 0.27 and 0.5 < c.z < 0.8 and -0.15 < c.y < 0.45)
rods = take(bm, lambda c, f: 0.218 < c.x < 0.345 and 0.515 < c.z < 0.79 and -0.18 < c.y < 0.45)
print('DROP rods', len(rods.faces)); rods.free(); cap(bm, src, WHITE, name='rods')
cut(bm, (0.305, 0, 0), (1, 0, 0), lambda c: c.z > 0.7 and 0.25 < c.x < 0.36)
arm = take(bm, lambda c, f: (c.x > 0.305 and 0.515 < c.z < 1.04) or (c.y < -0.215 and 0.3 < c.z < 0.68 and c.x > 0.03)
           or (c.x > 0.34 and 0.36 < c.z <= 0.515 and c.y < 0.3))
print('PART arm', len(arm.faces))
cap(bm, src, (0.3, 0.24, 0.925), name='shoulder'); cap(arm, name='arm')

U, F = (E - S).normalized(), (W - E).normalized()
B_ = (U + F).normalized()
cut(arm, E, B_, lambda c: (c - E).length < 0.11)
cut(arm, W, F, lambda c: (c - W).length < 0.09)


def dseg(p, a, b):
    q, t = intersect_point_line(p, a, b)
    return (p - (a if t < 0 else b if t > 1 else q)).length


def is_hand(c):
    return ((c - W).dot(F) > 0 and (c - W).length < 0.2) or c.y < G.y + 0.01 or (c.z < 0.635 and dseg(c, G, H) < 0.05)


hand = take(arm, lambda c, f: is_hand(c))
fore = take(arm, lambda c, f: (c - E).dot(B_) > 0 and c.y < 0.33)
upper = arm
print('PART upper', len(upper.faces), 'fore', len(fore.faces), 'hand', len(hand.faces))
for n, b in (('upper', upper), ('fore', fore), ('hand', hand)):
    cap(b, name=n)

# плечо: локоть чуть вниз и назад — рука ближе к боку, половник меньше торчит вперёд
ax = Vector((-(E - S).y, (E - S).x, 0)).normalized()
M = Matrix.Rotation(-math.radians(12), 4, ax)
if (M @ (E - S)).z > (E - S).z:
    M = Matrix.Rotation(math.radians(12), 4, ax)
M = Matrix.Translation(S) @ Matrix.Rotation(math.radians(28), 4, 'Z') @ M @ Matrix.Translation(-S)
upper.transform(M)
dE = M @ E - E
for b in (fore, hand):
    b.transform(Matrix.Translation(dE))
E, W, G = E + dE, W + dE, G + dE

# половник прямо вперёд (кисть вместе с ним вокруг запястья)
Y = [v.co for v in hand.verts if v.co.y < G.y - 0.30]
BW = Vector(((min(v.x for v in Y) + max(v.x for v in Y)) / 2, (min(v.y for v in Y) + max(v.y for v in Y)) / 2, 0))
ang = -math.pi / 2 - math.atan2(BW.y - G.y, BW.x - G.x)
rotate(hand, W, (0, 0, 1), ang)
R = Matrix.Translation(W) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(-W)
G, BW = R @ G, R @ Vector((BW.x, BW.y, G.z))
print('LADLE turn', round(math.degrees(ang), 1), 'bowl', [round(v, 3) for v in BW])

# черенок короче: вырезан кусок между кулаком и шейкой, чаша 0,25 м
y1, y2 = G.y - 0.095, BW.y + 0.175
assert y2 < y1 - 0.08, f'нечего вырезать {y1} {y2}'
for y in (y1, y2):
    cut(hand, (0, y, 0), (0, 1, 0), lambda c: abs(c.y - y) < 0.06)
mid = take(hand, lambda c, f: y2 < c.y < y1)
mid.free()
front = take(hand, lambda c, f: c.y < y2)


def ring(b, y):
    V = [v.co for v in b.verts if abs(v.co.y - y) < 1e-4]
    return Vector(((min(v.x for v in V) + max(v.x for v in V)) / 2, y, (min(v.z for v in V) + max(v.z for v in V)) / 2))


c1, c2 = ring(hand, y1), ring(front, y2)
top = max(v.co.z for v in front.verts if v.co.y < y2 - 0.1)
P = Vector((c2.x, BW.y, top - 0.02))
K = Matrix.Translation(P) @ Matrix.Scale(0.82, 4) @ Matrix.Translation(-P)
front.transform(K); c2 = K @ c2
d = c1 - c2 + Vector((0, 0.008, 0))
front.transform(Matrix.Translation(d))
BOWL = P + d
cap(hand, name='cut1'); cap(front, name='cut2')
merge_into(hand, front)
print('BOWL', [round(v, 3) for v in BOWL], 'grip', [round(v, 3) for v in G])

# ---------------------------------------------------------------- гнёзда на боках кузова — заделать
for sx, wall in ((1, 0.31), (-1, -0.40)):
    near = lambda c: abs(c.x - wall) < 0.14 and -0.05 < c.y < 0.40 and 0.13 < c.z < 0.41
    for co, no in (((0, 0.015, 0), (0, 1, 0)), ((0, 0.335, 0), (0, 1, 0)), ((0, 0, 0.178), (0, 0, 1)), ((0, 0, 0.358), (0, 0, 1))):
        cut(bm, co, no, near)
    hole = take(bm, lambda c, f: -0.13 < (c.x - wall) * sx < 0.03 and 0.015 < c.y < 0.335 and 0.178 < c.z < 0.358)
    print('DROP side_slot', len(hole.faces)); hole.free()
    flat_hole(); cap(bm, src, (wall, 0.2, 0.43), name='side_slot')

# ---------------------------------------------------------------- колёса: целое переднее, остальные — его копии по углам
wheel = boxpart(bm, (-0.56, -0.32, -0.02), (-0.408, 0.0, 0.232), 'XZ', 'wheel')
cut(bm, (0, 0, 0.092), (0, 0, 1))
cut(bm, (0, 0.549, 0), (0, 1, 0), lambda c: -0.42 < c.x < -0.18 and c.z < 0.25 and c.y > 0.5)
low = take(bm, lambda c, f: c.z < 0.092 or (c.z < 0.235 and ((c.x > 0.318 and (-0.30 < c.y < 0.03 or 0.36 < c.y < 0.72))
                                                             or (c.y > 0.549 and -0.41 < c.x < -0.19) or c.x < -0.408)))
print('DROP wheels', len(low.faces)); low.free(); cap(bm, src, (0.0, 0.54, 0.2), name='chassis')
ax_ = wheel_axis(wheel)
wheels = {}
for n, (x, y) in (('Wheel_FL', (-0.456, -0.15)), ('Wheel_RL', (-0.456, 0.49)), ('Wheel_FR', (0.366, -0.15)), ('Wheel_RR', (0.366, 0.49))):
    b = wheel.copy()
    if x > 0:
        b.transform(Matrix.Translation(ax_) @ Matrix.Diagonal((-1, 1, 1, 1)) @ Matrix.Translation(-ax_))
        bmesh.ops.reverse_faces(b, faces=b.faces[:])
    b.transform(Matrix.Translation((x - ax_.x, y - ax_.y, 0)))
    wheels[n] = b
    # ось от кузова к колесу
    side = -0.40 if x < 0 else 0.31
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.028, radius2=0.028, depth=abs(x - side) + 0.03,
                              matrix=Matrix.Translation(((x + side) / 2, y, ax_.z)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
    uv = bm.loops.layers.uv.active; u = src.at((0.0, 0.54, 0.12))
    for f in {f for v in g['verts'] for f in v.link_faces}:
        for lp in f.loops:
            lp[uv].uv = u
wheel.free()

# ---------------------------------------------------------------- гнездо батареи — по центру спины, голова
bm, mats, SLOT = C.slot(bm, mat, -0.045, 0.31, 0.20, 0.13)
head = boxpart(bm, (-0.6, -0.45, 1.045), (0.45, 0.65, 1.7), 'z', 'HeadPivot')
parts = dict(body=bm, Arm_1=upper, Arm_2=fore, Hand=hand, HeadPivot=head, **wheels)
piv = dict(Arm_1=S, Arm_2=E, Hand=W, HeadPivot=Vector((-0.045, 0.17, 1.045)), **{n: wheel_axis(b) for n, b in wheels.items()})
cap(bm, src, WHITE, name='neck')
report_open(bm, 'body')
C.assemble(root, mats, KEY, parts, piv, {'BatterySlot': (None, SLOT), 'LadleBowl': ('Hand', BOWL)},
           dec=('Hand', 'Arm_1', 'Arm_2', 'HeadPivot', 'Wheel_FL', 'Wheel_FR', 'Wheel_RL', 'Wheel_RR'), sharp=38)

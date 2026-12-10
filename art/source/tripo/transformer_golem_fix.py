"""Трансформатор-голем (transformer_golem): подвижные узлы Arm_L/Arm_R, Leg_L/Leg_R, Lamp; решётка на спине.

Что было (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- сетка цельная, одна замкнутая оболочка, дыр и просвета нет;
- по fix_ru всё уже есть в генерации: у рук круглое плечо и локоть, жёлтый цилиндр идёт от плеча к предплечью через
  локоть; ноги разнесены (середины стоп ±0,65 м, зазор между стопами ~0,76 м), круглые тазобедренные в раме и колени;
  кабели в раме висят петлями;
- решётки на спине нет (по записи — широкая тёмная решётка посередине спины) — построена;
- рёбра охлаждения стоят на переде у углов, а не на боках (как на картинке) — не правлю, расхождение записи;
- корпус слегка повёрнут вокруг вертикали (спина не параллельна оси X) — решётка ставится по фактической спине.
Что сделано:
- руки отрезаны у плеч вертикальными плоскостями x = −0,79 / 0,76 (с запасом от бортика крышки) — Arm_L/Arm_R,
  начало — центр среза плеча (цилиндр через локоть остаётся целым, рука качается в плече целиком);
- ноги отрезаны под нижней балкой рамы (z = 0,78) — Leg_L/Leg_R, начало — центр среза. Разрез по самому
  тазобедренному (z = 1,0) не вышел: внешняя грань бедра срослась с боковой балкой рамы по всей длине, верх бедра
  с шаром шарнира остаётся в раме;
- корпус прорежен Decimate ×0,82, руки ×0,9 — в бюджет 15 000;
- фара со штангой отрезана у основания штанги (z = 2,28) и от правой катушки (x = 0,34) — Lamp, начало — основание
  штанги (поворот вокруг вертикали);
- на спине — решётка: тёмная рамка и девять горизонтальных жалюзи, ширина 0,9 м, по плоскости спины;
- срезы закрыты заплатами тона стали (рама).
brun.sh transformer_golem_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import *
from fix_kit import cbox, finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'transformer_golem'); mat = body.data.materials[0]
src = UVSource(bm)
inbox = lambda c, x0, x1, y0, y1, z0, z1: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1
USTEEL = src.at((0.0, -0.45, 1.06))                    # сталь рамы под корпусом (перёд)
UDARK = src.at((-0.12, -0.05, 0.92))                   # тёмный кабель
tree0 = BVHTree.FromBMesh(bm)


def part(name, planes, seed, limit):
    """срезать плоскостями (co, no, sel), залить от seed до плоскостей, вынуть кусок и закрыть срезы"""
    bars = []
    for co, no, sel in planes:
        cut(bm, co, no, sel); bars.append((on_plane(co, no), sel))
    bar = lambda e: any(op(e) and sel((e.verts[0].co + e.verts[1].co) / 2) for op, sel in bars)
    ids = flood(bm, seed, bar); print('PART', name, 'faces', len(ids), 'of', len(bm.faces))
    assert len(ids) < limit, f'{name} не отделился'
    D = take(bm, lambda c, f: f.index in ids)
    cap(D, src, None, name=name)
    return D


def ring_center(B, axis, k):
    i = 'xyz'.index(axis)
    r = [v.co for v in B.verts if abs(v.co[i] - k) < 1e-4]
    c = Vector([(min(p[j] for p in r) + max(p[j] for p in r)) / 2 for j in range(3)]); c[i] = k
    return c


# ---------------------------------------------------------------- руки
arms = {}
for nm, X, seed in (('L', -0.79, (-1.3, 0, 1.0)), ('R', 0.76, (1.3, 0, 1.0))):
    A = part('arm' + nm, [((X, 0, 0), (1, 0, 0), lambda c, X=X: X - 0.2 < c.x < X + 0.2 and -0.5 < c.y < 0.7 and 1.3 < c.z < 2.5)],
             seed, 3500)
    arms[nm] = (A, ring_center(A, 'x', X))

# ---------------------------------------------------------------- ноги
ZL = 0.78                                              # под нижней балкой рамы
legs = {}
for nm, sx in (('L', -1), ('R', 1)):
    L = part('leg' + nm, [((0, 0, ZL), (0, 0, 1), lambda c, sx=sx: 0.12 < sx * c.x < 0.95 and -0.7 < c.y < 0.7 and 0.55 < c.z < 1.0)],
             (sx * 0.65, -0.2, 0.05), 3000)
    p = ring_center(L, 'z', ZL)
    legs[nm] = (L, p)

# ---------------------------------------------------------------- фара со штангой
LM = part('lamp', [((0, 0, 2.28), (0, 0, 1), lambda c: -0.3 < c.x < 0.1 and -0.3 < c.y < 0.3 and 2.0 < c.z < 2.5),
                   ((0.34, 0, 0), (1, 0, 0), lambda c: 0.15 < c.x < 0.55 and -0.45 < c.y < 0.45 and 2.3 < c.z < 2.8)],
          (0.2, -0.3, 2.6), 1500)
LP = ring_center(LM, 'z', 2.28)

# ---------------------------------------------------------------- корпус: заплаты
capped = cap(bm, name='body'); check_open('body', bm)
uvl = bm.loops.layers.uv.active
for f in capped:
    for l in f.loops: l[uvl].uv = USTEEL

def dec(B, ratio):
    me = bpy.data.meshes.new('d'); B.to_mesh(me); B.free()
    o = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get(); out = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o); R = bmesh.new(); R.from_mesh(out); return R


bm = dec(bm, 0.82)                                    # в бюджет 15 000
arms = {k: (dec(A, 0.9), p) for k, (A, p) in arms.items()}
check_open('body dec', bm)

# ---------------------------------------------------------------- решётка на спине
# фактическая спина: лучи сзади вперёд на двух высотах и двух x → плоскость спины (угол поворота корпуса)
def back_y(x, z):
    h = tree0.ray_cast(Vector((x, 2.0, z)), Vector((0, -1, 0)))
    return h[0].y
xs = (-0.4, 0.4); ZG0, ZG1 = 1.3, 1.85
yb = [(back_y(x, 1.45) + back_y(x, 1.75)) / 2 for x in xs]
ang = math.atan2(yb[1] - yb[0], xs[1] - xs[0])          # наклон спины в плане
yc = (yb[0] + yb[1]) / 2
print('BACK y', [round(v, 3) for v in yb], 'angle', round(math.degrees(ang), 2))
G = bmesh.new(); G.loops.layers.uv.new('UVMap'); gl = G.loops.layers.uv.active
W, D0 = 0.45, 0.0                                          # полуширина; рамка выступает на 0,05 от спины
def paint(F, uv):
    for f in F:
        for l in f.loops: l[gl].uv = uv
paint(cbox(G, (-W, -0.03, ZG0), (W, 0.02, ZG1), 0.008), UDARK)                       # тёмное дно решётки
paint(cbox(G, (-W - 0.04, -0.03, ZG1), (W + 0.04, 0.05, ZG1 + 0.05), 0.01), USTEEL)    # рамка: верх
paint(cbox(G, (-W - 0.04, -0.03, ZG0 - 0.05), (W + 0.04, 0.05, ZG0), 0.01), USTEEL)    # низ
paint(cbox(G, (-W - 0.04, -0.03, ZG0), (-W, 0.05, ZG1), 0.01), USTEEL)                 # лево
paint(cbox(G, (W, -0.03, ZG0), (W + 0.04, 0.05, ZG1), 0.01), USTEEL)                   # право
n = 9
for i in range(n):
    z = ZG0 + (i + 0.5) * (ZG1 - ZG0) / n
    F = cbox(G, (-W, 0.0, z - 0.013), (W, 0.035, z + 0.013), 0.004)
    vs = {v for f in F for v in f.verts}                                                # жалюзи наклонены вниз
    bmesh.ops.rotate(G, verts=list(vs), cent=Vector((0, 0.0, z)), matrix=Matrix.Rotation(math.radians(-30), 3, 'X'))
    paint(F, USTEEL)
G.transform(Matrix.Translation(Vector((0, yc, 0))) @ Matrix.Rotation(ang, 4, 'Z'))
gme = bpy.data.meshes.new('g'); G.to_mesh(gme); G.free(); bm.from_mesh(gme)

set_body(body, bm)

for nm, (A, p) in arms.items(): node(A, 'Arm_' + nm, [mat], root, p); print('PIVOT arm', nm, [round(x, 3) for x in p])
for nm, (L, p) in legs.items(): node(L, 'Leg_' + nm, [mat], root, p); print('PIVOT leg', nm, [round(x, 3) for x in p])
node(LM, 'Lamp', [mat], root, LP); print('PIVOT lamp', [round(x, 3) for x in LP])
finish(OUT)

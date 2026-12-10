"""Пильный диск (att_saw_1): диск построен заново, подвижный узел Disc; точка Stub — начало модели (торец хвостовика).

Что было не так (2026-12-11, после Tripo и finish.py; перёд = −Y):
- сетка цельная (одна замкнутая оболочка; дыр нет), диск сросся с вилкой внизу и со ступицей — крутить нечем;
- диск кривой: повёрнут на ~12° вокруг вертикали (не смотрит вперёд) и завален на ~7°, полотно волнистое
  (отклонение от плоскости до ±5 см) — вырезанный, он бил бы при вращении и цеплял вилку;
- глубина 0,45 против 0,2: вилка разведена вперёд-назад шире записи (по картинке) — не тянул, в отчёте;
- корпус конической передачи по записи (fix_ru) — на модели это круглый прилив за ступицей справа-сзади, вал внутри
  задней вилки не виден (он внутри) — оставлено как есть.
Что сделано:
- вся вещь повёрнута вокруг вертикальной оси хвостовика на угол диска (по главным осям точек полотна) — диск
  смотрит вперёд, хвостовик на месте;
- старый диск удалён: грани в слое полотна (−7,5…+10 см от его середины) в кольце от ступицы (r 9,5 см) до R + 5 см;
  ветви вилки и прилив лежат дальше слоя и целы; осколки удалены, дыры на ступице закрыты;
- новый диск: плоский, 3 см толщиной, 63 см в диаметре, 16 косых зубьев с неровностью, сварной шов вокруг ступицы
  с обеих сторон (как на картинке); текстура — с картинки (concept.png): полотно — ржавая сталь диска, зубья —
  то же полотно светлее (заточка); свой атлас 512 × 256 att_saw_1_tex.png, материал SawDisc;
- узел Disc: начало на оси ступицы, вращение вокруг Y узла.
brun.sh finish.py att_saw_1 → brun.sh att_saw_1_fix.py IN.glb OUT.glb (3,6 тыс. треугольников — decimate не нужен; лимит 4000)
"""
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, set_body, check_open, cap, cut, take
from worker_kit import bbox, _islands, empty_like
from fix_kit import finish, build_atlas, uv_planar, uv_fn, uvr, tri, tube, tex_mat, to_object, TRIPO

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'att_saw_1'); mat = body.data.materials[0]

# ---------------------------------------------------------------- поворот: диск лицом вперёд
pure = lambda p: p.z > 0.78 or (p.x < -0.2 and p.z > 0.4)
D = np.array([(v.co.x, v.co.y) for v in bm.verts if v.co.z > 0.8])          # верх полотна: только диск
w, V = np.linalg.eigh(np.cov((D - D.mean(0)).T)); d = V[:, 1]                  # длинная ось в плане
ANG = -math.atan2(d[1], d[0])
if abs(ANG) > math.pi / 2: ANG -= math.copysign(math.pi, ANG)
bm.transform(Matrix.Rotation(ANG, 4, 'Z'))
print('ROT deg', round(math.degrees(ANG), 2))
Y = np.array([v.co.y for v in bm.verts if pure(v.co)])
Y0 = float(np.median(Y)); print('Y0', round(Y0, 3), 'pct', np.percentile(Y - Y0, [1, 5, 50, 95, 99]).round(3))
R = 0.315; ZC = max(v.co.z for v in bm.verts) - R
XL = min(v.co.x for v in bm.verts if abs(v.co.z - ZC) < 0.06); XC = XL + R
C = Vector((XC, Y0, ZC)); print('C', [round(x, 3) for x in C])

# ---------------------------------------------------------------- старый диск долой
RH, H = 0.095, 0.015                          # радиус ступицы; полутолщина нового диска
YA, YB = Y0 - 0.075, Y0 + 0.1               # слой старого полотна (ветви вилки и прилив — дальше)
rxz = lambda c: math.hypot(c.x - C.x, c.z - C.z)
def old_disc(c, f):
    if not (YA < c.y < YB and RH < rxz(c) < R + 0.05 and c.z > 0.29): return False
    return True
if os.environ.get('SAW_DIAG'):
    import collections
    rows = collections.Counter()
    for f in bm.faces:
        c = f.calc_center_median()
        if RH + 0.02 < rxz(c) < R + 0.05 and c.z > 0.29 and abs(c.y - Y0) < 0.13 and not old_disc(c, f):
            why = 'yout'
            rows[(why, round(c.y - Y0, 2) // 0.02 * 0.02, round(c.x, 1), round(c.z, 1))] += 1
    for k, v in sorted(rows.items()): print('REM', k, v)
    sys.exit(0)
dead = [f for f in bm.faces if old_disc(f.calc_center_median(), f)]
bmesh.ops.delete(bm, geom=dead, context='FACES'); print('KILL', len(dead))
isl = sorted(_islands(bm), key=len, reverse=True); print('ISL', [len(F) for F in isl[:6]])
for F in isl[1:]: bmesh.ops.delete(bm, geom=F, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
cap(bm, name='body'); check_open('body', bm)
near = [v for v in bm.verts if abs(v.co.y - Y0) < H + 0.004 and RH + 0.005 < rxz(v.co) < R]
print('CLASH', len(near), sorted({(round(v.co.x, 2), round(v.co.z, 2)) for v in near})[:12])

# ---------------------------------------------------------------- новый диск
TEX = os.path.dirname(os.path.abspath(__file__)) + '/att_saw_1_tex.png'
AT = build_atlas('att_saw_1', (512, 256), {
    'plate': ((0, 0, 256, 256), (300, 215, 440, 335), 1.0),
    'edge': ((256, 0, 512, 256), (330, 140, 470, 230), 1.12),     # заточка: то же полотно светлее
}, TEX)
db = bmesh.new(); uvl = db.loops.layers.uv.new('UVMap')
NT = 16; ST = 2 * math.pi / NT; RR, RM, RI = R - 0.05, R - 0.07, 0.07
rnd = random.Random(7)
outer = []
for i in range(NT):
    a = i * ST; j = rnd.uniform(-0.006, 0.006)
    outer += [(a, RR + rnd.uniform(-0.004, 0.004)), (a + 0.72 * ST, R + j), (a + 0.8 * ST, R - 0.018 + j)]
N = len(outer)
P = lambda a, r, y: Vector((C.x + r * math.cos(a), y, C.z + r * math.sin(a)))
rings = {}
for side, y in (('f', Y0 - H), ('b', Y0 + H)):
    rings[side] = ([db.verts.new(P(a, RI, y)) for a, r in outer], [db.verts.new(P(a, RM, y)) for a, r in outer],
                   [db.verts.new(P(a, r, y)) for a, r in outer])
plate, edge, rim = [], [], []
for side in 'fb':
    I, M, O = rings[side]
    for k in range(N):
        n = (k + 1) % N
        plate.append(db.faces.new((I[k], I[n], M[n], M[k]))); edge.append(db.faces.new((M[k], M[n], O[n], O[k])))
for ring in (0, 2):
    F, B = rings['f'][ring], rings['b'][ring]
    for k in range(N):
        n = (k + 1) % N; rim.append((db.faces.new((F[k], F[n], B[n], B[k])), k, ring))
bmesh.ops.recalc_face_normals(db, faces=db.faces)
flat = lambda co, f: (0.5 + (co.x - C.x) / (2 * R), 0.5 - (co.z - C.z) / (2 * R))
uv_fn(db, plate, AT, 'plate', flat); uv_fn(db, edge, AT, 'edge', flat)
for f, k, ring in rim:
    for l in f.loops:
        a = math.atan2(l.vert.co.z - C.z, l.vert.co.x - C.x) % (2 * math.pi)
        l[uvl].uv = uvr(AT, 'edge' if ring else 'plate', a / (2 * math.pi), 0.5 + (l.vert.co.y - Y0) / 0.2)

weld = []                                                   # сварной шов вокруг ступицы с обеих сторон
for y in (Y0 - H, Y0 + H):
    path = [P(2 * math.pi * k / 32, 0.112, y) for k in range(33)]
    sd, cp, L, _ = tube(db, path, 0.013, 6, caps=True, rfn=lambda i: 0.011 + 0.005 * (i % 2)); weld += sd + cp
uv_planar(db, weld, AT, 'edge', 0.4, origin=C, tile=False); bmesh.ops.recalc_face_normals(db, faces=weld)

# ---------------------------------------------------------------- сборка
set_body(body, bm)
dmat = tex_mat('SawDisc', TEX, 0.55, 0.6)
disc = to_object(db, 'Disc', [dmat], root, C)
print('DISC', [round(x, 3) for x in C], 'R', R)
finish(OUT)

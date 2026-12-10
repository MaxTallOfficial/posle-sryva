"""Лесопилка 3: циклон, воздуховод и задняя нижняя ферма построены заново, модель упрощена до ~13 000 треугольников.

Что было не так (замечания пользователя 2026-12-10):
- «у трубы обрезанная модель с дырками» — воздуховод из sawmill3_raise.py был трубой без текстуры (просто цвет),
  рамка колец перескакивала на вертикальных участках (перекрут, щели), у выхода на кожухе торчал рваный обрубок
  патрубка Tripo, у правого края крыши висели осколки старого стояка;
- «у цилиндра тоже поехала вся форма и она дырявая» — циклон Tripo был россыпью осколков, после подъёма на 1,24 м
  в sawmill3_raise.py корпус, ноги и старый фланец входа разошлись, сквозь них видно фон;
- «забор сверху не доделан» — под задней фермой Tripo сделал вторую, нижнюю: нижний пояс и обломки раскосов,
  посередине пусто, верхнего пояса нет;
- 16 224 треугольника при бюджете 15 000.

Что сделано:
- циклон (все острова с x > 1,0 выше 0,62 м) удалён целиком; бетонные тумбы под ним оставлены;
- новый циклон — одно тело вращения вокруг (1,62; 0,69): выхлопная труба r 0,17 с открытым верхом (4,50 м),
  купол, обечайка r 0,48 с клёпаным поясом 3,58–3,64 м, конус со швом 3,01 м до горловины 2,04 м и спускная труба
  r 0,075 до бочки; бочка r 0,14 (открытая, с бортиком) на земле под конусом; три ноги 0,09 × 0,09 от тумб к конусу
  (крепление на 2,75 м) с накладками и опорными плитами, между ногами распорки на 1,25 м;
- воздуховод r 0,15 одной трубой (рамка колец переносом, без перекрутов): от выхода на кожухе вверх, вправо под
  крышей на 1,76 м, за край крыши, вверх и в бок циклона на 3,38 м; фланцы на кожухе и на циклоне, два хомута;
- правая продольная балка под крышей (была в старом узле duct без текстуры) построена заново по наклону крыши
  от передней стойки до задней;
- нижняя задняя ферма: обломки раскосов, нижний пояс и подкосы удалены, построена целая: нижний пояс 1,41–1,49 м,
  ровные раскосы «W» в 6 пролётов до нижнего пояса верхней фермы (1,83 м), подкосы от стоек;
- осколки у задней правой стойки (остатки старого стояка) удалены;
- текстура новых деталей — свой атлас из concept.png: циклон проекцией с вида справа (заклёпки, швы), труба —
  кусок воздуховода, балки и ноги — кусок стальной стойки; материал двусторонний;
- Body (Tripo) упрощён Decimate так, чтобы всего вышло ~13 000 треугольников.

Высоты: верх трубы 4,50 м, крыша спереди 2,93 м, сзади 2,44 м — без изменений.
brun.sh sawmill_3_cyclone.py IN.glb OUT.glb [TARGET_TRIS=13000]
"""
import bpy, bmesh, sys, math, os, subprocess, tempfile
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = a[0], a[1]
TARGET = int(a[2]) if len(a) > 2 else 13000
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
CONCEPT = os.path.join(ROOT, 'art/concept/tripo/sawmill_3/concept.png')

# ---------- атлас из concept.png (PIL системного python) ----------
ATLAS = os.path.join(tempfile.gettempdir(), 'sawmill_3_steel.png')
K = 4096 / 1400          # concept.png рисовался в масштабе 1400 при разметке
CY_BOX = (1170, 10, 1380, 530)               # циклон, вид справа (масштаб 1400)
DUCT_BOX = (450 + 280 / K, 300 + 48 / K, 450 + 430 / K, 300 + 162 / K)   # горизонтальный воздуховод
POST_BOX = (450 + 565 / K, 300 + 100 / K, 450 + 635 / K, 300 + 340 / K)  # стальная стойка
DARK_BOX = (320, 495, 480, 590)                # тёмная стенка станка — нутро трубы и бочки
code = f"""
from PIL import Image
im = Image.open({CONCEPT!r}).convert('RGB'); K = {K}
def cr(b): return im.crop(tuple(int(round(v * K)) for v in b))
at = Image.new('RGB', (1024, 1024), (150, 140, 130))
at.paste(cr({CY_BOX}).resize((512, 1024), Image.LANCZOS), (0, 0))
at.paste(cr({DUCT_BOX}).resize((512, 256), Image.LANCZOS), (512, 0))
at.paste(cr({POST_BOX}).resize((512, 512), Image.LANCZOS), (512, 256))
at.paste(cr({DARK_BOX}).resize((512, 256), Image.LANCZOS), (512, 768))
at.save({ATLAS!r})
"""
subprocess.run(['python3', '-c', code], check=True)

def cy_uv(X, Y):      # точка concept (масштаб 1400) -> UV атласа
    return ((X - CY_BOX[0]) / (CY_BOX[2] - CY_BOX[0]) * 0.5, 1 - (Y - CY_BOX[1]) / (CY_BOX[3] - CY_BOX[1]))
def duct_uv(s, t):    # s, t в 0..1
    return (0.5 + 0.5 * (0.02 + 0.96 * s), 1 - (0.04 + 0.60 * t) * 0.25)
def dark_uv(s, t):
    return (0.5 + 0.5 * (0.1 + 0.8 * s), 0.25 * (0.1 + 0.8 * t))
def post_uv(s, t):
    return (0.5 + 0.5 * (0.08 + 0.84 * s), 1 - (0.25 + (0.02 + 0.96 * t) * 0.5))

# ---------- загрузка ----------
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
ob = bpy.data.objects['Body']; root = ob.parent; M = ob.matrix_world; Mi = M.inverted()
old = bpy.data.objects.get('duct')
if old: bpy.data.objects.remove(old)
for mn in ('duct_steel', 'beam_steel'):
    if mn in bpy.data.materials: bpy.data.materials.remove(bpy.data.materials[mn])

bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
seen = set(); isl = []
for v in bm.verts:
    if v in seen: continue
    st = [v]; seen.add(v); comp = []
    while st:
        p = st.pop(); comp.append(p)
        for e in p.link_edges:
            q = e.other_vert(p)
            if q not in seen: seen.add(q); st.append(q)
    W = [M @ p.co for p in comp]
    lo = Vector([min(w[k] for w in W) for k in range(3)]); hi = Vector([max(w[k] for w in W) for k in range(3)])
    isl.append((comp, lo, hi, len({f for p in comp for f in p.link_faces})))

dead = set(); n_cyc = n_deb = n_beam = 0
for comp, lo, hi, nf in isl:
    if lo.x > 1.0 and hi.z > 0.62:                       # циклон, его ноги, старый фланец, осколки у края крыши
        dead.update(comp); n_cyc += 1; continue
    if lo.x > 0.76 and hi.x < 1.30 and lo.y > 0.40 and hi.y < 0.99 and lo.z > 1.15 and hi.z < 2.45 \
            and (lo.y < 0.66 or hi.x > 0.97):           # осколки старого стояка у задней правой стойки
        dead.update(comp); n_deb += 1; continue
    if lo.x > 0.74 and hi.x < 1.06 and lo.y > -0.80 and hi.y < 0.70 and lo.z > 2.15 and hi.z < 2.75 and nf <= 30:
        dead.update(comp); n_beam += 1                  # обрывки правой балки под новой балкой
bmesh.ops.delete(bm, geom=list(dead), context='VERTS')
# нижняя задняя ферма: обломки раскосов, нижний пояс, подкосы
fence = [f for f in bm.faces if (lambda c: -1.79 < c.x < 0.76 and 0.66 < c.y < 0.92 and 1.05 < c.z < 1.815)(M @ f.calc_center_median())]
bmesh.ops.delete(bm, geom=fence, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
print('SAW3 deleted islands: cyclone', n_cyc, 'debris', n_deb, 'beam bits', n_beam, 'fence faces', len(fence))
bm.to_mesh(ob.data); bm.free()

# ---------- упрощение Body ----------
NEW_EST = 2880
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
t0 = tri(ob); ratio = min(1.0, (TARGET - NEW_EST) / t0)
if ratio < 1:
    md = ob.modifiers.new('dec', 'DECIMATE'); md.ratio = ratio; md.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(object=ob, active_object=ob):
        bpy.ops.object.modifier_apply(modifier='dec')
print('SAW3 body', t0, '->', tri(ob), 'ratio', round(ratio, 3))

# ---------- построение новых деталей ----------
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
def face(vs, uvs):
    f = bm.faces.new(vs)
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    return f

def frames(path):
    """Рамки колец переносом без кручения."""
    T = []
    for i in range(len(path)):
        d = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        T.append(d.normalized())
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    a1 = T[0].cross(ref).normalized(); out = []
    for t in T:
        a1 = (a1 - t * a1.dot(t)).normalized(); out.append((a1, t.cross(a1)))
    return out

def tube(path, r, sides, uvf, cap0=True, cap1=True):
    path = [Vector(p) for p in path]; fr = frames(path)
    L = [0.0]
    for i in range(1, len(path)): L.append(L[-1] + (path[i] - path[i - 1]).length)
    rings = []
    for p, (a1, a2) in zip(path, fr):
        rings.append([bm.verts.new(p + (a1 * math.cos(2 * math.pi * k / sides) + a2 * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
    cv = [0.5 + 0.5 * math.cos(2 * math.pi * k / sides) for k in range(sides)]
    for i in range(len(rings) - 1):
        s0, s1 = L[i] / L[-1], L[i + 1] / L[-1]
        for k in range(sides):
            j = (k + 1) % sides
            face((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]), (uvf(s0, cv[k]), uvf(s0, cv[j]), uvf(s1, cv[j]), uvf(s1, cv[k])))
    if cap0: face(list(reversed(rings[0])), [uvf(0.5 + 0.4 * math.cos(2 * math.pi * k / sides), 0.5 + 0.4 * math.sin(2 * math.pi * k / sides)) for k in reversed(range(sides))])
    if cap1: face(rings[-1], [uvf(0.5 + 0.4 * math.cos(2 * math.pi * k / sides), 0.5 + 0.4 * math.sin(2 * math.pi * k / sides)) for k in range(sides)])

def revolve(c, prof, sides, hscale=0.72):
    """prof: [(z, r, Yconcept[, rx])] сверху вниз; UV — проекция вида справа concept (X = ось циклона + rx·sin);
    Y = None — тёмный кусок атласа (нутро)."""
    PX = 90.5 / 0.48; CXc = 1275.5
    rings = []
    for pr in prof:
        z, r, Y = pr[:3]; rx = pr[3] if len(pr) > 3 else r
        if r < 1e-6: rings.append([(bm.verts.new((c.x, c.y, z)), dark_uv(0.5, 0.5) if Y is None else cy_uv(CXc, Y))]); continue
        ring = []
        for k in range(sides):
            ang = 2 * math.pi * k / sides
            v = bm.verts.new((c.x + r * math.cos(ang), c.y + r * math.sin(ang), z))
            ring.append((v, dark_uv(0.5 + 0.4 * math.cos(ang), 0.5 + 0.4 * math.sin(ang)) if Y is None else cy_uv(CXc + hscale * rx * math.sin(ang) * PX, Y)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        if len(A) == 1 and len(B) == 1: continue
        if len(A) == 1:
            for k in range(sides):
                j = (k + 1) % sides; face((A[0][0], B[k][0], B[j][0]), (A[0][1], B[k][1], B[j][1]))
        elif len(B) == 1:
            for k in range(sides):
                j = (k + 1) % sides; face((A[j][0], A[k][0], B[0][0]), (A[j][1], A[k][1], B[0][1]))
        else:
            for k in range(sides):
                j = (k + 1) % sides
                face((A[k][0], B[k][0], B[j][0], A[j][0]), (A[k][1], B[k][1], B[j][1], A[j][1]))

def beam(p0, p1, w, h, up=Vector((0, 0, 1)), uvf=post_uv):
    """Брус прямоугольного сечения w × h от p0 до p1 (h — по направлению up)."""
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized()
    u = (up - d * up.dot(d)).normalized(); s = d.cross(u)
    q = []
    for p in (p0, p1):
        for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            q.append(bm.verts.new(p + s * a_ * w / 2 + u * b_ * h / 2))
    sides_ = ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    for f in sides_: face([q[i] for i in reversed(f)], (uvf(0, 1), uvf(1, 1), uvf(1, 0), uvf(0, 0)))
    face([q[i] for i in (0, 1, 2, 3)], (uvf(0, 0), uvf(1, 0), uvf(1, 0.05), uvf(0, 0.05)))
    face([q[i] for i in (7, 6, 5, 4)], (uvf(0, 0.95), uvf(1, 0.95), uvf(1, 1), uvf(0, 1)))

def catmull(pts, n):
    P = [Vector(p) for p in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out

# --- циклон: тело вращения (Y — строка concept в масштабе 1400) ---
C = Vector((1.60, 0.69, 0))
def rc(z):   # радиус конуса
    if z >= 3.01: return 0.358 + (z - 3.01) / (3.58 - 3.01) * (0.48 - 0.358)
    return 0.138 + (z - 2.16) / (3.01 - 2.16) * (0.358 - 0.138)
PROF = [(4.40, 0.0, None), (4.40, 0.14, None), (4.50, 0.14, 60), (4.50, 0.18, 22), (4.46, 0.18, 26), (4.46, 0.17, 30),
        (4.00, 0.17, 112), (4.00, 0.21, 80, 0.15), (3.94, 0.21, 88, 0.15), (3.94, 0.27, 176, 0.42), (3.88, 0.40, 180, 0.44), (3.82, 0.46, 184, 0.46),
        (3.76, 0.48, 188), (3.645, 0.48, 196), (3.645, 0.505, 197), (3.575, 0.505, 209), (3.575, 0.48, 210),
        (3.30, rc(3.30), 266), (3.02, 0.36, 323), (3.00, 0.358, 327), (2.60, rc(2.60), 300, 0.40), (2.16, 0.138, 318, 0.40),
        (2.16, 0.155, 300, 0.40), (2.04, 0.155, 304, 0.40), (2.04, 0.075, 324, 0.20), (1.95, 0.075, 290, 0.20), (0.40, 0.075, 320, 0.20), (0.40, 0.0, 320)]
revolve(C, PROF, 20)
# бочка (открытая) под конусом
D = Vector((1.60, 0.73, 0))
revolve(D, [(0.33, 0.0, None), (0.33, 0.125, None), (0.43, 0.125, 240, 0.4), (0.43, 0.145, 236, 0.4), (0.40, 0.145, 240, 0.4),
            (0.40, 0.14, 245, 0.4), (0.22, 0.14, 280, 0.4), (0.21, 0.145, 282, 0.4), (0.19, 0.145, 286, 0.4), (0.18, 0.14, 288, 0.4),
            (0.01, 0.14, 320, 0.4), (0.01, 0.0, 320)], 14)
# ноги к тумбам
BASES = [Vector((1.20, 0.91, 0.558)), Vector((1.93, 0.95, 0.553)), Vector((1.33, 0.42, 0.451))]
ZT = 2.75; legs = []
for B in BASES:
    d = Vector((B.x - C.x, B.y - C.y, 0)).normalized()
    top = Vector((C.x, C.y, ZT)) + d * (rc(ZT) + 0.02)
    bot = B + Vector((0, 0, 0.02))
    beam(bot - (top - bot).normalized() * 0.02, top + (top - bot).normalized() * 0.04, 0.09, 0.09, up=d)
    pl = Vector((C.x, C.y, ZT)) + d * (rc(ZT) + 0.005)            # накладка на конус
    beam(pl - Vector((0, 0, 0.11)), pl + Vector((0, 0, 0.11)), 0.15, 0.03, up=d)
    beam(B + Vector((0, 0, -0.005)), B + Vector((0, 0, 0.025)), 0.20, 0.20, up=d)   # опорная плита
    legs.append((bot, top))
def at(seg, z):
    b, t = seg; s = (z - b.z) / (t.z - b.z); return b + (t - b) * s
for i in range(3):                                              # распорки
    p0, p1 = at(legs[i], 1.25), at(legs[(i + 1) % 3], 1.25)
    dd = (p1 - p0).normalized()
    beam(p0 - dd * 0.01, p1 + dd * 0.01, 0.05, 0.07)

# --- воздуховод ---
ENT = Vector((C.x, C.y, 3.38)); RIS = Vector((1.26, -0.12, 0))
dirc = Vector((C.x - RIS.x, C.y - RIS.y, 0)).normalized()
DUCT = [(0.15, 0.02, 1.30), (0.15, 0.02, 1.52), (0.17, 0.02, 1.64), (0.26, 0.0, 1.745), (0.40, -0.02, 1.78), (0.62, -0.05, 1.78),
        (0.95, -0.10, 1.78), (1.16, -0.11, 1.82), (1.26, -0.12, 1.96), (1.26, -0.12, 2.60), (1.26, -0.12, 3.18),
        (1.28, -0.08, 3.32), (1.32, 0.0, 3.38), tuple(ENT - dirc * (rc(3.38) - 0.05))]
path = catmull(DUCT, 3)
tube(path, 0.15, 12, duct_uv)
def ring_at(p, d, r, w):
    d = d.normalized() * w / 2; tube([p - d, p + d], r, 12, duct_uv)
def path_dir(i): return Vector(path[i + 1]) - Vector(path[i - 1])
ring_at(Vector((0.15, 0.02, 1.40)), Vector((0, 0, 1)), 0.19, 0.20)     # фланец на кожухе
tube([Vector((0.13, -0.31, 1.28)), Vector((0.13, -0.31, 1.47))], 0.165, 12, duct_uv)   # заглушка на рваном переднем патрубке Tripo
tube([Vector((0.13, -0.31, 1.47)), Vector((0.13, -0.31, 1.50))], 0.18, 12, duct_uv)
for i in (len(path) * 2 // 5, len(path) * 3 // 5):
    ring_at(Vector(path[i]), path_dir(i), 0.168, 0.05)                  # хомуты
fl = ENT - dirc * (rc(3.38) + 0.02)
ring_at(fl, dirc, 0.20, 0.04)                                           # фланец на циклоне

# --- правая продольная балка по наклону крыши ---
Y0, Y1 = -1.13, 1.02
def Dz(y): return 0.85 + (-0.20 - 0.85) * min(1, max(0, (y - Y0) / (Y1 - Y0)))
def u(y): return 1.98 + (y - Y0) * 0.219
ya, yb = -0.80, 0.70
za, zb = u(ya) + Dz(ya) - 0.045, u(yb) + Dz(yb) - 0.045
beam((0.90, ya, za), (0.90, yb, zb), 0.22, 0.17, up=Vector((0, 0, 1)))

# --- нижняя задняя ферма ---
YF = 0.795; XL, XR = -1.80, 0.77
beam((XL - 0.02, YF, 1.45), (XR + 0.02, YF, 1.45), 0.07, 0.08, up=Vector((0, 0, 1)))       # нижний пояс
N = 6; zb_, zt_ = 1.49, 1.84
xs = [XL + (XR - XL) * i / N for i in range(N + 1)]
for i in range(N):                                                                          # раскосы «W»
    xm = (xs[i] + xs[i + 1]) / 2
    for x0, x1 in ((xs[i], xm), (xs[i + 1], xm)):
        p0 = Vector((x0, YF, zb_ - 0.02)); p1 = Vector((x1, YF, zt_ + 0.02))
        beam(p0, p1, 0.055, 0.06, up=Vector((0, 1, 0)))
for xp, sgn in ((XL, 1), (XR, -1)):                                                         # подкосы от стоек
    beam((xp - sgn * 0.02, YF, 1.16), (xp + sgn * 0.36, YF, 1.43), 0.06, 0.06, up=Vector((0, 1, 0)))

# ---------- объект и материал ----------
me = bpy.data.meshes.new('cyclone'); bm.to_mesh(me); bm.free()
img = bpy.data.images.load(ATLAS); img.pack()
m = bpy.data.materials.new('cyclone_steel'); m.use_backface_culling = False
nt = m.node_tree; bsdf = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
nt.links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Metallic'].default_value = 0.0; bsdf.inputs['Roughness'].default_value = 0.6
me.materials.append(m)
for f in me.polygons: f.use_smooth = False
o = bpy.data.objects.new('cyclone', me); bpy.context.scene.collection.objects.link(o); o.parent = root
o.matrix_parent_inverse = root.matrix_world.inverted()
# гладкие тела вращения и трубы: сглаживание по углу
with bpy.context.temp_override(object=o, active_object=o, selected_editable_objects=[o]):
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
for mm in bpy.data.materials: mm.use_backface_culling = False
total = tri(ob) + tri(o)
Wv = [M @ v.co for v in ob.data.vertices] + [o.matrix_world @ v.co for v in me.vertices]
print('SAW3 tris', tri(ob), '+', tri(o), '=', total, 'height', round(max(w.z for w in Wv), 3),
      'x', round(min(w.x for w in Wv), 3), round(max(w.x for w in Wv), 3), 'y', round(min(w.y for w in Wv), 3), round(max(w.y for w in Wv), 3))
Wn = [o.matrix_world @ v.co for v in me.vertices]
print('SAW3 new bbox', [round(min(w[k] for w in Wn), 3) for k in range(3)], [round(max(w[k] for w in Wn), 3) for k in range(3)])
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')

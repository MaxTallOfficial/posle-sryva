"""Столб у верстака: ствол, подкос, хомуты и антенна заново (замечание пользователя 2026-12-10: «Дырявая модель»).
art/source/lib/brun.sh art/source/tripo/yard_pole_rebuild.py ВХОД ВЫХОД
ВХОД — yard_pole.glb после close_gap.py и yard_pole_box.py.

Что было не так: Tripo разрезал всю модель крестом (x 0,322, y −0,136), close_gap.py сдвинул четыре половины вместе,
но каждая осталась открытой оболочкой — ствол превратился в ~200 островов-лоскутов со щелями по швам на всю высоту,
внутренние стенки разреза светились насквозь; на месте старого щитка (yard_pole_box.py) — заплата-кольцо с рваными
лохмотьями коры по краям. Подкос тоже распался на половины. Антенны с огоньком в модели не было вовсе (её съел Tripo),
`mast_light` стоял на углу солнечной панели.

Что сделано (всё чистой геометрией):
- ствол: все острова ствола (≥ 85 % вершин ближе 0,31 м к оси) и всё глубже 0,24 м от оси сняты; новый цельный
  цилиндр 16 граней, ось (0,335; −0,155), z 0…7,12, радиус 0,275 у земли → 0,25 у макушки, лёгкая неровность,
  комель чуть шире, макушка с фаской и крышкой. Кора — материал `pole_bark`: вырезка столба с вида сзади на concept.png
  (x 997…1093, y 2690…3410, ≈3,2 м ствола), UV туда-обратно по кругу (4 прохода) и по высоте — без швов
  (UV на лоскуты родного атласа дал пёструю «клетку» — отказался);
- подкос: старый снят, новый цилиндр 12 граней по оси родного (низ (0,685; 0,855; 0), направление
  (−0,119; −0,321; 0,939)), радиус 0,2 → 0,175, торец утоплен в стволе, низ срезан по земле; кора та же;
- щиток: родной (две половины, шов, иглы-осколки на углах) снят; новый корпус x 0,03…0,67, y −0,835…−0,32 (задняя
  часть в стволе), z 0,86…1,82 и дверца-накладка; материал `box` — вырезки щитка из concept.png (лицо с дверью
  955…1132 × 1102…1392, дверь 977…1115 × 1127…1377, боковина 2902…2980 × 1090…1375);
- хомуты: два обруча щитка, обруч ствола над подкосом и обруч на подкосе — стальные полосы, фактура — UV на
  боковину родного щитка в атласе Tripo;
- кронштейн фонаря: его опора была частью острова ствола и ушла вместе с ним, рваный конец рукава висел в 7 см
  от ствола — конец срезан, стальная втулка до ствола и фланец; рупор: рваная опорная пластина снята, фланец и стержень;
- над макушкой мятый родной крепёж панели прикрыт стальной планкой антенны (сам крепёж — часть панели, не трогал);
- антенна: стальная втулка на макушке, тонкий штырь 0,56 м, воротник и янтарный колпак огонька (не горит);
  материал `antenna` — вырезка из concept.png (x 1036…1049, y 42…260);
- вся модель затем ×(7,5 / верх) = ×0,9357 — высота снова 7,5 м по записи; щиток теперь 0,81–1,70 м;
  точки use, panel, lamp, radio_src — прежние ×масштаб, mast_light — середина янтарного колпака.
Треугольников 4192 из 5000. Узла `door` (дверца щитка) в модели не было и нет.
"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

a = sys.argv[sys.argv.index('--') + 1:]
CONCEPT = '/Users/maxtall/Farm/art/concept/tripo/yard_pole/concept.png'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
ob = bpy.data.objects['Body']; root = ob.parent
PTS = {o.name: o.matrix_world.translation.copy() for o in bpy.data.objects if o.type == 'EMPTY' and o is not root}
ob.data.transform(ob.matrix_world); ob.matrix_world = Matrix(); ob.parent = None
MAT = ob.data.materials[0]; MAT.use_backface_culling = False
img = [n.image for n in MAT.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0]
W, H = img.size; PX = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(PX); PX = PX.reshape(H, W, 4)

bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active

AX, AY = 0.335, -0.155
ZT = 7.12
def rT(c): return math.hypot(c.x - AX, c.y - AY)
BF = Vector((0.685, 0.855, 0.0)); BD = Vector((-0.119, -0.321, 0.939)).normalized()
BT0, BT1 = 0.0, 2.95                       # параметр по оси подкоса (длина), 2,95 → торец внутри ствола
def bpar(c): return (c - BF).dot(BD)
def bdist(c): t = bpar(c); return (c - (BF + BD * t)).length

def islands():
    seen = set(); out = []
    for f in bm.faces:
        if f in seen: continue
        st = [f]; seen.add(f); comp = []
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in seen: seen.add(h); st.append(h)
        out.append(comp)
    return out

# ---------- источники текстуры ----------
class Src:
    def __init__(self, faces, name):
        self.V = []; self.uv = []; T = []
        for f in faces:
            L = f.loops
            for i in range(1, len(L) - 1):
                k0 = len(self.V)
                for l in (L[0], L[i], L[i + 1]): self.V.append(l.vert.co.copy()); self.uv.append(Vector((l[uvl].uv.x, l[uvl].uv.y, 0)))
                T.append((k0, k0 + 1, k0 + 2))
        print('SRC', name, len(T)); assert T, name
        self.tree = BVHTree.FromPolygons(self.V, T)
    def tri(self, p):
        i = self.tree.find_nearest(p)[2]
        return [self.V[3 * i + k] for k in range(3)], [self.uv[3 * i + k] for k in range(3)]

def texture(faces, src, mapfn):
    for g in faces:
        c = sum((v.co for v in g.verts), Vector()) / len(g.verts)
        P, U = src.tri(mapfn(c, c))
        for l in g.loops:
            q = barycentric_transform(mapfn(l.vert.co, c), P[0], P[1], P[2], U[0], U[1], U[2])
            l[uvl].uv = (q.x, q.y)

isl = islands()
trunk_isl = set()
for comp in isl:
    P = [v.co for f in comp for v in f.verts]
    if sum(1 for p in P if rT(p) < 0.31) / len(P) >= 0.85 and max(p.z for p in P) < ZT + 0.06: trunk_isl.update(comp)

# сталь: правая боковина щитка
side = [f for f in bm.faces if f.normal.x > 0.8 and f.calc_center_median().x > 0.62 and f.calc_center_median().y < -0.45
        and 0.9 < f.calc_center_median().z < 1.8]
S_STEEL = Src(side, 'steel')
SV = [v.co for f in side for v in f.verts]
SY0, SY1 = min(c.y for c in SV) + 0.03, max(c.y for c in SV) - 0.03
SZ0, SZ1 = min(c.z for c in SV) + 0.03, max(c.z for c in SV) - 0.03
SX = sum(c.x for c in SV) / len(SV)
print('steel side y', round(SY0, 3), round(SY1, 3), 'z', round(SZ0, 3), round(SZ1, 3))
bx = [v.co for v in bm.verts if v.co.y < -0.45 and 0.5 < v.co.z < 2.2]
BOX0, BOX1 = min(c.z for c in bx), max(c.z for c in bx)
print('box z', round(BOX0, 3), round(BOX1, 3))

# щиток: родные грани — две половины с осколками по шву и иглами на углах; снимаются, корпус строится заново
def in_box(c): return BOX0 - 0.03 < c.z < BOX1 + 0.03 and -0.03 < c.x < 0.73 and c.y < -0.25
box_old = [f for f in bm.faces if f not in trunk_isl and in_box(f.calc_center_median())]

# ---------- снос ----------
kill = set(trunk_isl) | set(box_old)
for f in bm.faces:
    c = f.calc_center_median()
    if c.z < ZT + 0.03 and rT(c) < 0.24: kill.add(f)                                   # всё внутри ствола
    if c.x > AX + 0.1 and 5.3 < c.z < 6.05 and -0.5 < c.y < 0.05 and rT(c) < 0.37: kill.add(f)   # рваная пластина рупора
    if c.x < AX - 0.15 and 4.55 < c.z < 5.05 and -0.4 < c.y < 0.05 and rT(c) < 0.47: kill.add(f)  # рваный конец рукава фонаря
    if c.y > -0.1 and c.z < 2.9 and rT(c) < 0.34: kill.add(f)                            # осколки между стволом и подкосом
    if c.y > -0.2 and c.z < 2.9 and bdist(c) < 0.31 and bpar(c) < BT1 + 0.2: kill.add(f)  # подкос и его хомут
# мелкие лоскуты коры у ствола, оставшиеся вне островов ствола
for comp in isl:
    if len(comp) < 40 and not (set(comp) <= kill):
        P = [v.co for f in comp for v in f.verts]
        if all(rT(p) < 0.33 for p in P) and max(p.z for p in P) < ZT + 0.03: kill.update(comp)
    elif len(comp) < 60 and not (set(comp) <= kill):                 # лоскут у подкоса за стволом
        P = [v.co for f in comp for v in f.verts]
        if sum(1 for p in P if rT(p) < 0.36) / len(P) >= 0.9 and max(p.z for p in P) < ZT + 0.03: kill.update(comp)
    if len(comp) < 30:                                                # осколки старого крепления над макушкой
        P = [v.co for f in comp for v in f.verts]
        if all(rT(p) < 0.2 for p in P) and min(p.z for p in P) > ZT - 0.25: kill.update(comp)
print('KILL', len(kill), 'of', len(bm.faces))
bmesh.ops.delete(bm, geom=list(kill), context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

# ---------- материалы-вырезки из concept.png ----------
cimg = bpy.data.images.load(CONCEPT); CW, CH = cimg.size
CP = np.empty(CW * CH * 4, np.float32); cimg.pixels.foreach_get(CP); CP = CP.reshape(CH, CW, 4)
def cut(x0, x1, y0, y1, w, h):
    """кусок картинки (пиксели, y сверху) → w × h, билинейно; строка 0 — низ (как у Blender)"""
    c = CP[CH - y1:CH - y0, x0:x1, :3]
    ys = np.linspace(0, c.shape[0] - 1, h); xs = np.linspace(0, c.shape[1] - 1, w)
    y0i = np.floor(ys).astype(int); x0i = np.floor(xs).astype(int)
    y1i = np.minimum(y0i + 1, c.shape[0] - 1); x1i = np.minimum(x0i + 1, c.shape[1] - 1)
    fy = (ys - y0i)[:, None, None]; fx = (xs - x0i)[None, :, None]
    o = (c[y0i][:, x0i] * (1 - fx) + c[y0i][:, x1i] * fx) * (1 - fy) + (c[y1i][:, x0i] * (1 - fx) + c[y1i][:, x1i] * fx) * fy
    return np.concatenate([o, np.ones((h, w, 1), np.float32)], axis=2).astype(np.float32)
def newmat(name, px, metal):
    im = bpy.data.images.new(name, px.shape[1], px.shape[0], alpha=False)
    im.pixels.foreach_set(px.ravel()); im.file_format = 'PNG'; im.pack()
    m = bpy.data.materials.new(name); m.use_backface_culling = False
    nt = m.node_tree; bsdf = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im; nt.links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = metal; bsdf.inputs['Roughness'].default_value = 0.6 if metal < 0.1 else 0.5
    ob.data.materials.append(m); return len(ob.data.materials) - 1
# кора: столб на виде сзади, чистый отрезок между кронштейном панели и хомутом подкоса (≈3,2 м ствола)
BX0, BX1, BY0, BY1 = 997, 1093, 2690, 3410
BMI = newmat('pole_bark', cut(BX0, BX1, BY0, BY1, 128, 1024), 0.0)
BARK_M = 3.2                                                     # метров ствола на высоту вырезки
# антенна: штырь, воротник и янтарный колпак на виде спереди
X0c, X1c, Y0c, Y1c = 1036, 1049, 42, 260
AMI = newmat('antenna', cut(X0c, X1c, Y0c, Y1c, 32, 512), 0.3)
# щиток: лицо со стороны двери (вид спереди) и боковина (вид сбоку) рядом в одной картинке
FR = (955, 1132, 1102, 1392); DR = (977, 1115, 1127, 1377); SR = (2902, 2980, 1090, 1375)
BXMI = newmat('box', np.concatenate([cut(*FR, 256, 416), cut(*SR, 128, 416)], axis=1), 0.2)
del CP; bpy.data.images.remove(cimg)
def pingpong(x):  # 0→1→0 → без шва ни по кругу, ни по высоте
    x = x % 2.0; return x if x <= 1.0 else 2.0 - x
def bark_uv(faces, ang_of, len_of, per_turn=4):
    """u — по кругу (два прохода туда-обратно через середину вырезки), v — по длине, туда-обратно каждые BARK_M"""
    for f in faces:
        f.material_index = BMI
        angs = [ang_of(l.vert.co) for l in f.loops]
        ok = [x for x in angs if x is not None]; base = ok[0]
        angs = [x if x is not None else base + ((sum(((y - base + math.pi) % (2 * math.pi) - math.pi) for y in ok) / len(ok)))
                for x in angs]
        for l, an in zip(f.loops, angs):
            d = (an - base + math.pi) % (2 * math.pi) - math.pi; an = base + d
            t = an / (2 * math.pi) * per_turn
            u = 0.12 + 0.76 * pingpong(t); v = pingpong(len_of(l.vert.co) / BARK_M)
            l[uvl].uv = (u, v)

# ---------- построение ----------
def sweep(rings, closed, out, mi=0, smooth=True):
    for i in range(len(rings) - 1):
        n = len(rings[i])
        for k in range(n if closed else n - 1):
            j = (k + 1) % n
            f = bm.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k])); f.material_index = mi; f.smooth = smooth; out.append(f)

def fan(ring, cen, out, mi=0, rev=False):
    n = len(ring)
    for k in range(n):
        vs = (ring[k], ring[(k + 1) % n], cen) if not rev else (ring[(k + 1) % n], ring[k], cen)
        f = bm.faces.new(vs); f.material_index = mi; f.smooth = True; out.append(f)

# ствол
N = 16
def RT(z): return 0.275 - 0.025 * z / ZT
def bump(k, z): return 0.006 * math.sin(3 * 2 * math.pi * k / N + z * 1.3) + 0.004 * math.sin(7 * 2 * math.pi * k / N - z * 2.1 + 1.0)
zs = [0.0, 0.05] + [0.05 + (ZT - 0.08) * i / 34 for i in range(1, 35)] + [ZT]
rings = []
for z in zs:
    extra = 0.012 if z < 0.01 else 0.005 if z < 0.06 else 0.0
    if z >= ZT - 1e-6: extra = -0.018
    rings.append([bm.verts.new((AX + math.cos(2 * math.pi * k / N) * (RT(z) + extra + bump(k, z)),
                                AY + math.sin(2 * math.pi * k / N) * (RT(z) + extra + bump(k, z)), z)) for k in range(N)])
shaft = []; sweep(rings, True, shaft)
cap = []; fan(rings[-1], bm.verts.new((AX, AY, ZT + 0.012)), cap)
bot = bm.faces.new(list(reversed(rings[0]))); shaft.append(bot)
TANG = lambda p: None if math.hypot(p.x - AX, p.y - AY) < 1e-4 else math.atan2(p.y - AY, p.x - AX) % (2 * math.pi)
bark_uv(shaft, TANG, lambda p: p.z)
bark_uv(cap, TANG, lambda p: ZT + 0.3 * math.hypot(p.x - AX, p.y - AY))     # крышка — кора, сходящаяся к центру

# подкос
NB = 12
def frame(dv):
    u = dv.cross(Vector((0, 0, 1))).normalized(); w = dv.cross(u).normalized(); return u, w
BU, BW = frame(BD)
def RB(t): return 0.20 - 0.025 * t / BT1
tsb = [0.0] + [BT1 * i / 13 for i in range(1, 14)]
brings = []
for t in tsb:
    ring = []
    for k in range(NB):
        ang = 2 * math.pi * k / NB; r = RB(t) + 0.004 * math.sin(3 * ang + t * 2.0)
        p = BF + BD * t + (BU * math.cos(ang) + BW * math.sin(ang)) * r
        ring.append(p)
    if t == 0.0: ring = [p - BD * (p.z / BD.z) for p in ring]     # срез по земле
    brings.append([bm.verts.new(p) for p in ring])
brace = []; sweep(brings, True, brace)
fan(brings[-1], bm.verts.new(BF + BD * (BT1 + 0.02)), brace)
brace.append(bm.faces.new(list(reversed(brings[0]))))
def BANG(p):
    d = p - (BF + BD * bpar(p)); return None if d.length < 1e-4 else math.atan2(d.dot(BW), d.dot(BU)) % (2 * math.pi)
bark_uv(brace, BANG, lambda p: 1.1 + bpar(p))

# стальные обручи: rad(z) — радиус поверхности, по которой идёт обруч
steel = []
def band(center, axis, rad_fn, h=0.05, th=0.012, n=16):
    u, w = frame(axis) if abs(axis.z) < 0.999 else (Vector((1, 0, 0)), Vector((0, 1, 0)))
    rs = []
    for dz, dr in ((-h / 2, -0.004), (-h / 2, th), (h / 2, th), (h / 2, -0.004)):
        ring = []
        for k in range(n):
            ang = 2 * math.pi * k / n; r = rad_fn(ang) + dr
            ring.append(bm.verts.new(center + axis * dz + (u * math.cos(ang) + w * math.sin(ang)) * r))
        rs.append(ring)
    fs = []; sweep(rs + [rs[0]], True, fs, smooth=False)
    for f in fs: f.smooth = True
    steel.extend(fs); return fs
for zb in (BOX0 + 0.11, BOX1 - 0.11, 2.42):
    band(Vector((AX, AY, zb)), Vector((0, 0, 1)), lambda ang, zb=zb: RT(zb) + 0.006 + 0.01, h=0.055)
band(BF + BD * 1.0, BD, lambda ang: RB(1.0) + 0.006, h=0.06, n=12)
# щиток заново: корпус и дверца-накладка, фактура — вырезка щитка из concept.png (материал box)
BX = (0.03, 0.67); BYF, BYB = -0.835, -0.32; BZ = (BOX0 + 0.02, BOX1 - 0.02)
boxf = []
def gridbox(lo, hi, step, skip=()):
    lo, hi = Vector(lo), Vector(hi)
    n = [max(1, round((hi[i] - lo[i]) / step)) for i in range(3)]
    def P(i, j, k): return Vector((lo.x + (hi.x - lo.x) * i / n[0], lo.y + (hi.y - lo.y) * j / n[1], lo.z + (hi.z - lo.z) * k / n[2]))
    V = {}
    def gv(i, j, k):
        if (i, j, k) not in V: V[(i, j, k)] = bm.verts.new(P(i, j, k))
        return V[(i, j, k)]
    sides = {'-y': [(i, 0, k) for i in range(n[0]) for k in range(n[2])], '+y': [(i, n[1], k) for i in range(n[0]) for k in range(n[2])],
             '-x': [(0, j, k) for j in range(n[1]) for k in range(n[2])], '+x': [(n[0], j, k) for j in range(n[1]) for k in range(n[2])],
             '-z': [(i, j, 0) for i in range(n[0]) for j in range(n[1])], '+z': [(i, j, n[2]) for i in range(n[0]) for j in range(n[1])]}
    fs = []
    for sd, cells in sides.items():
        if sd in skip: continue
        for (i, j, k) in cells:
            if sd in ('-y', '+y'): q = [gv(i, j, k), gv(i + 1, j, k), gv(i + 1, j, k + 1), gv(i, j, k + 1)]
            elif sd in ('-x', '+x'): q = [gv(i, j, k), gv(i, j + 1, k), gv(i, j + 1, k + 1), gv(i, j, k + 1)]
            else: q = [gv(i, j, k), gv(i + 1, j, k), gv(i + 1, j + 1, k), gv(i, j + 1, k)]
            if sd in ('+y', '-x', '-z'): q = q[::-1]
            f = bm.faces.new(q); f.smooth = False; fs.append(f)
    return fs
boxf += gridbox((BX[0], BYF, BZ[0]), (BX[1], BYB, BZ[1]), 2.0, skip=('+y',)); nbody = len(boxf)
boxf += gridbox((BX[0] + 0.05, BYF - 0.025, BZ[0] + 0.05), (BX[1] - 0.05, BYF + 0.01, BZ[1] - 0.05), 2.0, skip=('+y',))
bm.normal_update()
# UV: лицо → левая часть картинки (корпус — вся вырезка, дверца — её дверь), бока, верх и низ → боковина
def fu(px): return (px - FR[0]) / (FR[1] - FR[0]) * (256 / 384)
def fv(py): return 1 - (py - FR[2]) / (FR[3] - FR[2])
door_lo, door_hi = Vector((BX[0] + 0.05, 0, BZ[0] + 0.05)), Vector((BX[1] - 0.05, 0, BZ[1] - 0.05))
for gi, g in enumerate(boxf):
    g.material_index = BXMI; n = g.normal; door = gi >= nbody
    for l in g.loops:
        p = l.vert.co
        if abs(n.y) > 0.7:
            if door:
                tx = (p.x - door_lo.x) / (door_hi.x - door_lo.x); tz = (p.z - door_lo.z) / (door_hi.z - door_lo.z)
                u = fu(DR[0] + (DR[1] - DR[0]) * tx); v = fv(DR[3] - (DR[3] - DR[2]) * tz)
            else:
                u = (p.x - BX[0]) / (BX[1] - BX[0]) * (256 / 384); v = (p.z - BZ[0]) / (BZ[1] - BZ[0])
        elif abs(n.x) > 0.7:
            u = (256 + 128 * min(max((p.y - BYF + 0.03) / (BYB - BYF + 0.03), 0), 1)) / 384; v = (p.z - BZ[0]) / (BZ[1] - BZ[0])
            if door: u = (256 + 6) / 384
        else:   # верх, низ: полоса боковины у края
            u = (256 + 128 * min(max((p.y - BYF + 0.03) / (BYB - BYF + 0.03), 0), 1)) / 384
            v = 0.88 if n.z > 0 else 0.12
        l[uvl].uv = (min(max(u, 0.002), 0.998), min(max(v, 0.002), 0.998))

# кронштейн фонаря: родной конец рукава висел в 7 см от ствола (его опора была частью острова ствола) —
# втулка поверх рваного конца рукава до ствола и фланец на стволе
def tube(p0, p1, r0, r1, n=12, cap0=True):
    dv = (p1 - p0).normalized(); u, w = frame(dv)
    R0 = [bm.verts.new(p0 + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * r0) for k in range(n)]
    R1 = [bm.verts.new(p1 + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * r1) for k in range(n)]
    fs = []; sweep([R0, R1], True, fs)
    if cap0: f = bm.faces.new(list(reversed(R0))); fs.append(f)
    f = bm.faces.new(R1); fs.append(f); steel.extend(fs); return fs
ARM0 = Vector((-0.20, -0.205, 4.905)); ARM1 = Vector((AX - RT(4.76) + 0.02, -0.17, 4.76))   # к поверхности ствола
tube(ARM0, ARM1, 0.085, 0.085)
fl = (ARM1 - ARM0).normalized(); fl.z = 0; fl.normalize()
tube(ARM1 - fl * 0.035, ARM1 + fl * 0.06, 0.13, 0.13, n=14)                  # фланец, задняя половина в стволе
# рупор: опорная пластина кронштейна была половиной острова ствола — рваный край; фланец поверх
HD = Vector((0.72 - AX, -0.21 - AY, 0)).normalized(); ZH = 5.63
HC = Vector((AX, AY, ZH)) + HD * (RT(ZH) - 0.02)
tube(HC - HD * 0.03, HC + HD * 0.06, 0.13, 0.13, n=14)
tube(HC + HD * 0.06, HC + HD * 0.19, 0.06, 0.06, n=12)                       # стержень к стакану рупора
# стальная планка антенны за штырём: прикрывает мятый родной крепёж панели над макушкой
pl = gridbox((AX - 0.1, -0.06, ZT - 0.04), (AX + 0.1, -0.035, ZT + 0.3), 0.08)
for f in pl: f.smooth = False
steel.extend(pl)
def m_steel(p, c):  # развёртка обруча на боковину щитка
    th = (math.atan2(p.y - AY, p.x - AX) / (2 * math.pi)) % 1.0
    return Vector((SX, SY0 + (SY1 - SY0) * th, SZ0 + (SZ1 - SZ0) * ((p.z * 7.3) % 1.0)))
texture(steel, S_STEEL, m_steel)

def vrow(py): return 1.0 - (py - Y0c) / (Y1c - Y0c)               # строка картинки → v
ant = []
NA = 8
AXa, AYa = AX + 0.02, AY + 0.07                                  # за панелью, ближе к задней стороне
prof = [  # (z от макушки ствола, радиус, строка картинки)
    (-0.10, 0.045, 108), (0.10, 0.045, 104), (0.10, 0.016, 116), (0.66, 0.014, 200), (0.66, 0.040, 104),
    (0.72, 0.040, 92), (0.72, 0.034, 88), (0.84, 0.034, 62), (0.88, 0.024, 50)]
APEX = (0.895, 47)
arings = []
for dz, r, row in prof:
    arings.append(([bm.verts.new((AXa + math.cos(2 * math.pi * k / NA) * r, AYa + math.sin(2 * math.pi * k / NA) * r, ZT + dz))
                    for k in range(NA)], row))
afs = []
for i in range(len(arings) - 1):
    (r0, v0), (r1, v1) = arings[i], arings[i + 1]
    for k in range(NA):
        j = (k + 1) % NA
        f = bm.faces.new((r0[k], r0[j], r1[j], r1[k])); f.material_index = AMI; f.smooth = True
        for l, (uu, vv) in zip(f.loops, ((0.15 + 0.7 * k / NA, vrow(v0)), (0.15 + 0.7 * (k + 1) / NA, vrow(v0)),
                                         (0.15 + 0.7 * (k + 1) / NA, vrow(v1)), (0.15 + 0.7 * k / NA, vrow(v1)))):
            l[uvl].uv = (uu, vv)
        afs.append(f)
apex = bm.verts.new((AXa, AYa, ZT + APEX[0])); rl, vl = arings[-1]
for k in range(NA):
    j = (k + 1) % NA
    f = bm.faces.new((rl[k], rl[j], apex)); f.material_index = AMI; f.smooth = True
    for l, (uu, vv) in zip(f.loops, ((0.15 + 0.7 * k / NA, vrow(vl)), (0.15 + 0.7 * (k + 1) / NA, vrow(vl)), (0.5, vrow(APEX[1])))):
        l[uvl].uv = (uu, vv)
    afs.append(f)
f = bm.faces.new(list(reversed(arings[0][0]))); f.material_index = AMI
for l in f.loops: l[uvl].uv = (0.5, vrow(108))

bm.normal_update()
bm.to_mesh(ob.data); bm.free(); ob.data.update()

# ---------- масштаб и точки ----------
S = 7.5 / max(v.co.z for v in ob.data.vertices)
ob.data.transform(Matrix.Scale(S, 4)); print('SCALE', round(S, 4))
ob.parent = root
P = {n: PTS[n] * S for n in ('use', 'panel', 'lamp', 'radio_src') if n in PTS}
P['use'] = Vector((P['use'].x, PTS['use'].y, 0.0))
P['mast_light'] = Vector((AXa, AYa, ZT + 0.78)) * S
for n, loc in P.items():
    o = bpy.data.objects[n]; o.parent = root; o.matrix_world = Matrix.Translation(loc)
    print('POINT', n, [round(x, 3) for x in loc])
for m in ob.data.materials: m.use_backface_culling = False
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
print('TRIS', sum(len(p.vertices) - 2 for p in ob.data.polygons))

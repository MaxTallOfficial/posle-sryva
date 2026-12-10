"""Сборочный стенд 4 (assembly_rig_4): узлы под анимацию, пятая плата в щитке, кнопка пульта без красного, точки, размер.

Что было (2026-12-11, сразу после Tripo и finish.py): одна сетка 14 960 тр.; размер 5,5 × 3,69 × 4,36 (с вывеской),
крыша наклонена вправо на 0,12 м; в щитке четыре платы слитным пятном; нижняя кнопка обоих пультов красно-рыжая;
тали, тележки, крюки, штурвал гермодвери и рука срослись с остальным; точек нет.
Что сделано:
- размер: глубина 3,69 → 3,9 (растяжение по Y), крыша выровнена (верх 4,2 по всей ширине); вывеску в размерах не считаем;
- щиток: пять новых зелёных плат в один ряд поверх старого пятна; рисунок платы — вырезка с concept.png,
  дорисована в свободный угол атласа Tripo (новой карты нет);
- нижняя кнопка пультов обеих талей — серая, как две верхние (перекраска пикселей атласа);
- узлы: trolley → hoist → hook (правый пролёт, первый слот), trolley_2 → hoist_2 → hook_2 (левый),
  hermo_wheel (ось X, центр штурвала), arm_1 (поворот на тумбе, ось Z) → arm_2 (локоть, ось Y) → arm_3 (ось Y);
  все срезы закрыты заплатами цвета соседней поверхности;
- точки: core_socket / core_socket_2 (в мягких ящиках на столе: правый / левый), slot_1 / slot_2 и fx_weld (на крюках),
  use (за столом), ready (передний край левого пролёта), bubble (над крышей).
brun.sh assembly_rig_4_fix.py IN.glb OUT.glb [debug]   (IN — выход finish.py)
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, empty, set_body, cap, cut, take, check_open
from worker_kit import boxpart, bbox, report_open, strays
from tools8a_kit import tex_image, tex_pixels, raster, save_tex, decimate_to
from fix_kit import finish, TRIPO

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; DEBUG = len(a) > 2
ID = 'assembly_rig_4'
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
img = tex_image(mat); TW, TH = img.size; px = tex_pixels(img).copy()
uvl = bm.loops.layers.uv.active

# ---------------------------------------------------------------- крыша ровно: правый край ниже левого на 0,12 м
KR = 0.023
for v in bm.verts:
    if v.co.z > 3.8: v.co.z += KR * v.co.x * min((v.co.z - 3.8) / 0.3, 1.0)

# ---------------------------------------------------------------- нижняя кнопка пультов: красная → серая
from split_kit import UVSource
uvs = UVSource(bm)
for bx in (-0.79, 1.53):
    # центр кнопки на лицевой поверхности пульта (луч спереди) → UV; круг радиусом 4,5 см в текселях
    t0 = BVHTree.FromBMesh(bm); hp = t0.ray_cast(Vector((bx, -1.5, 2.04)), Vector((0, 1, 0)), 2.0)[0]
    u0 = np.array(uvs.at(hp)); du = np.array(uvs.at(hp + Vector((0.03, 0, 0)))) - u0; dv = np.array(uvs.at(hp + Vector((0, 0, 0.03)))) - u0
    rpx = 0.045 / 0.03 * max(np.hypot(du[0] * TW, du[1] * TH), np.hypot(dv[0] * TW, dv[1] * TH))
    cx, cy = u0[0] * TW, u0[1] * TH
    # копия средней (серой) кнопки того же пульта: её центр на 0,11 м выше, сдвиг в текселях
    hm = t0.ray_cast(Vector((bx, -1.5, 2.15)), Vector((0, 1, 0)), 2.0)[0]; um = np.array(uvs.at(hm))
    ox, oy = int(round((um[0] - u0[0]) * TW)), int(round((um[1] - u0[1]) * TH))
    yy, xx = np.ogrid[0:TH, 0:TW]
    m = (xx - cx) ** 2 + (yy - cy) ** 2 < rpx ** 2
    Y_, X_ = np.nonzero(m); src = px[Y_ + oy, X_ + ox]
    red = (px[Y_, X_, 0] - px[Y_, X_, 1] > 0.03) & (px[Y_, X_, 1] - px[Y_, X_, 2] < 0.2)   # всё не жёлтое в круге кнопки
    px[Y_, X_, :3] = src[:, :3]                      # кнопка целиком — копия средней
    print('BUTTON', bx, 'hit', [round(t, 3) for t in hp], 'uv', u0.round(4), 'r px', round(rpx, 1), 'texels', int(m.sum()), 'recoloured', int(red.sum()), 'offset', ox, oy)

# ---------------------------------------------------------------- тали: крюк → таль (корпус, цепь, пульт) → тележка
def beam_front(x):
    """передняя стенка балки у x (y), по граням, смотрящим вперёд, рядом с x, но вне талей"""
    F = [f.calc_center_median() for f in bm.faces if f.normal.y < -0.85 and 3.36 < f.calc_center_median().z < 3.7
         and 0.4 < abs(f.calc_center_median().x - x) < 0.8 and -0.85 < f.calc_center_median().y < -0.4]
    return float(np.median([c.y for c in F]))

HO = {  # имя суффикса: (ось тали x, крюк x0, x1, z0, z1)
    '':   (1.33, 1.10, 1.42, 1.85, 2.12),
    '_2': (-1.00, -1.28, -0.91, 1.75, 2.13),
}
PARTS = {}; PIV = {}
for sfx, (xc, hx0, hx1, hz0, hz1) in HO.items():
    hook = boxpart(bm, (hx0, -0.75, hz0), (hx1, 0.02, hz1), 'XZ', 'hook' + sfx, docap=False)
    hoist = boxpart(bm, (xc - 0.40, -0.85, 1.7), (xc + 0.40, 0.08, 3.28), 'Z', 'hoist' + sfx, docap=False)
    yb = beam_front(xc); print('BEAM front y', sfx, round(yb, 3))
    tr = boxpart(bm, (xc - 0.36, -1.0, 3.28), (xc + 0.36, yb - 0.006, 3.86), 'xXYZ', 'trolley' + sfx, docap=False)
    PARTS['hook' + sfx] = hook; PARTS['hoist' + sfx] = hoist; PARTS['trolley' + sfx] = tr
    l, h = bbox(hook); PIV['hook' + sfx] = Vector(((l.x + h.x) / 2, (l.y + h.y) / 2, hz1))
    l, h = bbox(hoist); PIV['hoist' + sfx] = Vector(((l.x + h.x) / 2, (l.y + h.y) / 2, 3.28))
    PIV['trolley' + sfx] = Vector((xc, yb, 3.28))

# ---------------------------------------------------------------- штурвал гермодвери (на правой грани, ось X)
WC = Vector((0.0, 0.34, 1.84)); WR = 0.48
t0 = BVHTree.FromBMesh(bm); RX = []
for k in range(24):
    an = 2 * math.pi * k / 24
    for r in (0.56, 0.64, 0.72):
        h = t0.ray_cast(Vector((1.2, WC.y + r * math.cos(an), WC.z + r * math.sin(an))), Vector((-1, 0, 0)), 1.5)
        if h[0]: RX.append(h[0].x)
XD = float(np.median(RX)); print('DOOR face x', round(XD, 3), np.percentile(RX, [10, 90]).round(3))
near_w = lambda c: math.hypot(c.y - WC.y, c.z - WC.z) < WR + 0.06 and XD - 0.05 < c.x < 0.6
cut(bm, (XD + 0.012, 0, 0), (1, 0, 0), near_w)
wheel = take(bm, lambda c, f: c.x > XD + 0.012 and c.x < 0.6 and math.hypot(c.y - WC.y, c.z - WC.z) < WR)
l, h = bbox(wheel); WC = Vector((XD, (l.y + h.y) / 2, (l.z + h.z) / 2)); print('WHEEL', len(wheel.faces), l, h)
PARTS['hermo_wheel'] = wheel; PIV['hermo_wheel'] = WC

# ---------------------------------------------------------------- рука: тумба | звено 1 | звено 2 | звено 3 с фланцем
AX0, AX1, AY0, AY1 = -2.44, -1.35, -1.52, -0.92
inarm = lambda c: AX0 < c.x < AX1 and AY0 < c.y < AY1
ZP = 0.645
cut(bm, (0, 0, ZP), (0, 0, 1), lambda c: inarm(c) and abs(c.z - ZP) < 0.06)
arm = take(bm, lambda c, f: inarm(c) and ZP < c.z < 2.4)
J0, J1, J2, JW = Vector((-1.95, 0, 0.86)), Vector((-2.33, 0, 1.36)), Vector((-2.18, 0, 2.12)), Vector((-1.59, 0, 1.53))
dA = (J1 - J0).normalized(); dB = (J2 - J1).normalized(); dC = (JW - J2).normalized()
N1 = (dA + dB).normalized(); N2 = (dB + dC).normalized()
xz = lambda c: Vector((c.x, 0, c.z))
cut(arm, J1, N1, lambda c: (xz(c) - J1).length < 0.24)
cut(arm, J2, N2, lambda c: (xz(c) - J2).length < 0.24)
def seg_d(p, a, b):
    t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared)); return (p - (a + (b - a) * t)).length
def which(c):
    p = xz(c)
    if (p - J1).length < 0.24: return 1 if (p - J1).dot(N1) < 0 else 2
    if (p - J2).length < 0.24: return 2 if (p - J2).dot(N2) < 0 else 3
    d = [seg_d(p, J0, J1), seg_d(p, J1, J2), min(seg_d(p, J2, JW), seg_d(p, JW, JW - Vector((0, 0, 0.35))))]
    return 1 + d.index(min(d))
arm3 = take(arm, lambda c, f: which(c) == 3)
arm2 = take(arm, lambda c, f: which(c) == 2)
arm1 = arm
ay = float(np.median([v.co.y for v in arm1.verts])); print('ARM y', round(ay, 3), len(arm1.faces), len(arm2.faces), len(arm3.faces))
PARTS.update(arm_1=arm1, arm_2=arm2, arm_3=arm3)
PIV.update(arm_1=Vector((J0.x, ay, ZP)), arm_2=Vector((J1.x, ay, J1.z)), arm_3=Vector((J2.x, ay, J2.z)))

# обломки — к соседней части, затем заплаты на все срезы
P = dict(body=bm, **PARTS); strays(P)
def fan_cap(b, name=''):
    """заплата веером от середины петли: у рваных невыпуклых срезов Tripo обычная заплата даёт длинные шипы наружу.
    UV — у соседней грани первой вершины (цвет соседней поверхности), как в split_kit.cap"""
    from split_kit import open_loops
    ul = b.loops.layers.uv.active; n = 0; bad = 0
    for ring, ok in open_loops(b):
        if not ok or len(ring) < 3: bad += 1; continue
        lp = [l for l in ring[0].link_loops]; uv = tuple(lp[0][ul].uv) if lp else (0.5, 0.5)
        c = b.verts.new(sum((v.co for v in ring), Vector()) / len(ring)); rr = list(reversed(ring))
        for i in range(len(rr)):
            try: f = b.faces.new((c, rr[i], rr[(i + 1) % len(rr)]))
            except ValueError: bad += 1; continue
            for l in f.loops: l[ul].uv = uv
        n += 1
    print('CAP', name, 'loops', n, 'bad', bad)
for n, b in P.items(): fan_cap(b, name=n)
check_open('body', bm); report_open(bm, 'body')

# ---------------------------------------------------------------- щиток: пять плат в ряд
tree = BVHTree.FromBMesh(bm)
hits = []
for x in np.linspace(1.24, 1.78, 10):
    for z in np.linspace(1.98, 2.30, 6):
        h = tree.ray_cast(Vector((x, 1.0, z)), Vector((0, 1, 0)), 1.5)
        if h[0]: hits.append(h[0].y)
hits = np.array(hits); print('BOX hits y', np.percentile(hits, [5, 50, 95]).round(3))
YF = float(np.percentile(hits, 50)) - 0.012        # лицо плат чуть впереди старого пятна
# свободные места атласа: клетки 32 × 32, куда не попадает ни одна грань
fm = raster(bm, list(bm.faces), TW, TH)
for b in PARTS.values(): fm |= raster(b, list(b.faces), TW, TH)
occ = fm.reshape(TH // 32, 32, TW // 32, 32).any(axis=(1, 3))
def alloc(cw, ch):
    for j in range(occ.shape[0] - ch):
        for i in range(occ.shape[1] - cw):
            if not occ[j:j + ch, i:i + cw].any():
                occ[max(j - 1, 0):j + ch + 1, max(i - 1, 0):i + cw + 1] = True; return i * 32, j * 32
    raise SystemExit('нет свободного места в атласе')
def uv_in(spot, cw, ch):
    x0, y0 = spot
    return lambda s, t: ((x0 + 2 + min(max(s, 0), 1) * (cw * 32 - 4)) / TW, (y0 + 2 + min(max(t, 0), 1) * (ch * 32 - 4)) / TH)
ci = bpy.data.images.load(f'{TRIPO}/{ID}/concept.png'); CW, CH = ci.size
cp = np.array(ci.pixels[:], np.float32).reshape(CH, CW, 4)[::-1]       # сверху вниз
k = CW / 1254
def put(spot, tile):                                  # tile сверху вниз → атлас (снизу вверх)
    x0, y0 = spot; px[y0:y0 + tile.shape[0], x0:x0 + tile.shape[1]] = tile[::-1]
NEWB = bmesh.new(); NL = NEWB.loops.layers.uv.new('UVMap')
def cube(lo, hi, uvf):
    """коробка; uvf(вершина, нормаль грани) → UV"""
    lo, hi = Vector(lo), Vector(hi); r = bmesh.ops.create_cube(NEWB, size=1); vv = r['verts']
    bmesh.ops.scale(NEWB, vec=hi - lo, verts=vv); bmesh.ops.translate(NEWB, vec=(lo + hi) / 2, verts=vv)
    for f in {f for v in vv for f in v.link_faces}:
        f.normal_update()
        for lp in f.loops: lp[NL].uv = uvf(lp.vert.co, f.normal)

# --- пять плат: рисунок платы с картинки (крайняя левая плата щитка), 64 × 128
spot = alloc(2, 4); print('ATLAS boards', spot)
crop = cp[int(503 * k):int(553 * k), int(933 * k):int(956 * k)]
ys = np.linspace(0, crop.shape[0] - 1, 128).astype(int); xs = np.linspace(0, crop.shape[1] - 1, 64).astype(int)
put(spot, crop[ys][:, xs]); uvp = uv_in(spot, 2, 4)
NB, BX0, BX1, BZ0, BZ1, GAP = 5, 1.23, 1.80, 1.97, 2.31, 0.022
bwid = (BX1 - BX0 - GAP * (NB - 1)) / NB; print('BOARD width', round(bwid, 3))
for i in range(NB):
    xa = BX0 + i * (bwid + GAP)
    cube((xa, YF, BZ0), (xa + bwid, YF + 0.03, BZ1),
         lambda co, n, xa=xa: uvp((co.x - xa) / bwid, (co.z - BZ0) / (BZ1 - BZ0)) if n.y < -0.9 else uvp(0.02, 0.5))

# --- щит насадок на задней стене левого пролёта (у Tripo его нет): плита 1,9 × 1,8 м, лицо — щит с картинки
#     (параллелограмм щита на изометрии выпрямлен; рука, заслонившая низ слева, закрашена цветом щита)
tree = BVHTree.FromBMesh(bm)
wy = [tree.ray_cast(Vector((x, 0.0, z)), Vector((0, 1, 0)), 3.0)[0] for x in (-2.2, -1.5, -0.8) for z in (1.2, 1.8, 2.4)]
WYB = float(np.median([h.y for h in wy if h])); print('BACK wall y', round(WYB, 3), [round(h.y, 3) for h in wy if h])
PX0, PX1, PZ0, PZ1 = -2.45, -0.55, 0.9, 2.7
for PC in (8, 7, 6, 5, 4):                            # самый большой свободный квадрат (клеток по 32)
    try: spot = alloc(PC, PC); break
    except SystemExit: continue
N_ = PC * 32; print('ATLAS board panel', spot, N_)
TL, TR, BL = np.array([151.7, 408.3]) * k, np.array([368.3, 366.7]) * k, np.array([155.0, 678.3]) * k
S_, T_ = np.meshgrid(np.linspace(0, 1, N_), np.linspace(0, 1, N_))
Q = TL[None, None] + S_[..., None] * (TR - TL)[None, None] + T_[..., None] * (BL - TL)[None, None]
qx, qy = Q[..., 0], Q[..., 1]; x0_ = np.floor(qx).astype(int); y0_ = np.floor(qy).astype(int); fx = (qx - x0_)[..., None]; fy = (qy - y0_)[..., None]
pan = (cp[y0_, x0_] * (1 - fx) * (1 - fy) + cp[y0_, x0_ + 1] * fx * (1 - fy) + cp[y0_ + 1, x0_] * (1 - fx) * fy + cp[y0_ + 1, x0_ + 1] * fx * fy)
yel = (pan[..., 0] - pan[..., 2] > 0.22) & (pan[..., 1] - pan[..., 2] > 0.08)
disc = np.zeros_like(yel)
for cx_, cy_, r_ in ((150, 593, 36), (245, 703, 34)):                  # моторы руки на картинке
    disc |= (qx - cx_ * k) ** 2 + (qy - cy_ * k) ** 2 < (r_ * k) ** 2
arm_m = (yel | disc) & (S_ < 0.42) & (T_ > 0.5)
for _ in range(3): arm_m = arm_m | np.roll(arm_m, 1, 0) | np.roll(arm_m, -1, 0) | np.roll(arm_m, 1, 1) | np.roll(arm_m, -1, 1)
plain = pan[~arm_m]                                  # цвет щита — медиана всего, что не рука (щит занимает большую часть)
base = np.median(plain[:, :3], 0); print('PANEL arm texels', int(arm_m.sum()), 'plain', base.round(3))
shade = 0.96 + 0.08 * T_[..., None][arm_m]
pan[arm_m, :3] = base * shade
pan[..., 3] = 1; put(spot, pan.astype(np.float32)); uvb = uv_in(spot, PC, PC)
cube((PX0, WYB - 0.05, PZ0), (PX1, WYB + 0.02, PZ1),
     lambda co, n: uvb((co.x - PX0) / (PX1 - PX0), (co.z - PZ0) / (PZ1 - PZ0)) if n.y < -0.9 else uvb(0.01, 0.5))

# --- лестницы в ямы (у Tripo их нет): у левого конца каждой ямы, поручни дугой на настил; цвет — чистая сталь
spot = alloc(1, 1); print('ATLAS steel', spot)
st = np.zeros((32, 32, 4), np.float32); st[..., 3] = 1
g = np.linspace(0.78, 1.08, 32)[:, None]                               # светлее кверху
st[..., :3] = np.array([0.60, 0.58, 0.55])[None, None] * g[..., None]
put(spot, st[::-1]); uvs_ = uv_in(spot, 1, 1)
DECK = []
for x in np.arange(-2.5, 2.6, 0.04):
    for y in np.arange(-0.6, 1.4, 0.04):
        h = tree.ray_cast(Vector((x, y, 1.2)), Vector((0, 0, -1)), 1.5)
        if h[0] is not None: DECK.append((x, y, h[0].z))
DECK = np.array(DECK); pit = DECK[DECK[:, 2] < 0.22]
from fix_kit import tube, cyl
for xa_, xb_ in ((-1.75, -0.85), (0.35, 2.0)):                  # проёмы ям по виду сверху (левый край стены — не яма)
    q = pit[(pit[:, 0] > xa_) & (pit[:, 0] < xb_) & (pit[:, 1] > -0.35) & (pit[:, 1] < 1.1)]
    if len(q) < 20: print('PIT none', xa_); continue
    zb = float(np.median(q[:, 2])); pxmin = float(np.percentile(q[:, 0], 2)); pyc = float(np.median(q[:, 1]))
    print('PIT', xa_, 'x', round(pxmin, 2), round(float(np.percentile(q[:, 0], 98)), 2), 'y', round(float(np.percentile(q[:, 1], 2)), 2), round(float(np.percentile(q[:, 1], 98)), 2), 'z', round(zb, 3))
    lx = pxmin + 0.07; zd = 0.36; R0 = []
    for sy in (-0.19, 0.19):
        path = [(lx, pyc + sy, zb), (lx, pyc + sy, zd + 0.22), (lx - 0.04, pyc + sy, zd + 0.34), (lx - 0.16, pyc + sy, zd + 0.38),
                (lx - 0.28, pyc + sy, zd + 0.34), (lx - 0.32, pyc + sy, zd + 0.22), (lx - 0.32, pyc + sy, zd - 0.02)]
        side, capf, L, rings = tube(NEWB, path, 0.024, 6)
        for f in side + capf:
            for lp in f.loops: lp[NL].uv = uvs_(0.5, min(max((lp.vert.co.z - zb) / (zd + 0.4 - zb), 0), 1))
    for z in np.arange(zb + 0.22, zd + 0.05, 0.25):
        side, capf, L, rings = cyl(NEWB, (lx, pyc - 0.19, z), (lx, pyc + 0.19, z), 0.017, 6)
        for f in side + capf:
            for lp in f.loops: lp[NL].uv = uvs_(0.5, (z - zb) / (zd + 0.4 - zb))
bmesh.ops.recalc_face_normals(NEWB, faces=NEWB.faces[:])
me_b = bpy.data.meshes.new('b'); NEWB.to_mesh(me_b); NEWB.free(); bm.from_mesh(me_b)

# ---------------------------------------------------------------- атлас
if not DEBUG:
    save_tex(mat, px, f'{TRIPO}/{ID}/{ID}_tex.jpg')

# ---------------------------------------------------------------- объекты
set_body(body, bm)
ORDER = [('trolley', root), ('hoist', 'trolley'), ('hook', 'hoist'), ('trolley_2', root), ('hoist_2', 'trolley_2'),
         ('hook_2', 'hoist_2'), ('hermo_wheel', root), ('arm_1', root), ('arm_2', 'arm_1'), ('arm_3', 'arm_2')]
O = {}
for n, par in ORDER:
    O[n] = node(P[n], n, [mat], root if par is root else O[par], PIV[n])
if DEBUG:
    for k2, n in enumerate(O):
        m2 = bpy.data.materials.new('DBG_' + n); c = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, .5, 0), (.5, 0, 1), (0, .5, .2), (1, 1, 1)][k2]
        m2.diffuse_color = (*c, 1); [x for x in m2.node_tree.nodes if x.bl_idname == 'ShaderNodeBsdfPrincipled'][0].inputs['Base Color'].default_value = (*c, 1)
        O[n].data.materials[0] = m2

# ---------------------------------------------------------------- точки
bpy.context.view_layer.update()
dep = bpy.context.evaluated_depsgraph_get(); tb = BVHTree.FromObject(body, dep)
def hit(x, y, z0=3.0):
    h = tb.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)), 6.0); return h[0].z if h[0] else None
G = []
for x in np.arange(1.0, 2.75, 0.03):
    for y in np.arange(-1.84, -0.7, 0.03):
        z = hit(x, y, 1.8)
        if z is not None and 0.85 < z < 1.6: G.append((x, y, z))
G = np.array(G); ztab = float(np.median(G[:, 2]))
print('TABLE top', round(ztab, 3), 'x', G[:, 0].min().round(2), G[:, 0].max().round(2), 'y', G[:, 1].min().round(2), G[:, 1].max().round(2))
hi = G[(G[:, 2] > ztab + 0.06) & (G[:, 0] > G[:, 0].min() + 0.35)]      # без тисков у левого конца стола
split = (hi[:, 0].min() + hi[:, 0].max()) / 2; print('HI x', hi[:, 0].min().round(2), hi[:, 0].max().round(2), 'y', hi[:, 1].min().round(2), hi[:, 1].max().round(2))
B = []
for side in (hi[hi[:, 0] > split], hi[hi[:, 0] <= split]):
    c = side[:, :2].mean(0); zin = float(np.percentile(side[:, 2], 15)); B.append((float(c[0]), float(c[1]), zin + 0.03))
print('BOXES', [[round(t, 3) for t in b] for b in B], 'split x', round(float(split), 2))
empty('core_socket', root, B[0]); empty('core_socket_2', root, B[1])
# стол у самого переднего края (y −1,85…−0,6, задняя кромка косая −0,83…−0,55), за ним настил до правой ямы (её рамка
# с y ≈ −0,1): герой стоит за столом против ящиков, лицом к зрителю
TX = (B[0][0] + B[1][0]) / 2; uy = -0.36
empty('use', root, (TX, uy, hit(TX, uy, 0.9) or 0.4))
empty('slot_1', O['hook'], O['hook'].matrix_world.translation + Vector((0, 0, -0.30)))
empty('slot_2', O['hook_2'], O['hook_2'].matrix_world.translation + Vector((0, 0, -0.30)))
empty('fx_weld', O['hook'], O['hook'].matrix_world.translation + Vector((0, -0.25, -0.75)))
empty('ready', root, (-1.0, -1.55, hit(-1.0, -1.55, 0.9) or 0.4))
empty('bubble', root, (0.0, 0.0, 4.95))
print('USE z', round(hit(TX, uy, 0.9) or -1, 3), 'READY z', round(hit(-1.0, -1.55, 0.9) or -1, 3))

# ---------------------------------------------------------------- глубина 3,69 → 3,9 (все узлы без поворотов)
bpy.context.view_layer.update()
lo = min((o.matrix_world @ v.co).y for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices)
hi_ = max((o.matrix_world @ v.co).y for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices)
SY = 3.9 / (hi_ - lo); print('SCALE Y', round(SY, 4))
S = Matrix.Diagonal((1, SY, 1, 1))
for o in bpy.data.objects:
    if o is root: continue
    if o.type == 'MESH': o.data.transform(S)
    o.location.y *= SY

decimate_to(15000)
finish(OUT)

"""Помповое ружьё gun_pump_shotgun: 1,15 × 0,23 × 0,07 м, дуло к −Y (y = расстояние от дула), правый бок (окно выброса) к −X.
Узел pump (цевьё с лентой; ходит назад по +Y до 0,56 от дула). Точки: grip_r (начало координат), grip_l, muzzle, eject,
stow; точка pump — начало узла pump.

Что было (2026-12-12, Tripo по картинке пользователя, вид сбоку, 7416 тр., после finish.py rot 180, длина 1,15):
пропорции картинки — ствол 0–0,44, коробка 0,44–0,72 (28 см), приклад 0,72–1,15 (43 см), затыльник 19,6 см, высота
0,284, ширина 0,099; цевьё на 0,13–0,33, лента 4 узких витка («VV»); окна загрузки нет; шов приклада короткий;
в текстуре тёмный контур по краям частей и рыжие пятна на коробке; атлас Tripo рваный (мелкие острова).
ТЗ (fix_ru): ствол и магазин +12 см (ствол 0–60 см), коробка 23 см, приклад 32 см, затыльник 15 см, итог 1,15 × 0,23
× 0,07; помпа на 25–44 см со свободной трубой до коробки, лента 6 широких витков; окно загрузки в днище коробки
63–71 см перед скобой; шов досок приклада по всей длине на обоих боках; убрать тёмный контур и рыжие пятна;
затыльник, хомут у дула и мушку оставить.

Что сделано: ружьё построено заново по записи (менять надо длины всех частей, ширину и высоту — растяжка сетки Tripo
сделала бы ствол овальным, а цевьё всё равно пришлось бы строить), текстура — с картинки concept.png:
- ствол Ø 3,4 см 0–0,62 (в коробку), чёрный канал у дула; магазин Ø 2,8 под стволом вплотную 0,05–0,61, колпачок
  на 0,036; хомут у дула 0,054–0,078 (ствол + магазин); мушка на 0,04–0,07, верх 0,23 — высшая точка;
- цевьё Ø 6,6 на 0,25–0,44 (касается ствола снизу, магазин внутри), лента — шесть широких витков (2 см, зазор 0,6 см),
  от цевья до коробки свободная труба 16 см;
- коробка 0,60–0,83, высота 8 см (0,142–0,222), скос сзади сверху; окно выброса на правом боку 0,627–0,711
  (углублено на 1,4 см), окно загрузки в днище 0,63–0,71 (углублено на 3 см), по два болта на боках;
- скоба 0,73–0,80 и спуск; приклад 0,83–1,15 по очертанию картинки (сжат по длине ×0,81), две доски одна над другой,
  шов — канавка между досками по всей длине на обоих боках и тёмная линия в текстуре; три болта на каждом боку;
  затыльник 0,15 (0,003–0,155);
- текстура: куски картинки с маской материала, всё вне маски (контур, фон, нарисованные болты) залито цветом
  материала изнутри; коробка и хомут обесцвечены (без рыжих пятен) и затемнены — «тёмная коробка».
brun.sh finish.py gun_pump_shotgun → brun.sh gun_pump_shotgun_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, check_open
from tools8a_kit import nodes_out
from fix_kit import finish, tube, cbox
from b6_kit import TRIPO, concept, rect, crop, blur, Atlas, newbm, outward

ID = 'gun_pump_shotgun'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

# ================================================================ картинка → куски атласа
def lum(p): return p @ np.array([0.299, 0.587, 0.114], np.float32)


def clean(p, m):
    """пиксели вне маски m заливаются цветом маски изнутри (наращиванием)"""
    p = p.copy(); m = m.astype(np.float32)
    for _ in range(200):
        if m.min() > 0.5: break
        s = blur(p * m[..., None], 2); w = blur(np.repeat(m[..., None], 3, 2), 2)[..., 0]
        nw = (m < 0.5) & (w > 0.05)
        p[nw] = s[nw] / w[nw, None]; m[nw] = 1.0
    return p


def mask_wood(p):
    return (p[..., 0] > 0.30) & (p[..., 0] - p[..., 2] > 0.12) & (lum(p) > 0.25)


def mask_metal(p, lo=0.22):
    return (lum(p) > lo) & (lum(p) < 0.74) & (abs(p[..., 0] - p[..., 2]) < 0.20)


def steel_dark(p, k=0.78):
    g = lum(p)[..., None]; return np.clip(g * np.array([1.0, 0.97, 0.93], np.float32) * k, 0, 1)


# пиксели картинки ↔ модель (приклад): ~795 пикс/м по длине, 0,001044 м/пикс по высоте, ось ствола y 445 → z 0,193
def px_x(d): return 980 - ((d - 0.83) / 0.806 + 0.755) * 795
def px_y(z): return 445 + (0.193 - z) / 0.001044
def m_d(x): return 0.83 + ((980 - x) / 795 - 0.755) * 0.806
def m_z(y): return 0.193 - (y - 445) * 0.001044

SX0, SY0, SX1, SY1 = 55, 435, 390, 640          # кусок приклада на картинке
STOCK = crop(C, SX0, SY0, SX1, SY1, (SX1 - SX0) * 3, (SY1 - SY0) * 3)
STOCK = clean(STOCK, mask_wood(STOCK))
RECV = steel_dark(clean(crop(C, 395, 432, 495, 480, 400, 192), mask_metal(crop(C, 395, 432, 495, 480, 400, 192))))
BAR = crop(C, 625, 432, 905, 460, 1024, 64)
BAR = clean(BAR, mask_metal(BAR, 0.18))
MAG = crop(C, 616, 478, 705, 508, 512, 48)
MAG = clean(MAG, mask_metal(MAG, 0.18))
PW = crop(C, 716, 468, 734, 522, 256, 128)
PW = clean(PW, mask_wood(PW))
TAPE = rect(C, (743, 470), (757, 470), (753, 520), (766, 520), 64, 128)
TAPE = clean(TAPE, (TAPE[..., 0] > 0.45) & (TAPE[..., 1] > 0.35) & (TAPE[..., 2] < 0.45))
BUTT = crop(C, 66, 488, 86, 622, 64, 256)
BUTT = steel_dark(clean(BUTT, mask_metal(BUTT, 0.2)), 0.85)

# ---------------------------------------------------------------- очертание приклада и шов (в пикселях картинки)
TOP = [(395, 444), (385, 446), (350, 462), (320, 474), (300, 482), (285, 478), (260, 465), (220, 470), (150, 476), (90, 481), (70, 482)]
BOT = [(395, 494), (385, 497), (345, 532), (310, 558), (250, 575), (170, 600), (90, 628), (70, 629)]
def yat(L, x):
    xs = [p[0] for p in L][::-1]; ys = [p[1] for p in L][::-1]; return float(np.interp(x, xs, ys))
DS = list(np.linspace(0.82, 1.128, 17))
ST = [(d, m_z(yat(TOP, px_x(d)))) for d in DS]
SB = [(d, m_z(yat(BOT, px_x(d)))) for d in DS]
SM = [(d, (t + b) / 2) for (d, t), (_, b) in zip(ST, SB)]
# тёмная линия шва в куске приклада
H3, W3 = STOCK.shape[:2]
for (d0, z0), (d1, z1) in zip(SM, SM[1:]):
    for k in range(40):
        f = k / 39; x = px_x(d0 + (d1 - d0) * f); y = px_y(z0 + (z1 - z0) * f)
        cx, cy = (x - SX0) * 3, (y - SY0) * 3
        for yy in range(int(cy - 4), int(cy + 5)):
            for xx in range(int(cx - 2), int(cx + 3)):
                if 0 <= yy < H3 and 0 <= xx < W3:
                    STOCK[yy, xx] *= 0.42 + 0.25 * min(abs(yy - cy) / 4.5, 1.0)

A = Atlas(2048)
A.put('stock', (0, 0, 1024, 630), STOCK)
A.put('recv', (1024, 0, 1536, 256), RECV)
A.put('pumpw', (1024, 256, 1536, 384), PW)
A.put('tape', (1536, 256, 1664, 512), TAPE)
A.put('butt', (1664, 256, 1792, 512), BUTT)
A.fill('dark', (1792, 256, 1856, 320), (0.06, 0.055, 0.05))
A.put('barrel', (0, 640, 1024, 704), BAR)
A.put('mag', (0, 720, 512, 768), MAG)
A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')


# ================================================================ построители
def spot(B, faces, nm, s=0.5, t=0.5):
    uvl = B.loops.layers.uv.active; u = A.uv(nm, s, t)
    for f in faces:
        for l in f.loops: l[uvl].uv = u


def tubeY(B, d0, d1, zc, r, n, nm, ch=0.0, cap_nm=None, xc=0.0):
    """труба вдоль +Y: s — вдоль, t — по окружности сверху вниз (как на виде сбоку)"""
    st = [(d0, r - ch), (d0 + ch, r), (d1 - ch, r), (d1, r - ch)] if ch > 0 else [(d0, r), (d1, r)]
    R = [[B.verts.new((xc + rr * math.sin(2 * math.pi * k / n), d, zc + rr * math.cos(2 * math.pi * k / n))) for k in range(n)] for d, rr in st]
    F = []; uvl = B.loops.layers.uv.active
    for i in range(len(R) - 1):
        for k in range(n):
            f = B.faces.new((R[i][k], R[i][(k + 1) % n], R[i + 1][(k + 1) % n], R[i + 1][k])); F.append(f)
            for l in f.loops:
                c = l.vert.co; rr = math.hypot(c.x - xc, c.z - zc)
                l[uvl].uv = A.uv(nm, (c.y - d0) / (d1 - d0), (1 - (c.z - zc) / rr) / 2)
    caps = [B.faces.new(list(reversed(R[0]))), B.faces.new(R[-1])]
    spot(B, caps, cap_nm or nm, 0.5, 0.3)
    return outward(B, F + caps)


def offset(poly, dd):
    """многоугольник (d, z) внутрь на dd (по биссектрисам)"""
    P = [Vector(p) for p in poly]; n = len(P)
    ar = sum(P[i].x * P[(i + 1) % n].y - P[(i + 1) % n].x * P[i].y for i in range(n))
    sg = 1 if ar > 0 else -1; out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        e1 = (b - a).normalized(); e2 = (c - b).normalized()
        n1 = Vector((-e1.y, e1.x)) * sg; n2 = Vector((-e2.y, e2.x)) * sg
        m = (n1 + n2); m = m.normalized() if m.length > 1e-6 else n1
        out.append(b + m * dd / max(m.dot(n1), 0.35))
    return [(p.x, p.y) for p in out]


def slab(B, poly, x0, x1, ch, fn):
    """очертание poly (d, z) толщиной x0…x1 с фаской ch; UV — fn(co) → (имя, s, t)"""
    inner = offset(poly, ch)
    rings = [(x0, inner), (x0 + ch, poly), (x1 - ch, poly), (x1, inner)]
    R = [[B.verts.new((x, d, z)) for d, z in pl] for x, pl in rings]
    n = len(poly); F = []
    for i in range(3):
        for k in range(n): F.append(B.faces.new((R[i][k], R[i][(k + 1) % n], R[i + 1][(k + 1) % n], R[i + 1][k])))
    F += [B.faces.new(list(reversed(R[0]))), B.faces.new(R[-1])]
    F = outward(B, F)
    uvl = B.loops.layers.uv.active
    for f in F:
        for l in f.loops:
            nm, s, t = fn(l.vert.co); l[uvl].uv = A.uv(nm, s, t)
    return F


def cylX(B, d, z, r, x0, x1, n, nm):
    R = [[B.verts.new((x, d + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n))) for k in range(n)] for x in (x0, x1)]
    F = [B.faces.new((R[0][k], R[0][(k + 1) % n], R[1][(k + 1) % n], R[1][k])) for k in range(n)]
    F += [B.faces.new(list(reversed(R[0]))), B.faces.new(R[1])]
    F = outward(B, F); spot(B, F, nm, 0.5, 0.25); return F


def recess(B, sel, cuts, axis, depth, nm='dark'):
    """прямоугольное углубление: резы cuts [(co, no)] по граням sel, грани внутри — внутрь на depth по оси axis"""
    for co, no in cuts: cut(B, co, no, sel)
    bmesh.ops.recalc_face_normals(B, faces=B.faces[:])
    inside = [f for f in B.faces if sel(f.calc_center_median()) and all(
        (f.calc_center_median() - Vector(co)).dot(Vector(no)) * sgn > 0 for (co, no), sgn in zip(cuts, (1, -1, 1, -1)))]
    r = bmesh.ops.extrude_face_region(B, geom=inside)
    vv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    ff = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]
    bmesh.ops.delete(B, geom=[f for f in inside if f.is_valid], context='FACES')
    v = Vector((0, 0, 0)); v[axis] = depth
    bmesh.ops.translate(B, vec=v, verts=vv)
    walls = list({f for v_ in vv for f in v_.link_faces})
    spot(B, walls, nm)
    print('RECESS', len(inside), 'faces')


# ================================================================ размеры (y — от дула, м)
ZB, RB = 0.193, 0.017            # ствол
ZM, RM = 0.162, 0.014            # магазин
RP = 0.033; ZP = ZB - RB - RP    # цевьё: верх касается низа ствола
P0, P1 = 0.25, 0.44              # цевьё
RX0, RX1, RZ0, RZ1, RW = 0.60, 0.83, 0.142, 0.222, 0.028   # коробка
SW = 0.025                       # полуширина приклада

B = newbm()
# ---------------------------------------------------------------- ствол, канал, магазин, колпачок, хомут, мушка
tubeY(B, 0.0, 0.62, ZB, RB, 20, 'barrel', ch=0.002)
tubeY(B, -0.0012, 0.004, ZB, 0.0105, 12, 'dark', cap_nm='dark')
tubeY(B, 0.05, 0.61, ZM, RM, 16, 'mag')
tubeY(B, 0.036, 0.054, ZM, RM + 0.0015, 16, 'mag', ch=0.002)
F = outward(B, cbox(B, (-0.02, 0.054, ZM - RM - 0.003), (0.02, 0.078, ZB - 0.004), 0.004))
spot(B, F, 'recv', 0.4, 0.5)
slab(B, [(0.03, 0.206), (0.072, 0.206), (0.068, 0.214), (0.058, 0.23), (0.047, 0.23), (0.04, 0.214)], -0.0045, 0.0045, 0.0015,
     lambda c: ('recv', 0.3, 0.3))

# ---------------------------------------------------------------- коробка, окно выброса, окно загрузки, болты
recv = newbm()
slab(recv, [(RX0, RZ0), (RX0, RZ1), (0.785, RZ1), (RX1, 0.198), (RX1, RZ0)], -RW, RW, 0.004,
     lambda c: ('recv', (c.y - RX0) / (RX1 - RX0), (RZ1 - c.z) / (RZ1 - RZ0)))
recess(recv, lambda c: c.x < -RW + 0.001,
       [((0, 0.627, 0), (0, 1, 0)), ((0, 0.711, 0), (0, 1, 0)), ((0, 0, 0.175), (0, 0, 1)), ((0, 0, 0.208), (0, 0, 1))], 0, 0.014)
recess(recv, lambda c: c.z < RZ0 + 0.001,
       [((0, 0.63, 0), (0, 1, 0)), ((0, 0.71, 0), (0, 1, 0)), ((-0.018, 0, 0), (1, 0, 0)), ((0.018, 0, 0), (1, 0, 0))], 2, 0.03)
bm_r = recv
for d in (0.736, 0.795):
    for sx in (-1, 1):
        cylX(B, d, 0.165, 0.006, sx * (RW - 0.001), sx * (RW + 0.003), 8, 'barrel')

# ---------------------------------------------------------------- скоба и спуск
cx, a_, b_ = 0.765, 0.034, 0.046
path = [Vector((0, cx - a_, RZ0 + 0.004))] + [Vector((0, cx + a_ * math.cos(t), RZ0 + b_ * math.sin(t))) for t in np.linspace(math.pi, 2 * math.pi, 15)] + [Vector((0, cx + a_, RZ0 + 0.004))]
sd, cp, L, rg = tube(B, path, 0.0045, 6, True); F = outward(B, sd + cp); spot(B, F, 'recv', 0.6, 0.3)
F = outward(B, cbox(B, (-0.009, 0.722, RZ0 - 0.004), (0.009, 0.808, RZ0 + 0.002), 0.0015)); spot(B, F, 'recv', 0.5, 0.6)
path = [Vector((0, 0.757, RZ0 + 0.002)), Vector((0, 0.758, 0.128)), Vector((0, 0.762, 0.117)), Vector((0, 0.770, 0.110))]
sd, cp, L, rg = tube(B, path, 0.0035, 6, True); F = outward(B, sd + cp); spot(B, F, 'barrel', 0.5, 0.3)

# ---------------------------------------------------------------- приклад: две доски, шов по всей длине; затыльник; болты
def stock_uv(c):
    return ('stock', (px_x(c.y) - SX0) / (SX1 - SX0), (px_y(c.z) - SY0) / (SY1 - SY0))
slab(B, ST + SM[::-1], -SW, SW, 0.004, stock_uv)
slab(B, SM + SB[::-1], -SW, SW, 0.004, stock_uv)
zt, zb_ = m_z(yat(TOP, px_x(1.128))), m_z(yat(BOT, px_x(1.128)))
slab(B, [(1.126, 0.003), (1.126, 0.155), (1.15, 0.155), (1.15, 0.003)], -0.027, 0.027, 0.004,
     lambda c: ('butt', 0.5, (0.155 - c.z) / 0.152))
print('BUTT stock', round(zb_, 3), round(zt, 3), 'plate 0.003 0.155')
for x, y in ((110, 518), (115, 577), (368, 487)):
    for sx in (-1, 1):
        cylX(B, m_d(x), m_z(y), 0.0075, sx * (SW - 0.001), sx * (SW + 0.004), 8, 'barrel')

# ---------------------------------------------------------------- цевьё и лента (узел pump)
pump = newbm()
tubeY(pump, P0, P1, ZP, RP, 24, 'pumpw', ch=0.004)
NT, NA = 6, 28; HW = 0.0095; PITCH = (P1 - P0 - 0.024 - 2 * HW) / NT; DA = P0 + 0.012 + HW
RO, RI = RP + 0.0022, RP - 0.001
st = []
for k in range(NT * NA + 1):
    ph = 2 * math.pi * k / NA; dc = DA + PITCH * k / NA; sn, cs = math.sin(ph), math.cos(ph)
    st.append([pump.verts.new((r * sn, dc + dd, ZP + r * cs)) for r, dd in ((RO, -HW), (RO, HW), (RI, HW), (RI, -HW))])
uvl = pump.loops.layers.uv.active; TF = []
for k in range(len(st) - 1):
    for j in range(4):
        f = pump.faces.new((st[k][j], st[k][(j + 1) % 4], st[k + 1][(j + 1) % 4], st[k + 1][j])); TF.append(f)
        for l in f.loops:
            c = l.vert.co; tt = (1 - (c.z - ZP) / math.hypot(c.x, c.z - ZP)) / 2
            ss = 0.0 if l.vert in (st[k][0], st[k + 1][0], st[k][3], st[k + 1][3]) else 1.0
            l[uvl].uv = A.uv('tape', ss, tt)
TF += [pump.faces.new(list(reversed(st[0]))), pump.faces.new(st[-1])]
spot(pump, TF[-2:], 'tape', 0.5, 0.5)
outward(pump, TF)
print('TAPE pitch', round(PITCH, 4), 'band', 2 * HW, 'from', round(DA - HW, 3), 'to', round(DA + PITCH * NT + HW, 3))

# ================================================================ узлы, точки, выгрузка
bmesh.ops.triangulate(recv, faces=recv.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
me = bpy.data.meshes.new('tmp'); recv.to_mesh(me); B.from_mesh(me); recv.free()
for b in (B, pump):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
check_open('Body', B); check_open('pump', pump)
pts = {'grip_r': Vector((0, 0.88, 0.135)), 'grip_l': Vector((0, (P0 + P1) / 2, ZP)), 'muzzle': Vector((0, 0.0, ZB)),
       'eject': Vector((-RW, 0.669, 0.19)), 'stow': Vector((0, 0.575, 0.15))}
nodes_out(root, {'Body': (B, Vector((0, 0, 0))), 'pump': (pump, Vector((0, (P0 + P1) / 2, ZP)))}, pts, 'grip_r', [mat])
ms = [o for o in bpy.data.objects if o.type == 'MESH']
P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(max(p[i] for p in P) - min(p[i] for p in P), 4) for i in range(3)])
finish(OUT)

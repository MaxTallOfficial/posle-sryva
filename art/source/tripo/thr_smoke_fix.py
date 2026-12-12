"""Дымовая шашка thr_smoke: цилиндр Ø7,8 × 16,5 см, крышка 1 см, шнур 2,5 см, колпачок 3,5 × 1 см с кольцом — всего 22 × 8 см.

Что было не так (2026-12-12, ТЗ приёмки в fix_ru):
- цилиндр 6 см в толщину и 12,7 см в высоту (55 % высоты, по записи 75 %), крышка 1,15 см, шнур 3,5 см,
  колпачок с кольцом 4,6 см; валик у дна толще стенки;
- цепь Tripo от колпачка к стенке цилиндра (по записи — к краю крышки), всё одной сеткой с колпачком;
- в текстуре тёмная обводка по краям, рыжая ржавчина на крышке и колпачке.
Что сделано (tools8a_kit.warp — плавная деформация по высоте, текстура едет с гранями):
- цепь Tripo вырезана, дыры в колпачке и стенке закрыты; колпачок с кольцом отделён в узел pin (рез над шнуром);
- старые высоты → новые: дно 0–1,2 см (валик ×1,21 — тонкий шов 0,5 мм над стенкой), цилиндр до 16,5 см (радиус ×1,30),
  крышка 16,5–17,5, шнур 17,5–20 (×0,8 в толщину), колпачок 20–21 см, кольцо ×0,8 откинуто на 65° вперёд
  (стоя оно не влезает в 22 см);
- цепь построена заново: ушко на правом боку колпачка (в узле pin), ушко на правом краю крышки, между ними ровно
  5 крупных овальных звеньев через одно повёрнутых, петлёй справа от цилиндра; UV — пятно тёмного чугуна крышки;
- текстура: тёмная обводка на жести, крышке и колпачке поднята до тона грани, верхние кромки крышки, колпачка и шва
  у дна — светлая фаска; рыжее на крышке, колпачке и кольце → тёмный серый;
- точки: grip_r — середина цилиндра, fx_smoke — у шнура, pin — начало узла pin (центр низа колпачка);
  начало координат — середина дна.
brun.sh finish.py thr_smoke → brun.sh thr_smoke_fix.py art/concept/tripo/thr_smoke/thr_smoke.glb (тот же путь — выход)
"""
import bpy, bmesh, sys, os, math, tempfile
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from split_kit import take, cap, UVSource, rotate
from paint_kit import texels, smooth, lum
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC = a[0]; OUT = a[1] if len(a) > 1 else a[0]
TEX = os.path.join(tempfile.gettempdir(), 'thr_smoke_tex.jpg')
root, body, bm = load(SRC, 'thr_smoke'); mat = body.data.materials[0]
c0, s0 = section(bm, 0.05); C = Vector((c0.x, c0.y, 0)); print('AXIS', [round(x, 4) for x in C], 'R', round(s0.y / 2, 4))
rad = lambda p: (Vector((p.x, p.y, 0)) - C).length
# старые высоты (по сечениям): валик 0–0,01, стенка до 0,1275, крышка 0,1275–0,1395, шнур до 0,1745, колпачок до 0,189, кольцо до 0,22
Z_LID0, Z_LID1, Z_CAP0, Z_CAP1 = 0.1275, 0.1395, 0.1745, 0.189


def is_chain(c):
    if c.x - C.x < 0.012 or c.z < 0.095 or c.z > Z_CAP1: return False
    r = rad(c)
    if c.z < Z_LID0 - 0.0005: return r > 0.0306
    if c.z < Z_LID1 + 0.0005: return r > 0.0332
    return r > 0.0188


# ушко Tripo на стенке (+X, старые 9,5–12,5 см): бугор прижать к стенке, рисунок ушка закрасить жестью (ниже)
EYE = lambda p: 0.095 < p.z < Z_LID0 - 0.001 and (p.x - C.x) > 0.0 and abs(math.atan2(p.y - C.y, p.x - C.x)) < math.radians(40)
for v in bm.verts:
    if EYE(v.co) and not is_chain(v.co) and rad(v.co) > 0.0302:
        d = Vector((v.co.x - C.x, v.co.y - C.y, 0)).normalized() * 0.0301; v.co.x, v.co.y = C.x + d.x, C.y + d.y

# стенка Tripo волнистая (вмятины дают тёмные «сосульки» под светом, когда родные нормали Tripo потеряны) —
# вершины стенки 1,3–12,6 см (старые) ставим точно на радиус 3,01 см
NS = 0
for v in bm.verts:
    if 0.013 < v.co.z < Z_LID0 - 0.0012 and 0.0285 < rad(v.co) < 0.0318 and not is_chain(v.co):
        d = Vector((v.co.x - C.x, v.co.y - C.y, 0)).normalized() * 0.0301; v.co.x, v.co.y = C.x + d.x, C.y + d.y; NS += 1
print('SNAP wall verts', NS)

# --- текстура (по старым высотам) ---------------------------------------------------------------------------------------
img = tex_image(mat); px = tex_pixels(img).copy(); H, W = px.shape[:2]
F = [f for f in bm.faces if not is_chain(f.calc_center_median())]
TIN = raster(bm, [f for f in F if f.calc_center_median().z < Z_LID0 - 0.0005], W, H)   # тексели жести: острова UV Tripo
# частично накрывают друг друга — правки крышки и колпачка их не трогают (иначе жесть темнеет «сосульками»)
def keep_tin(ys, xs, P, N=None):
    m = ~TIN[ys, xs]; return ys[m], xs[m], P[m]
def fix_outline(faces, k_dark, name):
    """тёмная обводка → тон грани (медиана по соседним по высоте текселям той же части)"""
    ys, xs, P, N = texels(bm, faces, W, H)
    if not name.startswith('tin'): ys, xs, P = keep_tin(ys, xs, P)
    c = px[ys, xs, :3]; L = lum(c); ochre = (c[:, 0] - c[:, 2]) > 0.12
    zb = np.floor(P[:, 2] / 0.004).astype(int); out = c.copy(); nd = 0
    for z in np.unique(zb):
        m = (zb == z) & ~ochre
        if m.sum() < 20: continue
        med = np.median(L[m]); ref = np.median(c[m & (L > med * 0.9)], 0) if (m & (L > med * 0.9)).any() else c[m].mean(0)
        d = m & (L < med * k_dark); nd += d.sum()
        t = smooth(med * k_dark, med * (k_dark - 0.25), L[d])[:, None]
        out[d] = c[d] * (1 - t) + ref[None] * t
    px[ys, xs, :3] = out.clip(0, 1); print('OUTLINE', name, len(ys), 'dark', int(nd))
    return ys, xs, P
# жесть цилиндра и валик
fix_outline([f for f in F if f.calc_center_median().z < Z_LID0], 0.62, 'tin')
# пятно ушка на стенке → тон жести своей высоты
fix_outline([f for f in F if EYE(f.calc_center_median())], 0.9, 'tin eye')
# крышка, колпачок, кольцо: рыжее → тёмный серый, затем обводка
dark_faces = [f for f in F if f.calc_center_median().z >= Z_LID0 - 0.0005 and (f.calc_center_median().z < Z_LID1 + 0.001 or f.calc_center_median().z > Z_CAP0)]
ys, xs, P, N = texels(bm, dark_faces, W, H); ys, xs, P = keep_tin(ys, xs, P)
c = px[ys, xs, :3]; L = lum(c); rust = smooth(0.03, 0.09, c[:, 0] - c[:, 2])
grey = np.array([1.03, 1.0, 0.96])[None] * np.minimum(L, np.median(L) * 1.05)[:, None] * 0.9
px[ys, xs, :3] = (c * (1 - rust[:, None]) + grey * rust[:, None]).clip(0, 1)
print('RUST lid/cap', len(ys), 'rust', round(float(rust.mean()), 3))
fix_outline(dark_faces, 0.55, 'lid/cap')
# светлые фаски: верхняя кромка крышки, кромка колпачка, шов у дна, верх стенки под крышкой
def chamfer(sel, k, name):
    ys, xs, P, N = texels(bm, [f for f in F if sel(f.calc_center_median())], W, H)
    if name != 'bottom seam': ys, xs, P = keep_tin(ys, xs, P)
    m = np.array([sel(Vector(p)) for p in P], bool)
    if not m.any(): print('CHAMFER', name, 0); return
    c = px[ys[m], xs[m], :3]; L = lum(c); ref = np.percentile(L, 70)
    tgt = np.maximum(L, ref * k)[:, None]; px[ys[m], xs[m], :3] = (c * (tgt / np.maximum(L[:, None], 1e-3))).clip(0, 1)
    print('CHAMFER', name, int(m.sum()))
chamfer(lambda p: Z_LID1 - 0.0025 < p.z < Z_LID1 + 0.0008 and rad(p) > 0.0285 and p.x - C.x < 0.03, 1.15, 'lid top edge')
chamfer(lambda p: Z_LID0 - 0.0003 < p.z < Z_LID0 + 0.0018 and rad(p) > 0.0305, 1.2, 'lid bottom edge')
chamfer(lambda p: Z_CAP1 - 0.0022 < p.z < Z_CAP1 + 0.0003 and 0.0145 < rad(p) < 0.019, 1.4, 'cap edge')
chamfer(lambda p: 0.0085 < p.z < 0.0115 and rad(p) > 0.0300, 1.15, 'bottom seam')
save_tex(mat, px, TEX)

# --- цепь Tripo: вырезать, дыры закрыть ---------------------------------------------------------------------------------
SRC0 = UVSource(bm)                                                     # жесть до выреза — для заплат на стенке
old = take(bm, lambda c, f: is_chain(c)); print('CHAIN old faces', len(old.faces)); old.free()
def clean(b, name):
    I = islands(b)
    bmesh.ops.delete(b, geom=[f for i in I if len(i) < 6 for f in i], context='FACES')
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-4)
    from split_kit import open_loops as _ol
    for ring, ok in _ol(b):
        P = [v.co for v in ring]; lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]
        print('LOOP', name, len(ring), ok, [round(x, 4) for x in lo], [round(x, 4) for x in hi])
    new0 = cap(b, name=name)
    uvl = b.loops.layers.uv.active; E = [e for e in b.edges if len(e.link_faces) == 1]
    new = bmesh.ops.holes_fill(b, edges=E, sides=0)['faces'] if E else []
    new = bmesh.ops.triangulate(b, faces=new)['faces'] if new else []
    for f in new:
        for l in f.loops:
            o = [x for x in l.vert.link_loops if x.face not in new]
            if o: l[uvl].uv = o[0][uvl].uv
    bmesh.ops.dissolve_degenerate(b, edges=b.edges[:], dist=1e-5)
    print('CLEAN', name, 'islands', len(I), 'faces', len(b.faces), 'open', sum(1 for e in b.edges if len(e.link_faces) == 1))
    return [f for f in list(new0) + list(new) if f.is_valid]
PATCH = clean(bm, 'body')
# заплаты на стенке (дыра от ушка Tripo): UV одной грани — точка чистой жести на той же высоте, повёрнутая на 70° к −Y
# (UV соседних вершин тянули через заплату полосы-«сосульки»)
# заплаты и место ушка (угол −50…+15° от +X, старые 10–12,5 см): UV грани — тексель чистой жести той же высоты
uvl = bm.loops.layers.uv.active; RT = Matrix.Rotation(math.radians(-70), 3, 'Z'); NP = 0
def eye_zone(c):
    a = math.degrees(math.atan2(c.y - C.y, c.x - C.x)); return 0.100 < c.z < Z_LID0 - 0.003 and -50 < a < 15
PS = set(f for f in PATCH if f.calc_center_median().z < Z_LID0 - 0.0005)
def on_wall(f):
    c = f.calc_center_median(); r = math.hypot(c.x - C.x, c.y - C.y); n = f.normal
    return abs(r - 0.0301) < 0.0008 and n.x * (c.x - C.x) + n.y * (c.y - C.y) > 0.95 * r and 0.09 < c.z < Z_LID0 - 0.001
W0 = [f for f in bm.faces if f not in PS and not eye_zone(f.calc_center_median()) and on_wall(f)]
ys0, xs0, P0, _ = texels(bm, W0, W, H); col0 = px[ys0, xs0, :3]
pad = np.pad(px[..., :3], ((2, 2), (2, 2), (0, 0)), mode='edge')
var0 = np.max([np.abs(pad[2 + dy:2 + dy + H, 2 + dx:2 + dx + W] - px[..., :3]).max(-1) for dy in range(-2, 3) for dx in range(-2, 3)], 0)[ys0, xs0]
A0 = np.degrees(np.arctan2(P0[:, 1] - C.y, P0[:, 0] - C.x))
def tin_uv(z, a):
    """UV текселя чистой жести с медианным цветом стенки на высоте z и ровной окрестностью 5×5"""
    m = np.abs(P0[:, 2] - z) < 0.003; med = np.median(col0[m], 0)
    k = np.where(m & (var0 < 0.03))[0]; k = k[np.argmin(np.abs(col0[k] - med).sum(1))]
    return Vector(((xs0[k] + 0.5) / W, (ys0[k] + 0.5) / H))
for f in bm.faces:
    if not (f in PS or eye_zone(f.calc_center_median())): continue
    NP += 1; c = f.calc_center_median(); uv = tin_uv(c.z, math.degrees(math.atan2(c.y - C.y, c.x - C.x)))                   # одна точка на грань: UV вершин из разных
    for l in f.loops: l[uvl].uv = uv                                    # мест дали бы мазню через всю текстуру
print('PATCH wall faces', NP)
NS = 0                                                                  # края выреза и заплаты ушка — тоже на стенку
for v in bm.verts:
    if 0.013 < v.co.z < Z_LID0 - 0.0012 and 0.0285 < rad(v.co) < 0.040 and abs(rad(v.co) - 0.0301) > 1e-6:
        d = Vector((v.co.x - C.x, v.co.y - C.y, 0)).normalized() * 0.0301; v.co.x, v.co.y = C.x + d.x, C.y + d.y; NS += 1
print('SNAP after cut', NS)

# --- колпачок с кольцом — узел pin --------------------------------------------------------------------------------------
split_z(bm, Z_CAP0, lambda c: rad(c) < 0.03)
pin = take(bm, lambda c, f: c.z > Z_CAP0)
clean(pin, 'pin'); clean(bm, 'body2')

# --- пропорции ----------------------------------------------------------------------------------------------------------
kr, kb, kl, kc = 0.0395 / 0.0326, 0.039 / 0.0301, 0.040 / 0.0319, 0.8
warp(bm, [(0.0, 0.0, kr, kr), (0.0085, 0.0110, kr, kr), (0.0120, 0.0152, kb, kb), (0.1265, 0.1640, kb, kb),
          (Z_LID0, 0.1650, kl, kl), (Z_LID1 - 0.0005, 0.1745, kl, kl), (Z_LID1 + 0.0010, 0.1752, kc, kc), (Z_CAP0, 0.2000, kc, kc)], c=C)
# колпачок 1,45 → 0,95 см, ширина та же (3,5 см); кольцо ×0,8, откинуто вперёд (−Y) на 65° вокруг оси X у верха колпачка
RV = [v for v in pin.verts if v.co.z > Z_CAP1 + 0.0004]                  # кольцо — до деформации колпачка
warp(pin, [(Z_CAP0, 0.2000, 1, 1), (Z_CAP1, 0.2095, 1, 1)], c=C, verts=[v for v in pin.verts if v.co.z <= Z_CAP1 + 0.0004])
for v in RV: v.co = Vector((C.x + (v.co.x - C.x) * 0.8, C.y + (v.co.y - C.y) * 0.8, 0.2095 + (v.co.z - Z_CAP1) * 0.8))
HINGE = Vector((C.x, C.y, 0.2093))
M = Matrix.Translation(HINGE) @ Matrix.Rotation(math.radians(65), 4, 'X') @ Matrix.Translation(-HINGE)
for v in RV: v.co = M @ v.co
for b, n in ((bm, 'body'), (pin, 'pin')):
    lo, hi = bbox(b); print('BOX', n, [round(x, 4) for x in lo], [round(x, 4) for x in hi])
for z in (0.005, 0.08, 0.17, 0.185):
    c_, s_ = section(bm, z); print('SEC', z, [round(x, 4) for x in s_])

# --- цепь заново ---------------------------------------------------------------------------------------------------------
src = UVSource(bm); U0 = src.at((C.x - 0.02, C.y - 0.015, 0.175))       # верх крышки — тёмный чугун без кромки
def link(b, center, t, s, Lin, Win, r, N, K):
    uvl = b.loops.layers.uv.active or b.loops.layers.uv.new('UVMap')
    t, s = t.normalized(), s.normalized(); w = t.cross(s).normalized(); A, B = Lin / 2 + r, Win / 2 + r; R = []
    for i in range(N):
        f = 2 * math.pi * i / N; cc = center + t * A * math.cos(f) + s * B * math.sin(f)
        d = (-t * A * math.sin(f) + s * B * math.cos(f)).normalized(); m = d.cross(w).normalized()
        R.append([b.verts.new(cc + (m * math.cos(2 * math.pi * k / K) + w * math.sin(2 * math.pi * k / K)) * r) for k in range(K)])
        lay = b.verts.layers.int['is_new']
        for v in R[-1]: v[lay] = 1
    FF = []
    for i in range(N):
        for k in range(K):
            FF.append(b.faces.new((R[i][k], R[i][(k + 1) % K], R[(i + 1) % N][(k + 1) % K], R[(i + 1) % N][k])))
    bmesh.ops.recalc_face_normals(b, faces=FF)
    for f in FF:
        for l in f.loops:
            p = l.vert.co - center; l[uvl].uv = (U0[0] + p.dot(t) * 0.05, U0[1] + p.dot(s) * 0.05 + p.dot(w) * 0.05)
    return FF
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
# новые вершины (звенья, ушки) помечены слоем is_new: bmesh занимает освобождённые места, индексы не по порядку
for b in (bm, pin): b.verts.layers.int.new('is_new')
E_CAP = Vector((C.x + 0.0195, C.y, 0.2048)); E_LID = Vector((C.x + 0.0405, C.y, 0.1765))
ER, EW = 0.0028, 0.0012                                               # ушко: просвет Ø5,6 мм, проволока Ø2,4 мм
link(pin, E_CAP, X, Z, 2 * ER, 2 * ER, EW, 8, 4)
link(bm, E_LID, X, Z, 2 * ER, 2 * ER, EW, 8, 4)
ctrl = [E_CAP, Vector((C.x + 0.031, C.y, 0.2025)), Vector((C.x + 0.0425, C.y, 0.1935)),
        Vector((C.x + 0.0475, C.y, 0.1810)), Vector((C.x + 0.0465, C.y, 0.1705)), E_LID + Vector((0.004, 0, -0.004)), E_LID]
from fix_kit import catmull
path = catmull(ctrl, 24); Ls = [0.0]
for p, q in zip(path, path[1:]): Ls.append(Ls[-1] + (q - p).length)
def at(sv):
    for i in range(len(Ls) - 1):
        if Ls[i + 1] >= sv:
            u = (sv - Ls[i]) / max(Ls[i + 1] - Ls[i], 1e-9); return path[i].lerp(path[i + 1], u), (path[i + 1] - path[i]).normalized()
    return path[-1], (path[-1] - path[-2]).normalized()
# звено к звену — шаг Lin (проволока одного в просвете другого); ушко к звену — Lin/2 + ER/2: L = 5·Lin + ER
Lin = (Ls[-1] - ER) / 5; Win = Lin * 0.56; WR = max(0.0016, Lin * 0.17); dE = Lin / 2 + ER / 2
print('CHAIN path', round(Ls[-1], 4), 'link in', round(Lin, 4), 'x', round(Win, 4), 'wire r', round(WR, 4))
for i in range(5):
    p, t = at(dE + Lin * i); s = Y if i % 2 == 0 else t.cross(Y)
    link(bm, p, t, s, Lin, Win, WR, 10, 4)

# --- узлы, точки ---------------------------------------------------------------------------------------------------------
print('OPEN body', sum(1 for e in bm.edges if len(e.link_faces) == 1), 'pin', sum(1 for e in pin.edges if len(e.link_faces) == 1))
pin_piv = Vector((C.x, C.y, 0.2000))
pts = {'grip_r': Vector((C.x, C.y, 0.0825)), 'fx_smoke': Vector((C.x, C.y, 0.188))}
root.location = (0, 0, 0)
for b in (bm, pin): bmesh.ops.translate(b, vec=-C, verts=b.verts)        # ось цилиндра — в начало координат
pin_piv -= C; pts = {n: p - C for n, p in pts.items()}
objs = nodes_out(root, {'Body': (bm, Vector((0, 0, 0))), 'pin': (pin, pin_piv)}, pts, None, [mat])
# нормали: родные нормали Tripo при пересборке теряются, а длинные треугольники стенки смешивают нормаль скругления у
# крышки с нормалью стенки — тёмные «сосульки». Грани делим на виды: бок тела вращения (смотрит от оси), верх, низ,
# прочие; ребро между разными видами — острое (веера нормалей не смешиваются); бок — нормаль строго от оси, верх и
# низ — строго ±Z, прочие — гладко. Новые звенья и ушки не трогаем.
def kind(p, NEW, me):
    if any(NEW[me.loops[li].vertex_index] for li in p.loop_indices): return 'new'
    c = p.center; r = Vector((c.x, c.y, 0)); n = p.normal
    if n.z > 0.9: return 'up'
    if n.z < -0.9: return 'down'
    if r.length > 1e-4 and n.dot(r.normalized()) > 0.7: return 'side'
    return 'other'
for name in ('Body', 'pin'):
    me = objs[name].data; NEW = [a.value for a in me.attributes['is_new'].data]; me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40))
    K = [kind(p, NEW, me) for p in me.polygons]
    ef = {}
    for p in me.polygons:
        for ek in p.edge_keys: ef.setdefault(ek, []).append(K[p.index])
    sh = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE'); ns = 0
    for e in me.edges:
        k = ef.get(e.key, [])
        if len(k) == 2 and k[0] != k[1]: sh.data[e.index].value = True; ns += 1
    cn = [Vector(c.vector) for c in me.corner_normals]; cnt = {}
    for p in me.polygons:
        k = K[p.index]; cnt[k] = cnt.get(k, 0) + 1
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if k == 'side': cn[li] = Vector((co.x, co.y, 0)).normalized()
            elif k == 'up': cn[li] = Vector((0, 0, 1))
            elif k == 'down': cn[li] = Vector((0, 0, -1))
    me.normals_split_custom_set(cn); print('NORMALS', name, cnt, 'sharp edges', ns)
    bpy.context.view_layer.update(); got = objs[name].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.corner_normals; worst = []
    for p in me.polygons:
        if K[p.index] != 'side': continue
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co; worst.append(got[li].vector.dot(Vector((co.x, co.y, 0)).normalized()))
    worst.sort(); print('SIDE normals check', name, [round(x, 3) for x in worst[:8]], 'n<0.99', sum(1 for x in worst if x < 0.99))
    me.attributes.remove(me.attributes['is_new'])
finish(OUT)

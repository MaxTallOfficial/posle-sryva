"""ЭМ-ловушка thr_emp_trap: пластина Ø35 на трёх пружинах 3,5 см, граната (кольцо, кристалл, банка) и плата на пластине.

Что было не так (2026-12-12, ТЗ приёмки в fix_ru):
- четыре длинные ножки-пружины генерации (6 см), пластина 6 см толщиной, антенна выше кольца;
- три медных провода: кольцо–банка, кольцо–плата, банка–плата;
- тёмная обводка по краям в текстуре, мелкие дорожки на плате.
Что сделано:
- ножки генерации вырезаны, дно пластины закрыто; построены ровно 3 одинаковые толстые пружины 3,5 см под краем
  пластины (одна спереди, две сзади), с поджатыми плоскими концами;
- провода вырезаны, места стыков закрыты и закрашены тоном соседней поверхности;
- высоты: пластина 6,7–10 → 3,5–5 см, всё на ней опущено на 5 см; кольцо с окном и кристаллом растянуто вверх до 15 см;
  антенна поджата до 14 см;
- текстура: тёмная обводка → тон грани, светлые фаски на верхних кромках; на плате мелкие дорожки замазаны тоном
  платы, остались крупные элементы (выступают над платой), светодиод и основание антенны;
- узлы: Body — пружины (в покое 3,5 см; при нажатии игра сжимает узел по высоте), plate — пластина со всем, что на
  ней (начало — центр низа пластины, ход вниз 2 см); точки: plate — начало узла plate, led — линза светодиода,
  fx_wave — середина кольца, grip_r — правый край пластины.
brun.sh finish.py thr_emp_trap → brun.sh thr_emp_trap_fix.py IN.glb [OUT.glb]
"""
import bpy, bmesh, sys, os, math, tempfile
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from split_kit import take, cap, UVSource, load, open_loops
from paint_kit import texels, smooth, lum
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC = a[0]; OUT = a[1] if len(a) > 1 else a[0]
STAGE = os.environ.get('STAGE', 'all')
TEX = os.path.join(tempfile.gettempdir(), 'thr_emp_trap_tex.jpg')
root, body, bm = load(SRC, 'thr_emp_trap'); mat = body.data.materials[0]
img = tex_image(mat); px = tex_pixels(img).copy(); H, W = px.shape[:2]
uvl = bm.loops.layers.uv.active
hd = lambda p, c: (Vector((p.x, p.y, 0)) - Vector((c.x, c.y, 0))).length

# старые высоты (после finish.py): низ пластины у края 6,7 см, верх пластины 10 см, верх кольца 19,5, антенна 24,3
Z_PB, Z_PT = 0.067, 0.100
RC = Vector((-0.035, -0.004, 0))                                       # центр кольца (по меди)


def fcol(f):
    u = sum((l[uvl].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
    return px[min(int(u.y * H), H - 1), min(int(u.x * W), W - 1), :3]


def copper(f):
    c = fcol(f); return c[0] > c[2] * 1.6 and c[0] > 0.25


# --- ножки и провода ---------------------------------------------------------------------------------------------------
LEG_C = [Vector(p) for p in ((-0.095, -0.125, 0), (-0.095, 0.08, 0), (0.09, -0.095, 0), (0.13, 0.09, 0))]   # 4 ножки Tripo
def is_leg(c, f):                       # ножки (ниже края пластины или под ней у ножки) и всё бугристое дно — дно ставим новое
    return c.z < Z_PB - 0.004 or (c.z < 0.094 and f.normal.z > -0.6 and min(hd(c, l) for l in LEG_C) < 0.034) \
        or (c.z < 0.097 and f.normal.z < -0.3 and hd(c, Vector()) < 0.17)
def is_wire(c, f):
    if not copper(f): return False
    d = hd(c, RC); return d > 0.124 or (d > 0.112 and c.z < 0.112)
legs = take(bm, is_leg); print('LEGS faces', len(legs.faces)); legs.free()
wires = take(bm, is_wire); print('WIRE faces', len(wires.faces)); wires.free()
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
from mathutils.bvhtree import BVHTree
bm.faces.ensure_lookup_table(); TREE = BVHTree.FromBMesh(bm)
def thick(f):
    c = f.calc_center_median(); n = f.normal; h = TREE.ray_cast(c - n * 1e-4, -n, 0.05)
    return h[3] if h[0] is not None else 0.05
# тёмные (в тени) куски проводов: тонкие грани (до 7 мм насквозь) у переда банки (кольцо–банка) и между задом банки и
# платой (банка–плата), плюс соседние грани той же трубки (до 12 мм)
WB = [((-0.06, 0.07), (-0.125, -0.09), (0.12, 0.15)), ((0.075, 0.096), (-0.012, 0.024), (0.122, 0.145))]
inb = lambda c: any(x[0] < c.x < x[1] and y[0] < c.y < y[1] and z[0] < c.z < z[1] for x, y, z in WB)
WD = {f for f in bm.faces if inb(f.calc_center_median()) and not copper(f) and thick(f) < 0.007}
for _ in range(2):
    WD |= {g for f in list(WD) for e in f.edges for g in e.link_faces if g not in WD and inb(g.calc_center_median()) and thick(g) < 0.012}
bmesh.ops.delete(bm, geom=list(WD), context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
print('WIRE dark faces', len(WD))
# хвост провода, торчащий из торца банки (торец — плоскость y ≈ −0,100)
SP = [f for f in bm.faces if (lambda c: 0.05 < c.x < 0.10 and 0.12 < c.z < 0.155 and c.y < -0.1035)(f.calc_center_median())]
bmesh.ops.delete(bm, geom=SP, context='FACES'); print('CAN END stub faces', len(SP))
I = islands(bm); SM = [f for i in I if len(i) < 12 for f in i]
bmesh.ops.delete(bm, geom=SM, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
print('SHARDS', len(SM), 'islands left', len(I) - len([i for i in I if len(i) < 12]))

# --- дыры закрыть (дно под ножками, места проводов) ---------------------------------------------------------------------
for ring, ok in open_loops(bm):
    P = [v.co for v in ring]; print('LOOP', len(ring), ok, [round(sum(p[k] for p in P) / len(P), 3) for k in range(3)])
# нижняя кромка борта (самая длинная петля открытых рёбер; пластина Tripo наклонена — справа-спереди кромка на 9,5 см)
# — на одну высоту, затем ровное дно одной заплатой
BL = max(open_loops(bm), key=lambda r: len(r[0]))[0]
for v in BL: v.co.z = Z_PB
print('BOTTOM rim verts', len(BL))
PATCH = cap(bm, name='trap')
E = [e for e in bm.edges if len(e.link_faces) == 1]
NEW = bmesh.ops.holes_fill(bm, edges=E, sides=0)['faces'] if E else []
NEW = bmesh.ops.triangulate(bm, faces=NEW)['faces'] if NEW else []
for f in NEW:
    for l in f.loops:
        o = [x for x in l.vert.link_loops if x.face not in NEW]
        if o: l[uvl].uv = o[0][uvl].uv
E = [e for e in bm.edges if len(e.link_faces) == 1]                     # петля, касающаяся самой себя (дно у ножки)
if E:
    TF = bmesh.ops.triangle_fill(bm, edges=E, use_beauty=True, normal=Vector((0, 0, -1)))['geom']
    TF = [g for g in TF if isinstance(g, bmesh.types.BMFace)]
    for f in TF:
        if f.normal.z > 0: f.normal_flip()
        for l in f.loops:
            o = [x for x in l.vert.link_loops if x.face not in TF]
            if o: l[uvl].uv = o[0][uvl].uv
    print('TRIFILL', len(TF))
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-5)
print('OPEN after cap', sum(1 for e in bm.edges if len(e.link_faces) == 1))
print('OPEN at', [tuple(round(x, 3) for x in e.verts[0].co) for e in bm.edges if len(e.link_faces) == 1], 'nonmanifold', sum(1 for e in bm.edges if len(e.link_faces) > 2))

if STAGE == 'cut':
    me = body.data; bm.to_mesh(me); body.matrix_world = Matrix(); finish(OUT); sys.exit()

# --- текстура (старые высоты) -------------------------------------------------------------------------------------------
LEDC = Vector((0.1149, 0.0357, 0.1268)); ANTC = Vector((0.0985, 0.0975, 0))
CHIP = ((0.069, 0.094), (0.039, 0.070))
BX = ((0.062, 0.142), (0.012, 0.114))
inbx = lambda c: BX[0][0] < c.x < BX[0][1] and BX[1][0] < c.y < BX[1][1] and 0.108 < c.z < 0.15
inchip = lambda c: CHIP[0][0] < c.x < CHIP[0][1] and CHIP[1][0] < c.y < CHIP[1][1]
incan = lambda c: 0.025 < c.x < 0.125 and -0.106 < c.y < 0.005 and 0.1 < c.z < 0.18
def blue(f): c = fcol(f); return c[2] > c[0] * 1.15 and c[2] > 0.3
PART = {}
for f in bm.faces:
    c = f.calc_center_median()
    if f in PATCH or f in NEW: k = 'patch'
    elif copper(f): k = 'copper'
    elif blue(f): k = 'blue'
    elif inbx(c) and hd(c, ANTC) > 0.009: k = 'board'
    elif hd(c, ANTC) <= 0.009 and c.z > 0.115: k = 'antenna'
    elif incan(c): k = 'can'
    elif hd(c, RC) < 0.065 and c.z > 0.14: k = 'window'
    else: k = 'plate'
    PART[f] = k
from collections import Counter
print('PARTS', Counter(PART.values()))
def faces_of(*ks): return [f for f in bm.faces if PART[f] in ks]


def fix_outline(faces, k_dark, name, bin_fn=lambda P: np.floor(P[:, 2] / 0.004)):
    """тёмная обводка → тон грани (медиана по соседним текселям той же части)"""
    ys, xs, P, N = texels(bm, faces, W, H)
    c = px[ys, xs, :3]; L = lum(c); zb = bin_fn(P).astype(int); out = c.copy(); nd = 0
    for z in np.unique(zb):
        m = zb == z
        if m.sum() < 20: continue
        med = np.median(L[m]); hi = m & (L > med * 0.9); ref = np.median(c[hi], 0)
        d = m & (L < med * k_dark); nd += d.sum()
        t = smooth(med * k_dark, med * (k_dark - 0.25), L[d])[:, None]
        out[d] = c[d] * (1 - t) + ref[None] * t
    px[ys, xs, :3] = out.clip(0, 1); print('OUTLINE', name, len(ys), 'dark', int(nd))
fix_outline(faces_of('plate'), 0.6, 'plate', lambda P: np.floor(P[:, 2] / 0.005) * 100 + np.floor(np.hypot(P[:, 0], P[:, 1]) / 0.03))
fix_outline(faces_of('can'), 0.6, 'can')
fix_outline(faces_of('board'), 0.6, 'board')
fix_outline(faces_of('window'), 0.6, 'window')
fix_outline(faces_of('copper'), 0.45, 'copper', lambda P: np.floor(P[:, 2] / 0.006) * 100 + np.floor(np.arctan2(P[:, 1] - RC.y, P[:, 0] - RC.x) / 0.5))

# плата: мелкие дорожки и мусор → тон платы; остаются микросхема, линза светодиода, основание антенны
BT = [f for f in faces_of('board') if f.normal.z > 0.7]
ys, xs, P, N = texels(bm, BT, W, H)
keep = np.array([inchip(Vector(p)) or (Vector(p) - LEDC).length < 0.011 or hd(Vector(p), ANTC) < 0.012 for p in P], bool)
c = px[ys, xs, :3]; med = np.median(c[~keep], 0)
px[ys[~keep], xs[~keep], :3] = (med[None] + (c[~keep] - med[None]) * 0.15).clip(0, 1)
print('BOARD paint', int((~keep).sum()), 'keep', int(keep.sum()), 'tone', med.round(3))
# мятый мусор между микросхемой и антенной — к плоскости платы
NJ = 0
for v in bm.verts:
    if 0.094 < v.co.x < 0.13 and 0.045 < v.co.y < 0.088 and 0.115 < v.co.z < 0.15 and hd(v.co, ANTC) > 0.011 and (v.co - LEDC).length > 0.011:
        v.co.z = 0.1195; NJ += 1
print('BOARD junk verts', NJ)


def chamfer(faces, sel, k, name):
    ys, xs, P, N = texels(bm, faces, W, H)
    m = np.array([sel(Vector(p), Vector(n)) for p, n in zip(P, N)], bool)
    if not m.any(): print('CHAMFER', name, 0); return
    c = px[ys[m], xs[m], :3]; L = lum(c); ref = np.percentile(L, 70)
    tgt = np.maximum(L, ref * k)[:, None]; px[ys[m], xs[m], :3] = (c * (tgt / np.maximum(L[:, None], 1e-3))).clip(0, 1)
    print('CHAMFER', name, int(m.sum()))
    return ys[m], xs[m]
LIP = chamfer(faces_of('plate'), lambda p, n: hd(p, Vector()) > 0.158 and n.z > 0.35 and p.z > 0.105, 1.25, 'plate lip')
chamfer(faces_of('copper'), lambda p, n: p.z > 0.182 and 0.25 < n.z < 0.85, 1.15, 'ring top edge')
chamfer(faces_of('can'), lambda p, n: p.z > 0.168 and n.z > 0.3, 1.2, 'can top')
chamfer(faces_of('board'), lambda p, n: n.z < 0.7 and n.z > 0.2, 1.2, 'board edge')
def texel_uv(ys, xs, target):
    """UV текселя из набора, цвет которого ближе всего к target"""
    k = int(np.argmin(np.abs(px[ys, xs, :3] - np.asarray(target)[None]).sum(1))); return ((xs[k] + 0.5) / W, (ys[k] + 0.5) / H)
UV_BOARD = texel_uv(ys[~keep], xs[~keep], med)
cl = px[LIP[0], LIP[1], :3]; UV_EDGE = texel_uv(LIP[0], LIP[1], np.median(cl, 0))
ck = keep & np.array([inchip(Vector(p)) for p in P], bool); cc = px[ys[ck], xs[ck], :3]
UV_CHIP = texel_uv(ys[ck], xs[ck], cc[np.argsort(lum(cc))[int(len(cc) * 0.3)]])
yc, xc, _, _ = texels(bm, faces_of('can'), W, H); UV_CAN = texel_uv(yc, xc, np.median(px[yc, xc, :3], 0))
save_tex(mat, px, TEX)

# --- плата заново: ровная плита 5 × 7,5 см с фаской, микросхема, конденсатор; линза и антенна Tripo остаются -------------
LEDV = {v for f in bm.faces if PART[f] == 'blue' and inbx(f.calc_center_median()) for v in f.verts}
OLD = faces_of('board', 'antenna'); bmesh.ops.delete(bm, geom=OLD, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
PB = cap(bm, name='board')
E = [e for e in bm.edges if len(e.link_faces) == 1]
if E:
    TF = [g for g in bmesh.ops.triangle_fill(bm, edges=E, use_beauty=True, normal=Vector((0, 0, 1)))['geom'] if isinstance(g, bmesh.types.BMFace)]
    for f in TF:
        if f.normal.z < 0: f.normal_flip()
    PB += TF
KEEPV = {v for v in LEDV if v.is_valid}
NL = 0
for v in {v for f in PB for v in f.verts} - KEEPV:                       # заплата под платой — на уровень пластины
    if v.co.z > 0.108: v.co.z = 0.108; NL += 1
print('BOARD patch verts lowered', NL)
print('OPEN after board cap', sum(1 for e in bm.edges if len(e.link_faces) == 1))
for f in PB:
    for l in f.loops: l[uvl].uv = UV_BOARD
from fix_kit import cbox, cyl
def paint(F, top_uv, edge_uv=None):
    for f in F:
        uv = top_uv if (edge_uv is None or abs(f.normal.z) > 0.95 or abs(f.normal.x) > 0.95 or abs(f.normal.y) > 0.95) else edge_uv
        for l in f.loops: l[uvl].uv = uv
paint(cbox(bm, (0.074, 0.024, 0.108), (0.124, 0.106, 0.1225), 0.0018), UV_BOARD, UV_EDGE)
paint(cbox(bm, (0.079, 0.047, 0.1225), (0.097, 0.069, 0.1265), 0.0008), UV_CHIP, UV_EDGE)
S_, C_, L_, R_ = cyl(bm, (0.111, 0.068, 0.1225), (0.111, 0.068, 0.1315), 0.0042, 8); paint(S_ + C_, UV_CAN)
for f in S_ + C_: f.normal_update()
# антенна заново (мятая у Tripo): основание Ø9 мм, прут Ø2,6 мм до 19 см старой высоты (14 см после опускания), шарик
S_, C_, L_, R_ = cyl(bm, (0.100, 0.097, 0.1225), (0.100, 0.097, 0.1290), 0.0045, 8); paint(S_ + C_, UV_CAN)
S_, C_, L_, R_ = cyl(bm, (0.100, 0.097, 0.1290), (0.100, 0.097, 0.1880), 0.0013, 5); paint(S_ + C_, UV_CHIP)
S_, C_, L_, R_ = cyl(bm, (0.100, 0.097, 0.1870), (0.100, 0.097, 0.1900), 0.0022, 6); paint(S_ + C_, UV_EDGE)
# линза светодиода — ниже и круглее (у Tripo острый конус)
LB = min(v.co.z for v in LEDV if v.is_valid)
for v in LEDV:
    if v.is_valid: v.co.z = LB + (v.co.z - LB) * 0.5
print('BOARD new', len(OLD), 'old faces removed, cap', len(PB))

# --- высоты: пластина 6,7–10 → 3,5–5 см, всё выше −5 см; кольцо (медь, окно, кристалл) растянуто вверх до 15 см ---------
RINGV = {v for f in bm.faces if PART.get(f) in ('copper', 'window') or (PART.get(f) == 'blue' and hd(f.calc_center_median(), RC) < 0.07) for v in f.verts}
ZR = max(v.co.z for v in RINGV); KR = (0.150 - 0.050) / (ZR - Z_PT); print('RING top old', round(ZR, 4), 'stretch', round(KR, 3))
for v in bm.verts:
    z = v.co.z
    if z <= Z_PT + 1e-6: z1 = 0.035 + (max(z, Z_PB) - Z_PB) * (0.050 - 0.035) / (Z_PT - Z_PB)
    else:
        z1 = z - 0.050
        if v in RINGV: z1 = 0.050 + (z - Z_PT) * KR
        else:                                                           # борт пластины — бортик ~1 см (плавно от r 14 к 16 см)
            t = min(max((hd(v.co, Vector()) - 0.140) / 0.020, 0), 1); z1 = 0.050 + (z - Z_PT) * (1 - 0.55 * t)
    v.co.z = z1
lo, hi = bbox(bm); print('BOX plate part', [round(x, 4) for x in lo], [round(x, 4) for x in hi])

# --- пружины: 3 одинаковые, 3,5 см, Ø4,8 см, проволока Ø1,2 см, концы поджаты (плоские витки) -----------------------------
from fix_kit import tube
sp = bmesh.new(); sp.loops.layers.uv.new('UVMap'); suv = sp.loops.layers.uv.active
RS, RW, TURNS, SEG = 0.0180, 0.0060, 2.25, 8
def spring(cx, cy):
    n = int(TURNS * SEG); path = []
    for i in range(n + 1):
        t = i / SEG; a = 2 * math.pi * t
        u = min(max((t - 0.25) / (TURNS - 0.5), 0), 1)                  # первая и последняя четверть витка — плоские
        path.append(Vector((cx + RS * math.cos(a), cy + RS * math.sin(a), RW + u * (0.035 - 2 * RW))))
    side, caps, L, rings = tube(sp, path, RW, 5)
    for f in side + caps:
        for l in f.loops:
            p = l.vert.co; l[suv].uv = (UV_CAN[0] + (p.z - 0.017) * 0.02, UV_CAN[1] + math.atan2(p.y - cy, p.x - cx) * 0.0004)
    return len(side) + len(caps)
RP = 0.158                                                              # пружина выглядывает из-под края на 0,7 см
SPR = [(0.0, -RP), (-RP * math.sin(math.radians(60)), RP / 2), (RP * math.sin(math.radians(60)), RP / 2)]
for cx, cy in SPR: spring(cx, cy)
bmesh.ops.recalc_face_normals(sp, faces=sp.faces[:])
print('SPRINGS faces', len(sp.faces), 'tris', sum(len(f.verts) - 2 for f in sp.faces))

# --- узлы, точки ---------------------------------------------------------------------------------------------------------
LED_P = Vector((LEDC.x, LEDC.y, 0.1225 - 0.050 + 0.004))
pts = {'led': LED_P, 'fx_wave': Vector((RC.x, RC.y, 0.100)), 'grip_r': Vector((0.172, 0.0, 0.0425))}
root.location = (0, 0, 0)
objs = nodes_out(root, {'Body': (sp, Vector((0, 0, 0))), 'plate': (bm, Vector((0, 0, 0.035)))}, pts, None, [mat])
for o in objs.values():
    me = o.data; me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40))
finish(OUT)
if STAGE == 'tex':
    me = body.data; bm.to_mesh(me); body.matrix_world = Matrix(); finish(OUT); sys.exit()

"""Гермодверь бункера (bunker_blast_door): 3,0 × 0,8 × 3,0 м. Узлы: Body (рама с упорами), door (створка с петлями,
ось на левых петлях), в door — wheel (штурвал с шестернёй, ось вдоль Y), rack (рейка с тягой), bolts (три ригеля).
Точка use — 0,6 м перед створкой.

Что было (2026-12-11, Tripo по одной изометрии, 9918 тр., после finish.py rot −90, ширина 3,0):
- Tripo «запёк» изометрию: рама клином (слева глубже, чем справа), верх и низ скошены, перёд наклонён назад;
- рама и створка — один сплошной брус глубиной 0,92 м (по записи рама 0,6, створка 0,2), проёма нет;
- штурвал смещён влево (центр x −0,26 при центре створки −0,02), шестерня маленькая и ниже оси, рейка обрывается
  у обода; вокруг штурвала на створке осколки-иглы;
- ригели 0,70 / 1,52 / 2,32 м, тяга 0,51–2,50, упоры на правой стойке напротив ригелей; петли 0,41–0,93 и 1,97–2,47.
Что сделано:
- перекос снят аффинно: края по прямым, перёд в одну плоскость (y −0,38);
- от бруса оставлена передняя оболочка (до y −0,33): створка вытянута назад до толщины 0,22, рама — до глубины
  0,62, проём сквозной, в глубине проёма тёмная заглушка; перёд створки и рамы выровнен в плоскость, следы снятых
  деталей закрыты заплатами цвета краски, место под старым штурвалом и рейкой перекрашено краской створки;
- поверх мятого переда створки (x −1,17…1,14, z 0,40…2,69) — ровный замкнутый лист на 1,5 мм впереди со своей
  полосой текстуры (картинка 2048×3072, низ — краска чистого участка створки); полоса внизу створки — Tripo;
- штурвал (обод, спицы, ступица Tripo) перенесён к центру створки (x 0); старая шестерня и осколки удалены,
  новая шестерня на оси штурвала за ступицей, зубья входят в зубья новой рейки;
- рейка построена заново: от x −0,30 (за штурвалом) до тяги, верх зубьев 1,34 под ступицей; тяга Tripo;
- ригели отделены от тяги и упоров (узел bolts), упоры остались на раме.
Ригели оставлены на 0,70 / 1,52 / 2,32 м: верхний уже на 2,35, средний на высоте оси штурвала (1,56; в записи ось
1,4 — отсюда 1,4), шаг ровный 0,8; опустить средний к 1,4 нельзя — там рейка.
brun.sh finish.py bunker_blast_door → brun.sh bunker_blast_door_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, node, empty, check_open, UVSource, open_loops
from tools8a_kit import decimate_to, tex_image, tex_pixels, raster, save_tex
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
ID = 'bunker_blast_door'
TRIPO = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo')
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
uvl = bm.loops.layers.uv.active

# ---------------------------------------------------------------- перекос Tripo
P = np.array([v.co[:] for v in bm.verts])
fitl = lambda u, v: np.linalg.lstsq(np.c_[u, np.ones(len(u))], v, rcond=None)[0]
zs = np.arange(0.1, 2.9, 0.2); xs = np.arange(-1.4, 1.3, 0.2)
fl = fitl(zs, [P[abs(P[:, 2] - z) < 0.1, 0].min() for z in zs]); fr = fitl(zs, [P[abs(P[:, 2] - z) < 0.1, 0].max() for z in zs])
ft = fitl(xs, [P[abs(P[:, 0] - x) < 0.1, 2].max() for x in xs]); fb = fitl(xs, [P[abs(P[:, 0] - x) < 0.1, 2].min() for x in xs])
m = ((((P[:, 0] < -1.37) | (P[:, 0] > 1.40)) & (P[:, 2] > 0.1) & (P[:, 2] < 2.9)) | ((P[:, 2] > 2.82) & (P[:, 2] < 2.95))) & (P[:, 1] < -0.2)
Q = P[m]
for _ in range(4):
    A = np.c_[np.ones(len(Q)), Q[:, 0], Q[:, 2]]; cf = np.linalg.lstsq(A, Q[:, 1], rcond=None)[0]; r = Q[:, 1] - A @ cf
    Q = Q[abs(r) < max(0.01, 3 * np.std(r))]
for v in bm.verts:
    x, y, z = v.co
    xl, xr = fl[0] * z + fl[1], fr[0] * z + fr[1]; zb, zt = fb[0] * x + fb[1], ft[0] * x + ft[1]
    v.co = Vector((-1.5 + 3.0 * (x - xl) / (xr - xl), y - (cf[0] + cf[1] * x + cf[2] * z) - 0.36, 3.0 * (z - zb) / (zt - zb)))
zmin = min(v.co.z for v in bm.verts)
for v in bm.verts: v.co.z -= zmin
uvs = UVSource(bm)

# ---------------------------------------------------------------- размеры (после выравнивания)
YF, YB, YH = -0.38, -0.33, -0.386          # перёд; срез оболочки; срез деталей от поверхности
LX0, LX1, LZ1 = -1.185, 1.15, 2.70         # створка (середины швов)
HUB = Vector((-0.262, 0, 1.557)); XW = 0.0 # ступица штурвала: было / стало по x
GEAR0 = Vector((-0.25, 0, 1.30))           # старая шестерня
BANDS = [(0.52, 0.92), (1.36, 1.72), (2.12, 2.52)]   # ригели и упоры по высоте
HAX = Vector((-1.20, -0.485, 0))           # ось петель
YDOOR, YFRAME = YF + 0.22, YF + 0.62       # зад створки, зад рамы

def dh(c): return math.hypot(c.x - HUB.x, c.z - HUB.z)
def inleaf(c): return LX0 < c.x < LX1 and c.z < LZ1

# ---------------------------------------------------------------- оболочка и срез деталей
cut(bm, (0, YB, 0), (0, 1, 0))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > YB], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
cut(bm, (0, YH, 0), (0, 1, 0))
cut(bm, (0.735, 0, 0), (1, 0, 0), lambda c: c.y < YH and 1.05 < c.z < 1.45 and 0.6 < c.x < 0.85)
for z0, z1 in BANDS:
    for xc in (0.93, 1.17):
        cut(bm, (xc, 0, 0), (1, 0, 0), lambda c: c.y < YH and z0 < c.z < z1 and 0.85 < c.x < 1.3)
HB = [(0.3, 1.0), (1.9, 2.55)]               # петли по высоте
def hband(c): return any(z0 < c.z < z1 for z0, z1 in HB)
# швы створки: плоскости x = LX0, x = LX1, z = LZ1 (петли режутся по шву: половина на раме, половина на створке)
cut(bm, (LX0, 0, 0), (1, 0, 0), lambda c: (c.y >= YH or hband(c)) and -1.27 < c.x < -1.10 and c.z < LZ1 + 0.06)
cut(bm, (LX1, 0, 0), (1, 0, 0), lambda c: c.y >= YH and 1.08 < c.x < 1.22 and c.z < LZ1 + 0.06)
cut(bm, (0, 0, LZ1), (0, 0, 1), lambda c: c.y >= YH and LX0 - 0.06 < c.x < LX1 + 0.06 and 2.6 < c.z < 2.8)

def hw(c): return c.y < YH
def is_gear0(c): return hw(c) and math.hypot(c.x - GEAR0.x, c.z - GEAR0.z) < 0.15 and c.y > -0.435 and dh(c) < 0.45
def is_rackhole(c): return hw(c) and dh(c) < 0.45 and c.x > 0.07 and 1.10 < c.z < 1.37
def is_wheel(c): return hw(c) and dh(c) < 0.64 and not is_gear0(c) and not is_rackhole(c)
def is_rack0(c): return hw(c) and -0.30 < c.x < 0.735 and 1.05 < c.z < 1.45 and not is_wheel(c)
def is_bar(c): return hw(c) and 0.735 < c.x < 0.93 and 0.4 < c.z < 2.65
def is_rod(c): return hw(c) and 0.93 < c.x < 1.17 and any(z0 < c.z < z1 for z0, z1 in BANDS)
def is_hinge(c): return hw(c) and LX0 < c.x < -0.85 and hband(c)
def is_fin(c): return hw(c) and inleaf(c) and dh(c) < 0.8

wheel = take(bm, lambda c, f: is_wheel(c))
take(bm, lambda c, f: is_gear0(c) or is_rackhole(c) or is_rack0(c)).free()
bar = take(bm, lambda c, f: is_bar(c))
rods = take(bm, lambda c, f: is_rod(c))
take(bm, lambda c, f: is_fin(c) and not is_hinge(c)).free()
door = take(bm, lambda c, f: (not hw(c) and inleaf(c)) or is_hinge(c) or (hw(c) and LX0 < c.x < 1.10 and c.z < LZ1))
frame = bm
print('PIECES', {k: len(b.faces) for k, b in (('wheel', wheel), ('bar', bar), ('rods', rods), ('door', door), ('frame', frame))})

# ---------------------------------------------------------------- перёд в плоскость, заплаты
def flatten(b):
    """следы срезанных деталей (между срезом YH и передом YF) — в плоскость переда"""
    for v in b.verts:
        if YH - 0.0005 <= v.co.y < YF: v.co.y = YF

def cap_loops(b, keep=lambda ring: False, uv=None, name=''):
    """закрыть петли открытых рёбер, кроме keep(ring); uv(ring) → точка атласа или None (цвет соседней грани)"""
    n = 0
    for ring, ok in open_loops(b):
        if not ok or len(ring) < 3 or keep(ring): continue
        try: f = b.faces.new(list(reversed(ring)))
        except ValueError: continue
        for l in f.loops:                               # обход как у соседей (рёбра в разные стороны), иначе перевернуть
            o = [x for x in l.edge.link_loops if x.face is not f]
            if o:
                if o[0].vert == l.vert: f.normal_flip()
                break
        f.normal_update(); u = uv(ring) if uv else None
        if u is None:
            lp = [l for l in ring[0].link_loops if l.face is not f]; u = tuple(lp[0][b.loops.layers.uv.active].uv) if lp else (0.5, 0.5)
        tr = bmesh.ops.triangulate(b, faces=[f], quad_method='BEAUTY', ngon_method='BEAUTY')['faces']
        for t in tr:
            t.smooth = True
            for l in t.loops: l[b.loops.layers.uv.active].uv = u
        n += 1
    print('CAP', name, n)

def on_seam(v):
    c = v.co
    return (abs(c.y - YB) < 0.003 or (abs(c.x - LX0) < 0.002 and c.z < LZ1 + 0.06) or (abs(c.x - LX1) < 0.002 and c.z < LZ1 + 0.06)
            or (abs(c.z - LZ1) < 0.002 and LX0 - 0.06 < c.x < LX1 + 0.06))
on_back = lambda ring: any(on_seam(v) for v in ring)
img = tex_image(mat); TW, TH = img.size; src = tex_pixels(img).copy(); px = src.copy()
def texel(uv): return src[min(int(uv[1] * TH), TH - 1), min(int(uv[0] * TW), TW - 1), :3]
cand = [uvs.at((x, YF, z)) for x in np.linspace(-0.8, 0.65, 24) for z in np.linspace(0.4, 0.7, 8)]
cc = np.array([texel(u) for u in cand]); med = np.median(cc, 0)
UV_LEAF = cand[int(np.argmin(((cc - med) ** 2).sum(1)))]           # заплаты — средний тон краски створки
UV_FRAME = uvs.at((-1.35, YF, 1.5)); UV_DARK = uvs.at((0.5, -0.40, 1.15))
flatten(door); flatten(frame)
cap_loops(door, on_back, lambda ring: UV_LEAF, 'door')
cap_loops(frame, on_back, None, 'frame')
for n, b in (('wheel', wheel), ('bar', bar), ('rods', rods)): cap_loops(b, name=n)

# ---------------------------------------------------------------- вытянуть назад
def face_uv(b, faces, fn):
    u = b.loops.layers.uv.active
    for f in faces:
        t = fn(f.calc_center_median())
        for l in f.loops: l[u].uv = t

def extrude_back(b, ynew, uvp, name):
    ed = [e for e in b.edges if len(e.link_faces) == 1 and all(on_seam(v) for v in e.verts)]
    r = bmesh.ops.extrude_edge_only(b, edges=ed)
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]; nf = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]
    for v in nv: v.co.y = ynew
    face_uv(b, nf, lambda c: uvs.at((c.x, min(c.y, YB), c.z)))
    cap_loops(b, uv=lambda ring: uvp, name=name + '_back')
    print('EXTRUDE', name, len(ed), 'edges ->', len(nf), 'faces')

extrude_back(door, YDOOR, UV_LEAF, 'door')
extrude_back(frame, YFRAME, UV_FRAME, 'frame')
# тёмная глубина проёма
q = [frame.verts.new(p) for p in ((LX0 - 0.03, YFRAME - 0.01, 0), (LX0 - 0.03, YFRAME - 0.01, LZ1 + 0.03),
                                  (LX1 + 0.03, YFRAME - 0.01, LZ1 + 0.03), (LX1 + 0.03, YFRAME - 0.01, 0))]
fq = frame.faces.new(q); fq.normal_update()
if fq.normal.y > 0: fq.normal_flip()
face_uv(frame, [fq], lambda c: UV_DARK)

# ---------------------------------------------------------------- штурвал, шестерня, рейка
bmesh.ops.translate(wheel, vec=Vector((XW - HUB.x, 0, 0)), verts=wheel.verts)
HUB1 = Vector((XW, 0, HUB.z))

def prism(b, pts, y0, y1):
    """многоугольник pts (x, z) → призма от y0 до y1"""
    F = [b.verts.new((x, y0, z)) for x, z in pts]; B = [b.verts.new((x, y1, z)) for x, z in pts]; out = []
    n = len(pts)
    for i in range(n): out.append(b.faces.new((F[i], F[(i + 1) % n], B[(i + 1) % n], B[i])))
    out.append(b.faces.new(F)); out.append(b.faces.new(list(reversed(B))))
    bmesh.ops.recalc_face_normals(b, faces=out)
    return bmesh.ops.triangulate(b, faces=out, quad_method='BEAUTY', ngon_method='BEAUTY')['faces']

RT_TOP, RT_ROOT, R_BOT = 1.34, 1.29, 1.13  # рейка: верх зубьев, впадины, низ
NT = 14; RG1 = HUB1.z - RT_ROOT; RG0 = HUB1.z - RT_TOP   # шестерня: вершины зубьев до впадин рейки
gp = []
for k in range(NT):
    a0 = 2 * math.pi * k / NT; s = 2 * math.pi / NT
    for t, r in ((0.0, RG0), (0.18, RG0), (0.32, RG1), (0.68, RG1), (0.82, RG0)):
        a = a0 + t * s - math.pi / 2 + s * 0.5; gp.append((HUB1.x + r * math.cos(a), HUB1.z + r * math.sin(a)))
UV_G1, UV_G2 = uvs.at((GEAR0.x, -0.42, GEAR0.z)), uvs.at((GEAR0.x + 0.07, -0.41, GEAR0.z + 0.07))
gf = prism(wheel, gp, -0.392, -0.428)
ax = prism(wheel, [(HUB1.x + 0.07 * math.cos(2 * math.pi * k / 12), HUB1.z + 0.07 * math.sin(2 * math.pi * k / 12)) for k in range(12)], YF + 0.002, -0.47)
face_uv(wheel, gf + ax, lambda c: UV_G1)

rack = bar
PITCH = 2 * math.pi * (RG0 + RG1) / 2 / NT
rf = prism(rack, [(-0.30, R_BOT), (0.75, R_BOT), (0.75, RT_ROOT), (-0.30, RT_ROOT)], YF + 0.004, -0.47)
x = -0.27
while x < 0.70:
    rf += prism(rack, [(x, RT_ROOT - 0.005), (x + 0.055, RT_ROOT - 0.005), (x + 0.042, RT_TOP), (x + 0.013, RT_TOP)], YF + 0.006, -0.465)
    x += PITCH
UV_R1, UV_R2 = uvs.at((0.5, -0.47, 1.2)), uvs.at((0.5, -0.43, 1.33))
u = rack.loops.layers.uv.active
for f in rf:
    f.normal_update(); t = UV_R2 if f.normal.z > 0.5 else UV_R1
    for l in f.loops: l[u].uv = t
print('GEAR R', round(RG0, 3), round(RG1, 3), 'PITCH', round(PITCH, 4))

# ---------------------------------------------------------------- краска створки под старым штурвалом и рейкой
mt = mat
door.faces.ensure_lookup_table(); ul = door.loops.layers.uv.active
skin = [f for f in door.faces if YH - 0.001 < f.calc_center_median().y < YF + 0.01]
rep = [f for f in skin if dh(f.calc_center_median()) < 0.80 or (-1.17 < f.calc_center_median().x < 0.73 and 0.74 < f.calc_center_median().z < 2.64)]

def sample_at(p):
    """краска створки из чистой полосы x −0,85…0,70, z 0,42…0,72 (зеркально по высоте)"""
    t = (p.z - 0.42) % 0.60; z = 0.42 + (t if t < 0.30 else 0.60 - t)
    t = (p.x + 0.85) % 3.10; x = -0.85 + (t if t < 1.55 else 3.10 - t)
    return texel(uvs.at((x, YF, z)))

n = 0
for f in rep:
    L = f.loops
    for i in range(1, len(L) - 1):
        T = [L[0], L[i], L[i + 1]]
        U = np.array([(l[ul].uv.x * TW, l[ul].uv.y * TH) for l in T]); X = [l.vert.co.copy() for l in T]
        x0, x1 = int(max(U[:, 0].min() - 1, 0)), int(min(U[:, 0].max() + 2, TW)); y0, y1 = int(max(U[:, 1].min() - 1, 0)), int(min(U[:, 1].max() + 2, TH))
        if x1 <= x0 or y1 <= y0: continue
        A, Bq, C = U
        d = (Bq[1] - C[1]) * (A[0] - C[0]) + (C[0] - Bq[0]) * (A[1] - C[1])
        if abs(d) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        l1 = ((Bq[1] - C[1]) * (gx - C[0]) + (C[0] - Bq[0]) * (gy - C[1])) / d
        l2 = ((C[1] - A[1]) * (gx - C[0]) + (A[0] - C[0]) * (gy - C[1])) / d
        l3 = 1 - l1 - l2; ins = (l1 >= -0.05) & (l2 >= -0.05) & (l3 >= -0.05)
        for j, k in zip(*np.nonzero(ins)):
            p = X[0] * l1[j, k] + X[1] * l2[j, k] + X[2] * l3[j, k]
            px[y0 + j, x0 + k, :3] = sample_at(p); n += 1
print('REPAINT texels', n)

# ---------------------------------------------------------------- новый лист переда створки
# После снятия деталей перёд створки вокруг штурвала и рейки — складки и следы старой шестерни.
# Поверх кладём ровный лист на 1,5 мм впереди (сетка 0,1 м). Своё место в текстуре: картинка
# становится выше на половину, в новой полосе — краска чистого участка (sample_at), z вдоль u, x вдоль v.
PX0, PX1, PZ0, PZ1 = -1.17, 1.14, 0.40, 2.685
H0 = TH // 2; H2 = TH + H0; PAD = 3
nx, nz = 23, 23
def puv(x, z):
    return ((PAD + (z - PZ0) / (PZ1 - PZ0) * (TW - 2 * PAD)) / TW, (PAD + (x - PX0) / (PX1 - PX0) * (H0 - 2 * PAD)) / H2)
ext = np.zeros((H2, TW, px.shape[2]), np.float32); ext[H0:] = px; ext[:H0, :, 3] = 1.0
for r in range(H0):
    x = PX0 + (r + 0.5 - PAD) / (H0 - 2 * PAD) * (PX1 - PX0)
    for c in range(TW):
        z = PZ0 + (c + 0.5 - PAD) / (TW - 2 * PAD) * (PZ1 - PZ0)
        ext[r, c, :3] = sample_at(Vector((x, YF, z)))
for b in (door, frame, wheel, rack, rods):
    u = b.loops.layers.uv.active
    for f in b.faces:
        for l in f.loops: l[u].uv.y = (l[u].uv.y * TH + H0) / H2
G = [[door.verts.new((PX0 + i * (PX1 - PX0) / nx, YF - 0.0015, PZ0 + j * (PZ1 - PZ0) / nz)) for j in range(nz + 1)] for i in range(nx + 1)]
ul = door.loops.layers.uv.active
for i in range(nx):
    for j in range(nz):
        f = door.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1])); f.normal_update()
        if f.normal.y > 0: f.normal_flip()
        f.smooth = False
        for l in f.loops: l[ul].uv = puv(l.vert.co.x, l.vert.co.z)
# кромка листа назад до переда створки и задняя крышка — лист замкнут
ring = [G[i][0] for i in range(nx + 1)] + [G[nx][j] for j in range(1, nz + 1)] + [G[i][nz] for i in range(nx - 1, -1, -1)] + [G[0][j] for j in range(nz - 1, 0, -1)]
back = [door.verts.new((v.co.x, YF + 0.003, v.co.z)) for v in ring]
for k in range(len(ring)):
    f = door.faces.new((ring[k], ring[k - 1], back[k - 1], back[k])); f.normal_update(); f.smooth = False
    c = f.calc_center_median(); o = Vector(((PX0 + PX1) / 2, YF, (PZ0 + PZ1) / 2))
    if f.normal.dot(c - o) < 0: f.normal_flip()
    for l in f.loops: l[ul].uv = puv(min(max(l.vert.co.x, PX0), PX1), min(max(l.vert.co.z, PZ0), PZ1))
fb = door.faces.new(back); fb.normal_update()
if fb.normal.y < 0: fb.normal_flip()
for l in fb.loops: l[ul].uv = puv(l.vert.co.x, l.vert.co.z)
print('PANEL', nx * nz, 'quads, tex', TW, 'x', H2)
save_tex(mt, ext, f'{TRIPO}/{ID}/{ID}_tex.jpg')

# ---------------------------------------------------------------- узлы
for n, b in (('door', door), ('frame', frame), ('wheel', wheel), ('rack', rack), ('rods', rods)): check_open(n, b)
allv = [v.co.y for b in (door, frame, wheel, rack, rods) for v in b.verts]
dy = -(min(allv) + max(allv)) / 2
for b in (door, frame, wheel, rack, rods): bmesh.ops.translate(b, vec=Vector((0, dy, 0)), verts=b.verts)
D = Vector((0, dy, 0))
lo_r = Vector([min(v.co[i] for v in rods.verts) for i in range(3)]); hi_r = Vector([max(v.co[i] for v in rods.verts) for i in range(3)])
for o in list(bpy.data.objects):
    if o is not root: bpy.data.objects.remove(o)
B = node(frame, 'Body', [mat], root, Vector((0, 0, 0)))
dr = node(door, 'door', [mat], root, HAX + D)
node(wheel, 'wheel', [mat], dr, Vector((XW, -0.47, HUB.z)) + D)
node(rack, 'rack', [mat], dr, Vector((0.22, -0.42, (R_BOT + RT_TOP) / 2)) + D)
node(rods, 'bolts', [mat], dr, (lo_r + hi_r) / 2)
empty('use', root, Vector(((LX0 + LX1) / 2, YF - 0.6, 0)) + D)
bpy.context.view_layer.update()
decimate_to(11000)
finish(OUT)

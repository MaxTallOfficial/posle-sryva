"""Ткацкий станок 2: переделка после замечания пользователя 2026-12-10 «Весь дырявый».

Что было не так (loom_2.glb после loom2_fix.py, 14 601 треугольник, 821 остров, 11 745 открытых рёбер):
- помост — россыпь осколков Tripo: зубцы и ступеньки на краях досок, рваное дно, лаги внизу продавлены, кабель мотора
  кончался в воздухе над досками и торчал из-под помоста;
- ремизки (узел heddles) — каша: «щётка» бахромы с плоскими осколками, рваные пластины, золотые зубья под ними;
  такая же бахрома свисала с бруса перед ремизками на основу; в основе разрезы-клинья;
- валы (узел rollers) без торцов, концы — рваные иглы; копия-сшивка ремизок из loom2_fix.py дала швы;
- ванна — тонкие односторонние стенки, за ванной до 1,3 м торчала золотая пластина-«стена»; масло с рваным краем.

Что сделано (чистая геометрия, текстура — родной атлас Tripo: грань берёт ближайший треугольник нужного места
родной модели и продолжает его UV, как в loom1_rebuild.py; ровные части — на малый участок атласа нужного цвета):
- помост заново: 12 досок поперёк (вдоль x) с фаской — стык досок даёт V-канавку, без сквозных щелей; верх досок
  продолжает родной рисунок досок помоста (та же точка xy), торцы и бока — с родных боков помоста; три лаги вдоль y;
- ванна заново: сплошная коробка из чёрной стали с отбортовкой, масло — ровная золотая гладь на 0,87, четыре ножки;
  золотая пластина за ванной и старые стенки сняты (боковые стойки валов, ремень и стойки сушилки сохранены);
- основа — ровный слой нитей с полосами от грудницы до заднего навоя (UV с передней части родной основы);
  бахрома под брусом и в основе снята;
- узел heddles заново: две стальные ремизки во всю ширину, галева с глазками на уровне основы, две подвески к крюкам;
- новый узел batan: стальной брус с бердом перед ремизками (точка поворота — низ берда);
- узел rollers заново: три равных толстых вала с торцами и осями в боковых стойках; передний и задний над маслом,
  средний наполовину в масле;
- кабель мотора заново и на атласе (тёмная резина), входит в помост;
- мелкие осколки (острова до 8 граней меньше 4 см) сняты.

Замеры: помост x ±1,27, y ±1,48, низ досок 0,12, верх 0,27; лаги x −1,10 / 0 / 1,10. Ванна x ±1,15, y 0,27…1,25,
дно 0,45, отбортовка 0,92, масло 0,87. Валы r 0,11, y 0,48 / 0,75 / 1,02, z 1,02 / 0,87 / 1,02, x ±0,96, оси до ±1,06.
Основа z 0,785, x −0,82…0,29, y −1,17…0,02. Ремизки y −0,625 и −0,535, x −0,83…0,30, z 0,70…1,20.
Батан y −0,80…−0,74, брус z 0,90…0,98, бердо 0,72…0,90.

brun.sh art/source/tripo/loom2_rebuild.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform, interpolate_bezier

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = bpy.data.objects['Body']; root = ob.parent; M = ob.matrix_world.copy(); Mi = M.inverted()
MAT = ob.data.materials[0]; MAT.use_backface_culling = False
img = [n.image for n in MAT.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0]
W, H = img.size; PX = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(PX); PX = PX.reshape(H, W, 4)

bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(M); uvl = bm.loops.layers.uv.active
tri0 = len(bm.faces)

def fuv(f):
    u = sum(l[uvl].uv.x for l in f.loops) / len(f.loops); v = sum(l[uvl].uv.y for l in f.loops) / len(f.loops)
    return PX[int(min(max(v, 0), .9999) * H), int(min(max(u, 0), .9999) * W), :3]
def inbox(c, lo, hi): return all(lo[i] < c[i] < hi[i] for i in range(3))
def grey(f):   # светлая тёплая сталь станины
    r, g, b = fuv(f); return 0.45 < r < 0.8 and 0.05 < r - b < 0.2 and r - g < 0.12 and g >= b
def dark(f):
    r, g, b = fuv(f); return max(r, g, b) < 0.25 and abs(r - b) < 0.08
def gold(f):
    r, g, b = fuv(f); return r > 0.5 and g > 0.3 and b < 0.25
def stripe(f):
    r, g, b = fuv(f); return (b > r and b > 0.25) or (r > 0.55 and g > 0.4 and b < 0.3)
def wood(f):
    r, g, b = fuv(f); return r > g > b and r > 0.3 and r - b > 0.12

# ---------- источники текстуры ----------
class Src:
    def __init__(self, faces, name, target=None):
        self.V = []; self.uv = []; T = {0: [], 1: [], 2: []}; self.idx = {0: [], 1: [], 2: []}
        for f in faces:
            L = f.loops; n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for i in range(1, len(L) - 1):
                k0 = len(self.V)
                for l in (L[0], L[i], L[i + 1]): self.V.append(l.vert.co.copy()); self.uv.append(Vector((l[uvl].uv.x, l[uvl].uv.y, 0)))
                T[ax].append((k0, k0 + 1, k0 + 2)); self.idx[ax].append(k0 // 3)
        self.trees = {ax: BVHTree.FromPolygons(self.V, T[ax]) for ax in T if T[ax]}
        allT = T[0] + T[1] + T[2]; self.all = BVHTree.FromPolygons(self.V, allT); self.allidx = self.idx[0] + self.idx[1] + self.idx[2]
        print('SRC', name, len(allT)); assert allT, name
        # якорь — центр самого крупного треугольника (для ровных частей)
        def score(i):
            ar = (self.V[3*i+1]-self.V[3*i]).cross(self.V[3*i+2]-self.V[3*i]).length
            if target is None: return ar
            c = (self.uv[3*i] + self.uv[3*i+1] + self.uv[3*i+2]) / 3
            px = PX[int(min(max(c.y, 0), .9999) * H), int(min(max(c.x, 0), .9999) * W), :3]
            return ar ** 0.25 / (0.02 + sum(abs(px[j] - target[j]) for j in range(3)))
        best = max(range(len(allT)), key=score)
        self.anchor = (self.V[3*best] + self.V[3*best+1] + self.V[3*best+2]) / 3
    def tri(self, p, n=None):
        if n is not None:
            ax = max(range(3), key=lambda i: abs(n[i]))
            if ax in self.trees:
                i = self.idx[ax][self.trees[ax].find_nearest(p)[2]]
                return [self.V[3 * i + k] for k in range(3)], [self.uv[3 * i + k] for k in range(3)]
        i = self.allidx[self.all.find_nearest(p)[2]]
        return [self.V[3 * i + k] for k in range(3)], [self.uv[3 * i + k] for k in range(3)]

def texture(faces, src, mapfn, layer, bynormal=True):
    for g in faces:
        c = sum((v.co for v in g.verts), Vector()) / len(g.verts)
        g.normal_update(); P, U = src.tri(mapfn(c, c), g.normal if bynormal else None)
        for l in g.loops:
            q = barycentric_transform(mapfn(l.vert.co, c), P[0], P[1], P[2], U[0], U[1], U[2])
            l[layer].uv = (q.x, q.y)

def flat(faces, src, layer, k=0.04):
    """ровная часть: все грани на малый участок вокруг якоря источника (цвет с атласа, лёгкая вариация)"""
    A = src.anchor
    texture(faces, src, lambda p, c: A + (p - c) * k + Vector((0.002 * math.sin(c.x * 9), 0.002 * math.sin(c.y * 7), 0)), layer, False)

C = [(f, f.calc_center_median()) for f in bm.faces]
S_TOP = Src([f for f, c in C if f.normal.z > 0.8 and 0.22 < c.z < 0.31 and wood(f)], 'deck_top')
S_SIDE = Src([f for f, c in C if abs(f.normal.z) < 0.4 and 0.13 < c.z < 0.27 and (abs(c.x) > 1.18 or abs(c.y) > 1.40) and wood(f)], 'deck_side')
S_SKID = Src([f for f, c in C if c.z < 0.11 and wood(f)] or [f for f, c in C if c.z < 0.11], 'skid')
S_STEEL = Src([f for f, c in C if inbox(c, (-0.95, -1.35, 0.35), (0.55, -0.1, 1.6)) and grey(f)], 'steel', (0.66, 0.61, 0.55))
S_DARK = Src([f for f, c in C if inbox(c, (-1.2, 0.2, 0.45), (1.2, 0.36, 0.86)) and dark(f)], 'bath_dark')
S_OIL = Src([f for f, c in C if inbox(c, (-1.0, 0.35, 0.84), (1.0, 1.2, 0.9)) and f.normal.z > 0.7 and gold(f)], 'oil')
S_WARP = Src([f for f, c in C if inbox(c, (-0.8, -1.15, 0.75), (0.25, -0.80, 0.82)) and abs(f.normal.z) > 0.6 and stripe(f)], 'warp')

# ---------- снос ----------
def islands(faces):
    fs = set(faces); seen = set(); out = []
    for f in faces:
        if f in seen: continue
        st = [f]; seen.add(f); comp = []
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h in fs and h not in seen: seen.add(h); st.append(h)
        out.append(comp)
    return out
def bbox(comp):
    P = [v.co for f in comp for v in f.verts]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])

kill = set(); why = {}
def k(f, w): kill.add(f); why[w] = why.get(w, 0) + 1
for f in bm.faces:
    if all(v.co.z < 0.285 for v in f.verts): k(f, 'deck')
BATH_LO, BATH_HI = Vector((-1.19, 0.23, 0.28)), Vector((1.19, 1.27, 1.34))
for comp in islands(list(bm.faces)):
    lo, hi = bbox(comp); n = len(comp)
    if n <= 8 and (hi - lo).length < 0.04: [k(f, 'speck') for f in comp]; continue
    # бахрома основы, под брусом и в ремизках
    if n < 90 and inbox(lo, (-0.87, -0.98, 0.72), (0.34, 0.06, 1.31)) and inbox(hi, (-0.87, -0.98, 0.72), (0.34, 0.06, 1.31)):
        [k(f, 'fringe') for f in comp]; continue
    if n <= 14 and sum(g.calc_area() for g in comp) < 0.05 and inbox((lo + hi) / 2, (-0.93, -0.76, 0.70), (0.42, -0.25, 1.1)):
        [k(f, 'heddle_rest') for f in comp]; continue                              # обрывки старых ремизок у стоек
    if n < 200 and inbox(lo, (-1.15, 0.40, 0.83), (-0.70, 1.25, 1.32)) and inbox(hi, (-1.15, 0.40, 0.83), (-0.70, 1.25, 1.32)):
        [k(f, 'left_bar') for f in comp]; continue                                  # битая левая стойка валов
    protect = lo.y < 0.1 or hi.y > 1.36 or hi.z > 1.5 or (abs(lo.x) > 0.84 and abs(hi.x) > 0.84 and hi.z > 1.0 and lo.x * hi.x > 0)
    if protect: continue
    for f in comp:
        if any(inbox(v.co, BATH_LO, BATH_HI) for v in f.verts) and all(inbox(v.co, BATH_LO - Vector((0.05, 0.05, 0.05)), BATH_HI + Vector((0.05, 0.05, 0.05))) for v in f.verts):
            k(f, 'bath')
for f, c in C:
    if f in kill: continue
    if inbox(c, (-0.85, -1.19, 0.745), (0.32, 0.04, 0.83)) and abs(f.normal.z) > 0.4: k(f, 'warp')
    elif inbox(c, (-0.85, -1.30, 0.735), (0.32, -1.16, 0.80)) and (stripe(f) or gold(f)): k(f, 'warp_lip')   # передний край старой основы
    elif inbox(c, (-0.14, -1.01, 0.30), (-0.03, -0.80, 0.42)): k(f, 'float')      # чёрный обломок в воздухе под станком
    elif (inbox(c, (-0.71, -0.76, 1.08), (-0.60, -0.40, 1.22)) or inbox(c, (0.08, -0.76, 1.08), (0.19, -0.40, 1.22))): k(f, 'hook_tip')  # иглы концов крюков
    elif inbox(c, (-1.12, 0.30, 0.45), (1.12, 1.22, 0.90)): k(f, 'bath_in')       # всё внутри ванны ниже отбортовки
    elif inbox(c, (-1.2, 0.2, 0.28), (1.2, 1.27, 0.86)) and abs(c.x) > 0.88: k(f, 'bath_end')  # низ старых торцов ванны под стойками валов
    elif abs(c.x) < 1.08 and any((Vector((c.y, c.z)) - Vector(q)).length < 0.125 for q in ((0.48, 1.02), (0.75, 0.87), (1.02, 1.02))) and c.y < 1.26:
        k(f, 'roller_old')                                                          # остатки старых валов
    elif 0.96 < abs(c.x) < 1.2 and any((Vector((c.y, c.z)) - Vector(q)).length < 0.13 for q in ((0.48, 1.02), (0.75, 0.87), (1.02, 1.02))) and (gold(f) or wood(f)):
        k(f, 'roller_end')
# иглы (длинные грани нулевой ширины) и острова-проволоки среди оставшихся родных граней
for f in bm.faces:
    if f in kill: continue
    P = [v.co for v in f.verts]
    L = max((P[i] - P[(i + 1) % len(P)]).length for i in range(len(P)))
    if False and L > 0.25 and 2 * f.calc_area() / L < 0.012: k(f, 'sliver')   # иглы не снимаю: рвёт поверхности досок и брусьев
for comp in islands([f for f in bm.faces if f not in kill]):
    lo, hi = bbox(comp); d = sorted(hi - lo)
    if hi.y < 1.25 and d[2] > 0.25 and sum(g.calc_area() for g in comp) / d[2] < 0.03: [k(f, 'wire') for f in comp]
print('KILL', why)
bmesh.ops.delete(bm, geom=list(kill), context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
old_tris = sum(len(f.verts) - 2 for f in bm.faces)

# ---------- построение ----------
def quad(vs, out, smooth=False):
    f = bm.faces.new(vs); f.material_index = 0; f.smooth = smooth; out.append(f); return f
def sweep(rings, closed, out, smooth=False):
    for i in range(len(rings) - 1):
        n = len(rings[i])
        for kk in range(n if closed else n - 1):
            j = (kk + 1) % n
            quad((rings[i][kk], rings[i][j], rings[i + 1][j], rings[i + 1][kk]), out, smooth)
def boxg(lo, hi, nx=1, out=None, axis=0):
    """коробка, разбитая по оси axis на nx частей"""
    lo, hi = Vector(lo), Vector(hi); o = [i for i in range(3) if i != axis]
    R = []
    for i in range(nx + 1):
        t = lo[axis] + (hi[axis] - lo[axis]) * i / nx; ring = []
        for (p, q) in ((lo[o[0]], lo[o[1]]), (hi[o[0]], lo[o[1]]), (hi[o[0]], hi[o[1]]), (lo[o[0]], hi[o[1]])):
            v = Vector((0, 0, 0)); v[axis] = t; v[o[0]] = p; v[o[1]] = q; ring.append(bm.verts.new(v))
        R.append(ring)
    fs = []; sweep(R, True, fs)
    fs.append(bm.faces.new(list(reversed(R[0])))); fs.append(bm.faces.new(R[-1]))
    for f in fs: f.smooth = False
    if out is not None: out.extend(fs)
    return fs
def cyl(p0, p1, r, n, out, caps=True, segs=1):
    d = (p1 - p0); dd = d.normalized(); a1 = dd.cross(Vector((0, 0, 1)) if abs(dd.z) < 0.9 else Vector((1, 0, 0))).normalized(); a2 = dd.cross(a1)
    R = [[bm.verts.new(p0 + d * (s / segs) + (a1 * math.cos(2 * math.pi * kk / n) + a2 * math.sin(2 * math.pi * kk / n)) * r) for kk in range(n)] for s in range(segs + 1)]
    fs = []; sweep(R, True, fs, True)
    if caps:
        fs.append(bm.faces.new(list(reversed(R[0])))); fs.append(bm.faces.new(R[-1]))
    out.extend(fs); return fs

# --- помост ---
DX, DY0, DY1, ZB, ZT, NP, NSEG, CH = 1.27, -1.48, 1.48, 0.12, 0.27, 12, 16, 0.012
top = []; side = []; bot = []; ends = []
pw = (DY1 - DY0) / NP
for p in range(NP):
    y0, y1 = DY0 + p * pw, DY0 + (p + 1) * pw
    zt = ZT + 0.004 * math.sin(p * 2.7 + 0.5)
    prof = [(y0, ZB), (y0, zt - CH), (y0 + CH, zt), (y1 - CH, zt), (y1, zt - CH), (y1, ZB)]
    R = [[bm.verts.new((-DX + 2 * DX * s / NSEG + (0.006 * math.sin(p * 1.9) if s in (0, NSEG) else 0), y, z)) for (y, z) in prof] for s in range(NSEG + 1)]
    for s in range(NSEG):
        A, B = R[s], R[s + 1]
        if p == 0: quad((A[0], B[0], B[1], A[1]), side)
        quad((A[1], B[1], B[2], A[2]), top); quad((A[2], B[2], B[3], A[3]), top); quad((A[3], B[3], B[4], A[4]), top)
        if p == NP - 1: quad((A[4], B[4], B[5], A[5]), side)
    # дно доски — одна грань по рёбрам сегментов
    quad([R[s][5] for s in range(NSEG + 1)] + [R[s][0] for s in range(NSEG, -1, -1)], bot)
    ends.append(bm.faces.new(list(reversed(R[0])))); ends.append(bm.faces.new(R[-1]))
texture(top, S_TOP, lambda q, c: Vector((q.x, q.y, 0.27)), uvl, False)
flat(side + ends, S_SIDE, uvl, 0.1)
flat(bot, S_SKID, uvl, 0.2)
skid = []
for sx in (-1.10, 0.0, 1.10):
    boxg((sx - 0.07, -1.40, 0.0), (sx + 0.07, 1.40, ZB + 0.002), 6, skid, axis=1)
flat(skid, S_SIDE, uvl, 0.1)

# --- ванна ---
BX, BY0, BY1, BZ0, BZL, BZR, LIP, TH, OIL = 1.15, 0.27, 1.25, 0.45, 0.88, 0.92, 0.025, 0.04, 0.87
def ring(x0, y0, x1, y1, z): return [bm.verts.new(v) for v in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
r_b = ring(-BX, BY0, BX, BY1, BZ0); r_l = ring(-BX, BY0, BX, BY1, BZL)
r_lo = ring(-BX - LIP, BY0 - LIP, BX + LIP, BY1 + LIP, BZL); r_lt = ring(-BX - LIP, BY0 - LIP, BX + LIP, BY1 + LIP, BZR)
r_it = ring(-BX + TH, BY0 + TH, BX - TH, BY1 - TH, BZR); r_io = ring(-BX + TH, BY0 + TH, BX - TH, BY1 - TH, OIL)
steel_d = []; sweep([r_b, r_l, r_lo, r_lt, r_it, r_io], True, steel_d)
steel_d.append(bm.faces.new(list(reversed(r_b))))
oil = [bm.faces.new(r_io)]
for sx in (-BX + 0.09, BX - 0.09):
    for sy in (BY0 + 0.09, BY1 - 0.09):
        boxg((sx - 0.05, sy - 0.05, ZT - 0.01), (sx + 0.05, sy + 0.05, BZ0 + 0.005), 1, steel_d, axis=2)
flat(steel_d, S_DARK, uvl, 0.03); flat(oil, S_OIL, uvl, 0.02)
# левая стойка валов заново: стальная щека на ванне с тремя бобышками подшипников
lb = []
boxg((-1.13, 0.33, 0.80), (-0.99, 1.17, 1.20), 1, lb, axis=1)
for yc, zc in ((0.48, 1.02), (0.75, 0.87), (1.02, 1.02)):
    if zc > 0.9: cyl(Vector((-1.16, yc, zc)), Vector((-1.12, yc, zc)), 0.05, 10, lb)
flat(lb, S_STEEL, uvl, 0.05)

# --- основа ---
WX0, WX1, WY0, WY1, WZ, NX, NY = -0.82, 0.29, -1.17, 0.02, 0.785, 20, 12
G = [[bm.verts.new((WX0 + (WX1 - WX0) * i / NX, WY0 + (WY1 - WY0) * j / NY, WZ)) for i in range(NX + 1)] for j in range(NY + 1)]
warp = []; sweep(G, False, warp)
texture(warp, S_WARP, lambda q, c: Vector((-0.78 + (q.x - WX0) / (WX1 - WX0) * 1.0, -0.97 + (q.y - c.y) * 0.3, 0.785)), uvl, False)

# кабель мотора: на атлас, конец в помосте
cab = []
pts = [(Vector((1.00, -0.30, 0.74)), Vector((1.02, -0.22, 0.66))), (Vector((1.10, -0.12, 0.42)), Vector((1.11, -0.08, 0.32))), (Vector((1.12, -0.06, 0.25)), None)]
path = interpolate_bezier(pts[0][0], pts[0][1], Vector((1.09, -0.16, 0.54)), pts[1][0], 6)[:-1] + interpolate_bezier(pts[1][0], pts[1][1], Vector((1.12, -0.07, 0.30)), pts[2][0], 5)
RR = []
for i, p in enumerate(path):
    d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
    a1 = d.cross(Vector((1, 0, 0))).normalized(); a2 = d.cross(a1)
    RR.append([bm.verts.new(p + (a1 * math.cos(2 * math.pi * kk / 6) + a2 * math.sin(2 * math.pi * kk / 6)) * 0.013) for kk in range(6)])
sweep(RR, True, cab, True); cab.append(bm.faces.new(list(reversed(RR[0]))))
flat(cab, S_DARK, uvl, 0.03)

bm.transform(Mi); bm.normal_update(); bm.to_mesh(ob.data); bm.free(); ob.data.update()
body_tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)

# ---------- узлы ----------
for nm in ('heddles', 'rollers', 'cable', 'batan'):
    o = bpy.data.objects.get(nm)
    if o: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)

def node(name, build, pivot=None):
    global bm, uvl
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    build()
    for f in bm.faces: f.material_index = 0
    P = [v.co for v in bm.verts]
    c = pivot or (Vector([min(p[i] for p in P) for i in range(3)]) + Vector([max(p[i] for p in P) for i in range(3)])) / 2
    bm.transform(Matrix.Translation(-c)); bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(MAT)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = c
    t = sum(len(p.vertices) - 2 for p in me.polygons); print('NODE', name, t, 'pivot', tuple(round(x, 3) for x in c)); return t

HX0, HX1, HZB, HZT = -0.83, 0.30, 0.70, 1.20
def heddles():
    st = []
    for y in (-0.625, -0.535):
        boxg((HX0, y - 0.015, HZT - 0.035), (HX1, y + 0.015, HZT), 8, st)
        boxg((HX0, y - 0.015, HZB), (HX1, y + 0.015, HZB + 0.035), 8, st)
        boxg((HX0, y - 0.013, HZB), (HX0 + 0.025, y + 0.013, HZT), 1, st, axis=2); boxg((HX1 - 0.025, y - 0.013, HZB), (HX1, y + 0.013, HZT), 1, st, axis=2)
        x = HX0 + 0.045
        while x < HX1 - 0.035:
            v = [bm.verts.new((x + dx, y + dy, z)) for z in (HZB + 0.035, HZT - 0.035) for (dx, dy) in ((-0.0025, -0.002), (0.0025, -0.002), (0.0025, 0.002), (-0.0025, 0.002))]
            for kk in range(4):
                j = (kk + 1) % 4; quad((v[kk], v[j], v[4 + j], v[4 + kk]), st)
            e = [bm.verts.new((x + dx, y - 0.0035, WZ + dz)) for (dx, dz) in ((-0.006, -0.014), (0.006, -0.014), (0.006, 0.014), (-0.006, 0.014))]
            e2 = [bm.verts.new((q.co.x, y + 0.0035, q.co.z)) for q in e]
            quad(e, st); quad(list(reversed(e2)), st)
            x += 0.032
        for hx in (-0.66, 0.12):   # подвески к крюкам верхнего бруса
            boxg((hx - 0.018, y - 0.006, HZT - 0.01), (hx + 0.018, y + 0.006, 1.33), 1, st, axis=2)
    boxg((-0.68, -0.64, 1.30), (-0.64, -0.52, 1.33), 1, st); boxg((0.10, -0.64, 1.30), (0.14, -0.52, 1.33), 1, st)
    flat(st, S_STEEL, uvl, 0.05)
def batan():
    st = []
    boxg((HX0, -0.80, 0.90), (HX1, -0.74, 0.98), 8, st)
    boxg((HX0 + 0.01, -0.785, 0.72), (HX1 - 0.01, -0.755, 0.745), 8, st)
    boxg((HX0 + 0.01, -0.79, 0.72), (HX0 + 0.04, -0.75, 0.90), 1, st, axis=2); boxg((HX1 - 0.04, -0.79, 0.72), (HX1 - 0.01, -0.75, 0.90), 1, st, axis=2)
    x = HX0 + 0.06
    while x < HX1 - 0.05:
        v = [bm.verts.new((x + dx, -0.77 + dy, z)) for z in (0.745, 0.90) for (dx, dy) in ((-0.003, -0.006), (0.003, -0.006), (0.003, 0.006), (-0.003, 0.006))]
        for kk in range(4):
            j = (kk + 1) % 4; quad((v[kk], v[j], v[4 + j], v[4 + kk]), st)
        x += 0.03
    flat(st, S_STEEL, uvl, 0.05)
def rollers():
    st = []; ax = []
    for yc, zc in ((0.48, 1.02), (0.75, 0.87), (1.02, 1.02)):
        cyl(Vector((-0.96, yc, zc)), Vector((0.96, yc, zc)), 0.11, 16, st, True, 4)
        cyl(Vector((-1.06, yc, zc)), Vector((-0.96, yc, zc)), 0.035, 8, ax, True)
        cyl(Vector((0.96, yc, zc)), Vector((1.06, yc, zc)), 0.035, 8, ax, True)
    texture(st, S_STEEL, lambda q, c: S_STEEL.anchor + Vector((q.x * 0.02, 0, 0)) + (q - c) * 0.03, uvl, False)
    flat(ax, S_STEEL, uvl, 0.05)
t_h = node('heddles', heddles); t_b = node('batan', batan, Vector(((HX0 + HX1) / 2, -0.77, 0.72))); t_r = node('rollers', rollers)
print('TRIS before', tri0, 'old kept', old_tris, 'body', body_tris, 'total', body_tris + t_h + t_b + t_r)
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

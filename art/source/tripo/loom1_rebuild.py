"""Ткацкий станок 1: переделка после замечания пользователя 2026-12-10
«Получилось плохо после переделки. Доски дырявые и просвечивают. Кривые.»

Что было не так (loom_1.glb после loom1_fix.py и loom1_heddles.py):
- передние столбы навеса порваны на месте сращивания (loom1_fix.py подставил под них копию низа задних) — зубчатые
  разрывы на трети высоты у левого и у мотора у правого; задние столбы — россыпь осколков Tripo;
- ремизки висели на 0,25 м выше основы (низ 1,10, основа 0,885), промежуток закрывала рваная «соломенная» бахрома Tripo;
  такая же бахрома под батаном вместо берда; ремизки были просто цветом, без текстуры;
- ремни батана с мятыми лохмотьями на концах, на батане надрывы-вырезы, шатун от мотора — мятый комок.

Что сделано (всё чистой геометрией, текстура — UV на родной атлас Tripo: каждая новая грань берёт ближайший
треугольник с нужного места родной модели и продолжает его UV, поэтому рисунок дерева, коры, верёвки и нитей — родной):
- 4 столба навеса заново, прямые, от земли до угла тента: 10 граней, утолщение у земли, обмотка верёвкой у верха,
  торец; кора — с целого заднего левого столба, обмотка и торец — с его же обмотки и торца; старые столбы сняты;
- бахрома снята, основа от батана до заднего навоя — ровный слой нитей с полосами (UV с передней части основы,
  полосы продолжаются те же);
- батан — новый брус (дерево с середины родного батана), под ним бердо: рамка и проволоки;
- два кожаных ремня батана: через верхний брус рамы к лицу батана, с заклёпкой;
- ремизки heddle_front / heddle_back заново: глазки на уровне основы (низ 0,73, верх 1,05), галева, шнуры к верхнему брусу;
  материал — родной атлас (дерево, сталь, шнур);
- кривошип: диск на валу мотора, палец и прямой шатун к правому концу батана.

Замеры: основа z 0,888, x −0,67…0,49, от батана y −0,40 до заднего навоя y 0,40; батан x −0,70…0,62, y −0,412…−0,255,
z 1,02…1,14; верхний брус y −0,22…−0,085, z 1,49…1,66; вал мотора x 0,96, z 1,055, торец y −0,09.
Столбы: задние (−1,095; 1,04) и (0,94; 1,04) до 2,19, обмотка 1,95–2,10; передние (−1,285; −0,185) и (1,105; −0,18)
до 1,91, обмотка 1,73–1,87.

brun.sh art/source/tripo/loom1_rebuild.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = bpy.data.objects['Body']; root = ob.parent; M = ob.matrix_world.copy(); Mi = M.inverted()
MAT = ob.data.materials[0]; MAT.use_backface_culling = False
img = [n.image for n in MAT.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0]
W, H = img.size; PX = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(PX); PX = PX.reshape(H, W, 4)

bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(M); uvl = bm.loops.layers.uv.active
bm.faces.ensure_lookup_table()

def fuv(f):
    u = sum(l[uvl].uv.x for l in f.loops) / len(f.loops); v = sum(l[uvl].uv.y for l in f.loops) / len(f.loops)
    return PX[int(min(max(v, 0), .9999) * H), int(min(max(u, 0), .9999) * W), :3]

def inbox(c, lo, hi): return all(lo[i] < c[i] < hi[i] for i in range(3))

# ---------- источники текстуры: треугольники родной модели (мировые координаты + UV) ----------
class Src:
    """треугольники источника, разложенные по главной оси нормали: грань берёт треугольник со своей стороны"""
    def __init__(self, faces, name):
        self.V = []; self.uv = []; T = {0: [], 1: [], 2: []}; self.idx = {0: [], 1: [], 2: []}
        for f in faces:
            L = f.loops; n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for i in range(1, len(L) - 1):
                k0 = len(self.V)
                for l in (L[0], L[i], L[i + 1]): self.V.append(l.vert.co.copy()); self.uv.append(Vector((l[uvl].uv.x, l[uvl].uv.y, 0)))
                T[ax].append((k0, k0 + 1, k0 + 2)); self.idx[ax].append(k0 // 3)
        self.trees = {ax: BVHTree.FromPolygons(self.V, T[ax]) for ax in T if T[ax]}
        allT = T[0] + T[1] + T[2]; self.all = BVHTree.FromPolygons(self.V, allT); self.allidx = self.idx[0] + self.idx[1] + self.idx[2]
        print('SRC', name, len(allT), {ax: len(T[ax]) for ax in T}); assert allT, name
    def tri(self, p, n=None):
        if n is not None:
            ax = max(range(3), key=lambda i: abs(n[i]))
            if ax in self.trees:
                i = self.idx[ax][self.trees[ax].find_nearest(p)[2]]
                return [self.V[3 * i + k] for k in range(3)], [self.uv[3 * i + k] for k in range(3)]
        i = self.allidx[self.all.find_nearest(p)[2]]
        return [self.V[3 * i + k] for k in range(3)], [self.uv[3 * i + k] for k in range(3)]

def texture(faces, src, mapfn, layer, bynormal=True):
    """каждой грани — ближайший треугольник источника (по отображённому центру), UV продолжаются по нему"""
    for g in faces:
        c = sum((v.co for v in g.verts), Vector()) / len(g.verts)
        g.normal_update(); P, U = src.tri(mapfn(c, c), g.normal if bynormal else None)
        for l in g.loops:
            q = barycentric_transform(mapfn(l.vert.co, c), P[0], P[1], P[2], U[0], U[1], U[2])
            l[layer].uv = (q.x, q.y)

BLc = Vector((-1.095, 1.04, 0))
def rxy(c, o): return (c.xy - o.xy).length
S_BARK = Src([f for f in bm.faces if rxy(f.calc_center_median(), BLc) < 0.15 and 0.25 < f.calc_center_median().z < 1.85], 'bark')
S_WRAP = Src([f for f in bm.faces if rxy(f.calc_center_median(), BLc) < 0.15 and 1.97 < f.calc_center_median().z < 2.09], 'wrap')
S_CAP = Src([f for f in bm.faces if rxy(f.calc_center_median(), BLc) < 0.11 and f.calc_center_median().z > 2.15 and f.normal.z > 0.5], 'cap')
S_WOOD_F = Src([f for f in bm.faces if inbox(f.calc_center_median(), (-0.45, -0.43, 1.03), (0.28, -0.40, 1.15)) and f.normal.y < -0.8], 'batten_face')
S_WOOD = Src([f for f in bm.faces if inbox(f.calc_center_median(), (-0.45, -0.43, 1.03), (0.28, -0.25, 1.16))], 'batten_wood')
def stripe(f):
    r, g, b = fuv(f); return (b > r and b > 0.25) or (r > 0.55 and g > 0.4 and b < 0.3)
S_WARP = Src([f for f in bm.faces if inbox(f.calc_center_median(), (-0.64, -0.74, 0.83), (0.47, -0.45, 0.92)) and abs(f.normal.z) > 0.6 and stripe(f)], 'warp')
def grey(f):
    r, g, b = fuv(f); return abs(r - g) < 0.05 and abs(g - b) < 0.05 and 0.25 < r < 0.7
S_METAL = Src([f for f in bm.faces if inbox(f.calc_center_median(), (0.84, -0.08, 0.86), (1.10, 0.32, 1.20)) and grey(f)], 'metal')
S_LEATHER = Src([f for f in bm.faces if inbox(f.calc_center_median(), (-0.60, -0.37, 1.24), (-0.48, -0.22, 1.48))], 'leather')

# ---------- снос ----------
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

POSTS = [  # центр, верх, обмотка
    (Vector((-1.095, 1.04, 0)), 2.19, 1.95, 2.10), (Vector((0.94, 1.04, 0)), 2.19, 1.95, 2.10),
    (Vector((-1.285, -0.185, 0)), 1.91, 1.73, 1.87), (Vector((1.105, -0.18, 0)), 1.91, 1.73, 1.87)]
kill = set()
for comp in islands():
    vs = {v for f in comp for v in f.verts}; P = [v.co for v in vs]
    lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
    n = len(comp)
    # столбы: остров целиком у оси столба
    for c, zt, w0, w1 in POSTS:
        if all(rxy(p, c) < 0.17 for p in P) and hi.z < zt + 0.06: kill.update(comp)
    # бахрома под ремизками и между батаном и ремизками
    if n < 60 and inbox(lo, (-0.73, -0.27, 0.835), (0.6, 0.11, 1.3)) and inbox(hi, (-0.73, -0.27, 0.835), (0.6, 0.11, 1.32)) and hi.z > 0.9: kill.update(comp)
    # ремни батана, клочья подвесов, шатун
    if n < 90 and lo.z < 1.45 and inbox(lo, (-0.76, -0.46, 0.88), (0.67, -0.04, 1.73)) and inbox(hi, (-0.76, -0.46, 0.88), (0.67, -0.04, 1.73)): kill.update(comp)
    if n < 40 and inbox(lo, (0.5, -0.46, 0.85), (1.16, -0.1, 1.25)) and inbox(hi, (0.5, -0.46, 0.85), (1.16, -0.1, 1.25)): kill.update(comp)
for f in bm.faces:
    c = f.calc_center_median()
    for p, zt, w0, w1 in POSTS:
        if rxy(c, p) < 0.105 and c.z < zt + 0.04: kill.add(f)
    if inbox(c, (-0.75, -0.44, 0.884), (0.66, -0.24, 1.2)): kill.add(f)          # батан, бердо-бахрома, концы ремней
    if inbox(c, (-0.71, -0.24, 0.884), (0.57, 0.11, 1.3)): kill.add(f)           # бахрома под ремизками
    if inbox(c, (-0.72, -0.25, 1.30), (0.62, -0.03, 1.48)): kill.add(f)          # клочья ремней под верхним брусом
    if inbox(c, (-0.71, -0.42, 0.84), (0.57, 0.11, 0.884)) and max(v.co.z for v in f.verts) > 0.889: kill.add(f)  # корни бахромы над основой
    for sx in (-0.54, 0.37):                                                       # обрывки родных ремней перед брусом
        if inbox(c, (sx - 0.075, -0.33, 1.25), (sx + 0.075, -0.226, 1.70)): kill.add(f)
print('KILL', len(kill))
bmesh.ops.delete(bm, geom=list(kill), context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

# ---------- построение ----------
def quad(vs, out):
    f = bm.faces.new(vs); f.material_index = 0; f.smooth = True; out.append(f); return f

def sweep(target, rings, closed, out):
    for i in range(len(rings) - 1):
        n = len(rings[i])
        for k in range(n if closed else n - 1):
            j = (k + 1) % n
            quad((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]), out)

def nz(k, z, s):  # детерминированная неровность коры, мм
    return 0.004 * math.sin(k * 2.3 + z * 7.1 + s) + 0.003 * math.sin(k * 5.1 - z * 3.7 + 2 * s)

SIDES = 10
for pi, (c, zt, w0, w1) in enumerate(POSTS):
    r_of = lambda z: 0.102 - 0.016 * z / zt
    zs = [0.0, 0.05, 0.12] + [0.12 + (w0 - 0.12) * t / 9 for t in range(1, 10)] + [w1 + 0.005, zt - 0.025, zt]
    rings = []
    for z in zs:
        r = r_of(z) + (0.012 if z < 0.01 else 0.006 if z < 0.06 else 0) - (0.012 if z >= zt - 1e-6 else 0)
        rings.append([bm.verts.new(c + Vector((math.cos(2 * math.pi * k / SIDES) * (r + nz(k, z, pi)),
                                               math.sin(2 * math.pi * k / SIDES) * (r + nz(k, z, pi)), z))) for k in range(SIDES)])
    shaft = []; sweep(None, rings, True, shaft)
    top = bm.verts.new(c + Vector((0, 0, zt + 0.008))); cap = []
    for k in range(SIDES):
        cap.append(bm.faces.new((rings[-1][k], rings[-1][(k + 1) % SIDES], top))); cap[-1].smooth = True
    bot = [bm.faces.new(list(reversed(rings[0])))]
    # обмотка: два витка-валика
    wrap = []
    for b0, b1 in ((w0, (w0 + w1) / 2 + 0.004), ((w0 + w1) / 2 - 0.004, w1)):
        wr = []
        for z, dr in ((b0, 0.0), (b0 + 0.012, 0.016), (b1 - 0.012, 0.016), (b1, 0.0)):
            r = r_of(z) + dr
            wr.append([bm.verts.new(c + Vector((math.cos(2 * math.pi * (k + 0.5) / SIDES) * r, math.sin(2 * math.pi * (k + 0.5) / SIDES) * r, z))) for k in range(SIDES)])
        sweep(None, wr, True, wrap)
    # текстура: кора с целого заднего левого столба на той же стороне света, обмотка — с его обмотки
    def m_bark(p, cc, c=c, zt=zt):
        d = (p.xy - c.xy); th = math.atan2(d.y, d.x)
        th2 = math.pi + 0.9 * math.sin(th)          # только наружная (−x) сторона родного столба, без светлых швов атласа
        z = 0.45 + max(0.0, min(p.z, zt)) / zt * 1.1
        return Vector((BLc.x + math.cos(th2) * 0.11, BLc.y + math.sin(th2) * 0.11, z))
    def m_wrap(p, cc, c=c, w0=w0, w1=w1):
        d = (p.xy - c.xy).normalized()
        return Vector((BLc.x + d.x * 0.13, BLc.y + d.y * 0.13, 1.975 + (p.z - w0) / (w1 - w0) * 0.105))
    def m_cap(p, cc, c=c, zt=zt):
        return Vector((BLc.x + (p.x - c.x), BLc.y + (p.y - c.y), 2.19))
    texture(shaft + bot, S_BARK, m_bark, uvl); texture(wrap, S_WRAP, m_wrap, uvl); texture(cap, S_CAP, m_cap, uvl)

def boxg(lo, hi, nx=1, out=None):
    """коробка, разбитая по x на nx частей (для UV по ближайшему треугольнику)"""
    lo, hi = Vector(lo), Vector(hi); xs = [lo.x + (hi.x - lo.x) * i / nx for i in range(nx + 1)]
    R = [[bm.verts.new((x, y, z)) for (y, z) in ((lo.y, lo.z), (hi.y, lo.z), (hi.y, hi.z), (lo.y, hi.z))] for x in xs]
    fs = []; sweep(None, R, True, fs)
    fs.append(bm.faces.new(list(reversed(R[0])))); fs.append(bm.faces.new(R[-1]))
    for f in fs: f.smooth = False
    if out is not None: out.extend(fs)
    return fs

# основа: ровный слой нитей от батана до заднего навоя
WX0, WX1, WY0, WY1, WZ = -0.665, 0.49, -0.40, 0.40, 0.888
NX, NY = 24, 12
G = [[bm.verts.new((WX0 + (WX1 - WX0) * i / NX, WY0 + (WY1 - WY0) * j / NY, WZ)) for i in range(NX + 1)] for j in range(NY + 1)]
warp = []; sweep(None, G, False, warp)
for f in warp: f.smooth = False
texture(warp, S_WARP, lambda p, c: Vector((p.x, -0.60 + (p.y - c.y) * 0.3, 0.875)), uvl)

# батан и бердо
BX0, BX1 = -0.70, 0.62
wood = []
boxg((BX0, -0.412, 1.02), (BX1, -0.255, 1.14), 40, wood)
def m_wood(p, cc):  # дерево с лица родного батана (середина, без ремней): все стороны бруса — на лицо, волокно вдоль x
    return Vector((-0.43 + (p.x - BX0) / (BX1 - BX0) * 0.69, -0.413, 1.035 + ((p.z - 1.02) / 0.12 + (p.y + 0.412) / 0.157) * 0.045))
texture(wood, S_WOOD_F, m_wood, uvl, False)
reed_w = []; metal = []
boxg((BX0 + 0.03, -0.355, 0.845), (BX1 - 0.03, -0.325, 0.865), 12, reed_w)           # нижняя планка берда
boxg((BX0 + 0.03, -0.36, 0.845), (BX0 + 0.06, -0.32, 1.03), 1, reed_w)
boxg((BX1 - 0.06, -0.36, 0.845), (BX1 - 0.03, -0.32, 1.03), 1, reed_w)
texture(reed_w, S_WOOD_F, lambda p, c: Vector((-0.43 + (p.x - BX0) / (BX1 - BX0) * 0.69, -0.413, 1.04 + ((p.z - 0.845) / 0.185 * 0.6 + (p.y + 0.36) / 0.04 * 0.4) * 0.08)), uvl, False)
x = BX0 + 0.085
while x < BX1 - 0.07:
    v = [bm.verts.new((x + dx, -0.34 + dy, z)) for z in (0.865, 1.03) for (dx, dy) in ((-0.003, -0.006), (0.003, -0.006), (0.003, 0.006), (-0.003, 0.006))]
    for k in range(4):
        j = (k + 1) % 4; quad((v[k], v[j], v[4 + j], v[4 + k]), metal)
    x += 0.032
A_METAL = Vector((0.95, 0.15, 1.08)); A_METAL = S_METAL.tri(A_METAL)[0][0] * 0.34 + S_METAL.tri(A_METAL)[0][1] * 0.33 + S_METAL.tri(A_METAL)[0][2] * 0.33

# ремни батана: через верхний брус к лицу батана, заклёпка
strap = []
for sx in (-0.54, 0.37):
    path = [Vector((sx, -0.072, 1.56)), Vector((sx, -0.072, 1.672)), Vector((sx, -0.232, 1.672)), Vector((sx, -0.232, 1.55)),
            Vector((sx, -0.42, 1.15)), Vector((sx, -0.42, 1.06))]
    rings = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        n = Vector((1, 0, 0)).cross(d).normalized()
        # снаружи бруса: нормаль от центра бруса
        rings.append([bm.verts.new(p + Vector((ex, 0, 0)) + n * en) for (ex, en) in ((-0.024, 0), (0.024, 0), (0.024, 0.011), (-0.024, 0.011))])
    sweep(None, rings, True, strap)
    strap.append(bm.faces.new(list(reversed(rings[0])))); strap.append(bm.faces.new(rings[-1]))
    for f in strap: f.smooth = False
    # заклёпка
    rv = [bm.verts.new((sx + 0.012 * math.cos(2 * math.pi * k / 6), -0.434, 1.085 + 0.012 * math.sin(2 * math.pi * k / 6))) for k in range(6)]
    rv2 = [bm.verts.new((v.co.x, -0.42, v.co.z)) for v in rv]
    for k in range(6):
        quad((rv2[k], rv2[(k + 1) % 6], rv[(k + 1) % 6], rv[k]), metal)
    metal.append(bm.faces.new(rv))
L_ANCH = Vector((-0.54, -0.30, 1.36))
texture(strap, S_LEATHER, lambda p, c: L_ANCH + Vector((0, (p - c).length * 0.2, 0)) + (p - c) * 0.08, uvl)

# кривошип: диск на валу мотора, палец, шатун к правому концу батана, ухо на батане
SHX, SHZ = 0.96, 1.055
def disc(cx, y0, y1, cz, r, n, out):
    R0 = [bm.verts.new((cx + r * math.cos(2 * math.pi * k / n), y0, cz + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
    R1 = [bm.verts.new((v.co.x, y1, v.co.z)) for v in R0]
    for k in range(n): quad((R0[k], R0[(k + 1) % n], R1[(k + 1) % n], R1[k]), out)
    out.append(bm.faces.new(R0)); out.append(bm.faces.new(list(reversed(R1))))
disc(SHX, -0.075, -0.115, SHZ, 0.016, 8, metal)          # вал
disc(SHX, -0.115, -0.135, SHZ, 0.055, 12, metal)         # диск
PIN = Vector((SHX - 0.035, -0.135, SHZ + 0.012))
disc(PIN.x, -0.135, -0.16, PIN.z, 0.011, 6, metal)
END = Vector((BX1 + 0.012, -0.345, 1.085))
boxg((BX1, -0.37, 1.055), (BX1 + 0.03, -0.31, 1.105), 1, metal)  # ухо на батане
P0 = Vector((PIN.x, -0.15, PIN.z)); d = (END - P0)
rod = [P0 + d * t for t in (0, 0.25, 0.5, 0.75, 1.0)]
up = Vector((0, 0, 1)); dd = d.normalized(); a1 = dd.cross(up).normalized(); a2 = dd.cross(a1)
RR = [[bm.verts.new(p + (a1 * math.cos(2 * math.pi * k / 6) + a2 * math.sin(2 * math.pi * k / 6)) * 0.011) for k in range(6)] for p in rod]
sweep(None, RR, True, metal)
texture(metal, S_METAL, lambda p, c: A_METAL + (p - c) * 0.05 + Vector((0.0, 0, (c.x + c.z) * 0.01)), uvl)

bm.transform(Mi); bm.normal_update(); bm.to_mesh(ob.data); bm.free(); ob.data.update()

# ---------- ремизки заново: глазки на уровне основы ----------
for nm in ('heddle_front', 'heddle_back'):
    o = bpy.data.objects.get(nm)
    if o: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
X0, X1, ZB, ZT, ZEYE = -0.70, 0.53, 0.73, 1.05, WZ
A_CORD = Vector((-1.095, 0.95, 2.02))

def shaft_node(name, y):
    global bm
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    wd = []; mt = []; cd = []
    boxg((X0, y - 0.016, ZT - 0.04), (X1, y + 0.016, ZT), 10, wd)
    boxg((X0, y - 0.016, ZB), (X1, y + 0.016, ZB + 0.04), 10, wd)
    boxg((X0, y - 0.014, ZB), (X0 + 0.03, y + 0.014, ZT), 1, wd); boxg((X1 - 0.03, y - 0.014, ZB), (X1, y + 0.014, ZT), 1, wd)
    x = X0 + 0.05
    while x < X1 - 0.04:
        v = [bm.verts.new((x + dx, y + dy, z)) for z in (ZB + 0.04, ZT - 0.04) for (dx, dy) in ((-0.0025, -0.002), (0.0025, -0.002), (0.0025, 0.002), (-0.0025, 0.002))]
        for k in range(4):
            j = (k + 1) % 4; quad((v[k], v[j], v[4 + j], v[4 + k]), mt)
        e = [bm.verts.new((x + dx, y - 0.0035, ZEYE + dz)) for (dx, dz) in ((-0.006, -0.014), (0.006, -0.014), (0.006, 0.014), (-0.006, 0.014))]
        e2 = [bm.verts.new((v_.co.x, y + 0.0035, v_.co.z)) for v_ in e]
        quad(e, mt); quad(list(reversed(e2)), mt)           # глазок: лицо и изнанка
        x += 0.034
    for cx in (-0.42, 0.28):
        p0 = Vector((cx, y, ZT)); p1 = Vector((cx, -0.15, 1.492)); dd = (p1 - p0).normalized()
        a1 = dd.cross(Vector((1, 0, 0))).normalized(); a2 = dd.cross(a1)
        R = [[bm.verts.new(p + (a1 * math.cos(2 * math.pi * k / 5) + a2 * math.sin(2 * math.pi * k / 5)) * 0.006) for k in range(5)] for p in (p0, (p0 + p1) / 2, p1)]
        sweep(None, R, True, cd)
    texture(wd, S_WOOD_F, lambda p, c: Vector((-0.43 + (p.x - X0) / (X1 - X0) * 0.69, -0.413, 1.035 + ((p.z - ZB) / (ZT - ZB) * 0.7 + (p.y - y + 0.016) / 0.032 * 0.3) * 0.09)), uv, False)
    texture(mt, S_METAL, lambda p, c: A_METAL + (p - c) * 0.05 + Vector((0, 0, c.x * 0.01)), uv)
    texture(cd, S_WRAP, lambda p, c: A_CORD + (p - c) * 0.05, uv)
    for f in bm.faces: f.material_index = 0
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(MAT)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = root
    return sum(len(p.vertices) - 2 for p in me.polygons)

t1 = shaft_node('heddle_front', -0.015); t2 = shaft_node('heddle_back', 0.045)
tb = sum(len(p.vertices) - 2 for p in ob.data.polygons)
print('LOOM1 body', tb, 'heddles', t1, t2)
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

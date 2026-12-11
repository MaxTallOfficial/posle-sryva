"""Химлаборатория (chemlab): площадка 4,2 × 4,2 м, высота 5,0 м (верх трубы).
Узлы: Body, door (стеклянная дверь, ось на левой кромке, открывается внутрь: поворот +z), steam (пар над трубой и над
куполом), bubble_1…bubble_5 (пузырёк в каждой колбе), drip (капля у носика бочки).
Точки: use (перед дверью), ready (перед витриной), worker_spot (за столом внутри), flasks (над рядом колб),
steam (верх трубы), out_rack (средняя полка стеллажа), bubble (над крышей).

Что было (2026-12-11, Tripo по одной изометрии, после finish.py rot −90, ширина 4,2): глубина 2,34 и высота 3,81
вместо 4,2 и 5; будка приплюснута (крыша 2,3–2,5 с наклоном назад вместо 3,5, глубина 2,3 вместо 3,3); куб на
основании 0,55, труба с конусной шляпкой; змеевик и носик бочки сбоку, основание бочки шире бочки; стеллаж —
плоская лесенка на стене; стол во всю ширину витрины (дверь внутрь бьётся в него).
Что сделано (по layout_en и fix_ru «после картинки»):
- будка построена заново: стены из блоков 0,15 м (x 0…2,95 от левого края, от 0,9 м за передним краем до заднего),
  плоская крыша-плита на 3,5 с выносом, пол; витрина во всю высоту: две равные створки стекла и дверь 2,1…2,8 м
  с фрамугой над ней, тонкая тёмная рама; стекло — отдельный прозрачный материал;
- стол внутри: от левой стены до 1,95 м, верх 0,9, глубина 0,6, в 0,3 за стеклом; пять равных круглых колб (стекло);
- вытяжная труба на заднем левом углу крыши до 5,0 м, без шляпки, с фланцем на болтах;
- куб: корпус и купол Tripo (масштаб 1,35 по ширине, 1,5 по высоте), основание из блоков 0,3 м с топкой спереди,
  верх купола 1,9; рыжие потёки на основании под кубом;
- бочка Tripo на своём основании 0,5 м шириной с бочку, верх 1,4; медная труба от купола вверх, над и вниз в бочку,
  змеевик в два витка над водой; носик спереди бочки на 0,55, выходит на 0,2 за перёд основания, под кончиком 0,5;
- стеллаж напольный у правой стены снаружи, сзади (3,0…3,9 м за передним краем), высота 1,8, три полки;
- текстура: исходная Tripo (куб, бочка) + полоса сверху с блоками, железом, деревом, медью, рамой, бетоном —
  цвета сняты с картинки concept.png. Картинка 2048 × 3072.
brun.sh finish.py chemlab → brun.sh chemlab_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, UVSource, check_open, node, open_loops
from tools8a_kit import tex_image, tex_pixels, save_tex, islands
from fix_kit import finish, point, tube

ID = 'chemlab'
TRIPO = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo')
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
img = tex_image(mat); TW, TH = img.size; src = tex_pixels(img).copy()

# ================================================================ текстура: полоса 2048 × 1024 + исходная
SH = 1024; NH = TH + SH
tex = np.ones((NH, TW, 4), np.float32); tex[SH:] = src
rng = np.random.default_rng(5)
def pnoise(h, w, cy, cx):
    """плавный шум, бесшовный по обеим осям (сетка cy × cx клеток)"""
    g = rng.normal(0, 1, (cy, cx))
    yi = np.arange(h) * cy / h; xi = np.arange(w) * cx / w
    y0 = yi.astype(int); x0 = xi.astype(int); fy = (yi - y0)[:, None]; fx = (xi - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    y1 = (y0 + 1) % cy; x1 = (x0 + 1) % cx
    A = g[y0][:, x0]; B = g[y0][:, x1]; C = g[y1][:, x0]; D = g[y1][:, x1]
    return (A * (1 - fx) + B * fx) * (1 - fy) + (C * (1 - fx) + D * fx) * fy
def hexc(*c): return np.array(c, np.float32)
REG = {}                                         # имя → (x0, y0, w, h) в пикселях полосы
def put(name, x0, y0, img_):
    h, w = img_.shape[:2]; tex[y0:y0 + h, x0:x0 + w, :3] = np.clip(img_, 0, 1); REG[name] = (x0, y0, w, h)
def shade(base, k): return base[None, None, :] * k[:, :, None]

# блоки 0,4 × 0,2 вперевязку, плитка 2,0 × 1,0 м = 1024 × 512
BW, BH = 1024, 512
BLOCK, MORTAR = hexc(0.71, 0.65, 0.57), hexc(0.55, 0.50, 0.44)
k = 1 + 0.05 * pnoise(BH, BW, 8, 16) + 0.03 * pnoise(BH, BW, 48, 96) + 0.02 * rng.normal(0, 1, (BH, BW))
blk = shade(BLOCK, k)
pxm = BW / 2.0
yy, xx = np.mgrid[0:BH, 0:BW]
row = (yy // int(0.2 * pxm)); off = (row % 2) * int(0.2 * pxm)
col = ((xx + off) // int(0.4 * pxm)) % 5
tone = rng.normal(0, 0.045, (5, 5))
blk *= (1 + tone[row % 5, col])[:, :, None]
mx = ((xx + off) % int(0.4 * pxm)); my = yy % int(0.2 * pxm); MW = 5
edge = (mx < MW) | (my < MW)
near = ((mx < MW + 6) | (my < MW + 6) | (mx > int(0.4 * pxm) - 6) | (my > int(0.2 * pxm) - 6)) & ~edge
blk[near] *= 0.93
blk[edge] = shade(MORTAR, k)[edge]
put('block', 0, 0, blk)
# потёки под кубом: блоки + рыжие полосы, 512 × 256 = 1,0 × 0,5 м
st = blk[:256, :512].copy()
RUST = hexc(0.55, 0.30, 0.15)
for x0 in (70, 150, 210, 330, 395, 450):
    L = rng.integers(90, 220); wdt = rng.integers(6, 14)
    for yy_ in range(256 - L, 256):
        t = (yy_ - (256 - L)) / L; ww = int(wdt * (0.4 + 0.6 * t))
        a_ = 0.75 * t
        st[yy_, x0 - ww // 2:x0 + ww // 2] = st[yy_, x0 - ww // 2:x0 + ww // 2] * (1 - a_) + RUST * a_
put('stain', 1024, 0, st)
# железо крыши и трубы с пятнами ржавчины, 512 × 512
ROOF = hexc(0.44, 0.40, 0.37)
k = 1 + 0.06 * pnoise(512, 512, 6, 6) + 0.03 * pnoise(512, 512, 32, 32) + 0.02 * rng.normal(0, 1, (512, 512))
ir = shade(ROOF, k); rw = np.clip((pnoise(512, 512, 5, 5) - 0.9) / 0.4, 0, 1)[:, :, None]
put('iron', 1536, 0, ir * (1 - rw) + shade(hexc(0.53, 0.32, 0.18), k) * rw)
# доски стола (светлая сосна), волокна вдоль u, 1024 × 256 = 2,0 × 0,5 м
def wood(base, dark, h, w, seed_rows):
    yy_, xx_ = np.mgrid[0:h, 0:w]
    n = pnoise(h, w, seed_rows, 4)
    grain = 0.5 + 0.5 * np.sin((yy_ / h * seed_rows * 6 + 2.5 * n) * 2 * math.pi)
    k_ = 1 + 0.04 * pnoise(h, w, 4, 16) + 0.015 * rng.normal(0, 1, (h, w))
    c = shade(base, k_) * (1 - 0.18 * grain[:, :, None]) + shade(dark, k_) * 0.18 * grain[:, :, None]
    return c
put('wood', 0, 512, wood(hexc(0.70, 0.58, 0.40), hexc(0.50, 0.38, 0.25), 256, 1024, 8))
put('rackwood', 0, 768, wood(hexc(0.60, 0.42, 0.25), hexc(0.42, 0.28, 0.16), 256, 1024, 8))
# медь
COP = hexc(0.66, 0.41, 0.27)
k = 1 + 0.08 * pnoise(256, 512, 4, 8) + 0.03 * pnoise(256, 512, 16, 32)
put('copper', 1024, 512, shade(COP, k))
# рама (тёмная бронза) и тёмное (топка)
k = 1 + 0.05 * pnoise(256, 256, 4, 4) + 0.02 * rng.normal(0, 1, (256, 256))
put('frame', 1536, 512, shade(hexc(0.40, 0.32, 0.26), k))
put('dark', 1792, 512, shade(hexc(0.09, 0.08, 0.07), k))
# бетонный пол и белый (пар)
k = 1 + 0.05 * pnoise(256, 512, 6, 12) + 0.025 * rng.normal(0, 1, (256, 512))
put('floor', 1024, 768, shade(hexc(0.50, 0.48, 0.44), k))
put('white', 1536, 768, np.full((256, 512, 3), 0.92, np.float32))

def ruv(name, s, t):
    """доли (s, t) ∈ [0, 1] в области name → UV новой картинки (отступ 3 пикселя)"""
    x0, y0, w, h = REG[name]
    return ((x0 + 3 + min(max(s, 0), 1) * (w - 6)) / TW, (y0 + 3 + min(max(t, 0), 1) * (h - 6)) / NH)

# ================================================================ куб и бочка Tripo
uvs = UVSource(bm)
ul = bm.loops.layers.uv.active; UVN = ul.name
isl = sorted(islands(bm), key=len, reverse=True)
coil = {f for i in isl if len(i) < 400 for f in i if f.calc_center_median().x > 1.2}
print('COIL faces (снят)', len(coil))
bmesh.ops.delete(bm, geom=list(coil), context='FACES')
cut(bm, (0, 0, 0.55), (0, 0, 1))
cut(bm, (0, 0, 1.42), (0, 0, 1), lambda c: c.y > 0.0)
STILL = take(bm, lambda c, f: c.x > 0.88 and c.y < -0.05 and c.z > 0.55 and not (c.z > 1.66 and c.y > -0.47))
BARREL = take(bm, lambda c, f: c.x > 1.19 and c.y > 0.0 and 0.55 < c.z < 1.42)
bm.free()
def keep_big(b, name):
    I = sorted(islands(b), key=len, reverse=True)
    bmesh.ops.delete(b, geom=[f for i in I[1:] if len(i) < 60 for f in i], context='FACES')
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
    u = b.loops.layers.uv.active; n = 0
    for ring, ok in open_loops(b):
        if not ok or len(ring) < 3: continue
        try: f = b.faces.new(list(reversed(ring)))
        except ValueError: continue
        lp = [l for l in ring[0].link_loops if l.face is not f]; uu = tuple(lp[0][u].uv) if lp else (0.5, 0.5)
        for t in bmesh.ops.triangulate(b, faces=[f], quad_method='BEAUTY', ngon_method='BEAUTY')['faces']:
            for l in t.loops: l[u].uv = uu
        n += 1
    for f in b.faces:
        for l in f.loops: l[u].uv.y = (l[u].uv.y * TH + SH) / NH
    lo = Vector([min(v.co[i] for v in b.verts) for i in range(3)]); hi = Vector([max(v.co[i] for v in b.verts) for i in range(3)])
    print(name, 'islands', [len(i) for i in I[:5]], 'caps', n, 'bbox', [round(x, 3) for x in lo], [round(x, 3) for x in hi])
    return lo, hi
# куб: бок к стене будки у Tripo порван (сросся со стеной) → правая целая половина зеркалится; горловина-«гусь»
# срезается над воротником, дальше идёт новая медная труба
band = [v.co for v in STILL.verts if 0.75 < v.co.z < 1.0]
SR = (max(p.y for p in band) - min(p.y for p in band)) / 2
SCX = max(p.x for p in band) - SR; SCY = (max(p.y for p in band) + min(p.y for p in band)) / 2
print('STILL centre', round(SCX, 3), round(SCY, 3), 'r', round(SR, 3))
cut(STILL, (0, 0, 1.66), (0, 0, 1))
bmesh.ops.delete(STILL, geom=[f for f in STILL.faces if f.calc_center_median().z > 1.66], context='FACES')
cut(STILL, (SCX, 0, 0), (1, 0, 0))
bmesh.ops.delete(STILL, geom=[f for f in STILL.faces if f.calc_center_median().x < SCX], context='FACES')
bmesh.ops.delete(STILL, geom=[v for v in STILL.verts if not v.link_faces], context='VERTS')
for v in STILL.verts:
    if abs(v.co.x - SCX) < 2e-4: v.co.x = SCX
bmesh.ops.translate(STILL, vec=(-SCX, 0, 0), verts=STILL.verts)
bmesh.ops.mirror(STILL, geom=STILL.verts[:] + STILL.edges[:] + STILL.faces[:], matrix=__import__('mathutils').Matrix(), merge_dist=1e-4, axis='X')
bmesh.ops.translate(STILL, vec=(SCX, 0, 0), verts=STILL.verts)
slo, shi = keep_big(STILL, 'STILL')
blo, bhi = keep_big(BARREL, 'BARREL')
# куб: центр (1,5; −1,2), низ на основании 0,3, ширина ×1,35, высота ×1,5
SC = Vector(((slo.x + shi.x) / 2, (slo.y + shi.y) / 2, slo.z))
for v in STILL.verts:
    q = v.co - SC; v.co = Vector((1.5 + q.x * 1.35, -1.2 + q.y * 1.35, 0.3 + q.z * 1.5))
STOP = max(v.co.z for v in STILL.verts)
NECK = [v.co for v in STILL.verts if v.co.z > STOP - 0.03]
NX = sum(p.x for p in NECK) / len(NECK); NY = sum(p.y for p in NECK) / len(NECK)
print('STILL top', round(STOP, 3), 'neck', round(NX, 3), round(NY, 3))
# бочка: центр (1,5; 0,1), низ 0,5, масштаб до верха 1,4
BC = Vector(((blo.x + bhi.x) / 2, (blo.y + bhi.y) / 2, blo.z)); KB = 0.9 / (bhi.z - blo.z)
for v in BARREL.verts:
    q = v.co - BC; v.co = Vector((1.5 + q.x * KB, 0.1 + q.y * KB, 0.5 + q.z * KB))
BR = max((v.co.xy - Vector((1.5, 0.1))).length for v in BARREL.verts if v.co.z < 0.6)
print('BARREL k', round(KB, 3), 'r', round(BR, 3))

# ================================================================ новая геометрия
B = bmesh.new(); U = B.loops.layers.uv.new(UVN)
GLASS, STEAM = 1, 2
def quad_grid(p0, ds, dt, S, T, name, tile_s, tile_t, nrm, mi=0, s_off=0.0, t_off=0.0):
    """плоскость от p0 по ds (длина S) и dt (длина T), сетка по плиткам; нормаль в сторону nrm"""
    p0, ds, dt = Vector(p0), Vector(ds).normalized(), Vector(dt).normalized()
    cs = sorted(set([0.0, S] + [x - (s_off % tile_s) for x in np.arange(tile_s, S + tile_s, tile_s) if 0 < x - (s_off % tile_s) < S]))
    ct = sorted(set([0.0, T] + [x - (t_off % tile_t) for x in np.arange(tile_t, T + tile_t, tile_t) if 0 < x - (t_off % tile_t) < T]))
    F = []
    for i in range(len(cs) - 1):
        for j in range(len(ct) - 1):
            P = [(cs[i], ct[j]), (cs[i + 1], ct[j]), (cs[i + 1], ct[j + 1]), (cs[i], ct[j + 1])]
            vs = [B.verts.new(p0 + ds * s + dt * t) for s, t in P]
            f = B.faces.new(vs); f.normal_update()
            if f.normal.dot(Vector(nrm)) < 0: f.normal_flip()
            f.material_index = mi
            s0 = math.floor((cs[i] + s_off) / tile_s + 1e-6) * tile_s; t0 = math.floor((ct[j] + t_off) / tile_t + 1e-6) * tile_t
            for l in f.loops:
                q = l.vert.co - p0; s, t = q.dot(ds), q.dot(dt)
                l[U].uv = ruv(name, (s + s_off - s0) / tile_s, (t + t_off - t0) / tile_t)
            F.append(f)
    return F
def tbox(lo, hi, name, tile=(1.0, 1.0), along=None, mi=0, faces='xyzXYZ'):
    """коробка с плиточной развёрткой; along — ось волокон (u), иначе u — по горизонтали"""
    lo, hi = Vector(lo), Vector(hi); F = []
    for ax in range(3):
        for sgn, ch in ((-1, 'xyz'[ax]), (1, 'XYZ'[ax])):
            if ch not in faces: continue
            o = [i for i in range(3) if i != ax]
            if along is not None and along in o: s_ax = along
            elif ax == 2: s_ax = 0
            else: s_ax = o[0] if o[0] != 2 else o[1]
            t_ax = [i for i in o if i != s_ax][0]
            p0 = lo.copy(); p0[ax] = hi[ax] if sgn > 0 else lo[ax]
            ds = Vector((0, 0, 0)); ds[s_ax] = 1; dt = Vector((0, 0, 0)); dt[t_ax] = 1; n = Vector((0, 0, 0)); n[ax] = sgn
            F += quad_grid(p0, ds, dt, hi[s_ax] - lo[s_ax], hi[t_ax] - lo[t_ax], name, tile[0], tile[1], n, mi, lo[s_ax], lo[t_ax])
    return F
def lathe(cx, cy, prof, seg, name, mi=0, cap_top=False):
    """тело вращения: prof — [(r, z)] снизу вверх"""
    R = [[B.verts.new((cx + r * math.cos(2 * math.pi * k / seg), cy + r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)] for r, z in prof]
    F = []
    for i in range(len(R) - 1):
        for k in range(seg):
            j = (k + 1) % seg; f = B.faces.new((R[i][k], R[i][j], R[i + 1][j], R[i + 1][k])); f.material_index = mi
            for l, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))): l[U].uv = ruv(name, kk / seg, ii / (len(R) - 1))
            F.append(f)
    if prof[0][0] > 1e-4:
        f = B.faces.new(list(reversed(R[0]))); f.material_index = mi; F.append(f)
        for l in f.loops: l[U].uv = ruv(name, 0.5, 0.02)
    if cap_top and prof[-1][0] > 1e-4:
        f = B.faces.new(R[-1]); f.material_index = mi; F.append(f)
        for l in f.loops: l[U].uv = ruv(name, 0.5, 0.98)
    bmesh.ops.recalc_face_normals(B, faces=F)
    return F
def pipe(path, r, name, sides=10, mi=0):
    side, cap, L, rings = tube(B, path, r, sides, True)
    for f in side + cap:
        f.material_index = mi
    idx = {v: (i, k) for i, rg in enumerate(rings) for k, v in enumerate(rg)}
    for f in side + cap:
        for l in f.loops:
            i, kk = idx[l.vert]; l[U].uv = ruv(name, kk / sides, (L[i] / max(L[-1], 1e-6)))
    bmesh.ops.recalc_face_normals(B, faces=side + cap)
    return side + cap

# ---------------------------------------------------------------- будка
XL, XR = -2.1, 0.85                  # 0 … 2,95 м от левого края
YF, YB = -1.2, 2.1                   # 0,9 м за передним краем … задний край
WT, ZW, ZR = 0.15, 3.3, 3.5          # толщина стен, верх стен, верх крыши
tbox((XL, YF, 0), (XL + WT, YB, ZW), 'block', (2.0, 1.0))                  # левая
tbox((XR - WT, YF, 0), (XR, YB, ZW), 'block', (2.0, 1.0))                  # правая
tbox((XL + WT, YB - WT, 0), (XR - WT, YB, ZW), 'block', (2.0, 1.0))        # задняя
tbox((XL + WT, YF + 0.06, 0), (XR - WT, YB - WT, 0.05), 'floor', (1.0, 1.0), faces='Z')   # пол
roof = tbox((XL - 0.1, YF - 0.12, ZW), (XR + 0.1, YB + 0.1, ZR), 'iron', (3.4, 3.4))
# витрина: рама 0,05, низ 0,05, верх ZW; две равные створки x XL+WT … 0, дверь 0 … XR−WT
GX0, GX1, DX0, DX1 = XL + WT, 0.0, 0.0, XR - WT
FY0, FY1, FW = YF, YF + 0.06, 0.05
ZD = 2.3                                                              # верх двери, выше — фрамуга
def frame_box(lo, hi): return tbox(lo, hi, 'frame', (1.0, 1.0))
frame_box((GX0, FY0, 0), (DX1, FY1, FW))                              # порог
frame_box((GX0, FY0, ZW - FW), (DX1, FY1, ZW))                        # верхняя обвязка
frame_box((GX0, FY0, 0), (GX0 + FW, FY1, ZW))                         # левая стойка
frame_box((DX1 - FW, FY0, 0), (DX1, FY1, ZW))                         # правая стойка
XM = (GX0 + GX1) / 2
frame_box((XM - FW / 2, FY0, 0), (XM + FW / 2, FY1, ZW))              # средняя стойка
frame_box((GX1 - FW / 2, FY0, 0), (GX1 + FW / 2, FY1, ZW))            # стойка у двери
frame_box((GX1 + FW / 2, FY0, ZD), (DX1 - FW, FY1, ZD + FW))          # над дверью
def pane(x0, x1, z0, z1, y):
    f = quad_grid((x0, y, z0), (1, 0, 0), (0, 0, 1), x1 - x0, z1 - z0, 'white', 9, 9, (0, -1, 0), GLASS); return f
YG = (FY0 + FY1) / 2
pane(GX0 + FW, XM - FW / 2, FW, ZW - FW, YG); pane(XM + FW / 2, GX1 - FW / 2, FW, ZW - FW, YG)
pane(GX1 + FW / 2, DX1 - FW, ZD + FW, ZW - FW, YG)                    # фрамуга
# блочные столбы по краям витрины (торцы боковых стен уже есть) — ничего не добавляем

# ---------------------------------------------------------------- стол и колбы
TY0, TY1, TX0, TX1, TZ = YF + 0.3, YF + 0.9, XL + WT, XL + 1.95, 0.9
tbox((TX0, TY0, TZ - 0.05), (TX1, TY1, TZ), 'wood', (2.0, 0.5), along=0)
for x_ in (TX0 + 0.05, TX1 - 0.11):
    for y_ in (TY0 + 0.04, TY1 - 0.10):
        tbox((x_, y_, 0.05), (x_ + 0.06, y_ + 0.06, TZ - 0.05), 'wood', (2.0, 0.5), along=2)
    tbox((x_, TY0 + 0.04, 0.25), (x_ + 0.06, TY1 - 0.04, 0.31), 'wood', (2.0, 0.5), along=1)   # царга торцов
tbox((TX0 + 0.11, (TY0 + TY1) / 2 - 0.03, 0.25), (TX1 - 0.11, (TY0 + TY1) / 2 + 0.03, 0.31), 'wood', (2.0, 0.5), along=0)
FL_R = 0.12
FLX = [TX0 + 0.2 + i * ((TX1 - TX0 - 0.4) / 4) for i in range(5)]
FLY = (TY0 + TY1) / 2
prof = [(0.0, 0)] + [(FL_R * math.sin(math.pi * t), FL_R - FL_R * math.cos(math.pi * t)) for t in np.linspace(0.12, 0.88, 9)]
prof = [(0.05, 0.0)] + [(FL_R * math.sin(a_), FL_R - FL_R * math.cos(a_)) for a_ in np.linspace(0.45, 2.75, 10)] + \
       [(0.032, 2 * FL_R + 0.02), (0.030, 2 * FL_R + 0.14), (0.040, 2 * FL_R + 0.155), (0.036, 2 * FL_R + 0.165)]
BUB = []
for x_ in FLX:
    lathe(x_, FLY, [(r, TZ + z) for r, z in prof], 16, 'white', GLASS)
    BUB.append(Vector((x_, FLY, TZ + 0.06)))

# ---------------------------------------------------------------- вытяжная труба
CX, CY, CR = XL + 0.35, YB - 0.35, 0.14
tbox((CX - 0.24, CY - 0.24, ZR), (CX + 0.24, CY + 0.24, ZR + 0.04), 'iron', (1.0, 1.0))
for sx in (-1, 1):
    for sy in (-1, 1):
        lathe(CX + sx * 0.18, CY + sy * 0.18, [(0.022, ZR + 0.04), (0.022, ZR + 0.055), (0.012, ZR + 0.065)], 6, 'frame', cap_top=True)
lathe(CX, CY, [(CR, ZR + 0.04), (CR, 4.75), (CR + 0.025, 4.75), (CR + 0.025, 4.82), (CR, 4.82), (CR, 5.0), (CR - 0.02, 5.0), (CR - 0.02, 4.85)], 16, 'iron')

# ---------------------------------------------------------------- основание куба с топкой и потёками
SX0, SX1, SY0, SY1, SZ = 1.0, 2.0, -1.7, -0.7, 0.3
tbox((SX0, SY0, 0), (SX1, SY1, SZ), 'block', (2.0, 1.0), faces='xXYZ')
# перёд: блоки с потёками, проём топки 0,34 × 0,18
OX0, OX1, OZ0, OZ1 = 1.33, 1.67, 0.05, 0.23
def stain_face(x0, x1, z0, z1):
    f = quad_grid((x0, SY0, z0), (1, 0, 0), (0, 0, 1), x1 - x0, z1 - z0, 'stain', 9, 9, (0, -1, 0))
    for ff in f:
        for l in ff.loops: l[U].uv = ruv('stain', (l.vert.co.x - SX0) / (SX1 - SX0), 0.4 + 0.6 * l.vert.co.z / SZ)
stain_face(SX0, OX0, 0, SZ); stain_face(OX1, SX1, 0, SZ); stain_face(OX0, OX1, 0, OZ0); stain_face(OX0, OX1, OZ1, SZ)
tbox((OX0, SY0, OZ0), (OX1, SY0 + 0.25, OZ1), 'dark', (1, 1), faces='xXzZY')   # глубина топки
for lo_, hi_ in (((OX0 - 0.03, SY0 - 0.015, OZ0 - 0.03), (OX1 + 0.03, SY0, OZ0)), ((OX0 - 0.03, SY0 - 0.015, OZ1), (OX1 + 0.03, SY0, OZ1 + 0.03)),
                 ((OX0 - 0.03, SY0 - 0.015, OZ0), (OX0, SY0, OZ1)), ((OX1, SY0 - 0.015, OZ0), (OX1 + 0.03, SY0, OZ1))):
    frame_box(lo_, hi_)

# ---------------------------------------------------------------- основание бочки, труба, змеевик, носик
BX, BY = 1.5, 0.1
tbox((BX - 0.4, BY - 0.4, 0), (BX + 0.4, BY + 0.4, 0.5), 'block', (2.0, 1.0))
ZP = STOP + 0.25
path = [(NX, NY, STOP - 0.05), (NX, NY, ZP - 0.12)]
for k_ in range(1, 6):
    a_ = math.pi / 2 * k_ / 5; path.append((NX, NY + 0.12 - 0.12 * math.cos(a_), ZP - 0.12 + 0.12 * math.sin(a_)))
yb = BY - 0.35
path.append((NX, yb - 0.12, ZP))
for k_ in range(1, 6):
    a_ = math.pi / 2 * k_ / 5; path.append((NX, yb - 0.12 + 0.12 * math.sin(a_), ZP - 0.12 + 0.12 * math.cos(a_)))
ZC0, ZC1, RC = 1.36, 1.47, 0.25                                       # змеевик: два витка над водой
path.append((NX, yb, ZC1 + 0.12))
# подход к началу витка
a0 = math.atan2(yb - BY, NX - BX)
path.append((BX + RC * math.cos(a0), BY + RC * math.sin(a0), ZC1))
for k_ in range(1, 41):
    t = k_ / 40; a_ = a0 - t * 4 * math.pi
    path.append((BX + RC * math.cos(a_), BY + RC * math.sin(a_), ZC1 - (ZC1 - ZC0) * t))
COPPER_PIPE = pipe(path, 0.035, 'copper', 10)
lathe(NX, NY, [(0.11, STOP - 0.01), (0.075, STOP + 0.08), (0.045, STOP + 0.16)], 12, 'copper')   # горловина
# носик: спереди бочки на 0,55, на 0,2 за перёд основания, кончик вниз
SPY0 = BY - BR + 0.03; SPY1 = BY - 0.4 - 0.2
sp = [(BX, SPY0, 0.55), (BX, SPY1 + 0.05, 0.55)]
for k_ in range(1, 5):
    a_ = math.pi / 2 * k_ / 4; sp.append((BX, SPY1 + 0.05 - 0.05 * math.sin(a_), 0.55 - 0.05 + 0.05 * math.cos(a_)))
sp.append((BX, SPY1, 0.50))
pipe(sp, 0.022, 'copper', 10)
print('SPOUT tip', SPY1, 'gap', 0.50, 'plinth front', BY - 0.4)

# ---------------------------------------------------------------- стеллаж у правой стены снаружи, сзади
RX0, RX1, RY0, RY1, RH = XR, XR + 0.4, YF + 2.1 - 0.0, YF + 3.0, 1.8   # 3,0 … 3,9 м за передним краем
RY0, RY1 = -2.1 + 3.0, -2.1 + 3.9
for x_ in (RX0 + 0.01, RX1 - 0.06):
    for y_ in (RY0, RY1 - 0.05):
        tbox((x_, y_, 0), (x_ + 0.05, y_ + 0.05, RH), 'rackwood', (2.0, 0.5), along=2)
for zs in (0.30, 0.82, 1.34):
    tbox((RX0 + 0.01, RY0 - 0.01, zs - 0.03), (RX1 - 0.01, RY1 + 0.01, zs), 'rackwood', (2.0, 0.5), along=1)
for x_ in (RX0 + 0.01, RX1 - 0.06):
    tbox((x_ + 0.01, RY0 + 0.05, RH - 0.08), (x_ + 0.04, RY1 - 0.05, RH - 0.03), 'rackwood', (2.0, 0.5), along=1)

# ================================================================ узлы
mat.name = 'chemlab'
gm = bpy.data.materials.new('chemlab_glass'); gm.use_nodes = True
bs = [n for n in gm.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
bs.inputs['Base Color'].default_value = (0.80, 0.88, 0.90, 1); bs.inputs['Alpha'].default_value = 0.22; bs.inputs['Roughness'].default_value = 0.05
sm = bpy.data.materials.new('chemlab_steam'); sm.use_nodes = True
bs2 = [n for n in sm.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
bs2.inputs['Base Color'].default_value = (0.92, 0.92, 0.94, 1); bs2.inputs['Alpha'].default_value = 0.55; bs2.inputs['Roughness'].default_value = 0.9
for m_ in (gm, sm):
    for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
        try: setattr(m_, attr, val)
        except Exception: pass
MATS = [mat, gm, sm]

# дверь (отдельный bmesh): рама и стекло, ось на левой кромке
B_main = B
B = bmesh.new(); U = B.loops.layers.uv.new(UVN)
DL0, DL1 = GX1 + FW / 2 + 0.005, DX1 - FW - 0.005
frame_box((DL0, FY0 + 0.005, 0.01), (DL0 + 0.05, FY1 - 0.005, ZD - 0.005))
frame_box((DL1 - 0.05, FY0 + 0.005, 0.01), (DL1, FY1 - 0.005, ZD - 0.005))
frame_box((DL0 + 0.05, FY0 + 0.005, 0.01), (DL1 - 0.05, FY1 - 0.005, 0.12))
frame_box((DL0 + 0.05, FY0 + 0.005, ZD - 0.06), (DL1 - 0.05, FY1 - 0.005, ZD - 0.005))
pane(DL0 + 0.05, DL1 - 0.05, 0.12, ZD - 0.06, YG)
hp = [(DL1 - 0.10, FY0 - 0.004, 0.95), (DL1 - 0.10, FY0 - 0.06, 0.98), (DL1 - 0.10, FY0 - 0.06, 1.22), (DL1 - 0.10, FY0 - 0.004, 1.25)]
pipe(hp, 0.012, 'frame', 8)
for zh in (0.35, ZD - 0.4):                                           # петли слева
    frame_box((DL0 - 0.025, FY0 - 0.01, zh), (DL0 + 0.01, FY0 + 0.012, zh + 0.12))
B_door = B

# пар: клубы над трубой и над куполом
B = bmesh.new(); U = B.loops.layers.uv.new(UVN)
def puff(c, r):
    res = bmesh.ops.create_icosphere(B, subdivisions=2, radius=r)
    for v in res['verts']: v.co += Vector(c)
    for f in {f for v in res['verts'] for f in v.link_faces}:
        f.material_index = STEAM; f.smooth = True
        for l in f.loops: l[U].uv = ruv('white', 0.5, 0.5)
STEAM_TOP = Vector((CX, CY, 5.0))
for c, r in (((CX, CY, 5.12), 0.13), ((CX + 0.08, CY - 0.03, 5.30), 0.16), ((CX - 0.05, CY + 0.05, 5.50), 0.19)):
    puff(c, r)
for c, r in (((NX, NY - 0.05, STOP + 0.40), 0.09), ((NX + 0.06, NY - 0.1, STOP + 0.55), 0.12)):
    puff(c, r)
B_steam = B

def bubble_bm(c):
    b = bmesh.new(); u = b.loops.layers.uv.new(UVN)
    res = bmesh.ops.create_icosphere(b, subdivisions=1, radius=0.014)
    for v in res['verts']: v.co += c
    for f in b.faces:
        f.material_index = STEAM; f.smooth = True
        for l in f.loops: l[u].uv = ruv('white', 0.5, 0.5)
    return b
DRIP = Vector((BX, SPY1, 0.47))
b_drip = bmesh.new(); u_ = b_drip.loops.layers.uv.new(UVN)
r_ = bmesh.ops.create_icosphere(b_drip, subdivisions=1, radius=0.013)
for v in r_['verts']:
    v.co.z *= 1.4 if v.co.z < 0 else 1.0
    if v.co.z > 0: v.co.xy *= 1 - v.co.z / 0.03
    v.co += DRIP
for f in b_drip.faces:
    f.material_index = GLASS; f.smooth = True
    for l in f.loops: l[u_].uv = ruv('white', 0.5, 0.5)

# слить куб и бочку с основной сеткой
for part in (STILL, BARREL):
    me_ = bpy.data.meshes.new('tmp'); part.to_mesh(me_); part.free(); B_main.from_mesh(me_)
for b_ in (B_main, B_door, B_steam):
    bmesh.ops.remove_doubles(b_, verts=b_.verts, dist=1e-5)
    bmesh.ops.triangulate(b_, faces=b_.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
check_open('body', B_main); check_open('door', B_door)
save_tex(mat, tex, f'{TRIPO}/{ID}/{ID}_tex.jpg')
for o in list(bpy.data.objects):
    if o is not root: bpy.data.objects.remove(o)
Bo = node(B_main, 'Body', MATS, root, Vector((0, 0, 0)))
node(B_door, 'door', MATS, root, Vector((DL0, YG, 0)))
node(B_steam, 'steam', MATS, root, STEAM_TOP)
for i, c in enumerate(BUB):
    node(bubble_bm(c), f'bubble_{i + 1}', MATS, root, c)
node(b_drip, 'drip', MATS, root, DRIP)
point('use', root, ((DL0 + DL1) / 2, YF - 0.8, 0))
point('ready', root, (XM, YF - 0.8, 0))
point('worker_spot', root, ((TX0 + TX1) / 2, TY1 + 0.45, 0.05))
point('flasks', root, ((FLX[0] + FLX[-1]) / 2, FLY, TZ + 2 * FL_R + 0.17))
point('steam', root, tuple(STEAM_TOP))
point('out_rack', root, ((RX0 + RX1) / 2, (RY0 + RY1) / 2, 0.82))
point('bubble', root, ((XL + XR) / 2, (YF + YB) / 2, ZR + 0.6))
finish(OUT)

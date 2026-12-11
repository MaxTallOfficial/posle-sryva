"""Нары бункера (bunker_bunk): 2,0 × 0,9 × 1,7 м, без узлов и точек.

Что было (2026-12-11, Tripo, после finish.py rot −90, ширина 2,0): глубина 1,1 м (по записи 0,9); стойки — косые
бруски ~0,15 м с разлётом книзу, рамы настилов — толстые брусья 0,17 м, цвет рамы — рыжее «дерево» с ржавчиной.
ТЗ (fix_ru, после картинки): стойки — квадратные бруски 0,1 м, рамы настилов — уголок ~0,06 м, матрасы и высоты
настилов оставить, рама — тёмное железо без рыжего тона.
Что сделано (модель собрана заново, от Tripo — высоты настилов и краска матраса):
- матрасы Tripo были срощены со стойками и рамами (осколки на углах), поэтому построены новые: брус 1,79 × 0,85 с
  мягкой фаской 3,5 см, низ на прежних высотах 0,455 и 1,345, верх 0,61 и 1,52; краска — развёртка верха матраса
  Tripo (полосы), взята с текстуры по точкам поверхности;
- рама: 4 стойки 0,1 × 0,1 × 1,7 с фаской, на каждом настиле уголок 60 × 60 × 6 мм по периметру (стенка заподлицо с
  наружной гранью стоек, полка внутрь под матрас), три поперечные полосы под матрасом, на углах накладки с двумя болтами;
- глубина 0,9 м по записи (было 1,1);
- текстура новая 2048 × 1024: низ — тёмное серое железо с мелким шумом и тёмными пятнами (без рыжего), верх — матрас.
brun.sh finish.py bunker_bunk → brun.sh bunker_bunk_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, UVSource, check_open, node, open_loops
from tools8a_kit import tex_image, tex_pixels, save_tex
from fix_kit import finish, cbox, box

ID = 'bunker_bunk'
TRIPO = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo')
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
ul = bm.loops.layers.uv.active

# ---------------------------------------------------------------- глубина 0,9
ys = [v.co.y for v in bm.verts]; SY = 0.9 / (max(ys) - min(ys)); yc = (max(ys) + min(ys)) / 2
for v in bm.verts: v.co.y = (v.co.y - yc) * SY
print('SCALE Y', round(SY, 4))

X1, Y1, P, ZT = 1.0, 0.45, 0.10, 1.70       # стойки: наружные грани x ±1,0, y ±0,45, сечение 0,1, верх 1,7
img = tex_image(mat); TW, TH = img.size; src = tex_pixels(img).copy()
uvs = UVSource(bm)
def texel(uv): return src[min(int(uv[1] * TH), TH - 1), min(int(uv[0] * TW), TW - 1), :3]

# ---------------------------------------------------------------- новая текстура 2048 × 1024
# низ (256 строк) — тёмное железо рамы; верх (768 строк) — развёртка верха матраса Tripo (x → u, y → v)
NW, NH, HI = 2048, 1024, 256
rng = np.random.default_rng(7)
def lowfreq(h, w, cell):
    g = rng.normal(0, 1, (h // cell + 2, w // cell + 2))
    yi = np.arange(h) / cell; xi = np.arange(w) / cell
    y0 = yi.astype(int); x0 = xi.astype(int); fy = (yi - y0)[:, None]; fx = (xi - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
IRON = np.array([0.36, 0.345, 0.33])
k = 1 + 0.07 * lowfreq(HI, NW, 64) + 0.04 * lowfreq(HI, NW, 12) + 0.025 * rng.normal(0, 1, (HI, NW))
k = k - np.clip(lowfreq(HI, NW, 40) - 1.3, 0, None) * 0.35          # редкие тёмные пятна
tex = np.ones((NH, NW, 4), np.float32)
tex[:HI, :, :3] = np.clip(IRON[None, None, :] * k[:, :, None], 0, 1)

MX, MY = 0.895, 0.425             # полуразмеры нового матраса
ZS = 1.60                                     # верх матраса Tripo (верхний настил) — образец
sw, sh = NW // 2, (NH - HI) // 2
smp = np.zeros((sh, sw, 3), np.float32)
for r in range(sh):
    y = (-1 + 2 * (r + 0.5) / sh) * 0.27
    for c in range(sw):
        x = (-1 + 2 * (c + 0.5) / sw) * 0.64
        smp[r, c] = texel(uvs.at((x, y, ZS)))
def upscale(a, h, w):
    yi = np.clip((np.arange(h) + 0.5) * a.shape[0] / h - 0.5, 0, a.shape[0] - 1); xi = np.clip((np.arange(w) + 0.5) * a.shape[1] / w - 0.5, 0, a.shape[1] - 1)
    y0 = np.minimum(yi.astype(int), a.shape[0] - 2); x0 = np.minimum(xi.astype(int), a.shape[1] - 2); fy = (yi - y0)[:, None, None]; fx = (xi - x0)[None, :, None]
    return (a[y0][:, x0] * (1 - fx) + a[y0][:, x0 + 1] * fx) * (1 - fy) + (a[y0 + 1][:, x0] * (1 - fx) + a[y0 + 1][:, x0 + 1] * fx) * fy
big = upscale(smp, NH - HI, NW)
tex[HI:, :, :3] = big
def uv_mat(x, y):
    return ((x + MX) / (2 * MX) * (NW - 8) / NW + 4 / NW, (HI + 4 + (y + MY) / (2 * MY) * (NH - HI - 8)) / NH)
def uv_iron(faces, axis):
    """u — вдоль элемента, v — по сечению; всё внутри полосы железа"""
    o = [i for i in range(3) if i != axis]
    for f in faces:
        for l in f.loops:
            c = l.vert.co
            u = ((c[axis] + 1.05) / 2.2) % 1.0
            w = ((abs(c[o[0]]) + abs(c[o[1]])) * 1.7) % 1.0
            l[ul].uv = (0.004 + u * 0.992, (4 + w * (HI - 8)) / NH)

# ---------------------------------------------------------------- от Tripo — только высоты настилов
ZL, ZU = 0.455, 1.345            # верх старых рам = низ матрасов
ZLT, ZUT = 0.609, 1.517          # верх матрасов
bm.free()
M = bmesh.new(); ul = M.loops.layers.uv.new('UVMap')

# ---------------------------------------------------------------- матрасы: мягкий брус с фаской, развёртка сверху
for z0, z1 in ((ZL, ZLT), (ZU, ZUT)):
    r = bmesh.ops.create_cube(M, size=1); vv = r['verts']
    bmesh.ops.scale(M, vec=(2 * MX, 2 * MY, z1 - z0), verts=vv); bmesh.ops.translate(M, vec=(0, 0, (z0 + z1) / 2), verts=vv)
    ee = list({e for v in vv for e in v.link_edges})
    bmesh.ops.bevel(M, geom=ee, offset=0.035, segments=3, profile=0.5, affect='EDGES')
    fs = list({f for v in M.verts if z0 - 0.001 < v.co.z < z1 + 0.001 for f in v.link_faces})
    for f in fs:
        f.smooth = True
        for l in f.loops: l[ul].uv = uv_mat(l.vert.co.x, l.vert.co.y)
    # верх чуть пухлее к середине
    for v in M.verts:
        if z0 - 0.001 < v.co.z < z1 + 0.001 and v.co.z > z1 - 0.001:
            v.co.z += 0.012 * (1 - (v.co.x / MX) ** 2) * (1 - (v.co.y / MY) ** 2)
print('MATTRESS ok')

# ---------------------------------------------------------------- рама
L, T = 0.06, 0.006                           # уголок
CH = 0.008
for sx in (-1, 1):
    for sy in (-1, 1):
        lo = (min(sx * X1, sx * (X1 - P)), min(sy * Y1, sy * (Y1 - P)), 0); hi = (max(sx * X1, sx * (X1 - P)), max(sy * Y1, sy * (Y1 - P)), ZT)
        uv_iron(cbox(M, lo, hi, CH), 2)
XI = X1 - P                                  # внутренние грани стоек по x
YI = Y1 - P
for zt in (ZL, ZU):
    for sy in (-1, 1):
        # продольный уголок: стенка заподлицо с наружной гранью стоек, полка внутрь под матрас
        uv_iron(box(M, (-XI, min(sy * Y1, sy * (Y1 - T)), zt - L), (XI, max(sy * Y1, sy * (Y1 - T)), zt)), 0)
        uv_iron(box(M, (-XI, min(sy * (Y1 - T), sy * (Y1 - L)), zt - T), (XI, max(sy * (Y1 - T), sy * (Y1 - L)), zt)), 0)
    for sx in (-1, 1):
        # торцевой уголок между стойками
        uv_iron(box(M, (min(sx * X1, sx * (X1 - T)), -YI, zt - L), (max(sx * X1, sx * (X1 - T)), YI, zt)), 1)
        uv_iron(box(M, (min(sx * (X1 - T), sx * (X1 - L)), -YI, zt - T), (max(sx * (X1 - T), sx * (X1 - L)), YI, zt)), 1)
    for xc in (-0.45, 0.0, 0.45):
        # поперечные полосы под матрасом
        uv_iron(box(M, (xc - 0.025, -(Y1 - T), zt - 2 * T), (xc + 0.025, Y1 - T, zt - T)), 1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            # накладка на стойку и конец уголка, два болта
            x0, x1 = sorted((sx * (X1 - 0.005), sx * (X1 - P - 0.07)))
            y0, y1 = sorted((sy * Y1, sy * (Y1 + 0.006)))
            uv_iron(box(M, (x0, y0, zt - L - 0.012), (x1, y1, zt + 0.006)), 0)
            for zb in (zt - 0.016, zt - L + 0.004):
                xb = sx * (X1 - P - 0.035)
                by0, by1 = sorted((sy * (Y1 + 0.006), sy * (Y1 + 0.016)))
                uv_iron(cbox(M, (xb - 0.011, by0, zb - 0.011), (xb + 0.011, by1, zb + 0.011), 0.004), 1)

bmesh.ops.triangulate(M, faces=M.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
check_open('bunk', M)
save_tex(mat, tex, f'{TRIPO}/{ID}/{ID}_tex.jpg')
for o in list(bpy.data.objects):
    if o is not root: bpy.data.objects.remove(o)
node(M, 'Body', [mat], root, Vector((0, 0, 0)))
finish(OUT)

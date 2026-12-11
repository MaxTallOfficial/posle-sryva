"""Пульт бункера (bunker_console): 1,8 × 0,8 × 1,3 м, без узлов и точек.

Что было (2026-12-11, Tripo, после finish.py rot −90, ширина 1,8): столешница на 0,745 м, верх панели косой
(1,31 слева → 1,25 справа, «запечённая» изометрия), панель толщиной 0,2 м мятая вокруг приборов; приборы ~0,33 м
с ободом, центры 1,02–1,05 м, шаг неровный (0,41 / 0,37 / 0,40); телефон 0,46 × 0,23 м с витым шнуром справа;
железо рыже-коричневое.
ТЗ (fix_ru, после картинки): телефон 0,25 × 0,12 м с трубкой, у правого края столешницы, в 0,15 м перед панелью,
шнур убрать или прижать; столешница на 0,8 м; верх панели 1,3 м (править панель, не масштабировать целиком);
приборы 0,26 по лицу, ~0,3 с ободом, низ обода на 0,15 выше столешницы, центры ~1,08, шаг равный; трубку и обод,
телефон и столешницу разделить объёмами; железо серо-коричневое #685850, ржавчина крупными пятнами.
Что сделано:
- корпус, столешница и панель построены заново ровными брусьями с фаской: корпус 1,72 × 0,71 × 0,76 с боковыми
  стойками по фасаду, столешница 1,8 × 0,78 × 0,04 (верх 0,80), панель 1,76 × 0,14 × 0,50 (верх 1,30);
- приборы новые: обод 0,30 (лицо 0,26), шесть винтов на ободе, циферблат — с прибора Tripo (снят лучами спереди),
  у каждого прибора стрелка повёрнута по-своему; центры 1,10 (низ обода 0,95 = столешница + 0,15), шаг 0,42;
- телефон Tripo вырезан со столешницы, уменьшен до 0,25 м (×0,54, высота 0,12), низ закрыт, поставлен у правого края
  в 0,15 м перед панелью; витой шнур уменьшился вместе с телефоном и прижат к его боку (~3 см);
- текстура: исходная (для телефона) + полоса сверху: серо-коричневое железо #685850 с крупными пятнами ржавчины,
  тёмный металл ободов, циферблат. Картинка 2048 × 3072.
brun.sh finish.py bunker_console → brun.sh bunker_console_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
from mathutils.geometry import barycentric_transform
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, UVSource, check_open, node, open_loops
from tools8a_kit import tex_image, tex_pixels, save_tex, islands
from fix_kit import finish, cbox, box

ID = 'bunker_console'
TRIPO = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo')
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
ul = bm.loops.layers.uv.active
img = tex_image(mat); TW, TH = img.size; src = tex_pixels(img).copy()
uvs = UVSource(bm)
def texel(uv): return src[min(int(uv[1] * TH), TH - 1), min(int(uv[0] * TW), TW - 1), :3]
def ray_uv(o, d):
    loc, n, i, dist = uvs.tree.ray_cast(Vector(o), Vector(d))
    if loc is None: return None
    f = uvs.bm.faces[i]; A, B, C = [l.vert.co for l in f.loops]; ua, ub, uc = [l[uvs.uv].uv.to_3d() for l in f.loops]
    r = barycentric_transform(loc, A, B, C, ua, ub, uc); return (r.x, r.y)

# ---------------------------------------------------------------- новая текстура: исходная + полоса 1024 сверху
EH = 1024; NH = TH + EH
tex = np.ones((NH, TW, 4), np.float32); tex[EH:] = src
rng = np.random.default_rng(11)
def lowfreq(h, w, cell):
    g = rng.normal(0, 1, (h // cell + 2, w // cell + 2))
    yi = np.arange(h) / cell; xi = np.arange(w) / cell
    y0 = yi.astype(int); x0 = xi.astype(int); fy = (yi - y0)[:, None]; fx = (xi - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    A = g[y0][:, x0]; B = g[y0][:, x0 + 1]; C = g[y0 + 1][:, x0]; D = g[y0 + 1][:, x0 + 1]
    return (A * (1 - fx) + B * fx) * (1 - fy) + (C * (1 - fx) + D * fx) * fy
# железо #685850 с крупной ржавчиной: столбцы 0…1535, строки 0…1023
IW = 1536
IRON = np.array([0x68, 0x58, 0x50]) / 255; RUST = np.array([0.50, 0.29, 0.16])
k = 1 + 0.06 * lowfreq(EH, IW, 96) + 0.035 * lowfreq(EH, IW, 14) + 0.02 * rng.normal(0, 1, (EH, IW))
r = lowfreq(EH, IW, 150) + 0.35 * lowfreq(EH, IW, 40)
rw = np.clip((r - 0.75) / 0.35, 0, 1)[:, :, None] * (0.75 + 0.25 * np.clip(lowfreq(EH, IW, 10), -1, 1)[:, :, None])
iron = IRON[None, None, :] * k[:, :, None]; iron = iron * (1 - rw) + RUST[None, None, :] * k[:, :, None] * rw
tex[:EH, :IW, :3] = np.clip(iron, 0, 1)
# тёмный металл ободов: столбцы 1536…2047, строки 512…1023
DM = np.array([0.34, 0.28, 0.23])
tex[512:EH, IW:, :3] = np.clip(DM[None, None, :] * (1 + 0.06 * lowfreq(512, 512, 24) + 0.03 * rng.normal(0, 1, (512, 512)))[:, :, None], 0, 1)
# циферблат: столбцы 1536…2047, строки 0…511 — снят лучами спереди с прибора Tripo №2
G0 = Vector((-0.166, 0, 1.03)); GR = 0.145
for rr in range(512):
    for cc in range(512):
        dx = (cc + 0.5) / 512 * 2 - 1; dz = (rr + 0.5) / 512 * 2 - 1
        u = ray_uv((G0.x + dx * GR, -0.6, G0.z + dz * GR), (0, 1, 0))
        tex[rr, IW + cc, :3] = texel(u) if u is not None else (0.85, 0.82, 0.74)
def sh(u, v): return (u / TW, v / NH)       # пиксели → UV новой картинки
def uv_iron_face(f):
    n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); o = [i for i in range(3) if i != ax]
    for l in f.loops:
        c = l.vert.co; s_ = (c[o[0]] + 0.95) / 1.9; t_ = (c[o[1]] + 0.45 if o[1] == 1 else c[o[1]]) / 1.36
        l[ul].uv = sh(4 + min(max(s_, 0), 1) * (IW - 8), 4 + min(max(t_, 0), 1) * (EH - 8))
def uv_dark(faces):
    for f in faces:
        for l in f.loops:
            c = l.vert.co; l[ul].uv = sh(IW + 8 + ((c.x * 3.1) % 1) * 496, 520 + ((c.z * 2.7 + c.y * 3.3) % 1) * 496)

# ---------------------------------------------------------------- телефон Tripo
ZD = 0.745                                   # столешница Tripo
cut(bm, (0, 0, ZD + 0.013), (0, 0, 1))
PH = take(bm, lambda c, f: c.x > 0.40 and c.y < 0.15 and ZD + 0.013 < c.z < 0.975)
bm.free(); ul = PH.loops.layers.uv.active
isl = sorted(islands(PH), key=len, reverse=True); print('PHONE islands', [len(i) for i in isl[:6]])
small = [f for i in isl[1:] for f in i]                 # только корпус телефона с трубкой
bmesh.ops.delete(PH, geom=small, context='FACES'); bmesh.ops.delete(PH, geom=[v for v in PH.verts if not v.link_faces], context='VERTS')
nc = 0
for ring, ok in open_loops(PH):
    if not ok or len(ring) < 3: continue
    try: f = PH.faces.new(list(reversed(ring)))
    except ValueError: continue
    lp = [l for l in ring[0].link_loops if l.face is not f]; u = tuple(lp[0][ul].uv) if lp else (0.5, 0.5)
    for t in bmesh.ops.triangulate(PH, faces=[f], quad_method='BEAUTY', ngon_method='BEAUTY')['faces']:
        for l in t.loops: l[ul].uv = u
    nc += 1
lo = Vector([min(v.co[i] for v in PH.verts) for i in range(3)]); hi = Vector([max(v.co[i] for v in PH.verts) for i in range(3)])
print('PHONE caps', nc, 'bbox', [round(x, 3) for x in lo], [round(x, 3) for x in hi])
for f in PH.faces:
    for l in f.loops: l[ul].uv.y = (l[ul].uv.y * TH + EH) / NH

# ---------------------------------------------------------------- новая геометрия
ZT, ZP = 0.80, 1.30                          # верх столешницы, верх панели
PF, PB = 0.26, 0.40                          # панель: перёд и зад по y
M = bmesh.new(); ulm = M.loops.layers.uv.new('UVMap'); ul = ulm
iron = []
iron += cbox(M, (-0.86, -0.33, 0.0), (0.86, 0.38, ZT - 0.04), 0.01)                 # корпус
for sx in (-1, 1):                                                                    # стойки фасада
    x0, x1 = sorted((sx * 0.86, sx * 0.79)); iron += cbox(M, (x0 - 0.004 * sx * 0, -0.345, 0.0), (x1, -0.325, ZT - 0.04), 0.006)
iron += cbox(M, (-0.79, -0.342, 0.0), (0.79, -0.325, 0.07), 0.005)                   # цоколь
iron += cbox(M, (-0.90, -0.385, ZT - 0.04), (0.90, 0.40, ZT), 0.012)                 # столешница
iron += cbox(M, (-0.88, PF, ZT), (0.88, PB, ZP), 0.012)                              # панель
for f in iron: f.normal_update(); uv_iron_face(f)

GZ = ZT + 0.15 + 0.15                        # центр прибора: низ обода = столешница + 0,15
GX = [-0.63, -0.21, 0.21, 0.63]
ANG = [0.35, -0.25, 0.6, -0.05]              # поворот циферблата (рад) — стрелки врозь
RO, RI, RF = 0.15, 0.13, 0.13
def ring(c, r0, r1, y0, y1, n=32):
    V = lambda r, a_, y: M.verts.new((c.x + r * math.cos(a_), y, c.z + r * math.sin(a_)))
    A0 = [V(r1, 2 * math.pi * k / n, y0) for k in range(n)]; A1 = [V(r1, 2 * math.pi * k / n, y1) for k in range(n)]
    B0 = [V(r0, 2 * math.pi * k / n, y0) for k in range(n)]; B1 = [V(r0, 2 * math.pi * k / n, y1) for k in range(n)]
    F = []
    for k in range(n):
        j = (k + 1) % n
        F += [M.faces.new((A0[k], A0[j], A1[j], A1[k])), M.faces.new((B0[j], B0[k], B1[k], B1[j])),
              M.faces.new((A0[j], A0[k], B0[k], B0[j])), M.faces.new((A1[k], A1[j], B1[j], B1[k]))]
    return F
for gx, ang in zip(GX, ANG):
    c = Vector((gx, 0, GZ))
    rf = ring(c, RI, RO, PF - 0.045, PF)                                              # обод
    bmesh.ops.recalc_face_normals(M, faces=rf); uv_dark(rf)
    # циферблат — диск чуть утоплен в обод
    n = 32; ctr = M.verts.new((gx, PF - 0.025, GZ))
    rim = [M.verts.new((gx + RF * math.cos(2 * math.pi * k / n), PF - 0.025, GZ + RF * math.sin(2 * math.pi * k / n))) for k in range(n)]
    df = [M.faces.new((ctr, rim[(k + 1) % n], rim[k])) for k in range(n)]
    for f in df:
        f.normal_update()
        if f.normal.y > 0: f.normal_flip()
        for l in f.loops:
            dx, dz = (l.vert.co.x - gx) / RF, (l.vert.co.z - GZ) / RF
            ca, sa = math.cos(ang), math.sin(ang); rx, rz = ca * dx - sa * dz, sa * dx + ca * dz
            l[ul].uv = sh(IW + 256 + rx * 250, 256 + rz * 250)
    for k in range(6):                                                                # винты на ободе
        a_ = math.pi / 6 + 2 * math.pi * k / 6; px_, pz_ = gx + 0.14 * math.cos(a_), GZ + 0.14 * math.sin(a_)
        bf = cbox(M, (px_ - 0.009, PF - 0.052, pz_ - 0.009), (px_ + 0.009, PF - 0.044, pz_ + 0.009), 0.003)
        uv_dark(bf)
print('GAUGES centres', GX, 'z', GZ, 'rim bottom', round(GZ - RO, 3))

# ---------------------------------------------------------------- телефон: ×0,54, к правому краю, 0,15 перед панелью
S = 0.25 / (hi.x - lo.x)
SZ = 0.12 / (hi.z - lo.z)                    # высота с трубкой 0,12
for v in PH.verts:
    q = v.co - Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)); v.co = Vector((q.x * S, q.y * S, q.z * SZ))
w, d = (hi.x - lo.x) * S, (hi.y - lo.y) * S
off = Vector((0.90 - 0.04 - w / 2, PF - 0.15 - d / 2, ZT))
for v in PH.verts: v.co += off
plo = Vector([min(v.co[i] for v in PH.verts) for i in range(3)]); phi = Vector([max(v.co[i] for v in PH.verts) for i in range(3)])
print('PHONE scale', round(S, 3), round(SZ, 3), 'bbox', [round(x, 3) for x in plo], [round(x, 3) for x in phi])
PH.to_mesh(me_ph := bpy.data.meshes.new('ph')); PH.free(); M.from_mesh(me_ph)

bmesh.ops.triangulate(M, faces=M.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
check_open('console', M)
save_tex(mat, tex, f'{TRIPO}/{ID}/{ID}_tex.jpg')
for o in list(bpy.data.objects):
    if o is not root: bpy.data.objects.remove(o)
node(M, 'Body', [mat], root, Vector((0, 0, 0)))
finish(OUT)

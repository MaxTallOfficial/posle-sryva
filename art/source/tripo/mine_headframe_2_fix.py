"""Копёр шахты, уровень 2 (mine_headframe_2): площадка 4 × 4 м, высота 7,0 м (верх шкива).

Что было (2026-12-11, Tripo, после finish.py rot −90, высота 7,0): 6,2 × 6,5 м вместо 4 × 4; башня 3,0 м у земли, верхняя
рама на 5,25 (по записи 2,4 м и 5,8); будка 2,5 м шириной с лебёдкой поперёк (ось слева направо); вентилятор на крыше
будки на 2,5–3,8 м, воздуховод наверху и колено внутри башни; борт ствола с коробом; ящик для руды без боковых стенок;
стойки жёлоба у ящика; вся сталь рыжая с рябью ржавчины.
ТЗ (fix_ru, приёмка «принять после правок в Blender»): будка с лебёдкой вдвое уже (2,7–3,9 м, зазор 0,3 до ноги башни,
площадка 4,0 м); вентилятор на земле за будкой (2,7–3,6 × 3,2–3,9, ось на 0,4); воздуховод 0,3 на высоте 0,4 в 0,2 м за
задними ногами, поворот вперёд на 1,2 м через нижнюю заднюю панель в задний борт ствола; стойки жёлоба на переднем
борту ствола, верх жёлоба 1,5, низ над задней стенкой ящика на 0,6; башня и шкив — светлая сталь без ржавчины, будка
тёмная, бадья — единственный жёлтый; спереди две панели с раскосами и открытая нижняя под поперечиной на 1,9; борт без короба.

Что сделано (раскладка из промпта, x — от левого края площадки, y — за передним краем; в модели начало — центр площадки):
- от Tripo: бадья с дужкой (обрезана цепь над кольцом, масштаб: ширина 0,6), вентилятор (срезан воздуховод по x 1,6,
  барабан 0,7, ножки сжаты по высоте, ось 0,45); их краска перенесена с текстуры Tripo в новый атлас по новой развёртке;
  краска досок ящика снята с передней стенки ящика Tripo;
- построено заново: башня (4 ноги 0,18 с наклоном к раме 1,8 на 5,8, пояса на 1,9 и 3,85, крестовые раскосы на левой,
  правой и задней сторонах в три яруса и на передней в два верхних, косынки с заклёпками, опорные плиты), балка и две
  стойки с подшипниками над рамой, шкив Ø 1,0 (обод с ручьём, 6 спиц, ступица, ось на 6,5, верх 7,0); борт ствола 1,4 × 1,4
  высотой 0,65 с внутренней обшивкой листами (темнеет книзу), тёмное дно, лестница по левой стене; жёлоб 0,5 м на двух
  стойках на переднем борту; ящик 0,9 × 0,6 × 0,6 из досок с железными углами; будка 1,2 × 1,4 × 2,3 тёмного металла,
  открытая спереди, прорезь в крыше; лебёдка с осью спереди назад (барабан с витками, щёки, стойки, мотор с рёбрами);
  трос — общая касательная барабана и шкива (через прорезь, снаружи правой стороны башни), обхват шкива и отвес бадьи;
  воздуховод 0,3 × 0,3 с фланцами; руда в ящике (ore_fill).
- текстура новая 2048: светлая сталь, железо (цвет — по вентилятору Tripo), тёмный металл, обшивка ствола, доски, трос,
  витки, руда; бадья и вентилятор — перенос с Tripo.
Узлы: Body, sheave (ось шкива), winch (ось барабана), bucket (оси дужки), rope (верх отвеса; тянется по высоте),
chute (верх жёлоба), ore_fill (дно ящика; в покое скрывает игра). Точки: use, ready, ore_box, sheave, winch, bucket, bubble.
brun.sh finish.py mine_headframe_2 → brun.sh mine_headframe_2_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, take, cut, cap, node, empty, UVSource, check_open
from tools8a_kit import tex_image, tex_pixels, save_tex
from fix_kit import cbox, box, tube, arc_band

ID = 'mine_headframe_2'
TRIPO = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo')
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bmT = load(SRC, ID); mat = body.data.materials[0]
SRCPX = tex_pixels(tex_image(mat)).copy(); SH, SW = SRCPX.shape[:2]
rng = np.random.default_rng(11)

# ================================================================ атлас 2048 (строки сверху вниз)
AW = AH = 2048
A = np.zeros((AH, AW, 3), np.float32)
RECT = {'steel': (0, 0, 512, 512), 'iron': (512, 0, 1024, 512), 'dark': (1024, 0, 1536, 512), 'shaft': (1536, 0, 2048, 512),
        'wood': (0, 512, 512, 1024), 'cable': (512, 512, 768, 1024), 'coil': (768, 512, 1024, 1024), 'ore': (1024, 512, 1280, 768),
        'black': (1280, 512, 1344, 576), 'post': (1344, 512, 1600, 768),
        'bucket': (0, 1024, 1024, 2048), 'fan': (1024, 1024, 2048, 2048)}


def UV(name, s, t, pad=4):
    x0, y0, x1, y1 = RECT[name]; s = min(max(s, 0.0), 1.0); t = min(max(t, 0.0), 1.0)
    return ((x0 + pad + s * (x1 - x0 - 2 * pad)) / AW, 1 - (y0 + pad + t * (y1 - y0 - 2 * pad)) / AH)


def lowfreq(h, w, cell):
    cell = max(int(cell), 2)
    g = rng.normal(0, 1, (h // cell + 3, w // cell + 3))
    yi = np.arange(h) / cell; xi = np.arange(w) / cell
    y0 = yi.astype(int); x0 = xi.astype(int); fy = (yi - y0)[:, None]; fx = (xi - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a_ = g[y0][:, x0]; b_ = g[y0][:, x0 + 1]; c_ = g[y0 + 1][:, x0]; d_ = g[y0 + 1][:, x0 + 1]
    return (a_ * (1 - fx) + b_ * fx) * (1 - fy) + (c_ * (1 - fx) + d_ * fx) * fy


def paint(name, base, var=0.05, rim=0.12, rimw=0.08, spots=0.0):
    """ровный цвет с мягкой крупной неровностью; светлая кромка по краю прямоугольника — на гранях это фаска на свету"""
    x0, y0, x1, y1 = RECT[name]; h, w = y1 - y0, x1 - x0
    k = 1 + var * lowfreq(h, w, h / 3) + var * 0.35 * lowfreq(h, w, h / 12)
    if spots: k = k - np.clip(lowfreq(h, w, h / 4) - 0.9, 0, None) * spots
    yy, xx = np.mgrid[0:h, 0:w]; d = np.minimum.reduce([xx / w, 1 - xx / w, yy / h, 1 - yy / h])
    k = k * (1 + rim * np.clip(1 - d / rimw, 0, 1) ** 1.5)
    A[y0:y1, x0:x1] = np.clip(np.array(base)[None, None, :] * k[:, :, None], 0, 1)


# ================================================================ развёртки
def uvfill(bm, faces, name):
    """каждая грань — на весь прямоугольник (u — вдоль самого длинного ребра)"""
    ul = bm.loops.layers.uv.active
    for f in faces:
        f.normal_update(); n = f.normal
        e = max(f.edges, key=lambda e: e.calc_length()); d1 = (e.verts[1].co - e.verts[0].co).normalized(); d2 = n.cross(d1)
        P = [(l.vert.co.dot(d1), l.vert.co.dot(d2)) for l in f.loops]
        a0, a1 = min(p[0] for p in P), max(p[0] for p in P); b0, b1 = min(p[1] for p in P), max(p[1] for p in P)
        for l, (p, q) in zip(f.loops, P): l[ul].uv = UV(name, (p - a0) / max(a1 - a0, 1e-6), (q - b0) / max(b1 - b0, 1e-6))


def uvplain(bm, faces, name, c, scale):
    """проекция по главной оси нормали в середину прямоугольника (без светлой кромки) — для тел вращения"""
    ul = bm.loops.layers.uv.active; c = Vector(c)
    for f in faces:
        f.normal_update(); n = f.normal
        for l in f.loops:
            p = l.vert.co - c
            if abs(n.z) >= max(abs(n.x), abs(n.y)): s, t = p.x, p.y
            elif abs(n.x) >= abs(n.y): s, t = p.y, p.z
            else: s, t = p.x, p.z
            l[ul].uv = UV(name, 0.5 + 0.6 * s / scale, 0.5 - 0.6 * t / scale)


def uvtube(bm, side, caps, rings, L, name, wrap=1.0, around=1.0):
    """труба: s — вдоль пути, t — по окружности; крышки — в середину"""
    ul = bm.loops.layers.uv.active; n = len(rings[0]); idx = {v: (i, k) for i, r in enumerate(rings) for k, v in enumerate(r)}
    for f in side:
        ks = [idx[l.vert][1] for l in f.loops]
        for l in f.loops:
            i, k = idx[l.vert]
            if k == 0 and max(ks) == n - 1: k = n
            l[ul].uv = UV(name, (L[i] / max(L[-1], 1e-6)) * wrap, k / n * around)
    for f in caps:
        for l in f.loops: l[ul].uv = UV(name, 0.5, 0.5)


# ================================================================ детали
def obox(bm, c, X, Y, Z, size, ch=0.0):
    sx, sy, sz = size
    F = cbox(bm, (-sx / 2, -sy / 2, -sz / 2), (sx / 2, sy / 2, sz / 2), ch) if ch > 0 else box(bm, (-sx / 2, -sy / 2, -sz / 2), (sx / 2, sy / 2, sz / 2))
    X, Z = Vector(X).normalized(), Vector(Z).normalized(); Y = Z.cross(X).normalized()          # всегда правая тройка
    M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = Vector(c)
    for v in {v for f in F for v in f.verts}: v.co = M @ v.co
    return F


def beam(bm, p0, p1, w, h, hint, ch=0.0, ext=0.0):
    """брус от p0 до p1 (продлён на ext с обеих сторон): w — по hint, h — поперёк"""
    p0, p1 = Vector(p0), Vector(p1); Z = (p1 - p0).normalized(); X = Vector(hint); X = (X - Z * X.dot(Z)).normalized(); Y = Z.cross(X)
    return obox(bm, (p0 + p1) / 2, X, Y, Z, (w, h, (p1 - p0).length + 2 * ext), ch)


def abox(bm, lo, hi, ch=0.0):
    return cbox(bm, lo, hi, ch) if ch > 0 else box(bm, lo, hi)


def cylp(bm, c0, c1, r, sides, name, kind='plain', r1=None):
    s, cp, L, R = tube(bm, [Vector(c0), Vector(c1)], r, sides, True, (lambda i: r if i == 0 else (r1 or r)))
    if kind == 'fill': uvfill(bm, s + cp, name)
    else: uvplain(bm, s + cp, name, (Vector(c0) + Vector(c1)) / 2, max(r * 2.5, (Vector(c1) - Vector(c0)).length * 1.2))
    return s + cp


def rivet(bm, p, n, name, r=0.024, h=0.018):
    p, n = Vector(p), Vector(n).normalized()
    return cylp(bm, p - n * 0.004, p + n * h, r, 6, name, 'fill', r1=r * 0.8)


def newbm():
    b = bmesh.new(); b.loops.layers.uv.new('UVMap'); return b


def islands(bm):
    seen, out = set(), []
    for f in bm.faces:
        if f in seen: continue
        st, F = [f], []; seen.add(f)
        while st:
            x = st.pop(); F.append(x)
            for e in x.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        out.append(F)
    return out


def drop_specks(bm, n=40):
    for F in islands(bm):
        if len(F) < n: bmesh.ops.delete(bm, geom=F, context='FACES')


# ================================================================ перенос краски Tripo на новую развёртку
def retex(P, name):
    bmesh.ops.triangulate(P, faces=P.faces[:])
    me = bpy.data.meshes.new('tmp_' + name); P.to_mesh(me); P.free()
    o = bpy.data.objects.new('tmp_' + name, me); bpy.context.scene.collection.objects.link(o)
    old = me.uv_layers[0].name; me.uv_layers.new(name='new'); me.uv_layers.active = me.uv_layers['new']
    for x in bpy.context.scene.objects: x.select_set(x is o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.012); bpy.ops.object.mode_set(mode='OBJECT')
    Q = bmesh.new(); Q.from_mesh(me); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    lo_, ln = Q.loops.layers.uv[old], Q.loops.layers.uv['new']
    x0, y0, x1, y1 = RECT[name]; w, h = x1 - x0, y1 - y0
    R = np.zeros((h, w, 3), np.float32); M = np.zeros((h, w), bool)
    for f in Q.faces:
        N = np.array([[l[ln].uv.x * w, (1 - l[ln].uv.y) * h] for l in f.loops]); O = np.array([[l[lo_].uv.x, l[lo_].uv.y] for l in f.loops])
        Aa, Bb, Cc = N
        px0, px1 = int(max(min(N[:, 0]) - 1, 0)), int(min(max(N[:, 0]) + 2, w)); py0, py1 = int(max(min(N[:, 1]) - 1, 0)), int(min(max(N[:, 1]) + 2, h))
        if px1 <= px0 or py1 <= py0: continue
        d = (Bb[1] - Cc[1]) * (Aa[0] - Cc[0]) + (Cc[0] - Bb[0]) * (Aa[1] - Cc[1])
        if abs(d) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(px0, px1) + 0.5, np.arange(py0, py1) + 0.5)
        l1 = ((Bb[1] - Cc[1]) * (gx - Cc[0]) + (Cc[0] - Bb[0]) * (gy - Cc[1])) / d
        l2 = ((Cc[1] - Aa[1]) * (gx - Cc[0]) + (Aa[0] - Cc[0]) * (gy - Cc[1])) / d; l3 = 1 - l1 - l2
        ins = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        if not ins.any(): continue
        ou = l1 * O[0, 0] + l2 * O[1, 0] + l3 * O[2, 0]; ov = l1 * O[0, 1] + l2 * O[1, 1] + l3 * O[2, 1]
        sx = np.clip((ou * SW).astype(int), 0, SW - 1); sy = np.clip((ov * SH).astype(int), 0, SH - 1)
        col = SRCPX[sy, sx, :3]
        sub = R[py0:py1, px0:px1]; sub[ins] = col[ins]; M[py0:py1, px0:px1] |= ins
    for _ in range(12):                                  # кромка: растянуть краску за край островов
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            Ms = np.roll(M, (dy, dx), (0, 1)); Rs = np.roll(R, (dy, dx), (0, 1)); add = Ms & ~M
            R[add] = Rs[add]; M |= add
    A[y0:y1, x0:x1] = R
    for f in Q.faces:
        for l in f.loops:
            u, v = l[ln].uv; l[lo_].uv = ((x0 + u * w) / AW, 1 - (y0 + (1 - v) * h) / AH)
    Q.loops.layers.uv.remove(ln)
    return Q, R[M]


def part(sel):
    D = bmT.copy()
    return take(D, lambda c, f: sel(c))


# ================================================================ части Tripo (координаты после finish.py)
inb = lambda c, lo, hi: all(lo[i] <= c[i] <= hi[i] for i in range(3))
# бадья: корпус с ушками; дужку Tripo (с осколками цепи) срезаем над ушками и строим заново
ZC = 2.36
K = part(lambda c: inb(c, (-2.1, -1.5, 1.55), (-0.95, 1.5, ZC)))
drop_specks(K); cap(K, name='bucket')
# вентилятор: срез воздуховода по x 1,6
F = bmT.copy(); cut(F, (1.6, 0, 0), (1, 0, 0), lambda c: inb(c, (1.3, 1.6, 2.1), (2.0, 3.4, 3.95)))
F = take(F, lambda c, f: inb(c, (1.6, 1.6, 2.1), (2.95, 3.4, 3.95)))
drop_specks(F); cap(F, name='fan')
# доски ящика: краска с передней стенки ящика Tripo
B = part(lambda c: inb(c, (-2.1, -3.4, -0.01), (-0.1, -2.45, 0.9)))
uvsB = UVSource(B); ulB = uvsB.uv
x0, y0, x1, y1 = RECT['wood']; hh, ww = y1 - y0, x1 - x0
smp = []
for r in range(24):
    for cc in range(24):
        u, v = uvsB.at((-1.75 + cc / 23 * 1.3, -3.45, 0.80 - r / 23 * 0.68)); smp.append(SRCPX[min(int(v * SH), SH - 1), min(int(u * SW), SW - 1), :3])
WOOD = np.median(np.array(smp), axis=0); print('WOOD', WOOD.round(3))
# три доски: светлее к середине доски, тёмные щели, длинные волокна вдоль (u)
yy, xx = np.mgrid[0:hh, 0:ww] / np.array([hh, ww])[:, None, None]
ph = (yy * 3) % 1; bi = np.minimum((yy * 3).astype(int), 2)
k = 0.86 + 0.22 * np.sin(np.pi * ph) ** 0.5 + np.array([0.0, 0.05, -0.04])[bi]
gx = lowfreq(hh, 8, 6); grain = np.repeat(gx, ww // 8 + 1, 1)[:, :ww]
k = k * (1 + 0.07 * grain + 0.04 * lowfreq(hh, ww, 64))
k = np.where((ph < 0.035) | (ph > 0.965), 0.38, k)
A[y0:y1, x0:x1] = np.clip(WOOD[None, None, :] * k[:, :, None] * 1.05, 0, 1)
B.free(); bmT.free()

# бадья: ширина корпуса 0,6, дно на 0,95 (0,3 над бортом 0,65), центр над центром ствола (1,2; 2,0)
def bb(bm, sel=lambda p: True):
    P = [v.co for v in bm.verts if sel(v.co)]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
lo, hi = bb(K); Hk = hi.z - lo.z
blo, bhi = bb(K, lambda p: 1.70 < p.z < 2.0)
sK = 0.6 / max(bhi.x - blo.x, bhi.y - blo.y); cK = (blo + bhi) / 2
ear = max(K.verts, key=lambda v: v.co.x).co.copy()
print('BUCKET raw', [round(x, 3) for x in lo], [round(x, 3) for x in hi], 'body', round(bhi.x - blo.x, 3), round(bhi.y - blo.y, 3), 'ear z', round(ear.z, 3), 'scale', round(sK, 3))
for v in K.verts: v.co = Vector((1.2 + (v.co.x - cK.x) * sK, 2.0 + (v.co.y - cK.y) * sK, 0.95 + (v.co.z - lo.z) * sK))
BUCKET_PIV = Vector((1.2, 2.0, 0.95 + (ear.z - lo.z) * sK)); EAR_DX = (ear.x - cK.x) * sK - 0.01; BAIL_H = 0.36; BAIL_TOP = BUCKET_PIV.z + BAIL_H + 0.1
print('BUCKET pivot', [round(x, 3) for x in BUCKET_PIV], 'top', round(BAIL_TOP, 3))

# вентилятор: барабан Ø 0,7, ось 0,45, левый торец на x 2,75, ось y 3,55; ножки сжаты по высоте до 0,1
lo, hi = bb(F); dlo, dhi = bb(F, lambda p: p.z > 2.62)
D = dhi.z - dlo.z; sF = 0.7 / D; zc = (dlo.z + dhi.z) / 2; yc = (dlo.y + dhi.y) / 2
print('FAN raw', [round(x, 3) for x in lo], [round(x, 3) for x in hi], 'drum', round(D, 3), 'scale', round(sF, 3))
for v in F.verts:
    x = 2.75 + (v.co.x - lo.x) * sF; y = 3.52 + (v.co.y - yc) * sF
    if v.co.z >= dlo.z: z = 0.45 + (v.co.z - zc) * sF
    else: z = (v.co.z - lo.z) / (dlo.z - lo.z) * (0.45 - 0.35)
    v.co = Vector((x, y, z))
print('FAN box', [round(x, 3) for x in bb(F)[0]], [round(x, 3) for x in bb(F)[1]])

print('UV layers', [l.name for l in K.loops.layers.uv])
K, kcol = retex(K, 'bucket')
# новая дужка: полуовал от ушка до ушка и кольцо под трос
bp = [Vector((1.2 + EAR_DX * math.cos(t_), 2.0, BUCKET_PIV.z + BAIL_H * math.sin(t_))) for t_ in np.linspace(0, math.pi, 13)]
s_, cp_, L_, R_ = tube(K, bp, 0.022, 8, True); uvfill(K, s_ + cp_, 'iron')
rp = [Vector((1.2, 2.0 + 0.05 * math.sin(t_), BUCKET_PIV.z + BAIL_H + 0.05 - 0.05 * math.cos(t_))) for t_ in np.linspace(0, 2 * math.pi, 11)]
s_, cp_, L_, R_ = tube(K, rp, 0.014, 6, True); uvfill(K, s_ + cp_, 'iron'); F, fcol = retex(F, 'fan')
IRON = np.median(fcol, axis=0); IRON = (IRON * 0.45 + IRON.mean() * 0.55) * 1.2      # цвет вентилятора, приглушённый к серому
print('IRON from fan', IRON.round(3))

# ================================================================ краски
paint('steel', (0.74, 0.71, 0.66), var=0.05, rim=0.16)
paint('iron', tuple(IRON), var=0.06, rim=0.14, spots=0.10)
paint('dark', (0.37, 0.355, 0.345), var=0.06, rim=0.22, spots=0.08)
paint('post', (0.42, 0.37, 0.33), var=0.05, rim=0.18)
paint('black', (0.03, 0.03, 0.03), var=0.0, rim=0.0)
# обшивка ствола: листы со швами и заклёпками, темнее книзу (t: 0 — верх борта, 1 — дно)
x0, y0, x1, y1 = RECT['shaft']; hh, ww = y1 - y0, x1 - x0
yy, xx = np.mgrid[0:hh, 0:ww] / np.array([hh, ww])[:, None, None]
g = 0.36 - 0.31 * yy ** 0.8
k = 1 + 0.06 * lowfreq(hh, ww, 120)
seam = (np.abs((xx * 3) % 1 - 0.5) > 0.485) | (np.abs(yy - 0.5) < 0.012)
riv = ((np.abs((xx * 3 + 0.5) % 1 - 0.5) < 0.035) & (np.abs((yy * 6) % 1 - 0.5) < 0.06)) | ((np.abs((xx * 3) % 1 - 0.5) > 0.46) & (np.abs((yy * 6) % 1 - 0.5) < 0.05))
s = g * k; s = np.where(seam, s * 0.45, s); s = np.where(riv & ~seam, s * 1.5, s)
A[y0:y1, x0:x1] = np.clip(np.stack([s * 1.0, s * 0.95, s * 0.9], -1), 0, 1)
# трос: светлая сталь в косую свивку (s — вдоль, t — по кругу)
x0, y0, x1, y1 = RECT['cable']; hh, ww = y1 - y0, x1 - x0
yy, xx = np.mgrid[0:hh, 0:ww] / np.array([hh, ww])[:, None, None]
st = 0.5 + 0.5 * np.cos(2 * np.pi * (xx * 40 + yy * 3))
c = 0.40 + 0.22 * st
A[y0:y1, x0:x1] = np.stack([c * 1.0, c * 0.96, c * 0.9], -1)
# витки на барабане: кольца поперёк оси (s — вдоль оси барабана)
x0, y0, x1, y1 = RECT['coil']; hh, ww = y1 - y0, x1 - x0
yy, xx = np.mgrid[0:hh, 0:ww] / np.array([hh, ww])[:, None, None]
ph = (xx * 11 + yy * 0.5) % 1
c = 0.30 + 0.34 * np.sin(np.pi * ph) ** 0.7
A[y0:y1, x0:x1] = np.stack([c * 1.0, c * 0.96, c * 0.9], -1)
# руда: тёмный камень, светлые грани, рыжие и серебристые вкрапления
x0, y0, x1, y1 = RECT['ore']; hh, ww = y1 - y0, x1 - x0
k = 1 + 0.18 * lowfreq(hh, ww, 24) + 0.08 * lowfreq(hh, ww, 6)
base = np.array((0.33, 0.30, 0.28))[None, None, :] * k[:, :, None]
sp = lowfreq(hh, ww, 5); base[sp > 1.5] = (0.62, 0.38, 0.22); base[sp < -1.7] = (0.70, 0.70, 0.72)
A[y0:y1, x0:x1] = np.clip(base, 0, 1)

# ================================================================ геометрия (раскладка: x от левого края, y за передним краем)
Bd = newbm()       # всё неподвижное
T = 5.8
LEGS = [(0.0, 0.8, 1, 1), (2.4, 0.8, -1, 1), (2.4, 3.2, -1, -1), (0.0, 3.2, 1, -1)]   # FL FR BR BL: наружный угол и куда внутрь
LW = 0.22


def legc(i, z):
    xo, yo, sx, sy = LEGS[i]; d = LW / 2 + 0.3 * z / T
    return Vector((xo + sx * d, yo + sy * d, z))


SIDES = {'front': (0, 1, Vector((0, -1, 0))), 'right': (1, 2, Vector((1, 0, 0))), 'back': (2, 3, Vector((0, 1, 0))), 'left': (3, 0, Vector((-1, 0, 0)))}


def side_n(sd):
    i, j, nh = SIDES[sd]; t = legc(j, 0) - legc(i, 0); d = legc(i, 1) - legc(i, 0)
    n = t.cross(d).normalized()
    return n if n.dot(nh) > 0 else -n


STEEL = []
for i in range(4):
    STEEL += beam(Bd, legc(i, 0.012), legc(i, T), LW, LW, (1, 0, 0), ch=0.022)
    c0 = legc(i, 0); STEEL += abox(Bd, (c0.x - 0.13, c0.y - 0.13, 0), (c0.x + 0.13, c0.y + 0.13, 0.045), 0.012)
    for dx in (-0.09, 0.09):
        for dy in (-0.09, 0.09): STEEL += rivet(Bd, (c0.x + dx, c0.y + dy, 0.045), (0, 0, 1), 'steel', r=0.022)
RINGS = (1.9, 3.85, T - 0.08)
for sd, (i, j, nh) in SIDES.items():
    n = side_n(sd)
    for z in RINGS:
        STEEL += beam(Bd, legc(i, z), legc(j, z), 0.17, 0.19, n, ch=0.02, ext=0.09)
    lv = [(0.12, 1.9 - 0.1), (1.9 + 0.1, 3.85 - 0.1), (3.85 + 0.1, T - 0.17)]
    for k_, (z0, z1) in enumerate(lv):
        if sd == 'front' and k_ == 0: continue                      # нижняя передняя панель открыта
        STEEL += beam(Bd, legc(i, z0) + n * 0.055, legc(j, z1) + n * 0.07, 0.045, 0.13, n, ch=0.01)
        STEEL += beam(Bd, legc(j, z0) + n * 0.015, legc(i, z1) + n * 0.02, 0.045, 0.13, n, ch=0.01)
    # косынки с заклёпками на узлах поясов
    for leg, oth in ((i, j), (j, i)):
        for z in RINGS:
            p = legc(leg, z); u = (legc(oth, z) - p); u.z = 0; u.normalize(); up = (legc(leg, z + 1) - p).normalized()
            up = (up - n * up.dot(n)).normalized(); c = p + n * (LW / 2 + 0.012) + u * 0.04
            STEEL += obox(Bd, c, u, up, n, (0.36, 0.36, 0.024), 0.006)
            for su, sv in ((-1, -1), (1, 1)):
                STEEL += rivet(Bd, c + u * su * 0.11 + up * sv * 0.11 + n * 0.011, n, 'steel')
# балка под шкив, стойки, подшипники
STEEL += abox(Bd, (1.61, 1.12, T), (1.79, 2.88, T + 0.14), 0.015)
for y0_, y1_ in ((1.77, 1.87), (2.13, 2.23)):
    STEEL += abox(Bd, (1.62, y0_, T + 0.14), (1.78, y1_, 6.42), 0.012)
    STEEL += abox(Bd, (1.57, y0_ - 0.01, 6.40), (1.83, y1_ + 0.01, 6.62), 0.015)
    yo = y0_ - 0.012 if y0_ < 2 else y1_ + 0.012; nn = (0, -1, 0) if y0_ < 2 else (0, 1, 0)
    for xr in (1.62, 1.78):
        STEEL += rivet(Bd, (xr, yo, 6.51), nn, 'steel', r=0.02, h=0.015)
uvfill(Bd, STEEL, 'steel')

# ---------------------------------------------------------------- шкив (узел sheave): ручей r 0,44, верх 7,0
Sv = newbm(); PC = Vector((1.7, 2.0, 6.5))
fs = arc_band(Sv, PC, 0.37, 0.44, 1.94, 2.06, 0, 2 * math.pi, 28)
fs += arc_band(Sv, PC, 0.44, 0.50, 1.925, 1.95, 0, 2 * math.pi, 28) + arc_band(Sv, PC, 0.44, 0.50, 2.05, 2.075, 0, 2 * math.pi, 28)
uvplain(Sv, fs, 'steel', PC, 1.2)
cylp(Sv, (1.7, 1.90, 6.5), (1.7, 2.10, 6.5), 0.11, 12, 'steel')
cylp(Sv, (1.7, 1.73, 6.5), (1.7, 2.27, 6.5), 0.045, 8, 'steel')
for k_ in range(6):
    an = math.radians(30 + 60 * k_); d = Vector((math.cos(an), 0, math.sin(an)))
    uvfill(Sv, beam(Sv, PC + d * 0.09, PC + d * 0.39, 0.05, 0.075, (0, 1, 0), ch=0.01), 'steel')

# ---------------------------------------------------------------- борт ствола 1,4 × 1,4, высота 0,65; обшивка; дно; лестница
SX0, SX1, SY0, SY1, WT, ZR = 0.5, 1.9, 1.3, 2.7, 0.12, 0.6
walls = [((SX0, SY0, 0), (SX1, SY0 + WT, ZR)), ((SX0, SY1 - WT, 0), (SX1, SY1, ZR)),
         ((SX0, SY0 + WT, 0), (SX0 + WT, SY1 - WT, ZR)), ((SX1 - WT, SY0 + WT, 0), (SX1, SY1 - WT, ZR))]
SC = Vector(((SX0 + SX1) / 2, (SY0 + SY1) / 2, 0))
ulB = Bd.loops.layers.uv.active
for lo_, hi_ in walls:
    fw = box(Bd, lo_, hi_); inner, outer = [], []
    for f in fw:
        f.normal_update(); cc = f.calc_center_median(); tocen = (SC - cc); tocen.z = 0
        (inner if f.normal.dot(tocen) > 0.5 * tocen.length and abs(f.normal.z) < 0.5 else outer).append(f)
    for f in inner:
        for l in f.loops:
            p = l.vert.co; h_ = (p.x - SX0) if abs(f.normal.y) > 0.5 else (p.y - SY0)
            l[ulB].uv = UV('shaft', h_ / 1.4, 1 - p.z / ZR)
    uvfill(Bd, outer, 'iron')
IR = []
for lo_, hi_ in (((SX0 - 0.03, SY0 - 0.03), (SX1 + 0.03, SY0 + WT + 0.04)), ((SX0 - 0.03, SY1 - WT - 0.04), (SX1 + 0.03, SY1 + 0.03)),
                 ((SX0 - 0.03, SY0 + WT + 0.04), (SX0 + WT + 0.04, SY1 - WT - 0.04)), ((SX1 - WT - 0.04, SY0 + WT + 0.04), (SX1 + 0.03, SY1 - WT - 0.04))):
    IR += abox(Bd, (lo_[0], lo_[1], ZR), (hi_[0], hi_[1], ZR + 0.05), 0.012)
for t_ in (0.25, 0.5, 0.75):
    IR += rivet(Bd, (SX0 + 1.4 * t_, SY0, 0.32), (0, -1, 0), 'iron'); IR += rivet(Bd, (SX0 + 1.4 * t_, SY1, 0.32), (0, 1, 0), 'iron')
    IR += rivet(Bd, (SX0, SY0 + 1.4 * t_, 0.32), (-1, 0, 0), 'iron'); IR += rivet(Bd, (SX1, SY0 + 1.4 * t_, 0.32), (1, 0, 0), 'iron')
uvfill(Bd, IR, 'iron')
ZRT = ZR + 0.05
uvfill(Bd, box(Bd, (SX0 + WT, SY0 + WT, 0), (SX1 - WT, SY1 - WT, 0.012)), 'black')
LAD = []
for yr in (1.80, 2.16):
    LAD += abox(Bd, (SX0 + WT + 0.01, yr, 0.012), (SX0 + WT + 0.06, yr + 0.04, ZRT + 0.32), 0.008)
for zr in (0.14, 0.36, 0.58, 0.80):
    LAD += cylp(Bd, (SX0 + WT + 0.035, 1.80, zr), (SX0 + WT + 0.035, 2.20, zr), 0.017, 6, 'iron', 'fill')
uvfill(Bd, LAD, 'iron')

# ---------------------------------------------------------------- жёлоб (узел chute) и его стойки на переднем борту
Cv = newbm()
JT, JB = Vector((1.2, 1.66, 1.5)), Vector((1.2, 0.72, 0.63))
dj = (JB - JT).normalized(); nj = Vector((1, 0, 0)).cross(dj).normalized()
if nj.z < 0: nj = -nj
p0, p1 = JT - dj * 0.0, JB + dj * 0.09
CH = beam(Cv, p0 - nj * 0.015, p1 - nj * 0.015, 0.50, 0.03, (1, 0, 0), ch=0.006)
for xs_ in (0.965, 1.435):
    CH += beam(Cv, Vector((xs_, p0.y, p0.z)) + nj * 0.06, Vector((xs_, p1.y, p1.z)) + nj * 0.06, 0.03, 0.15, (1, 0, 0), ch=0.006)
CH += obox(Cv, JT + nj * 0.06 - dj * 0.015, Vector((1, 0, 0)), nj, -dj, (0.50, 0.15, 0.03), 0.006)
uvfill(Cv, CH, 'steel')
zj = lambda y: JB.z + (y - JB.y) * (JT.z - JB.z) / (JT.y - JB.y)
YP = SY0 + 0.06; zt = zj(YP) - 0.03 - 0.035
PO = []
for xp in (1.03, 1.37):
    PO += cylp(Bd, (xp, YP, ZRT), (xp, YP, zt), 0.032, 8, 'iron', 'fill')
    PO += abox(Bd, (xp - 0.06, YP - 0.06, ZRT), (xp + 0.06, YP + 0.06, ZRT + 0.025), 0.006)
PO += abox(Bd, (0.98, YP - 0.035, zt), (1.42, YP + 0.035, zt + 0.035), 0.006)
uvfill(Bd, PO, 'iron')

# ---------------------------------------------------------------- ящик для руды 0,9 × 0,6 × 0,6, доски и железные углы
BX0, BX1, BY0, BY1, BZ = 0.75, 1.65, 0.15, 0.75, 0.6
WD = []
for lo_, hi_ in (((BX0, BY0, 0.02), (BX1, BY0 + 0.05, BZ)), ((BX0, BY1 - 0.05, 0.02), (BX1, BY1, BZ)),
                 ((BX0, BY0 + 0.05, 0.02), (BX0 + 0.05, BY1 - 0.05, BZ)), ((BX1 - 0.05, BY0 + 0.05, 0.02), (BX1, BY1 - 0.05, BZ)),
                 ((BX0 + 0.05, BY0 + 0.05, 0.02), (BX1 - 0.05, BY1 - 0.05, 0.07))):
    WD += abox(Bd, lo_, hi_, 0.008)
uvfill(Bd, WD, 'wood')
CO = []
for xc in (BX0, BX1):
    for yc_ in (BY0, BY1):
        CO += abox(Bd, (xc - 0.035, yc_ - 0.035, 0), (xc + 0.035, yc_ + 0.035, BZ + 0.02), 0.008)
        for zr in (0.15, 0.45):
            CO += rivet(Bd, (xc - 0.015 * (1 if xc > 1 else -1), yc_ - 0.036 * (1 if yc_ < 0.5 else -1), zr), (0, -1 if yc_ < 0.5 else 1, 0), 'post', r=0.016, h=0.01)
uvfill(Bd, CO, 'post')

# ---------------------------------------------------------------- руда (узел ore_fill)
Ov = newbm()
r_ = bmesh.ops.create_cube(Ov, size=1); vv = r_['verts']
bmesh.ops.subdivide_edges(Ov, edges=Ov.edges[:], cuts=3, use_grid_fill=True)
bmesh.ops.scale(Ov, vec=(BX1 - BX0 - 0.12, BY1 - BY0 - 0.12, 0.3), verts=Ov.verts); bmesh.ops.translate(Ov, vec=((BX0 + BX1) / 2, (BY0 + BY1) / 2, 0.22), verts=Ov.verts)
for v in Ov.verts:
    if v.co.z > 0.3:
        dx = (v.co.x - 1.2) / 0.39; dy = (v.co.y - 0.45) / 0.24
        v.co.z = 0.44 + 0.13 * max(0, 1 - dx * dx) * max(0, 1 - dy * dy) + rng.uniform(-0.025, 0.025)
for k_ in range(7):
    c = Vector((rng.uniform(0.9, 1.5), rng.uniform(0.3, 0.6), 0)); c.z = 0.50 + 0.10 * max(0, 1 - ((c.x - 1.2) / 0.39) ** 2)
    rr = rng.uniform(0.05, 0.08); r2 = bmesh.ops.create_icosphere(Ov, subdivisions=1, radius=rr)
    for v in r2['verts']: v.co = c + Vector((v.co.x * rng.uniform(0.8, 1.2), v.co.y * rng.uniform(0.8, 1.2), v.co.z * 0.7))
uvplain(Ov, Ov.faces[:], 'ore', (1.2, 0.45, 0.4), 0.9)

# ---------------------------------------------------------------- будка 1,2 × 1,4, крыша 2,3, перед открыт
QX0, QX1, QY0, QY1, QZ = 2.7, 3.9, 1.4, 2.8, 2.3
DK = []
for xc in ((QX0, QX0 + 0.1), (QX1 - 0.1, QX1)):
    for yc_ in ((QY0, QY0 + 0.1), (QY1 - 0.1, QY1)):
        DK += abox(Bd, (xc[0], yc_[0], 0), (xc[1], yc_[1], QZ - 0.08), 0.012)
DK += abox(Bd, (QX0 + 0.01, QY0 + 0.1, 0.0), (QX0 + 0.05, QY1 - 0.1, QZ - 0.08), 0.0)
DK += abox(Bd, (QX1 - 0.05, QY0 + 0.1, 0.0), (QX1 - 0.01, QY1 - 0.1, QZ - 0.08), 0.0)
DK += abox(Bd, (QX0 + 0.1, QY1 - 0.05, 0.0), (QX1 - 0.1, QY1 - 0.01, QZ - 0.08), 0.0)
DK += abox(Bd, (QX0, QY0, 0), (QX1, QY1, 0.05), 0.01)
DK += abox(Bd, (QX0 + 0.1, QY0, QZ - 0.22), (QX1 - 0.1, QY0 + 0.1, QZ - 0.08), 0.012)
DK += abox(Bd, (QX0 + 0.1, QY0, 0.05), (QX1 - 0.1, QY0 + 0.1, 0.12), 0.012)
for xo, nx_ in ((QX0, -1), (QX1, 1)):                                     # пояса на боковых стенках
    DK += abox(Bd, (xo - 0.03 if nx_ < 0 else xo - 0.005, QY0 + 0.1, 1.05), (xo + 0.005 if nx_ < 0 else xo + 0.03, QY1 - 0.1, 1.15), 0.008)
    for yr in (QY0 + 0.05, QY1 - 0.05):
        for zr in (0.15, 1.1, 2.05): DK += rivet(Bd, (xo, yr, zr), (nx_, 0, 0), 'dark', r=0.022)
for xr in (QX0 + 0.05, QX1 - 0.05):
    for zr in (0.15, 1.1, 2.05): DK += rivet(Bd, (xr, QY0, zr), (0, -1, 0), 'dark', r=0.022)

# ---------------------------------------------------------------- лебёдка: ось барабана спереди назад
WX, WZ, RD = 3.3, 0.45, 0.2
Wv = newbm()
s_, cp_, L_, R_ = tube(Wv, [Vector((WX, 1.55, WZ)), Vector((WX, 2.05, WZ))], RD + 0.025, 20, True)
uvtube(Wv, s_, cp_, R_, L_, 'coil', 1.0, 1.0)
for y0_, y1_ in ((1.51, 1.55), (2.05, 2.09)):
    cylp(Wv, (WX, y0_, WZ), (WX, y1_, WZ), 0.29, 20, 'iron')
cylp(Wv, (WX, 1.42, WZ), (WX, 2.18, WZ), 0.045, 8, 'iron')
WI = []
for y0_, y1_ in ((1.44, 1.49), (2.11, 2.16)):
    WI += abox(Bd, (WX - 0.13, y0_, 0.09), (WX + 0.13, y1_, WZ - 0.06), 0.01)
    WI += abox(Bd, (WX - 0.09, y0_ - 0.005, WZ - 0.07), (WX + 0.09, y1_ + 0.005, WZ + 0.08), 0.012)
WI += abox(Bd, (WX - 0.3, 1.42, 0.05), (WX + 0.3, 2.68, 0.09), 0.01)
WI += abox(Bd, (WX - 0.16, 2.24, 0.09), (WX + 0.16, 2.6, 0.28), 0.012)
uvfill(Bd, WI, 'iron')
cylp(Bd, (WX, 2.16, WZ), (WX, 2.22, WZ), 0.08, 10, 'iron')
cylp(Bd, (WX, 2.22, WZ), (WX, 2.60, WZ), 0.17, 16, 'iron')
cylp(Bd, (WX, 2.60, WZ), (WX, 2.67, WZ), 0.13, 12, 'iron', r1=0.10)
FN = []
for k_ in range(10):
    an = math.radians(18 + 36 * k_)
    if 60 < math.degrees(an) < 120: continue
    d = Vector((math.cos(an), 0, math.sin(an)))
    FN += obox(Bd, Vector((WX, 2.41, WZ)) + d * 0.185, d, Vector((0, 1, 0)).cross(d), Vector((0, 1, 0)), (0.04, 0.018, 0.34))
FN += abox(Bd, (WX - 0.08, 2.30, WZ + 0.15), (WX + 0.08, 2.48, WZ + 0.27), 0.012)
uvfill(Bd, FN, 'iron')

# ---------------------------------------------------------------- трос: общая касательная барабана и шкива справа
RP = 0.44 + 0.025; RW = RD + 0.025; cP = Vector((1.7, 6.5)); cD = Vector((WX, WZ))
cvec = cD - cP; phi = math.atan2(cvec.y, cvec.x); th = phi + math.acos((RP - RW) / cvec.length)
nT = Vector((math.cos(th), math.sin(th)))
tP, tD = cP + nT * RP, cD + nT * RW
slot_x = tD.x + (QZ - tD.y) * (tP.x - tD.x) / (tP.y - tD.y)
print('CABLE tangent pulley', [round(x, 3) for x in tP], 'drum', [round(x, 3) for x in tD], 'slot x', round(slot_x, 3))
# зазор троса до правой стороны башни (наружная грань ноги: x = 2.4 - 0.3 z / T)
gap = min((tD.x + (z - tD.y) * (tP.x - tD.x) / (tP.y - tD.y)) - (2.4 - 0.3 * z / T) for z in np.linspace(QZ, T, 40))
print('CABLE min gap to tower right side', round(gap, 3))
YD, YPL = 1.80, 2.0
path = [Vector((tD.x, YD, tD.y)), Vector((tP.x, YPL, tP.y))]
for k_ in range(1, 15):
    an = th + (math.pi - th) * k_ / 14; path.append(Vector((cP.x + RP * math.cos(an), YPL, cP.y + RP * math.sin(an))))
s_, cp_, L_, R_ = tube(Bd, path, 0.025, 6, True)
uvtube(Bd, s_, cp_, R_, L_, 'cable', 1.0, 1.0)
# крыша с прорезью над тросом
HX0, HX1, HY0, HY1 = slot_x - 0.08, slot_x + 0.08, 1.66, 1.96
RZ0, RZ1 = QZ - 0.08, QZ
for lo_, hi_ in (((QX0 - 0.04, QY0 - 0.04), (HX0, QY1 + 0.04)), ((HX1, QY0 - 0.04), (QX1 + 0.04, QY1 + 0.04)),
                 ((HX0, QY0 - 0.04), (HX1, HY0)), ((HX0, HY1), (HX1, QY1 + 0.04))):
    DK += abox(Bd, (lo_[0], lo_[1], RZ0), (hi_[0], hi_[1], RZ1), 0.0)
for lo_, hi_ in (((HX0 - 0.04, HY0 - 0.04), (HX1 + 0.04, HY0)), ((HX0 - 0.04, HY1), (HX1 + 0.04, HY1 + 0.04)),
                 ((HX0 - 0.04, HY0), (HX0, HY1)), ((HX1, HY0), (HX1 + 0.04, HY1))):
    DK += abox(Bd, (lo_[0], lo_[1], RZ1), (hi_[0], hi_[1], RZ1 + 0.04), 0.006)
for xr in (QX0 + 0.02, QX1 - 0.02):
    for yr in (QY0 + 0.02, QY1 - 0.02): DK += rivet(Bd, (xr, yr, RZ1), (0, 0, 1), 'dark', r=0.024)
uvfill(Bd, DK, 'dark')

# ---------------------------------------------------------------- отвес (узел rope) от левого края шкива до кольца дужки
Rv = newbm(); XR = cP.x - RP
s_, cp_, L_, R_ = tube(Rv, [Vector((XR, YPL, 6.5)), Vector((XR, YPL, BAIL_TOP - 0.03))], 0.025, 6, True)
uvtube(Rv, s_, cp_, R_, L_, 'cable', 1.0, 1.0)
cylp(Rv, (XR, YPL, BAIL_TOP - 0.06), (XR, YPL, BAIL_TOP + 0.10), 0.04, 8, 'iron', 'fill')

# ---------------------------------------------------------------- воздуховод 0,3 × 0,3, ось на 0,4
DY0, DY1, DZ0, DZ1 = 3.38, 3.68, 0.25, 0.55
DU = abox(Bd, (1.05, DY0, DZ0), (2.80, DY1, DZ1), 0.02)
DU += abox(Bd, (1.05, SY1 - 0.04, DZ0), (1.35, DY1, DZ1), 0.02)
for xf in (1.75, 2.55):
    DU += abox(Bd, (xf, DY0 - 0.025, DZ0 - 0.025), (xf + 0.05, DY1 + 0.025, DZ1 + 0.025), 0.008)
for yf in (SY1 + 0.03, 3.05):
    DU += abox(Bd, (1.025, yf, DZ0 - 0.025), (1.375, yf + 0.05, DZ1 + 0.025), 0.008)
uvfill(Bd, DU, 'iron')

# ================================================================ сборка, перенос начала в центр площадки
for b in (Bd, Sv, Cv, Ov, Wv, Rv, K, F):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
Bd2 = Bd; me = bpy.data.meshes.new('fanj'); F.to_mesh(me); Bd2.from_mesh(me); bpy.data.meshes.remove(me)
for nm, b in (('Body', Bd2), ('sheave', Sv), ('chute', Cv), ('ore_fill', Ov), ('winch', Wv), ('rope', Rv), ('bucket', K)):
    check_open(nm, b)
O = Vector((2.0, 2.0, 0.0))
for o in list(bpy.data.objects):
    if o is not root: bpy.data.objects.remove(o)
root.location = (0, 0, 0)
P = {'Body': (Bd2, O), 'sheave': (Sv, PC), 'chute': (Cv, JT), 'ore_fill': (Ov, Vector(((BX0 + BX1) / 2, (BY0 + BY1) / 2, 0.07))),
     'winch': (Wv, Vector((WX, 1.8, WZ))), 'rope': (Rv, Vector((XR, YPL, 6.5))), 'bucket': (K, BUCKET_PIV)}
for nm, (b, piv) in P.items():
    bmesh.ops.translate(b, vec=-O, verts=b.verts); node(b, nm, [mat], root, piv - O)
PTS = {'use': (WX, QY0 - 0.6, 0), 'ready': (1.2, 0.45, 1.2), 'ore_box': (1.2, 0.45, 0.35), 'sheave': tuple(PC),
       'winch': (WX, 1.8, WZ), 'bucket': tuple(BUCKET_PIV), 'bubble': (1.7, 2.0, 7.6)}
for nm, p in PTS.items():
    if nm not in P: empty(nm, root, Vector(p) - O)          # sheave, winch, bucket — сами узлы с началом в этой точке
tex = np.ones((AH, AW, 4), np.float32); tex[:, :, :3] = A[::-1]
save_tex(mat, tex, f'{TRIPO}/{ID}/{ID}_tex.jpg')
for m in bpy.data.materials: m.use_backface_culling = False
bpy.context.view_layer.update()
trc = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
print('TRIS', {o.name: trc(o) for o in ms}, sum(trc(o) for o in ms))
P_ = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(min(p[i] for p in P_), 3) for i in range(3)], [round(max(p[i] for p in P_), 3) for i in range(3)])
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')
print('EXPORTED', OUT)

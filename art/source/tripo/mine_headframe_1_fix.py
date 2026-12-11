"""Копёр шахты, уровень 1 (mine_headframe_1): площадка 4 × 4 м, вершины А-рам 4,6 м, верх шкива 5,0 м.

Что было (2026-12-11, Tripo по старой картинке, после finish.py rot −90, ширина 4,0): 4,0 × 3,6 × 4,25; А-рамы кривые
(ноги не в плоскостях, вершины смещены влево на 0,3–0,5 м и сведены к середине глубины), шкив Ø 1,45 на 3,5 м; ворот
осью слева направо, рукоять торчит за край; канат в 0,3 м от правого бокового бревна (касается); ствол 1,5 × 1,5 у
переднего края, без обшивки, лестницы и дна; нет мотора, ремня, ящика для руды и жёлоба; бадья — дужкой спереди назад.
ТЗ (fix_ru): раскладка из записи; мотор с ремнём к заднему торцу барабана (рукоять — запасная), ящик для руды под
бадьёй позади передней А-рамы, дощатый жёлоб от переднего бревна обода в ящик, обшивка ствола срубом и стальная
лестница на задней стене, канат ≥ 0,3 м от ног и боковых брёвен, бадья отдельной частью с осью дужки слева направо.

Что сделано (x — слева направо, y — спереди назад, начало — центр площадки):
- от Tripo только бадья: корпус с ушками (срезаны дно-обрывок под ней и старая дужка с канатом), повёрнут на 90°
  (ушки — слева и справа), ширина 0,5; краска перенесена с текстуры Tripo в новый атлас;
- построено заново: две А-рамы из брусьев 0,24 (ноги от краёв площадки к вершине 4,6, перекладина на 2,3 снаружи
  рамы, железная накладка с болтами на вершине), по боковому бревну спереди назад на 2,3 с каждой стороны; ось шкива
  через накладки; шкив Ø 1,0 (обод с ручьём, 6 спиц, ступица), верх 5,0; ствол: обод 1,2 × 1,2 из брёвен в два венца
  (сруб), внутри обшивка брёвнами темнее книзу, тёмное дно, стальная лестница на задней стене; ворот: барабан Ø 0,3 ×
  1,0 осью спереди назад (центр x 0,67, z 0,9), витки каната посередине, железные обручи, две стойки с подшипниками,
  запасная рукоять на переднем торце, шкив ремня на заднем; белый эмалированный мотор Ø 0,3 на низком железном
  кронштейне (x 1,05–1,40, ось 0,5), тёмный ремень в плоскости заднего торца барабана; ящик для руды 0,9 × 0,7 × 0,45
  из досок с железными углами; жёлоб 0,45 из досок от переднего бревна обода (1,2 м) в ящик (0,55 м) на двух стойках;
  канат от левого бока барабана вверх к правому краю шкива, через шкив и вниз к кольцу дужки; руда в ящике (ore_fill).
- текстура новая 2048: дерево, канат и витки — полосы с картинки concept.png (выпрямлены поворотом), железо — среднее цвета шкива
  с картинки и цвета железа из записи (#685850), белая эмаль, ремень, руда, обшивка ствола (дерево с картинки, темнее книзу), бадья — перенос с Tripo.
Узлы: Body, sheave (ось шкива), winch (ось барабана), motor, belt, bucket (ось дужки), rope (верх отвеса; тянется по
высоте), ore_fill (дно ящика; в покое скрыт). Точки: use, ready, ore_box, bubble.
brun.sh finish.py mine_headframe_1 → brun.sh mine_headframe_1_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, take, cut, cap, node, empty, check_open
from tools8a_kit import tex_image, tex_pixels, save_tex
from fix_kit import cbox, box, tube, arc_band

ID = 'mine_headframe_1'
TRIPO = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo')
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bmT = load(SRC, ID); mat = body.data.materials[0]
SRCPX = tex_pixels(tex_image(mat)).copy(); SH, SW = SRCPX.shape[:2]
rng = np.random.default_rng(7)

# ================================================================ атлас 2048 (прямоугольники: x0, y0, x1, y1 от левого верхнего угла)
AW = AH = 2048
A = np.zeros((AH, AW, 3), np.float32)
RECT = {'wood': (0, 0, 2048, 256), 'shaft': (0, 256, 1024, 512), 'rope': (1024, 256, 2048, 384), 'end': (1024, 384, 1280, 640),
        'coil': (1280, 384, 1792, 640), 'iron': (0, 512, 512, 1024), 'white': (512, 512, 1024, 1024), 'black': (1792, 384, 1920, 512),
        'belt': (1792, 512, 2048, 640), 'ore': (1024, 640, 1536, 1152), 'bucket': (0, 1024, 1024, 2048)}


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


def paint(name, base, var=0.05, rim=0.12, rimw=0.08, spots=0.0, spot_col=None):
    """ровный цвет с мягкой крупной неровностью; светлая кромка по краю прямоугольника — на гранях это фаска на свету"""
    x0, y0, x1, y1 = RECT[name]; h, w = y1 - y0, x1 - x0
    k = 1 + var * lowfreq(h, w, h / 3) + var * 0.35 * lowfreq(h, w, h / 12)
    yy, xx = np.mgrid[0:h, 0:w]; d = np.minimum.reduce([xx / w, 1 - xx / w, yy / h, 1 - yy / h])
    k = k * (1 + rim * np.clip(1 - d / rimw, 0, 1) ** 1.5)
    out = np.array(base)[None, None, :] * k[:, :, None]
    if spots:                                        # крупные мягкие пятна ржавчины
        m = np.clip(lowfreq(h, w, h / 4) - 0.8, 0, 1)[:, :, None] * spots
        out = out * (1 - m) + np.array(spot_col)[None, None, :] * m
    A[y0:y1, x0:x1] = np.clip(out, 0, 1)


# ---------------------------------------------------------------- полосы с картинки
ci = bpy.data.images.load(f'{TRIPO}/{ID}/concept.png'); CW, CH = ci.size
CPX = tex_pixels(ci)[::-1, :, :3].copy(); KS = CW / 900.0       # сверху вниз; координаты ниже — в кадре 900 px


def strip(c, ang, across, along, w, h):
    """полоса картинки вдоль направления под углом ang (градусы от вертикали, вниз-вправо +) → (h, w, 3):
    s (по ширине выхода) — вдоль полосы, t (по высоте) — поперёк. across/along — отрезки в px кадра 900 от центра c"""
    th = math.radians(ang); d = np.array((math.sin(th), math.cos(th))); p = np.array((math.cos(th), -math.sin(th)))
    s = np.linspace(along[0], along[1], w)[None, :]; t = np.linspace(across[0], across[1], h)[:, None]
    X = (c[0] + s * d[0] + t * p[0]) * KS; Y = (c[1] + s * d[1] + t * p[1]) * KS
    x0 = np.clip(np.floor(X).astype(int), 0, CW - 2); y0 = np.clip(np.floor(Y).astype(int), 0, CH - 2); fx = (X - x0)[..., None]; fy = (Y - y0)[..., None]
    return (CPX[y0, x0] * (1 - fx) * (1 - fy) + CPX[y0, x0 + 1] * fx * (1 - fy) + CPX[y0 + 1, x0] * (1 - fx) * fy + CPX[y0 + 1, x0 + 1] * fx * fy)


def put(name, img):
    x0, y0, x1, y1 = RECT[name]; A[y0:y1, x0:x1] = np.clip(img, 0, 1)


# дерево: правая нога правой А-рамы над перекладиной (лицевая грань с фасками, волокна вдоль)
WOODS = strip((690, 420), 19, (-27, 7), (-210, -50), 2048, 256)
put('wood', WOODS)
WOOD = np.median(WOODS.reshape(-1, 3), axis=0); print('WOOD', WOOD.round(3))
# обшивка ствола: то же дерево поперёк брёвен-венцов, темнее книзу (t: 0 — верх обода, 1 — дно)
x0, y0, x1, y1 = RECT['shaft']; hh, ww = y1 - y0, x1 - x0
sh_ = strip((690, 420), 19, (-27, 7), (-210, -50), ww, -(-hh // 3))
sh_ = np.concatenate([sh_, sh_[::-1], sh_], 0)[:hh]
yy = np.linspace(0, 1, hh)[:, None, None]; ph = (yy[:, :, 0] * 3) % 1
k = (0.62 - 0.55 * yy[:, :, 0] ** 0.7) * np.where((ph < 0.05) | (ph > 0.95), 0.4, 1.0)
put('shaft', sh_ * k[:, :, None])
# канат: отвес с картинки (между барабаном и шкивом), свивка вдоль
put('rope', strip((505, 410), 0, (-11, 11), (-150, 150), 1024, 128))
# витки на барабане с картинки
x0, y0, x1, y1 = RECT['coil']
put('coil', strip((510, 600), 90, (-35, 35), (-40, 40), x1 - x0, y1 - y0))
# железо: цвет обода шкива на картинке
IRON = np.median(CPX[int(200 * KS):int(250 * KS), int(338 * KS):int(350 * KS)].reshape(-1, 3), axis=0); print('IRON', IRON.round(3))
paint('iron', tuple(0.5 * IRON + 0.5 * np.array((0.408, 0.345, 0.314))), var=0.06, rim=0.2, spots=0.35, spot_col=(0.56, 0.39, 0.29))
paint('white', (0.86, 0.84, 0.78), var=0.03, rim=0.06, spots=0.12, spot_col=(0.62, 0.48, 0.36))
paint('black', (0.02, 0.02, 0.02), var=0.0, rim=0.0)
paint('belt', (0.13, 0.12, 0.115), var=0.08, rim=0.25)
# торец бревна: годичные кольца цветом дерева
x0, y0, x1, y1 = RECT['end']; hh, ww = y1 - y0, x1 - x0
yy, xx = np.mgrid[0:hh, 0:ww] / np.array([hh, ww])[:, None, None]; r_ = np.hypot(xx - 0.5, yy - 0.5) * 2
k = 0.92 + 0.08 * np.cos(r_ * 22) - 0.25 * np.clip(r_ - 0.85, 0, 1) * 4
put('end', WOOD[None, None, :] * 1.08 * k[:, :, None])
# руда: тёмный камень, светлые грани, рыжие и серебристые вкрапления
x0, y0, x1, y1 = RECT['ore']; hh, ww = y1 - y0, x1 - x0
k = 1 + 0.18 * lowfreq(hh, ww, 24) + 0.08 * lowfreq(hh, ww, 6)
base = np.array((0.33, 0.30, 0.28))[None, None, :] * k[:, :, None]
sp = lowfreq(hh, ww, 5); base[sp > 1.5] = (0.62, 0.38, 0.22); base[sp < -1.7] = (0.70, 0.70, 0.72)
put('ore', base)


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


def uvwood(bm, faces, axis):
    """брус: боковые грани — полоса дерева вдоль оси бруса, торцы — кольца"""
    ul = bm.loops.layers.uv.active; ax = Vector(axis).normalized()
    side = []
    for f in faces:
        f.normal_update()
        if abs(f.normal.dot(ax)) > 0.7:
            c = f.calc_center_median(); R = max((v.co - c).length for v in f.verts) or 1
            u1 = f.normal.cross(Vector((0, 0, 1)) if abs(f.normal.z) < 0.9 else Vector((1, 0, 0))).normalized(); u2 = f.normal.cross(u1)
            for l in f.loops:
                p = l.vert.co - c; l[ul].uv = UV('end', 0.5 + 0.5 * p.dot(u1) / R, 0.5 + 0.5 * p.dot(u2) / R)
        else: side.append(f)
    for f in side:
        n = f.normal; d2 = n.cross(ax).normalized()
        P = [(l.vert.co.dot(ax), l.vert.co.dot(d2)) for l in f.loops]
        a0, a1 = min(p[0] for p in P), max(p[0] for p in P); b0, b1 = min(p[1] for p in P), max(p[1] for p in P)
        L = a1 - a0; s0 = rng.uniform(0, max(0.0, 1 - min(L / 4.6, 1)))           # короткий брус — свой кусок полосы
        for l, (p, q) in zip(f.loops, P):
            l[ul].uv = UV('wood', s0 + (p - a0) / 4.6 if L < 4.6 else (p - a0) / L, (q - b0) / max(b1 - b0, 1e-6))


def uvplain(bm, faces, name, c, scale):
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
    ul = bm.loops.layers.uv.active; n = len(rings[0]); idx = {v: (i, k) for i, r in enumerate(rings) for k, v in enumerate(r)}
    for f in side:
        ks = [idx[l.vert][1] for l in f.loops]
        for l in f.loops:
            i, k = idx[l.vert]
            if k == 0 and max(ks) == n - 1: k = n
            l[ul].uv = UV(name, ((L[i] / max(L[-1], 1e-6)) * wrap) % 1.0001, k / n * around)
    for f in caps:
        for l in f.loops: l[ul].uv = UV(name, 0.5, 0.5)


# ================================================================ детали
def obox(bm, c, X, Y, Z, size, ch=0.0):
    sx, sy, sz = size
    F = cbox(bm, (-sx / 2, -sy / 2, -sz / 2), (sx / 2, sy / 2, sz / 2), ch) if ch > 0 else box(bm, (-sx / 2, -sy / 2, -sz / 2), (sx / 2, sy / 2, sz / 2))
    X, Z = Vector(X).normalized(), Vector(Z).normalized(); Y = Z.cross(X).normalized()
    M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = Vector(c)
    for v in {v for f in F for v in f.verts}: v.co = M @ v.co
    return F


def beam(bm, p0, p1, w, h, hint, ch=0.0, ext=0.0):
    """брус от p0 до p1 (продлён на ext): w — по hint, h — поперёк"""
    p0, p1 = Vector(p0), Vector(p1); Z = (p1 - p0).normalized(); X = Vector(hint); X = (X - Z * X.dot(Z)).normalized(); Y = Z.cross(X)
    return obox(bm, (p0 + p1) / 2, X, Y, Z, (w, h, (p1 - p0).length + 2 * ext), ch)


def log(bm, p0, p1, w, h, hint, ch=0.03, ext=0.0):
    F = beam(bm, p0, p1, w, h, hint, ch, ext); uvwood(bm, F, Vector(p1) - Vector(p0)); return F


def abox(bm, lo, hi, ch=0.0):
    return cbox(bm, lo, hi, ch) if ch > 0 else box(bm, lo, hi)


def cylp(bm, c0, c1, r, sides, name, kind='plain', r1=None):
    s, cp, L, R = tube(bm, [Vector(c0), Vector(c1)], r, sides, True, (lambda i: r if i == 0 else (r1 or r)))
    if kind == 'fill': uvfill(bm, s + cp, name)
    else: uvplain(bm, s + cp, name, (Vector(c0) + Vector(c1)) / 2, max(r * 2.5, (Vector(c1) - Vector(c0)).length * 1.2))
    return s + cp


def bolt(bm, p, n, r=0.03, h=0.022):
    p, n = Vector(p), Vector(n).normalized()
    return cylp(bm, p - n * 0.004, p + n * h, r, 8, 'iron', 'fill', r1=r * 0.8)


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


def retex(P, name):
    """краска Tripo → новый прямоугольник атласа по новой развёртке (smart project)"""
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
    for _ in range(12):
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            Ms = np.roll(M, (dy, dx), (0, 1)); Rs = np.roll(R, (dy, dx), (0, 1)); add = Ms & ~M
            R[add] = Rs[add]; M |= add
    A[y0:y1, x0:x1] = R
    for f in Q.faces:
        for l in f.loops:
            u, v = l[ln].uv; l[lo_].uv = ((x0 + u * w) / AW, 1 - (y0 + (1 - v) * h) / AH)
    Q.loops.layers.uv.remove(ln)
    return Q


# ================================================================ раскладка (из записи)
ZA = 4.6                     # вершины А-рам
PC = Vector((0.0, 0.0, 4.5)) # ось шкива; Ø 1,0 → верх 5,0
RG = 0.44; RROPE = 0.04; RP = RG + RROPE      # дно ручья, толщина каната, радиус оси каната на шкиве
YF, YB = -1.7, 1.7           # плоскости А-рам
LW = 0.24                    # брус ног
SXc = -RP                    # ствол под левым краем шкива
WX, WZ, RD = RP + 0.15 + RROPE, 0.9, 0.15     # ворот: левый бок витков прямо под правым краем шкива
BX0, BX1, BY0, BY1, BZ = -0.95, -0.05, -1.55, -0.85, 0.45      # ящик
ZR = 0.36                    # верх обода ствола
print('LAYOUT sheave', tuple(PC), 'rope x', round(RP, 3), 'drum x', round(WX, 3), 'shaft x', round(SXc, 3))

# ================================================================ бадья от Tripo
BKT = bmT.copy()
seen = islands(BKT); seen.sort(key=len, reverse=True); keep = set(seen[1])
bmesh.ops.delete(BKT, geom=[f for f in BKT.faces if f not in keep], context='FACES')
bmesh.ops.delete(BKT, geom=[v for v in BKT.verts if not v.link_faces], context='VERTS')
for zc, nz in ((0.36, -1), (1.08, 1)):
    cut(BKT, (0, 0, zc), (0, 0, 1))
    K = take(BKT, lambda c, f, zc=zc, nz=nz: (c.z - zc) * nz < 0); BKT.free(); BKT = K
for F in islands(BKT):
    if len(F) < 40: bmesh.ops.delete(BKT, geom=F, context='FACES')
cap(BKT, name='bucket')
P_ = [v.co for v in BKT.verts]; lo = Vector([min(p[i] for p in P_) for i in range(3)]); hi = Vector([max(p[i] for p in P_) for i in range(3)])
rim = [v.co for v in BKT.verts if v.co.z > hi.z - 0.12]
ear_y = (min(p.y for p in rim), max(p.y for p in rim))
body_w = max(p.x for p in rim) - min(p.x for p in rim)
cK = Vector(((min(p.x for p in rim) + max(p.x for p in rim)) / 2, (ear_y[0] + ear_y[1]) / 2, lo.z))
sK = 0.5 / body_w
print('BUCKET raw', [round(x, 3) for x in lo], [round(x, 3) for x in hi], 'rim width', round(body_w, 3), 'ears y', [round(x, 3) for x in ear_y], 'scale', round(sK, 3))
BZ0 = ZR + 0.2                                   # дно бадьи над ободом
for v in BKT.verts:                              # поворот на 90°: ушки (были спереди и сзади) — слева и справа
    d = v.co - cK; v.co = Vector((SXc - d.y * sK, d.x * sK, BZ0 + d.z * sK))
EAR_X = (ear_y[1] - ear_y[0]) / 2 * sK
ear_z = BZ0 + (hi.z - 0.06 - lo.z) * sK
BUCKET_PIV = Vector((SXc, 0.0, ear_z)); BAIL_H = 0.34; BAIL_TOP = ear_z + BAIL_H + 0.06
BKT = retex(BKT, 'bucket')
bp = [Vector((SXc + EAR_X * math.cos(t_), 0.0, ear_z + BAIL_H * math.sin(t_))) for t_ in np.linspace(0, math.pi, 13)]
s_, cp_, L_, R_ = tube(BKT, bp, 0.022, 8, True); uvfill(BKT, s_ + cp_, 'iron')
for sx_ in (-1, 1):
    cylp(BKT, (SXc + sx_ * (EAR_X - 0.035), 0, ear_z), (SXc + sx_ * (EAR_X + 0.03), 0, ear_z), 0.04, 8, 'iron', 'fill')
rp = [Vector((SXc + 0.05 * math.sin(t_), 0.0, ear_z + BAIL_H + 0.05 - 0.05 * math.cos(t_))) for t_ in np.linspace(0, 2 * math.pi, 11)]
s_, cp_, L_, R_ = tube(BKT, rp, 0.016, 6, True); uvfill(BKT, s_ + cp_, 'iron')
print('BUCKET pivot', [round(x, 3) for x in BUCKET_PIV], 'ear dx', round(EAR_X, 3), 'bail top', round(BAIL_TOP, 3))
bmT.free()

# ================================================================ неподвижное (Body)
Bd = newbm()
# ---------------------------------------------------------------- А-рамы
TOPX = 0.11                                       # ноги сходятся у вершины: центры на ±0,11
legx = lambda sx, z: sx * (2.0 - LW / 2 - 0.02 - (2.0 - LW / 2 - 0.02 - TOPX) * z / (ZA - 0.05))
for yf in (YF, YB):
    for sx in (-1, 1):
        F = log(Bd, (legx(sx, -0.1), yf, -0.1), (legx(sx, ZA + 0.05), yf, ZA + 0.05), LW, LW, (1, 0, 0), ch=0.035)
        for v in {v for f in F for v in f.verts}:   # подошва — по земле, верх — срез вровень
            v.co.z = min(max(v.co.z, 0.0), ZA)
    # перекладина на 2,3 снаружи рамы, болты на пересечениях
    on = -1 if yf < 0 else 1; yo = yf + on * (LW / 2 + 0.08)
    xl = abs(legx(1, 2.3)) + LW / 2 + 0.16
    log(Bd, (-xl, yo, 2.3), (xl, yo, 2.3), 0.16, 0.22, (0, 1, 0), ch=0.03)
    for sx in (-1, 1): bolt(Bd, (legx(sx, 2.3), yo + on * 0.08, 2.3), (0, on, 0))
    # накладка на вершине: железная плита спереди и сзади, болты; ось шкива проходит насквозь
    for side in (-1, 1):
        yp = yf + side * (LW / 2 + 0.015)
        F = abox(Bd, (-0.27, yp - 0.015, PC.z - 0.2), (0.27, yp + 0.015, PC.z + 0.16), 0.008); uvfill(Bd, F, 'iron')
        for bx, bz in ((-0.18, PC.z - 0.11), (0.18, PC.z - 0.11), (-0.18, PC.z + 0.08), (0.18, PC.z + 0.08)):
            bolt(Bd, (bx, yp + side * 0.015, bz), (0, side, 0), r=0.026)
# боковые брёвна спереди назад на 2,3 (между ногами рам), по одному с каждой стороны
for sx in (-1, 1):
    xs = legx(sx, 2.15)
    log(Bd, (xs, YF + LW / 2 - 0.04, 2.15), (xs, YB - LW / 2 + 0.04, 2.15), 0.16, 0.16, (1, 0, 0), ch=0.03)
    for yb in (YF, YB): bolt(Bd, (xs + sx * (LW / 2 + 0.002), yb, 2.15), (sx, 0, 0), r=0.026)
SIDE_X = abs(legx(1, 2.15)) - 0.08
print('SIDE LOG inner x', round(SIDE_X, 3), 'rope clearance', round(SIDE_X - RP - RROPE, 3))
# ось шкива
cylp(Bd, (PC.x, YF - LW / 2 - 0.08, PC.z), (PC.x, YB + LW / 2 + 0.08, PC.z), 0.055, 12, 'iron')
for yy_ in (YF - LW / 2 - 0.06, YB + LW / 2 + 0.06):
    cylp(Bd, (PC.x, yy_ - 0.025, PC.z), (PC.x, yy_ + 0.025, PC.z), 0.085, 6, 'iron', 'fill')

# ---------------------------------------------------------------- шкив (узел sheave)
Sv = newbm()
fs = arc_band(Sv, PC, 0.38, RG, -0.05, 0.05, 0, 2 * math.pi, 32)
fs += arc_band(Sv, PC, RG, 0.50, -0.075, -0.045, 0, 2 * math.pi, 32) + arc_band(Sv, PC, RG, 0.50, 0.045, 0.075, 0, 2 * math.pi, 32)
uvplain(Sv, fs, 'iron', PC, 1.2)
cylp(Sv, (PC.x, -0.11, PC.z), (PC.x, 0.11, PC.z), 0.12, 14, 'iron')
for k_ in range(6):
    an = math.radians(30 + 60 * k_); d = Vector((math.cos(an), 0, math.sin(an)))
    uvfill(Sv, beam(Sv, PC + d * 0.10, PC + d * 0.40, 0.06, 0.08, (0, 1, 0), ch=0.012), 'iron')

# ---------------------------------------------------------------- ствол: обод-сруб 1,2 × 1,2 в два венца, обшивка, дно, лестница
S0x, S1x, S0y, S1y, LT = SXc - 0.6, SXc + 0.6, -0.6, 0.6, 0.18
for k_, (z0, z1) in enumerate(((0.0, ZR / 2), (ZR / 2, ZR))):
    zc = (z0 + z1) / 2; h_ = z1 - z0 + 0.02
    for yy_ in (S0y + LT / 2, S1y - LT / 2):        # спереди и сзади
        ext = 0.1 if k_ == 0 else 0.0
        log(Bd, (S0x + (0 if k_ == 0 else LT), yy_, zc), (S1x - (0 if k_ == 0 else LT), yy_, zc), LT, h_, (0, 1, 0), ext=ext)
    for xx_ in (S0x + LT / 2, S1x - LT / 2):        # слева и справа
        ext = 0.1 if k_ == 1 else 0.0
        log(Bd, (xx_, S0y + (LT if k_ == 0 else 0), zc), (xx_, S1y - (LT if k_ == 0 else 0), zc), LT, h_, (1, 0, 0), ext=ext)
SH0x, SH1x, SH0y, SH1y = S0x + LT, S1x - LT, S0y + LT, S1y - LT
ulB = Bd.loops.layers.uv.active
LIN = []
for lo_, hi_ in (((SH0x, SH0y, 0.004), (SH1x, SH0y + 0.05, ZR - 0.01)), ((SH0x, SH1y - 0.05, 0.004), (SH1x, SH1y, ZR - 0.01)),
                 ((SH0x, SH0y + 0.05, 0.004), (SH0x + 0.05, SH1y - 0.05, ZR - 0.01)), ((SH1x - 0.05, SH0y + 0.05, 0.004), (SH1x, SH1y - 0.05, ZR - 0.01))):
    LIN += box(Bd, lo_, hi_)
for f in LIN:
    f.normal_update()
    for l in f.loops:
        p = l.vert.co; s = (p.x - SH0x) if abs(f.normal.y) > 0.5 else (p.y - SH0y)
        l[ulB].uv = UV('shaft', s / (SH1x - SH0x), 1 - p.z / ZR)
uvfill(Bd, box(Bd, (SH0x + 0.05, SH0y + 0.05, 0.0), (SH1x - 0.05, SH1y - 0.05, 0.006)), 'black')
LAD = []
YL = SH1y - 0.05
for xr in (SXc - 0.19, SXc + 0.15):
    LAD += abox(Bd, (xr, YL - 0.05, 0.006), (xr + 0.04, YL, ZR + 0.3), 0.008)
    LAD += abox(Bd, (xr, YL - 0.05, ZR + 0.22), (xr + 0.04, YL + 0.16, ZR + 0.3), 0.008)   # крюки через обод
for zr in (0.08, 0.2, 0.32, 0.44, 0.56):
    LAD += cylp(Bd, (SXc - 0.15, YL - 0.03, zr), (SXc + 0.15, YL - 0.03, zr), 0.016, 6, 'iron', 'fill')
uvfill(Bd, LAD, 'iron')

# ---------------------------------------------------------------- ящик для руды: доски, железные углы
for lo_, hi_, ax in (((BX0, BY0, 0.02), (BX1, BY0 + 0.05, BZ), (1, 0, 0)), ((BX0, BY1 - 0.05, 0.02), (BX1, BY1, BZ), (1, 0, 0)),
                     ((BX0, BY0 + 0.05, 0.02), (BX0 + 0.05, BY1 - 0.05, BZ), (0, 1, 0)), ((BX1 - 0.05, BY0 + 0.05, 0.02), (BX1, BY1 - 0.05, BZ), (0, 1, 0))):
    hb = (hi_[2] - lo_[2]) / 3
    for j in range(3):                                  # три доски с тёмной щелью
        F = abox(Bd, (lo_[0], lo_[1], lo_[2] + j * hb + 0.006), (hi_[0], hi_[1], lo_[2] + (j + 1) * hb - 0.006), 0.008)
        uvwood(Bd, F, ax)
    F = abox(Bd, (lo_[0] + 0.01 * ax[1], lo_[1] + 0.01 * ax[0], lo_[2]), (hi_[0] - 0.01 * ax[1], hi_[1] - 0.01 * ax[0], BZ - 0.01))
    uvfill(Bd, F, 'black')                              # щели между досками — тёмная подложка
F = abox(Bd, (BX0 + 0.05, BY0 + 0.05, 0.02), (BX1 - 0.05, BY1 - 0.05, 0.07), 0.008); uvwood(Bd, F, (1, 0, 0))
CO = []
for xc in (BX0, BX1):
    for yc_ in (BY0, BY1):
        CO += abox(Bd, (xc - 0.035, yc_ - 0.035, 0), (xc + 0.035, yc_ + 0.035, BZ + 0.02), 0.008)
uvfill(Bd, CO, 'iron')

# ---------------------------------------------------------------- жёлоб: доски, от переднего бревна обода (1,2) в ящик (0,55)
JT, JB = Vector((SXc, -0.47, 1.2)), Vector((SXc, (BY0 + BY1) / 2, 0.55))
dj = (JB - JT).normalized(); nj = Vector((1, 0, 0)).cross(dj).normalized()
if nj.z < 0: nj = -nj
p0, p1 = JT, JB + dj * 0.05
uvwood(Bd, beam(Bd, p0 - nj * 0.02, p1 - nj * 0.02, 0.45, 0.04, (1, 0, 0), ch=0.008), dj)
for xs_ in (-0.205, 0.205):
    uvwood(Bd, beam(Bd, Vector((SXc + xs_, p0.y, p0.z)) + nj * 0.06, Vector((SXc + xs_, p1.y, p1.z)) + nj * 0.06, 0.04, 0.16, (1, 0, 0), ch=0.008), dj)
uvwood(Bd, obox(Bd, JT + nj * 0.06 - dj * 0.02, Vector((1, 0, 0)), nj, -dj, (0.45, 0.16, 0.04), 0.008), (1, 0, 0))
zj = lambda y: JB.z + (y - JB.y) * (JT.z - JB.z) / (JT.y - JB.y)
YP = S0y + LT / 2
for xp in (SXc - 0.17, SXc + 0.17):
    log(Bd, (xp, YP, ZR - 0.02), (xp, YP, zj(YP) - 0.05), 0.08, 0.08, (1, 0, 0), ch=0.012)
log(Bd, (SXc - 0.25, YP, zj(YP) - 0.07), (SXc + 0.25, YP, zj(YP) - 0.07), 0.06, 0.1, (0, 1, 0), ch=0.01)
# подкос под нижней частью жёлоба — на передний борт ящика
yb_ = BY0 + 0.15
log(Bd, (SXc, BY0 + 0.03, BZ), (SXc, yb_, zj(yb_) - 0.06), 0.06, 0.06, (1, 0, 0), ch=0.01)

# ---------------------------------------------------------------- ворот: стойки (Body), барабан (узел winch)
WY0, WY1 = -0.5, 0.5
for ys in (WY0 - 0.1, WY1 + 0.1):
    log(Bd, (WX - 0.28, ys, 0.04), (WX + 0.28, ys, 0.04), 0.14, 0.09, (0, 1, 0), ch=0.015)      # лежень
    log(Bd, (WX, ys, 0.06), (WX, ys, WZ + 0.06), 0.16, 0.12, (1, 0, 0), ch=0.02)                  # стойка
    for sx in (-1, 1):
        log(Bd, (WX + sx * 0.24, ys, 0.08), (WX + sx * 0.06, ys, 0.55), 0.07, 0.07, (0, 1, 0), ch=0.01)  # подкосы
    F = abox(Bd, (WX - 0.1, ys - 0.07, WZ - 0.08), (WX + 0.1, ys + 0.07, WZ + 0.1), 0.012); uvfill(Bd, F, 'iron')  # подшипник
Wv = newbm()
s_, cp_, L_, R_ = tube(Wv, [Vector((WX, WY0, WZ)), Vector((WX, WY1, WZ))], RD, 16, True)
uvwood(Wv, s_ + cp_, (0, 1, 0))
s_, cp_, L_, R_ = tube(Wv, [Vector((WX, -0.22, WZ)), Vector((WX, 0.22, WZ))], RD + RROPE, 20, True)
uvtube(Wv, s_, cp_, R_, L_, 'coil', 1.0, 1.0)
for yh in (WY0 + 0.04, WY1 - 0.04):
    cylp(Wv, (WX, yh - 0.025, WZ), (WX, yh + 0.025, WZ), RD + 0.012, 16, 'iron', 'fill')
cylp(Wv, (WX, WY0 - 0.28, WZ), (WX, WY1 + 0.32, WZ), 0.035, 8, 'iron', 'fill')
# запасная рукоять на переднем торце
YC = WY0 - 0.24
uvfill(Wv, beam(Wv, (WX, YC, WZ), (WX + 0.3, YC, WZ - 0.12), 0.04, 0.07, (0, 1, 0), ch=0.01, ext=0.04), 'iron')
cylp(Wv, (WX + 0.29, YC, WZ - 0.115), (WX + 0.29, YC - 0.2, WZ - 0.115), 0.032, 8, 'end', 'fill')
# шкив ремня на заднем торце (плоскость ремня YBELT)
YBELT = WY1 + 0.22
RB1, RB2 = 0.14, 0.06
fb = arc_band(Wv, Vector((WX, 0, WZ)), 0.04, RB1 - 0.015, YBELT - 0.035, YBELT + 0.035, 0, 2 * math.pi, 20)
fb += arc_band(Wv, Vector((WX, 0, WZ)), RB1 - 0.015, RB1 + 0.01, YBELT - 0.045, YBELT - 0.03, 0, 2 * math.pi, 20)
fb += arc_band(Wv, Vector((WX, 0, WZ)), RB1 - 0.015, RB1 + 0.01, YBELT + 0.03, YBELT + 0.045, 0, 2 * math.pi, 20)
uvplain(Wv, fb, 'iron', (WX, YBELT, WZ), 0.4)

# ---------------------------------------------------------------- мотор (узел motor) на кронштейне (Body)
MX, MZ, MR = 1.225, 0.5, 0.15
MY0, MY1 = 0.10, 0.48
KB = []
KB += abox(Bd, (MX - 0.2, MY0 - 0.02, 0.0), (MX + 0.2, MY1 + 0.02, 0.03), 0.006)
for ys in (MY0 + 0.05, MY1 - 0.05):
    KB += abox(Bd, (MX - 0.14, ys - 0.015, 0.03), (MX + 0.14, ys + 0.015, MZ - MR + 0.04), 0.006)
for xb in (MX - 0.16, MX + 0.16):
    for yb in (MY0 + 0.01, MY1 - 0.01): KB += bolt(Bd, (xb, yb, 0.03), (0, 0, 1), r=0.02, h=0.015)
uvfill(Bd, KB, 'iron')
Mv = newbm()
s_, cp_, L_, R_ = tube(Mv, [Vector((MX, MY0 + 0.04, MZ)), Vector((MX, MY1 - 0.04, MZ))], MR, 20, True)
uvplain(Mv, s_ + cp_, 'white', (MX, (MY0 + MY1) / 2, MZ), 0.5)
for y0_, y1_, r0_, r1_ in ((MY0, MY0 + 0.04, MR - 0.03, MR - 0.005), (MY1 - 0.04, MY1, MR - 0.005, MR - 0.03)):
    cylp(Mv, (MX, y0_, MZ), (MX, y1_, MZ), r0_, 20, 'white', r1=r1_)
for yr in (MY0 + 0.08, (MY0 + MY1) / 2, MY1 - 0.08):
    cylp(Mv, (MX, yr - 0.012, MZ), (MX, yr + 0.012, MZ), MR + 0.012, 20, 'iron', 'fill')
F = abox(Mv, (MX - 0.06, (MY0 + MY1) / 2 - 0.07, MZ + MR - 0.02), (MX + 0.06, (MY0 + MY1) / 2 + 0.07, MZ + MR + 0.06), 0.01); uvfill(Mv, F, 'white')
cylp(Mv, (MX, MY1, MZ), (MX, YBELT + 0.05, MZ), 0.022, 8, 'iron', 'fill')
fb = arc_band(Mv, Vector((MX, 0, MZ)), 0.02, RB2 - 0.012, YBELT - 0.035, YBELT + 0.035, 0, 2 * math.pi, 14)
fb += arc_band(Mv, Vector((MX, 0, MZ)), RB2 - 0.012, RB2 + 0.012, YBELT - 0.045, YBELT - 0.03, 0, 2 * math.pi, 14)
fb += arc_band(Mv, Vector((MX, 0, MZ)), RB2 - 0.012, RB2 + 0.012, YBELT + 0.03, YBELT + 0.045, 0, 2 * math.pi, 14)
uvplain(Mv, fb, 'iron', (MX, YBELT, MZ), 0.3)

# ---------------------------------------------------------------- ремень (узел belt): петля по внешним касательным
Bv = newbm(); c1 = Vector((WX, WZ)); c2 = Vector((MX, MZ)); r1 = RB1 - 0.005; r2 = RB2 - 0.002
dv = c2 - c1; Ld = dv.length; ang = math.atan2(dv.y, dv.x); be = math.acos((r1 - r2) / Ld)
pts = []
for k_ in range(25):                                     # большая дуга на барабане
    t_ = ang + be + (2 * math.pi - 2 * be) * k_ / 24; pts.append(c1 + Vector((math.cos(t_), math.sin(t_))) * r1)
for k_ in range(13):                                     # малая дуга на моторе
    t_ = ang - be + 2 * be * k_ / 12; pts.append(c2 + Vector((math.cos(t_), math.sin(t_))) * r2)
n_ = len(pts); BT, BW = 0.016, 0.05
cen = (c1 + c2) / 2
ring = []
for i, p in enumerate(pts):
    t = (pts[(i + 1) % n_] - pts[i - 1]).normalized(); nrm = Vector((t.y, -t.x))
    if nrm.dot(p - (c1 if (p - c1).length < (p - c2).length else c2)) < 0: nrm = -nrm
    q = [Vector((p.x + nrm.x * o, YBELT + w_, p.y + nrm.y * o)) for o, w_ in ((-BT / 2, -BW / 2), (BT / 2, -BW / 2), (BT / 2, BW / 2), (-BT / 2, BW / 2))]
    ring.append([Bv.verts.new(v) for v in q])
BF = []
for i in range(n_):
    for k in range(4):
        BF.append(Bv.faces.new((ring[i][k], ring[i][(k + 1) % 4], ring[(i + 1) % n_][(k + 1) % 4], ring[(i + 1) % n_][k])))
bmesh.ops.recalc_face_normals(Bv, faces=BF)
ulb = Bv.loops.layers.uv.active
for i, f in enumerate(BF):
    for l in f.loops: l[ulb].uv = UV('belt', ((i // 4) / n_ * 3) % 1, 0.5 + 0.3 * math.sin(i))
print('BELT', n_, 'points, centres', [round(x, 3) for x in c1], [round(x, 3) for x in c2])

# ---------------------------------------------------------------- канат: от левого бока витков вверх, через шкив (Body); отвес (узел rope)
XT = WX - RD - RROPE
path = [Vector((XT, 0.0, WZ + 0.02))]
for k_ in range(0, 25):
    an = 0 + math.pi * k_ / 24; path.append(Vector((PC.x + RP * math.cos(an), 0.0, PC.z + RP * math.sin(an))))
s_, cp_, L_, R_ = tube(Bd, path, RROPE, 8, True)
uvtube(Bd, s_, cp_, R_, L_, 'rope', L_[-1] / 1.2, 1.0)
print('ROPE up x', round(XT, 3), 'pulley right edge x', round(PC.x + RP, 3))
Rv = newbm(); XR = PC.x - RP
s_, cp_, L_, R_ = tube(Rv, [Vector((XR, 0.0, PC.z)), Vector((XR, 0.0, BAIL_TOP - 0.03))], RROPE, 8, True)
uvtube(Rv, s_, cp_, R_, L_, 'rope', L_[-1] / 1.2, 1.0)
cylp(Rv, (XR, 0.0, BAIL_TOP - 0.07), (XR, 0.0, BAIL_TOP + 0.08), 0.05, 8, 'iron', 'fill')

# ---------------------------------------------------------------- руда (узел ore_fill)
Ov = newbm()
bmesh.ops.create_cube(Ov, size=1)
bmesh.ops.subdivide_edges(Ov, edges=Ov.edges[:], cuts=3, use_grid_fill=True)
OC = Vector(((BX0 + BX1) / 2, (BY0 + BY1) / 2, 0))
bmesh.ops.scale(Ov, vec=(BX1 - BX0 - 0.12, BY1 - BY0 - 0.12, 0.26), verts=Ov.verts); bmesh.ops.translate(Ov, vec=(OC.x, OC.y, 0.2), verts=Ov.verts)
for v in Ov.verts:
    if v.co.z > 0.3:
        dx = (v.co.x - OC.x) / 0.39; dy = (v.co.y - OC.y) / 0.29
        v.co.z = 0.38 + 0.12 * max(0, 1 - dx * dx) * max(0, 1 - dy * dy) + rng.uniform(-0.02, 0.02)
for k_ in range(7):
    c = Vector((OC.x + rng.uniform(-0.3, 0.3), OC.y + rng.uniform(-0.2, 0.2), 0)); c.z = 0.43 + 0.08 * max(0, 1 - ((c.x - OC.x) / 0.39) ** 2)
    rr = rng.uniform(0.05, 0.08); r2_ = bmesh.ops.create_icosphere(Ov, subdivisions=1, radius=rr)
    for v in r2_['verts']: v.co = c + Vector((v.co.x * rng.uniform(0.8, 1.2), v.co.y * rng.uniform(0.8, 1.2), v.co.z * 0.7))
uvplain(Ov, Ov.faces[:], 'ore', (OC.x, OC.y, 0.35), 0.9)

# ================================================================ сборка
for b in (Bd, Sv, Wv, Mv, Bv, Rv, Ov, BKT):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
for nm, b in (('Body', Bd), ('sheave', Sv), ('winch', Wv), ('motor', Mv), ('belt', Bv), ('rope', Rv), ('ore_fill', Ov), ('bucket', BKT)):
    check_open(nm, b)
for o in list(bpy.data.objects):
    if o is not root: bpy.data.objects.remove(o)
root.location = (0, 0, 0)
P = {'Body': (Bd, Vector((0, 0, 0))), 'sheave': (Sv, PC), 'winch': (Wv, Vector((WX, 0.0, WZ))), 'motor': (Mv, Vector((MX, (MY0 + MY1) / 2, MZ))),
     'belt': (Bv, Vector(((WX + MX) / 2, YBELT, (WZ + MZ) / 2))), 'rope': (Rv, Vector((XR, 0.0, PC.z))),
     'ore_fill': (Ov, Vector((OC.x, OC.y, 0.07))), 'bucket': (BKT, BUCKET_PIV)}
for nm, (b, piv) in P.items():
    node(b, nm, [mat], root, piv)
PTS = {'use': (WX, -1.15, 0.0), 'ready': (OC.x, OC.y, 1.1), 'ore_box': (OC.x, OC.y, 0.3), 'bubble': (0.0, 0.0, 5.6)}
for nm, p in PTS.items(): empty(nm, root, Vector(p))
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

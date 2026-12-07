# Общие помощники копра шахты (mine_headframe_1…3) и ящика снабжения (supply_box). Общий lib не меняем — всё своё
# здесь; скрипты моделей подключают этот файл из папки mine_headframe_1.
#
# Главное:
#   root_space(B)   — пятна износа (грязь снизу, выгорание, облезание) считаются в осях модели (корень предмета), даже у
#                     деталей со своим кадром;
#   add_framed(...) — деталь со своим кадром: сетка переводится в оси детали, объект ставится в кадр. Фактура
#                     (трёхплоскостная along='X' или цилиндрическая axis='X') ложится вдоль детали — волокно бревна,
#                     прокат бруса фермы, свивка каната идут вдоль каждой детали, а не вдоль осей модели;
#   log / rod / beams — бревно, стержень (канат, ось, труба), брусья фермы (группы по направлению — один кадр на группу);
#   sheave, kibble   — шкив с ручьём (контур вращения 64) и бадья (64, обруч — ступенькой контура, дужка — полоса);
#   ore_pile         — кучка руды: холмик + угловатые куски разных пород (камень, железная и медная руда, уголь);
#   add_bump         — свой рельеф нодами поверх рельефа фактуры (рифлёный лист, витки каната);
#   extras: rings_extra (годичные кольца торца), coil_extra (витки каната на барабане), diamond (рифлёный лист),
#           stencil_* (знак краской по трафарету — в текстуре, не геометрией).
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from lib import build_kit as K, kit_p2 as K2, items_s2 as IT, geo, toon, shelter as SH
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, combxyz, vm, texco

TAU = 2 * math.pi


# ---------- оси узоров ----------
def root_space(B):
    """пятна износа считаются в осях модели (корень предмета стоит в начале координат)"""
    toon.set_space(B.it.root)


def add_framed(B, nm, bm, F, mats, nd='base', **kw):
    """деталь со своим кадром F (4×4, без масштаба): bm — в осях модели"""
    bm.transform(F.inverted())
    ob = B.add(nm, bm, mats, nd, **kw)
    bpy.context.view_layer.update()
    ob.matrix_world = B.it.root.matrix_world @ F
    return ob


def cut_ground(bm, z=0.0):
    """срезать всё ниже земли плоскостью z: наклонная нога стоит на земле ровным срезом, а не висит краем торца"""
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1),
                           clear_inner=True, dist=1e-5)
    return bm


def slide(M, seed, span=3.0):
    """сдвиг и поворот начала кадра вдоль своей оси X: рисунок фактуры у каждой детали свой"""
    rnd = random.Random(seed * 7919 + 13)
    return M @ Matrix.Translation((rnd.uniform(-span, span), 0, 0)) @ Matrix.Rotation(rnd.uniform(0, TAU), 4, 'X')


def log(B, nm, p0, p1, r, mats, nd='base', seed=1, wobble=0.06, ground=False):
    """бревно 64 (кора/бок — материал 0, торцы — 1) в своём кадре: X — вдоль бревна; ground — нижний конец p0
    утоплен и срезан по земле"""
    if ground:
        d = (Vector(p0) - Vector(p1)).normalized()
        p0 = tuple(Vector(p0) + d * r * 1.2)
    M, L = SH.beam_frame(p0, p1)
    bm = K.log(p0, p1, r, seed=seed, wobble=wobble)
    if ground:
        cut_ground(bm)
    return add_framed(B, nm, bm, slide(M, seed), mats, nd)


def rod(B, nm, p0, p1, r, mat, nd='base', seg=None, cap=True, up=(0, 0, 1)):
    """стержень (канат, ось, труба) в своём кадре: X — вдоль; seg=None — по правилу 64/32/16"""
    M, L = SH.beam_frame(p0, p1, up)
    if seg and not cap and L > 2.5:                     # длинный канат — куски встык (короче острова развёртки)
        bm = K.merge(*[K.HQ['raw_tube']([s[0], s[1]], r, seg, cap=False) for s in split([(p0, p1)])])
    else:
        bm = K.HQ['raw_tube']([p0, p1], r, seg, cap=cap) if seg else K.cyl(p0, p1, r, cap=cap)
    return add_framed(B, nm, bm, M, mat, nd)


def beams(B, nm, specs, mat, nd='base', tol=0.995):
    """брусья фермы [(p0, p1, w, h[, up])] — простые бруски без фасок; группы по направлению (|cos| > tol), у
    группы свой кадр: локальная X — вдоль брусьев (рисунок проката along='X' — вдоль каждого бруса)"""
    groups = []
    for s in specs:
        p0, p1, w, h = s[:4]
        up = s[4] if len(s) > 4 else (0, 0, 1)
        M, L = SH.beam_frame(p0, p1, up)
        bm = IT.xf(IT.bm_box((L, w, h)), M)
        d = M.to_3x3().col[0]
        for g in groups:
            if abs(g['d'].dot(d)) > tol:
                g['bms'].append(bm)
                break
        else:
            R = M.to_3x3().to_4x4()
            R.translation = M.translation
            groups.append(dict(d=d, R=R, bms=[bm]))
    return [add_framed(B, '%s_%d' % (nm, i), K.merge(*g['bms']), g['R'], mat, nd) for i, g in enumerate(groups)]


def split(specs, step=2.3):
    """длинные брусья — кусками не длиннее step встык: острова развёртки короче, атлас плотнее; рисунок не рвётся (кадр
    у группы общий)"""
    out = []
    for s in specs:
        p0, p1 = Vector(s[0]), Vector(s[1])
        k = max(1, math.ceil((p1 - p0).length / step))
        out += [(tuple(p0.lerp(p1, i / k)), tuple(p0.lerp(p1, (i + 1) / k))) + tuple(s[2:]) for i in range(k)]
    return out


def framed_box(B, nm, size, F, mat, nd='base', r=0.0):
    """коробка size в кадре F (центр — начало кадра)"""
    bm = IT.xf(K.box(size, (0, 0, 0), r=r), F)
    return add_framed(B, nm, bm, F, mat, nd)


def frame_at(c, yaw=0.0, pitch=0.0, roll=0.0):
    """кадр: начало c, повороты в градусах (Z, затем Y, затем X)"""
    M = Matrix.Translation(c) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ \
        Matrix.Rotation(math.radians(pitch), 4, 'Y') @ Matrix.Rotation(math.radians(roll), 4, 'X')
    return M


# ---------- формы ----------
def _orient(bm, axis, c):
    """тело построено вокруг Z → повернуть к оси axis и сдвинуть в c"""
    if axis == 'X':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    elif axis == 'Y':
        bm.transform(Matrix.Rotation(math.radians(-90), 4, 'X'))
    geo.move(bm, Vector(c))
    return bm


def sheave(c, R, axis='X', spokes=6, w=0.1, rim_t=0.06, flange=0.03, hub_r=None, spoke_w=0.05):
    """шкив копра: обод с ручьём — замкнутый контур вращения (64 по кругу, 5 полос), ступица (32), спицы — бруски;
    → (обод + ступица, спицы) bmesh; ось — axis"""
    h = w / 2
    prof = [(R - rim_t, -h), (R + flange, -h), (R - rim_t * 0.25, -h * 0.15), (R - rim_t * 0.25, h * 0.15),
            (R + flange, h), (R - rim_t, h), (R - rim_t, -h)]
    rim = K.HQ['raw_lathe'](prof, 64, 'Z', None, None, False, False)
    hub_r = hub_r or R * 0.16
    hub = K.HQ['raw_lathe']([(0.0, -h * 1.5), (hub_r, -h * 1.5), (hub_r, h * 1.5), (0.0, h * 1.5)], 32)
    sp = []
    for k in range(spokes):
        a = TAU * k / spokes
        p0 = Vector((math.cos(a), math.sin(a), 0)) * hub_r * 0.8
        p1 = Vector((math.cos(a), math.sin(a), 0)) * (R - rim_t * 0.9)
        sp.append(K.beam(tuple(p0), tuple(p1), spoke_w, spoke_w * 0.7, up=(0, 0, 1)))
    return _orient(K.merge(rim, hub), axis, c), _orient(K.merge(*sp), axis, c)


def kibble(c, R, H, t=0.022, hoop=True):
    """бадья: бочонок с отбортовкой и обручем (контур вращения 64), внутри — стенка и дно; c — центр дна"""
    o = [(0.0, 0.0), (R * 0.86, 0.0), (R * 0.95, 0.035)]
    if hoop:
        o += [(R * 0.985, H * 0.40), (R + 0.022, H * 0.42), (R + 0.022, H * 0.50), (R * 1.005, H * 0.52)]
    o += [(R * 1.04, H - 0.025), (R * 1.08, H), (R * 1.08 - t, H), (R * 0.9 - t, t + 0.03), (0.0, t + 0.03)]
    bm = K.HQ['raw_lathe'](o, 64)
    geo.move(bm, Vector(c))
    return bm


def bail(c, R, H, lift=0.32, w=0.045, t=0.016, axis='X', n=12):
    """дужка бадьи — согнутая полоса (сечение w × t) от проушины до проушины через верх; плоскость дужки содержит
    ось axis ('X' — проушины на ±X)"""
    pts = []
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append((-(R + 0.03) * math.cos(a), H * 0.78 + (H * 0.22 + lift) * math.sin(a)))
    bm = K2.ribbon(pts, -w / 2, w / 2, t)
    if axis == 'Y':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'Z'))
    geo.move(bm, Vector(c))
    return bm


def ore_pile(B, nm, c, R, H, rnd, mats, mound_mat, nd='base', yscale=0.9, r0=0.125, rings=((0.84, 9), (0.42, 5), (0.0, 1)), small=6):
    """кучка руды: камни лежат кольцами друг на друге поверх тёмного холмика — снизу крупные, наверху один-два;
    mats — [(материал, доля)]; small — мелочь россыпью по краю"""
    mound = K.HQ['raw_lathe']([(0.0, H * 0.7), (R * 0.4, H * 0.45), (R * 0.82, 0.0)], 16, cap1=False)
    for v in mound.verts:
        v.co.y *= yscale
    geo.move(mound, Vector(c))
    B.add(nm + '_mound', mound, mound_mat, nd, smooth=False)
    bag = []
    for m_, wt in mats:
        bag += [m_] * wt
    groups = {}
    k = 0

    def put(x, y, z, r):
        nonlocal k
        b_ = K2.chunk(r, rnd, squash=0.82, jitter=0.2)
        geo.move(b_, Vector((c[0] + x, c[1] + y * yscale, c[2] + z)))
        m_ = bag[k % len(bag)]
        k += 1
        groups.setdefault(m_.name, (m_, []))[1].append(b_)
    rnd.shuffle(bag)
    for i, (f, n) in enumerate(rings):
        a0 = rnd.uniform(0, TAU)
        for j in range(n):
            a = a0 + TAU * (j + rnd.uniform(-0.2, 0.2)) / n
            rr = R * f * rnd.uniform(0.92, 1.05)
            r = r0 * rnd.uniform(0.8, 1.25) * (1.0 - 0.08 * i)
            put(rr * math.cos(a), rr * math.sin(a), r * 0.5 + H * (1 - f) * 0.85, r)
    for j in range(small):
        a = rnd.uniform(0, TAU)
        rr = R * rnd.uniform(0.6, 1.12)
        r = r0 * rnd.uniform(0.3, 0.5)
        put(rr * math.cos(a), rr * math.sin(a), r * 0.5 + H * max(0.0, 1 - rr / R) + (r0 if rr < R else 0.0), r)
    for nm2, (m_, bms) in groups.items():
        B.add('%s_%s' % (nm, nm2), K.merge(*bms), m_, nd, smooth=False)


def pick(B, tip_at, h_dir, L, mat_h, mat_s, nd='Details', head=0.32):
    """кирка: кованый клюв дугой с острыми концами и черенок; воткнута остриём в tip_at, черенок смотрит по h_dir"""
    h = Vector(h_dir).normalized()
    dn = Vector((0, 0, -1))
    t = (dn - h * dn.dot(h)).normalized()              # вдоль клюва, вниз
    c = Vector(tip_at) - t * head
    rod(B, 'pick_handle', tuple(c - h * 0.05), tuple(c + h * L), 0.028, mat_h, nd, seg=16)
    pts, rr = [], []
    for i in range(9):
        u = -1 + 2 * i / 8
        pts.append(c + t * head * u + h * 0.075 * u * u)
        rr.append(0.042 * (1 - abs(u) ** 2.4) + 0.008)
    n = h.cross(t).normalized()
    bm = IT.bm_sweep(pts, rr, [x * 0.8 for x in rr], seg=8, up=tuple(n), phase=0.5)
    eye, _ = SH.beam_frame(tuple(c - h * 0.5), tuple(c + h * 0.5))
    B.add('pick_head', K.merge(bm, IT.xf(K.box((0.07, 0.1, 0.1), (0, 0, 0), r=0.015), eye)), mat_s, nd)


def ladder(B, nm, p0, p1, w, side, n, r, mat, rmat=None, nd='Details', rr=None, seg=16):
    """приставная лестница: две жерди p0→p1 на расстоянии w (вдоль side) и n перекладин"""
    p0, p1, sd = Vector(p0), Vector(p1), Vector(side).normalized() * w / 2
    for s in (-1, 1):
        rod(B, '%s_rail%s' % (nm, 'ab'[s > 0]), tuple(p0 + sd * s), tuple(p1 + sd * s), r, mat, nd, seg=seg)
    rungs = [K.HQ['raw_tube']([tuple(p0.lerp(p1, (i + 0.5) / n) - sd * 1.15), tuple(p0.lerp(p1, (i + 0.5) / n) + sd * 1.15)],
                              rr or r * 0.7, 8) for i in range(n)]
    M, _ = SH.beam_frame(tuple(p0 - sd), tuple(p0 + sd))
    add_framed(B, nm + '_rungs', K.merge(*rungs), M, rmat or mat, nd)


def heap_in(B, nm, c, R, rnd, mats, fill_mat, nd, r0=0.1):
    """руда горкой в бадье: тёмная засыпка-диск и камни кольцом по краю + два наверху; c — уровень засыпки; mats — по кругу"""
    B.add(nm + '_fill', K.HQ['raw_lathe']([(R, 0.0), (R * 0.5, 0.05), (0.0, 0.07)], 24, 'Z', None, None, False, False), fill_mat, nd)
    B.it.parts[-1].data.transform(Matrix.Translation(c))
    groups = {}
    for k in range(9):
        r = r0 * rnd.uniform(0.85, 1.15)
        a = TAU * (k + rnd.uniform(-0.15, 0.15)) / 7
        rr = (R - r * 0.95) if k < 7 else R * 0.22
        b_ = K2.chunk(r, rnd, squash=0.8, jitter=0.2)
        geo.move(b_, Vector((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2] + (0.03 if k < 7 else 0.11))))
        m_ = mats[k % len(mats)]
        groups.setdefault(m_.name, (m_, []))[1].append(b_)
    for k, (m_, bms) in groups.items():
        B.add('%s_%s' % (nm, k), K.merge(*bms), m_, nd, smooth=False)


# ---------- свой рельеф ----------
def add_bump(m, hfn, k=1.0, strength=0.6, dist=0.002):
    """прибавить к рельефу материала свой узор hfn(nt, p) → высота 0..1 (p — оси модели)"""
    nt = m.node_tree
    g = nt.nodes['TOON']
    bn = g.inputs['Normal'].links[0].from_node if g.inputs['Normal'].is_linked else None
    if bn is None or bn.bl_idname != 'ShaderNodeBump':
        bn = nt.nodes.new('ShaderNodeBump')
        bn.inputs['Strength'].default_value = strength
        bn.inputs['Distance'].default_value = dist
        nt.links.new(bn.outputs['Normal'], g.inputs['Normal'])
    p = texco(nt, toon.SPACE).outputs['Object']
    h = fm(nt, 'MULTIPLY', hfn(nt, p), k)
    hin = bn.inputs['Height']
    if hin.is_linked:
        h = fm(nt, 'ADD', hin.links[0].from_socket, h)
    nt.links.new(h, hin)
    return m


# ---------- узоры нодами ----------
def rings_extra(scale=34.0, amt=0.28, col='#7E6A4E', heart='#6A563E'):
    """годичные кольца торца бревна: в своих осях детали (X — ось бревна), кольца с лёгким искажением, тёмная
    сердцевина и одна радиальная трещина"""
    def ex(nt, p, n, c):
        q = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, q)
        r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', y, y), fm(nt, 'MULTIPLY', z, z)))
        w = noise(nt, q, 9.0, 2.0, (3.0, 1.0, 2.0))
        rr = fm(nt, 'ADD', r, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', w, 0.5), 0.02))
        ring = maprange(nt, fm(nt, 'SINE', fm(nt, 'MULTIPLY', rr, scale * TAU)), 0.35, 0.95, 0.0, 1.0)
        c = mixc(nt, fm(nt, 'MULTIPLY', ring, amt), c, hx(col))
        hm = maprange(nt, r, 0.012, 0.03, 1.0, 0.0)
        c = mixc(nt, fm(nt, 'MULTIPLY', hm, 0.6), c, hx(heart))
        ang = fm(nt, 'ARCTAN2', z, y)
        crack = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', ang, 0.9)), 0.0, 0.05, 1.0, 0.0),
                   maprange(nt, r, 0.02, 0.05, 0.0, 1.0))
        return mixc(nt, fm(nt, 'MULTIPLY', crack, 0.7), c, hx('#4A3C2C'))
    return ex


def coil_h(period=0.05):
    """витки каната на барабане (ось барабана — X модели): высота 0..1"""
    def h(nt, p):
        x = sepxyz(nt, p)[0]
        return maprange(nt, fm(nt, 'SINE', fm(nt, 'MULTIPLY', x, TAU / period)), -1.0, 1.0, 0.0, 1.0)
    return h


def coil_extra(period=0.05, amt=0.45, col='#5A4A30'):
    """тёмные щели между витками каната"""
    hf = coil_h(period)

    def ex(nt, p, n, c):
        g = maprange(nt, hf(nt, p), 0.0, 0.35, 1.0, 0.0)
        return mixc(nt, fm(nt, 'MULTIPLY', g, amt), c, hx(col))
    return ex


def diamond_h(cell=0.05, plane='XY'):
    """рифлёный лист «чечевичка»: в каждой клетке cell × cell — продолговатый выступ по диагонали, соседние клетки
    повёрнуты (ёлочка); высота 0..1"""
    def h(nt, p):
        a_, b_, cz = sepxyz(nt, p)
        if plane == 'XZ':
            b_ = cz
        u = fm(nt, 'DIVIDE', a_, cell)
        v = fm(nt, 'DIVIDE', b_, cell)
        par = fm(nt, 'FLOORED_MODULO', fm(nt, 'ADD', fm(nt, 'FLOOR', u), fm(nt, 'FLOOR', v)), 2.0)
        sg = fm(nt, 'SUBTRACT', 1.0, fm(nt, 'MULTIPLY', par, 2.0))
        fu = fm(nt, 'SUBTRACT', fm(nt, 'FRACT', u), 0.5)
        fv = fm(nt, 'SUBTRACT', fm(nt, 'FRACT', v), 0.5)
        a = fm(nt, 'MULTIPLY', fm(nt, 'ADD', fu, fm(nt, 'MULTIPLY', fv, sg)), 0.7071)
        b = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', fu, fm(nt, 'MULTIPLY', fv, sg)), 0.7071)
        la = maprange(nt, fm(nt, 'ABSOLUTE', a), 0.22, 0.32, 1.0, 0.0)
        lb = maprange(nt, fm(nt, 'ABSOLUTE', b), 0.04, 0.09, 1.0, 0.0)
        return fm(nt, 'MULTIPLY', la, lb)
    return h


def diamond_extra(cell=0.05, amt=0.35, col='#C8CDD2', plane='XY'):
    """светлые затёртые верхушки «чечевичек»"""
    hf = diamond_h(cell, plane)

    def ex(nt, p, n, c):
        return mixc(nt, fm(nt, 'MULTIPLY', hf(nt, p), amt), c, hx(col))
    return ex


def box_mask(nt, a, b, a0, a1, b0, b1, soft=0.003):
    """1 внутри прямоугольника [a0, a1] × [b0, b1] (a, b — сокеты координат)"""
    m1 = fm(nt, 'MULTIPLY', maprange(nt, a, a0 - soft, a0 + soft, 0.0, 1.0), maprange(nt, a, a1 - soft, a1 + soft, 1.0, 0.0))
    m2 = fm(nt, 'MULTIPLY', maprange(nt, b, b0 - soft, b0 + soft, 0.0, 1.0), maprange(nt, b, b1 - soft, b1 + soft, 1.0, 0.0))
    return fm(nt, 'MULTIPLY', m1, m2)


def stencil_battery(cx, cz, s, y_face, col='#26282B', amt=0.88, rough=True):
    """знак «батарея» краской по трафарету на грани, смотрящей в −Y (плоскость XZ у y_face): корпус-рамка, две
    клеммы, «+» и «−»; края рваные (трафарет и баллончик), только на передней грани (по нормали)"""
    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        a = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', x, cx), s)
        b = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', z, cz), s)
        sf = 0.01
        outer = box_mask(nt, a, b, -0.5, 0.5, -0.3, 0.3, sf)
        inner = box_mask(nt, a, b, -0.4, 0.4, -0.2, 0.2, sf)
        frame = fm(nt, 'SUBTRACT', outer, inner, clamp=True)
        t1 = box_mask(nt, a, b, -0.36, -0.2, 0.3, 0.4, sf)
        t2 = box_mask(nt, a, b, 0.2, 0.36, 0.3, 0.4, sf)
        plus = fm(nt, 'MAXIMUM', box_mask(nt, a, b, -0.34, -0.14, -0.035, 0.035, sf),
                  box_mask(nt, a, b, -0.275, -0.205, -0.1, 0.1, sf))
        minus = box_mask(nt, a, b, 0.14, 0.34, -0.035, 0.035, sf)
        m_ = fm(nt, 'MAXIMUM', fm(nt, 'MAXIMUM', frame, fm(nt, 'MAXIMUM', t1, t2)), fm(nt, 'MAXIMUM', plus, minus))
        nrm = sepxyz(nt, texco(nt, toon.SPACE).outputs['Normal'])[1]
        face = maprange(nt, nrm, -0.6, -0.8, 0.0, 1.0)
        m_ = fm(nt, 'MULTIPLY', m_, face)
        if rough:
            wear = maprange(nt, noise(nt, p, 22.0, 2.0, (5.0, 1.0, 3.0)), 0.3, 0.42, 0.35, 1.0)
            m_ = fm(nt, 'MULTIPLY', m_, wear)
        return mixc(nt, fm(nt, 'MULTIPLY', m_, amt), c, hx(col))
    return ex


def stripes_extra(axis, period, duty, col, amt=1.0, a_rng=None, b_rng=None, angle=45.0):
    """косые полосы (жёлто-чёрная разметка) краской в текстуре: в плоскости, где axis — длинная ось"""
    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        u = {'X': x, 'Y': y, 'Z': z}[axis[0]]
        v = {'X': x, 'Y': y, 'Z': z}[axis[1]]
        t = math.tan(math.radians(angle))
        s = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', u, fm(nt, 'MULTIPLY', v, t)), period))
        m_ = maprange(nt, s, duty - 0.02, duty + 0.02, 1.0, 0.0)
        if a_rng:
            m_ = fm(nt, 'MULTIPLY', m_, box_mask(nt, u, v, a_rng[0], a_rng[1], b_rng[0], b_rng[1], 0.004))
        return mixc(nt, fm(nt, 'MULTIPLY', m_, amt), c, hx(col))
    return ex


def depth_extra(z0, z1, col='#0B0A09', amt=0.96):
    """темнеет в глубину: от z1 (как есть) к z0 (почти чёрное) — стенки ствола шахты"""
    def ex(nt, p, n, c):
        z = sepxyz(nt, p)[2]
        return mixc(nt, maprange(nt, z, z0, z1, amt, 0.0), c, hx(col))
    return ex


# ---------- стальная решётка (ур. 2–3) ----------
def angle_bm(L, w, t):
    """уголок вдоль X: полки w × t, обушок — в (0, 0), полки идут в +Y и +Z"""
    sec = [(0, 0), (w, 0), (w, t), (t, t), (t, w), (0, w)]
    bm = bmesh.new()
    geo.layers(bm)
    ends = [[bm.verts.new((x, y, z)) for y, z in sec] for x in (-L / 2, L / 2)]
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new((ends[0][i], ends[0][j], ends[1][j], ends[1][i]))
    bm.faces.new(ends[0])
    bm.faces.new(ends[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def leg_angle(B, nm, p0, p1, inward, w, t, mat, nd='base', seed=1):
    """нога башни — уголок обушком наружу; inward — (ix, iy): куда от ноги смотрит середина башни (±1, ±1);
    низ срезан по высоте p0"""
    p0, p1 = Vector(p0), Vector(p1)
    x = (p1 - p0).normalized()
    y = Vector((inward[0], 0, 0))
    y = (y - x * y.dot(x)).normalized()
    z = Vector((0, inward[1], 0))
    z = z - x * z.dot(x)
    z = (z - y * z.dot(y)).normalized()
    M = Matrix((x, y, z)).transposed().to_4x4()         # может быть левым — сетку ставим сами, кадр — отдельно
    M.translation = (p0 + p1) / 2
    bm = angle_bm((p1 - p0).length, w, t)
    bm.transform(M)
    bm.normal_update()
    if bm.calc_volume(signed=True) < 0:                 # кадр левый: сетка вывернулась — вернуть лицо наружу
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    clay = bm.faces.layers.int.get('cull')
    for f in bm.faces:                                  # торцы закрыты плитами и стыками — в выгрузку не идут
        if clay and len(f.verts) == 6:
            f[clay] = 1
    F, _ = SH.beam_frame(tuple(p0), tuple(p1))
    F = F @ Matrix.Translation((random.Random(seed).uniform(-2, 2), 0, 0))
    return add_framed(B, nm, bm, F, mat, nd)


def corr_wall(x0, x1, z0, z1, side, at, period=0.14, height=0.03):
    """стенка из профлиста, рёбра вертикально: side — 'S', 'N' (x0…x1 — по X, плоскость y = at), 'E', 'W' (x0…x1 — по Y,
    плоскость x = at); лицо наружу, рёбра выступают наружу"""
    bm = SH.bm_corrugated(x1 - x0, z1 - z0, period, height, ny=1, lip=0.0)          # XY, лицо +Z, рёбра вдоль Y
    bm.transform(Matrix.Rotation(math.radians(90), 4, 'X'))                         # Y→Z, лицо → −Y (юг)
    yaw = {'S': 0, 'E': 90, 'N': 180, 'W': -90}[side]
    c = (x0 + x1) / 2
    pos = {'S': (c, at, z0), 'N': (c, at, z0), 'E': (at, c, z0), 'W': (at, c, z0)}[side]
    bm.transform(Matrix.Translation(pos) @ Matrix.Rotation(math.radians(yaw), 4, 'Z'))
    return bm


def hexbolts(pts, n, r=0.018, h=0.014):
    """головки болтов-шестигранников в точках pts, оси — по нормали n"""
    out = []
    n = Vector(n).normalized()
    for p in pts:
        p = Vector(p)
        out.append(IT.bm_sweep([p, p + n * h], r, seg=6, cap0=False, cap1=True))
    return K.merge(*out)


def polar_extra(fn):
    """узор в своих полярных осях детали (X — ось вращения): fn(nt, r, ang, c) → c"""
    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, texco(nt, None).outputs['Object'])
        r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', y, y), fm(nt, 'MULTIPLY', z, z)))
        return fn(nt, r, fm(nt, 'ARCTAN2', z, y), c)
    return ex


def warn_sign(nm='warn_bolt'):
    """знак «высокое напряжение»: жёлтый треугольник с чёрной каймой и молнией (картинка 256², облупленный край)"""
    c = IT.Canvas(256, 256)
    import numpy as np
    u, v = c.u, c.v

    def tri(cu, cv, h):                             # треугольник вершиной вверх, расстояние до сторон
        a = cv - h / 3 - v
        s3 = math.sqrt(3) / 2
        b = (v - cv) * 0.5 + (u - cu) * s3 - h / 3
        d = (v - cv) * 0.5 - (u - cu) * s3 - h / 3
        return np.maximum(np.maximum(a, b), d)
    wear = 1 - 0.85 * c.noise_mask(9, 4, 0.8, 0.04)
    c._put(c._aa(tri(0.5, 0.42, 0.84)) * wear, '#1E1F22')
    c._put(c._aa(tri(0.5, 0.42, 0.66)) * wear, '#F0B41E')
    for pts in ([(0.54, 0.62), (0.45, 0.42), (0.55, 0.42), (0.47, 0.23)],):
        c.line(pts, 0.055, '#1E1F22')
    return c.image(nm)


def decal_extra(img, origin, au, av, w, h, axis):
    """картинка img краской на грани (ось, знак) = axis; координаты — в осях модели"""
    def ex(nt, p, n, c):
        d = vm(nt, 'SUBTRACT', p, tuple(origin))
        u = fm(nt, 'DIVIDE', vm(nt, 'DOT_PRODUCT', d, tuple(au)), w)
        v = fm(nt, 'DIVIDE', vm(nt, 'DOT_PRODUCT', d, tuple(av)), h)
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image, t.interpolation, t.extension = img, 'Linear', 'CLIP'
        nt.links.new(combxyz(nt, u, v, 0.0), t.inputs['Vector'])
        g = sepxyz(nt, nt.nodes.new('ShaderNodeNewGeometry').outputs['Normal'])[axis[0]]
        a = fm(nt, 'MULTIPLY', t.outputs['Alpha'], maprange(nt, fm(nt, 'MULTIPLY', g, axis[1]), 0.5, 0.7, 0.0, 1.0))
        return mixc(nt, a, c, t.outputs['Color'])
    return ex


def rust_at(zs, band=0.18, col='#865030', amt=0.9, scale=4.0):
    """ржавчина пятнами только у высот zs (узлы фермы, пятки ног)"""
    def ex(nt, p, n, c):
        z = sepxyz(nt, p)[2]
        m_ = None
        for z0 in zs:
            k = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, z0)), band * 0.4, band, 1.0, 0.0)
            m_ = k if m_ is None else fm(nt, 'MAXIMUM', m_, k)
        br = maprange(nt, noise(nt, p, scale, 3.0, (3.0, 1.0, 7.0)), 0.53, 0.6, 0.0, 1.0)
        tone = mixc(nt, maprange(nt, noise(nt, p, 24.0, 2.0, (1.0, 5.0, 2.0)), 0.4, 0.6, 0.0, 1.0), hx(col), hx('#5E3C28'))
        return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', m_, br), amt), c, tone)
    return ex


def streaks(zs, length=0.7, col='#8C7A66', amt=0.5, scale=7.0):
    """подтёки вниз от швов на высотах zs: узкие вертикальные полосы, тают к низу"""
    def ex(nt, p, n, c):
        z = sepxyz(nt, p)[2]
        st = maprange(nt, noise(nt, p, scale, 2.0, (4.0, 2.0, 9.0), stretch=(1.0, 1.0, 0.05)), 0.56, 0.68, 0.0, 1.0)
        m_ = None
        for z0 in zs:
            d = fm(nt, 'SUBTRACT', z0, z)
            k = fm(nt, 'MULTIPLY', maprange(nt, d, 0.0, 0.01, 0.0, 1.0), maprange(nt, d, 0.05, length, 1.0, 0.0))
            m_ = k if m_ is None else fm(nt, 'MAXIMUM', m_, k)
        return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', st, m_), amt), c, hx(col))
    return ex


def corr_quad(a0, a1, b0, b1, n_out, waves, height=0.035):
    """профлист-трапеция: низ a0→a1, верх b0→b1, рёбра снизу вверх, waves волн, выступ наружу по n_out"""
    a0, a1, b0, b1, n = (Vector(v) for v in (a0, a1, b0, b1, n_out))
    us, hs = [], []
    for i in range(waves):
        for f, h in ((0.0, 0.0), (0.32, 0.0), (0.46, height), (0.86, height)):
            us.append((i + f) / waves)
            hs.append(h)
    us.append(1.0)
    hs.append(0.0)
    bm = bmesh.new()
    elay, _ = geo.layers(bm)
    lo = [bm.verts.new(a0.lerp(a1, u) + n * h) for u, h in zip(us, hs)]
    hi = [bm.verts.new(b0.lerp(b1, u) + n * h) for u, h in zip(us, hs)]
    for i in range(len(us) - 1):
        f = bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]))
        f.normal_update()
        if f.normal.dot(n) < 0:
            f.normal_flip()
    return bm


def cart_tub(L, W0, W1, H, t=0.03, taper=0.08):
    """кузов вагонетки (длина — по Y): низ W0, верх W1, торцы чуть наклонены, стенка t, внутри дно; начало — центр дна"""
    bm = bmesh.new()
    geo.layers(bm)

    def ring(w, l, z):
        return [bm.verts.new((sx * w / 2, sy * l / 2, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    r = [ring(W0, L - 2 * taper, 0.0), ring(W1, L, H), ring(W1 - 2 * t, L - 2 * t, H), ring(W0 - 2 * t, L - 2 * taper - 2 * t, t)]
    for a, b in zip(r, r[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(r[0])))
    bm.faces.new(r[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def miner_emblem(nm='miner_emblem', col='#3D4247'):
    """горный знак: скрещённые молот и кирка краской по трафарету (картинка 256²)"""
    c = IT.Canvas(256, 256)
    c.line([(0.22, 0.14), (0.71, 0.76)], 0.085, col)                   # рукоять молота
    c.line([(0.59, 0.86), (0.83, 0.67)], 0.18, col)                    # боёк
    c.line([(0.78, 0.14), (0.29, 0.76)], 0.085, col)                   # рукоять кирки
    pts = [(0.07, 0.6), (0.15, 0.71), (0.28, 0.78), (0.4, 0.86), (0.52, 0.92)]
    for (a, b), w in zip(zip(pts, pts[1:]), (0.06, 0.11, 0.11, 0.06)):
        c.line([a, b], w, col)
    c.a[..., 3] *= 1 - 0.75 * c.noise_mask(11, 8, 0.74, 0.06)
    return c.image(nm)

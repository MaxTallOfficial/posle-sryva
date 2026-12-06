# Общий набор для предметов P2 потока 2 (пакеты items_p2a … items_p2f): короткие записи материалов тиров
# (Каталог 1.3: 2 — светлая сталь и бирюзовая ткань; 2+ — тёмная легированная сталь с побежалостью, резина шины;
# 3 — тёмный титан с сине-фиолетовым отливом, вольфрам, оранжевый паракорд), детали с вырезами (плоские пластины
# с настоящими дырами), обмотки, болты, светящиеся материалы, которые днём не горят белым.
# Над lib/items_p1.py (сцена, стиль D: фактура lib/tiles × наши пятна) и lib/items_s2.py (учёт, выгрузка).
#
# Подключение в build-скрипте пакета:
#   from lib import items_p2 as Q;  Q.setup();  m = Q.steel('AxeBlade', edge=('Y', -0.17, -0.15)) …;
#   Q.finish(HERE, 'items_p2a', ORDER)
#
# Свечение (стекло, ячейки, светодиоды, кольца): цвет материала (идёт в атлас) — ВЫКЛЮЧЕННОЕ состояние; вход Emit
# тун-шейдера — цвет «горит» × k (не белый, k ≈ 0,4–0,6), в .glb — отдельный материал с картой <атлас>_emit
# (items_s2.export_group(glow=…)), сила свечения задаётся при выгрузке (GLOW_STRENGTH); игра меняет силу по
# состоянию. Так значок днём показывает слабый цветной отсвет, а не белое пятно.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from . import geo, items_s2 as IT, items_p1 as K
from .nodes import hx, fm, mixc, maprange, noise, sepxyz, texco

rad = math.radians
STOW_R = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, -1))).to_euler()     # оси stow — как у tools_t1 / items_p1a
BLADE_R = (0.0, math.pi, 0.0)                                         # оси blade / tip / head: +Z glTF — куда бьёт
GLOW_STRENGTH = 2.0
M, gen, worn, T, rot, box, tube, ring, lathe = K.M, K.gen, K.worn, K.T, K.rot, K.box, K.tube, K.ring, K.lathe
_C = {}


SEG_SMALL, SEG_BIG, BIG_R = 24, 32, 0.022     # правило качества 2026-12-06: круглое без лесенки на значке 256 px
_ORIG = {}


def _round_patch():
    """на время сборки пакета P2: сегменты круглого — не меньше 24 (крупное, r ≥ 22 мм, — 32), фаски коробок —
    в 2 сегмента. Намеренно гранёное (seg ≤ 6: болты, кристаллы, гранёные наконечники, тонкие провода) не трогаем.
    Подменяются функции модулей только в этом процессе Blender; файлы items_s2 / geo не меняются."""
    if not _ORIG:
        _ORIG.update(lathe=geo.bm_lathe, sweep=IT.bm_sweep, torus=geo.bm_torus, cbox=IT.bm_cbox)

    def seg_for(seg, r):
        if seg <= 6:
            return seg
        return max(seg, SEG_BIG if r >= BIG_R else SEG_SMALL)

    def lathe(profile, seg=24, axis='Z', mats=None, edges=None, cap0=True, cap1=True):
        r = max(p[0] for p in profile)
        return _ORIG['lathe'](profile, seg_for(seg, r), axis, mats, edges, cap0, cap1)

    def sweep(pts, rx, ry=None, seg=8, *a, **kw):
        rr = max(rx) if isinstance(rx, (list, tuple)) else rx
        if seg > 6 or rr >= 0.008:
            seg = seg_for(max(seg, 8), rr)
        return _ORIG['sweep'](pts, rx, ry, seg, *a, **kw)

    def torus(R, r, seg=24, rseg=8, *a, **kw):
        return _ORIG['torus'](R, r, max(seg, SEG_BIG if R >= 0.03 else SEG_SMALL), max(rseg, 8 if r >= 0.012 else 6),
                              *a, **kw)

    def cbox(size, r, center=(0, 0, 0)):
        bm = _ORIG['cbox'](size, r * 0.5, center)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.3], offset=r * 0.5, segments=1,
                        affect='EDGES', profile=0.5, clamp_overlap=True)
        return bm
    geo.bm_lathe, IT.bm_sweep, geo.bm_torus, IT.bm_cbox = lathe, sweep, torus, cbox


def setup():
    K.setup()
    _C.clear()
    _round_patch()


def finish(here, name, order):
    K.finish(here, name, order)


# ======================================================================================================
# ---------- узоры (extra для worn: (nt, p, n, c) → c) ----------
def _coord(nt, p, axis):
    x, y, z = sepxyz(nt, p)
    if axis.startswith('abs'):
        return fm(nt, 'ABSOLUTE', {'X': x, 'Y': y, 'Z': z}[axis[3]])
    if axis.startswith('-'):
        return fm(nt, 'MULTIPLY', {'X': x, 'Y': y, 'Z': z}[axis[1]], -1.0)
    return {'X': x, 'Y': y, 'Z': z}[axis]


def edge_strip(axis, e0, e1, col='#D3D5D0', amt=1.0):
    """светлая заточенная полоса: 1 у координаты e0, 0 у e1"""
    def f(nt, p, n, c):
        return mixc(nt, maprange(nt, _coord(nt, p, axis), e1, e0, 0.0, amt), c, hx(col))
    return f


def temper(axis, e0, e1, bright=True):
    """цвета побежалости у кромки легированной стали: e0 — кромка, e1 — где побежалость кончается.
    От e1 к кромке: соломенный → синий → (светлая заточка)"""
    def f(nt, p, n, c):
        s = _coord(nt, p, axis)
        t = maprange(nt, s, e1, e0, 0.0, 1.0)
        wob = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 14.0, 2.0, (3, 1, 2)), 0.5), 0.25)
        t = fm(nt, 'ADD', t, wob)
        c = mixc(nt, maprange(nt, t, 0.05, 0.30, 0.0, 0.85), c, hx('#B89A52'))
        c = mixc(nt, maprange(nt, t, 0.38, 0.62, 0.0, 1.0), c, hx('#3E5FB8'))
        if bright:
            c = mixc(nt, maprange(nt, t, 0.90, 1.0, 0.0, 1.0), c, hx('#C9CCD2'))
        return c
    return f


def sheen(seed=0.0, amt=0.5):
    """отлив титана: крупные сине-фиолетовые и синие пятна"""
    def f(nt, p, n, c):
        c = mixc(nt, maprange(nt, noise(nt, p, 5.0, 2.0, (seed, 1, 2)), 0.42, 0.62, 0.0, amt), c, hx('#5B568E'))
        return mixc(nt, maprange(nt, noise(nt, p, 6.0, 2.0, (seed + 4, 3, 1)), 0.55, 0.70, 0.0, amt * 0.8), c,
                    hx('#3C6690'))
    return f


def turns(axis='Z', pitch=0.012, groove='#000000', amt=0.45, slant=1.0):
    """витки обмотки вокруг оси: тёмные бороздки между витками"""
    ax = {'Z': 'Z', 'Y': 'Y', 'X': 'X'}[axis]

    def f(nt, p, n, c):
        h = _coord(nt, p, ax)
        a = K.angle(nt, p, ax)
        s = fm(nt, 'ADD', fm(nt, 'DIVIDE', h, pitch), fm(nt, 'MULTIPLY', a, slant / (2 * math.pi)))
        d = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', s), 0.5))
        return mixc(nt, maprange(nt, d, 0.36, 0.48, 0.0, amt), c, hx(groove))
    return f


def tread(axis='Z', pitch=0.022):
    """протектор шины на резине: поперечные бороздки-«ёлочка» и трещины"""
    def f(nt, p, n, c):
        h = _coord(nt, p, axis)
        a = K.angle(nt, p, axis)
        s = fm(nt, 'ADD', fm(nt, 'DIVIDE', h, pitch), fm(nt, 'MULTIPLY', fm(nt, 'ABSOLUTE', fm(nt, 'SINE', a)), 0.6))
        d = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', s), 0.5))
        c = mixc(nt, maprange(nt, d, 0.30, 0.42, 0.0, 0.7), c, hx('#111214'))
        return K.spots(nt, p, c, '#4A4C50', 0.5, 16.0, 7.0, thr=0.62)
    return f


def chain(*fs):
    def f(nt, p, n, c):
        for g in fs:
            if g is not None:
                c = g(nt, p, n, c)
        return c
    return f


def rust(amt=0.45, scale=11.0, seed=0.0, col='#76492E', thr=0.62):
    return lambda nt, p, n, c: K.rust_spots(nt, p, c, amt, scale, seed, col, thr=thr)


def spots(col, amt=0.45, scale=10.0, seed=0.0, thr=0.6):
    return lambda nt, p, n, c: K.spots(nt, p, c, col, amt, scale, seed, thr=thr)


# ======================================================================================================
# ---------- материалы (с кэшем по имени: один материал на пакет) ----------
def _cache(name, fn):
    if name not in _C:
        _C[name] = fn()
    return _C[name]


def brushed(nt, p, n, c, amt=0.18, axis='Z'):
    """металл: продольные риски и затёртости (крупно, без ряби)"""
    st = {'X': (0.05, 1, 1), 'Y': (1, 0.05, 1), 'Z': (1, 1, 0.05)}[axis]
    s1 = noise(nt, p, 90.0, 1.0, (3, 3, 3), stretch=st)
    c = mixc(nt, maprange(nt, s1, 0.35, 0.65, -amt, amt), c, hx('#FFFFFF'))
    return c


def weave(pitch=0.004, amt=0.35):
    """ткань: переплетение нитей (полотно) — тёмные бороздки по двум направлениям"""
    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        a = fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, z), pitch / math.pi)))
        b = fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'DIVIDE', fm(nt, 'ADD', y, z), pitch / math.pi)))
        m = fm(nt, 'MULTIPLY', fm(nt, 'MINIMUM', a, b), 1.0)
        return mixc(nt, maprange(nt, m, 0.15, 0.0, 0.0, amt), c, hx('#000000'))
    return f


def metal(name, base, tile='steel_dull', sat=0.2, gloss=0.4, seed=0.0, nscale=12.0, extra=None, width=0.12,
          edge=0.45, fade=0.15, keep=(0.10, 0.06), bump=0.6, contrast=1.35, axis="Z"):
    ex = chain(lambda nt, p, n, c: brushed(nt, p, n, c, 0.12, axis), extra)
    return _cache(name, lambda: M(name, gen(base, tile, sat=sat, width=width, keep=keep, edge=edge, bump=bump,
                                            contrast=contrast),
                                  build=worn(base, nscale=nscale, seed=seed, fade_amt=fade, extra=ex), gloss=gloss))


def steel(name='Steel2', base='#B5B9BB', extra=None, seed=1.0, gloss=0.5):
    """тир 2: светлая фабричная сталь"""
    return metal(name, base, sat=0.15, gloss=gloss, seed=seed, extra=chain(spots('#8E9294', 0.35, 9.0, seed), extra))


def dark_steel(name='SteelDark', base='#3D4146', extra=None, seed=2.0, gloss=0.35):
    """щёки, болты, коробки: тёмная сталь"""
    return metal(name, base, sat=0.2, gloss=gloss, seed=seed, extra=extra)


def alloy(name, extra=None, base='#3A3E45', seed=3.0):
    """тир 2+: легированная сталь — тёмная, побежалость задаётся extra=temper(...)"""
    return metal(name, base, sat=0.25, gloss=0.45, seed=seed, extra=extra, keep=(0.08, 0.05))


def titanium(name, extra=None, base='#4A4E5B', seed=4.0):
    """тир 3: тёмный титан с сине-фиолетовым отливом"""
    return metal(name, base, sat=0.2, gloss=0.55, seed=seed, extra=chain(sheen(seed), extra), keep=(0.12, 0.08))


def graphite(name='Graphite', base='#2F3237', extra=None, seed=5.0):
    return metal(name, base, tile='plastic_graphite', sat=0.2, gloss=0.3, seed=seed, extra=extra)


def tungsten(name='Tungsten', seed=6.0):
    return metal(name, '#2A2B2E', sat=0.1, gloss=0.25, seed=seed, extra=spots('#46484C', 0.4, 30.0, seed))


def rubber(name='TireRubber', axis='Z', pitch=0.022, seed=7.0):
    return _cache(name, lambda: M(name, gen('#2A2C30', 'rubber_black', sat=0.2, width=0.08, edge=0.35, bump=0.7, contrast=2.2),
                                  build=worn('#2A2C30', nscale=14.0, seed=seed, fade_amt=0.25,
                                             extra=tread(axis, pitch)), gloss=0.15))


def cloth_wrap(name='WrapTurq', base='#1FA79B', axis='Z', pitch=0.014, seed=8.0):
    """тир 2: бирюзовая тканевая обмотка (лохматится — светлые пятна)"""
    return _cache(name, lambda: M(name, gen(base, 'plaster_limewash', sat=0.0, width=0.06, edge=0.3, bump=0.7,
                                            keep=(0.05, 0.05), contrast=2.0),
                                  build=worn(base, nscale=16.0, seed=seed, fade_amt=0.25,
                                             extra=chain(turns(axis, pitch, '#0B3B38', 0.5),
                                                         spots('#7FCFC4', 0.35, 26.0, seed, 0.66)))))


def paracord(name='Paracord', base='#EC7424', axis='Z', pitch=0.008, seed=9.0):
    """тир 3: оранжевый паракорд (выгорает пятнами)"""
    return _cache(name, lambda: M(name, gen(base, 'plaster_limewash', sat=0.0, width=0.05, edge=0.3, bump=0.8,
                                            keep=(0.05, 0.05), contrast=2.0),
                                  build=worn(base, nscale=14.0, seed=seed, fade_amt=0.2,
                                             extra=chain(turns(axis, pitch, '#5A2A0C', 0.55),
                                                         spots('#F2A468', 0.4, 9.0, seed, 0.62)))))


def wood(name, base='#D3B88E', length=0.5, tile='wood_bleached', extra=None, seed=10.0, axis='Z'):
    return _cache(name, lambda: M(name, K.wood(base, length=min(length, 0.3), tile=tile, contrast=1.4, sat=0.7, axis=axis),
                                  build=worn(base, edge_thr=0.55, nscale=8.0, seed=seed, fade_amt=0.2, extra=extra)))


def plastic(name, base, seed=11.0, tile='plastic_ivory', gloss=0.4, extra=None, sat=0.0):
    return _cache(name, lambda: M(name, gen(base, tile, sat=sat, width=0.10, keep=(0.06, 0.05), edge=0.5, bump=0.5,
                                            contrast=2.0),
                                  build=worn(base, nscale=7.0, seed=seed, fade_amt=0.3, extra=extra), gloss=gloss))


def paint(name, base, seed=12.0, extra=None, peel='#3E3C3A', gloss=0.25):
    return _cache(name, lambda: M(name, gen(base, 'paint_khaki_chipped', sat=0.0, width=0.14, keep=(0.06, 0.05),
                                            edge=0.4, bump=0.5, contrast=1.8),
                                  build=worn(base, edge_thr=0.45, nscale=10.0, seed=seed, fade_amt=0.3, extra=extra,
                                             peel=dict(thr=0.64, scale=14.0, col=hx(peel), rim=0.25)), gloss=gloss))


def cloth(name, base, seed=13.0, extra=None):
    return _cache(name, lambda: M(name, gen(base, 'plaster_limewash', sat=0.0, width=0.08, edge=0.3, bump=0.7,
                                            keep=(0.06, 0.05), contrast=2.0),
                                  build=worn(base, nscale=8.0, seed=seed, fade_amt=0.3,
                                             extra=chain(weave(), extra))))


def copper(name='Copper', seed=14.0):
    return metal(name, '#C4733A', sat=0.0, gloss=0.55, seed=seed, nscale=40.0, width=0.06, edge=0.5)


def brass(name='Brass2', seed=15.0):
    return metal(name, '#C9963F', sat=0.0, gloss=0.6, seed=seed, nscale=40.0, width=0.05, edge=0.5)


def gold(name='Gold', seed=16.0):
    return metal(name, '#E0B040', sat=0.0, gloss=0.7, seed=seed, nscale=40.0, width=0.05, edge=0.5)


def flat(name, col):
    return _cache(name, lambda: K.flat(name, col))


def glow(name, off='#1D2A33', on='#8FD3F2', k=0.5, hi=None, mask=None, gloss=0.8):
    """светящаяся часть: цвет — выключенное состояние (в атлас), Emit — on × k (карта свечения).
    hi — блик на выключенном стекле (цвет), mask(nt, p) → 0..1 — где горит (по умолчанию везде)."""
    def build(nt, g):
        p = texco(nt, None).outputs['Object']
        c = hx(off)
        if hi:
            c = mixc(nt, maprange(nt, noise(nt, p, 3.0, 1.0, (1, 2, 3)), 0.45, 0.7, 0.0, 0.5), c, hx(hi))
        onc = tuple(x * k for x in hx(on)[:3]) + (1.0,)
        em = onc if mask is None else mixc(nt, mask(nt, p), (0, 0, 0, 1), onc)
        if isinstance(em, tuple):
            g.inputs['Emit'].default_value = em
        else:
            nt.links.new(em, g.inputs['Emit'])
        g.inputs['EmitStrength'].default_value = 0.0
        return c
    return _cache(name, lambda: M(name, dict(kind='own'), build=build, gloss=gloss))


# ======================================================================================================
# ---------- формы ----------
def cyl(r, a, b, axis='Z', seg=10, at=(0, 0, 0), r2=None, cap0=True, cap1=True, mats=None):
    """цилиндр (конус при r2) вдоль оси axis от координаты a до b, ось проходит через at (две другие координаты)"""
    bm = geo.bm_lathe([(r, a), (r if r2 is None else r2, b)], seg=seg, axis=axis, cap0=cap0, cap1=cap1, mats=mats)
    d = list(at)
    d[{'X': 0, 'Y': 1, 'Z': 2}[axis]] = 0.0
    IT.xf(bm, T(*d))
    return bm


def lathe_at(profile, axis='Z', seg=12, at=(0, 0, 0), mats=None, cap0=True, cap1=True):
    """тело вращения: profile [(радиус, координата по оси)], ось через at"""
    bm = geo.bm_lathe(profile, seg=seg, axis=axis, mats=mats, cap0=cap0, cap1=cap1)
    d = list(at)
    d[{'X': 0, 'Y': 1, 'Z': 2}[axis]] = 0.0
    IT.xf(bm, T(*d))
    return bm


def prism_holes(outer, holes=(), t=0.004, axis='X', off=0.0):
    """плоская деталь толщиной 2t по контуру outer [(a, b)] с настоящими дырами holes [[(a, b)…]…] — облегчение
    тира 3. axis — нормаль лица ('X': точки (y, z)); бока помечены «кромкой»."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    ai = {'X': 0, 'Y': 1, 'Z': 2}[axis]
    rest = [i for i in range(3) if i != ai]

    def P(a, b, h):
        co = [0.0, 0.0, 0.0]
        co[rest[0]], co[rest[1]], co[ai] = a, b, h
        return Vector(co)
    loops = [list(outer)] + [list(h) for h in holes]
    flatp = [q for lp in loops for q in lp]
    tris = tessellate_polygon([[Vector((a, b, 0)) for a, b in lp] for lp in loops])
    top = [bm.verts.new(P(a, b, off + t)) for a, b in flatp]
    bot = [bm.verts.new(P(a, b, off - t)) for a, b in flatp]
    for i, j, k in tris:
        bm.faces.new((top[i], top[j], top[k]))
        bm.faces.new((bot[k], bot[j], bot[i]))
    s = 0
    for lp in loops:
        n = len(lp)
        for i in range(n):
            a, b = s + i, s + (i + 1) % n
            f = bm.faces.new((bot[a], bot[b], top[b], top[a]))
            f[elay] = 1.0
        s += n
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # лицо — по +axis сверху: recalc мог развернуть всё целиком (вогнутые контуры) — проверяем по верхней грани
    return bm


def circle(ca, cb, r, n=10, sx=1.0, sy=1.0, a0=0.0):
    """контур-окружность (для дыр): точки (a, b)"""
    return [(ca + r * sx * math.cos(a0 + 2 * math.pi * i / n), cb + r * sy * math.sin(a0 + 2 * math.pi * i / n))
            for i in range(n)]


def hexbolt(it, at, axis='X', r=0.0055, h=0.005, nd='Details', m=None, name='Bolt', seg=6):
    bm = geo.bm_cyl(r, h, seg, axis=axis)
    IT.xf(bm, T(*at))
    return it.part(name, bm, m or dark_steel('BoltSteel', '#5C6064'), nd, uvw=0.4)


def bolt_pair(it, at, axis='X', half=0.016, **kw):
    """болт насквозь: головка с одной стороны и гайка с другой (по оси axis на ±half от at)"""
    i = {'X': 0, 'Y': 1, 'Z': 2}[axis]
    for s in (-1, 1):
        q = list(at)
        q[i] += s * half
        hexbolt(it, tuple(q), axis, **kw)


def wrap(it, nd, a, b, r, m, axis='Z', at=(0, 0, 0), seg=10, step=0.003, name='Wrap', rx=None):
    """обмотка (ткань, паракорд, резина) поверх рукояти радиуса r: цилиндр r + step со скошенными краями;
    витки — в текстуре материала (turns). rx — эллипс (rx по X при оси Z)."""
    R = r + step
    sg = 1 if b > a else -1
    prof = [(r, a)]
    n = max(2, int(abs(b - a) / 0.011))            # витки — настоящим рельефом (рисунок читается на значке)
    for i in range(n + 1):
        t = a + sg * step * 0.8 + (b - a - sg * step * 1.6) * i / n
        prof.append((R if i % 2 == 0 else R + step * 0.45, t))
    prof.append((r, b))
    bm = geo.bm_lathe(prof, seg=seg, axis=axis, cap0=False, cap1=False)
    if rx:
        k = (rx + step) / R
        for v in bm.verts:
            if axis == 'Z':
                v.co.x *= k
            elif axis == 'Y':
                v.co.x *= k
    d = list(at)
    d[{'X': 0, 'Y': 1, 'Z': 2}[axis]] = 0.0
    IT.xf(bm, T(*d))
    return it.part(name, bm, m, nd, uvw=1.0)


def board(z0, z1, w0, w1, t0, t1=None, r=0.004, yoff=0.0):
    """доска-рукоять (прямоугольник с фаской) вдоль Z: ширина по Y w0→w1, толщина по X t0→t1"""
    t1 = t0 if t1 is None else t1
    bm = IT.bm_cbox((1.0, 1.0, 1.0), r * 2)
    for v in bm.verts:
        s = v.co.z + 0.5
        v.co = Vector((v.co.x * (t0 + (t1 - t0) * s), v.co.y * (w0 + (w1 - w0) * s) + yoff, z0 + (z1 - z0) * s))
    return bm


def oval_haft(z0, z1, rx0, ry0, rx1=None, ry1=None, n=4, seg=10, cap0=True, cap1=True, bulge=0.0):
    """овальная рукоять вдоль Z; bulge — утолщение-«пятка» на верхнем конце (доля)"""
    rx1 = rx0 if rx1 is None else rx1
    ry1 = ry0 if ry1 is None else ry1
    zs = [z0 + (z1 - z0) * i / (n - 1) for i in range(n)]
    rx = [rx0 + (rx1 - rx0) * i / (n - 1) for i in range(n)]
    ry = [ry0 + (ry1 - ry0) * i / (n - 1) for i in range(n)]
    if bulge:
        rx[-2] *= 1 + bulge * 0.5
        ry[-2] *= 1 + bulge * 0.5
        rx[-1] *= 1 + bulge
        ry[-1] *= 1 + bulge
    return tube([(0, 0, z) for z in zs], rx, ry, seg=seg, up=(1, 0, 0), cap0=cap0, cap1=cap1)


def head_nodes(it, z_break, z_head, head_y=0.0):
    """узлы поломки инструментов: haft_b (grip_r), haft_a (точка излома), head (центр головы), Details"""
    it.node('haft_b', (0, 0, 0))
    it.node('haft_a', (0, 0, z_break))
    it.node('head', (0, head_y, z_head))
    it.node('Details')


def rounded(poly, r=0.004, n=3):
    """скруглить углы контура [(a, b)] дугами по n точек (силуэт без «коробок»)"""
    out = []
    m = len(poly)
    for i in range(m):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % m])
        d0, d1 = (p0 - p1), (p2 - p1)
        l0, l1 = d0.length, d1.length
        rr = min(r, l0 * 0.45, l1 * 0.45)
        if rr < 1e-5 or l0 < 1e-6 or l1 < 1e-6:
            out.append(tuple(p1))
            continue
        a, b = p1 + d0.normalized() * rr, p1 + d1.normalized() * rr
        for k in range(n + 1):
            t = k / n
            q = a * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + b * t * t
            out.append((q.x, q.y))
    return out


def side(poly, half_t, r=0.004, n=3, inset=None, edge_ratio=0.65, holes=None):
    """деталь оружия по боковому силуэту (плоскость YZ, толщина по X): скруглённый контур, края со скосом;
    holes — сквозные окна (тогда без скоса: prism_holes)"""
    pr = rounded(poly, r, n) if r else list(poly)
    if holes:
        return prism_holes(pr, [rounded(h, min(r, 0.003), 2) for h in holes], half_t)
    ins = inset if inset is not None else min(0.004, half_t * 0.6)
    return IT.bm_slab(pr, half_t * edge_ratio, ins, lambda a, b: half_t)

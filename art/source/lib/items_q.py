# Правила качества предметов (решение пользователя 2026-12-06, круг переделки): круглое — 64 грани, мелочь
# меньше 1 см — 16; фаски коробок — 2 сегмента; материалы с рисунком, который читается на значке 256 px.
# Новый модуль поверх lib/items_p1.py и lib/items_p2.py — их файлы не меняются: patch_round() подменяет функции
# сеток только в текущем процессе Blender (как items_p2._round_patch, но с новыми числами).
#
# Подключение (после K.setup() / Q.setup()):
#   from lib import items_q as R;  R.patch_round()
#   M_X = R.steel('Name', '#B5B9BB', axis='Z')   …   R.wood('Haft', '#C9A878', axis='Z')
import bpy, bmesh, math
from mathutils import Vector, Matrix
from . import geo, items_s2 as IT, items_p1 as K
from .nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz

SEG, SEG_TINY, TINY_R = 64, 16, 0.005
_ORIG = {}


def seg_for(seg, r):
    if r < TINY_R:
        return max(seg, SEG_TINY)
    return max(seg, SEG)


def patch_round():
    """круглое: lathe / torus / disc при seg > 6 и sweep при seg > 4 → 64 (радиус < 5 мм → 16, < 2 мм → 8);
    намеренно гранёное (гайки seg ≤ 6, брусья и ленты seg ≤ 4) не трогаем.
    Коробки IT.bm_cbox — фаска в 2 сегмента."""
    if not _ORIG:
        try:
            from . import items_p2 as Q2
            src = Q2._ORIG
        except Exception:
            src = {}
        _ORIG.update(lathe=src.get('lathe', geo.bm_lathe), sweep=src.get('sweep', IT.bm_sweep),
                     torus=src.get('torus', geo.bm_torus), cbox=src.get('cbox', IT.bm_cbox), disc=K.disc)
        # items_p2 мог подменить раньше — его подмены не используем: берём исходники
        if geo.bm_lathe.__module__ == geo.__name__:
            _ORIG['lathe'] = geo.bm_lathe
        if IT.bm_sweep.__module__ == IT.__name__:
            _ORIG['sweep'] = IT.bm_sweep
        if geo.bm_torus.__module__ == geo.__name__:
            _ORIG['torus'] = geo.bm_torus
        if IT.bm_cbox.__module__ == IT.__name__:
            _ORIG['cbox'] = IT.bm_cbox

    def lathe(profile, seg=24, axis='Z', mats=None, edges=None, cap0=True, cap1=True):
        r = max(p[0] for p in profile)
        if seg > 6:
            seg = seg_for(seg, r)
        return _ORIG['lathe'](profile, seg, axis, mats, edges, cap0, cap1)

    def sweep(pts, rx, ry=None, seg=8, *a, **kw):
        rr = max(rx) if isinstance(rx, (list, tuple)) else rx
        if ry is not None:
            rr = max(rr, max(ry) if isinstance(ry, (list, tuple)) else ry)
        if seg > 4:                    # seg ≤ 4 — намеренно гранёное (брусья кирок, плоские ленты)
            seg = 8 if rr < 0.002 else seg_for(seg, rr)
        return _ORIG['sweep'](pts, rx, ry, seg, *a, **kw)

    def torus(R, r, seg=24, rseg=8, *a, **kw):
        if seg > 6:
            seg = seg_for(seg, R)
        # сечение кольца (проволока, верёвка, валик): чем тоньше, тем меньше граней — на значке это 1–4 px
        rseg = max(rseg, 4 if r < 0.002 else 6 if r < 0.004 else 8 if r < 0.008 else 12)
        return _ORIG['torus'](R, r, seg, rseg, *a, **kw)

    def cbox(size, r, center=(0, 0, 0)):
        bm = _ORIG['cbox'](size, r * 0.5, center)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.3], offset=r * 0.5, segments=1,
                        affect='EDGES', profile=0.5, clamp_overlap=True)
        return bm

    def disc(r, z, seg, up=True, dome=0.0, axis='Z', cx=0.0, cy=0.0):
        return _ORIG['disc'](r, z, seg_for(seg, r) if seg > 6 else seg, up, dome, axis, cx, cy)
    geo.bm_lathe, IT.bm_sweep, geo.bm_torus, IT.bm_cbox, K.disc = lathe, sweep, torus, cbox, disc


# ======================================================================================================
# ---------- узоры (extra: (nt, p, n, c) → c) ----------
def chain(*fs):
    fs = [f for f in fs if f]

    def f(nt, p, n, c):
        for g in fs:
            c = g(nt, p, n, c)
        return c
    return f


def _ax(nt, p, axis):
    x, y, z = sepxyz(nt, p)
    return {'X': x, 'Y': y, 'Z': z}[axis]


def brushed(axis='Z', amt=0.22, scale=70.0):
    """шлифовка: продольные светлые и тёмные риски вдоль оси (крупные, читаются на значке)"""
    st = {'X': (0.04, 1, 1), 'Y': (1, 0.04, 1), 'Z': (1, 1, 0.04)}[axis]

    def f(nt, p, n, c):
        s = noise(nt, p, scale, 2.0, (3, 3, 3), stretch=st)
        c = mixc(nt, maprange(nt, s, 0.5, 0.75, 0.0, amt), c, hx('#FFFFFF'))
        return mixc(nt, maprange(nt, s, 0.45, 0.25, 0.0, amt * 0.9), c, hx('#20242A'))
    return f


def scratches(scale=22.0, amt=0.6, col='#F2F4F4', seed=0.0):
    """царапины: тонкие светлые штрихи по краям ячеек Вороного (редкие, крупные)"""
    def f(nt, p, n, c):
        v = nt.nodes.new('ShaderNodeTexVoronoi')
        v.feature = 'DISTANCE_TO_EDGE'
        v.inputs['Scale'].default_value = scale
        mp = nt.nodes.new('ShaderNodeMapping')
        nt.links.new(p, mp.inputs['Vector'])
        mp.inputs['Location'].default_value = (seed, seed * 0.7, 0.3)
        mp.inputs['Scale'].default_value = (1.0, 1.0, 0.35)
        nt.links.new(mp.outputs[0], v.inputs['Vector'])
        line = maprange(nt, v.outputs['Distance'], 0.025, 0.0, 0.0, 1.0)
        reg = maprange(nt, noise(nt, p, 6.0, 1.0, (seed + 2, 1, 4)), 0.5, 0.6, 0.0, amt)
        return mixc(nt, fm(nt, 'MULTIPLY', line, reg), c, hx(col))
    return f


def hl_band(axis='Z', a0=-0.85, a1=-0.45, amt=0.45, col='#FFFFFF'):
    """блик в текстуре на теле вращения: вертикальная полоса слева спереди (как у стекла)"""
    def f(nt, p, n, c):
        ang = K.angle(nt, p, axis)
        side = side_mask(nt, axis)
        return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', K.band(nt, ang, a0, a1, 0.12), amt), side), c, hx(col))
    return f


def side_mask(nt, axis='Z'):
    """1 на боковых гранях тела вращения, 0 на торцах (нормаль вдоль оси) — блик не ложится клином на крышку"""
    nn = sepxyz(nt, texco(nt, None).outputs['Normal'])[{'X': 0, 'Y': 1, 'Z': 2}[axis]]
    return maprange(nt, fm(nt, 'ABSOLUTE', nn), 0.75, 0.45, 0.0, 1.0)


def ribs(n=24, amt=0.3, axis='Z', col='#000000'):
    """продольные рёбра-накатка на теле вращения (n штук по кругу), только на боку"""
    def f(nt, p, nn, c):
        ang = K.angle(nt, p, axis)
        r = fm(nt, 'COSINE', fm(nt, 'MULTIPLY', ang, float(n)))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, r, -0.3, -0.9, 0.0, amt), side_mask(nt, axis)), c, hx(col))
        return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, r, 0.6, 0.95, 0.0, amt * 0.6), side_mask(nt, axis)), c,
                    hx('#FFFFFF'))
    return f


def grain(axis='Z', scale=45.0, amt=0.55, col='#4A3220', warp=0.6):
    """волокна дерева: тёмные вытянутые прожилки вдоль оси, с изгибом"""
    st = {'X': (0.06, 1, 1), 'Y': (1, 0.06, 1), 'Z': (1, 1, 0.06)}[axis]

    def f(nt, p, n, c):
        s = noise(nt, p, scale, 3.0, (1, 2, 3), stretch=st)
        line = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'MULTIPLY', s, 7.0)), 0.5))
        c = mixc(nt, maprange(nt, line, 0.15, 0.03, 0.0, min(1.0, amt * 1.3)), c, hx(col))
        knot = noise(nt, p, 9.0, 1.0, (7, 1, 5))
        return mixc(nt, maprange(nt, knot, 0.70, 0.74, 0.0, amt * 0.7), c, hx(col))
    return f


def weave(pitch=0.005, amt=0.45, col='#000000'):
    """переплетение ткани: бороздки по двум направлениям (шаг pitch, м)"""
    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        a = fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, z), pitch / math.pi)))
        b = fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'DIVIDE', fm(nt, 'ADD', y, fm(nt, 'MULTIPLY', z, -1.0)),
                                                     pitch / math.pi)))
        m = fm(nt, 'MINIMUM', a, b)
        dark = mixc(nt, 1.0, c, (0.45, 0.43, 0.40, 1), 'MULTIPLY') if col == '#000000' else hx(col)
        return mixc(nt, maprange(nt, m, 0.25, 0.0, 0.0, amt), c, dark)
    return f


def turns(axis='Z', pitch=0.010, amt=0.5, col='#101010', slant=1.0):
    """витки обмотки / нити вокруг оси"""
    def f(nt, p, n, c):
        h = _ax(nt, p, axis)
        a = K.angle(nt, p, axis)
        s = fm(nt, 'ADD', fm(nt, 'DIVIDE', h, pitch), fm(nt, 'MULTIPLY', a, slant / (2 * math.pi)))
        d = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', s), 0.5))
        return mixc(nt, maprange(nt, d, 0.34, 0.48, 0.0, amt), c, hx(col))
    return f


def stipple(scale=260.0, amt=0.25, col='#000000'):
    """фактура полимера: мелкое зерно (точки)"""
    def f(nt, p, n, c):
        s = noise(nt, p, scale, 1.0, (5, 5, 5))
        c = mixc(nt, maprange(nt, s, 0.56, 0.68, 0.0, amt * 0.6), c, hx(col))
        return mixc(nt, maprange(nt, s, 0.42, 0.32, 0.0, amt * 0.25), c, hx('#FFFFFF'))
    return f


def spots(col, amt=0.5, scale=8.0, seed=0.0, thr=0.6, soft=0.04):
    def f(nt, p, n, c):
        return K.spots(nt, p, c, col, amt, scale, seed, thr, soft)
    return f


def rust(amt=0.6, scale=9.0, seed=0.0, col='#8A5232', thr=0.64):
    def f(nt, p, n, c):
        return K.rust_spots(nt, p, c, amt, scale, seed, col, thr)
    return f


def chips(col='#3A3634', scale=9.0, seed=0.0, thr=0.66, amt=1.0):
    """сколы краски / эмали крупными пятнами с тёмным краем"""
    def f(nt, p, n, c):
        s = noise(nt, p, scale, 2.0, (seed + 1.3, seed * 0.9 + 2, 0.5))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, s, thr - 0.03, thr, 0.0, 0.5), amt), c,
                 mixc(nt, 1.0, c, (0.62, 0.6, 0.58, 1), 'MULTIPLY'))
        return mixc(nt, maprange(nt, s, thr, thr + 0.01, 0.0, amt), c, hx(col))
    return f


# ======================================================================================================
# ---------- материалы ----------
_C = {}


def reset():
    _C.clear()


def _m(name, fn):
    if name not in _C or _C[name].name != name:
        _C[name] = fn()
    return _C[name]


def steel(name, base='#B8BCBE', axis='Z', seed=0.0, gloss=0.5, extra=None, rust_amt=0.0, width=0.10,
          contrast=1.0, hl=None, edge=0.6, scratch=False):
    """сталь / жесть / алюминий: чистая основа + продольные риски шлифовки + светлые кромки + тёмные щели
    (+ блик полосой на телах вращения, ржавчина, царапины). Фактура metal_cast_grey — редкие поры, без мрамора."""
    ex = chain(brushed(axis, 0.28, 38.0), scratches(seed=seed, amt=0.35) if scratch else None,
               rust(rust_amt, 10.0, seed) if rust_amt else None, hl_band(axis, amt=0.5) if hl else None, extra)
    return _m(name, lambda: K.M(name, K.gen(base, 'steel_dull', sat=0.0, width=0.5,
                                            keep=(0.08, 0.05), edge=edge, bump=0.15, contrast=contrast * 0.5,
                                            edge_col='#F4F6F6'),
                                build=K.worn(base, nscale=9.0, seed=seed, fade_amt=0.10, fine_amt=0.1, extra=ex),
                                gloss=gloss))


def dark_metal(name, base='#3C4146', axis='Z', seed=0.0, gloss=0.4, extra=None):
    """воронёная / тёмная сталь: потёртости светлым по кромкам и рискам"""
    ex = chain(brushed(axis, 0.22, 38.0), extra)
    return _m(name, lambda: K.M(name, K.gen(base, 'steel_dull', sat=0.0, width=0.5, keep=(0.08, 0.05),
                                            edge=0.9, bump=0.2, contrast=0.7, edge_col='#9EA6AE', edge_r=0.0025),
                                build=K.worn(base, nscale=9.0, seed=seed, fade_amt=0.1, fine_amt=0.2, extra=ex),
                                gloss=gloss))


def wood(name, base='#C9A878', axis='Z', length=0.25, seed=0.0, extra=None, tile='wood_bleached', grain_scale=45.0):
    ex = chain(grain(axis, grain_scale), extra)
    return _m(name, lambda: K.M(name, K.wood(base, length=length, tile=tile, contrast=2.0, sat=0.8, axis=axis),
                                build=K.worn(base, edge_thr=0.55, nscale=8.0, seed=seed, fade_amt=0.2, extra=ex)))


def cloth(name, base, pitch=0.006, seed=0.0, extra=None, width=0.18, tile='linen_weave'):
    ex = chain(weave(pitch, 0.5), extra)
    return _m(name, lambda: K.M(name, K.gen(base, tile, sat=0.0, width=width, keep=(0.06, 0.05), edge=0.25,
                                            bump=0.9, contrast=0.9),
                                build=K.worn(base, nscale=7.0, seed=seed, fade_amt=0.25, extra=ex), gloss=0.1))


def plastic(name, base, seed=0.0, gloss=0.45, extra=None, tile='plastic_ivory', grain_amt=0.22):
    """полимер: ровная основа с мелким зерном (stipple), светлые кромки; облачная фактура plastic_ivory
    заменена на спокойную (тёмный пластик — plastic_graphite), иначе на значке — пятна"""
    ex = chain(stipple(amt=grain_amt), extra)
    tile = 'plastic_graphite' if tile == 'plastic_graphite' else 'steel_dull'
    return _m(name, lambda: K.M(name, K.gen(base, tile, sat=0.0, width=0.5, keep=(0.06, 0.05), edge=0.55,
                                            bump=0.3, contrast=0.3),
                                build=K.worn(base, nscale=7.0, seed=seed, fade_amt=0.25, extra=ex), gloss=gloss))


def rubber(name, base='#2C2E32', seed=0.0, extra=None):
    ex = chain(stipple(180.0, 0.3, '#000000'), extra)
    return _m(name, lambda: K.M(name, K.gen(base, 'rubber_black', sat=0.2, width=0.06, edge=0.4, bump=0.7,
                                            contrast=2.2),
                                build=K.worn(base, nscale=12.0, seed=seed, fade_amt=0.25, extra=ex), gloss=0.15))


def enamel(name, base, under='#2E2C2A', seed=0.0, extra=None, gloss=0.6):
    """эмаль / краска по металлу: блестит, крупные сколы до тёмного железа"""
    ex = chain(chips(under, 8.0, seed), extra)
    return _m(name, lambda: K.M(name, K.gen(base, 'paint_khaki_chipped', sat=0.0, width=0.30, keep=(0.06, 0.05),
                                            edge=0.45, bump=0.3, contrast=0.8),
                                build=K.worn(base, nscale=8.0, seed=seed, fade_amt=0.2, extra=ex), gloss=gloss))


def glass(name, body, fill_fn=None, level=None, hl='#FFFFFF', extra=None, axis='Z', rim=None):
    """стекло: тело (или содержимое ниже level), вертикальный блик слева спереди и узкий справа; rim — светлый
    тонкий край стекла по краям силуэта (по нормали)"""
    def build(nt, g):
        p = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, p)
        hh = {'X': x, 'Y': y, 'Z': z}[axis]
        c = hx(body)
        if fill_fn is not None:
            c = mixc(nt, maprange(nt, hh, level + 0.002, level - 0.002, 0.0, 1.0), c, fill_fn(nt, p))
        if extra:
            c = extra(nt, p, c)
        ang = K.angle(nt, p, axis)
        sd = side_mask(nt, axis)
        c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', K.band(nt, ang, -0.85, -0.50, 0.05), 0.65), sd), c, hx(hl))
        c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', K.band(nt, ang, 0.95, 1.08, 0.03), 0.4), sd), c, hx(hl))
        return c
    return _m(name, lambda: K.M(name, dict(kind='own'), build=build, gloss=0.9))


def patch_q_materials():
    """items_p2 (Q): металл и дерево тиров — с читаемым рисунком (литая фактура, риски, царапины; волокна).
    Подменяет Q.metal / Q.wood в этом процессе; остальные материалы Q (обмотки, резина, паракорд) — как есть."""
    from . import items_p2 as Q
    orig = _ORIG.setdefault('qmetal', Q.metal)

    def metal(name, base, tile='steel_dull', sat=0.2, gloss=0.4, seed=0.0, nscale=12.0, extra=None, width=0.12,
              edge=0.45, fade=0.15, keep=(0.10, 0.06), bump=0.6, contrast=1.35, axis='Z'):
        if tile in ('rubber_black', 'stone_flint', 'plastic_graphite', 'rust_iron', 'bark_deadwood'):
            # не металл (резина, камень, плата) или чугун с ржавчиной — прежний материал Q с усиленным рисунком
            return orig(name, base, tile, sat, gloss, seed, nscale, extra, min(width, 0.15), edge, fade, keep, bump,
                        max(contrast, 1.6), axis)
        if tile == 'plastic_ivory':                 # эмаль по металлу
            return Q._cache(name, lambda: enamel(name, base, seed=seed, extra=extra, gloss=gloss))
        h = base.lstrip('#')
        lum = sum(int(h[i:i + 2], 16) for i in (0, 2, 4)) / 765.0
        if lum < 0.35:
            return Q._cache(name, lambda: dark_metal(name, base, axis=axis, seed=seed, gloss=gloss, extra=extra))
        return Q._cache(name, lambda: steel(name, base, axis=axis, seed=seed, gloss=gloss, extra=extra,
                                            width=min(width, 0.08)))

    def wood_(name, base='#D3B88E', length=0.5, tile='wood_bleached', extra=None, seed=10.0, axis='Z'):
        return Q._cache(name, lambda: wood(name, base, axis=axis, length=min(length, 0.3), seed=seed, extra=extra,
                                           tile=tile, grain_scale=28.0))

    def plastic_(name, base, seed=11.0, tile='plastic_ivory', gloss=0.4, extra=None, sat=0.0):
        return Q._cache(name, lambda: plastic(name, base, seed, gloss=gloss, extra=extra, tile=tile))

    def cloth_(name, base, seed=13.0, extra=None):
        return Q._cache(name, lambda: cloth(name, base, seed=seed, extra=extra, width=0.12, pitch=0.005))
    Q.metal, Q.wood, Q.plastic, Q.cloth = metal, wood_, plastic_, cloth_


# ---------- фактуры Gemini второй волны (2026-12-06): эмаль со сколами, жесть, картон, матовое стекло, янтарь,
# пенька, кожа, камуфляж. Плитки квадратные бесшовные (1024²) — записи в look.ASPECT не нужны. ----------
def tile_mat(name, base, tile, width, sat=0.0, contrast=1.0, extra=None, seed=0.0, gloss=0.4, edge=0.4, bump=0.4,
             keep=(0.06, 0.05), edge_col=None, fade=0.15, tseed=0.0, **kw):
    """материал «фактура × наш цвет»: рисунок плитки tile (ширина картинки width м), перекрашенный в base;
    seed — пятна износа, tseed — сдвиг самой плитки"""
    spec = K.gen(base, tile, sat=sat, width=width, keep=keep, edge=edge, bump=bump, contrast=contrast, seed=tseed,
                 **kw)
    if edge_col:
        spec['edge_col'] = edge_col
    return _m(name, lambda: K.M(name, spec, build=K.worn(base, nscale=8.0, seed=seed, fade_amt=fade, extra=extra),
                                gloss=gloss))


def enamel_t(name, base, seed=0.0, extra=None, gloss=0.55, width=0.35, sat=0.6, contrast=1.0, tseed=0.0):
    """эмаль по металлу — фактура enamel_chipped: ровная эмаль и редкие крупные сколы до тёмного железа с ржавой
    каймой (без мелкой ряби процедурных сколов). tseed — сдвиг плитки (увести скол с лицевой стороны)"""
    return tile_mat(name, base, 'enamel_chipped', width, sat=sat, contrast=contrast, extra=extra, seed=seed,
                    gloss=gloss, edge=0.45, bump=0.3, tseed=tseed)


def tin(name, base='#C4C5BF', axis='Z', seed=0.0, extra=None, hl=True, rust_amt=0.0, width=0.16):
    """жесть — фактура tin_plate: вмятины, следы прокатки, редкие точки ржавчины; блик полосой на телах вращения"""
    ex = chain(hl_band(axis, amt=0.5) if hl else None, rust(rust_amt, 10.0, seed) if rust_amt else None, extra)
    return tile_mat(name, base, 'tin_plate', width, sat=0.3, contrast=2.2, extra=ex, seed=seed, gloss=0.5, edge=0.6,
                    bump=0.4, edge_col='#F4F6F6')


def cardboard(name, base='#EDE8DC', seed=0.0, extra=None, width=0.10, sat=0.0, along='X', contrast=2.0):
    """картон — фактура cardboard: гофра полосами, заломы, надрывы верхнего слоя"""
    return tile_mat(name, base, 'cardboard', width, sat=sat, contrast=contrast, extra=extra, seed=seed, gloss=0.1,
                    edge=0.3, bump=0.6, along=along)


def rope(name, base='#C8B48A', seed=0.0, width=0.025, extra=None):
    """пенька, бечёвка — фактура rope_hemp: скрученные пряди"""
    return tile_mat(name, base, 'rope_hemp', width, sat=0.5, contrast=1.2, extra=extra, seed=seed, gloss=0.1,
                    edge=0.2, bump=0.9)


def leather(name, base='#6C4B35', seed=0.0, width=0.14, extra=None):
    """кожа — фактура leather_brown: потёртости светлее, складки"""
    return tile_mat(name, base, 'leather_brown', width, sat=0.8, contrast=2.0, extra=extra, seed=seed, gloss=0.35,
                    edge=0.45, bump=0.5)


def camo(name, base='#7E7557', seed=0.0, width=0.40, extra=None):
    """камуфляжная ткань — фактура fabric_camo как есть (пятна — рисунок ткани, не износ) + переплетение"""
    return tile_mat(name, base, 'fabric_camo', width, sat=1.0, contrast=1.0, extra=chain(weave(0.005, 0.3), extra),
                    seed=seed, gloss=0.1, edge=0.25, bump=0.6, keep=None)


def glass_t(name, body, tile='glass_frosted', width=0.10, sat=0.0, contrast=2.0, fill_fn=None, level=None,
            hl='#FFFFFF', extra=None, axis='Z'):
    """стекло с рисунком плитки (glass_frosted — матовое, plastic_amber — янтарное): тело, жидкость ниже level,
    блики (блик отличается от тела оттенком — остаётся как есть, без фактуры)"""
    def build(nt, g):
        p = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, p)
        hh = {'X': x, 'Y': y, 'Z': z}[axis]
        c = hx(body)
        if fill_fn is not None:
            c = mixc(nt, maprange(nt, hh, level + 0.002, level - 0.002, 0.0, 1.0), c, fill_fn(nt, p))
        if extra:
            c = extra(nt, p, c)
        ang = K.angle(nt, p, axis)
        sd = side_mask(nt, axis)
        c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', K.band(nt, ang, -0.85, -0.50, 0.05), 0.65), sd), c, hx(hl))
        c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', K.band(nt, ang, 0.95, 1.08, 0.03), 0.4), sd), c, hx(hl))
        return c
    spec = K.gen(body, tile, sat=sat, width=width, contrast=contrast, edge=0.2, bump=0.15, cav=0.2)
    return _m(name, lambda: K.M(name, spec, build=build, gloss=0.9))

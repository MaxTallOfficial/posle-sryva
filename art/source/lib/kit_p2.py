# Набор потока 1 для построек P2 (поверх build_kit и kit_p1; их не меняем): палитра эпох «крепко»,
# «трофейное», «ладно» (дюраль, легированная сталь с побежалостью, жёлто-чёрная разметка ГО, белый пластик,
# солнечная панель, медная сетка), частые формы (жёлто-чёрная полоса, ряд заклёпок, штурвал гермолюка,
# солнечная панель, решётка из прутков, ящики с ручками) и выгрузка в art/export.
#
# Подключение в сборке (после K.reset()):
#   from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2
#   K2.install()                # ключи kit_p1 и свои в K.PAL
#   m = K.mats('dural', 'alloy', …)
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix
from . import build_kit as K, kit_p1 as KP, items_s2 as IT, geo

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = '/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2'

# имя: (фактура, базовый цвет, насыщенность фактуры, ширина фактуры, м; износ; доп. к spec) — как K.PAL
PAL_P2 = {
    # тёмная сталь проката: ржавчина приглушённая (правило потока P2), а не яркая рыжая из P0
    'steel_d':  ('steel_dull',        '#4A4F55', 0.2, 0.7, dict(under='#56493E', fade='#585D63',
                                                                   peel=dict(thr=0.72, scale=1.4, col='#5E4C40')), {}),
    # дюраль на заклёпках: светлый, чуть голубоватый, блестит
    'dural':    ('steel_dull',        '#CDD2D5', 0.15, 0.9, dict(under='#A2A8AC', fade='#DCE0E2'), {}),
    # легированная сталь: тёмная, пятна побежалости (сине-фиолетовые), приглушённые
    'alloy':    ('steel_dull',        '#3A3E46', 0.22, 0.6, dict(under='#4A4660', fade='#464B54',
                                                                   peel=dict(thr=0.7, scale=1.2, col='#4E5C82')), {}),
    'hz_y':     ('paint_khaki_chipped', '#E8B41E', 0.1, 0.5, dict(under='#6A6458', fade='#F0C440'), {}),
    'hz_k':     ('plastic_graphite',  '#222327', 0.25, 0.5, dict(under='#34363A', fade='#2E3034'), {}),
    'white_p':  ('plastic_ivory',     '#EEEDE6', 0.2, 0.7, dict(under='#C2BEB4', fade='#F6F5F0'), {}),
    'solar':    ('plastic_graphite',  '#1E2C4C', 0.15, 0.4, dict(under='#22304E', fade='#2A3A5E'), {}),
    'copper_m': ('steel_dull',        '#C8763E', 0.1, 0.4, dict(under='#5E8C7A', fade='#D88A52'), {}),
    'olive':    ('paint_khaki_chipped', '#5C6640', 0.2, 0.6, dict(under='#4A5034', fade='#6A7450'), {}),
    'ti':       ('steel_dull',        '#3A3D46', 0.2, 0.6, dict(under='#2E2C3A', fade='#464A55',
                                                                   peel=dict(thr=0.7, scale=1.1, col='#4A4E78')), {}),
    'orange':   ('paint_khaki_chipped', '#E2681E', 0.1, 0.6, dict(under='#6A5A4A', fade='#EC8040'), {}),
    'concrete': ('plaster_limewash',  '#B4B0A6', 0.3, 1.4, dict(under='#96928A', fade='#C4C0B6'), {}),
}


# грязь и выгорание по ключам: дюраль и белый пластик «ладно» — чище, чем общая палитра (K.mat: грязь 0,7)
CLEAN = {'dural': (0.25, 0.4), 'white_p': (0.12, 0.3), 'solar': (0.15, 0.3), 'ti': (0.4, 0.5)}


def mat(key, name=None, emit=None):
    """как K.mat, но для ключей из CLEAN — своя доля грязи и выгорания"""
    if key not in CLEAN:
        return K.mat(key, name=name, emit=emit)
    from .toon import toon_mat, worn
    from .nodes import hx
    from . import look
    tile, base, sat, width, w, sp = K.PAL[key]
    name = name or 'B_' + key
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]
    if K.HQ.get('contrast') and 'contrast' not in sp:          # режим качества build_kit.hq(): рисунок ярче
        sp = dict(sp, contrast=K.HQ['contrast'])
    spec = K.gen(base, tile, sat=sat, width=width, **sp)
    K.SPEC[name] = spec
    look.set_model(K.SPEC)
    sd = (hash(name) % 97) * 0.37
    peel = w.get('peel')
    if peel:
        peel = dict(peel)
        peel['col'] = hx(peel['col'])
    dirt, fade = CLEAN[key]
    b = worn(hx(base), hx(w['under']), hx(w['fade']), hx(K.DIRT), 0.0, 0.45, seed=sd, nscale=0.9,
             fade_amt=fade, dirt_amt=dirt, peel=peel)
    m = toon_mat(name, build=b, gloss=0.0, rim=0.0)
    if emit:
        g = m.node_tree.nodes['TOON']
        g.inputs['Emit'].default_value = hx(emit[0]) if isinstance(emit[0], str) else emit[0]
        g.inputs['EmitStrength'].default_value = emit[1]
    return m


def mats(*keys):
    return {k: mat(k) for k in keys}


def _seg_for(r, seg):
    if seg is None:
        seg = 8
    if r >= 0.08:
        return max(seg, 32)
    if r >= 0.03:
        return max(seg, 24)
    return max(seg, 12)


def _patch():
    """правила качества 2026-12-06: круглое — не меньше 32 сегментов (мелкое 24), гладкое затенение.
    Патч живёт только в текущем запуске скрипта (модули lib перезагружаются каждым скриптом)."""
    if getattr(K, '_p2_patched', False):
        return
    K._p2_patched = True
    _cyl, _disc, _tube, _log = K.cyl, K.disc, K.tube, K.log
    _lathe, _torus, _gcyl, _ico = geo.bm_lathe, geo.bm_torus, geo.bm_cyl, geo.bm_ico

    def cyl(p0, p1, r, seg=12, cap=True):
        return _cyl(p0, p1, r, _seg_for(r, seg), cap)

    def disc(c, r, t, axis='Y', seg=20):
        return _disc(c, r, t, axis, _seg_for(r, seg))

    def tube(pts, r, seg=8, cap=True, up=(0, 0, 1), mats=None):
        return _tube(pts, r, _seg_for(r, seg), cap, up, mats)

    def log(p0, p1, r, seed=1, seg=8, wobble=0.08):
        return _log(p0, p1, r, seed, max(seg, 20), wobble)

    def lathe(profile, seg=24, axis='Z', mats=None, edges=None, cap0=True, cap1=True):
        if seg >= 8:
            seg = _seg_for(max(abs(p[0]) for p in profile), seg)
        return _lathe(profile, seg, axis, mats, edges, cap0, cap1)

    def torus(R, r, seg=24, rseg=8, arc=360.0, flat=1.0, a0=0.0):
        k = arc / 360.0
        seg = max(seg, int(round(_seg_for(R, seg) * k))) if seg >= 6 else seg
        return _torus(R, r, seg, max(rseg, 8 if r >= 0.03 else 6), arc, flat, a0)

    def gcyl(r, h, seg=16, axis='Z'):
        return _gcyl(r, h, _seg_for(r, seg), axis)

    def ico(r, sub=2, squash=1.0):
        return _ico(r, max(sub, 2) if r >= 0.08 else sub, squash)

    K.cyl, K.disc, K.tube, K.log = cyl, disc, tube, log
    geo.bm_lathe, geo.bm_torus, geo.bm_cyl, geo.bm_ico = lathe, torus, gcyl, ico
    _add = K.Building.add

    def add(self, nm, bm, mats_, nd='base', uvw=1.0, smooth=True, **props):
        if smooth:                                    # авто-сглаживание 30°: острые рёбра — жёсткие
            lim = math.radians(30)
            for e in bm.edges:
                if not e.is_manifold or e.calc_face_angle(0.0) > lim:
                    e.smooth = False
        return _add(self, nm, bm, mats_, nd, uvw=uvw, smooth=smooth, **props)

    K.Building.add = add


def corr_roof(x0, x1, yf, yb, zf, zb, period=0.19, height=0.04):
    """профлист с рёбрами геометрией (двусторонний: снизу — перевёрнутая копия), скат от yf/zf к yb/zb"""
    from . import shelter as SH
    import bmesh as _bm
    ang = math.atan2(zf - zb, yb - yf)
    L = math.hypot(yb - yf, zf - zb)
    top = SH.bm_corrugated(x1 - x0, L, period, height, ny=2, lip=0.0)
    bot = SH.bm_corrugated(x1 - x0, L, period, height, ny=2, lip=0.0)
    _bm.ops.reverse_faces(bot, faces=bot.faces[:])
    geo.move(bot, Vector((0, 0, -0.008)))
    bm = K.merge(top, bot)
    M = Matrix.Translation(((x0 + x1) / 2, yf, zf)) @ Matrix.Rotation(-ang, 4, 'X')
    return IT.xf(bm, M)


def install():
    _patch()
    KP.install()
    for k, v in PAL_P2.items():
        K.PAL.setdefault(k, v)


# круг качества 2026-12-06 (build_kit.hq): светлый металл на steel_dull при контрасте 1,8 давал «мрамор» —
# дюраль и светлая сталь на листовой жести (вальцовка, вмятины), бетон — шлакоблочная фактура с порами,
# белый пластик и медь — со своим контрастом; тёмные стали остаются на steel_dull
PAL_P2_HQ = {
    'dural':    ('tin_plate',         '#BEC3C7', 0.15, 1.4, dict(under='#A2A8AC', fade='#D2D6D8'), dict(contrast=0.65)),
    'steel_l':  ('metal_cast_grey',   '#9DA1A5', 0.25, 0.8, dict(under='#8A8C8C', fade='#B8BBBC'), dict(contrast=1.3)),
    'white_p':  ('plastic_ivory',     '#EEEDE6', 0.2, 0.9, dict(under='#C2BEB4', fade='#F6F5F0'), dict(contrast=1.0)),
    'concrete': ('concrete_cinder',   '#B4B0A6', 0.3, 1.2, dict(under='#96928A', fade='#C4C0B6'), dict(contrast=1.2)),
    'copper_m': ('copper_patina',     '#C8763E', 0.3, 0.5, dict(under='#5E8C7A', fade='#D88A52'), dict(contrast=1.2)),
    'solar':    ('plastic_graphite',  '#1E2C4C', 0.15, 0.4, dict(under='#22304E', fade='#2A3A5E'), dict(contrast=1.0)),
}


# краски со сколами при контрасте 1,8 рябили белыми точками, тёмные стали — белыми разводами; профлист «sheet»
# на steel_dull — «мятая фольга»: (фактура или None — прежняя, контраст)
RETILE_HQ = {'sheet': ('tin_plate', 1.3), 'blue': (None, 1.1), 'green': (None, 1.1), 'yellow': (None, 1.2),
             'red': (None, 1.2), 'hz_y': (None, 1.2), 'olive': (None, 1.2), 'orange': (None, 1.2),
             'enamel': (None, 1.1), 'steel_d': (None, 1.1), 'alloy': ('steel_blued', 1.3), 'ti': ('steel_blued', 1.3),
             'steel': (None, 1.1), 'copper': ('copper_patina', 1.2), 'brass': (None, 1.2)}


def install_hq():
    """install() + рисунок фактур круга качества (kit_p1.PAL_P1_HQ и PAL_P2_HQ); вызывать после K.reset() и K.hq()"""
    install()
    K.PAL.update(KP.PAL_P1_HQ)
    K.PAL.update(PAL_P2_HQ)
    for k, (tile, kc) in RETILE_HQ.items():          # своя фактура/контраст поверх общей палитры (износ — прежний)
        if k in K.PAL:
            t, base, sat, width, w, sp = K.PAL[k]
            K.PAL[k] = (tile or t, base, sat, width, w, dict(sp, contrast=kc))
    # мелкое круглое, которого много (заклёпки, болты, гильзы, кабели): Ø < 1,6 см — 16, Ø < 5 см — 32
    # (решение координатора 2026-12-06 для P2: «в духе правила»); всё крупнее — 64
    K.HQ['small_tiers'] = ((0.008, 16), (0.025, 32))
    # сечение торов (обручи, кольца, дужки): до 1,2 см — 6, до 3 см — 8, до 6 см — 12, толще — 16 граней
    K.HQ['torus_rseg'] = ((0.012, 6), (0.03, 8), (0.06, 12), (99.0, 16))


# ---------- формы ----------
def hazard_band(p0, p1, w, t, n, up=(0, 0, 1)):
    """жёлто-чёрная полоса ГО из n брусков вдоль p0→p1 (сечение w × t); → (жёлтые, чёрные) bmesh"""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0) / n
    ys, ks = [], []
    for i in range(n):
        b = K.beam(tuple(p0 + d * i), tuple(p0 + d * (i + 1)), w, t, up=up)
        (ys if i % 2 == 0 else ks).append(b)
    return K.merge(*ys), K.merge(*ks)


def band_arc(R, w, t, a0, a1, segs):
    """дуга-полоса прямоугольного сечения: радиально R ± t/2, по оси Z ± w/2, от a0 до a1 (градусы), с торцами"""
    bm = bmesh.new()
    geo.layers(bm)
    rings = []
    for i in range(segs + 1):
        a = math.radians(a0 + (a1 - a0) * i / segs)
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new(((R + dr) * ca, (R + dr) * sa, dz))
                      for dr, dz in ((-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2))])
    for i in range(segs):
        a, b = rings[i], rings[i + 1]
        for j in range(4):
            k = (j + 1) % 4
            bm.faces.new((a[j], b[j], b[k], a[k]))
    if a1 - a0 < 359.9:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def hazard_ring(c, R, w, t, n, axis='Y'):
    """кольцо разметки ГО из n сегментов (обод гермолюка); → (жёлтые, чёрные)"""
    ys, ks = [], []
    for i in range(n):
        a0 = 360.0 * i / n
        if K.HQ.get('on'):                 # режим качества: гладкая дуга прямоугольного сечения, 64 сегмента на круг
            seg = band_arc(R, w, t, a0, a0 + 360.0 / n, max(2, int(math.ceil(64.0 / n))))
        else:
            seg = geo.bm_torus(R, t * 0.5, seg=3, rseg=4, arc=360.0 / n, a0=a0, flat=w / t)
        (ys if i % 2 == 0 else ks).append(seg)
    out = []
    for g in (ys, ks):
        bm = K.merge(*g)
        if axis == 'Y':
            bm.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
        elif axis == 'X':
            bm.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
        geo.move(bm, Vector(c))
        out.append(bm)
    return out


def rivets(p0, p1, n, r=0.018, axis='Y', seg=6):
    """ряд заклёпок-«пятаков» (в Details) от p0 до p1, шляпки смотрят по оси axis"""
    p0, p1 = Vector(p0), Vector(p1)
    out = []
    hq = K.HQ.get('on')                    # режим качества: шляпки — 16 граней (мелочь, которой много)
    for i in range(n):
        c = p0.lerp(p1, (i + 0.5) / n)
        out.append(K.HQ['raw_disc'](tuple(c), r, r * 0.8, axis, 16) if hq else K.disc(tuple(c), r, r * 0.8, axis, seg))
    return K.merge(*out)


def handwheel(c, R, axis='Y', spokes=3, tube=None):
    """штурвал гермодвери: обод, ступица, спицы"""
    tube = tube or R * 0.12
    return KP.spoked_wheel(c, R, tube, spokes, axis=axis, hub_r=R * 0.22, seg=16)


def solar_panel(c, w, d, tilt, yaw=0.0):
    """солнечная панель: рама (материал 0) и стекло ячеек (материал 1); наклон tilt° к югу"""
    fr = K.box((w, d, 0.05), (0, 0, 0), r=0.01)
    gl = K.box((w - 0.08, d - 0.08, 0.02), (0, 0, 0.022))
    if K.HQ.get('on'):                     # режим качества: сетка ячеек — тонкие шины цвета рамы поверх стекла
        nx, ny = max(2, int(round((w - 0.08) / 0.16))), max(2, int(round((d - 0.08) / 0.16)))
        bars = [K.box((0.008, d - 0.08, 0.004), (-(w - 0.08) / 2 + (w - 0.08) * i / nx, 0, 0.033)) for i in range(1, nx)]
        bars += [K.box((w - 0.08, 0.008, 0.004), (0, -(d - 0.08) / 2 + (d - 0.08) * j / ny, 0.033)) for j in range(1, ny)]
        fr = K.merge(fr, *bars)
    M = Matrix.Translation(c) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X')
    return IT.xf(fr, M), IT.xf(gl, M)


def _rod(a, b, r):
    """пруток решётки: в режиме качества — 16 граней (их десятки, Ø до 3 см), иначе как раньше"""
    if K.HQ.get('on') and r <= 0.015:
        return K.HQ['raw_tube']([a, b], r, 16, cap=False)
    return K.cyl(a, b, r, 4, cap=False)


def grid(x0, x1, z0, z1, y, nx, nz, r=0.008, along='X'):
    """решётка из прутков в вертикальной плоскости (сетка клетки, ограждение)"""
    out = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        a, b = ((x, y, z0), (x, y, z1)) if along == 'X' else ((y, x, z0), (y, x, z1))
        out.append(_rod(a, b, r))
    for j in range(nz + 1):
        z = z0 + (z1 - z0) * j / nz
        a, b = ((x0, y, z), (x1, y, z)) if along == 'X' else ((y, x0, z), (y, x1, z))
        out.append(_rod(a, b, r))
    return K.merge(*out)


def drawers(x0, x1, z0, z1, y, n, cols=1):
    """фасады ящиков (материал корпуса) и ручки (вернуть отдельно для Details); y — лицевая плоскость (−Y)"""
    fr, hd = [], []
    W = (x1 - x0) / cols
    H = (z1 - z0) / n
    for c in range(cols):
        for i in range(n):
            cx = x0 + W * (c + 0.5)
            cz = z0 + H * (i + 0.5)
            fr.append(K.box((W - 0.03, 0.025, H - 0.03), (cx, y - 0.012, cz), r=0.006))
            hd.append(K.box((min(0.16, W * 0.5), 0.03, 0.025), (cx, y - 0.035, cz + H * 0.22), r=0.006))
    return K.merge(*fr), K.merge(*hd)


def lathe_at(prof, c, seg=14):
    bm = geo.bm_lathe(prof, seg=seg)
    geo.move(bm, Vector(c))
    return bm


def sphere(c, r, sub=2):
    bm = geo.bm_ico(r, sub)
    geo.move(bm, Vector(c))
    return bm


def roof_slope(x0, x1, yf, yb, zf, zb, t=0.03):
    """плоский скат (лист) от переднего края yf/zf к заднему yb/zb"""
    ang = math.degrees(math.atan2(zf - zb, yb - yf))
    L = math.hypot(yb - yf, zf - zb)
    return K.box((x1 - x0, L, t), ((x0 + x1) / 2, (yf + yb) / 2, (zf + zb) / 2), rot=(-ang, 0, 0))


# ---------- выгрузка ----------
def export(name, glow=None, size=1024, nsize=512, items=None):
    out = os.path.abspath(os.path.join(HERE, '..', '..', 'export', name + '.glb'))
    pdir = os.path.join(SCRATCH, name, 'maps')
    os.makedirs(pdir, exist_ok=True)
    items = items or list(bpy.context.scene.get('items', [name]))
    return IT.export_group(name, items, out, pdir, size=size, nsize=nsize, glow=glow, keep_bottom=False,
                           fast_pack=False, samples=(8, 24))


def export_main(here, name, glow=None):
    """тело export_<модель>.py: открыть .blend рядом и выгрузить"""
    bpy.ops.wm.open_mainfile(filepath=os.path.join(here, name + '.blend'))
    export(name, glow=glow)


def crystal_cluster(c, h, n=5, seed=0, spread=0.12):
    """друза кристаллов руды: шестигранные призмы с острыми верхушками, растут вверх-вбок из точки c"""
    rnd = random.Random(seed)
    out = []
    for k in range(n):
        hh = h * rnd.uniform(0.55, 1.0)
        r = hh * rnd.uniform(0.14, 0.2)
        prof = [(0.0, 0.0), (r * 0.8, 0.0), (r, hh * 0.15), (r, hh * 0.75), (0.0, hh)]
        bm = geo.bm_lathe(prof, seg=6)
        tilt = rnd.uniform(0, 35) if k else rnd.uniform(0, 8)
        bm.transform(Matrix.Rotation(math.radians(tilt), 4, 'X'))
        bm.transform(Matrix.Rotation(rnd.uniform(0, 2 * math.pi), 4, 'Z'))
        geo.move(bm, Vector(c) + Vector((rnd.uniform(-spread, spread), rnd.uniform(-spread, spread) * 0.6, 0)))
        out.append(bm)
    return K.merge(*out)


# ---------- кровли круга качества (2026-12-06): рисунок кровли — геометрией ----------
def seam_roof(x0, x1, yf, yb, zf, zb, n=3, t=0.025, fold=0.035):
    """кровля из n листов (дюраль, жесть) внахлёст со стоячими фальцами вдоль ската от yf/zf к yb/zb;
    → (листы, фальцы) bmesh. Листы чередуются по высоте на 6 мм — стык читается и без фальца."""
    ws = (x1 - x0) / n
    sheets, folds = [], []
    for k in range(n):
        a = x0 + ws * k
        sheets.append(roof_slope(a - 0.01, a + ws + 0.01, yf, yb, zf + 0.006 * (k % 2), zb + 0.006 * (k % 2), t))
    for k in range(1, n):
        x = x0 + ws * k
        folds.append(roof_slope(x - 0.018, x + 0.018, yf, yb, zf + fold, zb + fold, 0.05))
    return K.merge(*sheets), (K.merge(*folds) if folds else None)


def felt_roof(x0, x1, yf, yb, zf, zb, n=5, t=0.03):
    """рубероид полосами поперёк ската (внахлёст снизу вверх, каждая полоса чуть выше и толще у кромки);
    → bmesh. yf/zf — нижний (передний) край, yb/zb — верхний."""
    out = []
    for k in range(n):
        u0, u1 = k / n, (k + 1) / n + 0.04
        ya, yb_ = yf + (yb - yf) * u0, yf + (yb - yf) * min(u1, 1.0)
        za, zb_ = zf + (zb - zf) * u0, zf + (zb - zf) * min(u1, 1.0)
        dz = 0.008 * (n - k)
        out.append(roof_slope(x0, x1, ya, yb_, za + dz, zb_ + dz, t))
        out.append(roof_slope(x0, x1, ya, ya + 0.05, za + dz + t * 0.6, za + dz + t * 0.6 + (zb - zf) * 0.05 / max(abs(yb - yf), 1e-6), 0.02))
    return K.merge(*out)


# ---------- круг правок P2, пакет 1 (ревью 2026-12-06) ----------
# Прокат: светлая сталь балок и листа без раковин литья (metal_cast_grey остаётся отливкам: слитки, штурвалы);
# рисунок жести идёт вдоль балки — три ключа по оси (rolled() раздаёт куски по наибольшему размеру), светлые
# потёртости по рёбрам, 1–2 пятна ржавчины только у пяток стоек (маска по высоте).
from .nodes import (hx as _hx, fm as _fm, mixc as _mixc, maprange as _mr, noise as _noise, sepxyz as _sep,
                    vm as _vm, world_normal as _wn, combxyz as _cxyz)


def heel_mask(z0=0.12, z1=0.4):
    """маска облезлых пятен: 1 у земли (до z0), 0 выше z1 — ржавчина только у пяток стоек"""
    def mask(nt, p):
        return _mr(nt, _sep(nt, p)[2], z0, z1, 1.0, 0.0)
    return mask


_ROLL_W = dict(under='#CDD1D4', fade='#B6BABD',
               peel=dict(thr=0.56, scale=2.6, col='#80614C', soft=0.05, rim=0.12, mask=heel_mask()))
PAL_P2_R = {
    'steel_r':  ('tin_plate',       '#A7ACB0', 0.12, 1.2, _ROLL_W, dict(contrast=0.75, along='X', bump=0.12)),
    'steel_ry': ('tin_plate',       '#A7ACB0', 0.12, 1.2, _ROLL_W, dict(contrast=0.75, along='Y', bump=0.12)),
    'steel_rz': ('tin_plate',       '#A7ACB0', 0.12, 1.2, _ROLL_W, dict(contrast=0.75, along='Z', bump=0.12)),
    # блоки печи и кладки: шлакоблок вместо побелки (у побелки на каждом блоке — кирпичная «дыра»)
    'block_l':  ('concrete_cinder', '#C9C4B6', 0.2, 0.9, dict(under='#A9A59C', fade='#D6D2C6'), dict(contrast=0.85)),
    # белый пластик: пятна фактуры в 2–3 раза крупнее и мягче, выгорание сверху желтоватое, кромки затёрты серым
    'white_p':  ('plastic_ivory',   '#EEEDE6', 0.2, 2.4, dict(under='#C6C3B8', fade='#F3EDD6'), dict(contrast=0.45)),
    # дюраль: вмятин меньше и они мягче
    'dural':    ('tin_plate',       '#BEC3C7', 0.15, 2.6, dict(under='#A2A8AC', fade='#D2D6D8'), dict(contrast=0.4)),
    # уголь: почти чёрный, светлые кромки граней — блики
    'coal_k':   ('coal_facets',     '#1E1F22', 0.3, 0.25, dict(under='#3E424A', fade='#26282D'),
                 dict(contrast=1.0, edge=0.8, edge_col='#6E747E', cav=0.25)),
    # светлая медь прутков клетки (патина — только в узлах, см. patina_at)
    'copper_b': ('tin_plate',       '#D4875A', 0.08, 0.7, dict(under='#E9A57C', fade='#DE9468'), dict(contrast=0.7)),
    # ровная синяя резина шлангов
    'hose_b':   ('rubber_black',    '#2E64AE', 0.15, 0.5, dict(under='#3368B0', fade='#3A70B6'), dict(contrast=0.5)),
    # пропитанная ткань: графит с резиновым блеском, на 10–15 % светлее рулонов ('black')
    'fabric_g': ('rubber_black',    '#3E4146', 0.3, 0.45, dict(under='#44474D', fade='#45484E'), dict(contrast=0.5)),
    # янтарное стекло фонаря и полосок модулей
    'amber_g':  ('plastic_amber',   '#FFB030', 0.4, 0.3, dict(under='#E09820', fade='#FFC050'), dict(contrast=0.8)),
    # мокрая каменная пыль на плите
    'slurry':   ('plastic_ivory',   '#BEB9AE', 0.0, 1.6, dict(under='#AAA59A', fade='#C8C4BA'), dict(contrast=0.5, bump=0.2)),
}
_install_hq_v1 = install_hq


def install_hq():
    """install_hq() + палитра круга правок PAL_P2_R (прокат, шлакоблок, белый пластик, дюраль, уголь, медь…)"""
    _install_hq_v1()
    K.PAL.update(PAL_P2_R)
    K.PAL.update(PAL_P2_T)


# Плитки Gemini для построек P2, пакеты 3б–3г (2026-12-06, листы outA и outB): литой бетон без «горошка», бетон
# пола с масляными пятнами, медный лист, брезент, оцинковка, горячий прокат с окалиной, белая порошковая краска,
# шлифованный титан. Базовые значения — отправная точка; модель подстраивает свои через K.PAL[...] у себя в скрипте.
PAL_P2_T = {
    'concrete_c': ('concrete_poured',  '#B9B6AE', 0.2, 1.8, dict(under='#9C988F', fade='#C6C3BB'), dict(contrast=0.7, along='Z')),
    'concrete_o': ('concrete_oily',    '#8F8C86', 0.2, 2.2, dict(under='#77736D', fade='#9C9993'), dict(contrast=0.75)),
    'copper_s':   ('copper_brushed',   '#C9784A', 0.6, 0.8, dict(under='#5E8C7A', fade='#D88A5C'), dict(contrast=0.7, along='X')),
    'canvas':     ('canvas_tarp',      '#CFC4A6', 0.4, 0.8, dict(under='#B0A588', fade='#DCD3BA'), dict(contrast=0.6, bump=0.3)),
    'zinc':       ('zinc_galvanized',  '#AEB4B8', 0.1, 1.4, dict(under='#8E9498', fade='#BEC3C6'), dict(contrast=0.35, bump=0.1)),
    'steel_m':    ('steel_millscale',  '#5C6670', 0.35, 1.2, dict(under='#6E4A30', fade='#6C7680'), dict(contrast=0.8, along='X', bump=0.12)),
    'steel_my':   ('steel_millscale',  '#5C6670', 0.35, 1.2, dict(under='#6E4A30', fade='#6C7680'), dict(contrast=0.8, along='Y', bump=0.12)),
    'steel_mz':   ('steel_millscale',  '#5C6670', 0.35, 1.2, dict(under='#6E4A30', fade='#6C7680'), dict(contrast=0.8, along='Z', bump=0.12)),
    'white_pc':   ('powder_white',     '#EDEBE4', 0.15, 1.6, dict(under='#C6C3B8', fade='#F3EDD6'), dict(contrast=0.5, bump=0.08)),
    'ti_b':       ('titanium_brushed', '#4A4A56', 0.4, 0.9, dict(under='#2E2C3A', fade='#565664'), dict(contrast=0.7, along='X', bump=0.08)),
}


def mat_x(key, name=None, emit=None, extra=None, z=(0.0, 0.45), dirt=None, fade=None, edge_thr=0.56, nscale=0.9, spec=None):
    """как mat(), но с ручками износа: extra(nt, p, n, c) → c — свои пятна; z — полоса грязи снизу (в осях
    модели, от z[0] к z[1]); dirt/fade — доли грязи и выгорания; edge_thr/nscale — порог и масштаб сколов по рёбрам;
    spec — поправки к spec фактуры (lo/hi — пределы нашего «темнее/светлее» поверх фактуры: копоть, блики)"""
    from .toon import toon_mat, worn
    from . import look
    tile, base, sat, width, w, sp = K.PAL[key]
    name = name or 'B_' + key
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]
    if K.HQ.get('contrast') and 'contrast' not in sp:
        sp = dict(sp, contrast=K.HQ['contrast'])
    spec_ = K.gen(base, tile, sat=sat, width=width, **sp)
    spec_.update(spec or {})
    K.SPEC[name] = spec_
    look.set_model(K.SPEC)
    sd = (sum(ord(ch) for ch in name) % 97) * 0.37
    peel = w.get('peel')
    if peel:
        peel = dict(peel)
        peel['col'] = _hx(peel['col'])
    d0, f0 = CLEAN.get(key, (0.7, 0.6))
    b = worn(_hx(base), _hx(w['under']), _hx(w['fade']), _hx(K.DIRT), z[0], z[1], edge_thr=edge_thr, seed=sd,
             nscale=nscale, fade_amt=f0 if fade is None else fade, dirt_amt=d0 if dirt is None else dirt,
             peel=peel, extra=extra)
    m = toon_mat(name, build=b, gloss=0.0, rim=0.0)
    if emit:
        g = m.node_tree.nodes['TOON']
        g.inputs['Emit'].default_value = _hx(emit[0]) if isinstance(emit[0], str) else emit[0]
        g.inputs['EmitStrength'].default_value = emit[1]
    return m


def chain(*fns):
    """несколько extra подряд"""
    def ex(nt, p, n, c):
        for f in fns:
            c = f(nt, p, n, c)
        return c
    return ex


# блик для запекания: полусумма направления на солнце (camera_iso.json, sun_dir_blender) и на камеру (юго-восток, 45°)
_SUN = Vector((-0.55, -0.38, 0.75)).normalized()
_CAM = Vector((0.5, -0.5, 0.7071)).normalized()
_HALF = (_SUN + _CAM).normalized()


def sheen(col='#FFFFFF', amt=0.4, lo=0.7, hi=0.97):
    """запечённый блик: светлее там, где нормаль смотрит между солнцем и камерой (металл, резина, грани угля)"""
    def ex(nt, p, n, c):
        d = _vm(nt, 'DOT_PRODUCT', _wn(nt), tuple(_HALF))
        return _mixc(nt, _mr(nt, d, lo, hi, 0.0, amt), c, _hx(col))
    return ex


def patina_at(zs, col='#6E9E88', band=0.05, amt=0.85, scale=9.0):
    """патина только в узлах: у высот zs (где прутья входят в раму), пятнами"""
    def ex(nt, p, n, c):
        z = _sep(nt, p)[2]
        m_ = None
        for z0 in zs:
            k = _mr(nt, _fm(nt, 'ABSOLUTE', _fm(nt, 'SUBTRACT', z, z0)), band * 0.4, band, 1.0, 0.0)
            m_ = k if m_ is None else _fm(nt, 'MAXIMUM', m_, k)
        br = _mr(nt, _noise(nt, p, scale, 2.0, (3.0, 1.0, 7.0)), 0.42, 0.55, 0.0, 1.0)
        return _mixc(nt, _fm(nt, 'MULTIPLY', _fm(nt, 'MULTIPLY', m_, br), amt), c, _hx(col))
    return ex


def soot(z_top, fall, halos=(), col='#3A3631', amt=0.8):
    """копоть: один мягкий градиент сверху (от z_top − fall к z_top) и ореолы ((x, y, z), радиус) у летки и люка"""
    def ex(nt, p, n, c):
        z = _sep(nt, p)[2]
        wob = _fm(nt, 'MULTIPLY', _fm(nt, 'SUBTRACT', _noise(nt, p, 1.2, 1.0, (5.0, 2.0, 1.0)), 0.5), fall * 0.35)
        g = _mr(nt, _fm(nt, 'ADD', z, wob), z_top - fall, z_top, 0.0, amt)
        for (x, y, zz), r in halos:
            d = _vm(nt, 'DISTANCE', p, (x, y, zz))
            g = _fm(nt, 'MAXIMUM', g, _mr(nt, _fm(nt, 'ADD', d, wob), r * 0.35, r, amt, 0.0))
        return _mixc(nt, g, c, _hx(col))
    return ex


def z_band(z0, z1, col, amt=1.0):
    """полоса цвета по высоте (жёлто-чёрные кольца мачты — в фактуре, а не геометрией): [(z0, z1), …]"""
    def ex(nt, p, n, c):
        z = _sep(nt, p)[2]
        m_ = None
        for a, b in zip(z0, z1):
            k = _fm(nt, 'MULTIPLY', _mr(nt, z, a - 0.004, a + 0.004, 0.0, 1.0), _mr(nt, z, b - 0.004, b + 0.004, 1.0, 0.0))
            m_ = k if m_ is None else _fm(nt, 'MAXIMUM', m_, k)
        return _mixc(nt, _fm(nt, 'MULTIPLY', m_, amt), c, _hx(col))
    return ex


def roll_streaks(axis):
    """наш рисунок проката: длинные светлые и тёмные полосы вдоль оси балки (±10 %)"""
    st = {'x': (0.06, 1.0, 1.0), 'y': (1.0, 0.06, 1.0), 'z': (1.0, 1.0, 0.06)}[axis]

    def ex(nt, p, n, c):
        k = _mr(nt, _noise(nt, p, 14.0, 2.0, (1.0, 2.0, 3.0), stretch=st), 0.3, 0.7, 0.88, 1.1)
        return _mixc(nt, 1.0, c, _cxyz(nt, k, k, k), 'MULTIPLY')
    return ex


def roll_mat(axis='x'):
    """материал проката вдоль оси axis ('x', 'y', 'z'): steel_r / steel_ry / steel_rz + полосы проката"""
    return K.mat({'x': 'steel_r', 'y': 'steel_ry', 'z': 'steel_rz'}[axis], extra=roll_streaks(axis))


def rolled(B, nm, pieces, nd='base', M=None):
    """прокат: куски (bmesh в осях модели) — по ключам steel_r / steel_ry / steel_rz по наибольшему размеру,
    чтобы рисунок проката шёл вдоль балки; M — общая матрица кусков (повёрнутый станок)"""
    groups = {0: [], 1: [], 2: []}
    for bm in pieces:
        if M is not None:
            bm = IT.xf(bm, M)
        lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
        hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
        ext = [hi[i] - lo[i] for i in range(3)]
        groups[ext.index(max(ext))].append(bm)
    out = []
    for ax, key in ((0, 'steel_r'), (1, 'steel_ry'), (2, 'steel_rz')):
        if groups[ax]:
            out.append(B.add('%s_%s' % (nm, 'xyz'[ax]), K.merge(*groups[ax]), roll_mat('xyz'[ax]), nd))
    return out


def spline(pts, n=6):
    """сглаженная ломаная (Катмулл — Ром) через pts: n точек на пролёт; для шлангов с провисом"""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        k = n if isinstance(n, int) else n[i - 1]
        for j in range(k):
            t = j / k
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2])
    return [tuple(v) for v in out]


def ribbon(path, y0, y1, t=0.012):
    """лента ткани по пути path [(x, z)] в плоскости XZ шириной от y0 до y1, толщиной t (четыре стороны)"""
    bm = bmesh.new()
    geo.layers(bm)
    pts = [Vector((x, 0.0, z)) for x, z in path]
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            d = pts[1] - pts[0]
        elif i == len(pts) - 1:
            d = pts[-1] - pts[-2]
        else:
            d = (pts[i + 1] - pts[i - 1])
        d.normalize()
        nrm = Vector((-d.z, 0.0, d.x)) * (t / 2)
        rings.append([bm.verts.new((p.x + nrm.x, yy, p.z + nrm.z)) for yy in (y0, y1)] +
                     [bm.verts.new((p.x - nrm.x, yy, p.z - nrm.z)) for yy in (y1, y0)])
    for a, b in zip(rings, rings[1:]):
        for j in range(4):
            k = (j + 1) % 4
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def arc_pts(cx, cz, r, a0, a1, n):
    """точки дуги в плоскости XZ (градусы, 0 — +X, 90 — вверх)"""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def ring_flat(c, r0, r1, segs=64, axis='Z'):
    """плоское кольцо (щель свечения вокруг электрода): одна сторона, нормаль по +axis"""
    bm = bmesh.new()
    geo.layers(bm)
    a_, b_ = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        a_.append(bm.verts.new((r0 * math.cos(a), r0 * math.sin(a), 0.0)))
        b_.append(bm.verts.new((r1 * math.cos(a), r1 * math.sin(a), 0.0)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((a_[i], b_[i], b_[j], a_[j]))
    bm.normal_update()
    if sum(f.normal.z for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    if axis == 'Y':
        bm.transform(Matrix.Rotation(math.radians(-90), 4, 'X'))
    geo.move(bm, Vector(c))
    return bm


def chunk(r, rnd, squash=0.8, jitter=0.28):
    """угловатый кусок (уголь, щебень): икосаэдр 20 граней со сдвигом вершин, низ приплюснут"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    for v in bm.verts:
        v.co *= 1.0 + rnd.uniform(-jitter, jitter)
        v.co.z *= squash
    bm.transform(Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(rnd.uniform(-0.5, 0.5), 4, 'X'))
    geo.layers(bm)
    return bm


def handwheel_lo(c, R, axis='Y', spokes=3, tube=None, rseg=8):
    """штурвал для бюджета: обод 64 по кругу × rseg граней сечения, спицы — 6 граней, ступица — 32"""
    tube = tube or R * 0.12
    rim = K.HQ['raw_torus'](R, tube, seg=64, rseg=rseg)
    hub = K.HQ['raw_lathe']([(0.0, -tube * 1.5), (R * 0.22, -tube * 1.5), (R * 0.22, tube * 1.5), (0.0, tube * 1.5)], 32)
    parts = [rim, hub]
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        parts.append(K.HQ['raw_tube']([(0, 0, 0), (R * math.cos(a), R * math.sin(a), 0)], tube * 0.7, 6, cap=False))
    bm = IT.merge(*parts)
    if axis == 'X':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    elif axis == 'Y':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    geo.move(bm, Vector(c))
    return bm


def lathe_raw(prof, c, seg=16):
    """тело вращения без подъёма сегментов (мелкое по правилу 32/16: изоляторы, головки цветов)"""
    bm = K.HQ['raw_lathe'](prof, seg)
    geo.move(bm, Vector(c))
    return bm


def cross_flat(c, size, t, normal='Y'):
    """плоский крест без перекрытия (вертикальная планка и две руки встык): у kit_p1.cross две планки
    перекрываются в центре — при запекании там серый квадрат (две грани в одной плоскости)"""
    a = size / 3.0
    w = (size - a) / 2.0
    dx = (size + a) / 4.0
    cx, cy, cz = c
    if normal == 'Y':
        return IT.merge(K.box((a, t, size), c), K.box((w, t, a), (cx - dx, cy, cz)), K.box((w, t, a), (cx + dx, cy, cz)))
    return IT.merge(K.box((a, size, t), c), K.box((w, a, t), (cx - dx, cy, cz)), K.box((w, a, t), (cx + dx, cy, cz)))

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


def hazard_ring(c, R, w, t, n, axis='Y'):
    """кольцо разметки ГО из n сегментов (обод гермолюка); → (жёлтые, чёрные)"""
    ys, ks = [], []
    for i in range(n):
        a0 = 360.0 * i / n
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
    for i in range(n):
        c = p0.lerp(p1, (i + 0.5) / n)
        out.append(K.disc(tuple(c), r, r * 0.8, axis, seg))
    return K.merge(*out)


def handwheel(c, R, axis='Y', spokes=3, tube=None):
    """штурвал гермодвери: обод, ступица, спицы"""
    tube = tube or R * 0.12
    return KP.spoked_wheel(c, R, tube, spokes, axis=axis, hub_r=R * 0.22, seg=16)


def solar_panel(c, w, d, tilt, yaw=0.0):
    """солнечная панель: рама (материал 0) и стекло ячеек (материал 1); наклон tilt° к югу"""
    fr = K.box((w, d, 0.05), (0, 0, 0), r=0.01)
    gl = K.box((w - 0.08, d - 0.08, 0.02), (0, 0, 0.022))
    M = Matrix.Translation(c) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X')
    return IT.xf(fr, M), IT.xf(gl, M)


def grid(x0, x1, z0, z1, y, nx, nz, r=0.008, along='X'):
    """решётка из прутков в вертикальной плоскости (сетка клетки, ограждение)"""
    out = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        a, b = ((x, y, z0), (x, y, z1)) if along == 'X' else ((y, x, z0), (y, x, z1))
        out.append(K.cyl(a, b, r, 4, cap=False))
    for j in range(nz + 1):
        z = z0 + (z1 - z0) * j / nz
        a, b = ((x0, y, z), (x1, y, z)) if along == 'X' else ((y, x0, z), (y, x1, z))
        out.append(K.cyl(a, b, r, 4, cap=False))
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

# Набор потока 1 для построек P1 (поверх build_kit; build_kit.py, building_shots*.py, items_s2.py не меняем):
# новые цвета палитры D, частые формы (кладка из блоков, колесо со спицами, мешок, бутыль, крест), выгрузка.
#
# Подключение в сборке (после K.reset()):
#   from lib import build_kit as K, kit_p1 as KP
#   KP.install()                # добавляет свои ключи в K.PAL
#   m = K.mats('block_l', 'brass', …)
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix
from . import build_kit as K, items_s2 as IT, geo

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = '/private/tmp/claude-501/s/085864068538/scratchpad/stream1p1'

# имя: (фактура, базовый цвет, насыщенность фактуры, ширина фактуры, м; износ; доп. к spec) — как K.PAL
PAL_P1 = {
    'block_l':  ('plaster_limewash',  '#C9C4B6', 0.25, 0.8, dict(under='#A8A294', fade='#D6D2C6'), {}),
    'sheet':    ('steel_dull',        '#C4C2BA', 0.2, 1.0, dict(under='#9A9488', fade='#D2D0C8',
                                                                   peel=dict(thr=0.66, scale=1.3, col='#9A6A48')), {}),
    'brass':    ('steel_dull',        '#C99A3C', 0.1, 0.4, dict(under='#8A6A2C', fade='#D8AE52'), {}),
    'gold':     ('paint_khaki_chipped', '#D8A62E', 0.1, 0.4, dict(under='#7A5A20', fade='#E4B848'), {}),
    'black':    ('plastic_graphite',  '#26282B', 0.3, 0.5, dict(under='#3A3C3E', fade='#34373A'), {}),
    'iron_c':   ('steel_dull',        '#2E3134', 0.25, 0.5, dict(under='#5A3E2C', fade='#3C4044'), {}),
    'green':    ('paint_blue_chipped', '#2E8A4E', 0.2, 0.6, dict(under='#4C5156', fade='#3EA060',
                                                                   peel=dict(thr=0.7, scale=1.6, col='#D8D4C8')), {}),
    'white':    ('plastic_ivory',     '#ECEAE2', 0.2, 0.6, dict(under='#B0AAA0', fade='#F4F2EC'), {}),
    'canvas':   ('plastic_ivory',     '#D2C8AA', 0.0, 2.0, dict(under='#BCB294', fade='#E0D8C0'), dict(bump=0.25)),
    'sack':     ('plastic_ivory',     '#E4E0D2', 0.15, 0.5, dict(under='#C8C2B2', fade='#EEEAE0'), dict(bump=0.3)),
    'burlap':   ('plastic_ivory',     '#B49A6E', 0.1, 0.5, dict(under='#9A825C', fade='#C4AC82'), dict(bump=0.4)),
    'earth':    ('stone_flint',       '#4A3F33', 0.35, 1.2, dict(under='#3C332A', fade='#5A4E40'), {}),
    'turf':     ('stone_flint',       '#56603A', 0.25, 1.0, dict(under='#464E30', fade='#646E44'), {}),
    'coal':     ('stone_flint',       '#26241F', 0.4, 0.4, dict(under='#1E1C18', fade='#302E28'), {}),
    'oil':      ('plastic_graphite',  '#E2A42A', 0.05, 0.4, dict(under='#C88A1E', fade='#ECB848'), {}),
    'glass_c':  ('plastic_graphite',  '#B8C8C4', 0.05, 0.4, dict(under='#A0B0AC', fade='#C8D6D2'), {}),
    'bucket':   ('paint_blue_chipped', '#2A62C8', 0.3, 0.5, dict(under='#4C5156', fade='#3E78D8',
                                                                    peel=dict(thr=0.7, scale=1.5, col='#8A8E92')), {}),
    'cardboard': ('plastic_ivory',    '#B8925E', 0.1, 0.5, dict(under='#9A784A', fade='#C8A470'), {}),
    'moss_wood': ('wood_dark_oily',   '#4E5A38', 0.5, 0.6, dict(under='#3E4A2C', fade='#5E6A46'), dict(along='Z')),
    'chamomile': ('plastic_ivory',    '#F2EEDC', 0.0, 0.3, dict(under='#E0D8B0', fade='#F8F4E4'), {}),
    'tin':      ('steel_dull',        '#B8BCBE', 0.2, 0.5, dict(under='#8A7A66', fade='#C8CCCE'), {}),
}


def install():
    for k, v in PAL_P1.items():
        K.PAL.setdefault(k, v)


# правила качества 2026-12-06: у каждого материала рисунок читается на значке 256 px (ткань — переплетение, жесть —
# прокат и рыжие точки, картон — гофра, эмаль — сколы). Новые записи вместо ровных заливок; install() не меняется —
# install_hq() вызывается после install() только в пересобранных постройках P1.
PAL_P1_HQ = {
    'canvas':   ('linen_weave',   '#D2C8AA', 0.2, 1.2, dict(under='#BCB294', fade='#E0D8C0'), dict(bump=0.4, contrast=1.1)),
    'sack':     ('linen_weave',   '#E4E0D2', 0.15, 0.5, dict(under='#C8C2B2', fade='#EEEAE0'), dict(bump=0.4, contrast=1.15)),
    'burlap':   ('linen_weave',   '#B49A6E', 0.3, 0.4, dict(under='#9A825C', fade='#C4AC82'), dict(bump=0.5, contrast=1.2)),
    'cardboard': ('cardboard',    '#B8925E', 0.6, 0.6, dict(under='#9A784A', fade='#C8A470'), dict(contrast=1.3)),
    'tin':      ('tin_plate',     '#B8BCBE', 0.4, 0.6, dict(under='#8A7A66', fade='#C8CCCE'), dict(contrast=1.4)),
    'white':    ('enamel_chipped', '#ECEAE2', 0.5, 0.9, dict(under='#B0AAA0', fade='#F4F2EC'), dict(contrast=1.0)),
    'glass_c':  ('glass_frosted', '#B8C8C4', 0.3, 0.5, dict(under='#A0B0AC', fade='#C8D6D2'), dict(contrast=1.3)),
    'iron_c':   ('metal_cast_grey', '#2E3134', 0.25, 0.5, dict(under='#5A3E2C', fade='#3C4044'), {}),
    'black':    ('polymer_stippled', '#26282B', 0.3, 0.4, dict(under='#3A3C3E', fade='#34373A'), {}),
    'coal':     ('coal_facets',   '#26241F', 0.4, 0.4, dict(under='#1E1C18', fade='#302E28'), {}),
    'rope':     ('rope_hemp',     '#BFA676', 0.5, 0.25, dict(under='#9A8458', fade='#CCB688'), {}),
    'leather':  ('leather_brown', '#7A5236', 0.6, 0.6, dict(under='#5E3E28', fade='#8C6244'), {}),
    'walnut':   ('wood_walnut',   '#7A4A2C', 0.7, 0.8, dict(under='#5E3820', fade='#8C5A3A'), dict(along='X')),
}


def install_hq():
    """install() + записи PAL_P1_HQ поверх (рисунок фактур читается); вызывать после K.reset() и K.hq()"""
    install()
    K.PAL.update(PAL_P1_HQ)


def panel_mats(base='canvas', n=3, seeds=(0.0, 0.43, 0.77), widths=(1.0, 1.15, 0.85)):
    """Полотнища одной ткани с разным сдвигом и масштабом рисунка: пятна плитки linen_weave не встают
    ровной сеткой на большом брезенте. Регистрирует base0..base{n-1} в K.PAL, возвращает список имён.
    Раздавать грани/куски по полотнищам — в скрипте модели (шов между полотнищами — K.tube)."""
    spec = K.PAL[base]
    names = []
    for k in range(n):
        tile, col, sat, w = spec[0], spec[1], spec[2], spec[3]
        extra = dict(spec[5]) if len(spec) > 5 else {}
        extra['seed'] = seeds[k % len(seeds)]
        K.PAL['%s%d' % (base, k)] = (tile, col, sat, w * widths[k % len(widths)], spec[4], extra)
        names.append('%s%d' % (base, k))
    return names


# ---------- формы ----------
def block_wall(x0, x1, y, z0, rows, bl=0.4, bh=0.2, t=0.2, seed=0, gap=0.012, along='X', top_jag=0, r=0.012):
    """кладка из блоков с перевязкой: вдоль X (или Y) от x0 до x1, на линии y, rows рядов от z0.
    top_jag — у верхнего ряда случайно не хватает блоков (самострой)."""
    rnd = random.Random(seed)
    out = []
    L = x1 - x0
    bs = K.HQ.get('bevel_seg')
    if bs:
        K.HQ['bevel_seg'] = 1          # режим качества: блоков десятки — фаска в 1 сегмент (у шлакоблока ребро острое)
    for i in range(rows):
        off = 0.0 if i % 2 == 0 else bl / 2
        x = x0 - off
        while x < x1 - 1e-3:
            a, b = max(x, x0), min(x + bl, x1)
            x += bl
            if b - a < 0.06:
                continue
            if top_jag and i == rows - 1 and rnd.random() < 0.25 * top_jag:
                continue
            w = b - a - gap
            cz = z0 + bh / 2 + i * bh
            cx = (a + b) / 2
            dy = rnd.uniform(-0.008, 0.008)
            if along == 'X':
                out.append(K.box((w, t, bh - gap), (cx, y + dy, cz), r=r))
            else:
                out.append(K.box((t, w, bh - gap), (y + dy, cx, cz), r=r))
    if bs:
        K.HQ['bevel_seg'] = bs
    return IT.merge(*out)


def spoked_wheel(c, R, tube_r, n_spokes, axis='Z', hub_r=None, seg=20, spoke_r=None, rim_flat=1.0):
    """колесо-штурвал: обод-тор, ступица, спицы; ось колеса — axis"""
    hub_r = hub_r or R * 0.18
    spoke_r = spoke_r or tube_r * 0.7
    hq = K.HQ.get('on')                    # build_kit.hq(): обод 64 × 12, спицы без торцов (они в ободе и ступице)
    rim = (K.HQ['raw_torus'](R, tube_r, seg=64, rseg=12, flat=rim_flat) if hq else
           geo.bm_torus(R, tube_r, seg=seg, rseg=6, flat=rim_flat))
    parts = [rim, geo.bm_cyl(hub_r, tube_r * 3.0, 10, 'Z')]
    for k in range(n_spokes):
        a = 2 * math.pi * k / n_spokes
        parts.append(K.cyl((0, 0, 0), (R * math.cos(a), R * math.sin(a), 0), spoke_r, 5, cap=not hq))
    bm = IT.merge(*parts)
    if axis == 'X':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    elif axis == 'Y':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    geo.move(bm, Vector(c))
    return bm


def sack(c, w, d, h, yaw=0.0, tie=True, seed=0):
    """мешок: сплюснутое скруглённое тело с завязанной горловиной"""
    rnd = random.Random(seed)
    prof = [(0.0, 0.0), (w * 0.42, 0.01), (w * 0.5, h * 0.18), (w * 0.52, h * 0.5), (w * 0.46, h * 0.78),
            (w * 0.3, h * 0.92), (w * 0.12, h * 0.97)]
    if tie:
        prof += [(w * 0.08, h * 1.02), (w * 0.12, h * 1.12), (0.0, h * 1.13)]
    else:
        prof += [(0.0, h * 0.98)]
    bm = geo.bm_lathe(prof, seg=10)
    for v in bm.verts:
        v.co.y *= d / w
        v.co.x += rnd.uniform(-0.01, 0.01) * (v.co.z / h)
    bm.transform(Matrix.Rotation(math.radians(yaw), 4, 'Z'))
    geo.move(bm, Vector(c))
    return bm


def bottle(c, r, h, seg=10):
    """бутыль: тело, плечо, горлышко (материал 0 — содержимое/стекло, пробка — отдельно)"""
    prof = [(0.0, 0.0), (r, 0.0), (r, h * 0.62), (r * 0.8, h * 0.74), (r * 0.36, h * 0.82), (r * 0.34, h * 0.98),
            (0.0, h * 0.98)]
    bm = geo.bm_lathe(prof, seg=seg)
    geo.move(bm, Vector(c))
    return bm


def jar(c, r, h, seg=10):
    bm = geo.bm_lathe([(0.0, 0.0), (r, 0.0), (r, h * 0.85), (r * 0.82, h * 0.9), (r * 0.82, h), (0.0, h)], seg=seg)
    geo.move(bm, Vector(c))
    return bm


def cross(c, size, t, normal='Y'):
    """плоский крест (белый крест на зелёном): толщина t, рука = size/3"""
    a = size / 3.0
    if normal == 'Y':
        return IT.merge(K.box((size, t, a), c), K.box((a, t, size), c))
    return IT.merge(K.box((size, a, t), c), K.box((a, size, t), c))


def ring_of(c, R, n, fn):
    return IT.merge(*[fn(Vector(c) + Vector((R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n), 0)),
                         2 * math.pi * k / n) for k in range(n)])


# ---------- выгрузка ----------
def export(name, glow=None, fast_pack=False, size=1024, nsize=512, items=None):
    out = os.path.abspath(os.path.join(HERE, '..', '..', 'export', name + '.glb'))
    pdir = os.path.join(SCRATCH, name, 'maps')
    os.makedirs(pdir, exist_ok=True)
    items = items or list(bpy.context.scene.get('items', [name]))
    return IT.export_group(name, items, out, pdir, size=size, nsize=nsize, glow=glow, keep_bottom=False,
                           fast_pack=fast_pack, samples=(8, 24))


def tris_by_node(B):
    d = {}
    for o in B.it.parts:
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        d[o.get('node')] = d.get(o.get('node'), 0) + n
    print('TRIS_BY_NODE', B.name, sorted(d.items(), key=lambda kv: -kv[1]))
    return d

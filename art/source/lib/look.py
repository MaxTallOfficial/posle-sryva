# Стиль «фактуры» (направление D пробы стиля, выбрано пользователем 2026-12-06).
# Материал детали = бесшовная фактура (art/source/lib/tiles/*.png, из Gemini; картинки не меняем — перекраска
# здесь) × наши пятна (затёртость хвата, кора, бирка, штамп, торец в краске) + затенение щелей (AO) и светлые
# кромки (Bevel). Наложение: трёхплоскостное (масштаб фактуры — в метрах, пиксели квадратные), у палок —
# цилиндрическое вдоль оси палки. Рельеф (карта нормалей) — из яркости той же фактуры.
# Кромки и щели считаются только в Cycles — то есть при запекании атласа; превью из сборки (EEVEE) их не
# показывает, честный вид — у .glb (check_*_glb.py).
# Средняя детальность: крупные спокойные формы, без мелкого шума (решение пользователя).
#
# Подключение: toon.toon_mat(name, …) сам вызывает look.post / look.bump для материалов из SPEC (по имени
# материала: точное имя или «имя.001»). Свет превью (две мягкие ступени) и контур (одна тонкая линия ~1,5 px тоном
# самой вещи) — TOON_DAY / OUTLINE ниже; preview.py и toon.set_toon_mode берут их отсюда.
# LOOK=now в окружении — старый процедурный вид (для сравнения).
import os
import math
import bpy
import numpy as np
from .nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz, vm, put, S

LOOK = os.environ.get('LOOK', 'D')
ON = LOOK == 'D'
TILES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tiles')

# материал → как его делать. kind: wood (палка, цилиндрическое наложение), board (доска, трёхплоскостное вдоль
# along), stone, wire, tape, paint (краска поверх металла с грунтом), inner (внутренность ящика), iron, own (наш
# процедурный цвет, только щели и кромки). base — наш основной цвет (для переноса пятен), target — во что
# перекрасить среднее фактуры, tint — множитель фактуры.
SPEC = {
    # инструменты тира 0
    'AxeStick': dict(kind='wood', base='#DCC6A0'), 'AxeKnot': dict(kind='wood', base='#DCC6A0', axis='Y'),
    'PickStick': dict(kind='wood', base='#DAC5A2'),
    'ShovelShaft': dict(kind='wood', base='#DDC8A3'), 'ShovelT': dict(kind='wood', base='#DDC8A3', axis='Y'),
    'StickEnd': dict(kind='own'), 'BoardCrack': dict(kind='own'), 'AxeTwine': dict(kind='own'),
    'PickStone': dict(kind='stone', tint=(1.04, 1.0, 0.90)), 'PickWedge': dict(kind='stone', tint=(1.0, 0.97, 0.88)),
    'AxeStone': dict(kind='stone', target='#6E7376'),
    'Wire': dict(kind='wire'), 'WireLoop': dict(kind='wire'),
    'PickTape': dict(kind='tape', base='#2E6BC6'),
    'Board': dict(kind='board', base='#C6C2B8', target='#BDB8AD', along='Z', width=0.45),
    # ящик хозяина toolbox_old
    'TbPaint': dict(kind='paint', base='#4C78B4'), 'TbLidPaint': dict(kind='paint', base='#5073A4'),
    'TbInside': dict(kind='inner'), 'TbTray': dict(kind='inner'), 'TbIron': dict(kind='iron'),
    'TbSkid': dict(kind='board', base=None, tint=(0.55, 0.50, 0.44), along='X', width=0.5),
}


# свои материалы модели (имена совпадают у разных моделей: Board, Wire …) — сборка зовёт set_model(...) до
# создания материалов; они главнее SPEC
OVERRIDE = {}
# пропорции регулярных фактур (картинка 1024² растянута из целого числа повторов): ширина / высота
ASPECT = {'roof_tiles_terracotta': 896 / 855, 'corrugated_faded': 936 / 862, 'brick_red': 924 / 960,
          'wood_pallet_grey': 982 / 768, 'wood_dark_oily': 982 / 928}


def set_model(d):
    OVERRIDE.clear()
    OVERRIDE.update(d)


def spec_of(name):
    for k, v in OVERRIDE.items():
        if name == k or name.startswith(k + '.'):
            return v
    for k, v in SPEC.items():
        if name == k or name.startswith(k + '.'):
            return v
    return None


def kind_of(name):
    s_ = spec_of(name)
    return s_['kind'] if s_ else None


def active(name):
    return ON and spec_of(name) is not None


# ---------- помощники ----------
def _tc(nt):
    return texco(nt, None)


def _gray(nt, c):
    n = nt.nodes.new('ShaderNodeRGBToBW')
    put(nt, n.inputs[0], c)
    return n.outputs[0]


def _mul(nt, c, k):
    return mixc(nt, 1.0, c, k if not isinstance(k, (int, float)) else (k, k, k, 1.0), 'MULTIPLY')


def _t4(c):
    c = hx(c) if isinstance(c, str) else c
    return (c[0], c[1], c[2], 1.0)


def _cavity(nt, dist=0.012):
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 16
    ao.only_local = True
    ao.inputs['Distance'].default_value = dist
    return maprange(nt, ao.outputs['AO'], 0.95, 0.45, 0.0, 1.0)


def _edge(nt, radius=0.0025, lo=0.04, hi=0.22):
    bv = nt.nodes.new('ShaderNodeBevel')
    bv.samples = 8
    bv.inputs['Radius'].default_value = radius
    g = nt.nodes.new('ShaderNodeNewGeometry')
    d = vm(nt, 'DOT_PRODUCT', bv.outputs['Normal'], g.outputs['Normal'])
    return maprange(nt, fm(nt, 'SUBTRACT', 1.0, d), lo, hi, 0.0, 1.0)


def _convex(nt, edge, cav):
    return fm(nt, 'MULTIPLY', edge, fm(nt, 'SUBTRACT', 1.0, fm(nt, 'MULTIPLY', cav, 1.5), clamp=True))


def _band(nt, x, a, b):
    return maprange(nt, x, a, b, 0.0, 1.0)


# ---------- фактуры ----------
_IMG, _MEAN = {}, {}


def _img(name):
    if name in _IMG:
        try:
            _IMG[name].name                      # постоянный Blender: сцену сбросили — картинки больше нет
        except ReferenceError:
            del _IMG[name]
    if name not in _IMG:
        im = bpy.data.images.load(os.path.join(TILES, name + '.png'), check_existing=True)
        im.colorspace_settings.name = 'sRGB'
        a = np.array(im.pixels[:], np.float32).reshape(-1, 4)[:, :3]
        lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
        _MEAN[name] = tuple(float(x) for x in lin.mean(0))
        _IMG[name] = im
    return _IMG[name]


def _fit(name, target):
    """множитель, который переводит средний цвет фактуры в target"""
    _img(name)
    t = hx(target) if isinstance(target, str) else target
    m = _MEAN[name]
    return (t[0] / max(m[0], 1e-3), t[1] / max(m[1], 1e-3), t[2] / max(m[2], 1e-3), 1.0)


def _tex(nt, img, vec):
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    t.interpolation = 'Cubic'
    t.extension = 'REPEAT'
    put(nt, t.inputs['Vector'], vec)
    return t.outputs['Color']


def triplanar(nt, name, width, sharp=6.0, seed=0.0, along='X', asp=None):
    """Трёхплоскостное наложение: ширина картинки = width м, пиксели квадратные. along — ось, вдоль которой
    ложится горизонталь картинки (волокна доски) на гранях, которые эту ось содержат."""
    img = _img(name)
    asp = asp or ASPECT.get(name) or img.size[0] / img.size[1]
    tc = _tc(nt)
    x, y, z = sepxyz(nt, tc.outputs['Object'])
    nx, ny, nz = sepxyz(nt, tc.outputs['Normal'])
    ws = [fm(nt, 'POWER', fm(nt, 'ABSOLUTE', n_), sharp) for n_ in (nx, ny, nz)]
    tot = fm(nt, 'ADD', fm(nt, 'ADD', ws[0], ws[1]), fm(nt, 'ADD', ws[2], 1e-4))
    planes = {'X': ((y, z), (x, z), (x, y)), 'Y': ((y, z), (x, z), (y, x)), 'Z': ((z, y), (z, x), (x, y))}[along]
    out = None
    for (a, b), w, off in zip(planes, ws, (0.13, 0.47, 0.71)):
        vec = combxyz(nt, fm(nt, 'ADD', fm(nt, 'DIVIDE', a, width), off + seed),
                      fm(nt, 'ADD', fm(nt, 'DIVIDE', b, width / asp), off * 1.7 + seed))
        col = _mul(nt, _tex(nt, img, vec), combxyz(nt, *(3 * [fm(nt, 'DIVIDE', w, tot)])))
        out = col if out is None else mixc(nt, 1.0, out, col, 'ADD')
    return out


def cylinder_map(nt, name, length, turns=1.0, axis='Z'):
    """Цилиндрическое наложение для палки: длина картинки вдоль оси = length м, по окружности — turns раз
    (картинка бесшовная — шов по окружности не виден)."""
    img = _img(name)
    tc = _tc(nt)
    x, y, z = sepxyz(nt, tc.outputs['Object'])
    a, b, ax = (x, y, z) if axis == 'Z' else ((x, z, y) if axis == 'Y' else (y, z, x))
    ang = fm(nt, 'ARCTAN2', b, a)
    vec = combxyz(nt, fm(nt, 'DIVIDE', ax, length), fm(nt, 'MULTIPLY', ang, turns / (2 * math.pi)))
    return _tex(nt, img, vec)


def _ratio(nt, c, base, lo=0.35, hi=1.4):
    r = mixc(nt, 1.0, c, _t4(base), 'DIVIDE')
    sx, sy, sz = sepxyz(nt, r)
    return combxyz(nt, *[fm(nt, 'MINIMUM', fm(nt, 'MAXIMUM', s_, lo), hi) for s_ in (sx, sy, sz)])


def _pow_ratio(nt, c, base, k, lo=0.25, hi=1.35):
    """наш рисунок (кора, затёртость хвата, штамп) контрастнее в k раз: (c/base)^k"""
    r = _ratio(nt, c, base, lo, hi)
    sx, sy, sz = sepxyz(nt, r)
    return combxyz(nt, *[fm(nt, 'POWER', s_, k) for s_ in (sx, sy, sz)])


def _paint_clean(nt, c, base, p, tex):
    """Краска: фактура там, где у нас краска; наш размытый переход «краска → грунт» (полоса конька, кайма крышки)
    — чёткий и рваный; бирка и пятна ржавчины — наши."""
    cr, cg, cb = sepxyz(nt, c)
    d = fm(nt, 'SUBTRACT', cb, cr)
    frac = maprange(nt, d, 0.02, (base[2] - base[0]) * 0.85, 0.0, 1.0)
    brk = noise(nt, p, 16.0, 3.0, (2.0, 6.0, 1.0))
    f2 = fm(nt, 'ADD', frac, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', brk, 0.5), 0.7))
    pm = maprange(nt, f2, 0.32, 0.40, 0.0, 1.0)                           # 1 — краска, 0 — грунт
    keep = maprange(nt, fm(nt, 'SUBTRACT', cr, cg), 0.03, 0.08, 0.0, 1.0)  # бирка и ржавчина
    dark = fm(nt, 'MULTIPLY', maprange(nt, _gray(nt, c), 0.10, 0.05, 0.0, 1.0), maprange(nt, d, 0.06, 0.02, 0.0, 1.0))
    keep = fm(nt, 'MAXIMUM', keep, dark)                                   # строки бирки, тёмные метки
    gb = max(0.02, 0.2126 * base[0] + 0.7152 * base[1] + 0.0722 * base[2])
    lum = fm(nt, 'MINIMUM', fm(nt, 'MAXIMUM', fm(nt, 'DIVIDE', _gray(nt, c), gb), 0.6), 1.05)
    paint = _mul(nt, tex, combxyz(nt, lum, lum, lum))
    pv = _band(nt, noise(nt, p, 7.0, 2.0, (4.0, 1.0, 3.0)), 0.35, 0.65)
    primer = mixc(nt, pv, hx('#8A8C87'), hx('#A4A59F'))
    return mixc(nt, keep, mixc(nt, pm, primer, paint), c)


def _tape(nt, base, cav, cvx):
    """изолента: матовая, захватанная — грязь пятнами, светлее затёрты кромки витков"""
    p = _tc(nt).outputs['Object']
    c = _mul(nt, _t4(base), (0.86, 0.88, 0.9, 1))
    g1 = _band(nt, noise(nt, p, 24.0, 2.0, (3.0, 1.0, 0.0)), 0.42, 0.66)
    c = mixc(nt, fm(nt, 'MULTIPLY', g1, 0.45), c, _mul(nt, c, (0.55, 0.52, 0.48, 1)))
    c = mixc(nt, fm(nt, 'MULTIPLY', cav, 0.6), c, hx('#141A26'))
    return mixc(nt, fm(nt, 'MULTIPLY', cvx, 0.55, clamp=True), c, mixc(nt, 0.5, c, (0.72, 0.75, 0.78, 1)))


# ---------- цвет ----------
def post(nt, c, name):
    s_ = spec_of(name)
    kind = s_['kind']
    p = _tc(nt).outputs['Object']
    cav = _cavity(nt, s_.get('cav_d', 0.015 if kind in ('paint', 'inner', 'iron', 'board', 'tile') else 0.008))
    edge = _edge(nt, 0.006 if kind in ('paint', 'inner', 'iron', 'tile') else 0.0018)
    cvx = _convex(nt, edge, cav)
    if kind == 'wood':
        t = cylinder_map(nt, 'wood_bleached', 0.36, 1.0, s_.get('axis', 'Z'))
        t = _mul(nt, t, (0.98, 0.90, 0.76, 1.0))                     # под нашу палитру: теплее и темнее
        c = _mul(nt, t, _pow_ratio(nt, c, hx(s_['base']), 1.4))       # затёртость хвата, кора — наши
        c = mixc(nt, fm(nt, 'MULTIPLY', cav, 0.48), c, hx('#2E2620'))
    elif kind == 'board':
        t = triplanar(nt, 'wood_bleached', s_.get('width', 0.5), along=s_.get('along', 'X'))
        t = _mul(nt, t, _fit('wood_bleached', s_['target']) if s_.get('target') else s_['tint'] + (1.0,))
        if s_.get('base'):
            c = _mul(nt, t, _ratio(nt, c, hx(s_['base']), 0.12, 1.6))    # штамп, торец в краске, подтёки — наши
        else:
            c = t
        c = mixc(nt, fm(nt, 'MULTIPLY', cav, 0.6), c, hx('#2A2520'))
    elif kind == 'stone':
        t = triplanar(nt, 'stone_flint', 0.17)
        c = _mul(nt, t, _fit('stone_flint', s_['target']) if s_.get('target') else s_['tint'] + (1.0,))
        c = mixc(nt, fm(nt, 'MULTIPLY', cav, 0.6), c, hx('#3B342C'))
    elif kind == 'wire':
        t = triplanar(nt, 'rust_iron', 0.09, seed=0.3)
        c = _mul(nt, t, (0.50, 0.42, 0.38, 1.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', cav, 0.6), c, hx('#15110E'))
        c = mixc(nt, fm(nt, 'MULTIPLY', cvx, 0.5), c, mixc(nt, 1.0, c, (1.35, 1.25, 1.15, 1), 'MULTIPLY'))
    elif kind == 'tape':
        c = _tape(nt, hx(s_['base']), cav, cvx)
    elif kind == 'paint':
        t = triplanar(nt, 'paint_blue_chipped', 0.85, sharp=8.0, seed=0.2)
        c = _paint_clean(nt, c, hx(s_['base']), p, t)
        # ржавчина по кромкам, в углах и внизу
        rust = _mul(nt, triplanar(nt, 'rust_iron', 0.30, seed=0.6), (0.72, 0.62, 0.55, 1.0))
        z = sepxyz(nt, p)[2]
        brk = _band(nt, noise(nt, p, 9.0, 2.0, (3.0, 1.0, 0.0)), 0.40, 0.62)
        m = fm(nt, 'MAXIMUM', fm(nt, 'MULTIPLY', cvx, 1.2), cav)
        if 'Lid' not in name:
            m = fm(nt, 'MAXIMUM', m, maprange(nt, z, 0.07, 0.035, 0.0, 0.9))
        c = mixc(nt, fm(nt, 'MULTIPLY', m, brk, clamp=True), c, rust)
        c = mixc(nt, fm(nt, 'MULTIPLY', cav, 0.36), c, hx('#2A2520'))
    elif kind == 'iron':
        t = _mul(nt, triplanar(nt, 'rust_iron', 0.18, seed=0.9), (0.55, 0.48, 0.44, 1.0))
        c = mixc(nt, _band(nt, noise(nt, p, 6.0, 2.0, (5.0, 0.0, 0.0)), 0.4, 0.6), c, t)
        c = mixc(nt, fm(nt, 'MULTIPLY', cav, 0.6), c, hx('#1A1714'))
        c = mixc(nt, fm(nt, 'MULTIPLY', cvx, 0.6), c, hx('#9C968C'))
    elif kind == 'inner':
        t = triplanar(nt, 'paint_blue_chipped', 0.55, seed=0.4)
        c = _mul(nt, mixc(nt, 0.6, t, _gray(nt, t)), 0.62)
        c = mixc(nt, fm(nt, 'MULTIPLY', cav, 0.6), c, hx('#2A2520'))
    elif kind == 'tile':
        # общий случай: фактура, перекрашенная в наш основной цвет, × наши крупные пятна (грязь снизу, выгоревший
        # верх, затёртые кромки) — (c / base)^k
        t = triplanar(nt, s_['tile'], s_.get('width', 0.5), s_.get('sharp', 6.0), s_.get('seed', 0.0),
                      s_.get('along', 'X'))
        t = _mul(nt, t, _fit(s_['tile'], s_.get('target', s_['base'])))
        k = s_.get('k', 1.0)
        if k > 0:
            t = _mul(nt, t, _pow_ratio(nt, c, hx(s_['base']), k, 0.3, 1.4))
        c = mixc(nt, fm(nt, 'MULTIPLY', cav, s_.get('cav', 0.55)), t, hx('#2A2520'))
        if s_.get('edge', 0) > 0:
            c = mixc(nt, fm(nt, 'MULTIPLY', cvx, s_['edge'], clamp=True), c, _mul(nt, c, 1.3))
    else:  # own
        c = mixc(nt, fm(nt, 'MULTIPLY', cav, 0.6), c, hx('#2E2620'))
        c = mixc(nt, fm(nt, 'MULTIPLY', cvx, 0.4), c, _mul(nt, c, 1.2))
    return c


# ---------- рельеф: из яркости той же фактуры (рельеф совпадает с рисунком) ----------
def bump(nt, name):
    s_ = spec_of(name)
    kind = s_['kind']
    if kind == 'wood':
        h = _gray(nt, cylinder_map(nt, 'wood_bleached', 0.36, 1.0, s_.get('axis', 'Z')))
        return h, 0.55, 0.0015
    if kind == 'board':
        return _gray(nt, triplanar(nt, 'wood_bleached', s_.get('width', 0.5), along=s_.get('along', 'X'))), 0.5, 0.0015
    if kind == 'stone':
        return _gray(nt, triplanar(nt, 'stone_flint', 0.17)), 0.5, 0.0015
    if kind == 'wire':
        return _gray(nt, triplanar(nt, 'rust_iron', 0.09, seed=0.3)), 0.45, 0.0008
    if kind == 'paint':
        return _gray(nt, triplanar(nt, 'paint_blue_chipped', 0.85, sharp=8.0, seed=0.2)), 0.5, 0.002
    if kind == 'inner':
        return fm(nt, 'MULTIPLY', _gray(nt, triplanar(nt, 'paint_blue_chipped', 0.55, seed=0.4)), 0.6), 0.4, 0.002
    if kind == 'iron':
        return _gray(nt, triplanar(nt, 'rust_iron', 0.18, seed=0.9)), 0.5, 0.001
    if kind == 'tile':
        t = triplanar(nt, s_['tile'], s_.get('width', 0.5), s_.get('sharp', 6.0), s_.get('seed', 0.0),
                      s_.get('along', 'X'))
        return fm(nt, 'MULTIPLY', _gray(nt, t), s_.get('bump', 1.0)), 0.45, 0.002
    if kind == 'tape':
        p = _tc(nt).outputs['Object']
        return fm(nt, 'MULTIPLY', noise(nt, p, 30.0, 1.0, (2.0, 0.0, 0.0), stretch=(1.0, 1.0, 0.3)), 0.12), 0.35, 0.0008
    return None


# ---------- свет превью (тун-шейдер) и контур ----------
# Две мягкие ступени света (ширина перехода 0,085 вместо 0,03), тень чуть холоднее. В игре — те же числа в look.ts.
TOON_DAY = {'now': {}, 'D': dict(P_s0=0.56, P_s1=0.80, P_s2=1.0, P_t1=0.35, P_w=0.085, P_t2=0.62, P_w2=0.085,
                                 P_ao=0.6)}
STINT = {'D': (0.78, 0.84, 1.0, 1)}
# контур: (рисовать, размытие маски px, усиление, затемнение тона вещи) — одна линия ~1,5 px тоном самой вещи,
# только внешний силуэт; None — как было (3 px коричнево-чёрный + Freestyle).
OUTLINE = {'now': None, 'D': (True, 3.0, 4.5, 0.36)}
INNER = {'now': None, 'D': 0.0}     # внутренние линии Freestyle: 0 — нет

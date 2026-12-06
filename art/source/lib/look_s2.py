# Расширение стиля «фактуры» (look.py) для моделей потока 2: предметы, точки добычи, косилка.
# look.py не меняется: install() подменяет look.post / look.bump так, что новый вид материала kind='gen'
# обрабатывается здесь, а все прежние виды — как раньше.
#
# kind='gen' — общий случай «фактура × наши пятна»:
#   tile    — имя фактуры из lib/tiles;
#   map     — 'tri' (трёхплоскостное, по умолчанию) или 'cyl' (цилиндрическое вдоль оси axis — палки, трубы, ветки);
#   width   — ширина картинки в метрах ('tri'); length / turns / axis — для 'cyl';
#   along   — ось волокон для 'tri' (как в look.triplanar);
#   target  — во что перекрасить средний цвет фактуры (по умолчанию base); tint — множитель поверх;
#   sat     — насыщенность фактуры до перекраски (0 — серая, 1 — как есть): так фактура даёт рисунок,
#             а цвет — наш;
#   base, k — наш процедурный цвет c переносится как (c / base)^k: износ, пятна, бирки, ржавчина остаются нашими;
#   keep    — (порог, ширина): там, где наш цвет сильно отличается от base по оттенку (бирка, рисунок, наклейка),
#             берётся наш цвет как есть, без фактуры;
#   cav, cav_col — затенение щелей; edge — светлые кромки (доля); edge_col — цвет кромки (по умолчанию c × 1,3);
#   bump    — сила рельефа из яркости фактуры (0 — без рельефа);
#   contrast — усиление рисунка фактуры вокруг среднего цвета (1 — как есть; предметы P2 — 1,6–2,2).
# Подключение в сборке:  from lib import look, look_s2;  look_s2.install();  look.set_model({...})
import math
from . import look
from .nodes import hx, fm, mixc, maprange, sepxyz, combxyz, vm

_orig_post = look.post
_orig_bump = look.bump


def _gray_mix(nt, c, sat):
    if sat >= 0.999:
        return c
    g = look._gray(nt, c)
    return mixc(nt, 1.0 - sat, c, combxyz(nt, g, g, g))


def _fit_sat(name, target, sat):
    """множитель, который переводит средний цвет (обесцвеченной на sat) фактуры в target"""
    look._img(name)
    m = look._MEAN[name]
    if sat < 0.999:
        g = 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]
        m = tuple(sat * x + (1 - sat) * g for x in m)
    t = hx(target) if isinstance(target, str) else target
    return (t[0] / max(m[0], 1e-3), t[1] / max(m[1], 1e-3), t[2] / max(m[2], 1e-3), 1.0)


def _sample(nt, s_):
    name = s_['tile']
    if s_.get('map', 'tri') == 'cyl':
        return look.cylinder_map(nt, name, s_.get('length', 0.4), s_.get('turns', 1.0), s_.get('axis', 'Z'))
    return look.triplanar(nt, name, s_.get('width', 0.5), s_.get('sharp', 6.0), s_.get('seed', 0.0),
                          s_.get('along', 'X'))


def gen_post(nt, c, s_):
    kind_paint = s_.get('hard', False)
    cav = look._cavity(nt, s_.get('cav_d', 0.012))
    edge = look._edge(nt, s_.get('edge_r', 0.004 if kind_paint else 0.002))
    cvx = look._convex(nt, edge, cav)
    sat = s_.get('sat', 1.0)
    t = _gray_mix(nt, _sample(nt, s_), sat)
    t = look._mul(nt, t, _fit_sat(s_['tile'], s_.get('target', s_['base']), sat))
    if s_.get('contrast', 1.0) != 1.0:          # рисунок фактуры ярче: base + (t − base) × contrast
        b0 = hx(s_.get('target', s_['base']))[:3]
        kc = s_['contrast']
        t = vm(nt, 'ADD', vm(nt, 'MULTIPLY', vm(nt, 'SUBTRACT', t, b0), (kc, kc, kc)), b0)
    if s_.get('tint'):
        t = look._mul(nt, t, tuple(s_['tint']) + (1.0,))
    k = s_.get('k', 1.0)
    out = t
    if k > 0:
        out = look._mul(nt, t, look._pow_ratio(nt, c, hx(s_['base']), k, s_.get('lo', 0.3), s_.get('hi', 1.4)))
    if s_.get('keep'):
        thr, w = s_['keep']
        b = hx(s_['base'])
        # отличие оттенка: |c/|c| − b/|b||, грубо — по разнице нормированных каналов
        cr, cg, cb = sepxyz(nt, c)
        sm = fm(nt, 'ADD', fm(nt, 'ADD', cr, cg), fm(nt, 'ADD', cb, 1e-3))
        bs = b[0] + b[1] + b[2] + 1e-3
        d = fm(nt, 'ADD', fm(nt, 'ADD',
                             fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'DIVIDE', cr, sm), b[0] / bs)),
                             fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'DIVIDE', cg, sm), b[1] / bs))),
               fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'DIVIDE', cb, sm), b[2] / bs)))
        km = maprange(nt, d, thr, thr + w, 0.0, 1.0)
        out = mixc(nt, km, out, c)
    out = mixc(nt, fm(nt, 'MULTIPLY', cav, s_.get('cav', 0.5)), out, hx(s_.get('cav_col', '#2A2520')))
    if s_.get('edge', 0) > 0:
        ec = hx(s_['edge_col']) if s_.get('edge_col') else look._mul(nt, out, 1.3)
        out = mixc(nt, fm(nt, 'MULTIPLY', cvx, s_['edge'], clamp=True), out, ec)
    return out


def post(nt, c, name):
    s_ = look.spec_of(name)
    if s_ and s_['kind'] == 'gen':
        return gen_post(nt, c, s_)
    return _orig_post(nt, c, name)


def bump(nt, name):
    s_ = look.spec_of(name)
    if s_ and s_['kind'] == 'gen':
        b = s_.get('bump', 1.0)
        if b <= 0:
            return None
        return fm(nt, 'MULTIPLY', look._gray(nt, _sample(nt, s_)), b), 0.45, s_.get('bump_d', 0.0015)
    return _orig_bump(nt, name)


def install():
    # постоянный Blender (blender_server.py) держит модули между запусками, а сцену сбрасывает: картинки фактур
    # из кэша look._IMG уже удалены — кэш чистим
    for k in list(look._IMG):
        try:
            look._IMG[k].name
        except ReferenceError:
            del look._IMG[k]
    look.post = post
    look.bump = bump

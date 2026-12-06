# Предметы P2, пакет 4б (поток 2) — холодное оружие старших тиров, контейнер art/export/items_p2b.glb.
# Силуэтный тест (Каталог 3.2): стальной клинок — широкий прямой тесак с гардой; электродубинка — короткая дубинка
# с двумя рогами; молот — длинная рукоять с массивным коробом; пробойник — самая длинная прямая линия с двумя
# остриями.
#   wpn_steel_blade — тир 2: тесак — широкий прямой клинок со скосом обуха, стальная гарда-пластина на двух болтах,
#                     рукоять из стальных накладок на болтах, обмотана бирюзовой тканью. 0,85 м, одной правой.
#   wpn_stun_baton  — тир 2+: дубинка из трубы легированной стали, на конце два медных рога-контакта, у гарды —
#                     банка конденсатора, провода в оплётке вдоль тела; между рогами — холодное мерцание
#                     (свечение BatonArc на кончиках рогов). 0,70 м.
#   wpn_ti_hammer   — тир 3: кувалда — голова-короб из титана с окнами облегчения, бойки из легированной стали
#                     с побежалостью, рукоять-труба с паракордом. 1,10 м, голова 0,35 × 0,18 × 0,18.
#   wpn_w_breaker   — тир 3: двуручная пешня — прямое титановое древко с двумя обмотанными хватами, впереди гранёный
#                     вольфрамовый наконечник, сзади второй, короче. 1,50 м.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p2b/build_items_p2b.py              (→ items_p2b.blend)
#   Blender -b art/source/items_p2b/items_p2b.blend --python art/source/items_p2b/export_items_p2b.py
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p2b.glb   (кадры)
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2b.glb kind=item
#   затем длинные с обрезкой (как в Minecraft, решение пользователя):
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2b.glb kind=item crop=auto roots=wpn_stun_baton,wpn_ti_hammer,wpn_w_breaker
#
# Переделка 2026-12-06 (правила качества): круглое — 64 сегмента, материалы набора оружия (титан без «камуфляжа»,
# светлая сталь с рисками, резина с рёбрами), тесак — с долом, рикассо и темляком; дубинка — рёбристая резиновая
# рукоять, синяя банка конденсатора, кнопка и индикатор; молот — бойки с фаской; пешня — гранёные наконечники.
# Оси — lib/items_s2.py: начало — grip_r; рабочий конец −Z, конец рукояти +Z, кромка бьёт в −Y, ±X — плоские.
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'wpn_kit')]:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'items_p2c'))
from lib import geo, items_s2 as IT, items_p1 as K, items_p2 as Q
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco
import wpn_kit as W        # набор оружия (items_p2c/wpn_kit.py): 64 сегмента на круглом, материалы, части

rad = math.radians
W.setup()
STOW_R, BLADE_R = Q.STOW_R, Q.BLADE_R


# ======================================================================================================
# ---------- wpn_steel_blade ----------
SB_G = -0.092           # гарда


def build_steel_blade(off):
    it = IT.Item('wpn_steel_blade', off)
    it.node('haft_b', (0, 0, 0))
    it.node('head', (0, 0, SB_G))
    it.node('Details')
    fuller = lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', K.band(nt, sepxyz(nt, p)[1], 0.004, 0.012, 0.0015),
                                             K.band(nt, sepxyz(nt, p)[2], -0.56, SB_G - 0.03, 0.01)), c, hx('#5A6066'))
    m_bl = W.bright('BladeSteel', '#AEB3B8', 51.0, axis='Z', extra=Q.chain(Q.edge_strip('Y', -0.058, -0.046,
                                                                                          '#E4E6E2'), fuller))
    m_dk = W.blued('GuardSteel', '#454E5A', 52.0, axis='Z', extra=Q.rust(0.3, 6.0, 52.0))
    # клинок: обух +Y, кромка −Y; скос обуха к острию
    poly = Q.rounded([(0.030, SB_G - 0.004), (0.031, -0.55), (0.020, -0.62), (-0.004, -0.690), (-0.040, -0.748),
                      (-0.054, -0.712), (-0.058, -0.63), (-0.058, -0.30), (-0.050, SB_G - 0.004)], 0.014, 5)
    t_out = [0.0042 if y > 0.01 else 0.0011 for y, z in poly]
    it.part('Blade', K.slab(poly, t_out, 0.006, lambda y, z: 0.0046), m_bl, 'head', uvw=1.5)
    # гарда-пластина: две половины на двух болтах
    it.part('Guard', Q.side([(-0.070, SB_G - 0.004), (0.054, SB_G - 0.004), (0.060, SB_G + 0.002),
                             (0.056, SB_G + 0.010), (-0.066, SB_G + 0.010), (-0.074, SB_G + 0.004)], 0.013, 0.004, 4),
            m_dk, 'head', uvw=0.9)
    for y in (-0.050, 0.038):
        Q.bolt_pair(it, (0, y, SB_G), 'X', 0.0145, r=0.0055, h=0.004)
    # рукоять: стальные накладки на болтах, середина обмотана бирюзовой тканью
    gp = [(-0.024, SB_G + 0.008), (0.022, SB_G + 0.008), (0.020, 0.06), (0.024, 0.098), (0.016, 0.112),
          (-0.012, 0.114), (-0.026, 0.100), (-0.021, 0.06)]
    for sx in (-1, 1):
        it.part('Scale', K.slab(gp, 0.0028, 0.004, 0.0040, off=sx * 0.0072), m_dk, 'haft_b', uvw=1.0)
    for z in (SB_G + 0.022, 0.092):
        Q.bolt_pair(it, (0, -0.001, z), 'X', 0.0115, r=0.0050, h=0.003)
    it.part('Wrap', Q.board(-0.062, 0.074, 0.050, 0.047, 0.026, r=0.006, yoff=-0.001), Q.cloth_wrap(), 'haft_b',
            uvw=1.0)
    # навершие с отверстием и темляк
    it.part('Pommel', Q.side([(-0.024, 0.104), (0.020, 0.104), (0.026, 0.120), (0.010, 0.132), (-0.016, 0.132),
                              (-0.030, 0.120)], 0.0085, 0.004, 3, holes=[Q.circle(-0.002, 0.120, 0.005, 16)]), m_dk,
            'haft_b', uvw=0.4)
    pts = [(0.0, -0.002, 0.120)] + [(0.005 * math.sin(a), -0.002 + 0.018 * math.sin(a),
                                     0.120 + 0.045 * (1 - math.cos(a)) * 0.5) for a in
                                    [math.pi * 2 * k / 16 for k in range(1, 16)]]
    it.part('Lanyard', K.tube(pts + [pts[0]], 0.0026, seg=8, up=(1, 0, 0), cap0=False, cap1=False),
            Q.cloth_wrap('LanyardTurq', axis='Z', pitch=0.006), 'Details', uvw=0.3)
    it.empty('grip_r', (0, 0, 0))
    it.empty('blade', (0, -0.058, -0.42), BLADE_R)
    it.empty('stow', (-0.02, 0.0, -0.22), STOW_R)
    return it


# ---------- wpn_stun_baton ----------
SN_E = -0.600           # конец трубы


def arc_mask(nt, p):
    return maprange(nt, sepxyz(nt, p)[2], SN_E - 0.072, SN_E - 0.085, 0.0, 1.0)


def build_stun_baton(off):
    it = IT.Item('wpn_stun_baton', off)
    it.node('Body')
    it.node('Details')
    m_al = W.blued('BatonTube', '#4A535E', 61.0, axis='Z')
    m_cu = Q.copper('BatonCopper')
    m_cap = Q.plastic('BatonCap', '#2F5FA8', seed=62.0, gloss=0.6, extra=lambda nt, p, n, c: mixc(
        nt, K.band(nt, K.angle(nt, p, 'Z'), -0.25, 0.25, 0.02), c, hx('#E8E8E8')))
    m_gr = W.rubber_pad('BatonGrip')
    m_wire = Q.metal('BraidWire', '#2E3A4A', tile='rubber_black', sat=0.2, gloss=0.3, width=0.04,
                     extra=Q.turns('Z', 0.006, '#7A8A9A', 0.5))
    m_arc = Q.glow('BatonArc', off='#B5703C', on='#B8E4FA', k=0.55, mask=arc_mask)
    # труба, рукоять в резине, гарда-шайба, навершие
    it.part('Tube', Q.cyl(0.0165, -0.075, SN_E, seg=10, cap0=False), m_al, 'Body', uvw=1.0)
    gpr = [(0.0, 0.108), (0.016, 0.106), (0.0215, 0.096), (0.0200, 0.060), (0.0205, 0.0), (0.0215, -0.064),
           (0.0175, -0.075)]                             # рёбра резины — в текстуре (rubber_pad)
    it.part('Grip', Q.lathe_at(gpr, seg=10, cap1=False), m_gr, 'Body', uvw=1.0)
    it.part('Button', Q.lathe_at([(0.0, 0.0), (0.0060, 0.0), (0.0060, 0.004), (0.0045, 0.0065), (0.0, 0.007)],
                                 axis='Y', at=(0, -0.0210, -0.040)), Q.plastic('BatonBtn', '#D8402A', seed=63.0),
            'Details', uvw=0.05)
    for v in it.parts[-1].data.vertices:
        v.co.y = -0.0195 - (v.co.y + 0.0210)
    it.part('Guard', Q.cyl(0.031, -0.084, -0.074, seg=12), m_al, 'Body', uvw=0.5)
    it.part('Pommel', Q.lathe_at([(0.0, 0.120), (0.014, 0.119), (0.022, 0.110), (0.022, 0.104)], seg=10,
                                 cap1=False), m_al, 'Body', uvw=0.4)
    # банка конденсатора у гарды (сзади, +Y), хомуты
    cz0, cz1 = -0.098, -0.190
    it.part('Capacitor', Q.lathe_at([(0.0, cz0), (0.020, cz0), (0.021, cz0 - 0.006), (0.021, cz1 + 0.006),
                                     (0.019, cz1), (0.0, cz1)], seg=12, at=(0, 0.036, 0)), m_cap, 'Body', uvw=0.9)
    it.part('CapTop', Q.lathe_at([(0.0, cz0 + 0.003), (0.0195, cz0 + 0.002), (0.0205, cz0 - 0.002)],
                                 at=(0, 0.036, 0), cap1=False), W.bright('CapAlu', '#C8CCD0', 64.0), 'Details', uvw=0.1)
    for z in (cz0 - 0.018, cz1 + 0.018):
        it.part('Clamp', K.box((0.030, 0.064, 0.008), 0.003, (0, 0.020, z)), W.bright('ClampSteel', '#C2C6C8', 12.0),
                'Details', uvw=0.3)
    # два провода в оплётке вдоль трубы — от банки к рогам
    for sx in (-1, 1):
        pts = [(sx * 0.008, 0.040, cz1 + 0.004), (sx * 0.010, 0.026, cz1 - 0.040), (sx * 0.011, 0.020, -0.40),
               (sx * 0.010, 0.019, SN_E + 0.03), (sx * 0.006, 0.016, SN_E - 0.004)]
        it.part('Wire', K.tube(pts, 0.0042, seg=12, up=(0, 1, 0)), m_wire, 'Body', uvw=0.7)
    # изолирующая головка и два медных рога-контакта (вилка в плоскости удара)
    it.part('Head', Q.lathe_at([(0.0175, SN_E + 0.012), (0.021, SN_E + 0.006), (0.021, SN_E - 0.026),
                                (0.014, SN_E - 0.036), (0.0, SN_E - 0.038)], seg=10, cap0=False),
            Q.graphite('BatonHead', '#2B2E33'), 'Body', uvw=0.6)
    for sy in (-1, 1):
        pts = [(0, sy * 0.008, SN_E - 0.030), (0, sy * 0.022, SN_E - 0.050), (0, sy * 0.034, SN_E - 0.070),
               (0, sy * 0.032, SN_E - 0.090)]
        it.part('Horn', K.tube(pts, [0.0062, 0.0058, 0.0052, 0.0046], seg=16, up=(1, 0, 0)), m_cu, 'Body', uvw=0.6)
        it.part('HornTip', geo.bm_ico(0.0068, 2), m_arc, 'Body', uvw=0.3)
        it.parts[-1].data.transform(K.T(0, sy * 0.032, SN_E - 0.090))
    it.empty('grip_r', (0, 0, 0))
    it.empty('head', (0, -0.035, SN_E - 0.06), BLADE_R)
    it.empty('fx_arc', (0, 0, SN_E - 0.088), BLADE_R)
    it.empty('stow', (-0.02, 0.0, -0.20), STOW_R)
    return it


# ======================================================================================================
# ---------- wpn_ti_hammer ----------
HM_Z = -0.62            # центр головы
HM_L, HM_H, HM_W = 0.175, 0.090, 0.085   # полудлина (Y), полувысота (Z), полуширина (X) короба


def build_ti_hammer(off):
    it = IT.Item('wpn_ti_hammer', off)
    Q.head_nodes(it, -0.25, HM_Z)
    m_ti = W.titanium('HammerTi')
    m_face = Q.alloy('HammerFace', Q.temper('absY', HM_L + 0.013, HM_L - 0.016), seed=71.0)
    m_core = Q.graphite('HammerCore', '#25272B')
    # боковые щёки короба (±X) с двумя окнами облегчения
    L, H = HM_L - 0.035, HM_H
    outer = [(-L, HM_Z - H), (L, HM_Z - H), (L, HM_Z + H), (-L, HM_Z + H)]
    win = lambda cy: [(cy - 0.042, HM_Z - 0.050), (cy + 0.042, HM_Z - 0.050), (cy + 0.048, HM_Z - 0.040),
                      (cy + 0.048, HM_Z + 0.040), (cy + 0.042, HM_Z + 0.050), (cy - 0.042, HM_Z + 0.050),
                      (cy - 0.048, HM_Z + 0.040), (cy - 0.048, HM_Z - 0.040)]
    for sx in (-1, 1):
        it.part('Cheek', Q.prism_holes(outer, [win(-0.074), win(0.074)], 0.009, off=sx * (HM_W - 0.009)), m_ti,
                'head', uvw=1.4, smooth=False)
    # верх и низ короба — сплошные пластины; внутри — тёмный сердечник (виден в окнах)
    for sz in (-1, 1):
        it.part('Plate', K.box((HM_W * 2, L * 2, 0.016), 0.004, (0, 0, HM_Z + sz * (H - 0.008))), m_ti, 'head',
                uvw=1.2)
    it.part('Core', K.box((0.090, L * 2 - 0.01, H * 2 - 0.03), 0.004, (0, 0, HM_Z)), m_core, 'head', uvw=0.8)
    # бойки из легированной стали: квадратные с фаской, по обоим концам
    for sy in (-1, 1):
        it.part('Face', K.box((HM_W * 2 + 0.010, 0.050, H * 2 + 0.010), 0.010, (0, sy * (HM_L - 0.012), HM_Z)),
                m_face, 'head', uvw=1.2)
    for sy in (-1, 1):
        for sz in (-1, 1):
            Q.hexbolt(it, (HM_W + 0.002, sy * (L - 0.016), HM_Z + sz * (H - 0.022)), 'X', r=0.0065, h=0.006)
    ti_r = 0.019
    it.part('HaftA', Q.cyl(ti_r, HM_Z + H, -0.25, seg=10, cap0=False, cap1=False), W.titanium('TiTube'), 'haft_a',
            uvw=1.0)
    it.part('HaftB', Q.cyl(ti_r, -0.25, 0.46, seg=10, cap0=False, cap1=False), W.titanium('TiTube'), 'haft_b',
            uvw=1.0)
    it.part('EndCap', Q.lathe_at([(0.0, 0.485), (ti_r * 0.8, 0.483), (ti_r + 0.004, 0.472), (ti_r + 0.004, 0.452),
                                  (ti_r, 0.448)], seg=10, cap1=False), Q.graphite(), 'haft_b', uvw=0.5)
    it.part('Collar', Q.cyl(ti_r + 0.006, HM_Z + H, HM_Z + H + 0.05, seg=10), m_ti, 'head', uvw=0.6)
    W.wrap_simple(it, 'haft_b', 0.06, 0.44, ti_r, Q.paracord())
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.40))
    it.empty('head', (0, -HM_L, HM_Z), BLADE_R)
    it.empty('stow', (-0.03, 0.0, -0.10), STOW_R)
    return it


# ---------- wpn_w_breaker ----------
WB_F, WB_R = -0.88, 0.44        # концы древка: перед и зад


def facet_tip(z0, length, r, back=False, seg=6):
    """гранёный вольфрамовый наконечник: шестигранная пирамида с поясом"""
    s = 1 if back else -1
    return Q.lathe_at([(r * 0.85, z0), (r, z0 + s * 0.012), (r * 0.95, z0 + s * length * 0.35),
                       (0.0, z0 + s * length)], seg=seg, cap0=True)


def build_w_breaker(off):
    it = IT.Item('wpn_w_breaker', off)
    it.node('Body')
    it.node('Details')
    m_ti = W.titanium('TiTube')
    m_w = Q.tungsten()
    m_col = W.titanium('BreakerCollar', base='#62677A', seed=81.0)
    r = 0.0175
    it.part('Shaft', Q.cyl(r, WB_F, WB_R, seg=10, cap0=False, cap1=False), m_ti, 'Body', uvw=1.0)
    # обжимные муфты и наконечники
    for z0, z1 in ((WB_F + 0.05, WB_F - 0.004), (WB_R - 0.05, WB_R + 0.004)):
        it.part('Collar', Q.lathe_at([(r, z0), (r + 0.0055, z0 + (z1 - z0) * 0.15), (r + 0.0055, z1)], seg=10,
                                     cap0=False), m_col, 'Body', uvw=0.5)
    it.part('TipFront', facet_tip(WB_F - 0.004, 0.13, 0.024), m_w, 'Body', uvw=0.8, smooth=False)
    it.part('TipBack', facet_tip(WB_R + 0.004, 0.06, 0.019, back=True), m_w, 'Body', uvw=0.6, smooth=False)
    # два хвата паракордом и упорное кольцо перед передним хватом
    W.wrap_simple(it, 'Body', -0.10, 0.14, r, Q.paracord())
    W.wrap_simple(it, 'Body', -0.54, -0.30, r, Q.paracord(), name='Wrap2')
    it.part('StopRing', Q.cyl(r + 0.0075, -0.565, -0.552, seg=10), m_col, 'Body', uvw=0.3)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, -0.42))
    it.empty('tip', (0, 0, WB_F - 0.134), BLADE_R)
    it.empty('stow', (-0.03, 0.0, -0.20), STOW_R)
    return it


# ======================================================================================================
BUILDERS = {'wpn_steel_blade': build_steel_blade, 'wpn_stun_baton': build_stun_baton,
            'wpn_ti_hammer': build_ti_hammer, 'wpn_w_breaker': build_w_breaker}
ORDER = list(BUILDERS)
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((1.5 * k, 0.0, 0.0))
Q.finish(HERE, 'items_p2b', ORDER)

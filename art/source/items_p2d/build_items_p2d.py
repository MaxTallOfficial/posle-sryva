# Предметы P2, пакет 4г (поток 2) — гранаты, приманки и заряды, контейнер art/export/items_p2d.glb.
# Силуэтный тест (Каталог 3.5): белая шайба, высокий цилиндр, бублик с ручкой, бублик на треноге, фляга с горлышком,
# кирпичик с тумблером (банка с фитилём — thr_can_grenade, P1).
#   thr_noise_lure — белая шайба детектора дыма из умного дома корпорации, к ней изолентой примотана тёмная батарея,
#                    голубой светодиод (свечение LureLed). ⌀ 0,18 × 0,08.
#   thr_smoke      — самодельная дымовая шашка: высокий жестяной цилиндр, охристая полоса, тёмная крышка, запальный
#                    шнур, кольцо-колпачок на цепочке (узел pin). ⌀ 0,08 × 0,22.
#   thr_emp        — медная катушка-бублик, в окошке посередине — кристалл кварца (свечение EmpCrystal), ручка —
#                    банка конденсатора (рецепт виден). ⌀ 0,20 × 0,10, ручка 0,12.
#   thr_emp_trap   — та же катушка лёжа на треноге-нажимной пластине, сбоку плата с усиком-антенной и голубым
#                    светодиодом «взведено» (свечение TrapLed). ⌀ 0,35 × 0,15.
#   thr_thermite   — алюминиевая фляга со стёртой гравировкой, на горлышке тёмный колпачок-запал (узел cap). ⌀ 0,10 × 0,20.
#   thr_charge     — кирпичик заряда, обмотанный светлой лентой, сверху жёлтый тумблер (узел switch) и провод к
#                    простому взрывателю, светодиод (свечение ChargeLed, холодный белый). 0,22 × 0,12 × 0,10.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p2d/build_items_p2d.py              (→ items_p2d.blend)
#   Blender -b art/source/items_p2d/items_p2d.blend --python art/source/items_p2d/export_items_p2d.py
#   python3 art/source/lib/item_shots.py / icon_render.py — см. export_items_p2d.py
#
# Переделка 2026-12-06: круглое — 64 сегмента (набор items_p2c/wpn_kit.py), металл шашки и фляги — светлая сталь с
# рисками (без «мрамора»), лента заряда — тканая, пластик детектора — без тёмных разводов.
# Оси — lib/items_s2.py: мелочи лежат дном на −Z, «лицом» (светодиод, надпись) к −Y; начало — grip_r.
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'wpn_kit')]:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'items_p2c'))
from lib import geo, items_s2 as IT, items_p1 as K, items_p2 as Q
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco
import wpn_kit as W
WK = W                     # (в build_charge имя W занято шириной)
# набор оружия (items_p2c/wpn_kit.py): 64 сегмента на круглом, материалы, части

rad = math.radians
W.setup()                  # переделка 2026-12-06: круглое ≥ 64 сегментов (мелочь < 1 см — 16), фаски в 2 сегмента


def tape_tex(base_seed=0.0):
    return Q.chain(Q.turns('X', 0.030, '#8E8A7E', 0.4, slant=0.0), Q.spots('#B8B2A2', 0.4, 12.0, base_seed, 0.6))


def coil_build(nt, g):
    """медная обмотка катушки: витки поперёк бублика (полосы по углу вокруг оси Z)"""
    p = texco(nt, None).outputs['Object']
    a = K.angle(nt, p, 'Z')
    d = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'MULTIPLY', a, 48 / (2 * math.pi))), 0.5))
    c = mixc(nt, maprange(nt, d, 0.30, 0.46, 0.0, 1.0), hx('#D08048'), hx('#7A3E1C'))
    c = K.spots(nt, p, c, '#5E8A6E', 0.45, 9.0, 3.0, thr=0.66)            # патина пятнами
    return K.spots(nt, p, c, '#E4A070', 0.4, 14.0, 5.0, thr=0.64)


def emp_coil(it, nd, z, m_coil, m_frame, m_cr, R=0.068, r=0.030):
    it.part('Coil', K.ring(R, r, 16, 8, (0, 0, z), flat=0.8), m_coil, nd, uvw=1.3)
    it.part('Window', Q.lathe_at([(0.040, z - 0.020), (0.042, z - 0.018), (0.042, z + 0.018), (0.040, z + 0.020)],
                                 seg=12, cap0=False, cap1=False), m_frame, nd, uvw=0.6)
    # кристалл кварца: шестигранный столбик с острыми концами
    it.part('Crystal', Q.lathe_at([(0.0, z - 0.030), (0.016, z - 0.016), (0.016, z + 0.014), (0.0, z + 0.034)], seg=6,
                                  cap0=False, cap1=False), m_cr, nd, uvw=0.5, smooth=False)
    for a in (0, 120, 240):              # спицы окошка
        ax = rad(a)
        it.part('Spoke', K.tube([(0.018 * math.cos(ax), 0.018 * math.sin(ax), z),
                                 (0.041 * math.cos(ax), 0.041 * math.sin(ax), z)], 0.003, seg=4), m_frame, nd, uvw=0.2)


# ======================================================================================================
def build_noise_lure(off):
    it = IT.Item('thr_noise_lure', off)
    it.node('Body')
    it.node('Details')
    R, H = 0.090, 0.050
    m_wh = W.plastic('DetectorWhite', '#ECEBE5', seed=11.0, extra=Q.chain(
        lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(
            nt, 'FRACT', fm(nt, 'DIVIDE', K.radial(nt, p, 'Z'), 0.010)), 0.5)), 0.32, 0.42, 0.0, 0.5),
            maprange(nt, sepxyz(nt, p)[2], H - 0.004, H - 0.001, 0.0, 1.0)), c, hx('#B8B6AE')),
        lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(
            nt, 'SUBTRACT', K.radial(nt, p, 'Z', (0.030, 0.020)), 0.010)), 0.0025, 0.0015, 0.0, 1.0),
            maprange(nt, sepxyz(nt, p)[2], H - 0.006, H - 0.001, 0.0, 1.0)), c, hx('#9A9890'))), contrast=0.6)
    m_bat = Q.dark_steel('LureBattery', '#2A2C30')
    m_tape = Q.metal('BlueTape', '#2F67C8', tile='plastic_graphite', sat=0.2, gloss=0.4, width=0.05)
    m_led = Q.glow('LureLed', off='#2C4A66', on='#7FC8F5', k=0.6)
    it.part('Disc', Q.lathe_at([(0.0, 0.0), (R - 0.006, 0.0), (R, 0.008), (R, 0.030), (R - 0.012, H - 0.002),
                                (0.040, H), (0.0, H + 0.002)], seg=20), m_wh, 'Body', uvw=1.4)
    # батарея-«крона» сбоку снизу примотана изолентой поперёк
    it.part('Battery', K.box((0.064, 0.030, 0.030), 0.004, (0.0, 0.098, 0.016)), m_bat, 'Body', uvw=0.7)
    for x in (-0.018, 0.018):
        it.part('Tape', K.box((0.020, 0.056, 0.004), 0.0015, (x, 0.086, 0.033)), m_tape, 'Details', uvw=0.4)
        it.part('TapeSide', K.box((0.020, 0.004, 0.034), 0.0015, (x, 0.114, 0.016)), m_tape, 'Details', uvw=0.2)
    it.part('Led', geo.bm_ico(0.0075, 1, 0.6), m_led, 'Body', uvw=0.2)
    it.parts[-1].data.transform(K.T(0, -0.040, H + 0.001))
    it.empty('grip_r', (0, 0, H / 2))
    it.empty('led', (0, -0.040, H + 0.004))
    it.empty('fx_rings', (0, 0, H))
    return it


def build_smoke(off):
    it = IT.Item('thr_smoke', off)
    it.node('Body')
    it.node('pin', (0.024, 0.0, 0.232))
    it.node('Details')
    R, H = 0.040, 0.205
    m_tin = W.bright('SmokeTin', '#A9ADAE', 21.0, axis='Z', extra=Q.chain(
        lambda nt, p, n, c: mixc(nt, K.band(nt, sepxyz(nt, p)[2], 0.105, 0.150, 0.002), c, hx('#C88A2E')),
        Q.rust(0.4, 9.0, 21.0, '#8A5A36')))
    m_lid = Q.dark_steel('SmokeLid', '#33363A')
    m_cord = Q.cloth('FuseCord', '#3E3A34', seed=22.0)
    it.part('Can', Q.lathe_at([(0.0, 0.0), (R - 0.003, 0.0), (R, 0.004), (R, H - 0.004), (R - 0.002, H)], seg=16,
                              cap1=False), m_tin, 'Body', uvw=1.4)
    it.part('Lid', Q.lathe_at([(R - 0.002, H - 0.002), (R + 0.003, H - 0.006), (R + 0.003, H + 0.010),
                               (0.030, H + 0.014), (0.010, H + 0.016), (0.0, H + 0.016)], seg=16, cap0=False), m_lid,
            'Body', uvw=0.8)
    # запальный шнур и колпачок-кольцо на цепочке
    it.part('Cord', K.tube([(0.0, 0.0, H + 0.014), (0.002, 0.0, H + 0.030), (0.012, 0.0, H + 0.040)], 0.0055, seg=16),
            m_cord, 'Body', uvw=0.3)
    it.part('Cap', Q.cyl(0.0090, H + 0.022, H + 0.044, seg=8, at=(0.016, 0.0, 0)), m_lid, 'pin', uvw=0.3)
    it.part('Ring', K.ring(0.014, 0.0028, 12, 4, (0.040, 0.0, H + 0.034), Matrix.Rotation(rad(90), 4, 'X')),
            Q.steel('RingSteel'), 'pin', uvw=0.3)
    chain = [(0.030, -0.004, H + 0.010), (0.040, -0.008, H + 0.002), (0.042, -0.006, H - 0.020)]
    it.part('Chain', K.tube(chain, 0.0020, seg=4), Q.steel('RingSteel'), 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, H * 0.5))
    it.empty('pin', (0.040, 0.0, H + 0.034))
    it.empty('fx_smoke', (0.0, 0.0, H + 0.02))
    return it


def build_emp(off):
    it = IT.Item('thr_emp', off)
    it.node('Body')
    it.node('Details')
    Z = 0.034
    m_coil = Q._cache('EmpCoil', lambda: K.own('EmpCoil', coil_build, gloss=0.5))
    m_fr = Q.dark_steel('EmpFrame', '#34373C')
    m_cr = Q.glow('EmpCrystal', off='#6E9EB8', on='#8FD3F2', k=0.6, hi='#D6EEF8')
    emp_coil(it, 'Body', Z, m_coil, m_fr, m_cr)
    # ручка — банка конденсатора, торчит вбок (+Y), клеммы с проводами к обмотке
    it.part('CanHandle', Q.lathe_at([(0.020, 0.094), (0.022, 0.100), (0.022, 0.200), (0.018, 0.206), (0.0, 0.207)],
                                    axis='Y', seg=12, at=(0, 0, Z)), Q.dark_steel('CapCan', '#2E3136'), 'Body', uvw=0.9)
    it.part('Collar', Q.lathe_at([(0.016, 0.080), (0.026, 0.084), (0.026, 0.100), (0.020, 0.102)], axis='Y', seg=12,
                                 at=(0, 0, Z), cap0=False, cap1=False), m_fr, 'Body', uvw=0.4)
    for sx in (-1, 1):
        it.part('Lead', K.tube([(sx * 0.008, 0.102, Z + 0.016), (sx * 0.012, 0.090, Z + 0.030),
                                (sx * 0.016, 0.070, Z + 0.024)], 0.0025, seg=4), Q.copper(), 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0.150, Z))
    it.empty('core_glow', (0, 0, Z))
    it.empty('fx_wave', (0, 0, Z))
    return it


def build_emp_trap(off):
    it = IT.Item('thr_emp_trap', off)
    it.node('Body')
    it.node('plate', (0, 0, 0.012))
    it.node('Details')
    Z = 0.105
    m_coil = Q._cache('EmpCoil', lambda: K.own('EmpCoil', coil_build, gloss=0.5))
    m_fr = Q.dark_steel('EmpFrame', '#34373C')
    m_cr = Q.glow('EmpCrystal', off='#6E9EB8', on='#8FD3F2', k=0.6, hi='#D6EEF8')
    m_pl = Q.dark_steel('TrapPlate', '#3A3E42', extra=Q.rust(0.3, 10.0, 31.0))
    m_pcb = Q.metal('Pcb', '#2E6A3E', tile='plastic_graphite', sat=0.3, gloss=0.4, width=0.05,
                    extra=lambda nt, p, n, c: mixc(nt, maprange(nt, noise(nt, p, 60.0, 1.0), 0.62, 0.66, 0.0, 0.8), c,
                                                   hx('#C9A04A')))
    m_led = Q.glow('TrapLed', off='#2C4A66', on='#7FC8F5', k=0.6)
    emp_coil(it, 'Body', Z, m_coil, m_fr, m_cr)
    # нажимная пластина-тренога: круглый диск и три ноги к ободу катушки
    it.part('Plate', Q.lathe_at([(0.0, 0.016), (0.168, 0.016), (0.175, 0.008), (0.170, 0.0), (0.0, 0.0)], seg=18),
            m_pl, 'plate', uvw=1.3)
    for a in (90, 210, 330):
        ax = rad(a)
        c, s = math.cos(ax), math.sin(ax)
        it.part('Leg', K.tube([(0.140 * c, 0.140 * s, 0.016), (0.090 * c, 0.090 * s, Z - 0.020)], 0.0065, seg=16),
                m_fr, 'Body', uvw=0.4)
    # плата с усиком-антенной сбоку (спереди, −Y)
    it.part('Pcb', K.box((0.070, 0.006, 0.050), 0.002, (0.0, -0.106, 0.050)), m_pcb, 'Body', uvw=0.6)
    it.part('PcbPost', K.box((0.010, 0.010, 0.036), 0.002, (0.0, -0.100, 0.030)), m_fr, 'Details', uvw=0.2)
    it.part('Antenna', K.tube([(0.028, -0.108, 0.072), (0.034, -0.112, 0.150), (0.044, -0.118, 0.190)], 0.0022,
                              seg=4), m_fr, 'Details', uvw=0.2)
    it.part('Led', geo.bm_ico(0.0065, 1), m_led, 'Body', uvw=0.2)
    it.parts[-1].data.transform(K.T(-0.020, -0.111, 0.060))
    it.empty('grip_r', (0, 0, Z))
    it.empty('led', (-0.020, -0.116, 0.060))
    it.empty('plate', (0, 0, 0.016))
    it.empty('fx_wave', (0, 0, Z))
    return it


def build_thermite(off):
    it = IT.Item('thr_thermite', off)
    it.node('Body')
    it.node('cap', (0, 0, 0.170))
    it.node('Details')
    m_al = W.bright('FlaskAl', '#BCC0C2', 41.0, axis='Z', extra=Q.chain(
        lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', K.band(nt, sepxyz(nt, p)[2], 0.050, 0.110,
                                                                                   0.002),
                                                     maprange(nt, sepxyz(nt, p)[1], -0.020, -0.030, 0.0, 1.0)),
                                 maprange(nt, noise(nt, p, 90.0, 1.0, (1, 1, 1), stretch=(1, 1, 3)), 0.55, 0.62, 0.0,
                                          0.6)), c, hx('#8E9292')),
        Q.spots('#9EA2A2', 0.4, 8.0, 41.0, 0.62)))
    m_cap = Q.dark_steel('FuseCap', '#2E3136')
    # плоская фляга: эллипс в плане (X шире), плечики, горлышко
    prof = [(0.0, 0.0), (0.040, 0.0), (0.050, 0.010), (0.052, 0.090), (0.046, 0.128), (0.024, 0.150),
            (0.014, 0.156), (0.014, 0.172)]
    bm = Q.lathe_at(prof, seg=16, cap1=False)
    for v in bm.verts:
        if v.co.z < 0.150:
            v.co.y *= 0.50
    it.part('Flask', bm, m_al, 'Body', uvw=1.4)
    it.part('Cap', Q.lathe_at([(0.017, 0.164), (0.019, 0.168), (0.019, 0.196), (0.012, 0.202), (0.0, 0.203)], seg=12),
            m_cap, 'cap', uvw=0.5)
    it.part('Striker', Q.cyl(0.006, 0.203, 0.214, seg=8), Q.paint('StrikerOchre', '#E07A2A', seed=42.0), 'cap',
            uvw=0.2)
    it.empty('grip_r', (0, 0, 0.080))
    it.empty('cap', (0, 0, 0.214))
    it.empty('fx_burn', (0, 0, 0.190))
    return it


def build_charge(off):
    it = IT.Item('thr_charge', off)
    it.node('Body')
    it.node('switch', (0.040, -0.020, 0.100))
    it.node('Details')
    W, D, H = 0.220, 0.120, 0.090
    m_brick = Q.plastic('ChargeBrick', '#4A4640', seed=51.0, tile='plaster_limewash', gloss=0.2)
    m_tape = WK._M('ChargeTape', '#DDD6C2', 'linen_weave', Q.chain(Q.turns('X', 0.030, '#8E8A7E', 0.5, slant=0.0),
                                                                    Q.spots('#B8B2A2', 0.35, 5.0, 52.0, 0.62)),
                  gloss=0.3, seed=52.0, sat=0.0, width=0.05, edge=0.3, contrast=1.4)
    m_y = Q.paint('ToggleYellow', '#EDB82A', seed=53.0)
    m_box = Q.plastic('DetBox', '#2E3034', seed=54.0)
    m_led = Q.glow('ChargeLed', off='#3A4248', on='#DDEEFA', k=0.55)
    it.part('Brick', K.box((W, D, H), 0.010, (0, 0, H / 2)), m_brick, 'Body', uvw=1.3)
    for x in (-0.070, 0.0, 0.070):
        it.part('Tape', K.box((0.040, D + 0.006, H + 0.006), 0.006, (x, 0, H / 2)), m_tape, 'Body', uvw=0.9)
    # простой взрыватель: коробочка сверху, тумблер, провода к заряду
    it.part('Det', K.box((0.080, 0.050, 0.026), 0.005, (0.030, -0.010, H + 0.013)), m_box, 'Body', uvw=0.6)
    it.part('ToggleBase', Q.cyl(0.010, H + 0.026, H + 0.034, seg=8, at=(0.050, -0.020, 0)), Q.steel('RingSteel'),
            'switch', uvw=0.2)
    lever = K.tube([(0.050, -0.020, H + 0.032), (0.050, -0.010, H + 0.060)], 0.0050, seg=16)
    it.part('Toggle', lever, m_y, 'switch', uvw=0.3)
    for k, (m, y) in enumerate(((Q.paint('WireBlue2', '#2F6FD0', seed=55.0), -0.026), (m_y, 0.004))):
        it.part('Wire', K.tube([(-0.010, y, H + 0.018), (-0.040, y, H + 0.030), (-0.070, y, H + 0.012),
                                (-0.085, y, H + 0.002)], 0.0030, seg=4), m, 'Details', uvw=0.2)
    it.part('Led', geo.bm_ico(0.0060, 1), m_led, 'Body', uvw=0.2)
    it.parts[-1].data.transform(K.T(0.010, -0.036, H + 0.024))
    it.empty('grip_r', (0, 0, H / 2))
    it.empty('switch', (0.050, -0.010, H + 0.060))
    it.empty('led', (0.010, -0.040, H + 0.026))
    return it


# ======================================================================================================
BUILDERS = {'thr_noise_lure': build_noise_lure, 'thr_smoke': build_smoke, 'thr_emp': build_emp,
            'thr_emp_trap': build_emp_trap, 'thr_thermite': build_thermite, 'thr_charge': build_charge}
ORDER = list(BUILDERS)
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((1.5 * k, 0.0, 0.0))
Q.finish(HERE, 'items_p2d', ORDER)

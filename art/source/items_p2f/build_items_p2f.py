# Предметы P2, пакет 4е (поток 2) — расходники и находки, контейнер art/export/items_p2f.glb.
# Мелочь в руке — в 1,5 раза крупнее настоящей (Каталог 1.5). Форма находки идёт от производителя (Каталог 3.9):
# гражданская оборона — промышленный концерн — оборонный подрядчик — Надзор (чёрное стекло, белые линии). Красного
# нет даже у вещей Надзора (Каталог 1.9).
#   bat_lithium  — гладкий белый блок из дрона корпорации, графитовые торцы, полоска заряда (свечение BatCharge).
#   fuel_can     — жестяная канистра в охре (не красная), тёмные рёбра-«крест», белая полоса, горлышко с откидной
#                  крышкой (узел cap).
#   kit_repair   — тканевая скатка с инструментами (торчат ручки ключей и отвёртки) и жёлтая маслёнка.
#   kit_hack     — битый планшет корпорации на плате, провода-«крокодилы», антенна, дюралевая рамка на заклёпках,
#                  голубой экран (свечение HackScreen).
#   pack_dural   — рюкзак на дюралевой раме (как у туриста): светлая рама, тёмный брезент, оранжевые стропы.
#   pack_ti      — грузовая рама-платформа из тёмного титана с вырезами, на ней два оливковых баула, оранжевые стропы.
#   card_2       — промышленная бирка-пропуск: толстая жёлтая карта в чёрном резиновом бампере, окошко с медной катушкой.
#   card_3       — военный ключ-кассета в форме крупного ключа с контактной гребёнкой, олива/графит, индикатор
#                  (свечение Card3Led).
#   card_4       — пластина чёрного стекла с прорезью-зрачком, белые линии (свечение Card4Lines).
#   key_core     — половинка кольца из чёрного стекла со знака Надзора (две половинки — одна модель: вторая —
#                  та же, повёрнутая на 180° вокруг оси кольца), белые линии (свечение KeyLines).
#   core_zone    — промышленный модуль-цилиндр в жёлто-чёрном корпусе, ручка, многоконтактный разъём, мерцание
#                  в окне (свечение ZoneGlow).
#   core_boss_2  — цилиндр с медной обмоткой и белыми изоляторами (промышленный: Грузчик, Трансформатор), щель
#                  мерцания (BossGlow2).
#   core_boss_3  — угловатый октаэдр в оливе на рамке, сердечник светится по рёбрам (BossGlow3).
#   core_boss_4  — шар чёрного стекла с трещинами-линиями (BossGlow4), на кольце-подставке.
#   part_power   — промышленный силовой блок: жёлтый корпус с чёрными полосами, две ручки сверху, толстые клеммы,
#                  индикатор (PowerLed).
#   part_milproc — оливковый бронированный блок с рёбрами радиатора и разъёмом, огонёк (MilprocLed).
#   geode        — расколотый каменный шар: тёмная корка, внутри светлые кристаллы с голубым отливом.
#   rent_tag     — бирка проката: ленточка на петле; цвет игрока-хозяина — материал RentTag (база светлая, игра
#                  подкрашивает).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p2f/build_items_p2f.py              (→ items_p2f.blend)
#   Blender -b art/source/items_p2f/items_p2f.blend --python art/source/items_p2f/export_items_p2f.py
#   кадры и значки — см. export_items_p2f.py
#
# Оси — lib/items_s2.py: дном на −Z, «лицом» к −Y; начало — grip_r.
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import geo, items_s2 as IT, items_p1 as K, items_p2 as Q, items_q as R
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco

rad = math.radians
Q.setup()
R.reset()
R.patch_round()        # круглое — 64 грани, мелочь < 1 см — 16, фаски в 2 сегмента (правило 2026-12-06)
R.patch_q_materials()  # металл и дерево — с читаемым рисунком (риски, царапины, волокна)


def stripes45(col_a, col_b, pitch=0.030, axis=('X', 'Z')):
    """жёлто-чёрные диагональные полосы (вся поверхность)"""
    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        a = {'X': x, 'Y': y, 'Z': z}
        s = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', a[axis[0]], a[axis[1]]), pitch))
        return mixc(nt, maprange(nt, s, 0.48, 0.52, 0.0, 1.0), hx(col_a), hx(col_b))
    return f


def line_mask(scale=9.0, seed=0.0, w=0.12):
    """белые линии-дорожки по чёрному стеклу: отрезки сетки, разорванные шумом (по двум осям)"""
    def f(nt, p):
        x, y, z = sepxyz(nt, p)
        out = None
        for k, (a, b) in enumerate(((x, y), (y, z), (z, x))):
            d = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'MULTIPLY', a, scale * 2.2)), 0.5))
            ln = maprange(nt, d, 0.5 - w * 0.5, 0.5 - w * 0.25, 0.0, 1.0)
            gate = maprange(nt, noise(nt, p, scale * 0.8, 1.0, (seed + k * 7, 1, 2)), 0.52, 0.56, 0.0, 1.0)
            m = fm(nt, 'MULTIPLY', ln, gate)
            out = m if out is None else fm(nt, 'MAXIMUM', out, m)
        return out
    return f


def glass_lines(name, seed, scale=9.0):
    """чёрное стекло Надзора: в атласе — тёмное с серыми линиями (выключено), Emit — белые линии"""
    mk = line_mask(scale, seed)

    def build(nt, g):
        p = texco(nt, None).outputs['Object']
        c = mixc(nt, mk(nt, p), hx('#15171B'), hx('#A4ACB8'))
        c = mixc(nt, maprange(nt, noise(nt, p, 3.0, 1.0, (seed, 5, 5)), 0.55, 0.7, 0.0, 0.4), c, hx('#3A4250'))
        em = mixc(nt, mk(nt, p), (0, 0, 0, 1), (0.42, 0.45, 0.48, 1))
        nt.links.new(em, g.inputs['Emit'])
        g.inputs['EmitStrength'].default_value = 0.0
        return c
    return Q._cache(name, lambda: K.M(name, dict(kind='own'), build=build, gloss=0.9))


# ======================================================================================================
def build_bat_lithium(off):
    it = IT.Item('bat_lithium', off)
    it.node('Body')
    it.node('Details')
    W, D, H = 0.200, 0.090, 0.130
    m_wh = Q.plastic('DroneWhite', '#E9E8E2', seed=11.0, gloss=0.5, extra=lambda nt, p, n, c: mixc(
        nt, fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', K.radial(nt, p, 'Y', (0.040, 0.075)),
                                                               0.012)), 0.003, 0.0018, 0.0, 1.0),
               maprange(nt, sepxyz(nt, p)[1], -0.040, -0.046, 0.0, 1.0)), c, hx('#8A8C90')))
    m_gr = Q.graphite('BatGraphite', '#2C2F34')
    m_led = Q.glow('BatCharge', off='#33403F', on='#A6DCF5', k=0.5)
    it.part('Case', K.box((W - 0.030, D, H), 0.020, (0, 0, H / 2)), m_wh, 'Body', uvw=1.4)
    for sx in (-1, 1):
        it.part('End', K.box((0.020, D + 0.006, H + 0.006), 0.008, (sx * (W / 2 - 0.010), 0, H / 2)), m_gr, 'Body',
                uvw=0.6)
        it.part('Handle', K.tube([(sx * 0.050, 0, H), (sx * 0.040, 0, H + 0.026), (sx * 0.0, 0, H + 0.030)], 0.0060,
                                 seg=6, up=(0, 1, 0)), m_gr, 'Body', uvw=0.4)
    it.part('Strip', K.box((0.090, 0.004, 0.014), 0.002, (-0.020, -D / 2 - 0.0015, 0.040)), m_led, 'Body', uvw=0.4)
    it.empty('grip_r', (-0.080, 0, H / 2))
    it.empty('grip_l', (0.080, 0, H / 2))
    return it


def build_fuel_can(off):
    it = IT.Item('fuel_can', off)
    it.node('Body')
    it.node('cap', (0.088, 0.0, 0.360))
    it.node('Details')
    W, D, H = 0.300, 0.130, 0.330
    m_och = Q.paint('Ochre', '#C88A2E', seed=21.0, extra=lambda nt, p, n, c: mixc(nt, K.band(
        nt, sepxyz(nt, p)[2], 0.050, 0.075, 0.002), c, hx('#ECEAE2')))
    m_rib = Q.paint('OchreDark', '#7E5420', seed=22.0)
    it.part('Can', K.box((W, D, H), 0.016, (0, 0, H / 2)), m_och, 'Body', uvw=1.5)
    # штампованный «крест» на боках — тёмные рёбра
    for sy in (-1, 1):
        for a in (1, -1):
            rib = K.box((0.300, 0.010, 0.024), 0.004, (0, sy * (D / 2 + 0.002), 0.185), K.rot('Y', a * 42))
            it.part('Rib', rib, m_rib, 'Body', uvw=0.6)
    # три ручки сверху и горлышко с откидной крышкой
    for k, x in enumerate((-0.090, -0.030, 0.030)):
        it.part('Handle', K.box((0.016, 0.020, 0.044), 0.005, (x, 0, H + 0.020)), m_och, 'Body', uvw=0.3)
    it.part('Grip', K.tube([(-0.100, 0, H + 0.040), (0.040, 0, H + 0.040)], 0.0110, seg=8, up=(0, 0, 1)), m_och,
            'Body', uvw=0.5)
    it.part('Neck', Q.cyl(0.022, H - 0.004, H + 0.024, seg=10, at=(0.098, 0, 0)), m_rib, 'Body', uvw=0.3)
    it.part('Cap', Q.cyl(0.026, H + 0.022, H + 0.040, seg=10, at=(0.098, 0, 0)), m_rib, 'cap', uvw=0.3)
    it.part('Lever', K.box((0.040, 0.012, 0.010), 0.003, (0.070, 0, H + 0.040)), Q.dark_steel(), 'Details', uvw=0.2)
    it.empty('grip_r', (-0.030, 0, H + 0.040))
    it.empty('cap', (0.098, 0, H + 0.040))
    return it


def build_kit_repair(off):
    it = IT.Item('kit_repair', off)
    it.node('Body')
    it.node('Details')
    R, L = 0.050, 0.260
    m_cl = Q.cloth('RollCanvas', '#D8CCAA', seed=31.0, extra=Q.spots('#8E7E5A', 0.5, 10.0, 31.0, 0.6))
    m_tool = Q.dark_steel('ToolsDark', '#3A3D42')
    m_y = Q.paint('OilerYellow', '#E8B52A', seed=32.0)
    m_tie = Q.cloth('RollTie', '#5A4A38', seed=33.0)
    it.part('Roll', Q.lathe_at([(0.0, -L / 2), (R, -L / 2 + 0.004), (R, L / 2 - 0.004), (0.0, L / 2)], axis='X',
                               seg=14, at=(0, 0, R)), m_cl, 'Body', uvw=1.3)
    for x in (-0.080, 0.080):
        it.part('Tie', Q.cyl(R + 0.004, x - 0.008, x + 0.008, axis='X', seg=14, at=(0, 0, R), cap0=False, cap1=False),
                m_tie, 'Body', uvw=0.4)
    # ручки инструментов торчат из торца скатки
    for k, (y, z, l) in enumerate(((-0.018, R + 0.016, 0.070), (0.016, R + 0.020, 0.055), (0.0, R - 0.020, 0.062))):
        it.part('Tool', Q.cyl(0.0075 if k < 2 else 0.010, L / 2 - 0.010, L / 2 + l, axis='X', seg=6, at=(0, y, z)),
                m_tool if k < 2 else m_y, 'Body', uvw=0.4)
    it.part('WrenchHead', K.box((0.014, 0.034, 0.010), 0.003, (L / 2 + 0.076, -0.018, R + 0.016)), m_tool, 'Body',
            uvw=0.3)
    # жёлтая маслёнка рядом
    it.part('Oiler', Q.lathe_at([(0.0, 0.0), (0.036, 0.0), (0.038, 0.006), (0.038, 0.040), (0.030, 0.052),
                                 (0.008, 0.060), (0.005, 0.120), (0.0, 0.122)], seg=12, at=(0.0, -0.110, 0)), m_y,
            'Body', uvw=0.8)
    it.parts[-1].data.transform(K.T(-0.070, 0, 0))
    it.empty('grip_r', (0, 0, R))
    return it


def build_kit_hack(off):
    it = IT.Item('kit_hack', off)
    it.node('Body')
    it.node('Details')
    m_dur = Q.metal('Dural', '#C8CCCC', sat=0.1, gloss=0.4, seed=41.0, width=0.2)
    m_pcb = Q.metal('PcbGreen', '#2E6A3E', tile='plastic_graphite', sat=0.3, gloss=0.4, width=0.05,
                    extra=lambda nt, p, n, c: mixc(nt, maprange(nt, noise(nt, p, 60.0, 1.0), 0.62, 0.66, 0.0, 0.8), c,
                                                   hx('#C9A04A')))
    m_tab = Q.plastic('TabletCase', '#D8D6CE', seed=42.0)
    crack = line_mask(14.0, 3.0, 0.06)
    m_scr = Q.glow('HackScreen', off='#1E3A4C', on='#7FC8F5', k=0.5, hi='#2E5A70',
                   mask=lambda nt, p: fm(nt, 'SUBTRACT', 1.0, fm(nt, 'MULTIPLY', crack(nt, p), 0.8)))
    m_y = Q.paint('ClipYellow', '#E8B52A', seed=43.0)
    m_b = Q.paint('ClipBlue', '#2F6FD0', seed=44.0)
    W, D = 0.230, 0.160
    it.part('Pcb', K.box((W, D, 0.008), 0.003, (0, 0, 0.004)), m_pcb, 'Body', uvw=1.2)
    it.part('Tablet', K.box((0.180, 0.120, 0.012), 0.008, (-0.010, 0.0, 0.014)), m_tab, 'Body', uvw=1.2)
    it.part('Screen', K.plate(0.156, 0.098, 0.002, (-0.010, 0.0, 0.0205), normal='Z'), m_scr, 'Body', uvw=1.0,
            smooth=False)
    # дюралевая рамка: полосы по краям на заклёпках
    for sy in (-1, 1):
        it.part('Frame', K.box((W + 0.010, 0.014, 0.006), 0.002, (0, sy * (D / 2 + 0.002), 0.020)), m_dur, 'Body',
                uvw=0.6)
    for sx in (-1, 1):
        it.part('Frame', K.box((0.014, D, 0.006), 0.002, (sx * (W / 2 + 0.002), 0, 0.020)), m_dur, 'Body', uvw=0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            it.part('Rivet', Q.cyl(0.0045, 0.022, 0.026, seg=6, at=(sx * 0.112, sy * 0.080, 0)), m_dur, 'Details',
                    uvw=0.1)
    # провода с крокодилами и антенна
    for k, (m, y) in enumerate(((m_y, -0.040), (m_b, 0.0))):
        it.part('Lead', K.tube([(W / 2, y, 0.010), (W / 2 + 0.040, y - 0.010, 0.012), (W / 2 + 0.070, y - 0.030, 0.006)],
                               0.0035, seg=4), m, 'Details', uvw=0.3)
        it.part('Croc', K.box((0.030, 0.012, 0.010), 0.003, (W / 2 + 0.084, y - 0.034, 0.006), K.rot('Z', -25)), m,
                'Details', uvw=0.2)
    it.part('Antenna', K.tube([(-W / 2 + 0.010, D / 2 - 0.010, 0.010), (-W / 2 - 0.010, D / 2 + 0.040, 0.012),
                               (-W / 2 - 0.040, D / 2 + 0.080, 0.010)], 0.0030, seg=4), Q.dark_steel(), 'Details',
            uvw=0.2)
    it.empty('grip_r', (0, 0, 0.012))
    return it


# ---------- рюкзаки ----------
def strap(it, pts, m, w=0.024, t=0.004, nd='Body'):
    it.part('Strap', K.tube(pts, w, t, seg=4, up=(0, 1, 0)), m, nd, uvw=0.5)


def build_pack_dural(off):
    it = IT.Item('pack_dural', off)
    it.node('Body')
    it.node('Details')
    m_fr = Q.metal('DuralFrame', '#C9CDCD', sat=0.1, gloss=0.45, seed=51.0, width=0.2)
    m_can = Q.cloth('PackCanvas', '#4A4E44', seed=52.0, extra=Q.spots('#5E6256', 0.4, 6.0, 52.0, 0.72))
    m_or = Q.cloth('StrapOrange', '#E8761E', seed=53.0)
    # рама: две стойки-трубки, перекладины, загнутые внизу (стоит на них); рама сзади (+Y — к спине)
    for sx in (-1, 1):
        it.part('Rail', K.tube([(sx * 0.200, 0.120, 0.020), (sx * 0.205, 0.130, 0.300), (sx * 0.190, 0.120, 0.700),
                                (sx * 0.150, 0.090, 0.730)], 0.0110, seg=8, up=(1, 0, 0)), m_fr, 'Body', uvw=0.8)
        it.part('Foot', K.tube([(sx * 0.200, 0.120, 0.020), (sx * 0.200, 0.020, 0.012)], 0.0100, seg=8,
                               up=(1, 0, 0)), m_fr, 'Body', uvw=0.3)
    for z in (0.080, 0.420, 0.660):
        it.part('Bar', Q.cyl(0.0090, -0.200, 0.200, axis='X', seg=8, at=(0, 0.126, z)), m_fr, 'Body', uvw=0.6)
    # мешок: скруглённый короб перед рамой (−Y), клапан, карман
    it.part('Bag', K.box((0.360, 0.220, 0.540), 0.060, (0, 0.000, 0.360)), m_can, 'Body', uvw=1.5)
    it.part('Lid', K.box((0.340, 0.200, 0.060), 0.025, (0, -0.010, 0.640)), m_can, 'Body', uvw=0.8)
    it.part('Pocket', K.box((0.240, 0.060, 0.180), 0.025, (0, -0.120, 0.250)), m_can, 'Body', uvw=0.8)
    for sx in (-1, 1):
        strap(it, [(sx * 0.090, -0.112, 0.680), (sx * 0.090, -0.122, 0.560), (sx * 0.090, -0.152, 0.360)], m_or)
        strap(it, [(sx * 0.130, 0.140, 0.640), (sx * 0.150, 0.180, 0.420), (sx * 0.140, 0.150, 0.200)], m_or)
    strap(it, [(-0.180, -0.112, 0.140), (0.0, -0.118, 0.140), (0.180, -0.112, 0.140)], m_or, w=0.004, t=0.020)
    it.empty('grip_r', (0, 0.126, 0.660))
    K.icon_view(it, (-0.55, -1.0, 0.6))
    return it


def build_pack_ti(off):
    it = IT.Item('pack_ti', off)
    it.node('Body')
    it.node('Details')
    m_ti = Q.titanium('PackTi', seed=61.0)
    m_ol = Q.cloth('BagOlive', '#5E6A3A', seed=62.0, extra=Q.spots('#4A5430', 0.4, 7.0, 62.0, 0.72))
    m_or = Q.cloth('StrapOrange', '#E8761E', seed=53.0)
    # рама-платформа: спинная пластина с вырезами (в плоскости XZ) и полка внизу
    outer = [(-0.270, 0.020), (0.270, 0.020), (0.260, 0.780), (0.200, 0.800), (-0.200, 0.800), (-0.260, 0.780)]
    holes = [Q.circle(sx * 0.130, z, 0.060, 10, 1.0, 1.4) for sx in (-1, 1) for z in (0.220, 0.560)]
    it.part('Plate', Q.prism_holes(outer, holes, 0.008, axis='Y', off=0.150), m_ti, 'Body', uvw=1.5, smooth=False)
    it.part('Shelf', Q.prism_holes([(-0.270, -0.150), (0.270, -0.150), (0.270, 0.150), (-0.270, 0.150)],
                                   [Q.circle(0.0, 0.0, 0.070, 10, 2.2, 1.0)], 0.008, axis='Z', off=0.020), m_ti,
            'Body', uvw=1.0, smooth=False)
    # два баула: нижний лёжа поперёк, верхний стоя
    it.part('BagLow', Q.lathe_at([(0.0, -0.250), (0.110, -0.240), (0.120, -0.200), (0.120, 0.200), (0.110, 0.240),
                                  (0.0, 0.250)], axis='X', seg=12, at=(0, 0.020, 0.150)), m_ol, 'Body', uvw=1.3)
    it.part('BagHigh', Q.lathe_at([(0.0, 0.270), (0.130, 0.290), (0.150, 0.360), (0.150, 0.640), (0.120, 0.720),
                                   (0.0, 0.740)], seg=12, at=(0, 0.000, 0)), m_ol, 'Body', uvw=1.3)
    for z in (0.150,):
        strap(it, [(-0.120, -0.110, z + 0.06), (0.0, -0.126, z + 0.07), (0.120, -0.110, z + 0.06)], m_or, w=0.004,
              t=0.024)
    for z in (0.400, 0.600):
        it.part('Band', Q.cyl(0.156, z - 0.014, z + 0.014, seg=12, cap0=False, cap1=False), m_or, 'Body', uvw=0.5)
    for sx in (-1, 1):
        strap(it, [(sx * 0.140, 0.165, 0.720), (sx * 0.160, 0.210, 0.480), (sx * 0.150, 0.170, 0.220)], m_or)
    it.empty('grip_r', (0, 0.150, 0.780))
    K.icon_view(it, (-0.55, -1.0, 0.6))
    return it


# ---------- ключ-карты ----------
def build_card_2(off):
    it = IT.Item('card_2', off)
    it.node('Body')
    it.node('Details')
    W, H, T = 0.140, 0.090, 0.012
    m_y = Q.plastic('Card2Yellow', '#EDB82A', seed=71.0, gloss=0.4)
    m_bump = Q.rubber('Card2Bumper', 'Z', 0.01)
    m_coil = Q._cache('Card2Coil', lambda: K.own('Card2Coil', lambda nt, g: (lambda p: mixc(nt, maprange(
        nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', K.radial(nt, p, 'Z', (0.030, 0.0)),
                                                                0.0035)), 0.5)), 0.25, 0.4, 0.0, 1.0),
        hx('#D88A48'), hx('#6A3418')))(texco(nt, None).outputs['Object']), gloss=0.6))
    it.part('Card', K.box((W - 0.012, H - 0.012, T), 0.003, (0, 0, T / 2)), m_y, 'Body', uvw=1.3)
    it.part('Bumper', K.box((W, H, T * 0.7), 0.006, (0, 0, T * 0.35)), m_bump,
            'Body', uvw=0.6)
    it.part('Window', K.disc(0.022, T + 0.0006, 16, up=True, cx=0.030, cy=0.0), m_coil, 'Body', uvw=0.6, smooth=False)
    it.part('Rim', K.ring(0.023, 0.0025, 16, 4, (0.030, 0.0, T + 0.0005)), m_bump, 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, T / 2))
    it.empty('card_tip', (-W / 2, 0, T / 2), (0, rad(-90), 0))
    return it


def build_card_3(off):
    it = IT.Item('card_3', off)
    it.node('Body')
    it.node('Details')
    m_ol = Q.paint('Card3Olive', '#5E6B3C', seed=72.0)
    m_gr = Q.graphite('Card3Graphite', '#2C2F34')
    m_led = Q.glow('Card3Led', off='#3A4A52', on='#A6DCF5', k=0.55)
    T = 0.022
    # головка ключа (кольцо-рамка) и стержень-кассета с гребёнкой контактов
    head = [(0.020, -0.040), (0.080, -0.040), (0.095, -0.020), (0.095, 0.020), (0.080, 0.040), (0.020, 0.040)]
    it.part('Head', Q.prism_holes(head, [Q.circle(0.064, 0.0, 0.016, 10)], T / 2, axis='Z', off=T / 2), m_ol, 'Body',
            uvw=1.0, smooth=False)
    it.part('Shaft', K.box((0.120, 0.034, T * 0.8), 0.004, (-0.040, 0, T * 0.4)), m_gr, 'Body', uvw=1.0)
    for k in range(5):
        it.part('Tooth', K.box((0.010, 0.012, T * 0.6), 0.002, (-0.090 + 0.022 * k, -0.022 - 0.004 * (k % 2), T * 0.3)),
                Q.gold('ContactGold'), 'Details', uvw=0.2)
    it.part('Led', K.box((0.014, 0.020, 0.004), 0.0015, (0.034, 0.0, T + 0.0015)), m_led, 'Body', uvw=0.2)
    it.empty('grip_r', (0.060, 0, T / 2))
    it.empty('card_tip', (-0.100, 0, T / 2), (0, rad(-90), 0))
    return it


def build_card_4(off):
    it = IT.Item('card_4', off)
    it.node('Body')
    it.node('Details')
    W, H, T = 0.130, 0.085, 0.010
    m_gl = glass_lines('Card4Lines', 81.0, 7.0)
    slit = [(0.034 * math.cos(2 * math.pi * i / 48), 0.016 * math.sin(2 * math.pi * i / 48) *
             (0.25 + 0.75 * abs(math.cos(2 * math.pi * i / 48)))) for i in range(48)]     # прорезь-зрачок
    rr = 0.008
    outer = []
    for cx_, cy_, a0 in ((W / 2 - rr, -H / 2 + rr, -90), (W / 2 - rr, H / 2 - rr, 0), (-W / 2 + rr, H / 2 - rr, 90),
                         (-W / 2 + rr, -H / 2 + rr, 180)):
        for k in range(12):
            a = rad(a0 + 90 * k / 11)
            outer.append((cx_ + math.cos(a) * rr, cy_ + math.sin(a) * rr))
    it.part('Plate', Q.prism_holes(outer, [[(x, y + 0.008) for x, y in slit]], T / 2, axis='Z', off=T / 2), m_gl,
            'Body', uvw=1.4, smooth=False)
    # круг 2: тонкая графитовая окантовка по краю и по прорези — пластина читается как карта, а не как плитка
    loop = [(x * 1.0, y * 1.0, T / 2) for x, y in outer] + [(outer[0][0], outer[0][1], T / 2)]
    it.part('Frame', K.tube(loop, 0.0019, 0.0045, seg=8, up=(0, 0, 1), cap0=False, cap1=False),
            Q.graphite('Card4Frame', '#2A2D33'), 'Body', uvw=0.6)
    sl = [(x, y + 0.008, T + 0.0004) for x, y in slit] + [(slit[0][0], slit[0][1] + 0.008, T + 0.0004)]
    it.part('SlitRim', K.tube(sl, 0.0016, seg=8, up=(0, 0, 1), cap0=False, cap1=False),
            Q.graphite('Card4Frame', '#2A2D33'), 'Details', uvw=0.4)
    it.empty('grip_r', (0, 0, T / 2))
    it.empty('card_tip', (-W / 2, 0, T / 2), (0, rad(-90), 0))
    return it


def build_key_core(off):
    it = IT.Item('key_core', off)
    it.node('Body')
    it.node('Details')
    m_gl = glass_lines('KeyLines', 91.0, 6.0)
    R0, R1, T = 0.052, 0.085, 0.016
    n = 64
    outer = [(R1 * math.cos(math.pi * i / n), R1 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    inner = [(R0 * math.cos(math.pi * i / n), R0 * math.sin(math.pi * i / n)) for i in range(n, -1, -1)]
    # скол: рваный край на концах
    poly = outer + [(-R1 + 0.006, -0.008), (-(R0 + R1) / 2, 0.006), (-R0 - 0.004, -0.006)] + inner + \
        [(R0 + 0.004, -0.010), ((R0 + R1) / 2, 0.004), (R1 - 0.004, -0.008)]
    it.part('Half', Q.prism_holes(poly, [], T / 2, axis='Z', off=T / 2), m_gl, 'Body', uvw=1.4, smooth=False)
    # круг 2: графитовые ободки по внешней и внутренней дуге (половина кольца-ключа, скол на концах)
    for rr_, nm in ((R1, 'RimOut'), (R0, 'RimIn')):
        arc = [(rr_ * math.cos(math.pi * (0.02 + 0.96 * i / n)), rr_ * math.sin(math.pi * (0.02 + 0.96 * i / n)),
                T + 0.0002) for i in range(n + 1)]
        it.part(nm, K.tube(arc, 0.0019, 0.0019, seg=8, up=(0, 0, 1)), Q.graphite('KeyRim', '#2A2D33'), 'Body',
                uvw=0.5)
    it.empty('join', (0, 0, T / 2))
    return it


# ---------- ядра ----------
def flicker_glow(name, off='#203440'):
    return Q.glow(name, off=off, on='#B8E4FA', k=0.5, hi='#4E7890')


def build_core_zone(off):
    it = IT.Item('core_zone', off)
    it.node('Body')
    it.node('Details')
    R, H = 0.060, 0.180
    m_case = Q.plastic('ZoneCase', '#EDB82A', seed=101.0, extra=lambda nt, p, n, c: mixc(nt, fm(nt, 'MAXIMUM', K.band(
        nt, sepxyz(nt, p)[2], 0.010, 0.032, 0.002), K.band(nt, sepxyz(nt, p)[2], H - 0.032, H - 0.010, 0.002)), c,
        stripes45('#EDB82A', '#202226', 0.028, ('X', 'Z'))(nt, p, n, c)))
    m_bk = Q.graphite('ZoneBlack', '#25272B')
    m_gl = flicker_glow('ZoneGlow')
    it.part('Case', Q.lathe_at([(0.0, 0.0), (R - 0.006, 0.0), (R, 0.006), (R, H - 0.006), (R - 0.006, H),
                                (0.0, H)], seg=16), m_case, 'Body', uvw=1.4)
    it.part('Window', K.box((0.040, 0.012, 0.070), 0.004, (0, -R + 0.004, H / 2)), m_gl, 'Body', uvw=0.4)
    it.part('Handle', K.tube([(-0.030, 0, H), (-0.026, 0, H + 0.034), (0.026, 0, H + 0.034), (0.030, 0, H)], 0.0065,
                             seg=6, up=(0, 1, 0)), m_bk, 'Body', uvw=0.4)
    it.part('Connector', Q.cyl(0.032, -0.022, 0.002, seg=12), m_bk, 'Body', uvw=0.4)
    for k in range(6):
        a = 2 * math.pi * k / 6
        it.part('Pin', Q.cyl(0.0035, -0.030, -0.020, seg=5, at=(0.020 * math.cos(a), 0.020 * math.sin(a), 0)),
                Q.gold('ContactGold'), 'Details', uvw=0.1)
    it.empty('grip_r', (0, 0, H + 0.030))
    it.empty('socket', (0, 0, -0.030))
    return it


def build_core_boss_2(off):
    it = IT.Item('core_boss_2', off)
    it.node('Body')
    it.node('Details')
    R, H = 0.055, 0.160
    m_dk = Q.dark_steel('Boss2Dark', '#34373C')
    m_coil = Q.metal('Boss2Coil', '#C4733A', sat=0.0, gloss=0.55, seed=111.0, width=0.06,
                     extra=Q.turns('Z', 0.005, '#5A2E14', 0.5))
    m_por = Q.plastic('Porcelain', '#EFEEE8', seed=112.0, gloss=0.7)
    m_gl = flicker_glow('BossGlow2')
    it.part('Core', Q.cyl(R, 0.0, H, seg=14), m_dk, 'Body', uvw=1.0)
    it.part('Coil', Q.cyl(R + 0.010, 0.040, H - 0.040, seg=14, cap0=False, cap1=False), m_coil, 'Body', uvw=1.0)
    it.part('Slit', K.box((0.016, 0.010, H - 0.090), 0.003, (0, -R - 0.012, H / 2)), m_gl, 'Body', uvw=0.3)
    for k in range(2):
        z0 = H + 0.004
        prof = [(0.010, z0)]
        z = z0
        for j in range(3):
            prof += [(0.020, z + 0.004), (0.020, z + 0.008), (0.010, z + 0.012)]
            z += 0.013
        prof += [(0.0, z + 0.002)]
        it.part('Insulator', Q.lathe_at(prof, seg=10, at=(-0.025 + 0.050 * k, 0, 0)), m_por, 'Body', uvw=0.5)
    it.empty('grip_r', (0, 0, H / 2))
    it.empty('socket', (0, 0, 0))
    return it


def build_core_boss_3(off):
    it = IT.Item('core_boss_3', off)
    it.node('Body')
    it.node('Details')
    S = 0.085
    m_ol = Q.paint('Boss3Olive', '#5E6B3C', seed=121.0)
    m_gl = flicker_glow('BossGlow3', off='#6E8E9A')
    bm = bmesh.new()
    geo.layers(bm)
    vs = [bm.verts.new(v) for v in ((S, 0, S), (-S, 0, S), (0, S, S), (0, -S, S), (0, 0, 0.0), (0, 0, 2 * S))]
    faces = [(0, 2, 5), (2, 1, 5), (1, 3, 5), (3, 0, 5), (2, 0, 4), (1, 2, 4), (3, 1, 4), (0, 3, 4)]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.010, segments=2, affect='EDGES')
    it.part('Octa', bm, m_ol, 'Body', uvw=1.3, smooth=False)
    # бронепояс по экватору и болты (военная сборка)
    it.part('Belt', Q.lathe_at([(S * 0.74, S - 0.012), (S * 0.80, S - 0.008), (S * 0.80, S + 0.008),
                                (S * 0.74, S + 0.012)], seg=32, cap0=False, cap1=False), Q.graphite('Boss3Belt'),
            'Body', uvw=0.6)
    for k in range(8):
        a = 2 * math.pi * k / 8
        Q.hexbolt(it, (S * 0.80 * math.cos(a), S * 0.80 * math.sin(a), S), 'Z', r=0.0045, h=0.020, seg=12)
    # светящийся сердечник видно по рёбрам: чуть меньший октаэдр, повёрнутый на 45°
    bm2 = bmesh.new()
    geo.layers(bm2)
    k = 0.95
    vs = [bm2.verts.new(v) for v in ((S * k * 0.707, S * k * 0.707, S), (-S * k * 0.707, -S * k * 0.707, S),
                                     (-S * k * 0.707, S * k * 0.707, S), (S * k * 0.707, -S * k * 0.707, S),
                                     (0, 0, S - S * k), (0, 0, S + S * k))]
    for f in faces:
        bm2.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:])
    it.part('Glow', bm2, m_gl, 'Body', uvw=0.6, smooth=False)
    it.empty('grip_r', (0, 0, S))
    it.empty('socket', (0, 0, 0))
    return it


def build_core_boss_4(off):
    it = IT.Item('core_boss_4', off)
    it.node('Body')
    it.node('Details')
    R = 0.075
    m_gl = glass_lines('BossGlow4', 131.0, 5.0)
    it.part('Sphere', geo.bm_ico(R, 3), m_gl, 'Body', uvw=1.4)
    it.parts[-1].data.transform(K.T(0, 0, R + 0.010))
    it.part('Stand', K.ring(0.042, 0.008, 16, 4, (0, 0, 0.010)), Q.graphite('Boss4Stand', '#2A2C30'), 'Body', uvw=0.4)
    it.empty('grip_r', (0, 0, R + 0.010))
    it.empty('socket', (0, 0, 0))
    return it


# ---------- детали ----------
def build_part_power(off):
    it = IT.Item('part_power', off)
    it.node('Body')
    it.node('Details')
    W, D, H = 0.220, 0.140, 0.150
    m_case = Q.plastic('PowerCase', '#EDB82A', seed=141.0, extra=lambda nt, p, n, c: mixc(nt, fm(
        nt, 'MULTIPLY', maprange(nt, fm(nt, 'FRACT', fm(nt, 'DIVIDE', sepxyz(nt, p)[0], 0.055)), 0.70, 0.72, 0.0, 1.0),
        K.band(nt, sepxyz(nt, p)[2], 0.020, 0.120, 0.002)), c, hx('#202226')))
    m_bk = Q.graphite('PowerBlack', '#25272B')
    m_cu = Q.copper('TermCopper')
    m_led = Q.glow('PowerLed', off='#3A4248', on='#DDEEFA', k=0.55)
    it.part('Case', K.box((W, D, H), 0.012, (0, 0, H / 2)), m_case, 'Body', uvw=1.4)
    for sx in (-1, 1):
        it.part('Handle', K.tube([(sx * 0.070, -0.040, H), (sx * 0.070, -0.034, H + 0.034), (sx * 0.070, 0.034, H + 0.034),
                                  (sx * 0.070, 0.040, H)], 0.0070, seg=6, up=(1, 0, 0)), m_bk, 'Body', uvw=0.4)
        it.part('Terminal', Q.cyl(0.014, H, H + 0.026, seg=8, at=(sx * 0.030, 0.030, 0)), m_bk, 'Body', uvw=0.3)
        it.part('TermCap', Q.cyl(0.010, H + 0.026, H + 0.040, seg=8, at=(sx * 0.030, 0.030, 0)), m_cu, 'Details',
                uvw=0.2)
    it.part('Led', K.box((0.020, 0.004, 0.012), 0.0015, (0.070, -D / 2 - 0.0015, 0.130)), m_led, 'Body', uvw=0.2)
    it.empty('grip_r', (-0.070, 0, H + 0.034))
    it.empty('grip_l', (0.070, 0, H + 0.034))
    return it


def build_part_milproc(off):
    it = IT.Item('part_milproc', off)
    it.node('Body')
    it.node('Details')
    W, D, H = 0.180, 0.130, 0.070
    m_ol = Q.paint('MilOlive', '#5E6B3C', seed=151.0)
    m_gr = Q.graphite('MilGraphite', '#2C2F34')
    m_led = Q.glow('MilprocLed', off='#3A4A52', on='#A6DCF5', k=0.55)
    it.part('Case', K.box((W, D, H), 0.010, (0, 0, H / 2)), m_ol, 'Body', uvw=1.3)
    for k in range(6):
        it.part('Fin', K.box((0.008, D - 0.020, 0.030), 0.002, (-0.070 + 0.028 * k, 0, H + 0.014)), m_gr, 'Body',
                uvw=0.3)
    it.part('Connector', K.box((0.070, 0.020, 0.030), 0.004, (0.0, -D / 2 - 0.008, 0.032)), m_gr, 'Body', uvw=0.3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            Q.hexbolt(it, (sx * 0.080, sy * 0.055, H + 0.002), 'Z', r=0.0065, h=0.006)
    it.part('Led', K.box((0.012, 0.004, 0.010), 0.0015, (0.060, -D / 2 - 0.0015, 0.050)), m_led, 'Body', uvw=0.2)
    it.empty('grip_r', (0, 0, H / 2))
    return it


def build_geode(off):
    it = IT.Item('geode', off)
    it.node('Body')
    it.node('Details')
    R = 0.080
    m_crust = Q.metal('GeodeCrust', '#5A5248', tile='stone_flint', sat=0.2, gloss=0.1, seed=161.0, width=0.2)
    m_cav = Q.metal('GeodeQuartz', '#D8E6EE', tile='stone_flint', sat=0.0, gloss=0.8, seed=162.0, width=0.08,
                    extra=Q.spots('#6EA8D0', 0.7, 9.0, 162.0, 0.55))
    # полушарие корки, срез смотрит вверх-вперёд; внутри — щётка кристаллов
    bm = geo.bm_ico(R, 4)
    rnd = random.Random(7)
    for v in bm.verts:
        v.co *= 1.0 + rnd.uniform(-0.05, 0.05)
    keep = [f for f in bm.faces if f.calc_center_median().z > 0.004]
    bmesh.ops.delete(bm, geom=keep, context='FACES')
    IT.xf(bm, K.rot('X', -25))
    IT.xf(bm, K.T(0, 0, R * 0.95))
    it.part('Shell', bm, m_crust, 'Body', uvw=1.2, smooth=False)
    cav = K.disc(R * 0.92, 0.0, 16, up=True)
    IT.xf(cav, K.T(0, 0, -0.004))
    IT.xf(cav, K.rot('X', -25))
    IT.xf(cav, K.T(0, 0, R * 0.95))
    it.part('Cavity', cav, m_cav, 'Body', uvw=1.0, smooth=False)
    Mc = K.T(0, 0, R * 0.95) @ K.rot('X', -25)
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.3
        rr = 0.020 + 0.030 * (k % 3) / 2
        crystal = Q.lathe_at([(0.0, -0.004), (0.010, 0.0), (0.009, 0.014), (0.0, 0.028)], seg=6)
        IT.xf(crystal, Mc @ K.T(rr * math.cos(a), rr * math.sin(a), -0.006) @ K.rot('Y', 12 * math.cos(a)) @
              K.rot('X', -12 * math.sin(a)))
        it.part('Crystal', crystal, m_cav, 'Body', uvw=0.3, smooth=False)
    it.empty('grip_r', (0, 0, R * 0.6))
    return it


def build_rent_tag(off):
    it = IT.Item('rent_tag', off)
    it.node('Body')
    it.node('Details')
    m_tag = Q.cloth('RentTag', '#F0EEE8', seed=171.0)
    m_cord = Q.cloth('TagCord', '#6E6A62', seed=172.0)
    # ленточка: петля-узел и два свисающих хвоста (вниз, −Z) с вырезом «ласточкин хвост»
    it.part('Loop', K.ring(0.010, 0.0025, 10, 4, (0, 0, 0.0), K.rot('X', 90)), m_cord, 'Body', uvw=0.2)
    for sx, ang in ((-1, 10), (1, -14)):
        tail = K.prism([(-0.008, 0.0), (0.008, 0.0), (0.010, -0.060), (0.0, -0.050), (-0.010, -0.062)], 0.0012,
                       axis='Y')
        IT.xf(tail, K.T(sx * 0.006, 0.0, -0.008) @ K.rot('Y', ang))
        it.part('Tail', tail, m_tag, 'Body', uvw=0.5, smooth=False)
    it.part('Knot', geo.bm_ico(0.0065, 3), m_tag, 'Body', uvw=0.2)
    it.parts[-1].data.transform(K.T(0, 0, -0.008))
    it.empty('grip_r', (0, 0, 0))
    it.empty('tag', (0, 0, 0.010))
    return it


# ======================================================================================================
BUILDERS = {'bat_lithium': build_bat_lithium, 'fuel_can': build_fuel_can, 'kit_repair': build_kit_repair,
            'kit_hack': build_kit_hack, 'pack_dural': build_pack_dural, 'pack_ti': build_pack_ti,
            'card_2': build_card_2, 'card_3': build_card_3, 'card_4': build_card_4, 'key_core': build_key_core,
            'core_zone': build_core_zone, 'core_boss_2': build_core_boss_2, 'core_boss_3': build_core_boss_3,
            'core_boss_4': build_core_boss_4, 'part_power': build_part_power, 'part_milproc': build_part_milproc,
            'geode': build_geode, 'rent_tag': build_rent_tag}
ORDER = list(BUILDERS)
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((1.5 * k, 0.0, 0.0))
Q.finish(HERE, 'items_p2f', ORDER)

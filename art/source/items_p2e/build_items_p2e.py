# Предметы P2, пакет 4д (поток 2) — медицина медика 2–3-го уровня и блюда повара, контейнер art/export/items_p2e.glb.
# Мелочь в руке — в 1,5 раза крупнее настоящей (Каталог 1.5); каждое блюдо в своей посуде из найденного — блюда
# различаются силуэтом (правило уникальности 8). Красного нет (Каталог 1.9): острота рагу — оранжевый стручок.
#   med_stim            — шприц-тюбик, как армейский автоинъектор: светлый корпус, тёмный колпачок (узел cap),
#                         оранжевая жидкость в окошке. 0,20 × ⌀ 0,036.
#   med_army_kit        — оливковый подсумок-скатка на липучке, нашивка «белый крест на зелёном». 0,26 × 0,12 × 0,12.
#   med_regen_gel       — стеклянная ампула в металлической оправе, гель слабо светится серебристо-голубым (свечение
#                         RegenGel). ⌀ 0,05 × 0,15.
#   food_spicy_stew     — маленький чугунок с крышкой, к ручке крышки привязан сушёный оранжевый стручок. ⌀ 0,20 × 0,17.
#   food_pie            — пирог в клетчатом (сине-белом) полотенце, сверху видна румяная корка. ⌀ 0,26 × 0,09.
#   food_reservoir_soup — эмалированный бидончик (голубая эмаль со сколами), крышка, дужка. ⌀ 0,14 × 0,24.
#   food_mutant_salad   — деревянная плошка с яркой зеленью неестественного оттенка. ⌀ 0,20 × 0,10.
#   food_rare_fish      — копчёная рыбина на бечёвке. 0,36 м.
#   food_night_brew     — тёмная фляга, по горлышку слабое серебристое свечение (NightBrew). ⌀ 0,10 × 0,22.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p2e/build_items_p2e.py              (→ items_p2e.blend)
#   Blender -b art/source/items_p2e/items_p2e.blend --python art/source/items_p2e/export_items_p2e.py
#   кадры и значки — см. export_items_p2e.py
#
# Оси — lib/items_s2.py: дном на −Z, «лицом» (нашивка, окошко) к −Y; начало — grip_r.
import bpy, bmesh, math, os, sys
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


def cross_img(bg='#2F8A4A', fg='#F2F0E8'):
    c = K.canvas(128, 128)
    c.rect(0, 0, 1, 1, bg, r=0.12)
    c.rect(0.40, 0.16, 0.60, 0.84, fg)
    c.rect(0.16, 0.40, 0.84, 0.60, fg)
    return c


# ======================================================================================================
def build_stim(off):
    it = IT.Item('med_stim', off)
    it.node('Body')
    it.node('cap', (0, -0.075, 0.018))
    it.node('Details')
    Z = 0.018
    m_body = Q.plastic('StimBody', '#DCD8CC', seed=11.0, extra=lambda nt, p, n, c: mixc(nt, K.band(
        nt, sepxyz(nt, p)[1], 0.040, 0.060, 0.001), c, hx('#2F8A4A')))
    m_win = Q._cache('StimWindow', lambda: K.own('StimWindow', lambda nt, g: mixc(nt, maprange(
        nt, sepxyz(nt, texco(nt, None).outputs['Object'])[2], Z + 0.004, Z + 0.016, 0.0, 1.0), hx('#E8761E'),
        hx('#F6B060')), gloss=0.9))
    m_cap = Q.plastic('StimCap', '#2E3136', seed=12.0)
    it.part('Tube', Q.lathe_at([(0.0, 0.100), (0.012, 0.099), (0.017, 0.092), (0.017, 0.030), (0.0170, -0.010),
                                (0.016, -0.060)], axis='Y', seg=12, at=(0, 0, Z), cap1=False), m_body, 'Body', uvw=1.2)
    it.part('Window', Q.cyl(0.0175, -0.004, 0.026, axis='Y', seg=12, at=(0, 0, Z), cap0=False, cap1=False), m_win,
            'Body', uvw=0.6)
    it.part('Cap', Q.lathe_at([(0.0185, -0.056), (0.0185, -0.088), (0.014, -0.098), (0.0, -0.100)], axis='Y',
                              seg=12, at=(0, 0, Z), cap0=True), m_cap, 'cap', uvw=0.6)
    it.part('CapRib', Q.cyl(0.0198, -0.064, -0.070, axis='Y', seg=12, at=(0, 0, Z)), m_cap, 'cap', uvw=0.2)
    it.empty('grip_r', (0, 0.030, Z))
    it.empty('tip', (0, -0.100, Z), (rad(90), 0, 0))
    return it


def build_army_kit(off):
    it = IT.Item('med_army_kit', off)
    it.node('Body')
    it.node('Details')
    R, L = 0.058, 0.250
    IMG = cross_img().image('armykit_patch')
    m_ol = Q.cloth('KitOlive', '#5E6A3A', seed=21.0, extra=Q.spots('#4A5430', 0.4, 9.0, 21.0, 0.72))
    m_patch = K.image_mat('KitPatch', IMG, K.uv_planar((-0.030, -R - 0.01, R - 0.030), (1, 0, 0), (0, 0, 1), 0.060,
                                                       0.060), under='#2F8A4A')
    m_strap = Q.cloth('KitStrap', '#3C4428', seed=22.0)
    it.part('Roll', Q.lathe_at([(0.0, -L / 2), (R - 0.012, -L / 2), (R, -L / 2 + 0.012), (R, L / 2 - 0.012),
                                (R - 0.012, L / 2), (0.0, L / 2)], axis='X', seg=14, at=(0, 0, R)), m_ol, 'Body',
            uvw=1.4)
    # клапан скатки: плоский язык поверх, на липучке
    it.part('Flap', K.box((0.120, 0.050, 0.010), 0.004, (0.040, -0.030, 2 * R - 0.004),
                          K.rot('X', -24)), m_ol, 'Body', uvw=0.7)
    for x in (-0.080, 0.080):
        it.part('Strap', Q.lathe_at([(R + 0.002, x - 0.012), (R + 0.005, x - 0.010), (R + 0.005, x + 0.010),
                                     (R + 0.002, x + 0.012)], axis='X', seg=14, at=(0, 0, R), cap0=False,
                                    cap1=False), m_strap, 'Body', uvw=0.6)
    it.part('Patch', K.plate(0.060, 0.060, 0.004, (0.0, -R + 0.002, R + 0.006)), m_patch, 'Details', uvw=0.5,
            smooth=False)
    it.empty('grip_r', (0, 0, R))
    return it


def build_regen_gel(off):
    it = IT.Item('med_regen_gel', off)
    it.node('Body')
    it.node('Details')
    m_fr = Q.steel('GelFrame', '#C2C6C8')
    m_end = Q.dark_steel('GelEnds', '#34373C')
    m_gel = Q.glow('RegenGel', off='#8EA6B8', on='#C8E4F4', k=0.45, hi='#E0ECF2', gloss=1.0)
    it.part('Base', Q.lathe_at([(0.0, 0.0), (0.026, 0.0), (0.027, 0.006), (0.027, 0.020), (0.022, 0.024),
                                (0.0, 0.024)], seg=14), m_end, 'Body', uvw=0.6)
    it.part('Top', Q.lathe_at([(0.0, 0.126), (0.022, 0.126), (0.027, 0.130), (0.027, 0.144), (0.016, 0.150),
                               (0.0, 0.152)], seg=14), m_end, 'Body', uvw=0.6)
    it.part('Gel', Q.cyl(0.0175, 0.024, 0.126, seg=12, cap0=False, cap1=False), m_gel, 'Body', uvw=0.8)
    for a in (0, 120, 240):              # три стойки оправы
        ax = rad(a + 30)
        it.part('Bar', Q.cyl(0.0042, 0.020, 0.130, seg=6, at=(0.022 * math.sin(ax), -0.022 * math.cos(ax), 0)), m_fr,
                'Body', uvw=0.4)
    it.part('Band', Q.cyl(0.0235, 0.070, 0.080, seg=14, cap0=False, cap1=False), m_fr, 'Details', uvw=0.3)
    it.empty('grip_r', (0, 0, 0.075))
    return it


# ======================================================================================================
def build_spicy_stew(off):
    it = IT.Item('food_spicy_stew', off)
    it.node('Body')
    it.node('lid', (0, 0, 0.128))
    it.node('Details')
    m_ci = Q.metal('CastIron', '#3A3836', tile='rust_iron', sat=0.15, gloss=0.25, seed=31.0, width=0.15,
                   extra=Q.chain(Q.spots('#5A5652', 0.4, 8.0, 31.0, 0.6), Q.rust(0.35, 9.0, 31.0, '#6E4A34')))
    m_pod = Q.plastic('ChiliPod', '#E8761E', seed=32.0, gloss=0.5, tile='plaster_limewash',
                      extra=Q.spots('#B84E14', 0.5, 20.0, 32.0, 0.6))
    m_tw = Q.cloth('Twine', '#C8B48A', seed=33.0)
    prof = [(0.0, 0.0), (0.055, 0.0), (0.082, 0.030), (0.098, 0.070), (0.094, 0.110), (0.080, 0.128),
            (0.084, 0.132)]
    it.part('Pot', Q.lathe_at(prof, seg=18, cap1=False), m_ci, 'Body', uvw=1.4)
    for sx in (-1, 1):                     # ушки-ручки
        it.part('Ear', K.box((0.030, 0.040, 0.016), 0.006, (sx * 0.104, 0, 0.112)), m_ci, 'Body', uvw=0.4)
    it.part('Lid', Q.lathe_at([(0.088, 0.128), (0.088, 0.134), (0.060, 0.148), (0.020, 0.154), (0.0, 0.155)], seg=18),
            m_ci, 'lid', uvw=1.0)
    it.part('Knob', Q.lathe_at([(0.010, 0.152), (0.014, 0.170), (0.0, 0.174)], seg=8), m_ci, 'lid', uvw=0.3)
    # сушёный стручок на бечёвке у ручки крышки
    pod = K.tube([(0.012, 0.004, 0.168), (0.040, -0.010, 0.162), (0.068, -0.022, 0.152), (0.084, -0.030, 0.146)],
                 [0.0085, 0.0095, 0.0070, 0.0025], seg=6, up=(0, 0, 1))
    it.part('Pod', pod, m_pod, 'lid', uvw=0.5)
    it.part('Tie', K.ring(0.0155, 0.0022, 10, 3, (0, 0, 0.165)), m_tw, 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, 0.080))
    return it


def pie_crust(nt, g):
    """круг 2: решётка из полосок теста (два направления), в щелях — тёмная ягодная начинка, корка румяная
    к краям полосок, блестящие капли сиропа"""
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    per = 0.030
    s1 = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, y), per)), 0.5))
    s2 = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', x, y), per)), 0.5))
    strip = fm(nt, 'MAXIMUM', maprange(nt, s1, 0.30, 0.22, 0.0, 1.0), maprange(nt, s2, 0.30, 0.22, 0.0, 1.0))
    edge = fm(nt, 'MINIMUM', s1, s2)
    dough = mixc(nt, maprange(nt, noise(nt, p, 60.0, 2.0), 0.35, 0.65, 0.0, 1.0), hx('#E2A85A'), hx('#C8843A'))
    dough = mixc(nt, maprange(nt, fm(nt, 'MAXIMUM', s1, s2), 0.10, 0.0, 0.0, 0.6), dough, hx('#F0C27A'))
    dough = mixc(nt, maprange(nt, noise(nt, p, 140.0, 1.0, (4, 4, 4)), 0.66, 0.70, 0.0, 0.6), dough, hx('#9A5A22'))
    fill = mixc(nt, maprange(nt, noise(nt, p, 90.0, 1.0, (7, 1, 3)), 0.5, 0.7, 0.0, 1.0), hx('#3A2A5A'),
                hx('#6A4A8E'))
    r = K.radial(nt, p, 'Z')
    rim = maprange(nt, r, 0.080, 0.086, 0.0, 1.0)                 # бортик — сплошное тесто
    c = mixc(nt, fm(nt, 'MAXIMUM', strip, rim), fill, dough)
    return c


def build_pie(off):
    it = IT.Item('food_pie', off)
    it.node('Body')
    it.node('Details')
    m_towel = Q._cache('Towel', lambda: K.own('Towel', lambda nt, g: (lambda p: mixc(
        nt, fm(nt, 'ADD', maprange(nt, fm(nt, 'FRACT', fm(nt, 'DIVIDE', sepxyz(nt, p)[0], 0.036)), 0.48, 0.52, 0.0,
                                   0.5),
               maprange(nt, fm(nt, 'FRACT', fm(nt, 'DIVIDE', sepxyz(nt, p)[1], 0.036)), 0.48, 0.52, 0.0, 0.5)),
        hx('#ECE8DC'), hx('#2456B8')))(texco(nt, None).outputs['Object'])))
    m_crust = Q._cache('Crust', lambda: K.own('Crust', pie_crust, gloss=0.35))
    # полотенце: широкий низкий «мешок» с загнутыми краями, сверху открыт пирог
    prof = [(0.0, 0.0), (0.110, 0.0), (0.130, 0.020), (0.136, 0.050), (0.122, 0.070), (0.104, 0.072)]
    bm = Q.lathe_at(prof, seg=16, cap1=False)
    for v in bm.verts:                     # складки
        a = math.atan2(v.co.y, v.co.x)
        v.co.z += 0.008 * math.sin(a * 4) * (v.co.z > 0.03)
    it.part('Towel', bm, m_towel, 'Body', uvw=1.4)
    it.part('Pie', Q.lathe_at([(0.106, 0.050), (0.110, 0.070), (0.090, 0.084), (0.040, 0.090), (0.0, 0.091)],
                              seg=16, cap0=False), m_crust, 'Body', uvw=1.2)
    # углы полотенца, загнутые поверх края
    for a in (35, 155, 275):
        ax = rad(a)
        corner = K.tube([(0.110 * math.cos(ax), 0.110 * math.sin(ax), 0.070),
                         (0.080 * math.cos(ax + 0.2), 0.080 * math.sin(ax + 0.2), 0.090)], 0.020, 0.006, seg=6,
                        up=(0, 0, 1))
        it.part('Corner', corner, m_towel, 'Body', uvw=0.5)
    it.empty('grip_r', (0, 0, 0.045))
    return it


def build_reservoir_soup(off):
    it = IT.Item('food_reservoir_soup', off)
    it.node('Body')
    it.node('lid', (0, 0, 0.200))
    it.node('Details')
    m_en = Q.metal('EnamelBlue', '#7FB4D6', tile='plastic_ivory', sat=0.0, gloss=0.6, seed=51.0, width=0.3,
                   extra=Q.chain(Q.spots('#2A2C30', 0.85, 11.0, 51.0, 0.68), Q.spots('#E6EEF2', 0.4, 6.0, 52.0, 0.62),
                                 lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', maprange(
                                     nt, K.radial(nt, p, 'Y', (0.0, 0.110)), 0.026, 0.022, 0.0, 1.0),
                                     maprange(nt, sepxyz(nt, p)[1], -0.04, -0.05, 0.0, 1.0)), c, hx('#F2F0E8'))))
    m_rim = Q.dark_steel('EnamelRim', '#2C3036')
    prof = [(0.0, 0.0), (0.060, 0.0), (0.068, 0.012), (0.070, 0.120), (0.058, 0.165), (0.044, 0.180),
            (0.044, 0.200)]
    it.part('Can', Q.lathe_at(prof, seg=18, cap1=False), m_en, 'Body', uvw=1.4)
    it.part('Rim', Q.cyl(0.0465, 0.194, 0.204, seg=18, cap0=False, cap1=False), m_rim, 'Body', uvw=0.3)
    it.part('Lid', Q.lathe_at([(0.050, 0.200), (0.050, 0.210), (0.030, 0.218), (0.0, 0.220)], seg=18), m_en, 'lid',
            uvw=0.6)
    it.part('LidKnob', Q.lathe_at([(0.008, 0.218), (0.012, 0.230), (0.0, 0.233)], seg=8), m_rim, 'lid', uvw=0.2)
    # дужка: проволочная ручка над крышкой, в ушках
    bail = [(-0.064, 0, 0.150)] + [(-0.064 * math.cos(t), 0, 0.150 + 0.110 * math.sin(t))
                                   for t in [math.pi * i / 10 for i in range(1, 10)]] + [(0.064, 0, 0.150)]
    it.part('Bail', K.tube(bail, 0.0032, seg=5, up=(0, 1, 0)), m_rim, 'Details', uvw=0.4)
    for sx in (-1, 1):
        it.part('Lug', K.box((0.010, 0.018, 0.020), 0.003, (sx * 0.066, 0, 0.150)), m_rim, 'Body', uvw=0.2)
    it.empty('grip_r', (0, 0, 0.255))
    return it


def salad_leaves(nt, g):
    """круг 2: горка листьев — ячейки Вороного разного оттенка (кислотно-зелёный, бирюзовый, фиолетовые прожилки),
    тёмные щели между листьями и светлые жилки по середине (раньше — бесформенные пятна)"""
    p = texco(nt, None).outputs['Object']
    v = nt.nodes.new('ShaderNodeTexVoronoi')
    v.inputs['Scale'].default_value = 45.0
    nt.links.new(p, v.inputs['Vector'])
    r = sepxyz(nt, v.outputs['Color'])[0]
    c = mixc(nt, maprange(nt, r, 0.3, 0.7, 0.0, 1.0), hx('#5BEA3C'), hx('#2BC8A8'))
    c = mixc(nt, maprange(nt, r, 0.82, 0.86, 0.0, 1.0), c, hx('#9A5AD8'))
    e = nt.nodes.new('ShaderNodeTexVoronoi')
    e.feature = 'DISTANCE_TO_EDGE'
    e.inputs['Scale'].default_value = 45.0
    nt.links.new(p, e.inputs['Vector'])
    c = mixc(nt, maprange(nt, e.outputs['Distance'], 0.08, 0.0, 0.0, 0.8), c, hx('#14402A'))
    vein = noise(nt, p, 120.0, 1.0, (2, 2, 2), stretch=(1.0, 0.15, 1.0))
    return mixc(nt, maprange(nt, vein, 0.50, 0.53, 0.0, 0.45), c, hx('#D8FFB0'))


def build_mutant_salad(off):
    it = IT.Item('food_mutant_salad', off)
    it.node('Body')
    it.node('Details')
    m_bowl = Q.wood('BowlWood', '#B48A5A', 0.3, tile='wood_dark_oily')
    m_grn = Q._cache('MutantGreens', lambda: K.own('MutantGreens', salad_leaves, gloss=0.5))
    prof = [(0.0, 0.0), (0.050, 0.0), (0.058, 0.008), (0.090, 0.050), (0.100, 0.072), (0.094, 0.074),
            (0.084, 0.056), (0.048, 0.018), (0.0, 0.016)]
    it.part('Bowl', Q.lathe_at(prof, seg=18, cap1=False), m_bowl, 'Body', uvw=1.3)
    # горка зелени: бугристая полусфера и торчащие листья
    bm = geo.bm_ico(0.082, 3, 0.55)
    import random
    rnd = random.Random(5)
    for v in bm.verts:
        v.co *= 1.0 + rnd.uniform(-0.10, 0.12)
        v.co.z = max(v.co.z, -0.01)
    IT.xf(bm, K.T(0, 0, 0.060))
    it.part('Greens', bm, m_grn, 'Body', uvw=1.0, smooth=True)
    for k in range(10):                        # торчащие листья по кругу, в два яруса
        a = rad(36 * k + 10)
        rr, zz, tilt = (0.045, 0.098, -35) if k % 2 else (0.062, 0.084, -55)
        lp = [(0, 0), (0.008, 0.008), (0.018, 0.011), (0.030, 0.008), (0.038, 0.002), (0.030, -0.006),
              (0.018, -0.009), (0.008, -0.007)]
        leaf = K.prism(lp, 0.0016, axis='Z')
        IT.xf(leaf, K.T(rr * math.cos(a), rr * math.sin(a), zz) @ K.rot('Z', math.degrees(a)) @ K.rot('Y', tilt))
        it.part('Leaf', leaf, m_grn, 'Details', uvw=0.3, smooth=False)
    it.empty('grip_r', (0, 0, 0.040))
    return it


def fish_skin(nt, g):
    """круг 2: копчёная рыба — золотистая спина темнее, чешуя ячейками, жаберная дуга и глаз"""
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    c = mixc(nt, maprange(nt, z, 0.028, 0.060, 0.0, 1.0), hx('#E8AE52'), hx('#7A4618'))
    c = K.spots(nt, p, c, '#F2C878', 0.5, 12.0, 3.0, thr=0.62)
    v = nt.nodes.new('ShaderNodeTexVoronoi')
    v.feature = 'DISTANCE_TO_EDGE'
    v.inputs['Scale'].default_value = 170.0
    mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(p, mp.inputs['Vector'])
    mp.inputs['Scale'].default_value = (1.0, 0.7, 1.0)
    nt.links.new(mp.outputs[0], v.inputs['Vector'])
    body = maprange(nt, y, -0.110, -0.100, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, v.outputs['Distance'], 0.10, 0.0, 0.0, 0.45), body), c,
             hx('#5A3410'))
    gill = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'ADD', y, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', z, 0.040),
                                                                       fm(nt, 'SUBTRACT', z, 0.040))), -0.112))
    c = mixc(nt, maprange(nt, gill, 0.003, 0.0015, 0.0, 0.9), c, hx('#4A2A0E'))
    eye = fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'ADD', y, 0.142), fm(nt, 'ADD', y, 0.142)),
             fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', z, 0.050), fm(nt, 'SUBTRACT', z, 0.050)))
    c = mixc(nt, maprange(nt, eye, 0.000070, 0.000050, 0.0, 1.0), c, hx('#F0E2B8'))
    return mixc(nt, maprange(nt, eye, 0.000025, 0.000015, 0.0, 1.0), c, hx('#1A1208'))


def build_rare_fish(off):
    it = IT.Item('food_rare_fish', off)
    it.node('Body')
    it.node('Details')
    m_fish = Q._cache('SmokedFish', lambda: K.own('SmokedFish', fish_skin, gloss=0.55))
    m_tw = Q.cloth('Twine', '#C8B48A', seed=33.0)
    # тело вдоль Y: голова −Y, хвост +Y, сплющено по X
    prof = [(0.0, -0.170), (0.020, -0.160), (0.036, -0.120), (0.042, -0.060), (0.040, 0.010), (0.028, 0.080),
            (0.012, 0.130), (0.006, 0.140)]
    bm = Q.lathe_at(prof, axis='Y', seg=12)
    for v in bm.verts:
        v.co.x *= 0.45
    IT.xf(bm, K.T(0, 0, 0.040))
    it.part('Fish', bm, m_fish, 'Body', uvw=1.4)
    tail = K.prism([(0.134, 0.040), (0.190, 0.080), (0.176, 0.040), (0.190, 0.000)], 0.0025)
    it.part('Tail', tail, m_fish, 'Body', uvw=0.6, smooth=False)
    fin = K.prism([(-0.040, 0.078), (0.020, 0.096), (0.040, 0.076)], 0.0020)
    it.part('Fin', fin, m_fish, 'Details', uvw=0.3, smooth=False)
    # бечёвка: петля через жабры
    loop = [(0.0, -0.120, 0.040)] + [(0.0, -0.120 - 0.050 * math.sin(t), 0.040 + 0.080 * (1 - math.cos(t)) / 2 + 0.03 * math.sin(t))
                                     for t in [math.pi * i / 8 for i in range(1, 9)]]
    it.part('Twine', K.tube(loop, 0.0028, seg=4, up=(1, 0, 0)), m_tw, 'Details', uvw=0.3)
    it.empty('grip_r', (0, -0.150, 0.110))
    return it


def build_night_brew(off):
    it = IT.Item('food_night_brew', off)
    it.node('Body')
    it.node('Details')
    m_fl = Q.metal('BrewFlask', '#2E3440', tile='plastic_graphite', sat=0.2, gloss=0.5, seed=61.0, bump=0.2,
                   extra=Q.spots('#4A5464', 0.4, 8.0, 61.0, 0.62))
    m_neck = Q.glow('NightBrew', off='#9AA6B4', on='#D2E2F0', k=0.4, hi='#E4ECF2')
    m_cork = Q.wood('BrewCork', '#9C7448', 0.1, tile='wood_dark_oily')
    prof = [(0.0, 0.0), (0.046, 0.0), (0.052, 0.012), (0.052, 0.120), (0.040, 0.160), (0.020, 0.176)]
    bm = Q.lathe_at(prof, seg=16, cap1=False)
    for v in bm.verts:
        if v.co.z < 0.168:
            v.co.y *= 0.62
    it.part('Flask', bm, m_fl, 'Body', uvw=1.4)
    it.part('Neck', Q.lathe_at([(0.020, 0.174), (0.016, 0.182), (0.016, 0.200), (0.019, 0.204)], seg=12, cap0=False,
                               cap1=False), m_neck, 'Body', uvw=0.5)
    it.part('Cork', Q.lathe_at([(0.0, 0.198), (0.015, 0.198), (0.017, 0.222), (0.0, 0.224)], seg=10), m_cork, 'Body',
            uvw=0.3)
    it.part('Strap', Q.cyl(0.054, 0.070, 0.084, seg=16, cap0=False, cap1=False), Q.cloth('BrewStrap', '#5A4A38'),
            'Details', uvw=0.4)
    it.parts[-1].data.transform(Matrix.Diagonal((1.0, 0.64, 1.0, 1.0)))
    it.empty('grip_r', (0, 0, 0.090))
    return it


# ======================================================================================================
BUILDERS = {'med_stim': build_stim, 'med_army_kit': build_army_kit, 'med_regen_gel': build_regen_gel,
            'food_spicy_stew': build_spicy_stew, 'food_pie': build_pie, 'food_reservoir_soup': build_reservoir_soup,
            'food_mutant_salad': build_mutant_salad, 'food_rare_fish': build_rare_fish,
            'food_night_brew': build_night_brew}
ORDER = list(BUILDERS)
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((1.5 * k, 0.0, 0.0))
Q.finish(HERE, 'items_p2e', ORDER)

# Предметы P2, пакет 4в (поток 2) — огнестрел старших тиров и патроны, контейнер art/export/items_p2c.glb.
# Силуэтный тест сверху (Каталог 3.3): стальной пистолет — короткий прямоугольный; помповый — средний с толстым
# цевьём; автомат — с магазином вбок; армейская — длинная тёмная с белым обломком прицела и сошками; разрядник — с
# белыми изоляторами; штурмовая — короткая, магазин позади рукояти; снайперская — самая длинная, с огромным дульным
# тормозом; рельсовая — два рельса со щелью насквозь. Тонкой прицельной линии нет ни у кого (язык машин).
#   gun_steel_pistol  — тир 2: прямоугольный затвор на болтах, рукоять с насечкой, магазин внизу, медная мушка. 0,26 м.
#   gun_pump_shotgun  — тир 2: ствол над трубчатым магазином, подвижное цевьё-помпа в жёлтой обмотке, приклад из двух
#                       досок. 1,15 м.
#   gun_smg_homemade  — тир 2: пистолет-пулемёт из труб — кожух с дырками, магазин торчит вбок влево, проволочный
#                       приклад, на коробке два сервопривода, жёлтый и синий провода к блоку у рукояти. 0,95 м.
#   gun_army_rifle    — тир 2+: тёмная легированная сталь, скелетный приклад, прицел — объектив дрона в обломке белого
#                       корпуса Опекуна, сошки сложены под цевьём, дульный тормоз с побежалостью. 1,30 м.
#   gun_discharger    — тир 2+: толстый короткий ствол, три белых рёбристых изолятора, две банки конденсаторов,
#                       медная обмотка, вилка электродов (свечение DischargeArc), снизу кассета ячеек. 1,00 м.
#   gun_assault_rifle — тир 3: буллпап — магазин позади рукояти, кожух с прорезями, сверху сенсорный блок андроида с
#                       линзой (свечение SensorEye) и антенной. 0,95 м.
#   gun_ti_sniper     — тир 3: самая длинная, толстый ствол с многокамерным дульным тормозом, скелетный приклад с
#                       моноподом, большой прицел. 1,55 м.
#   gun_railgun       — тир 3: два открытых рельса со щелью насквозь, восемь неодимовых колец (узлы ring_1…8, свечение
#                       RailRing — по очереди), золотые контакты, сзади бронированный блок военного процессора. 1,50 м.
#   ammo_ap           — бронебойные: металлический цинк с откидной ручкой и защёлкой, крышка приоткрыта — видны
#                       чёрно-синие носики пуль; трафаретная надпись. 0,18 × 0,10 × 0,12.
#   ammo_w            — вольфрамовые: военный пенал с ребристыми боками, открыт — патроны в светлой пене по ячейкам,
#                       почти чёрные сердечники. 0,20 × 0,08 × 0,08.
#   ammo_cell         — энергоячейки: кассета из пяти белых цилиндрических ячеек в тёмном держателе, полоска заряда
#                       (свечение CellCharge). 0,14 × 0,06 × 0,10.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p2c/build_items_p2c.py              (→ items_p2c.blend)
#   Blender -b art/source/items_p2c/items_p2c.blend --python art/source/items_p2c/export_items_p2c.py
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p2c.glb   (кадры)
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2c.glb kind=item
#
# Оси — lib/items_s2.py: огнестрел — начало grip_r (середина рукояти), ствол −Y, верх +Z, правая сторона −X;
# патроны — дном на −Z, «лицом» к −Y, начало — центр.
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import geo, items_s2 as IT, items_p1 as K, items_p2 as Q
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco

rad = math.radians
Q.setup()
STOW_R = Q.STOW_R
FWD = (rad(90), 0, 0)          # оси muzzle: +Z пустышки (glTF) — вдоль ствола


def bore(it, y, z, r, x=0.0, nd='Body'):
    """тёмный канал ствола на дульном срезе (нормаль −Y)"""
    return it.part('Bore', K.disc(r, y - 0.0005, 10, up=False, axis='Y', cx=z, cy=x), Q.flat('Bore', '#121212'), nd,
                   uvw=0.2, smooth=False)


def barrel(r, y0, y1, z, x=0.0, seg=10, r2=None, cap0=True, cap1=False):
    return Q.cyl(r, y0, y1, axis='Y', seg=seg, at=(x, 0, z), r2=r2, cap0=cap0, cap1=cap1)


def pistol_grip(y0, z0, y1, z1, w, d, t=None):
    """наклонная пистолетная рукоять: от (y0, z0) вверху к (y1, z1) внизу, ширина по X 2w, глубина 2d"""
    return K.tube([(0, y0, z0), (0, (y0 + y1) / 2, (z0 + z1) / 2), (0, y1, z1)], [w, w, w * 1.04], [d, d, d * 1.05],
                  seg=8, up=(1, 0, 0))


def trigger_guard(it, y0, y1, z, nd='Details'):
    it.part('Guard', K.tube([(0, y0, z + 0.022), (0, y0 - 0.004, z), (0, (y0 + y1) / 2, z - 0.006), (0, y1, z),
                             (0, y1 + 0.002, z + 0.022)], 0.0045, 0.0030, seg=4, up=(1, 0, 0)), Q.dark_steel(), nd,
            uvw=0.3)
    it.part('Trigger', K.tube([(0, (y0 + y1) / 2 + 0.002, z + 0.026), (0, (y0 + y1) / 2 + 0.004, z + 0.010),
                               (0, (y0 + y1) / 2 + 0.010, z + 0.004)], 0.0040, 0.0030, seg=4, up=(1, 0, 0)),
            Q.dark_steel(), nd, uvw=0.3)


def lens(name='Lens'):
    return Q._cache(name, lambda: K.own(name, lambda nt, g: mixc(nt, maprange(nt, K.radial(
        nt, texco(nt, None).outputs['Object'], 'Y', (0.0, 0.0)), 0.0, 0.03, 0.0, 1.0), hx('#9ED2E8'), hx('#1C2C3A')),
        gloss=1.0))


def skeleton_stock(y0, y1, z_top, z_bot, t=0.010, holes=2, r=0.006):
    """скелетный приклад настоящей формы: гребень, шейка к рукояти, затыльник; окна облегчения"""
    L = y1 - y0
    outer = [(y0, z_top), (y0 + L * 0.40, z_top + 0.006), (y1 - 0.010, z_top + 0.014), (y1 + 0.004, z_top + 0.004),
             (y1 + 0.006, z_bot + 0.010), (y1 - 0.008, z_bot - 0.004), (y0 + L * 0.55, z_bot + 0.024),
             (y0 + L * 0.18, z_bot + 0.050), (y0, z_bot + 0.066)]
    hs = []
    if holes >= 1:
        hs.append([(y0 + L * 0.10, z_top - 0.016), (y0 + L * 0.46, z_top - 0.012), (y0 + L * 0.46, z_bot + 0.036),
                   (y0 + L * 0.14, z_bot + 0.058)])
    if holes >= 2:
        hs.append([(y0 + L * 0.56, z_top - 0.010), (y1 - 0.024, z_top - 0.002), (y1 - 0.024, z_bot + 0.012),
                   (y0 + L * 0.56, z_bot + 0.028)])
    return Q.side(outer, t, r, 3, holes=hs)


def swivel(it, y, z, x=0.0, nd='Details', m=None):
    """антабка: колечко под ремень"""
    it.part('Swivel', K.ring(0.008, 0.0018, 24, 6, (x, y, z - 0.010), Matrix.Rotation(rad(90), 4, 'Y')),
            m or Q.dark_steel('BluedSmall', '#2C3036'), nd, uvw=0.2)
    it.part('SwivelBase', Q.cyl(0.004, z - 0.004, z + 0.004, seg=12, at=(x, y, 0)), m or Q.dark_steel(
        'BluedSmall', '#2C3036'), nd, uvw=0.1)


def guard_trigger(it, y_front, y_back, z_top, depth=0.034, nd='Details', m=None):
    """спусковая скоба (гнутая полоса) и спуск — настоящей формы"""
    m = m or blued('BluedSmall')
    yc = (y_front + y_back) / 2
    pts = [(0, y_front, z_top)] + [(0, yc + (y_front - yc) * math.cos(t), z_top - depth * math.sin(t))
                                   for t in [math.pi * i / 10 for i in range(1, 10)]] + [(0, y_back, z_top)]
    it.part('Guard', K.tube(pts, 0.0050, 0.0028, seg=8, up=(1, 0, 0)), m, nd, uvw=0.4)
    tr = [(0, yc - 0.002, z_top), (0, yc - 0.004, z_top - 0.012), (0, yc + 0.000, z_top - 0.022),
          (0, yc + 0.006, z_top - 0.026)]
    it.part('Trigger', K.tube(tr, 0.0042, 0.0022, seg=8, up=(1, 0, 0)), m, nd, uvw=0.3)


def blued(name='Blued', base='#2E3238', seed=1.0):
    """воронёная сталь: тёмная с синевой, светлые потёртости на кромках"""
    return Q.metal(name, base, sat=0.3, gloss=0.6, seed=seed, edge=0.55, axis='Y',
                   extra=Q.spots('#4A5260', 0.35, 7.0, seed, 0.64))


def polymer(name='Polymer', base='#2A2C30', seed=2.0):
    return Q.metal(name, base, tile='plastic_graphite', sat=0.2, gloss=0.25, seed=seed, edge=0.4, width=0.06,
                   contrast=2.2)


def front_sight(it, y, z, h=0.016, m=None, nd='Details'):
    it.part('FrontSight', Q.side([(y - 0.008, z), (y + 0.010, z), (y + 0.006, z + h), (y - 0.004, z + h)], 0.0028,
                                 0.001, 1), m or blued('BluedSmall'), nd, uvw=0.2)


def rear_sight(it, y, z, m=None, nd='Details'):
    for sx in (-1, 1):
        it.part('RearSight', K.box((0.006, 0.014, 0.012), 0.0015, (sx * 0.006, y, z + 0.006)), m or blued(
            'BluedSmall'), nd, uvw=0.1)


def mag_curved(y0, z0, y1, z1, w, curve=0.02, t=0.012):
    """изогнутый коробчатый магазин по боковому силуэту: от (y0, z0)–(y1, z0) вниз к (…, z1) с изгибом вперёд"""
    pts = [(y0, z0), (y1, z0)]
    n = 5
    for i in range(1, n + 1):
        k = i / n
        pts.append((y1 - curve * k * k, z0 + (z1 - z0) * k))
    for i in range(n, 0, -1):
        k = i / n
        pts.append((y0 - curve * k * k - 0.004 * k, z0 + (z1 - z0) * k))
    return Q.side(pts, t, 0.003, 2)


# ======================================================================================================
# ---------- gun_steel_pistol ----------
# Образец — самозарядный пистолет со свободным затвором: прямоугольный затвор на болтах, рамка со скобой, рукоять
# с насечкой (полимерные щёчки), магазин внизу, медная мушка; курок сзади.
def build_steel_pistol(off):
    it = IT.Item('gun_steel_pistol', off)
    it.node('Body')
    it.node('slide', (0, 0, 0.112))
    it.node('mag', (0, 0.020, -0.030))
    it.node('Details')
    m_sl = Q.steel('PistolSlide', '#B4B8BB', extra=lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', K.band(
        nt, sepxyz(nt, p)[1], 0.012, 0.046, 0.001), maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(
            nt, 'FRACT', fm(nt, 'DIVIDE', sepxyz(nt, p)[1], 0.005)), 0.5)), 0.28, 0.40, 0.0, 0.8)), c, hx('#3A3E44')))
    m_fr = blued('PistolFrame', '#30343A', 3.0)
    m_gr = polymer('PistolGrip', '#2A2C30')
    m_bore = Q.flat('Bore', '#121212')
    # затвор: скошенный нос, окно выброса справа (−X), задние насечки (текстура)
    sl = [(-0.200, 0.094), (0.050, 0.094), (0.054, 0.104), (0.050, 0.140), (-0.188, 0.140), (-0.200, 0.128)]
    it.part('Slide', Q.side(sl, 0.0165, 0.005, 8), m_sl, 'slide', uvw=1.6)
    it.part('Port', K.box((0.004, 0.040, 0.016), 0.0015, (-0.0160, -0.050, 0.128)), m_bore, 'slide', uvw=0.2)
    it.part('BarrelHood', K.box((0.020, 0.040, 0.012), 0.002, (0, -0.050, 0.137)), Q.steel('BarrelSteel', '#8E9296'),
            'slide', uvw=0.3)
    it.part('Muzzle', barrel(0.0090, -0.196, -0.204, 0.112, seg=24, cap0=False), Q.steel('BarrelSteel', '#8E9296'),
            'slide', uvw=0.2)
    bore(it, -0.204, 0.112, 0.0058, nd='slide')
    front_sight(it, -0.186, 0.140, 0.010, Q.copper('SightCopper'), 'slide')
    rear_sight(it, 0.040, 0.140, nd='slide')
    for y in (-0.160, -0.080, 0.010):
        for sx in (-1, 1):
            Q.hexbolt(it, (sx * 0.0170, y, 0.120), 'X', r=0.0042, h=0.003, nd='slide', seg=6)
    # рамка: пыльник, скоба — окно в силуэте, рукоять под наклоном
    fr = [(-0.170, 0.094), (0.046, 0.094), (0.060, 0.088), (0.052, 0.040), (0.040, -0.020), (0.030, -0.030),
          (-0.012, -0.030), (-0.008, 0.010), (-0.020, 0.052), (-0.050, 0.050), (-0.090, 0.068), (-0.170, 0.074)]
    hole = [(-0.074, 0.074), (-0.026, 0.074), (-0.024, 0.060), (-0.034, 0.050), (-0.070, 0.058)]
    it.part('Frame', Q.side(fr, 0.0135, 0.006, 8, holes=[hole]), m_fr, 'Body', uvw=1.4)
    gp = [(-0.006, 0.072), (0.040, 0.072), (0.050, 0.040), (0.036, -0.022), (-0.008, -0.022), (-0.012, 0.012),
          (-0.018, 0.050)]
    for sx in (-1, 1):
        it.part('GripPanel', Q.side(gp, 0.0030, 0.006, 8), m_gr, 'Body', uvw=0.9)
        it.parts[-1].data.transform(K.T(sx * 0.0150, 0, 0))
        Q.hexbolt(it, (sx * 0.0182, 0.018, 0.024), 'X', r=0.0040, h=0.002, seg=12)
    it.part('Mag', K.box((0.026, 0.048, 0.010), 0.003, (0, 0.012, -0.034)), m_fr, 'mag', uvw=0.4)
    it.part('Trigger', K.tube([(0, -0.046, 0.074), (0, -0.050, 0.064), (0, -0.046, 0.056)], 0.0040, 0.0022, seg=8,
                              up=(1, 0, 0)), m_fr, 'Details', uvw=0.2)
    it.part('Hammer', Q.side([(0.046, 0.110), (0.058, 0.112), (0.068, 0.130), (0.060, 0.134), (0.050, 0.122)], 0.004,
                             0.002, 2), m_fr, 'Details', uvw=0.2)
    it.part('SlideStop', K.box((0.004, 0.034, 0.006), 0.0015, (0.0150, -0.040, 0.098)), m_fr, 'Details', uvw=0.1)
    it.part('Lanyard', K.ring(0.006, 0.0016, 24, 6, (0, 0.034, -0.030), Matrix.Rotation(rad(90), 4, 'Y')), m_fr,
            'Details', uvw=0.1)
    it.empty('grip_r', (0, 0, 0))
    it.empty('muzzle', (0, -0.206, 0.112), FWD)
    it.empty('eject', (-0.017, -0.050, 0.128))
    it.empty('stow', (-0.02, -0.06, 0.03), STOW_R)
    return it


# ---------- gun_pump_shotgun ----------
# Образец — помповое ружьё: ствольная коробка с окном выброса, ствол с планкой и мушкой-бусиной, трубчатый магазин,
# цевьё-помпа с рёбрами в жёлтой обмотке, приклад из двух досок (гребень, шейка, затыльник), антабки.
def build_pump_shotgun(off):
    it = IT.Item('gun_pump_shotgun', off)
    it.node('Body')
    it.node('pump', (0, -0.38, 0.060))
    it.node('Details')
    m_st = Q.steel('ShotBarrel', '#ADB2B5')
    m_rc = blued('ShotReceiver', '#30343A', 31.0)
    m_wd = Q.wood('ShotStock', '#C9A06C', 0.25, axis='Y')
    m_wd2 = Q.wood('ShotStock2', '#9E7650', 0.25, tile='wood_dark_oily', seed=33.0, axis='Y')
    m_y = Q.cloth_wrap('WrapYellow', '#E8B52A', axis='Y', pitch=0.012, seed=34.0)
    rc = [(-0.180, 0.040), (0.022, 0.040), (0.030, 0.060), (0.030, 0.104), (0.016, 0.116), (-0.170, 0.116),
          (-0.180, 0.108)]
    it.part('Receiver', Q.side(rc, 0.0215, 0.005, 3), m_rc, 'Body', uvw=1.4)
    it.part('Port', K.box((0.004, 0.060, 0.022), 0.002, (-0.0215, -0.090, 0.090)), Q.flat('Bore', '#121212'), 'Body',
            uvw=0.2)
    it.part('TrigPlate', Q.side([(-0.060, 0.042), (0.016, 0.042), (0.012, 0.030), (-0.050, 0.030)], 0.013, 0.003, 2),
            m_rc, 'Body', uvw=0.4)
    guard_trigger(it, -0.050, 0.002, 0.032, 0.030, m=m_rc)
    it.part('Barrel', barrel(0.0165, -0.180, -0.770, 0.100), m_st, 'Body', uvw=1.4)
    it.part('Rib', K.box((0.006, 0.570, 0.005), 0.0015, (0, -0.470, 0.1185)), m_st, 'Details', uvw=0.4)
    bore(it, -0.770, 0.100, 0.011)
    it.part('MagTube', barrel(0.0135, -0.180, -0.690, 0.062, cap1=True), m_st, 'Body', uvw=1.1)
    it.part('MagCap', Q.lathe_at([(0.0145, -0.688), (0.0160, -0.692), (0.0160, -0.712), (0.010, -0.716),
                                  (0.0, -0.717)], axis='Y', seg=24, at=(0, 0, 0.062)), m_rc, 'Body', uvw=0.3)
    it.part('BarrelBand', Q.cyl(0.0115, -0.676, -0.664, axis='Y', seg=24, at=(0, 0, 0.081)), m_rc, 'Details',
            uvw=0.2)
    it.parts[-1].data.transform(Matrix.Diagonal((1.0, 1.0, 2.0, 1.0)) @ K.T(0, 0, -0.0405))
    # цевьё-помпа: рёбра под пальцы, поверх — жёлтая обмотка посередине
    prof = [(0.018, -0.300), (0.028, -0.304)]
    y = -0.312
    for k in range(5):
        prof += [(0.031, y), (0.031, y - 0.008), (0.028, y - 0.012)]
        y -= 0.034
    prof += [(0.026, y), (0.018, y - 0.004)]
    it.part('Pump', Q.lathe_at(prof, axis='Y', seg=32, at=(0, 0, 0.060), cap0=False, cap1=False), m_wd2, 'pump',
            uvw=1.2)
    it.part('PumpWrap', Q.cyl(0.0325, -0.352, -0.420, axis='Y', seg=32, at=(0, 0, 0.060), cap0=False, cap1=False),
            m_y, 'pump', uvw=0.9)
    it.part('ActionBar', K.box((0.004, 0.200, 0.008), 0.0015, (-0.016, -0.240, 0.060)), m_rc, 'pump', uvw=0.2)
    # приклад из двух досок: верхняя светлая (гребень), нижняя темнее; шейка ложится в руку
    up = [(0.020, 0.112), (0.120, 0.104), (0.385, 0.098), (0.390, 0.050), (0.120, 0.064), (0.040, 0.070),
          (0.020, 0.080)]
    lo = [(0.040, 0.070), (0.120, 0.064), (0.390, 0.050), (0.390, -0.012), (0.330, -0.016), (0.140, 0.010),
          (0.070, 0.004), (0.040, -0.040), (0.008, -0.044), (0.012, 0.030), (0.024, 0.060)]
    it.part('StockUp', Q.side(up, 0.019, 0.006, 3), m_wd, 'Body', uvw=1.4)
    it.part('StockLo', Q.side(lo, 0.018, 0.006, 3), m_wd2, 'Body', uvw=1.4)
    it.part('ButtPad', Q.side([(0.388, 0.104), (0.404, 0.102), (0.406, -0.018), (0.388, -0.016)], 0.019, 0.004, 2),
            Q.rubber('ButtRubber', 'Z', 0.010), 'Body', uvw=0.6)
    for y in (0.140, 0.300):
        Q.bolt_pair(it, (0, y, 0.064), 'X', 0.020, r=0.0050, h=0.003, seg=12)
    it.part('Bead', geo.bm_ico(0.0035, 2), Q.brass(), 'Details', uvw=0.2)
    it.parts[-1].data.transform(K.T(0, -0.762, 0.124))
    swivel(it, 0.340, -0.006)
    swivel(it, -0.660, 0.048)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, -0.385, 0.060))
    it.empty('muzzle', (0, -0.772, 0.100), FWD)
    it.empty('eject', (-0.022, -0.090, 0.090))
    it.empty('stow', (-0.03, -0.20, 0.06), STOW_R)
    return it


# ---------- gun_smg_homemade ----------
# Образец — пистолет-пулемёт из труб (как «Стэн»): трубчатая коробка с рукояткой затвора в прорези справа,
# кожух ствола с рядами дырок, магазин торчит ВЛЕВО (+X), проволочный складной приклад, деревянная рукоять,
# на коробке два сервопривода и блок у рукояти, жёлтый и синий провода; мушка и диоптр.
def holes_tex(axis='Y', pitch=0.022, r=0.0045, R=0.0225):
    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        a = K.angle(nt, p, axis)
        u = fm(nt, 'FRACT', fm(nt, 'DIVIDE', y, pitch))
        v = fm(nt, 'FRACT', fm(nt, 'DIVIDE', a, 2 * math.pi / 8))
        du = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', u, 0.5), pitch)
        dv = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', v, 0.5), R * 2 * math.pi / 8)
        d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', du, du), fm(nt, 'MULTIPLY', dv, dv)))
        c = mixc(nt, maprange(nt, d, r * 1.25, r, 0.0, 0.8), c, hx('#D8DCDE'))      # светлый край сверловки
        return mixc(nt, maprange(nt, d, r, r * 0.8, 0.0, 1.0), c, hx('#101112'))
    return f


def build_smg(off):
    it = IT.Item('gun_smg_homemade', off)
    it.node('Body')
    it.node('mag', (0.030, -0.040, 0.075))
    it.node('Details')
    RZ = 0.075
    m_sh = Q.steel('SmgShroud', '#B0B4B6', extra=holes_tex())
    m_rc = blued('SmgReceiver', '#363A40', 41.0)
    m_mag = blued('SmgMag', '#2A2D32', 42.0)
    m_y = Q.plastic('WireYellow', '#E8B52A', seed=42.0, gloss=0.3)
    m_b = Q.plastic('WireBlue', '#2F6FD0', seed=43.0, gloss=0.3)
    it.part('Receiver', barrel(0.025, 0.125, -0.100, RZ, cap0=True), m_rc, 'Body', uvw=1.3)
    it.part('EndCap', Q.lathe_at([(0.0255, 0.120), (0.0285, 0.124), (0.0285, 0.140), (0.020, 0.146), (0.0, 0.147)],
                                 axis='Y', seg=32, at=(0, 0, RZ)), m_rc, 'Body', uvw=0.4)
    it.part('Shroud', barrel(0.0225, -0.100, -0.440, RZ, cap0=False, cap1=True), m_sh, 'Body', uvw=1.4)
    it.part('ShroudRing', Q.cyl(0.0255, -0.096, -0.112, axis='Y', seg=32, at=(0, 0, RZ)), m_rc, 'Body', uvw=0.3)
    it.part('Muzzle', barrel(0.0100, -0.440, -0.500, RZ), m_rc, 'Body', uvw=0.3)
    bore(it, -0.500, RZ, 0.0065)
    front_sight(it, -0.430, RZ + 0.022, 0.016)
    it.part('Diopter', Q.side([(0.090, RZ + 0.020), (0.110, RZ + 0.020), (0.106, RZ + 0.046), (0.094, RZ + 0.046)],
                              0.006, 0.002, 2, holes=[Q.circle(0.100, RZ + 0.038, 0.0035, 8)]), m_rc, 'Details',
            uvw=0.2)
    # рукоятка затвора в прорези справа (−X)
    it.part('Slot', K.box((0.004, 0.090, 0.008), 0.002, (-0.0245, 0.040, RZ + 0.004)), Q.flat('Bore', '#121212'),
            'Body', uvw=0.1)
    it.part('Bolt', K.tube([(-0.020, 0.010, RZ + 0.004), (-0.048, 0.010, RZ + 0.004)], 0.0045, seg=12), m_rc,
            'Details', uvw=0.2)
    it.part('BoltKnob', geo.bm_ico(0.008, 2), m_rc, 'Details', uvw=0.2)
    it.parts[-1].data.transform(K.T(-0.050, 0.010, RZ + 0.004))
    gp = [(-0.006, 0.056), (0.030, 0.056), (0.042, 0.020), (0.040, -0.050), (0.030, -0.062), (0.002, -0.062),
          (-0.006, -0.040), (-0.016, 0.020)]
    it.part('Grip', Q.side(gp, 0.016, 0.005, 3), Q.wood('SmgGrip', '#C29C6C', 0.2, axis='Z'), 'Body', uvw=1.2)
    it.part('GripMount', K.box((0.022, 0.060, 0.016), 0.003, (0, 0.012, RZ - 0.026)), m_rc, 'Body', uvw=0.4)
    guard_trigger(it, -0.050, -0.006, RZ - 0.034, 0.030)
    # магазин влево: коробчатый, слегка изогнутый (в плане XY)
    pts = [(0.024, -0.058), (0.024, -0.022)]
    for i in range(1, 6):
        k = i / 5
        pts.append((0.024 + 0.165 * k, -0.022 - 0.022 * k * k))
    for i in range(5, 0, -1):
        k = i / 5
        pts.append((0.024 + 0.165 * k, -0.058 - 0.022 * k * k - 0.004 * k))
    mg = Q.side([(b, a) for a, b in pts], 0.011, 0.003, 2)           # side строит в YZ: переложим в XY
    for v in mg.verts:
        v.co = Vector((v.co.z, v.co.y, v.co.x)) + Vector((0, 0, RZ))
    bmesh.ops.recalc_face_normals(mg, faces=mg.faces[:])
    mg2 = mg
    it.part('Mag', mg2, m_mag, 'mag', uvw=1.0)
    it.part('MagWell', Q.lathe_at([(0.016, 0.024), (0.016, 0.050)], axis='X', seg=24, at=(0, -0.040, RZ)), m_rc,
            'Body', uvw=0.4)
    it.parts[-1].data.transform(Matrix.Diagonal((1.0, 1.4, 1.0, 1.0)) @ K.T(0, 0.0114, 0))
    # проволочный складной приклад
    st = [(0.016, 0.128, RZ + 0.010), (0.016, 0.300, RZ - 0.010), (0.014, 0.445, RZ - 0.020), (0.014, 0.445, RZ - 0.110),
          (-0.014, 0.445, RZ - 0.110), (-0.014, 0.445, RZ - 0.020), (-0.016, 0.300, RZ - 0.010),
          (-0.016, 0.128, RZ + 0.010)]
    it.part('WireStock', K.tube(st, 0.0050, seg=12, up=(0, 0, 1)), m_rc, 'Body', uvw=0.7)
    it.part('Brace', K.tube([(0, 0.128, RZ - 0.030), (0, 0.300, RZ - 0.040), (0, 0.440, RZ - 0.100)], 0.0045, seg=12,
                            up=(1, 0, 0)), m_rc, 'Body', uvw=0.4)
    it.part('ButtTape', Q.cyl(0.0085, -0.018, 0.018, axis='X', seg=24, at=(0, 0.445, RZ - 0.066)), Q.cloth_wrap(
        'WrapTape', '#2F67C8', axis='X', pitch=0.008, seed=45.0), 'Body', uvw=0.3)
    it.parts[-1].data.transform(Matrix.Diagonal((1.0, 1.0, 5.0, 1.0)) @ K.T(0, 0, -0.8 * (RZ - 0.066)))
    # два сервопривода, блок у рукояти, провода
    for k, y in enumerate((-0.060, 0.040)):
        it.part('Servo', K.box((0.030, 0.050, 0.026), 0.004, (0, y, RZ + 0.036)),
                Q.plastic('ServoBlack', '#2A2C30', seed=44.0), 'Body', uvw=0.7)
        it.part('ServoEars', K.box((0.030, 0.068, 0.004), 0.0015, (0, y, RZ + 0.030)),
                Q.plastic('ServoBlack', '#2A2C30'), 'Body', uvw=0.3)
        it.part('ServoHorn', Q.cyl(0.008, RZ + 0.049, RZ + 0.055, seg=24, at=(0, y - 0.012, 0)),
                Q.plastic('ServoWhite', '#E4E2DA', seed=45.0), 'Details', uvw=0.2)
        for sy in (-1, 1):
            Q.hexbolt(it, (0, y + sy * 0.030, RZ + 0.033), 'Z', r=0.0028, h=0.003, seg=12)
    it.part('Block', K.box((0.034, 0.040, 0.040), 0.005, (0, 0.066, 0.020)), Q.plastic('ServoBlack', '#2A2C30'),
            'Body', uvw=0.5)
    for k, (m, sx) in enumerate(((m_y, -1), (m_b, 1))):
        for y in (-0.060, 0.040):
            pts = [(sx * 0.010, y + 0.026, RZ + 0.032), (sx * 0.022, y + 0.040, RZ + 0.020),
                   (sx * 0.022, 0.078, 0.050), (sx * 0.010, 0.074, 0.040)]
            it.part('Wire', K.tube(pts, 0.0032, seg=8, up=(0, 0, 1)), m, 'Details', uvw=0.3)
    swivel(it, 0.130, RZ - 0.026)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, -0.250, RZ - 0.010))
    it.empty('muzzle', (0, -0.502, RZ), FWD)
    it.empty('eject', (-0.026, -0.020, RZ + 0.004))
    it.empty('stow', (-0.03, -0.10, 0.06), STOW_R)
    return it


# ======================================================================================================
# ---------- gun_army_rifle ----------
# Образец — армейская марксманская винтовка: длинная, тёмная легированная сталь; ствольная коробка с окном и
# рукояткой затвора, цевьё с прорезями, полимерная рукоять, изогнутый магазин на 10, скелетный приклад, дульный
# тормоз с побежалостью, прицел — объектив дрона в обломке белого корпуса Опекуна, сошки сложены под цевьём.
def opekun_shell(cy, cz, sz=0.050):
    bm = geo.bm_ico(sz, 3, 0.78)
    for v in bm.verts:
        if v.co.y < -sz * 0.35:
            v.co.y = -sz * 0.35 + (v.co.y + sz * 0.35) * 0.12
        if v.co.z < -sz * 0.30:
            v.co.z = -sz * 0.30
        v.co.x *= 0.86 + 0.10 * math.sin(v.co.y * 80)
    IT.xf(bm, K.T(0, cy, cz))
    return bm


def slots_side(nt, p, n, c, y0, y1, pitch=0.030, zc=0.0, h=0.008):
    x, y, z = sepxyz(nt, p)
    u = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', y, pitch)), 0.5))
    m = fm(nt, 'MULTIPLY', maprange(nt, u, 0.30, 0.24, 0.0, 1.0), K.band(nt, z, zc - h, zc + h, 0.001))
    m = fm(nt, 'MULTIPLY', m, K.band(nt, y, y1, y0, 0.002))
    return mixc(nt, m, c, hx('#0E0F11'))


def build_army_rifle(off):
    it = IT.Item('gun_army_rifle', off)
    it.node('Body')
    it.node('mag', (0, -0.090, 0.040))
    it.node('bipod', (0, -0.500, 0.062))
    it.node('Details')
    BZ = 0.088
    m_al = Q.alloy('ArmyAlloy', base='#3B3F45', seed=51.0)
    m_hg = Q.alloy('ArmyGuard', base='#3B3F45', seed=54.0,
                   extra=lambda nt, p, n, c: slots_side(nt, p, n, c, -0.22, -0.50, 0.032, BZ, 0.007))
    m_br = Q.alloy('ArmyBrake', Q.temper('-Y', 0.895, 0.835, bright=False), seed=52.0)
    m_wh = Q.plastic('OpekunWhite', '#E6E4DC', seed=53.0, extra=Q.spots('#B6B2A6', 0.5, 9.0, 53.0, 0.62))
    m_gr = polymer('ArmyGrip', '#2C2F33')
    rc = [(-0.220, 0.058), (0.040, 0.058), (0.052, 0.070), (0.052, 0.110), (0.030, 0.118), (-0.210, 0.118),
          (-0.220, 0.110)]
    it.part('Receiver', Q.side(rc, 0.020, 0.005, 3), m_al, 'Body', uvw=1.5)
    it.part('Port', K.box((0.004, 0.070, 0.018), 0.002, (-0.020, -0.070, 0.096)), Q.flat('Bore', '#121212'), 'Body',
            uvw=0.2)
    it.part('BoltHandle', K.tube([(-0.020, -0.040, 0.098), (-0.046, -0.036, 0.094)], 0.0042, seg=12), m_al, 'Details',
            uvw=0.2)
    it.part('BoltKnob', geo.bm_ico(0.0075, 2), m_gr, 'Details', uvw=0.2)
    it.parts[-1].data.transform(K.T(-0.048, -0.036, 0.094))
    hg = [(-0.220, 0.062), (-0.520, 0.068), (-0.530, 0.078), (-0.530, 0.104), (-0.520, 0.112), (-0.220, 0.116)]
    it.part('Handguard', Q.side(hg, 0.024, 0.006, 3), m_hg, 'Body', uvw=1.4)
    it.part('Barrel', barrel(0.0115, -0.530, -0.835, BZ), m_al, 'Body', uvw=1.0)
    brk = [(0.0120, -0.835), (0.0175, -0.838), (0.0175, -0.852), (0.0150, -0.854), (0.0150, -0.862),
           (0.0175, -0.864), (0.0175, -0.878), (0.0150, -0.880), (0.0150, -0.888), (0.0170, -0.890),
           (0.0170, -0.895), (0.0100, -0.896)]
    it.part('Brake', Q.lathe_at(brk, axis='Y', seg=32, at=(0, 0, BZ), cap1=False), m_br, 'Body', uvw=0.6)
    bore(it, -0.896, BZ, 0.0075)
    front_sight(it, -0.820, BZ + 0.012, 0.018)
    it.part('Stock', skeleton_stock(0.052, 0.420, 0.104, -0.030, 0.012), m_al, 'Body', uvw=1.4)
    it.part('ButtPad', Q.side([(0.418, 0.122), (0.434, 0.120), (0.436, -0.030), (0.418, -0.028)], 0.016, 0.004, 2),
            Q.rubber('ButtRubber', 'Z', 0.010), 'Body', uvw=0.5)
    it.part('Cheek', Q.side([(0.160, 0.112), (0.340, 0.120), (0.340, 0.140), (0.170, 0.132)], 0.014, 0.004, 2), m_gr,
            'Body', uvw=0.5)
    gp = [(-0.010, 0.060), (0.030, 0.060), (0.050, 0.010), (0.046, -0.050), (0.030, -0.058), (0.006, -0.054),
          (0.004, -0.010), (-0.014, 0.040)]
    it.part('Grip', Q.side(gp, 0.016, 0.005, 3), m_gr, 'Body', uvw=1.1)
    guard_trigger(it, -0.050, -0.006, 0.058, 0.030, m=m_al)
    it.part('Mag', mag_curved(-0.120, 0.060, -0.060, -0.040, 0.0, 0.020, 0.0135), m_gr, 'mag', uvw=1.0)
    # прицел: объектив дрона в обломке белого корпуса на планке
    it.part('Rail', K.box((0.022, 0.200, 0.010), 0.003, (0, -0.090, 0.123)), m_al, 'Body', uvw=0.6)
    it.part('Mount', K.box((0.026, 0.020, 0.024), 0.004, (0, -0.090, 0.136)), m_al, 'Body', uvw=0.2)
    it.part('Shell', opekun_shell(-0.090, 0.164), m_wh, 'Body', uvw=1.3)
    it.part('Objective', Q.lathe_at([(0.026, -0.124), (0.027, -0.150), (0.024, -0.154), (0.020, -0.152)], axis='Y',
                                    seg=32, at=(0, 0, 0.164), cap0=False, cap1=False), m_gr, 'Body', uvw=0.5)
    it.part('Lens', K.disc(0.020, -0.151, 32, up=False, axis='Y', cx=0.164, cy=0.0), lens(), 'Body', uvw=0.4,
            smooth=False)
    it.part('Eyepiece', Q.lathe_at([(0.014, -0.040), (0.016, -0.020), (0.0, -0.018)], axis='Y', seg=24,
                                   at=(0, 0, 0.164)), m_gr, 'Body', uvw=0.2)
    # сошки, сложенные под цевьём
    for sx in (-1, 1):
        it.part('BipodLeg', K.tube([(sx * 0.012, -0.500, 0.060), (sx * 0.014, -0.300, 0.056)], 0.0055, seg=12,
                                   up=(0, 0, 1)), m_gr, 'bipod', uvw=0.5)
        it.part('BipodFoot', K.box((0.010, 0.018, 0.010), 0.003, (sx * 0.014, -0.296, 0.054)), m_al, 'bipod', uvw=0.1)
    it.part('BipodHub', K.box((0.044, 0.022, 0.018), 0.004, (0, -0.500, 0.062)), m_al, 'bipod', uvw=0.3)
    swivel(it, 0.330, -0.024)
    swivel(it, -0.460, 0.060)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, -0.330, 0.076))
    it.empty('muzzle', (0, -0.898, BZ), FWD)
    it.empty('eject', (-0.021, -0.070, 0.096))
    it.empty('stow', (-0.03, -0.20, 0.06), STOW_R)
    return it


# ---------- gun_discharger ----------
# Образец — карабин-разрядник: толстый короткий ствол, три белых рёбристых изолятора с ЛЭП сверху, две банки
# конденсаторов по бокам, медная обмотка, вилка электродов на конце, кассета ячеек снизу; полимерная рукоять со
# скобой, скелетный приклад.
def electrode_mask(nt, p):
    return maprange(nt, sepxyz(nt, p)[1], -0.615, -0.630, 0.0, 1.0)


def build_discharger(off):
    it = IT.Item('gun_discharger', off)
    it.node('Body')
    it.node('cell', (0, -0.060, 0.034))
    it.node('Details')
    BZ = 0.086
    m_al = Q.alloy('DischAlloy', base='#3C4046', seed=61.0)
    m_por = Q.plastic('Porcelain', '#EFEEE8', seed=62.0, gloss=0.7, extra=Q.spots('#C4C0B4', 0.5, 12.0, 62.0, 0.64))
    m_cu = Q.copper('DischCopper')
    m_cuw = Q.metal('CoilCopper', '#C4733A', sat=0.0, gloss=0.55, seed=63.0, width=0.06, axis='Y',
                    extra=Q.turns('Y', 0.005, '#5A2E14', 0.5))
    m_arc = Q.glow('DischargeArc', off='#B5703C', on='#B8E4FA', k=0.55, mask=electrode_mask)
    m_gr = polymer('DischGrip', '#2C2F33')
    rc = [(-0.150, 0.052), (0.040, 0.052), (0.050, 0.064), (0.050, 0.104), (0.030, 0.112), (-0.140, 0.112),
          (-0.150, 0.104)]
    it.part('Receiver', Q.side(rc, 0.023, 0.005, 3), m_al, 'Body', uvw=1.4)
    it.part('Barrel', barrel(0.024, -0.150, -0.560, BZ, cap1=True), m_al, 'Body', uvw=1.3)
    it.part('Coil', Q.cyl(0.0275, -0.500, -0.556, axis='Y', seg=32, at=(0, 0, BZ), cap0=False, cap1=False), m_cuw,
            'Body', uvw=0.7)
    for y in (-0.205, -0.315, -0.425):
        prof = [(0.010, BZ + 0.020)]
        z = BZ + 0.024
        for k in range(3):
            prof += [(0.026, z + 0.004), (0.026, z + 0.010), (0.013, z + 0.016)]
            z += 0.018
        prof += [(0.010, z + 0.004), (0.0, z + 0.006)]
        it.part('Insulator', Q.lathe_at(prof, seg=32, at=(0, y, 0), cap0=True), m_por, 'Body', uvw=1.0)
        it.part('InsBase', Q.cyl(0.014, BZ + 0.016, BZ + 0.026, seg=24, at=(0, y, 0)), m_al, 'Details', uvw=0.2)
    for sx in (-1, 1):
        it.part('Capacitor', Q.lathe_at([(0.0, -0.200), (0.018, -0.202), (0.019, -0.210), (0.019, -0.310),
                                         (0.017, -0.316), (0.0, -0.318)], axis='Y', seg=32,
                                        at=(sx * 0.042, 0, BZ - 0.006)), m_cu, 'Body', uvw=0.9)
        for y in (-0.225, -0.290):
            it.part('CapBand', Q.cyl(0.0205, y - 0.005, y + 0.005, axis='Y', seg=32, at=(sx * 0.042, 0, BZ - 0.006),
                                     cap0=False, cap1=False), Q.dark_steel(), 'Details', uvw=0.2)
    for sx in (-1, 1):
        it.part('Electrode', K.tube([(sx * 0.010, -0.555, BZ), (sx * 0.022, -0.590, BZ), (sx * 0.020, -0.630, BZ)],
                                    [0.0060, 0.0055, 0.0045], seg=16, up=(0, 0, 1)), m_arc, 'Body', uvw=0.5)
    it.part('Stock', skeleton_stock(0.045, 0.360, 0.100, -0.020, 0.012, holes=1), m_al, 'Body', uvw=1.3)
    it.part('ButtPad', Q.side([(0.358, 0.118), (0.374, 0.116), (0.376, -0.020), (0.358, -0.018)], 0.015, 0.004, 2),
            Q.rubber('ButtRubber', 'Z', 0.010), 'Body', uvw=0.5)
    gp = [(-0.010, 0.054), (0.030, 0.054), (0.050, 0.010), (0.046, -0.050), (0.030, -0.058), (0.006, -0.054),
          (0.004, -0.010), (-0.014, 0.040)]
    it.part('Grip', Q.side(gp, 0.016, 0.005, 3), m_gr, 'Body', uvw=1.1)
    guard_trigger(it, -0.050, -0.006, 0.052, 0.030, m=m_al)
    it.part('CellBox', Q.side([(-0.110, 0.054), (-0.012, 0.054), (-0.016, 0.014), (-0.104, 0.014)], 0.020, 0.004, 2),
            m_gr, 'cell', uvw=0.6)
    for k in range(3):
        it.part('CellCap', Q.cyl(0.0085, 0.008, 0.016, seg=24, at=(0, -0.090 + 0.028 * k, 0)), m_por, 'cell',
                uvw=0.2)
    swivel(it, 0.300, -0.010)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, -0.300, BZ - 0.030))
    it.empty('muzzle', (0, -0.630, BZ), FWD)
    it.empty('fx_arc', (0, -0.632, BZ), FWD)
    it.empty('stow', (-0.03, -0.15, 0.06), STOW_R)
    return it


# ---------- gun_assault_rifle ----------
# Образец — буллпап: магазин ПОЗАДИ рукояти, корпус-ложа единой формы со скобой во всю рукоять, кожух ствола с
# прорезями, передняя рукоять, сверху — сенсорный блок андроида с линзой и короткой антенной.
def slots_tex(pitch=0.024):
    def f(nt, p, n, c):
        y = sepxyz(nt, p)[1]
        a = fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'MULTIPLY', K.angle(nt, p, 'Y'), 2.0)))
        u = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', y, pitch)), 0.5))
        m = fm(nt, 'MULTIPLY', maprange(nt, u, 0.36, 0.30, 0.0, 1.0), maprange(nt, a, 0.5, 0.6, 0.0, 1.0))
        return mixc(nt, m, c, hx('#121316'))
    return f


def build_assault_rifle(off):
    it = IT.Item('gun_assault_rifle', off)
    it.node('Body')
    it.node('mag', (0, 0.140, 0.040))
    it.node('Details')
    m_ti = Q.titanium('AssaultTi', seed=71.0)
    m_gr = polymer('AssaultGraphite', '#2D3035')
    m_sh = Q.titanium('AssaultShroud', extra=slots_tex(), seed=72.0)
    m_eye = Q.glow('SensorEye', off='#203440', on='#9ED8F2', k=0.55, hi='#5A8AA0')
    # корпус: от затыльника (+Y) до кожуха; снизу — рукоять со скобой во всю длину (окно в силуэте)
    body = [(0.400, 0.132), (0.400, 0.020), (0.380, 0.000), (0.200, 0.010), (0.200, 0.040), (0.050, 0.040),
            (0.040, -0.050), (0.010, -0.060), (-0.012, -0.050), (-0.030, 0.000), (-0.060, 0.040), (-0.170, 0.060),
            (-0.180, 0.132)]
    hole = [(-0.048, 0.040), (-0.020, 0.034), (-0.008, 0.002), (-0.020, -0.004), (-0.040, 0.020)]
    it.part('Body', Q.side(body, 0.024, 0.010, 10, holes=[hole]), m_ti, 'Body', uvw=1.6)
    it.part('Cheek', Q.side([(0.230, 0.134), (0.392, 0.134), (0.392, 0.150), (0.240, 0.148)], 0.020, 0.004, 2), m_gr,
            'Body', uvw=0.6)
    it.part('ButtPad', Q.side([(0.398, 0.136), (0.414, 0.134), (0.414, 0.004), (0.398, 0.006)], 0.022, 0.004, 2),
            Q.rubber('ButtRubber', 'Z', 0.010), 'Body', uvw=0.5)
    gp = [(-0.010, 0.038), (0.034, 0.038), (0.030, -0.046), (0.012, -0.054), (-0.004, -0.044)]
    for sx in (-1, 1):
        it.part('GripPanel', Q.side(gp, 0.003, 0.002, 2), m_gr, 'Body', uvw=0.6)
        it.parts[-1].data.transform(K.T(sx * 0.0255, 0, 0))
    it.part('Shroud', Q.cyl(0.021, -0.170, -0.470, axis='Y', seg=32, at=(0, 0, 0.098)), m_sh, 'Body', uvw=1.2)
    brk = [(0.010, -0.470), (0.0135, -0.474), (0.0135, -0.530), (0.011, -0.536), (0.0075, -0.537)]
    it.part('Muzzle', Q.lathe_at(brk, axis='Y', seg=32, at=(0, 0, 0.098), cap1=False), m_gr, 'Body', uvw=0.4)
    bore(it, -0.537, 0.098, 0.0075)
    it.part('Foregrip', Q.side([(-0.300, 0.080), (-0.270, 0.080), (-0.276, 0.010), (-0.296, 0.006)], 0.013, 0.004, 3),
            m_gr, 'Body', uvw=0.6)
    it.part('Mag', mag_curved(0.110, 0.012, 0.168, -0.090, 0.0, 0.018, 0.0135), m_gr, 'mag', uvw=1.0)
    it.part('Trigger', K.tube([(0, -0.030, 0.030), (0, -0.034, 0.018), (0, -0.030, 0.010)], 0.0040, 0.0022, seg=8,
                              up=(1, 0, 0)), m_gr, 'Details', uvw=0.2)
    it.part('Charger', K.box((0.020, 0.030, 0.010), 0.003, (-0.026, -0.100, 0.120)), m_gr, 'Details', uvw=0.2)
    # сенсорный блок андроида: коробка с линзой и антенной, на планке
    it.part('Rail', K.box((0.022, 0.240, 0.008), 0.002, (0, 0.000, 0.136)), m_ti, 'Body', uvw=0.6)
    for k in range(12):                     # зубцы планки
        it.part('RailTooth', K.box((0.024, 0.008, 0.004), 0.001, (0, -0.110 + 0.020 * k, 0.141)), m_ti, 'Details',
                uvw=0.1)
    it.part('Sensor', K.box((0.042, 0.090, 0.040), 0.012, (0, -0.040, 0.160)),
            Q.plastic('AndroidWhite', '#DAD8D0', seed=73.0), 'Body', uvw=1.0)
    it.part('EyeRim', Q.cyl(0.0175, -0.088, -0.083, axis='Y', seg=32, at=(0, 0, 0.162)), m_gr, 'Body', uvw=0.2)
    it.part('Eye', K.disc(0.0145, -0.0885, 32, up=False, axis='Y', cx=0.162, cy=0.0), m_eye, 'Body', uvw=0.4,
            smooth=False)
    it.part('Antenna', K.tube([(0.012, 0.000, 0.178), (0.014, 0.010, 0.240)], 0.0025, seg=8), m_gr, 'Details',
            uvw=0.2)
    swivel(it, 0.360, 0.004)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, -0.286, 0.040))
    it.empty('muzzle', (0, -0.539, 0.098), FWD)
    it.empty('eject', (-0.025, 0.070, 0.100))
    it.empty('stow', (-0.03, -0.05, 0.06), STOW_R)
    return it


# ---------- gun_ti_sniper ----------
# Образец — крупнокалиберная снайперская винтовка с продольно-скользящим затвором: круглая ствольная коробка,
# рукоять затвора справа, толстый ствол, огромный многокамерный дульный тормоз (окна насквозь), скелетный приклад
# с моноподом и щекой, большой прицел с маховичками на кольцах, цевьё с отверстиями, сошки.
def build_ti_sniper(off):
    it = IT.Item('gun_ti_sniper', off)
    it.node('Body')
    it.node('bolt', (-0.022, 0.010, 0.092))
    it.node('Details')
    BZ = 0.090
    m_ti = Q.titanium('SniperTi', seed=81.0)
    m_gr = polymer('SniperGraphite', '#2D3035')
    m_bl = blued('SniperBarrel', '#2C3036', 82.0)
    it.part('Receiver', Q.lathe_at([(0.0, 0.050), (0.020, 0.048), (0.022, 0.040), (0.022, -0.230), (0.020, -0.240)],
                                   axis='Y', seg=32, at=(0, 0, BZ), cap1=False), m_ti, 'Body', uvw=1.4)
    it.part('Chassis', Q.side([(-0.260, 0.050), (0.050, 0.050), (0.060, 0.070), (0.050, 0.086), (-0.250, 0.086),
                               (-0.260, 0.076)], 0.024, 0.005, 3), m_gr, 'Body', uvw=1.3)
    it.part('Port', K.box((0.004, 0.060, 0.016), 0.002, (-0.0215, -0.040, 0.096)), Q.flat('Bore', '#121212'), 'Body',
            uvw=0.2)
    hg = [(-0.250, 0.060), (-0.600, 0.064), (-0.610, 0.074), (-0.610, 0.112), (-0.600, 0.118), (-0.250, 0.118)]
    hgh = [[(-0.300 - 0.060 * k, 0.078), (-0.270 - 0.060 * k, 0.078), (-0.270 - 0.060 * k, 0.102),
            (-0.300 - 0.060 * k, 0.102)] for k in range(5)]
    it.part('Handguard', Q.side(hg, 0.026, 0.005, 3, holes=hgh), m_ti, 'Body', uvw=1.4)
    it.part('Barrel', barrel(0.0150, -0.250, -0.975, BZ), m_bl, 'Body', uvw=1.2)
    # тормоз: коробка с тремя парами окон насквозь (по X), центр — ствол
    bp = [(-0.975, BZ - 0.022), (-1.075, BZ - 0.022), (-1.075, BZ + 0.022), (-0.975, BZ + 0.022)]
    bh = [[(-0.985 - 0.030 * k, BZ - 0.014), (-1.003 - 0.030 * k, BZ - 0.014), (-1.003 - 0.030 * k, BZ + 0.014),
           (-0.985 - 0.030 * k, BZ + 0.014)] for k in range(3)]
    it.part('Brake', Q.side(bp, 0.030, 0.004, 2, holes=bh), m_ti, 'Body', uvw=0.8)
    it.part('BrakeCore', barrel(0.0150, -0.975, -1.074, BZ, cap0=False), m_bl, 'Body', uvw=0.3)
    bore(it, -1.0755, BZ, 0.009)
    it.part('Stock', skeleton_stock(0.052, 0.460, 0.108, -0.040, 0.013), m_ti, 'Body', uvw=1.4)
    it.part('Cheek', Q.side([(0.180, 0.112), (0.380, 0.124), (0.380, 0.148), (0.190, 0.138)], 0.016, 0.004, 3), m_gr,
            'Body', uvw=0.5)
    it.part('ButtPad', Q.side([(0.458, 0.128), (0.474, 0.126), (0.476, -0.040), (0.458, -0.038)], 0.017, 0.004, 2),
            Q.rubber('ButtRubber', 'Z', 0.010), 'Body', uvw=0.5)
    it.part('Monopod', K.tube([(0, 0.390, -0.030), (0, 0.392, -0.112)], 0.0075, seg=16), m_gr, 'Body', uvw=0.3)
    it.part('MonoFoot', Q.cyl(0.014, -0.120, -0.112, seg=24, at=(0, 0.392, 0)), m_gr, 'Body', uvw=0.2)
    gp = [(-0.010, 0.052), (0.030, 0.052), (0.050, 0.010), (0.046, -0.050), (0.030, -0.058), (0.006, -0.054),
          (0.004, -0.010), (-0.014, 0.040)]
    it.part('Grip', Q.side(gp, 0.016, 0.005, 3), m_gr, 'Body', uvw=1.1)
    guard_trigger(it, -0.050, -0.006, 0.052, 0.030, m=m_ti)
    it.part('Mag', Q.side([(-0.140, 0.052), (-0.080, 0.052), (-0.082, 0.008), (-0.138, 0.008)], 0.013, 0.003, 2),
            m_gr, 'Body', uvw=0.5)
    # большой прицел на кольцах, маховички
    SZ = 0.172
    it.part('Scope', Q.lathe_at([(0.0, 0.092), (0.026, 0.090), (0.030, 0.070), (0.021, 0.040), (0.021, -0.190),
                                 (0.034, -0.240), (0.035, -0.300), (0.032, -0.304)], axis='Y', seg=32, at=(0, 0, SZ),
                                cap1=False), m_gr, 'Body', uvw=1.3)
    it.part('Lens', K.disc(0.031, -0.302, 32, up=False, axis='Y', cx=SZ, cy=0.0), lens(), 'Body', uvw=0.4,
            smooth=False)
    for y in (-0.150, -0.010):
        it.part('Ring', Q.cyl(0.0245, y - 0.010, y + 0.010, axis='Y', seg=32, at=(0, 0, SZ), cap0=False, cap1=False),
                m_ti, 'Body', uvw=0.2)
        it.part('RingBase', K.box((0.024, 0.020, 0.040), 0.004, (0, y, 0.135)), m_ti, 'Body', uvw=0.2)
    it.part('Turret', Q.cyl(0.011, SZ + 0.018, SZ + 0.040, seg=24, at=(0, -0.080, 0)), m_ti, 'Details', uvw=0.2)
    it.part('TurretSide', Q.cyl(0.011, 0.018, 0.040, axis='X', seg=24, at=(0, -0.080, SZ)), m_ti, 'Details', uvw=0.2)
    it.part('BoltHandle', K.tube([(-0.022, 0.010, 0.092), (-0.050, 0.022, 0.080)], 0.0045, seg=12), m_ti, 'bolt',
            uvw=0.2)
    it.part('BoltKnob', geo.bm_ico(0.0095, 2), m_gr, 'bolt', uvw=0.2)
    it.parts[-1].data.transform(K.T(-0.053, 0.023, 0.078))
    for sx in (-1, 1):
        it.part('BipodLeg', K.tube([(sx * 0.014, -0.580, 0.060), (sx * 0.016, -0.380, 0.056)], 0.0060, seg=12,
                                   up=(0, 0, 1)), m_gr, 'Body', uvw=0.5)
    swivel(it, 0.330, -0.034)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, -0.400, BZ - 0.030))
    it.empty('muzzle', (0, -1.078, BZ), FWD)
    it.empty('eject', (-0.023, -0.040, 0.096))
    it.empty('stow', (-0.03, -0.30, 0.06), STOW_R)
    return it


# ---------- gun_railgun ----------
# Образец — рельсовая винтовка: два открытых параллельных рельса со щелью насквозь (рельсы — профили с окнами
# облегчения), восемь неодимовых колец на них, золотые контакты, сзади бронированный блок военного процессора с
# рёбрами; полимерная рукоять со скобой, скелетный приклад, кассета ячеек, силовые кабели.
RG_Y = [-0.200 - 0.095 * k for k in range(8)]      # кольца: от казны к дулу (ring_1 — первое к казне)


def build_railgun(off):
    it = IT.Item('gun_railgun', off)
    it.node('Body')
    it.node('cell', (0, 0.040, 0.030))
    for k, y in enumerate(RG_Y):
        it.node('ring_%d' % (k + 1), (0, y, 0.092))
    it.node('Details')
    RZ = 0.092
    m_ti = Q.titanium('RailTi', seed=91.0)
    m_ol = Q.paint('Olive', '#5E6B3C', seed=92.0)
    m_gr = polymer('RailGraphite', '#2D3035')
    m_au = Q.gold()
    m_ring = Q.glow('RailRing', off='#C6CAD0', on='#CFEAFA', k=0.55, gloss=0.9)
    rail = [(-0.080, RZ - 0.018), (-0.960, RZ - 0.016), (-0.968, RZ - 0.008), (-0.968, RZ + 0.010),
            (-0.960, RZ + 0.018), (-0.080, RZ + 0.018)]
    rh = [[(-0.150 - 0.095 * k - 0.030, RZ - 0.008), (-0.150 - 0.095 * k + 0.000, RZ - 0.008),
           (-0.150 - 0.095 * k + 0.000, RZ + 0.008), (-0.150 - 0.095 * k - 0.030, RZ + 0.008)] for k in range(8)]
    for sx in (-1, 1):
        r = Q.side(rail, 0.007, 0.002, 1, holes=rh)
        IT.xf(r, K.T(sx * 0.021, 0, 0))
        it.part('Rail', r, m_ti, 'Body', uvw=1.5)
        for y in (-0.120, -0.940):
            it.part('Contact', K.box((0.006, 0.030, 0.022), 0.002, (sx * 0.031, y, RZ)), m_au, 'Details', uvw=0.2)
    for y in (-0.110, -0.955):
        it.part('Yoke', K.box((0.064, 0.024, 0.016), 0.004, (0, y, RZ - 0.026)), m_gr, 'Body', uvw=0.3)
    for k, y in enumerate(RG_Y):
        it.part('Ring', K.ring(0.040, 0.0085, 32, 6, (0, y, RZ), Matrix.Rotation(rad(90), 4, 'X')), m_ring,
                'ring_%d' % (k + 1), uvw=0.6)
    # блок военного процессора с рёбрами, разъём, силовые кабели к рельсам
    it.part('Proc', K.box((0.070, 0.180, 0.090), 0.010, (0, 0.000, 0.090)), m_ol, 'Body', uvw=1.3)
    for k in range(4):
        it.part('Fin', K.box((0.080, 0.007, 0.040), 0.002, (0, -0.060 + 0.040 * k, 0.142)), m_gr, 'Body', uvw=0.3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            Q.hexbolt(it, (sx * 0.036, sy * 0.075, 0.110), 'X', r=0.0050, h=0.004, seg=12)
        it.part('Cable', K.tube([(sx * 0.030, -0.090, 0.070), (sx * 0.034, -0.110, 0.066), (sx * 0.030, -0.120, 0.078)],
                                0.0055, seg=12), m_gr, 'Details', uvw=0.2)
    it.part('Stock', skeleton_stock(0.090, 0.540, 0.112, -0.020, 0.013, holes=2), m_ti, 'Body', uvw=1.3)
    it.part('ButtPad', Q.side([(0.538, 0.130), (0.554, 0.128), (0.556, -0.020), (0.538, -0.018)], 0.016, 0.004, 2),
            Q.rubber('ButtRubber', 'Z', 0.010), 'Body', uvw=0.5)
    gp = [(-0.010, 0.046), (0.030, 0.046), (0.050, 0.004), (0.046, -0.056), (0.030, -0.064), (0.006, -0.060),
          (0.004, -0.016), (-0.014, 0.034)]
    it.part('Grip', Q.side(gp, 0.016, 0.005, 3), m_gr, 'Body', uvw=1.1)
    guard_trigger(it, -0.050, -0.006, 0.046, 0.030, m=m_ti)
    it.part('CellBox', Q.side([(0.010, 0.046), (0.090, 0.046), (0.086, 0.012), (0.014, 0.012)], 0.021, 0.004, 2),
            m_gr, 'cell', uvw=0.5)
    it.part('Foregrip', Q.side([(-0.420, RZ - 0.030), (-0.390, RZ - 0.030), (-0.396, RZ - 0.100),
                                (-0.416, RZ - 0.104)], 0.013, 0.004, 3), m_gr, 'Body', uvw=0.5)
    it.part('ForeMount', K.box((0.060, 0.050, 0.010), 0.003, (0, -0.405, RZ - 0.026)), m_gr, 'Body', uvw=0.2)
    swivel(it, 0.400, -0.008)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, -0.405, RZ - 0.066))
    it.empty('muzzle', (0, -0.970, RZ), FWD)
    it.empty('stow', (-0.03, -0.30, 0.06), STOW_R)
    return it



# ======================================================================================================
# ---------- патроны ----------
def stencil_img():
    c = K.canvas(256, 128)
    c.rect(0.06, 0.62, 0.62, 0.84, '#E4E0D2')
    c.rect(0.06, 0.20, 0.94, 0.30, '#E4E0D2')
    for k in range(4):
        c.rect(0.08 + 0.13 * k, 0.40, 0.17 + 0.13 * k, 0.52, '#E4E0D2')
    K.wear_alpha(c, 6, 3, 0.62, 0.8)
    return c.image('ammo_ap_stencil')


IMG_STENCIL = None


def bullet(it, x, y, z, m_case, m_tip, nd='Body', r=0.0075, l=0.040, tip=0.016):
    it.part('Round', Q.lathe_at([(0.0, z), (r, z), (r, z + l - tip), (r * 0.55, z + l - tip * 0.25), (0.0, z + l)],
                                seg=6, at=(x, y, 0), mats=[0, 0, 1, 1]), [m_case, m_tip], nd, uvw=0.4)


def build_ammo_ap(off):
    global IMG_STENCIL
    IMG_STENCIL = IMG_STENCIL or stencil_img()
    it = IT.Item('ammo_ap', off)
    W, D, H = 0.180, 0.100, 0.105
    it.node('Body')
    it.node('lid', (0, D / 2 - 0.004, H))
    it.node('Details')
    m_zn = Q.dark_steel('ZincBox', '#4A5048', extra=lambda nt, p, n, c: IT.decal(
        nt, c, IMG_STENCIL, p, (-0.075, -D / 2 - 0.01, 0.025), (1, 0, 0), (0, 0, 1), 0.150, 0.075,
        normal_axis=(1, -1), facing=0.3))
    m_lid = Q.dark_steel('ZincLid', '#50564E')
    m_br = Q.brass('CaseBrass')
    m_tip = Q.metal('ApTip', '#1C2230', sat=0.3, gloss=0.6, extra=Q.spots('#2E4A86', 0.7, 30.0, 4.0, 0.5))
    it.part('Box', K.box((W, D, H), 0.008, (0, 0, H / 2)), m_zn, 'Body', uvw=1.4)
    for k in range(6):
        for j in range(2):
            bullet(it, -0.070 + 0.028 * k, -0.020 + 0.026 * j, H - 0.024, m_br, m_tip)
    # крышка на петле сзади, приоткрыта на 60°; ручка и защёлка
    lid = K.box((W + 0.006, D + 0.004, 0.014), 0.005, (0, 0, 0.007))
    IT.xf(lid, K.T(0, D / 2 - 0.004, H) @ K.rot('X', -60) @ K.T(0, -(D / 2 - 0.004), 0))
    it.part('Lid', lid, m_lid, 'lid', uvw=1.0)
    hd = K.tube([(-0.040, 0.0, 0.010), (-0.032, 0.0, 0.030), (0.032, 0.0, 0.030), (0.040, 0.0, 0.010)],
                0.0045, seg=6, up=(0, 1, 0))
    IT.xf(hd, K.T(0, D / 2 - 0.004, H) @ K.rot('X', -60) @ K.T(0, -(D / 2 - 0.004), 0))
    it.part('Handle', hd, Q.dark_steel(), 'lid', uvw=0.3)
    it.part('Latch', K.box((0.024, 0.008, 0.030), 0.003, (0, -D / 2 - 0.003, H - 0.014)), Q.steel('LatchSteel'),
            'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, H / 2))
    K.icon_view(it)
    return it


def build_ammo_w(off):
    it = IT.Item('ammo_w', off)
    W, D, H = 0.200, 0.080, 0.050
    it.node('Body')
    it.node('lid', (0, D / 2, H))
    it.node('Details')
    m_gr = Q.graphite('PenalGraphite', '#34373C', extra=lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', maprange(
        nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', sepxyz(nt, p)[0], 0.016)), 0.5)),
        0.30, 0.40, 0.0, 0.6), maprange(nt, fm(nt, 'ABSOLUTE', sepxyz(nt, p)[1]), 0.036, 0.040, 0.0, 1.0)), c,
        hx('#1A1C20')))
    m_foam = Q.cloth('Foam', '#D8D4C6', seed=5.0)
    m_case = Q.steel('WCase', '#9A9EA2')
    m_w = Q.tungsten('WCore')
    it.part('Case', K.box((W, D, H), 0.006, (0, 0, H / 2)), m_gr, 'Body', uvw=1.2)
    it.part('Foam', K.box((W - 0.016, D - 0.014, 0.006), 0.002, (0, 0, H - 0.004)), m_foam, 'Body', uvw=0.8)
    for k in range(3):                      # три патрона в ячейках пены (утоплены наполовину)
        rb = Q.lathe_at([(0.0, 0.0), (0.0085, 0.0), (0.0085, 0.11), (0.0050, 0.13), (0.0, 0.142)], axis='X', seg=6,
                        mats=[0, 0, 1, 1])
        IT.xf(rb, K.T(-0.072, -0.022 + 0.022 * k, H - 0.002))
        it.part('Round', rb, [m_case, m_w], 'Body', uvw=0.4)
    # крышка откинута назад и стоит вертикально; рёбра
    lid = K.box((W, 0.012, D), 0.005, (0, D / 2 + 0.006, H + D / 2))
    it.part('Lid', lid, m_gr, 'lid', uvw=1.0)
    it.part('LidFoam', K.box((W - 0.016, 0.004, D - 0.014), 0.0015, (0, D / 2 - 0.001, H + D / 2)), m_foam, 'lid',
            uvw=0.6)
    for sx in (-1, 1):
        it.part('Latch', K.box((0.016, 0.008, 0.018), 0.002, (sx * 0.060, -D / 2 - 0.003, H - 0.010)),
                Q.steel('LatchSteel'), 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, H / 2))
    return it


def build_ammo_cell(off):
    it = IT.Item('ammo_cell', off)
    W, D, H = 0.140, 0.060, 0.100
    it.node('Body')
    it.node('Details')
    m_hold = Q.graphite('CellHolder', '#2E3136')
    m_cell = Q.plastic('CellWhite', '#ECEBE6', seed=6.0, gloss=0.5)
    m_strip = Q.glow('CellCharge', off='#30403F', on='#CFEAFA', k=0.55)
    it.part('Base', K.box((W, D, 0.022), 0.005, (0, 0, 0.011)), m_hold, 'Body', uvw=0.8)
    it.part('Top', K.box((W, D, 0.016), 0.005, (0, 0, H - 0.008)), m_hold, 'Body', uvw=0.8)
    for sx in (-1, 1):
        it.part('Side', K.box((0.012, D, H), 0.004, (sx * (W / 2 - 0.006), 0, H / 2)), m_hold, 'Body', uvw=0.6)
    for k in range(5):
        x = -0.048 + 0.024 * k
        it.part('Cell', Q.cyl(0.0105, 0.020, H - 0.014, seg=10, at=(x, 0, 0)), m_cell, 'Body', uvw=0.6)
        it.part('Strip', K.box((0.006, 0.004, 0.050), 0.0015, (x, -0.0122, 0.058)), m_strip, 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, H / 2))
    return it


# ======================================================================================================
BUILDERS = {'gun_steel_pistol': build_steel_pistol, 'gun_pump_shotgun': build_pump_shotgun, 'gun_smg_homemade': build_smg,
            'gun_army_rifle': build_army_rifle, 'gun_discharger': build_discharger,
            'gun_assault_rifle': build_assault_rifle, 'gun_ti_sniper': build_ti_sniper, 'gun_railgun': build_railgun,
            'ammo_ap': build_ammo_ap, 'ammo_w': build_ammo_w, 'ammo_cell': build_ammo_cell}
ORDER = list(BUILDERS)
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((1.5 * k, 0.0, 0.0))
Q.finish(HERE, 'items_p2c', ORDER)

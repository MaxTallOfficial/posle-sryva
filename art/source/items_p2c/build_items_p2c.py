# Предметы P2, пакет 4в — огнестрел старших тиров и патроны, контейнер art/export/items_p2c.glb.
# Переделка 2026-12-06 (пользователь: «оружие примитивное»): каждый ствол — силуэт настоящего прототипа с
# узнаваемыми частями, материалы разведены по тону и рисунку (lib-набор оружия — items_p2c/wpn_kit.py), круглое —
# 64 сегмента.
#   gun_steel_pistol  — тир 2, современный армейский пистолет (без марок): тёмный угловатый затвор с насечками
#                       спереди и сзади, окно выброса углублением, рамка «койот» с планкой под фонарь, квадратная
#                       скоба, рукоять ~18° с выемками под пальцы и зерном, торец магазина. 0,19 м.
#   gun_pump_shotgun  — тир 2, «Ремингтон 870»: воронёная коробка с окном выброса, светлый ствол с вентилируемой
#                       планкой и мушкой-бусиной, трубчатый магазин, рифлёное цевьё-помпа в жёлтой изоленте,
#                       приклад из двух досок на болтах с резиновым затыльником, антабки. 1,13 м.
#   gun_smg_homemade  — тир 2, ПП из труб: ржавая трубчатая коробка со сварными швами, кожух с рядами дырок,
#                       Т-образный трубчатый приклад, деревянная рукоять на хомутах, синяя
#                       изолента, два сервопривода и блок с жёлтым и синим проводами; магазин — изогнутый, вниз перед
#                       рукоятью (силуэт современного ПП, переделка 2026-12-06). 0,82 м.
#   gun_army_rifle    — тир 2+, СВД: деревянный приклад с вырезом под большой палец, деревянное цевьё с прорезями,
#                       газовая трубка, изогнутый магазин на 10, щелевой пламегаситель, прицел с объективом дрона в
#                       обломке белого корпуса Опекуна, сложенные сошки, ремень. 1,22 м.
#   gun_discharger    — тир 2+, выдуманный разрядник: ствол-катушка из трёх медных обмоток между белыми фарфоровыми
#                       шайбами, три рёбристых изолятора сверху, синие банки конденсаторов, радиатор на коробке,
#                       кабели, вилка электродов (DischargeArc), батарейная кассета, скелетный приклад. 0,98 м.
#   gun_assault_rifle — тир 3, буллпап («АУГ»): гладкая полимерная ложа с большой скобой на всю кисть, магазин
#                       позади рукояти, титановый ствол с пламегасителем, складная передняя рукоять в оранжевом
#                       паракорде, сверху — сенсорный блок андроида с линзой (SensorEye) и антенной. 0,80 м.
#   gun_ti_sniper     — тир 3, крупнокалиберная («Барретт»): прямоугольная титановая коробка, толстый ствол с
#                       долами, двухкамерный дульный тормоз-«стрела», большой прицел на планке, коробчатый магазин,
#                       монопод, сошки, оранжевый паракорд на прикладе. 1,45 м.
#   gun_railgun       — тир 3, выдуманная рельсовая: два открытых рельса со щелью, восемь колец (ring_1…8,
#                       RailRing), золотые контакты, оливковый блок военного процессора с рёбрами, силовые кабели,
#                       кассета ячеек, скелетный приклад. 1,46 м.
#   ammo_ap / ammo_w / ammo_cell — цинк бронебойных, пенал вольфрамовых, кассета энергоячеек.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p2c/build_items_p2c.py              (→ items_p2c.blend)
#   Blender -b art/source/items_p2c/items_p2c.blend --python art/source/items_p2c/export_items_p2c.py
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2c.glb kind=item
#   затем длинные с обрезкой (как в Minecraft, решение пользователя):
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2c.glb kind=item crop=auto roots=gun_army_rifle,gun_discharger,gun_pump_shotgun,gun_railgun,gun_smg_homemade,gun_ti_sniper
#
# Оси — lib/items_s2.py: огнестрел — начало grip_r (середина рукояти), ствол −Y, верх +Z, правая сторона −X;
# патроны — дном на −Z, «лицом» к −Y, начало — центр.
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'wpn_kit')]:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from lib import geo, items_s2 as IT, items_p1 as K, items_p2 as Q
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco
import wpn_kit as W

rad = math.radians
W.setup()
STOW_R = Q.STOW_R
FWD = W.FWD


def slots(y0, y1, pitch, zc, h, axis_z=True, col='#0E0F11', w=0.30):
    """тёмные продольные прорези (цевьё, кожух) — в текстуре"""
    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        u = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', y, pitch)), 0.5))
        m = fm(nt, 'MULTIPLY', maprange(nt, u, w, w - 0.06, 0.0, 1.0), K.band(nt, z, zc - h, zc + h, 0.001))
        m = fm(nt, 'MULTIPLY', m, K.band(nt, y, min(y0, y1), max(y0, y1), 0.002))
        return mixc(nt, m, c, hx(col))
    return f


def holes_tex(pitch=0.020, r=0.0042, R=0.020, nring=8, col='#0E0F11'):
    """ряды сверлёных дырок по трубе (кожух): тёмная дыра со светлым краем"""
    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        a = K.angle(nt, p, 'Y')
        u = fm(nt, 'FRACT', fm(nt, 'DIVIDE', y, pitch))
        v = fm(nt, 'FRACT', fm(nt, 'DIVIDE', a, 2 * math.pi / nring))
        du = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', u, 0.5), pitch)
        dv = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', v, 0.5), R * 2 * math.pi / nring)
        d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', du, du), fm(nt, 'MULTIPLY', dv, dv)))
        c = mixc(nt, maprange(nt, d, r * 1.35, r, 0.0, 0.8), c, hx('#DADEE0'))
        return mixc(nt, maprange(nt, d, r, r * 0.8, 0.0, 1.0), c, hx(col))
    return f


def stripe(axis, a, b, col, soft=0.001):
    def f(nt, p, n, c):
        return mixc(nt, K.band(nt, sepxyz(nt, p)['XYZ'.index(axis)], a, b, soft), c, hx(col))
    return f


# ======================================================================================================
# ---------- gun_steel_pistol ----------
# Образец — современный армейский пистолет со стальным затвором (угловатый кожух, ударниковый — без курка): тёмный
# воронёный затвор с вертикальными насечками спереди и сзади, окно выброса углублением (в нём светлый казённик),
# дульный срез с каналом, мушка и целик-коробочки; рамка цвета «койот» (яркая, контрастная — пожелание
# пользователя) с планкой под фонарь, квадратная скоба с упором под палец, рукоять с наклоном ~18°, выемками под
# пальцы и зернистой текстурой, торец магазина. Длина к высоте ≈ 1,4 : 1, затвор ≈ 4 : 1. 0,19 м.
def screw64(it, at, r, h, m, nd='Details', axis='X'):
    bm = W._ORIG['lathe']([(0.0, -h / 2), (r, -h / 2), (r, h / 2 - 0.0006), (r * 0.8, h / 2), (0.0, h / 2)], 64, axis,
                          None, None, False, False)
    IT.xf(bm, K.T(*at))
    return it.part('Screw', bm, m, nd, uvw=0.05)


def stipple(nt, p, n, c):
    """зернистая текстура рукояти: мелкие тёмные точки"""
    m = maprange(nt, noise(nt, p, 900.0, 0.0, (2, 5, 1)), 0.60, 0.66, 0.0, 0.35)
    return mixc(nt, m, c, hx('#3E2C18'))


def build_steel_pistol(off):
    it = IT.Item('gun_steel_pistol', off)
    S0, S1 = -0.150, 0.040                       # затвор по Y (дуло — −Y)
    ZS0, ZS1 = 0.050, 0.097                      # низ и верх затвора: 0,19 × 0,047 ≈ 4 : 1
    BZ = 0.083                                   # ось ствола
    HW = 0.0135
    it.node('Body')
    it.node('slide', (0, 0, BZ))
    it.node('mag', (0, 0.034, -0.062))
    it.node('Details')
    m_sl = W.blued('PistolSlide', '#2E343C', 101.0)
    m_br = W.bright('PistolBarrel', '#8A9096', 104.0)
    m_fr = W.polymer('PistolFrame', '#A27848', 102.0, extra=stipple)        # «койот», value ≈ 0,6
    m_dk = W.polymer('PistolDark', '#2A2D32', 105.0)
    # затвор: плоский верх с фасками; правая половина с окном выброса
    sl = [(S0, ZS0), (S1, ZS0), (S1, ZS1 - 0.004), (S1 - 0.004, ZS1), (S0 + 0.006, ZS1), (S0, ZS1 - 0.006)]
    left = Q.side(sl, HW / 2, 0.002, 3)
    IT.xf(left, K.T(HW / 2, 0, 0))
    it.part('Slide', left, m_sl, 'slide', uvw=1.6)
    port = [(-0.062, 0.074), (-0.022, 0.074), (-0.022, 0.093), (-0.062, 0.093)]
    right = Q.side(sl, HW / 2, 0.0, 1, holes=[port])
    IT.xf(right, K.T(-HW / 2, 0, 0))
    it.part('SlideR', right, m_sl, 'slide', uvw=1.6)
    it.part('Chamber', K.box((0.010, 0.040, 0.017), 0.003, (-0.004, -0.042, 0.083)), m_br, 'slide', uvw=0.2)
    for sx in (-1, 1):                           # насечки спереди и сзади
        for y0, y1 in ((-0.140, -0.118), (0.014, 0.036)):
            for k in range(7):
                y = y0 + (y1 - y0) * k / 6
                it.part('Serration', W.sbox((0.0012, 0.0017, 0.034), (sx * (HW + 0.0003), y, 0.072)), m_dk, 'slide',
                        uvw=0.05)
    W.crown(it, S0 - 0.0005, BZ, 0.0080, 0.0047, m_br, 'slide')
    it.part('SightFront', K.box((0.004, 0.006, 0.005), 0.0012, (0, S0 + 0.010, ZS1 + 0.0025)), m_dk, 'slide',
            uvw=0.05)
    W.rear_sight(it, S1 - 0.010, ZS1, m_dk, 'slide', 0.006, 0.020)
    # рамка «койот»: планка под фонарь, рукоять с выемками под пальцы
    fg = []                                      # передний край рукояти снизу вверх: три выемки
    for k in range(13):
        t = k / 12
        y = 0.008 + (-0.024 - 0.008) * t
        z = -0.058 + (0.036 + 0.058) * t
        y -= 0.0035 * abs(math.sin(t * math.pi * 3)) if t < 0.85 else 0.0
        fg.append((y, z))
    fr = [(-0.142, ZS0), (S1, ZS0), (S1 + 0.010, ZS0 - 0.004), (S1 + 0.006, ZS0 - 0.010), (0.034, 0.034),
          (0.064, -0.056), (0.060, -0.062), (0.012, -0.062)] + fg + [(-0.030, 0.036), (-0.142, 0.036)]
    it.part('Frame', Q.side(fr, 0.0120, 0.003, 3), m_fr, 'Body', uvw=1.4)
    it.part('Rail', K.box((0.022, 0.056, 0.006), 0.0015, (0, -0.112, 0.033)), m_fr, 'Body', uvw=0.2)
    for k in range(3):
        it.part('RailSlot', W.sbox((0.0225, 0.004, 0.0035), (0, -0.128 + 0.016 * k, 0.0322)), m_dk, 'Details',
                uvw=0.02)
    # квадратная скоба с упором и спуск
    gpts = [(0, -0.030, 0.037), (0, -0.032, 0.016), (0, -0.036, 0.011), (0, -0.072, 0.011), (0, -0.078, 0.016),
            (0, -0.080, 0.030), (0, -0.078, 0.037)]
    it.part('Guard', W.tube16(gpts, 0.0046, 0.0032, up=(1, 0, 0)), m_fr, 'Body', uvw=0.3)
    it.part('Trigger', Q.side([(-0.050, 0.038), (-0.044, 0.038), (-0.042, 0.026), (-0.046, 0.020), (-0.050, 0.024),
                               (-0.048, 0.030)], 0.0030, 0.001, 2), m_dk, 'Details', uvw=0.05)
    # рычаги: затворная задержка и разборка (левый бок), винт оси
    it.part('SlideStop', Q.side([(-0.040, 0.044), (-0.012, 0.045), (-0.012, 0.050), (-0.038, 0.050)], 0.0012, 0.001,
                                2), m_dk, 'Details', uvw=0.05)
    it.parts[-1].data.transform(K.T(0.0130, 0, 0))
    screw64(it, (0.0130, -0.080, 0.043), 0.0032, 0.003, m_dk)
    screw64(it, (-0.0130, -0.080, 0.043), 0.0032, 0.003, m_dk)
    # торец магазина
    it.part('MagBase', K.box((0.026, 0.054, 0.008), 0.0025, (0, 0.034, -0.064)), m_dk, 'mag', uvw=0.2)
    K.shift(it, (0, -0.030, 0.0))                 # начало — середина рукояти (grip_r)
    W.icon_view(it, 30.0, -8.0)
    it.empty('grip_r', (0, 0, 0))
    it.empty('muzzle', (0, S0 - 0.031, BZ), FWD)
    it.empty('eject', (-HW, -0.072, 0.084))
    it.empty('stow', (-0.02, -0.06, 0.03), STOW_R)
    return it


# ---------- gun_pump_shotgun ----------
def build_pump_shotgun(off):
    it = IT.Item('gun_pump_shotgun', off)
    it.node('Body')
    it.node('pump', (0, -0.380, 0.062))
    it.node('Details')
    BZ, MZ = 0.100, 0.062
    m_st = W.blued('ShotBarrel', '#3A414C', 111.0)
    m_rc = W.blued('ShotReceiver', '#444E5C', 112.0)
    m_wd = W.wood('ShotStock', '#C08A52', 113.0, tile='wood_bleached')
    m_wd2 = W.wood('ShotStock2', '#94582E', 114.0)
    m_y = W.tape_col('TapeYellow', '#E8B52A', 'Y', 0.011, 115.0)
    rc = [(-0.176, 0.040), (0.024, 0.040), (0.034, 0.056), (0.034, 0.104), (0.020, 0.118), (-0.150, 0.124),
          (-0.172, 0.120), (-0.178, 0.110)]
    it.part('Receiver', Q.side(rc, 0.0210, 0.005, 4), m_rc, 'Body', uvw=1.4)
    it.part('Port', K.box((0.004, 0.064, 0.024), 0.002, (-0.0210, -0.086, 0.094)), W.bore_mat(), 'Body', uvw=0.2)
    it.part('Shell', Q.cyl(0.0105, -0.104, -0.074, axis='Y', at=(-0.012, 0, 0.094)), Q.plastic(
        'ShellRed2', '#B23A2E', seed=116.0), 'Details', uvw=0.1)
    it.part('LoadPort', K.box((0.026, 0.080, 0.004), 0.0015, (0, -0.090, 0.039)), W.bore_mat(), 'Body', uvw=0.1)
    it.part('TrigPlate', Q.side([(-0.070, 0.044), (0.020, 0.044), (0.016, 0.028), (-0.064, 0.028)], 0.0135, 0.003, 2),
            m_rc, 'Body', uvw=0.4)
    W.guard_trigger(it, -0.060, 0.000, 0.030, 0.030, m=m_rc)
    it.part('Safety', Q.cyl(0.0045, -0.016, 0.016, axis='X', at=(0, 0.008, 0.036)), m_rc, 'Details', uvw=0.05)
    for y in (-0.120, -0.010):
        Q.bolt_pair(it, (0, y, 0.066), 'X', 0.0215, r=0.0042, h=0.002, seg=16)
    # ствол с вентилируемой планкой, магазин, хомут
    it.part('Barrel', W.barrel(0.0150, -0.176, -0.760, BZ), m_st, 'Body', uvw=1.4)
    W.crown(it, -0.760, BZ, 0.0150, 0.0108, m_st)
    it.part('Rib', K.box((0.007, 0.590, 0.004), 0.0015, (0, -0.470, BZ + 0.0215)), m_st, 'Details', uvw=0.4)
    for k in range(13):
        it.part('RibPost', W.sbox((0.005, 0.006, 0.006), (0, -0.190 - 0.046 * k, BZ + 0.0165)), m_st,
                'Details', uvw=0.05)
    it.part('Bead', Q.lathe_at([(0.0, BZ + 0.0230), (0.0030, BZ + 0.0240), (0.0035, BZ + 0.0270), (0.0, BZ + 0.0300)],
                               at=(0, -0.752, 0)), Q.brass(), 'Details', uvw=0.1)
    it.part('MagTube', W.barrel(0.0130, -0.176, -0.690, MZ, cap1=True), m_st, 'Body', uvw=1.1)
    it.part('MagCap', Q.lathe_at([(0.0140, -0.688), (0.0158, -0.692), (0.0158, -0.714), (0.011, -0.718),
                                  (0.0, -0.719)], axis='Y', at=(0, 0, MZ)), m_rc, 'Body', uvw=0.3)
    it.part('BarrelBand', Q.side([(-0.664, MZ - 0.012), (-0.680, MZ - 0.012), (-0.680, BZ + 0.012),
                                  (-0.664, BZ + 0.012)], 0.016, 0.006, 3), m_rc, 'Details', uvw=0.2)
    # цевьё-помпа: рёбра под пальцы, посередине — жёлтая изолента
    prof = [(0.017, -0.290), (0.027, -0.294)]
    y = -0.300
    for k in range(6):
        prof += [(0.031, y - 0.002), (0.031, y - 0.010), (0.026, y - 0.016)]
        y -= 0.030
    prof += [(0.026, y), (0.017, y - 0.004)]
    it.part('Pump', Q.lathe_at(prof, axis='Y', at=(0, 0, MZ), cap0=False, cap1=False), m_wd2, 'pump', uvw=1.2)
    for p in it.parts[-1].data.vertices:            # овальное сечение: шире по Z, к стволу
        p.co.z = MZ + (p.co.z - MZ) * 1.15 + 0.004
    it.part('PumpTape', Q.cyl(0.0328, -0.352, -0.412, axis='Y', at=(0, 0, MZ + 0.004), cap0=False, cap1=False), m_y,
            'pump', uvw=0.9)
    for p in it.parts[-1].data.vertices:
        p.co.z = MZ + 0.004 + (p.co.z - MZ - 0.004) * 1.15
    for sx in (-1, 1):
        it.part('ActionBar', K.box((0.003, 0.230, 0.007), 0.001, (sx * 0.0145, -0.230, MZ + 0.004)), m_rc, 'pump',
                uvw=0.2)
    # приклад из двух досок на болтах: шейка, гребень, резиновый затыльник
    up = [(0.022, 0.116), (0.120, 0.106), (0.392, 0.102), (0.396, 0.052), (0.120, 0.066), (0.040, 0.070),
          (0.024, 0.082)]
    lo = [(0.040, 0.070), (0.120, 0.066), (0.396, 0.052), (0.396, -0.016), (0.336, -0.020), (0.150, 0.008),
          (0.064, 0.004), (0.046, -0.032), (0.040, -0.048), (0.004, -0.048), (0.002, -0.020), (0.008, 0.030),
          (0.024, 0.060)]
    it.part('StockUp', Q.side(up, 0.0190, 0.006, 4), m_wd, 'Body', uvw=1.4)
    it.part('StockLo', Q.side(lo, 0.0180, 0.006, 4), m_wd2, 'Body', uvw=1.4)
    it.part('ButtPad', Q.side([(0.394, 0.108), (0.412, 0.106), (0.414, -0.022), (0.394, -0.020)], 0.0195, 0.004, 3),
            W.rubber_pad(), 'Body', uvw=0.6)
    it.part('Spacer', Q.side([(0.390, 0.106), (0.395, 0.106), (0.395, -0.020), (0.390, -0.020)], 0.0196, 0.001, 1),
            Q.plastic('SpacerWhite', '#E6E2D6'), 'Details', uvw=0.1)
    for y in (0.150, 0.300):
        Q.bolt_pair(it, (0, y, 0.062), 'X', 0.0195, r=0.0050, h=0.003, seg=6)
    W.swivel(it, 0.345, -0.012)
    W.swivel(it, -0.672, MZ - 0.012)
    it.empty('grip_r', (0, 0, 0))
    W.icon_view(it)
    it.empty('grip_l', (0, -0.385, 0.062))
    it.empty('muzzle', (0, -0.762, BZ), FWD)
    it.empty('eject', (-0.022, -0.086, 0.094))
    it.empty('stow', (-0.03, -0.20, 0.06), STOW_R)
    W.chunk(it, 1.15)                      # утолщение для изометрии (сечение × 1.15)
    return it


# ---------- gun_smg_homemade ----------
def build_smg(off):
    it = IT.Item('gun_smg_homemade', off)
    it.node('Body')
    it.node('mag', (0, -0.110, 0.045))
    it.node('Details')
    RZ = 0.075
    m_rc = W.rusty('SmgReceiver', '#6E6C68', 121.0)
    m_sh = W.bright('SmgShroud', '#8C9196', 122.0, extra=holes_tex(0.024, 0.0058, 0.0205, 6))
    m_mag = W.blued('SmgMag', '#3E4652', 123.0, axis='X')
    m_dk = W.blued('SmgDark', '#3A424C', 124.0)
    m_wd = W.wood('SmgGrip', '#B07A48', 125.0, along='Z')
    m_tp = W.tape_col('TapeBlue', '#2F67C8', 'Y', 0.009, 126.0)
    m_y = Q.plastic('WireYellow', '#E8B52A', seed=127.0, gloss=0.5)
    m_b = Q.plastic('WireBlue', '#2F6FD0', seed=128.0, gloss=0.5)
    m_srv = W.polymer('ServoBlack', '#33363C', 129.0)
    # трубчатая коробка, торцевая крышка, кожух с дырками, ствол
    it.part('Receiver', W.barrel(0.022, 0.128, -0.104, RZ, cap0=True), m_rc, 'Body', uvw=1.3)
    it.part('EndCap', Q.lathe_at([(0.0225, 0.124), (0.0255, 0.128), (0.0255, 0.146), (0.018, 0.151), (0.0, 0.152)],
                                 axis='Y', at=(0, 0, RZ)), m_dk, 'Body', uvw=0.4)
    for y in (-0.100, 0.126):
        W.weld(it, y, RZ, 0.0225)
    it.part('Shroud', W.barrel(0.0205, -0.104, -0.340, RZ, cap0=False, cap1=True), m_sh, 'Body', uvw=1.4)
    W.tape_wrap(it, -0.300, -0.336, RZ, 0.0205, m_tp)
    it.part('Barrel', W.barrel(0.0095, -0.340, -0.392, RZ), m_dk, 'Body', uvw=0.3)
    W.crown(it, -0.392, RZ, 0.0095, 0.0050, m_dk)
    W.front_sight(it, -0.318, RZ + 0.022, 0.016, m_dk, ears=True)
    it.part('Diopter', Q.side([(0.088, RZ + 0.020), (0.112, RZ + 0.020), (0.108, RZ + 0.050), (0.092, RZ + 0.050)],
                              0.0040, 0.002, 2, holes=[Q.circle(0.100, RZ + 0.040, 0.0040, 16)]), m_dk, 'Details',
            uvw=0.2)
    # рукоятка затвора в прорези справа (−X)
    it.part('Slot', K.box((0.004, 0.096, 0.008), 0.002, (-0.0218, 0.040, RZ + 0.004)), W.bore_mat(), 'Body', uvw=0.1)
    it.part('Bolt', K.tube([(-0.018, 0.010, RZ + 0.004), (-0.044, 0.010, RZ + 0.004)], 0.0042, seg=16), m_dk,
            'Details', uvw=0.2)
    it.part('BoltKnob', Q.lathe_at([(0.0, -0.040), (0.007, -0.042), (0.0085, -0.050), (0.007, -0.058), (0.0, -0.060)],
                                   axis='X', at=(0, 0.010, RZ + 0.004)), m_dk, 'Details', uvw=0.2)
    # спусковая коробка из листа и деревянная рукоять на хомутах
    it.part('TrigBox', Q.side([(-0.070, RZ - 0.016), (0.040, RZ - 0.016), (0.034, RZ - 0.044), (-0.064, RZ - 0.044)],
                              0.0140, 0.003, 2), m_dk, 'Body', uvw=0.6)
    W.guard_trigger(it, -0.060, -0.010, RZ - 0.044, 0.030, m=m_dk)
    gp = W.grip_profile(-0.004, 0.034, RZ - 0.040, -0.060, 0.022)
    it.part('Grip', Q.side(gp, 0.0160, 0.006, 4), m_wd, 'Body', uvw=1.2)
    for z in (0.000, -0.034):
        Q.bolt_pair(it, (0, 0.020, z), 'X', 0.0165, r=0.0040, h=0.002, seg=6)
    for y in (-0.040, 0.080):
        W.hose_clamp(it, y, RZ, 0.022)
    # изогнутый магазин вниз перед рукоятью (силуэт современного ПП), горловина на сварке
    it.part('Mag', W.mag_box(-0.128, RZ - 0.020, -0.092, RZ - 0.190, 0.0110, curve=0.030), m_mag, 'mag', uvw=1.0)
    W.mag_base(it, -0.134, -0.098, RZ - 0.192, 0.0110, m_dk, 'mag', curve=0.030)
    it.part('MagWell', K.box((0.030, 0.050, 0.034), 0.004, (0, -0.110, RZ - 0.030)), m_dk, 'Body', uvw=0.4)
    # Т-образный трубчатый приклад
    it.part('StockTube', K.tube([(0, 0.150, RZ - 0.004), (0, 0.300, RZ - 0.030), (0, 0.420, RZ - 0.050)], 0.0075,
                                seg=16), m_dk, 'Body', uvw=0.7)
    it.part('StockStrut', K.tube([(0, 0.060, RZ - 0.040), (0, 0.250, RZ - 0.090), (0, 0.418, RZ - 0.120)], 0.0060,
                                 seg=16), m_dk, 'Body', uvw=0.6)
    it.part('ButtPlate', Q.side([(0.414, RZ - 0.032), (0.430, RZ - 0.032), (0.430, RZ - 0.140), (0.414, RZ - 0.140)],
                                0.0180, 0.004, 3), m_dk, 'Body', uvw=0.4)
    for z in (RZ - 0.050, RZ - 0.120):
        W.weld(it, 0.412, z, 0.0085)
    # два сервопривода на хомутах, блок у рукояти, провода
    m_wh = Q.plastic('ServoWhite', '#E4E2DA', seed=130.0)
    for k, y in enumerate((-0.170, -0.060)):
        it.part('Servo', K.box((0.026, 0.044, 0.024), 0.004, (0, y, RZ + 0.034)), m_srv, 'Body', uvw=0.7)
        it.part('ServoEars', K.box((0.026, 0.060, 0.004), 0.0015, (0, y, RZ + 0.028)), m_srv, 'Body', uvw=0.3)
        it.part('ServoLabel', K.box((0.0262, 0.024, 0.010), 0.001, (0, y + 0.004, RZ + 0.036)),
                Q.plastic('ServoLabel', '#D84A2A', seed=131.0), 'Details', uvw=0.1)
        it.part('ServoHorn', Q.cyl(0.0075, RZ + 0.046, RZ + 0.051, at=(0, y - 0.012, 0)), m_wh, 'Details', uvw=0.2)
        for sy in (-1, 1):
            Q.hexbolt(it, (0, y + sy * 0.026, RZ + 0.031), 'Z', r=0.0026, h=0.003, seg=6)
    it.part('Block', K.box((0.030, 0.044, 0.036), 0.005, (0, 0.074, 0.016)), m_srv, 'Body', uvw=0.5)
    it.part('BlockLed', Q.cyl(0.0035, -0.0155, -0.0170, axis='X', at=(0, 0.066, 0.026)),
            Q.plastic('LedRed', '#E03A2A', seed=132.0, gloss=0.9), 'Details', uvw=0.05)
    for m, sx in ((m_y, -1), (m_b, 1)):
        for y in (-0.170, -0.060):
            pts = [(sx * 0.010, y + 0.024, RZ + 0.030), (sx * 0.024, y + 0.040, RZ + 0.016),
                   (sx * 0.024, 0.060, RZ - 0.010), (sx * 0.020, 0.074, 0.036), (sx * 0.010, 0.074, 0.032)]
            it.part('Wire', K.tube(pts, 0.0030, seg=8, up=(0, 0, 1)), m, 'Details', uvw=0.3)
    W.swivel(it, 0.140, RZ - 0.024)
    it.empty('grip_r', (0, 0, 0))
    W.icon_view(it)
    it.empty('grip_l', (0, -0.230, RZ - 0.010))
    it.empty('muzzle', (0, -0.394, RZ), FWD)
    it.empty('eject', (-0.024, -0.020, RZ + 0.004))
    it.empty('stow', (-0.03, -0.10, 0.06), STOW_R)
    W.chunk(it, 1.12)                      # утолщение для изометрии (сечение × 1.12)
    return it


# ======================================================================================================
# ---------- gun_army_rifle (СВД) ----------
def opekun_shell(cy, cz, sz=0.036):
    """обломок белого корпуса Опекуна вокруг объектива: полусфера с рваным задним краем"""
    bm = geo.bm_ico(sz, 3, 1.0)
    rm = [v for v in bm.verts if v.co.y > sz * 0.15 + 0.010 * math.sin(math.atan2(v.co.z, v.co.x) * 3)]
    bmesh.ops.delete(bm, geom=rm, context='VERTS')
    for v in bm.verts:
        v.co.y *= 1.4
    IT.xf(bm, K.T(0, cy, cz))
    return bm


def build_army_rifle(off):
    it = IT.Item('gun_army_rifle', off)
    it.node('Body')
    it.node('mag', (0, -0.080, 0.050))
    it.node('bipod', (0, -0.470, 0.064))
    it.node('Details')
    BZ = 0.090
    m_rc = W.blued('ArmyReceiver', '#434D5A', 131.0)
    m_br = W.blued('ArmyBarrel', '#3E4754', 132.0)
    m_wd = W.wood('ArmyWood', '#B0682E', 133.0)
    m_hg = W.wood('ArmyGuard', '#A86230', 134.0, extra=slots(-0.200, -0.440, 0.030, BZ, 0.0075, col='#2A160A'))
    m_fh = W.blued('ArmyFlash', '#3E4754', 135.0, extra=slots(-0.880, -0.950, 0.030, BZ, 0.010, w=0.38))
    m_wh = W.white_shell('OpekunWhite')
    m_mag = W.polymer('ArmyMag', '#B05A2C', 136.0)       # «бакелитовый» рыжий магазин
    m_sc = W.polymer('ArmyScope', '#30343A', 137.0)
    # ствольная коробка с крышкой, затвор справа, большой предохранитель
    rc = [(-0.200, 0.058), (0.040, 0.058), (0.052, 0.066), (0.052, 0.106), (0.040, 0.112), (-0.190, 0.112),
          (-0.200, 0.106)]
    it.part('Receiver', Q.side(rc, 0.0170, 0.005, 4), m_rc, 'Body', uvw=1.5)
    it.part('Cover', Q.lathe_at([(0.0, 0.052), (0.014, 0.050), (0.0165, 0.040), (0.0165, -0.170), (0.014, -0.180),
                                 (0.0, -0.182)], axis='Y', at=(0, 0, 0.106)), m_rc, 'Body', uvw=1.2)
    for p in it.parts[-1].data.vertices:
        p.co.z = 0.106 + max(0.0, p.co.z - 0.106) * 0.6
    it.part('Port', K.box((0.004, 0.070, 0.018), 0.002, (-0.0170, -0.060, 0.094)), W.bore_mat(), 'Body', uvw=0.2)
    it.part('BoltHandle', K.tube([(-0.016, -0.050, 0.096), (-0.040, -0.048, 0.094)], 0.0042, seg=16), m_rc,
            'Details', uvw=0.2)
    it.part('BoltKnob', Q.lathe_at([(0.0, -0.036), (0.0065, -0.038), (0.0075, -0.046), (0.0, -0.050)], axis='X',
                                   at=(0, -0.048, 0.094)), m_rc, 'Details', uvw=0.1)
    it.part('Selector', Q.side([(-0.150, 0.096), (0.030, 0.092), (0.034, 0.080), (-0.140, 0.086)], 0.0012, 0.002, 2),
            m_rc, 'Details', uvw=0.2)
    it.parts[-1].data.transform(K.T(-0.0185, 0, 0))
    W.guard_trigger(it, -0.062, -0.006, 0.058, 0.032, m=m_rc)
    # цевьё с прорезями, газовая трубка, ствол, мушка, пламегаситель
    hg = [(-0.200, 0.064), (-0.430, 0.068), (-0.446, 0.076), (-0.446, 0.112), (-0.430, 0.118), (-0.200, 0.120)]
    it.part('Handguard', Q.side(hg, 0.0215, 0.007, 4), m_hg, 'Body', uvw=1.4)
    it.part('HgRing', Q.side([(-0.446, 0.070), (-0.458, 0.070), (-0.458, 0.122), (-0.446, 0.122)], 0.020, 0.004, 2),
            m_rc, 'Body', uvw=0.2)
    it.part('GasTube', W.barrel(0.0075, -0.458, -0.560, BZ + 0.022, cap1=True), m_br, 'Body', uvw=0.4)
    it.part('GasBlock', Q.side([(-0.556, BZ - 0.014), (-0.580, BZ - 0.014), (-0.580, BZ + 0.032),
                                (-0.556, BZ + 0.032)], 0.012, 0.004, 3), m_br, 'Body', uvw=0.3)
    it.part('Barrel', W.barrel(0.0105, -0.446, -0.880, BZ), m_br, 'Body', uvw=1.0)
    it.part('SightBlock', Q.side([(-0.836, BZ - 0.010), (-0.866, BZ - 0.010), (-0.866, BZ + 0.018),
                                  (-0.836, BZ + 0.018)], 0.011, 0.003, 2), m_br, 'Body', uvw=0.2)
    W.front_sight(it, -0.851, BZ + 0.018, 0.016, m_br, ears=True)
    it.part('Flash', Q.lathe_at([(0.0120, -0.878), (0.0135, -0.884), (0.0135, -0.946), (0.0120, -0.952)], axis='Y',
                                at=(0, 0, BZ), cap0=False, cap1=False), m_fh, 'Body', uvw=0.5)
    W.crown(it, -0.952, BZ, 0.0120, 0.0065, m_br)
    # магазин на 10 — изогнутый, рыжий
    it.part('Mag', W.mag_box(-0.110, 0.060, -0.050, -0.040, 0.0120, curve=0.022), m_mag, 'mag', uvw=1.0)
    W.mag_base(it, -0.116, -0.056, -0.042, 0.0120, m_mag, 'mag', curve=0.022)
    # приклад с вырезом под большой палец: пистолетная шейка — часть приклада; щека; резиновый затыльник
    st = [(0.040, 0.112), (0.200, 0.112), (0.300, 0.124), (0.452, 0.136), (0.456, 0.120), (0.456, -0.036),
          (0.440, -0.044), (0.330, -0.010), (0.140, 0.030), (0.060, 0.010), (0.048, -0.040), (0.040, -0.056),
          (0.000, -0.056), (-0.004, -0.030), (0.002, 0.020), (-0.010, 0.058), (0.040, 0.058)]
    hole = [(0.066, 0.064), (0.236, 0.082), (0.228, 0.050), (0.150, 0.040), (0.076, 0.036)]
    it.part('Stock', Q.side(st, 0.0175, 0.006, 4, holes=[hole]), m_wd, 'Body', uvw=1.6)
    it.part('Cheek', Q.side([(0.250, 0.122), (0.400, 0.132), (0.396, 0.098), (0.256, 0.094)], 0.0050, 0.005, 3),
            W.polymer('CheekPad', '#5A4632', 138.0), 'Body', uvw=0.5)
    it.parts[-1].data.transform(K.T(0.0205, 0, 0))
    it.part('ButtPad', Q.side([(0.454, 0.140), (0.472, 0.138), (0.472, -0.040), (0.454, -0.040)], 0.0180, 0.004, 3),
            W.rubber_pad(), 'Body', uvw=0.5)
    # прицел: труба, объектив дрона в обломке белого корпуса
    W.scope(it, 0.040, -0.150, 0.152, 0.012, 0.020, 0.017, m_sc, rings=(0.000, -0.090), ring_base_z=0.112)
    it.part('Shell', opekun_shell(-0.150, 0.152), m_wh, 'Body', uvw=1.0)
    # сошки, сложенные под цевьём
    for sx in (-1, 1):
        it.part('BipodLeg', K.tube([(sx * 0.012, -0.470, 0.058), (sx * 0.013, -0.290, 0.054)], 0.0050, seg=16,
                                   up=(0, 0, 1)), m_rc, 'bipod', uvw=0.5)
        it.part('BipodFoot', Q.lathe_at([(0.0, -0.276), (0.0075, -0.278), (0.0075, -0.290), (0.0, -0.292)], axis='Y',
                                        at=(sx * 0.013, 0, 0.054)), W.rubber_pad(), 'bipod', uvw=0.1)
    it.part('BipodHub', K.box((0.036, 0.022, 0.014), 0.004, (0, -0.470, 0.062)), m_rc, 'bipod', uvw=0.3)
    a = W.swivel(it, 0.390, -0.024)
    b = W.swivel(it, -0.430, 0.064)
    W.sling(it, a, b, 0.11, m=W.strap('SlingOlive', '#5E6844'))
    it.empty('grip_r', (0, 0, 0))
    W.icon_view(it)
    it.empty('grip_l', (0, -0.320, 0.076))
    it.empty('muzzle', (0, -0.954, BZ), FWD)
    it.empty('eject', (-0.018, -0.060, 0.094))
    it.empty('stow', (-0.03, -0.20, 0.06), STOW_R)
    W.chunk(it, 1.25)                      # утолщение для изометрии (сечение × 1.25)
    return it


# ---------- gun_discharger ----------
def electrode_mask(nt, p):
    return maprange(nt, sepxyz(nt, p)[1], -0.600, -0.615, 0.0, 1.0)


def build_discharger(off):
    it = IT.Item('gun_discharger', off)
    it.node('Body')
    it.node('cell', (0, -0.070, 0.034))
    it.node('Details')
    BZ = 0.088
    m_al = W.parker('DischBody', '#4E5452', 141.0)
    m_dk = W.blued('DischDark', '#3E4652', 142.0)
    m_por = Q.plastic('Porcelain', '#F0EEE6', seed=143.0, gloss=0.8, extra=Q.spots('#C4C0B4', 0.5, 12.0, 143.0, 0.64))
    m_cuw = Q.metal('CoilCopper', '#C8743A', sat=0.0, gloss=0.6, seed=144.0, width=0.06, axis='Y',
                    extra=Q.turns('Y', 0.0045, '#4A220C', 0.6))
    m_cap = Q.plastic('CapBlue', '#2F5FA8', seed=145.0, gloss=0.6,
                      extra=stripe('X', -0.004, 0.004, '#E8E8E8'))
    m_alu = W.bright('CapTop', '#C8CCD0', 146.0)
    m_arc = Q.glow('DischargeArc', off='#B5703C', on='#B8E4FA', k=0.55, mask=electrode_mask)
    m_gr = W.polymer('DischGrip', '#383C42', 147.0)
    m_cab = W.tape('Cable', '#2A2C30', 'Y', 0.020, 148.0)
    m_bat = Q.plastic('BatYellow', '#E2B22A', seed=149.0, gloss=0.4, extra=stripe('Z', 0.020, 0.028, '#2A2C30'))
    # коробка с радиатором сверху
    rc = [(-0.150, 0.050), (0.044, 0.050), (0.054, 0.062), (0.054, 0.110), (0.040, 0.118), (-0.140, 0.118),
          (-0.150, 0.110)]
    it.part('Receiver', Q.side(rc, 0.0230, 0.006, 4), m_al, 'Body', uvw=1.4)
    for k in range(9):
        y = -0.130 + 0.020 * k
        it.part('Fin', W.sbox((0.040, 0.004, 0.020), (0, y, 0.126)), W.bright('FinAlu', '#B8BCC0', 150.0),
                'Body', uvw=0.15)
    # ствол-катушка: три медные обмотки между фарфоровыми шайбами
    it.part('Core', W.barrel(0.0150, -0.150, -0.560, BZ, cap1=True), m_dk, 'Body', uvw=1.0)
    for k in range(3):
        y0 = -0.170 - 0.125 * k
        it.part('Coil', Q.lathe_at([(0.0150, y0), (0.0255, y0 - 0.004), (0.0255, y0 - 0.096), (0.0150, y0 - 0.100)],
                                   axis='Y', at=(0, 0, BZ), cap0=False, cap1=False), m_cuw, 'Body', uvw=0.9)
    for k in range(4):
        y = -0.165 - 0.125 * k
        it.part('Washer', Q.lathe_at([(0.0150, y + 0.006), (0.032, y + 0.004), (0.032, y - 0.004),
                                      (0.0150, y - 0.006)], axis='Y', at=(0, 0, BZ), cap0=False, cap1=False), m_por,
                'Body', uvw=0.4)
    # изоляторы сверху (как на ЛЭП)
    for y in (-0.230, -0.355, -0.480):
        prof = [(0.008, BZ + 0.026)]
        z = BZ + 0.030
        for k in range(3):
            prof += [(0.020, z + 0.005), (0.009, z + 0.013)]
            z += 0.014
        prof += [(0.007, z + 0.003), (0.0, z + 0.005)]
        it.part('Insulator', Q.lathe_at(prof, at=(0, y, 0), cap0=True), m_por, 'Body', uvw=0.8)
    # банки конденсаторов по бокам
    for sx in (-1, 1):
        x = sx * 0.046
        it.part('Capacitor', Q.lathe_at([(0.0, -0.190), (0.016, -0.191), (0.017, -0.196), (0.017, -0.300),
                                         (0.016, -0.304), (0.0, -0.305)], axis='Y', at=(x, 0, BZ - 0.010)), m_cap,
                'Body', uvw=0.9)
        it.part('CapTop', Q.lathe_at([(0.0, -0.186), (0.0155, -0.187), (0.0168, -0.192)], axis='Y',
                                     at=(x, 0, BZ - 0.010), cap1=False), m_alu, 'Details', uvw=0.1)
        it.part('CapStrap', Q.cyl(0.0182, -0.236, -0.246, axis='Y', at=(x, 0, BZ - 0.010), cap0=False, cap1=False),
                m_dk, 'Details', uvw=0.1)
        # кабель от батареи к обмотке
        it.part('Cable', K.tube([(sx * 0.016, 0.000, 0.060), (sx * 0.032, -0.060, 0.056), (sx * 0.040, -0.150, 0.066),
                                 (sx * 0.032, -0.330, 0.076), (sx * 0.024, -0.420, 0.084)], 0.0048, seg=16), m_cab,
                'Details', uvw=0.4)
    # вилка электродов
    for sx in (-1, 1):
        it.part('Electrode', K.tube([(sx * 0.010, -0.555, BZ), (sx * 0.020, -0.580, BZ), (sx * 0.018, -0.615, BZ)],
                                    [0.0055, 0.0050, 0.0040], seg=16, up=(0, 0, 1)), m_arc, 'Body', uvw=0.5)
    it.part('Tip', Q.lathe_at([(0.0150, -0.556), (0.0190, -0.560), (0.0120, -0.572), (0.0, -0.574)], axis='Y',
                              at=(0, 0, BZ), cap0=False), m_por, 'Body', uvw=0.2)
    # приклад-рамка из трубок, затыльник
    st = [(0.044, 0.104), (0.360, 0.110), (0.364, -0.020), (0.320, -0.020), (0.060, 0.030)]
    hole = [(0.080, 0.090), (0.330, 0.094), (0.334, -0.002), (0.300, -0.002), (0.090, 0.046)]
    it.part('Stock', Q.side(st, 0.0110, 0.006, 4, holes=[hole]), m_dk, 'Body', uvw=1.3)
    it.part('ButtPad', Q.side([(0.360, 0.116), (0.378, 0.114), (0.378, -0.024), (0.360, -0.024)], 0.0160, 0.004, 3),
            W.rubber_pad(), 'Body', uvw=0.5)
    gp = W.grip_profile(-0.008, 0.032, 0.052, -0.060, 0.024)
    it.part('Grip', Q.side(gp, 0.0160, 0.006, 4), m_gr, 'Body', uvw=1.1)
    W.guard_trigger(it, -0.060, -0.010, 0.050, 0.032, m=m_dk)
    # батарейная кассета снизу
    it.part('CellBox', Q.side([(-0.126, 0.052), (-0.024, 0.052), (-0.028, 0.004), (-0.122, 0.004)], 0.0200, 0.005, 3),
            m_bat, 'cell', uvw=0.6)
    for k in range(3):
        it.part('CellCap', Q.cyl(0.0080, 0.004, -0.002, at=(0, -0.104 + 0.030 * k, 0)), m_por, 'cell', uvw=0.1)
    W.swivel(it, 0.300, -0.012)
    it.empty('grip_r', (0, 0, 0))
    W.icon_view(it)
    it.empty('grip_l', (0, -0.300, BZ - 0.030))
    it.empty('muzzle', (0, -0.616, BZ), FWD)
    it.empty('fx_arc', (0, -0.618, BZ), FWD)
    it.empty('stow', (-0.03, -0.15, 0.06), STOW_R)
    W.chunk(it, 1.25)                      # утолщение для изометрии (сечение × 1.25)
    return it


# ---------- gun_assault_rifle (буллпап) ----------
def build_assault_rifle(off):
    it = IT.Item('gun_assault_rifle', off)
    it.node('Body')
    it.node('mag', (0, 0.140, 0.040))
    it.node('Details')
    BZ = 0.100
    m_pl = W.polymer('AssaultShell', '#5E6450', 151.0)
    m_ti = W.titanium('AssaultTi', seed=152.0)
    m_dk = W.polymer('AssaultDark', '#33373D', 153.0)
    m_pc = Q.paracord('AssaultCord', '#EC7424', 'Z', 0.007, 154.0)
    m_eye = Q.glow('SensorEye', off='#203440', on='#9ED8F2', k=0.55, hi='#5A8AA0')
    m_wh = W.white_shell('AndroidWhite', '#DAD8D0', 155.0)
    # ложа: от затыльника (+Y) до коробки; снизу — рукоять и скоба на всю кисть
    body = [(0.360, 0.136), (0.364, 0.010), (0.340, -0.004), (0.200, 0.010), (0.194, 0.044), (0.052, 0.044),
            (0.050, -0.060), (0.040, -0.072), (-0.070, -0.072), (-0.084, -0.060), (-0.092, 0.040), (-0.120, 0.062),
            (-0.190, 0.072), (-0.200, 0.128), (-0.150, 0.140)]
    hole = [(0.000, 0.040), (-0.070, 0.040), (-0.078, 0.030), (-0.074, -0.054), (-0.064, -0.060), (-0.014, -0.060),
            (-0.012, -0.040), (0.000, -0.030)]
    it.part('Body', Q.side(body, 0.0250, 0.010, 6, holes=[hole]), m_pl, 'Body', uvw=1.6)
    gp = W.grip_profile(-0.004, 0.034, 0.044, -0.056, 0.018)
    it.part('Grip', Q.side(gp, 0.0170, 0.006, 4), m_dk, 'Body', uvw=0.9)
    it.part('Cheek', Q.side([(0.230, 0.136), (0.356, 0.136), (0.356, 0.152), (0.240, 0.150)], 0.0200, 0.005, 3),
            m_dk, 'Body', uvw=0.6)
    it.part('ButtPad', Q.side([(0.362, 0.140), (0.378, 0.138), (0.378, 0.004), (0.362, 0.006)], 0.0230, 0.004, 3),
            W.rubber_pad(), 'Body', uvw=0.5)
    it.part('Trigger', K.tube([(0, -0.036, 0.040), (0, -0.040, 0.028), (0, -0.036, 0.018), (0, -0.030, 0.016)],
                              0.0040, 0.0022, seg=16, up=(1, 0, 0)), m_dk, 'Details', uvw=0.2)
    it.part('Port', K.box((0.004, 0.060, 0.020), 0.002, (-0.0255, 0.090, 0.100)), W.bore_mat(), 'Body', uvw=0.1)
    it.part('Charger', K.box((0.020, 0.030, 0.010), 0.003, (-0.028, -0.120, 0.120)), m_ti, 'Details', uvw=0.2)
    it.part('Selector', Q.cyl(0.0060, -0.026, 0.026, axis='X', at=(0, 0.020, 0.064)), m_dk, 'Details', uvw=0.05)
    # ствол, пламегаситель
    it.part('Barrel', W.barrel(0.0120, -0.190, -0.420, BZ), m_ti, 'Body', uvw=1.0)
    it.part('GasRing', Q.cyl(0.0170, -0.250, -0.268, axis='Y', at=(0, 0, BZ)), m_ti, 'Body', uvw=0.2)
    fh = [(0.0120, -0.420), (0.0145, -0.424), (0.0145, -0.470), (0.0130, -0.476)]
    it.part('Flash', Q.lathe_at(fh, axis='Y', at=(0, 0, BZ), cap0=False, cap1=False), W.titanium(
        'AssaultFlash', seed=156.0, extra=slots(-0.428, -0.468, 0.022, BZ, 0.010, w=0.36)), 'Body', uvw=0.4)
    W.crown(it, -0.476, BZ, 0.0130, 0.0070, m_ti)
    # складная передняя рукоять в паракорде
    it.part('ForeMount', K.box((0.026, 0.044, 0.014), 0.004, (0, -0.300, BZ - 0.018)), m_dk, 'Body', uvw=0.2)
    it.part('Foregrip', Q.lathe_at([(0.0, BZ - 0.024), (0.0130, BZ - 0.026), (0.0140, BZ - 0.040),
                                    (0.0140, BZ - 0.100), (0.0160, BZ - 0.104), (0.0160, BZ - 0.112),
                                    (0.0, BZ - 0.114)], at=(0, -0.300, 0)), m_dk, 'Body', uvw=0.5)
    it.part('Cord', Q.lathe_at([(0.0140, BZ - 0.044), (0.0158, BZ - 0.046), (0.0158, BZ - 0.096),
                                (0.0140, BZ - 0.098)], at=(0, -0.300, 0), cap0=False, cap1=False), m_pc, 'Body',
            uvw=0.4)
    # магазин позади рукояти
    it.part('Mag', W.mag_box(0.104, 0.012, 0.164, -0.090, 0.0130, curve=0.020), m_dk, 'mag', uvw=1.0)
    W.mag_base(it, 0.098, 0.158, -0.092, 0.0130, m_dk, 'mag', curve=0.020)
    # планка и сенсорный блок андроида
    W.rail(it, -0.150, 0.110, 0.140, 0.020, m_ti)
    it.part('Sensor', K.box((0.040, 0.090, 0.036), 0.011, (0, -0.040, 0.168)), m_wh, 'Body', uvw=1.0)
    it.part('SensorBand', K.box((0.042, 0.012, 0.038), 0.004, (0, -0.002, 0.168)), m_dk, 'Body', uvw=0.1)
    it.part('EyeRim', Q.cyl(0.0170, -0.084, -0.092, axis='Y', at=(0, 0, 0.170)), m_dk, 'Body', uvw=0.2)
    it.part('Eye', K.disc(0.0140, -0.0925, 64, up=False, axis='Y', cx=0.170, cy=0.0), m_eye, 'Body', uvw=0.4,
            smooth=False)
    it.part('Antenna', K.tube([(0.012, 0.000, 0.186), (0.014, 0.010, 0.246)], 0.0025, seg=8), m_dk, 'Details',
            uvw=0.2)
    it.part('AntTip', geo.bm_ico(0.004, 2), Q.plastic('AntRed', '#D8402A', seed=157.0), 'Details', uvw=0.05)
    it.parts[-1].data.transform(K.T(0.014, 0.010, 0.248))
    W.swivel(it, 0.330, 0.000)
    it.empty('grip_r', (0, 0, 0))
    W.icon_view(it)
    it.empty('grip_l', (0, -0.300, 0.040))
    it.empty('muzzle', (0, -0.478, BZ), FWD)
    it.empty('eject', (-0.026, 0.090, 0.100))
    it.empty('stow', (-0.03, -0.05, 0.06), STOW_R)
    return it


# ---------- gun_ti_sniper ----------
def build_ti_sniper(off):
    it = IT.Item('gun_ti_sniper', off)
    it.node('Body')
    it.node('bolt', (-0.026, 0.010, 0.094))
    it.node('Details')
    BZ = 0.094
    m_ti = W.titanium('SniperTi', seed=161.0)
    m_gr = W.polymer('SniperGraphite', '#363A40', 162.0)
    m_bl = W.blued('SniperBarrel', '#3A4250', 163.0, extra=lambda nt, p, n, c: mixc(
        nt, fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'MULTIPLY', K.angle(nt, p, 'Y'),
                                                                                    3.0))), 0.86, 0.96, 0.0, 0.7),
                    K.band(nt, sepxyz(nt, p)[1], -0.900, -0.380, 0.004)), c, hx('#1A1E24')))   # долы
    m_pc = Q.paracord('SniperCord', '#EC7424', 'Y', 0.008, 164.0)
    # верхняя коробка — прямоугольная с окнами; нижняя — со шахтой магазина
    up = [(-0.360, 0.062), (0.040, 0.062), (0.050, 0.072), (0.050, 0.130), (0.040, 0.140), (-0.350, 0.140),
          (-0.360, 0.130)]
    win = [[(-0.250 - 0.034 * k, 0.078), (-0.228 - 0.034 * k, 0.078), (-0.228 - 0.034 * k, 0.122),
            (-0.250 - 0.034 * k, 0.122)] for k in range(3)]
    it.part('Upper', Q.side(up, 0.0270, 0.006, 4, holes=win), m_ti, 'Body', uvw=1.5)
    lo = [(-0.190, 0.066), (0.040, 0.066), (0.044, 0.040), (-0.020, 0.040), (-0.070, 0.050), (-0.186, 0.050)]
    it.part('Lower', Q.side(lo, 0.0220, 0.005, 4), m_gr, 'Body', uvw=1.0)
    it.part('Port', K.box((0.004, 0.064, 0.018), 0.002, (-0.0240, -0.050, 0.100)), W.bore_mat(), 'Body', uvw=0.2)
    for y in (-0.330, -0.120, 0.020):
        Q.bolt_pair(it, (0, y, 0.074), 'X', 0.0242, r=0.0042, h=0.002, seg=16)
    # приклад: прямая линия, щека в паракорде, затыльник, монопод
    st = [(0.040, 0.136), (0.440, 0.136), (0.446, 0.130), (0.446, -0.004), (0.420, -0.014), (0.300, 0.030),
          (0.120, 0.056), (0.050, 0.056)]
    it.part('Stock', Q.side(st, 0.0220, 0.007, 4, holes=[[(0.120, 0.112), (0.300, 0.112), (0.300, 0.060),
                                                          (0.140, 0.074)],
                                                         [(0.330, 0.112), (0.420, 0.112), (0.420, 0.016),
                                                          (0.340, 0.040)]]), m_ti, 'Body', uvw=1.4)
    it.part('Cheek', Q.lathe_at([(0.0225, 0.200), (0.0250, 0.204), (0.0250, 0.296), (0.0225, 0.300)], axis='Y',
                                at=(0, 0, 0.126), cap0=False, cap1=False), m_pc, 'Body', uvw=0.6)
    for p in it.parts[-1].data.vertices:
        p.co.z = 0.126 + (p.co.z - 0.126) * 0.7
    it.part('ButtPad', Q.side([(0.444, 0.142), (0.464, 0.140), (0.464, -0.010), (0.444, -0.008)], 0.0240, 0.004, 3),
            W.rubber_pad(), 'Body', uvw=0.5)
    it.part('Monopod', K.tube([(0, 0.380, 0.010), (0, 0.382, -0.090)], 0.0070, seg=16), m_gr, 'Body', uvw=0.3)
    it.part('MonoFoot', Q.lathe_at([(0.0, -0.090), (0.014, -0.090), (0.016, -0.096), (0.014, -0.102), (0.0, -0.102)],
                                   at=(0, 0.382, 0)), W.rubber_pad(), 'Body', uvw=0.2)
    gp = W.grip_profile(-0.008, 0.032, 0.046, -0.060, 0.024)
    it.part('Grip', Q.side(gp, 0.0165, 0.006, 4), m_gr, 'Body', uvw=1.1)
    W.guard_trigger(it, -0.064, -0.010, 0.044, 0.032, m=m_gr)
    it.part('Mag', W.mag_box(-0.180, 0.050, -0.086, -0.036, 0.0190, curve=0.0), m_gr, 'Body', uvw=0.7)
    W.mag_base(it, -0.182, -0.088, -0.040, 0.0190, m_ti, 'Body')
    # ствол с долами, двухкамерный тормоз-«стрела»
    it.part('Barrel', W.barrel(0.0190, -0.360, -1.000, BZ), m_bl, 'Body', uvw=1.3)
    br = [(-1.000, BZ - 0.022), (-1.012, BZ - 0.036), (-1.090, BZ - 0.036), (-1.116, BZ - 0.022),
          (-1.116, BZ + 0.022), (-1.090, BZ + 0.036), (-1.012, BZ + 0.036), (-1.000, BZ + 0.022)]
    bh = [[(-1.016, BZ - 0.024), (-1.046, BZ - 0.024), (-1.046, BZ + 0.024), (-1.016, BZ + 0.024)],
          [(-1.058, BZ - 0.024), (-1.088, BZ - 0.024), (-1.088, BZ + 0.024), (-1.058, BZ + 0.024)]]
    it.part('Brake', Q.side(br, 0.0380, 0.005, 3, holes=bh), m_ti, 'Body', uvw=0.8)
    it.part('BrakeCore', W.barrel(0.0190, -1.000, -1.112, BZ, cap0=False), m_bl, 'Body', uvw=0.3)
    W.crown(it, -1.117, BZ, 0.0190, 0.0090, m_ti)
    # сошки раскрыты вниз-вперёд и ручка для переноски
    it.part('BipodHub', K.box((0.050, 0.030, 0.022), 0.005, (0, -0.340, 0.058)), m_ti, 'Body', uvw=0.2)
    for sx in (-1, 1):
        it.part('BipodLeg', K.tube([(sx * 0.018, -0.344, 0.052), (sx * 0.042, -0.380, -0.020),
                                    (sx * 0.062, -0.410, -0.110)], 0.0070, seg=16, up=(0, 0, 1)), m_gr, 'Body',
                uvw=0.5)
        it.part('BipodFoot', Q.lathe_at([(0.0, -0.126), (0.013, -0.124), (0.015, -0.116), (0.009, -0.108)],
                                        at=(sx * 0.063, -0.411, 0)), W.rubber_pad(), 'Body', uvw=0.1)
    it.part('Carry', K.tube([(0, -0.330, 0.140), (0, -0.320, 0.168), (0, -0.230, 0.168), (0, -0.220, 0.140)],
                            0.0060, seg=16, up=(1, 0, 0)), m_gr, 'Body', uvw=0.3)
    # большой прицел на планке
    W.rail(it, -0.160, 0.040, 0.140, 0.024, m_ti)
    SZ = 0.196
    W.scope(it, 0.100, -0.250, SZ, 0.019, 0.040, 0.026, m_gr, rings=(-0.010, -0.140), ring_base_z=0.146)
    for y0, r, sgn in ((-0.250, 0.0425, -1), (0.100, 0.0285, 1)):     # откинутые крышки объектива и окуляра
        cup = W._ORIG['lathe']([(0.0, 0.0), (r, 0.0), (r, 0.010)], 64, 'Y', None, None, True, False)
        if sgn < 0:
            IT.xf(cup, K.rot('X', 180))
        IT.xf(cup, K.T(0, y0 + sgn * 0.002, SZ + r) @ K.rot('X', sgn * 105) @ K.T(0, 0, -r))
        it.part('LensCap', cup, Q.plastic('CapOrange', '#E07A2A', seed=165.0), 'Details', uvw=0.2)
    it.part('CheekRiser', Q.side([(0.190, 0.136), (0.340, 0.136), (0.336, 0.160), (0.200, 0.158)], 0.0170, 0.005, 3),
            m_gr, 'Body', uvw=0.5)
    # рукоять затвора
    it.part('BoltHandle', K.tube([(-0.024, 0.010, 0.096), (-0.052, 0.022, 0.084)], 0.0045, seg=16), m_ti, 'bolt',
            uvw=0.2)
    it.part('BoltKnob', geo.bm_ico(0.0125, 3), m_gr, 'bolt', uvw=0.2)
    it.parts[-1].data.transform(K.T(-0.058, 0.024, 0.080))
    a = W.swivel(it, 0.400, -0.008)
    W.swivel(it, -0.330, 0.050)
    it.empty('grip_r', (0, 0, 0))
    W.icon_view(it)
    it.empty('grip_l', (0, -0.400, BZ - 0.030))
    it.empty('muzzle', (0, -1.119, BZ), FWD)
    it.empty('eject', (-0.024, -0.050, 0.100))
    it.empty('stow', (-0.03, -0.30, 0.06), STOW_R)
    W.chunk(it, 1.25)                      # утолщение для изометрии (сечение × 1.25)
    return it


# ---------- gun_railgun ----------
RG_Y = [-0.200 - 0.095 * k for k in range(8)]      # кольца: от казны к дулу (ring_1 — первое к казне)


def build_railgun(off):
    it = IT.Item('gun_railgun', off)
    it.node('Body')
    it.node('cell', (0, 0.040, 0.030))
    for k, y in enumerate(RG_Y):
        it.node('ring_%d' % (k + 1), (0, y, 0.092))
    it.node('Details')
    RZ = 0.092
    m_ti = W.titanium('RailTi', seed=171.0)
    m_ol = Q.paint('Olive', '#66744A', seed=172.0)
    m_gr = W.polymer('RailGraphite', '#363A40', 173.0)
    m_au = Q.gold()
    m_ring = Q.glow('RailRing', off='#C6CAD0', on='#CFEAFA', k=0.55, gloss=0.9)
    m_cab = W.tape('RailCable', '#2A2C30', 'Y', 0.018, 174.0)
    m_ins = Q.plastic('RailIns', '#EDEBE4', seed=175.0)
    rail = [(-0.080, RZ - 0.020), (-0.960, RZ - 0.018), (-0.970, RZ - 0.008), (-0.970, RZ + 0.010),
            (-0.960, RZ + 0.020), (-0.080, RZ + 0.020)]
    rh = [[(-0.150 - 0.095 * k - 0.030, RZ - 0.009), (-0.150 - 0.095 * k + 0.000, RZ - 0.009),
           (-0.150 - 0.095 * k + 0.000, RZ + 0.009), (-0.150 - 0.095 * k - 0.030, RZ + 0.009)] for k in range(8)]
    for sx in (-1, 1):
        r = Q.side(rail, 0.0075, 0.002, 1, holes=rh)
        IT.xf(r, K.T(sx * 0.022, 0, 0))
        it.part('Rail', r, m_ti, 'Body', uvw=1.5)
        it.part('RailIns', K.box((0.004, 0.880, 0.010), 0.0015, (sx * 0.0128, -0.520, RZ)), m_ins, 'Body', uvw=0.6)
        for y in (-0.120, -0.940):
            it.part('Contact', K.box((0.006, 0.030, 0.024), 0.002, (sx * 0.032, y, RZ)), m_au, 'Details', uvw=0.2)
    for y in (-0.110, -0.530, -0.955):
        it.part('Yoke', K.box((0.068, 0.024, 0.014), 0.004, (0, y, RZ - 0.028)), m_gr, 'Body', uvw=0.3)
    for k, y in enumerate(RG_Y):
        it.part('Ring', Q.lathe_at([(0.034, y + 0.009), (0.047, y + 0.009), (0.047, y - 0.009), (0.034, y - 0.009),
                                    (0.034, y + 0.009)], axis='Y', at=(0, 0, RZ),
                                   cap0=False, cap1=False), m_ring, 'ring_%d' % (k + 1), uvw=0.6)
    # блок военного процессора с рёбрами, разъём, силовые кабели к рельсам
    it.part('Proc', K.box((0.072, 0.180, 0.090), 0.010, (0, 0.000, 0.092)), m_ol, 'Body', uvw=1.3)
    it.part('ProcPlate', K.box((0.0735, 0.060, 0.030), 0.003, (0, 0.040, 0.100)),
            Q.plastic('ProcPlate', '#E2DED2', seed=176.0, extra=stripe('Z', 0.092, 0.100, '#C8402A')), 'Details',
            uvw=0.2)
    for k in range(5):
        it.part('Fin', K.box((0.080, 0.006, 0.030), 0.0015, (0, -0.070 + 0.035 * k, 0.150)),
                W.bright('RailFin', '#B6BABE', 177.0), 'Body', uvw=0.2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            Q.hexbolt(it, (sx * 0.037, sy * 0.075, 0.120), 'X', r=0.0050, h=0.003, seg=6)
        it.part('Cable', K.tube([(sx * 0.030, -0.090, 0.064), (sx * 0.046, -0.120, 0.060), (sx * 0.046, -0.170, 0.072),
                                 (sx * 0.034, -0.200, RZ - 0.018)], 0.0060, seg=16), m_cab, 'Details', uvw=0.3)
    it.part('Stock', Q.side([(0.090, 0.124), (0.540, 0.124), (0.544, -0.022), (0.500, -0.022), (0.100, 0.044)],
                            0.0150, 0.006, 4, holes=[[(0.140, 0.100), (0.490, 0.100), (0.494, 0.010), (0.470, 0.010),
                                                      (0.150, 0.066)]]), m_ti, 'Body', uvw=1.3)
    it.part('ButtPad', Q.side([(0.540, 0.130), (0.558, 0.128), (0.558, -0.026), (0.540, -0.026)], 0.0170, 0.004, 3),
            W.rubber_pad(), 'Body', uvw=0.5)
    gp = W.grip_profile(-0.008, 0.032, 0.048, -0.062, 0.024)
    it.part('Grip', Q.side(gp, 0.0165, 0.006, 4), m_gr, 'Body', uvw=1.1)
    W.guard_trigger(it, -0.064, -0.010, 0.046, 0.032, m=m_ti)
    it.part('CellBox', Q.side([(0.010, 0.048), (0.090, 0.048), (0.086, 0.010), (0.014, 0.010)], 0.0210, 0.004, 3),
            m_gr, 'cell', uvw=0.5)
    it.part('CellStripe', K.box((0.0425, 0.010, 0.020), 0.002, (0, 0.050, 0.030)),
            Q.glow('CellCharge', off='#30403F', on='#CFEAFA', k=0.55), 'cell', uvw=0.1)
    it.part('Foregrip', Q.lathe_at([(0.0, RZ - 0.034), (0.0130, RZ - 0.036), (0.0140, RZ - 0.050),
                                    (0.0140, RZ - 0.104), (0.0160, RZ - 0.108), (0.0160, RZ - 0.116),
                                    (0.0, RZ - 0.118)], at=(0, -0.530, 0)), m_gr, 'Body', uvw=0.5)
    W.swivel(it, 0.400, -0.010)
    it.empty('grip_r', (0, 0, 0))
    W.icon_view(it)
    it.empty('grip_l', (0, -0.530, RZ - 0.076))
    it.empty('muzzle', (0, -0.972, RZ), FWD)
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


def bullet(it, x, y, z, m_case, m_tip, nd='Body', r=0.0070, l=0.034, tip=0.015, axis='Z'):
    """патрон, видна верхняя часть (гильза + пуля); 32 сегмента: диаметр 14 мм, на значке — точка"""
    prof = [(0.0, z), (r, z), (r, z + l - tip), (r * 0.92, z + l - tip * 0.75), (r * 0.62, z + l - tip * 0.3),
            (0.0, z + l)]
    bm = W._ORIG['lathe'](prof, 24, axis, [0, 0, 1, 1, 1], None, True, False)
    IT.xf(bm, K.T(x, y, 0) if axis == 'Z' else K.T(0, y, z))
    return it.part('Round', bm, [m_case, m_tip], nd, uvw=0.4)


def build_ammo_ap(off):
    global IMG_STENCIL
    IMG_STENCIL = IMG_STENCIL or stencil_img()
    it = IT.Item('ammo_ap', off)
    W_, D, H = 0.180, 0.100, 0.105
    it.node('Body')
    it.node('lid', (0, D / 2 - 0.004, H))
    it.node('Details')
    m_zn = W.parker('ZincBox', '#5E6A52', 181.0, extra=lambda nt, p, n, c: IT.decal(
        nt, c, IMG_STENCIL, p, (-0.075, -D / 2 - 0.01, 0.025), (1, 0, 0), (0, 0, 1), 0.150, 0.075,
        normal_axis=(1, -1), facing=0.3))
    m_lid = W.parker('ZincLid', '#5C6654', 182.0)
    m_br = Q.brass('CaseBrass')
    m_tip = Q.metal('ApTip', '#1C2230', sat=0.3, gloss=0.6, extra=Q.spots('#2E4A86', 0.7, 30.0, 4.0, 0.5))
    it.part('Box', K.box((W_, D, H), 0.008, (0, 0, H / 2)), m_zn, 'Body', uvw=1.4)
    for sx in (-1, 1):
        it.part('Rib', K.box((0.004, D * 0.7, H * 0.6), 0.0015, (sx * (W_ / 2 + 0.002), 0, H * 0.45)), m_zn, 'Body',
                uvw=0.3)
    it.part('Tray', K.box((W_ - 0.012, D - 0.012, 0.004), 0.0015, (0, 0, H - 0.012)), W.bore_mat(), 'Body', uvw=0.3)
    for k in range(5):
        for j in range(2):
            bullet(it, -0.064 + 0.032 * k, -0.018 + 0.030 * j, H - 0.020, m_br, m_tip)
    # крышка на петле сзади, приоткрыта на 60°; ручка и защёлка
    lid = K.box((W_ + 0.006, D + 0.004, 0.014), 0.005, (0, 0, 0.007))
    IT.xf(lid, K.T(0, D / 2 - 0.004, H) @ K.rot('X', -60) @ K.T(0, -(D / 2 - 0.004), 0))
    it.part('Lid', lid, m_lid, 'lid', uvw=1.0)
    hd = K.tube([(-0.040, 0.0, 0.012), (-0.034, 0.0, 0.030), (0.034, 0.0, 0.030), (0.040, 0.0, 0.012)],
                0.0045, seg=16, up=(0, 1, 0))
    IT.xf(hd, K.T(0, D / 2 - 0.004, H) @ K.rot('X', -60) @ K.T(0, -(D / 2 - 0.004), 0))
    it.part('Handle', hd, W.blued('HandleSteel', '#3E4652', 183.0), 'lid', uvw=0.3)
    it.part('Latch', K.box((0.024, 0.008, 0.030), 0.003, (0, -D / 2 - 0.003, H - 0.014)), W.bright('LatchSteel'),
            'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, H / 2))
    K.icon_view(it)
    return it


def build_ammo_w(off):
    it = IT.Item('ammo_w', off)
    W_, D, H = 0.200, 0.080, 0.050
    it.node('Body')
    it.node('lid', (0, D / 2, H))
    it.node('Details')
    m_gr = W.polymer('PenalGraphite', '#3C4046', 191.0, extra=lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', maprange(
        nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', sepxyz(nt, p)[0], 0.016)), 0.5)),
        0.30, 0.40, 0.0, 0.6), maprange(nt, fm(nt, 'ABSOLUTE', sepxyz(nt, p)[1]), 0.036, 0.040, 0.0, 1.0)), c,
        hx('#1A1C20')))
    m_foam = Q.cloth('Foam', '#D8D4C6', seed=192.0)
    m_case = W.bright('WCase', '#A8ACB0', 193.0, axis='X')
    m_w = Q.tungsten('WCore')
    m_y = Q.plastic('WLabel', '#E2B22A', seed=194.0)
    it.part('Case', K.box((W_, D, H), 0.006, (0, 0, H / 2)), m_gr, 'Body', uvw=1.2)
    it.part('Label', K.box((0.080, 0.002, 0.020), 0.0008, (0.040, -D / 2 - 0.0008, H * 0.5)), m_y, 'Details',
            uvw=0.2)
    it.part('Foam', K.box((W_ - 0.016, D - 0.014, 0.006), 0.002, (0, 0, H - 0.004)), m_foam, 'Body', uvw=0.8)
    for k in range(3):                      # три патрона в ячейках пены (утоплены наполовину)
        prof = [(0.0, 0.0), (0.0085, 0.0), (0.0085, 0.10), (0.0080, 0.112), (0.0050, 0.130), (0.0, 0.142)]
        rb = W._ORIG['lathe'](prof, 32, 'X', [0, 0, 1, 1, 1], None, True, False)
        IT.xf(rb, K.T(-0.072, -0.022 + 0.022 * k, H - 0.002))
        it.part('Round', rb, [m_case, m_w], 'Body', uvw=0.4)
    lid = K.box((W_, 0.012, D), 0.005, (0, D / 2 + 0.006, H + D / 2))
    it.part('Lid', lid, m_gr, 'lid', uvw=1.0)
    it.part('LidFoam', K.box((W_ - 0.016, 0.004, D - 0.014), 0.0015, (0, D / 2 - 0.001, H + D / 2)), m_foam, 'lid',
            uvw=0.6)
    for sx in (-1, 1):
        it.part('Latch', K.box((0.016, 0.008, 0.018), 0.002, (sx * 0.060, -D / 2 - 0.003, H - 0.010)),
                W.bright('LatchSteel'), 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, H / 2))
    return it


def build_ammo_cell(off):
    it = IT.Item('ammo_cell', off)
    W_, D, H = 0.140, 0.060, 0.100
    it.node('Body')
    it.node('Details')
    m_hold = W.polymer('CellHolder', '#383C42', 195.0)
    m_cell = Q.plastic('CellWhite', '#ECEBE6', seed=196.0, gloss=0.5, extra=stripe('Z', 0.070, 0.078, '#2F8FD0'))
    m_strip = Q.glow('CellCharge', off='#30403F', on='#CFEAFA', k=0.55)
    m_cap = W.bright('CellCap', '#C4C8CC', 197.0, axis='Z')
    it.part('Base', K.box((W_, D, 0.022), 0.005, (0, 0, 0.011)), m_hold, 'Body', uvw=0.8)
    it.part('Top', K.box((W_, D, 0.016), 0.005, (0, 0, H - 0.008)), m_hold, 'Body', uvw=0.8)
    for sx in (-1, 1):
        it.part('Side', K.box((0.012, D, H), 0.004, (sx * (W_ / 2 - 0.006), 0, H / 2)), m_hold, 'Body', uvw=0.6)
    for k in range(5):
        x = -0.048 + 0.024 * k
        it.part('Cell', Q.lathe_at([(0.0105, 0.022), (0.0105, H - 0.022), (0.0080, H - 0.020), (0.0080, H - 0.016),
                                    (0.0, H - 0.016)], at=(x, 0, 0), mats=[0, 1, 1, 1], cap0=False), [m_cell, m_cap],
                'Body', uvw=0.6)
        it.part('Strip', W.sbox((0.006, 0.004, 0.040), (x, -0.0122, 0.048)), m_strip, 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, H / 2))
    K.icon_view(it)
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

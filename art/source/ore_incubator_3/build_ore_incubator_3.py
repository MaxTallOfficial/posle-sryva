# Рудный инкубатор ур. 3 — ore_incubator_3 (Каталог 2.6): своя выдуманная вещь, эпоха «ладно» (военная техника).
# 6 автоклавов — горизонтальные цилиндры из тёмного титанового сплава (шлифовка по кругу, сине-фиолетовый отлив) с
# круглыми дверцами на шести струбцинах; в окошках дверец — холодный белый свет (Inc3Glow). Два ряда по три: задний поднят
# на стальную эстакаду, чтобы все дверцы смотрели на игровую камеру (число ячеек — 6 — видно издалека: ряд цилиндров).
# Внутри каждого автоклава — светлая камера и друза-«ёж» из игл (crystal_k, видна при открытой дверце).
# По бокам спереди — два шкафа военных процессоров цвета оливы с рёбрами радиаторов, трафаретом и огоньками (рецепт:
# 4 военных процессора, 20 титанового сплава); сверху — общий коллектор со штурвалами и сбросной трубой до 3,5 м.
# Площадка 5 × 4 м → 3 × 3 клетки (4,5 × 4,5 м), как у ур. 1–2. Фасад — юг (−Y). Высота 3,5 м.
# Круг качества 2026-12-07: K.hq() + K2.install_hq() + плитки PAL_P2_T (шлифованный титан, прокат с окалиной, литой
# бетон, оцинковка); круглое 64 (мелочь 32/16); выгрузка 2048/1024.
# Тона: тёмный титан с отливом / олива шкафов / холодный белый свет в окошках дверец.
# Подвижное: door_1…6 (дверца на петле слева, ось Z; открыть — поворот −70°, ДОГОВОР: не больше 70°, иначе лист
# ложится на соседей и шкаф), crystal_1…6 (рост в 3 ступени — масштаб узла
# 0,35 / 0,7 / 1), огоньки шкафов Inc3Led мигают — «идёт работа» вместе с дыханием Inc3Glow и вентиляторами fan_w, fan_e
# (крутятся вокруг своей оси Z); пустышки cell_1…6, use, bubble, ready.
#
# Приёмка 2026-12-12: цилиндры в один ряд на блочном цоколе (дверцы — на верхних петлях), труба-коллектор и эстакада
# убраны; сзади стойка 5 × 2 литиевых батарей и 4 шкафа, по торцам ряда тумбы с вентиляторами.
# Пересборка с выгрузкой: art/source/tripo/ore_incubator_3_fix.py
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/ore_incubator_3/build_ore_incubator_3.py        (→ ore_incubator_3.blend)
#   art/source/lib/brun.sh art/source/ore_incubator_3/export_ore_incubator_3.py       (→ art/export/ore_incubator_3.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/ore_incubator_3.glb cells=3x3 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/ore_incubator_3.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'p2c_kit', 'inc_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'garage_1'))
sys.path.insert(0, os.path.join(HERE, '..', 'ore_incubator_1'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT
from lib.nodes import hx, fm, mixc, maprange, sepxyz, combxyz, noise, vm, world_normal
import p2c_kit as C
import inc_kit as I

K.reset()
K.hq()                       # круг качества: круглое 64, фаски 2 сегмента
K2.install_hq()             # + фактуры круга качества и плитки PAL_P2_T
B = K.Building('ore_incubator_3', cells=(3, 3))

# ---------- размеры ----------
SZ = 0.12                                       # верх плиты
R, L = 0.45, 1.5                                # автоклав в своих осях; на место ставится сжатым на KX (поперёк) и KY (вдоль)
KX, KY = 0.6, 0.9
XS = (-1.55, -0.93, -0.31, 0.31, 0.93, 1.55)     # приёмка 2026-12-12: шесть в один ряд
PZ = 0.30                                       # высота блочного цоколя
ROWS = ((-0.66, SZ + PZ + 0.6 * KX),)            # (середина по Y, высота оси)
ENDX = 2.06                                     # тумбы с вентиляторами по торцам ряда

# ---------- палитра ----------
K.PAL['slab_c'] = ('concrete_poured', '#A5A29A', 0.2, 2.1, dict(under='#8C8982', fade='#B0ADA5'), dict(contrast=0.95))
K.PAL['ti_y'] = ('titanium_brushed', '#555663', 0.35, 2.6, dict(under='#8A8AA6', fade='#5A5A6A'), dict(contrast=0.6, along='X', bump=0.06))
K.PAL['ti_d'] = ('titanium_brushed', '#5E5F70', 0.45, 2.2, dict(under='#9C9CB4', fade='#686A7A'), dict(contrast=0.6, along='X', bump=0.06))
for k_, ax in (('steel_mx', 'X'), ('steel_my', 'Y'), ('steel_mz', 'Z')):
    K.PAL[k_] = ('steel_millscale', '#525B64', 0.3, 1.1, dict(under='#5A4636', fade='#5E6870'), dict(contrast=0.75, along=ax, bump=0.1))
K.PAL['zinc'] = ('zinc_galvanized', '#AEB4B8', 0.1, 0.9, dict(under='#8E9498', fade='#C0C5C8'), dict(contrast=0.45, bump=0.06))
K.PAL['olive'] = ('paint_khaki_chipped', '#66713F', 0.2, 1.3, dict(under='#3F4530', fade='#747F4E'), dict(contrast=0.9, along='Z'))
K.PAL['chamber'] = ('titanium_brushed', '#3B4049', 0.2, 1.4, dict(under='#2C3037', fade='#444A54'), dict(contrast=0.5, bump=0.05))


WELDS = [yc + KY * y for yc, zc in ROWS for y in (0.02, L / 2 - 0.21)]
STRAPS = [yc + KY * y for yc, zc in ROWS for y in (-L / 2 + 0.36, L / 2 - 0.4)]


def temper(nt, p, n, c):
    """титан: шлифовка по кругу, у кольцевых швов — цвета побежалости (соломенный, фиолетовый, синий), сам шов светлый"""
    x, y, z = sepxyz(nt, p)
    c = C._mulk(nt, c, maprange(nt, noise(nt, p, 30.0, 2.0, (1.0, 2.0, 3.0), stretch=(0.03, 1.0, 0.03)), 0.3, 0.7, 0.86, 1.14))
    d = None
    for yw in WELDS:
        k = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', y, yw))
        d = k if d is None else fm(nt, 'MINIMUM', d, k)
    d = fm(nt, 'ADD', d, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 5.0, 2.0, (4.0, 1.0, 2.0)), 0.5), 0.02))
    for r0, r1, col, amt in ((0.04, 0.17, '#4C6AA4', 0.55), (0.025, 0.075, '#74589A', 0.5), (0.01, 0.034, '#A8875A', 0.5)):
        c = mixc(nt, maprange(nt, d, r0, r1, amt, 0.0), c, hx(col))
    return mixc(nt, maprange(nt, d, 0.007, 0.012, 0.8, 0.0), c, hx('#A9ACB8'))


def straps(nt, p, n, c):
    """хомуты на седлах: тёмная стальная полоса с тенью по краям — в текстуре"""
    y = sepxyz(nt, p)[1]
    d = None
    for yw in STRAPS:
        k = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', y, yw))
        d = k if d is None else fm(nt, 'MINIMUM', d, k)
    c = mixc(nt, maprange(nt, d, 0.05, 0.056, 0.75, 0.0), c, hx('#15171B'))
    return mixc(nt, maprange(nt, d, 0.04, 0.043, 1.0, 0.0), c, hx('#8B929B'))


def stencil(nt, p, n, c):
    """трафарет на лицевой стороне шкафов: белые полосы-строки и штриховой код"""
    c0 = c
    for s, cx in ((-1, -ENDX), (1, ENDX)):
        for a0, a1, b0, b1 in ((-0.13, 0.13, 0.62, 0.645), (-0.13, 0.05, 0.57, 0.59), (-0.13, 0.09, 0.525, 0.545), (-0.13, -0.02, 0.68, 0.76), (0.01, 0.035, 0.68, 0.76), (0.06, 0.085, 0.68, 0.76), (0.105, 0.13, 0.68, 0.76)):
            c = C.paint_rect('x', 'z', cx + a0, cx + a1, b0, b1, '#E4E2D4', 0.85, wear=0.4, seed=s)(nt, p, n, c)
    return mixc(nt, fm(nt, 'LESS_THAN', sepxyz(nt, world_normal(nt))[1], -0.7), c0, c)


m = {}
m['slab'] = K2.mat_x('slab_c', name='B_slab', dirt=0.3, z=(0.0, 0.1), extra=K2.chain(
    *[C.paint_rect('x', 'y', -2.0, 2.0, y0, y1, '#D9A92A', 0.85, wear=0.7) for y0, y1 in ((-1.72, -1.64),)]))
m['ti'] = K2.mat_x('ti_y', name='B_ti_shell', dirt=0.0, fade=0.0, extra=K2.chain(temper, straps, K2.sheen('#D4D8E6', 0.35, 0.84, 0.98)), spec=dict(lo=0.2, hi=2.5))
m['ti_d'] = K2.mat_x('ti_d', name='B_ti_door', dirt=0.0, fade=0.0, edge_thr=0.5, extra=K2.sheen('#D6DAE8', 0.4, 0.6, 0.95), spec=dict(hi=2.5))
def ribs(nt, p, n, c):
    """нутро камеры: тёмная сталь, светлые кольцевые рёбра через 0,16 м (по длине автоклава)"""
    f = fm(nt, 'FRACT', fm(nt, 'DIVIDE', sepxyz(nt, p)[1], 0.16))
    k = fm(nt, 'MULTIPLY', maprange(nt, f, 0.0, 0.03, 0.0, 1.0), maprange(nt, f, 0.13, 0.16, 1.0, 0.0))
    return mixc(nt, fm(nt, 'MULTIPLY', k, 0.85), c, hx('#6E7682'))


m['chamber'] = K2.mat_x('chamber', name='B_chamber', dirt=0.0, fade=0.0, extra=ribs)
for ax in 'xyz':
    m['steel_' + ax] = K2.mat_x('steel_m' + ax, name='B_steel_' + ax, dirt=0.3, z=(SZ, SZ + 0.3))
m['zinc'] = K2.mat_x('zinc', name='B_zinc', dirt=0.0, extra=K2.sheen('#F4F7F8', 0.35, 0.75, 0.96))
m['olive'] = K2.mat_x('olive', name='B_cab_olive', dirt=0.4, z=(SZ, SZ + 0.35), extra=stencil, spec=dict(keep=(0.03, 0.03)))
m['ore'] = I.crystal_neutral(seed=5.0)          # IncCrystal: игра красит под руду
m['copper'] = K2.mat_x('copper', name='B_copper', dirt=0.0)
K.PAL['batw'] = ('tin_plate', '#E9E3D2', 0.1, 2.6, dict(under='#C8C2B0', fade='#F0EADA'), dict(contrast=0.3))   # корпус bat_lithium
m['bat'] = K2.mat_x('batw', name='B_bat', dirt=0.0)
for k_ in ('rubber', 'graphite'):
    m[k_] = K2.mat_x(k_, dirt=0.0)


def window(nt, p):
    """окошко дверцы: белый холодный свет, за стеклом темнеют иглы друзы"""
    f = noise(nt, p, 15.0, 1.0, (1.0, 4.0, 2.0), stretch=(1.0, 1.0, 0.25))
    z = sepxyz(nt, p)[2]
    low = None
    for yc, zc in ROWS:                                     # друза стоит внизу камеры: верх окошка чистый
        k = fm(nt, 'MULTIPLY', maprange(nt, z, zc - 0.02, zc + 0.12, 1.0, 0.0), maprange(nt, z, zc - 0.3, zc - 0.29, 0.0, 1.0))
        low = k if low is None else fm(nt, 'MAXIMUM', low, k)
    return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, f, 0.47, 0.53, 0.0, 0.9), low), (0.25, 0.31, 0.35, 1), (0.05, 0.085, 0.13, 1))


m['glow'] = C.glow_mat('Inc3Glow', window, base='#7E919E')


def back_light(nt, p):
    """холодный белый диск-светильник на задней стенке камеры: видно при открытой дверце и ночью"""
    k = None
    for yc_, zc_ in ROWS:
        for x_ in XS:
            d = vm(nt, 'DISTANCE', vm(nt, 'MULTIPLY', p, (1.0, 0.0, 1.0)), (x_, 0.0, zc_))
            q = maprange(nt, d, 0.05, 0.22, 1.0, 0.12)
            k = q if k is None else fm(nt, 'MAXIMUM', k, q)
    return mixc(nt, k, (0.04, 0.06, 0.08, 1), (0.33, 0.36, 0.38, 1))


m['glow_back'] = C.glow_mat('Inc3Glow.back', back_light, base='#C8D4DC')


def chamber_light(nt, p):
    """нутро камеры видно сверху только полом и нижними боками: тёмная сталь с кольцевыми рёбрами, холодный отсвет
    сильнее к дальнему светильнику и две белые светодиодные полосы вдоль нижних боков"""
    x, y, z = sepxyz(nt, p)
    rib = fm(nt, 'FRACT', fm(nt, 'DIVIDE', y, 0.16))
    rib = fm(nt, 'MULTIPLY', maprange(nt, rib, 0.0, 0.03, 0.0, 1.0), maprange(nt, rib, 0.13, 0.16, 1.0, 0.0))
    t = None
    led = None
    for yc_, zc_ in ROWS:
        yf_, yb_ = yc_ - KY * L / 2, yc_ + KY * (L / 2 - 0.42)
        inside = fm(nt, 'MULTIPLY', maprange(nt, y, yf_ - 0.01, yf_, 0.0, 1.0), maprange(nt, y, yb_, yb_ + 0.01, 1.0, 0.0))
        q = fm(nt, 'MULTIPLY', maprange(nt, y, yf_, yb_, 0.25, 1.0), inside)
        t = q if t is None else fm(nt, 'MAXIMUM', t, q)
        dz = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, zc_ - 0.25 * KX))
        ln = fm(nt, 'MULTIPLY', maprange(nt, dz, 0.012, 0.022, 1.0, 0.0), inside)
        led = ln if led is None else fm(nt, 'MAXIMUM', led, ln)
    c = mixc(nt, t, (0.004, 0.005, 0.008, 1), (0.03, 0.038, 0.048, 1))           # ×3 в игре: тёмная сталь, к светильнику светлее
    c = mixc(nt, fm(nt, 'MULTIPLY', rib, 0.7), c, (0.004, 0.005, 0.007, 1))
    return mixc(nt, led, c, (0.36, 0.39, 0.42, 1))


m['glow_cham'] = C.glow_mat('Inc3Glow.cham', chamber_light, base='#1E2127')


def leds(nt, p):
    """табло шкафа: восемь огоньков 4 × 2 на тёмной планке, два погасли"""
    x, y, z = sepxyz(nt, p)
    k = None
    for cx, cyc in ((-ENDX, 0), (ENDX, 1)):
        for i in range(2):
            for j in range(4):
                if (i, j, cyc) in ((1, 2, 0), (0, 1, 1)):
                    continue
                d = fm(nt, 'MAXIMUM', fm(nt, 'MULTIPLY', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, cx - 0.12 + 0.08 * j)), 0.72), fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, SZ + 0.86 - 0.07 * i)))
                q = fm(nt, 'LESS_THAN', d, 0.019)
                k = q if k is None else fm(nt, 'MAXIMUM', k, q)
    return mixc(nt, k, (0.0, 0.0, 0.0, 1), (0.24, 0.31, 0.35, 1))


m['led'] = C.glow_mat('Inc3Led', leds, base='#23272C')
B.node('Details')

# ---------- плита и блочный цоколь под рядом ----------
B.add('slab', K.box((4.56, 3.7, SZ), (0, 0, SZ / 2), r=0.025), m['slab'])
yc0, zc0 = ROWS[0]
B.add('plinth', K.merge(*[K.box((0.745, KY * L + 0.14, PZ), (-1.5 + 0.75 * i, yc0, SZ + PZ / 2), r=0.02) for i in range(5)]), m['slab'])

# ---------- 6 автоклавов в один ряд ----------
k = 0
ti, flg, cham, sad, lamp = [], [], [], [], []
for yc, zc in ROWS:
    for x in XS:
        k += 1
        T = Matrix.Translation((x, yc, zc)) @ Matrix.Diagonal((KX, KY, KX, 1.0))      # из своих осей на место
        at = lambda px, py, pz: tuple(T @ Vector((px, py, pz)))
        yf, yb = -L / 2, L / 2                                               # фасад (дверца) и задний торец, свои оси
        ti.append(IT.xf(C.lathe([(0.0, 0.0), (R * 0.78, 0.06), (R, 0.2), (R, L - 0.1)], (0, yb, 0), 'Y', 32, cap1=False), T))
        flg.append(IT.xf(C.lathe([(R + 0.05, L - 0.12), (R + 0.05, L), (R - 0.07, L)], (0, yb, 0), 'Y', 32, cap0=False, cap1=False), T))
        for prof, lst in (([(R - 0.07, 0.42), (R - 0.07, L)], cham), ([(0.0, 0.42), (R - 0.07, 0.42)], lamp)):
            ch_ = C.lathe(prof, (0, yb, 0), 'Y', 40, cap0=False, cap1=False)
            ch_.normal_update()                                             # камера видна изнутри: нормали к оси и к фасаду
            for fc in ch_.faces:
                cc = fc.calc_center_median()
                want = Vector((0, -1, 0)) if abs(fc.normal.y) > 0.7 else Vector((-cc.x, 0, -cc.z))
                if fc.normal.dot(want) < 0:
                    fc.normal_flip()
            lst.append(IT.xf(ch_, T))
        for yy in (yf + 0.36, yb - 0.4):
            h0, h1 = 0.6 - R * 0.9, 0.6 - R * 0.5                            # седло: низкая середина и два упора по бокам
            sad += [IT.xf(b_, T) for b_ in (K.box((0.6, 0.11, h0), (0, yy, -0.6 + h0 / 2)),
                                            *[K.box((0.12, 0.11, h1), (s_ * 0.385, yy, -0.6 + h1 / 2)) for s_ in (-1, 1)])]
        DR = R
        nd = 'door_%d' % k                                                  # петля сверху (запись: дверца поднимается вверх)
        B.node(nd, at(0, yf - 0.05, DR + 0.06))
        B.add(nd, IT.xf(C.lathe([(DR, 0.0), (DR, 0.065), (0.2, 0.13)], (0, yf, 0), 'Y', 32, cap1=False), T), m['ti_d'], nd)
        B.add(nd + '_back', IT.xf(C.lathe([(0.0, 0.0), (DR - 0.06, 0.0)], (0, yf - 0.004, 0), 'Y', 32, cap0=False, cap1=False), T), m['chamber'], nd, uvw=0.5, nocull=1)
        B.add(nd + '_window', IT.xf(C.lathe([(0.205, 0.122), (0.0, 0.126)], (0, yf, 0), 'Y', 32, cap0=False, cap1=False), T), m['glow'], nd, uvw=1.2, nocull=1)
        cl = []
        for j in range(6):                                                  # струбцины: скоба и барашек
            Mc = T @ Matrix.Translation((0, yf, 0)) @ Matrix.Rotation(-math.radians(30 + 60 * j), 4, 'Y')
            cl.append(IT.xf(K.merge(K.box((0.14, 0.06, 0.085), (R, -0.085, 0)), K.box((0.045, 0.2, 0.085), (R + 0.075, -0.015, 0))), Mc))
        B.add(nd + '_clamps', K.merge(*cl), m['steel_z'], nd)
        B.add(nd + '_bolts', K.merge(*[IT.xf(K.box((0.035, 0.05, 0.11), (R - 0.02, -0.13, 0)), T @ Matrix.Translation((0, yf, 0)) @ Matrix.Rotation(-math.radians(30 + 60 * j), 4, 'Y')) for j in range(6)]), m['zinc'], nd)
        hinge = K.merge(K.box((0.06, 0.06, 0.27), (-DR - 0.06, yf - 0.05, 0)), *[K.box((0.16, 0.05, 0.06), (-DR, yf - 0.085, dz)) for dz in (-0.09, 0.09)])
        B.add(nd + '_hinge', IT.xf(hinge, T @ Matrix.Rotation(math.radians(90), 4, 'Y')), m['steel_z'], nd)
        nd = 'crystal_%d' % k
        cy = yf + 0.24
        B.node(nd, at(0, cy, -R + 0.1))
        B.add(nd, IT.xf(K.merge(I.druse((0, cy, -R + 0.08), 0.46, 6, seed=30 + k, spread=0.13, kind='prism', lean=36),
                                I.druse((0.05, cy + 0.3, -R + 0.09), 0.3, 3, seed=60 + k, spread=0.09, kind='prism', lean=32)), T), m['ore'], nd, smooth=False, uvw=0.9)
        B.empty('cell_%d' % k, (x, yc + KY * yf - 0.2, zc))
B.add('autoclaves', K.merge(*ti), m['ti'])
B.add('flanges', K.merge(*flg), m['ti_d'])
B.add('chambers', K.merge(*cham), m['glow_cham'], uvw=1.0, nocull=1)
B.add('chamber_lights', K.merge(*lamp), m['glow_back'], uvw=0.5, nocull=1)
B.add('saddles', K.merge(*sad), m['steel_x'])

# ---------- медная шина над рядом: от автоклавов к стойке батарей ----------
ZB = zc0 + R * KX + 0.09
B.add('busbar', K.merge(K.box((3.3, 0.09, 0.05), (0, yc0 + 0.25, ZB)),
                        *[K.box((0.11, 0.13, 0.11), (x, yc0 + 0.25, ZB - 0.05), r=0.01) for x in XS],
                        K.box((0.09, 1.0, 0.05), (0, yc0 + 0.75, ZB))), m['copper'])

# ---------- задняя стенка: два шкафа — стойка батарей 5 × 2 — два шкафа ----------
BY, CW, CD, CH = 1.28, 0.62, 0.5, 2.8
CABX = (-1.76, -1.1, 1.1, 1.76)
B.add('cabs', K.merge(*[K.box((CW, CD, CH), (x, BY, SZ + 0.08 + CH / 2), r=0.035) for x in CABX]), m['olive'])
B.add('cab_bases', K.merge(*[K.box((CW - 0.06, CD - 0.06, 0.09), (x, BY, SZ + 0.045)) for x in CABX],
                           *[K.box((CW - 0.08, CD - 0.08, 0.07), (x, BY, SZ + 0.11 + CH)) for x in CABX]), m['graphite'])
FY = BY - CD / 2                                                            # лицо шкафов
B.add('cab_ribs', K.merge(*[K.box((0.05, 0.04, 1.0), (x - 0.21 + 0.084 * j, FY - 0.014, SZ + CH - 0.5)) for x in CABX for j in range(6)]), m['olive'])
B.add('cpu_blocks', K.merge(*[K.box((0.46, 0.16, 0.5), (x, FY - 0.075, SZ + 1.42), r=0.03) for x in CABX]), m['olive'])
B.add('cpu_fins', K.merge(*[K.box((0.36, 0.035, 0.045), (x, FY - 0.165, SZ + 1.26 + 0.08 * j)) for x in CABX for j in range(5)],
                          *[K.box((0.07, 0.07, 0.3), (x, FY - 0.06, SZ + 1.02)) for x in CABX]), m['graphite'])
RW = 0.98
B.add('rack', K.merge(*[K.box((0.06, 0.42, 2.66), (s_ * RW / 2, BY - 0.04, SZ + 1.33)) for s_ in (-1, 1)],
                      *[K.box((RW, 0.42, 0.04), (0, BY - 0.04, SZ + 0.16 + 0.5 * j)) for j in range(5)],
                      K.box((RW + 0.1, 0.46, 0.08), (0, BY - 0.04, SZ + 2.66)),
                      K.box((RW, 0.04, 2.6), (0, BY + 0.17, SZ + 1.33))), m['steel_z'])
# эталон bat_lithium: тёплый белый скруглённый блок на графитовом основании, узкая бледная полоска заряда
bat, bbase, bled = [], [], []
for j in range(5):
    for x in (-0.23, 0.23):
        z0 = SZ + 0.18 + 0.5 * j
        bbase.append(K.box((0.42, 0.25, 0.05), (x, BY - 0.1, z0 + 0.025)))
        bat.append(K.box((0.42, 0.25, 0.25), (x, BY - 0.1, z0 + 0.175), r=0.0))
        bled.append(K.box((0.2, 0.012, 0.035), (x, BY - 0.228, z0 + 0.17)))
B.add('batteries', K.merge(*bat), m['bat'])
B.add('battery_bases', K.merge(*bbase), m['graphite'])
B.add('battery_bands', K.merge(*bled), m['zinc'])

# ---------- тумбы с вентиляторами по торцам ряда ----------
EH, EW, ED = 1.0, 0.36, 1.05
for sg, nm in ((-1, 'w'), (1, 'e')):
    cx = sg * ENDX
    B.add('cab_' + nm, K.box((EW, ED, EH), (cx, yc0, SZ + 0.06 + EH / 2), r=0.035), m['olive'])
    B.add('cab_%s_base' % nm, K.box((EW - 0.05, ED - 0.05, 0.07), (cx, yc0, SZ + 0.035)), m['graphite'])
    B.add('cab_%s_lights' % nm, K.box((0.32, 0.016, 0.14), (cx, yc0 - ED / 2 - 0.006, SZ + 0.82)), m['led'], 'Details')
    hub = Vector((cx + sg * (EW / 2), yc0, SZ + 0.56))
    out = Matrix.Translation(hub) @ Matrix.Rotation(math.radians(90) * sg, 4, 'Y')    # локальная +Z — наружу
    B.add('cab_%s_shroud' % nm, IT.xf(C.lathe([(0.36, 0.0), (0.36, 0.07), (0.31, 0.07), (0.31, 0.008), (0.0, 0.008)], (0, 0, 0), 'Z', 32, cap0=False), out), m['graphite'])
    B.node('fan_' + nm, tuple(out @ Vector((0, 0, 0.04))), rot=(0, 90 * sg, 0))
    fan = [IT.xf(C.lathe([(0.07, 0.0), (0.07, 0.04), (0.0, 0.05)], (0, 0, 0.012), 'Z', 16, cap0=False), out)]
    for j in range(5):
        fan.append(IT.xf(K.box((0.23, 0.13, 0.012), (0.17, 0, 0.034), rot=(24, 0, 0)), out @ Matrix.Rotation(2 * math.pi * j / 5, 4, 'Z')))
    B.add('fan_' + nm, K.merge(*fan), m['zinc'], 'fan_' + nm)
    B.add('cab_%s_cable' % nm, C.rtube(K2.spline([(cx, yc0 + ED / 2 - 0.05, SZ + 0.8), (cx, yc0 + ED / 2 + 0.2, SZ + 0.55), (cx - sg * 0.1, BY - 0.45, SZ + 0.06), (cx - sg * 0.25, BY - 0.2, SZ + 0.06)], 3), 0.04, 8), m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (0.0, -2.25, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.5, 3.7))
B.empty('ready', (-0.31, -1.5, 1.9))

C.finish(B, os.path.join(HERE, 'ore_incubator_3.blend'))

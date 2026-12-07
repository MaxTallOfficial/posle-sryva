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
R, L = 0.45, 1.5
XS = (-1.06, 0.0, 1.06)
ROWS = ((-0.62, 0.72), (1.05, 1.86))             # (середина по Y, высота оси)
GZ = 1.26                                       # настил эстакады

# ---------- палитра ----------
K.PAL['slab_c'] = ('concrete_poured', '#A5A29A', 0.2, 2.1, dict(under='#8C8982', fade='#B0ADA5'), dict(contrast=0.95))
K.PAL['ti_y'] = ('titanium_brushed', '#555663', 0.35, 2.6, dict(under='#8A8AA6', fade='#5A5A6A'), dict(contrast=0.6, along='X', bump=0.06))
K.PAL['ti_d'] = ('titanium_brushed', '#5E5F70', 0.45, 2.2, dict(under='#9C9CB4', fade='#686A7A'), dict(contrast=0.6, along='X', bump=0.06))
for k_, ax in (('steel_mx', 'X'), ('steel_my', 'Y'), ('steel_mz', 'Z')):
    K.PAL[k_] = ('steel_millscale', '#525B64', 0.3, 1.1, dict(under='#5A4636', fade='#5E6870'), dict(contrast=0.75, along=ax, bump=0.1))
K.PAL['zinc'] = ('zinc_galvanized', '#AEB4B8', 0.1, 0.9, dict(under='#8E9498', fade='#C0C5C8'), dict(contrast=0.45, bump=0.06))
K.PAL['olive'] = ('paint_khaki_chipped', '#66713F', 0.2, 1.3, dict(under='#3F4530', fade='#747F4E'), dict(contrast=0.9, along='Z'))
K.PAL['chamber'] = ('titanium_brushed', '#3B4049', 0.2, 1.4, dict(under='#2C3037', fade='#444A54'), dict(contrast=0.5, bump=0.05))


WELDS = [y for yc, zc in ROWS for y in (yc + 0.02, yc + L / 2 - 0.21)]
STRAPS = [y for yc, zc in ROWS for y in (yc - L / 2 + 0.36, yc + L / 2 - 0.4)]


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
    for s, cx in ((-1, -1.86), (1, 1.85)):
        for a0, a1, b0, b1 in ((-0.13, 0.13, 1.06, 1.085), (-0.13, 0.05, 1.01, 1.03), (-0.13, 0.09, 0.965, 0.985), (-0.13, -0.02, 1.12, 1.25), (0.01, 0.035, 1.12, 1.25), (0.06, 0.085, 1.12, 1.25), (0.105, 0.13, 1.12, 1.25)):
            c = C.paint_rect('x', 'z', cx + a0, cx + a1, b0, b1, '#E4E2D4', 0.85, wear=0.4, seed=s)(nt, p, n, c)
    return mixc(nt, fm(nt, 'LESS_THAN', sepxyz(nt, world_normal(nt))[1], -0.7), c0, c)


m = {}
m['slab'] = K2.mat_x('slab_c', name='B_slab', dirt=0.3, z=(0.0, 0.1), extra=K2.chain(
    *[C.paint_rect('x', 'y', -2.0, 2.0, y0, y1, '#D9A92A', 0.85, wear=0.7) for y0, y1 in ((-1.94, -1.86),)]))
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
m['deck'] = K2.mat_x('steel_mx', name='B_deck', dirt=0.0, extra=lambda nt, p, n, c: c)
m['zinc'] = K2.mat_x('zinc', name='B_zinc', dirt=0.0, extra=K2.sheen('#F4F7F8', 0.35, 0.75, 0.96))
m['olive'] = K2.mat_x('olive', name='B_cab_olive', dirt=0.4, z=(SZ, SZ + 0.35), extra=stencil, spec=dict(keep=(0.03, 0.03)))
m['ore'] = I.crystal_neutral(seed=5.0)          # IncCrystal: игра красит под руду
m['yellow'] = K2.mat_x('hz_y', name='B_yellow', dirt=0.0)
for k_ in ('rubber', 'graphite'):
    m[k_] = K2.mat_x(k_, dirt=0.0)


def grating(nt, p, n, c):
    """просечной настил: ряды тёмных прорезей вдоль X"""
    x, y, z = sepxyz(nt, p)
    row = fm(nt, 'ADD', 100.0, fm(nt, 'DIVIDE', y, 0.06))
    u = fm(nt, 'FRACT', fm(nt, 'ADD', fm(nt, 'ADD', 100.0, fm(nt, 'DIVIDE', x, 0.16)), fm(nt, 'MULTIPLY', fm(nt, 'MODULO', fm(nt, 'FLOOR', row), 2.0), 0.5)))
    v = fm(nt, 'FRACT', row)
    k = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', u, 0.16), fm(nt, 'LESS_THAN', u, 0.84)), fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', v, 0.28), fm(nt, 'LESS_THAN', v, 0.72)))
    return mixc(nt, fm(nt, 'MULTIPLY', k, 0.85), c, hx('#1E2226'))


m['grate'] = K2.mat_x('steel_mx', name='B_grate', dirt=0.0, extra=K2.chain(lambda nt, p, n, c: C._mulk(nt, c, 1.35), grating))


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
            q = maprange(nt, d, 0.08, 0.36, 1.0, 0.12)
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
        yf_, yb_ = yc_ - L / 2, yc_ + L / 2 - 0.42
        inside = fm(nt, 'MULTIPLY', maprange(nt, y, yf_ - 0.01, yf_, 0.0, 1.0), maprange(nt, y, yb_, yb_ + 0.01, 1.0, 0.0))
        q = fm(nt, 'MULTIPLY', maprange(nt, y, yf_, yb_, 0.25, 1.0), inside)
        t = q if t is None else fm(nt, 'MAXIMUM', t, q)
        dz = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, zc_ - 0.25))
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
    for cx, cyc in ((-1.86, 0), (1.85, 1)):
        for i in range(2):
            for j in range(4):
                if (i, j, cyc) in ((1, 2, 0), (0, 1, 1)):
                    continue
                d = fm(nt, 'MAXIMUM', fm(nt, 'MULTIPLY', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, cx - 0.12 + 0.08 * j)), 0.72), fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, SZ + 1.315 - 0.07 * i)))
                q = fm(nt, 'LESS_THAN', d, 0.019)
                k = q if k is None else fm(nt, 'MAXIMUM', k, q)
    return mixc(nt, k, (0.0, 0.0, 0.0, 1), (0.24, 0.31, 0.35, 1))


m['led'] = C.glow_mat('Inc3Led', leds, base='#23272C')
B.node('Details')

# ---------- плита, эстакада, трап ----------
B.add('slab', K.box((4.24, 4.24, SZ), (0, 0, SZ / 2), r=0.025), m['slab'])
GY0, GY1 = ROWS[1][0] - 1.05, ROWS[1][0] + 0.85
GX = 1.62
B.add('gantry_deck', K.box((2 * GX, GY1 - GY0, 0.03), (0, (GY0 + GY1) / 2, GZ)), m['grate'])
B.add('gantry_x', K.merge(*[K.box((2 * GX + 0.04, 0.07, 0.14), (0, y, GZ - 0.06), r=0.008) for y in (GY0, GY1)]), m['steel_x'])
B.add('gantry_y', K.merge(*[K.box((0.07, GY1 - GY0, 0.14), (x, (GY0 + GY1) / 2, GZ - 0.06), r=0.008) for x in (-GX, GX)]), m['steel_y'])
B.add('gantry_legs', K.merge(*[K.box((0.11, 0.11, GZ - SZ - 0.1), (x, y, (GZ + SZ - 0.1) / 2)) for x in (-GX + 0.02, GX - 0.02) for y in (GY0 + 0.03, GY1 - 0.03)],
                             *[K.box((0.11, 0.11, GZ - SZ - 0.1), (0.53 * s, GY1 - 0.03, (GZ + SZ - 0.1) / 2)) for s in (-1, 1)],
                             *[K.box((0.22, 0.22, 0.025), (x, y, SZ + 0.012)) for x in (-GX + 0.02, GX - 0.02) for y in (GY0 + 0.03, GY1 - 0.03)]), m['steel_z'])
B.add('gantry_brace', K.merge(*[K.beam((s * GX, GY0 + 0.08, SZ + 0.1), (s * GX, GY1 - 0.08, GZ - 0.16), 0.05, 0.05) for s in (-1, 1)]), m['steel_y'])
# трапа нет: у задних дверец нет площадки, задний ряд обслуживают с земли (договор: одна точка use)

# ---------- 6 автоклавов ----------
k = 0
ti, flg, cham, sad, lamp = [], [], [], [], []
for yc, zc in ROWS:
    base_z = SZ if zc < 1 else GZ + 0.015
    for x in XS:
        k += 1
        yf, yb = yc - L / 2, yc + L / 2                                    # фасад (дверца) и задний торец
        ti.append(C.lathe([(0.0, 0.0), (R * 0.78, 0.06), (R, 0.2), (R, L - 0.1)], (x, yb, zc), 'Y', cap1=False))
        flg.append(C.lathe([(R + 0.05, L - 0.12), (R + 0.05, L), (R - 0.07, L)], (x, yb, zc), 'Y', cap0=False, cap1=False))
        for prof, lst in (([(R - 0.07, 0.42), (R - 0.07, L)], cham), ([(0.0, 0.42), (R - 0.07, 0.42)], lamp)):
            ch_ = C.lathe(prof, (x, yb, zc), 'Y', 64, cap0=False, cap1=False)
            ch_.normal_update()                                             # камера видна изнутри: нормали к оси и к фасаду (иначе в .glb сквозная)
            for fc in ch_.faces:
                cc = fc.calc_center_median()
                want = Vector((0, -1, 0)) if abs(fc.normal.y) > 0.7 else Vector((x - cc.x, 0, zc - cc.z))
                if fc.normal.dot(want) < 0:
                    fc.normal_flip()
            lst.append(ch_)
        for yy in (yf + 0.36, yb - 0.4):
            h0, h1 = zc - R * 0.9 - base_z, zc - R * 0.5 - base_z            # седло: низкая середина и два упора по бокам (камера остаётся пустой)
            sad += [K.box((0.6, 0.11, h0), (x, yy, base_z + h0 / 2)), *[K.box((0.12, 0.11, h1), (x + s_ * 0.385, yy, base_z + h1 / 2)) for s_ in (-1, 1)],
                    K.box((0.9, 0.2, 0.035), (x, yy, base_z + 0.017))]
        nd = 'door_%d' % k
        DR = R - 0.0
        B.node(nd, (x - DR - 0.06, yf - 0.05, zc))
        B.add(nd, C.lathe([(DR, 0.0), (DR, 0.065), (0.2, 0.13)], (x, yf, zc), 'Y', cap1=False), m['ti_d'], nd)
        B.add(nd + '_back', C.lathe([(0.0, 0.0), (DR - 0.06, 0.0)], (x, yf - 0.004, zc), 'Y', cap0=False, cap1=False), m['chamber'], nd, uvw=0.5, nocull=1)
        B.add(nd + '_window', C.lathe([(0.205, 0.122), (0.0, 0.126)], (x, yf, zc), 'Y', cap0=False, cap1=False), m['glow'], nd, uvw=1.2, nocull=1)
        cl = []
        for j in range(6):                                                  # струбцины: скоба и барашек
            a = math.radians(30 + 60 * j)
            Mc = Matrix.Translation((x, yf, zc)) @ Matrix.Rotation(-a, 4, 'Y')
            cl.append(IT.xf(K.merge(K.box((0.14, 0.06, 0.085), (R - 0.0, -0.085, 0)), K.box((0.045, 0.2, 0.085), (R + 0.075, -0.015, 0))), Mc))
        B.add(nd + '_clamps', K.merge(*cl), m['steel_z'], nd)
        B.add(nd + '_bolts', K.merge(*[IT.xf(K.box((0.035, 0.05, 0.11), (R - 0.02, -0.13, 0)), Matrix.Translation((x, yf, zc)) @ Matrix.Rotation(-math.radians(30 + 60 * j), 4, 'Y')) for j in range(6)]), m['zinc'], nd)
        B.add(nd + '_hinge', K.merge(K.box((0.06, 0.06, 0.27), (x - DR - 0.06, yf - 0.05, zc)), *[K.box((0.16, 0.05, 0.06), (x - DR + 0.0, yf - 0.085, zc + dz)) for dz in (-0.09, 0.09)]), m['steel_z'], nd)
        nd = 'crystal_%d' % k
        cy = yf + 0.24
        B.node(nd, (x, cy, zc - R + 0.1))
        B.add(nd, K.merge(I.druse((x, cy, zc - R + 0.08), 0.46, 6, seed=30 + k, spread=0.13, kind='prism', lean=36),     # последняя стадия ~0,45 м
                          I.druse((x + 0.05, cy + 0.3, zc - R + 0.09), 0.3, 3, seed=60 + k, spread=0.09, kind='prism', lean=32)), m['ore'], nd, smooth=False, uvw=0.9)
        B.empty('cell_%d' % k, (x, yf - 0.2, zc))
# титан: шлифовка по кругу — кадр с локальной X поперёк цилиндра (рисунок along='X' обегает корпус)
B.add('autoclaves', K.merge(*ti), m['ti'])
B.add('flanges', K.merge(*flg), m['ti_d'])
B.add('chambers', K.merge(*cham), m['glow_cham'], uvw=1.0, nocull=1)
B.add('chamber_lights', K.merge(*lamp), m['glow_back'], uvw=0.5, nocull=1)
B.add('saddles', K.merge(*sad), m['steel_x'])

# ---------- коллектор над задним рядом, стояки, сбросная труба ----------
MY_, MZ = ROWS[1][0] + 0.42, 2.72
B.add('manifold', K.merge(C.rtube([(-1.5, MY_, MZ), (1.5, MY_, MZ)], 0.1, 48, True),
                          *[C.ring((x, MY_, MZ), 0.115, 0.05, 0.05, 'X', 32) for x in (-0.53, 0.53)],
                          *[C.rtube([(x, MY_, MZ), (x, MY_, ROWS[1][1] + R - 0.02)], 0.055, 32) for x in XS],
                          *[C.lathe([(0.1, 0.0), (0.1, 0.035), (0.055, 0.04)], (x, MY_, ROWS[1][1] + R - 0.01), 'Z', 24, cap0=False) for x in XS]), m['zinc'])
B.add('stack', K.merge(C.lathe([(0.1, 0.0), (0.1, 0.62), (0.17, 0.64), (0.17, 0.7), (0.0, 0.76)], (-1.36, MY_, MZ + 0.02), 'Z', 32, cap0=False)), m['zinc'])
B.add('manifold_wheels', K.merge(*[C.wheel((x, MY_ - 0.17, MZ - 0.2), 0.105, 'Y', tube=0.015, seg=24, rseg=4) for x in XS],
                                 *[C.rtube([(x, MY_ - 0.04, MZ - 0.2), (x, MY_ - 0.17, MZ - 0.2)], 0.02, 12) for x in XS]), m['yellow'], 'Details')
# трубки переднего ряда уходят под настил
B.add('front_pipes', K.merge(*[C.rtube(K2.spline([(x, ROWS[0][0] + 0.45, ROWS[0][1] + R - 0.03), (x, ROWS[0][0] + 0.45, ROWS[0][1] + R + 0.12), (x, ROWS[0][0] + 0.62, GZ - 0.02), (x, GY0 + 0.1, GZ - 0.1)], 3), 0.05, 12) for x in XS]), m['zinc'])

# ---------- шкафы военных процессоров ----------
CH, CD, CW = 1.42, 0.62, 0.44
CABS = ((-1, 'w', -1.86, -1.4), (1, 'e', 1.85, 1.5))       # западный — у фасада, восточный — в дальнем углу: дверцы не загораживает
for s, nm, cx, cyc in CABS:
    B.add('cab_' + nm, K.box((CW, CD, CH), (cx, cyc, SZ + 0.06 + CH / 2), r=0.03), m['olive'])
    B.add('cab_%s_base' % nm, K.box((CW - 0.06, CD - 0.06, 0.07), (cx, cyc, SZ + 0.035)), m['graphite'])
    B.add('cab_%s_fins' % nm, K.merge(*[K.box((0.07, 0.022, 0.8), (cx + s2 * (CW / 2 + 0.03), cyc - 0.228 + 0.076 * j, SZ + 0.92)) for j in range(7) for s2 in (-1, 1)]), m['graphite'])
    B.add('cab_%s_door' % nm, K.merge(K.box((0.34, 0.012, 0.3), (cx, cyc - CD / 2 - 0.004, SZ + 0.36)), K.box((0.03, 0.04, 0.16), (cx + 0.15 * -s, cyc - CD / 2 - 0.02, SZ + 0.72), r=0.008)), m['graphite'], 'Details')
    B.add('cab_%s_lights' % nm, K.box((0.34, 0.016, 0.16), (cx, cyc - CD / 2 - 0.006, SZ + 1.28)), m['led'], 'Details')
    # вентилятор на крышке шкафа
    fz = SZ + 0.06 + CH
    B.add('cab_%s_shroud' % nm, C.lathe([(0.19, 0.0), (0.19, 0.06), (0.165, 0.06), (0.165, 0.004), (0.0, 0.004)], (cx, cyc - 0.04, fz), 'Z', 32, cap0=False), m['graphite'])
    B.node('fan_' + nm, (cx, cyc - 0.04, fz + 0.04))
    fan = [C.lathe([(0.04, 0.0), (0.04, 0.03), (0.0, 0.035)], (cx, cyc - 0.04, fz + 0.02), 'Z', 16, cap0=False)]
    for j in range(5):
        fan.append(IT.xf(K.box((0.125, 0.075, 0.008), (0.09, 0, 0), rot=(24, 0, 0)), Matrix.Translation((cx, cyc - 0.04, fz + 0.035)) @ Matrix.Rotation(2 * math.pi * j / 5, 4, 'Z')))
    B.add('fan_' + nm, K.merge(*fan), m['zinc'], 'fan_' + nm)
    ce = [(cx, cyc + CD / 2 - 0.04, SZ + 1.2), (cx, cyc + CD / 2 + 0.14, SZ + 1.1), (cx, cyc + CD / 2 + 0.2, SZ + 0.4), (cx + 0.05, GY0 - 0.2, SZ + 0.05), (-GX + 0.1, GY0 + 0.15, SZ + 0.05)]
    if s > 0:
        ce = [(cx - 0.1, cyc - CD / 2 + 0.02, SZ + 1.0), (cx - 0.1, cyc - CD / 2 - 0.14, SZ + 0.9), (cx - 0.14, cyc - CD / 2 - 0.2, SZ + 0.3), (GX - 0.25, cyc - CD / 2 - 0.15, SZ + 0.05)]
    B.add('cab_%s_cable' % nm, C.rtube(K2.spline(ce, 3), 0.035, 8), m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (0.18, -2.45, 0), K.FACE_N)          # между листьями door_2 и door_3 при открытии 70°
B.empty('bubble', (0.0, 0.5, 3.7))
B.empty('ready', (-0.53, -1.6, 2.2))

C.finish(B, os.path.join(HERE, 'ore_incubator_3.blend'))

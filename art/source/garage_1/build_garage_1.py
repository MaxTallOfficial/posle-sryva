# Гараж ур. 1 — garage_1 (Каталог 2.5): бокс гаражного кооператива для багги, эпоха «крепко».
# Приметы: стены из светлых блоков 60 × 30 см (кладка геометрией со всех четырёх сторон, у каждого блока свой тон), бетонный
# пояс под крышей; плоская крыша из рубероида — полосы внахлёст разного возраста, битумные швы, заплаты, уклон назад,
# водосток; синие стальные распашные ворота (акцент) с рамой и косынками, калитка в левой створке, номер бокса «17»
# белой краской, проушины с навесным замком; лампа-плафон над воротами, счётчик, бетонная площадка с колеёй.
# Запоминающееся: труба буржуйки и шина, которой придавлен рубероид; у западной стены — лавка из доски на двух блоках.
# Внутри — бетонный пол с масляными пятнами, смотровая яма (тёмная вставка с жёлтым бортиком — ниже нуля не строим),
# у задней стены полка с канистрами — видно при открытых воротах.
# Рецепт: 60 блоков (стены), 30 стали (ворота, перемычка), 10 меди (проводка лампы).
# Площадка (Предложение Каталога) 8 × 10 м → 5 × 7 клеток (7,5 × 10,5 м) — та же у garage_2. Фасад — юг (−Y).
# Проём ворот в свету 3,5 × 2,35 м от пола: багги (veh_buggy) 2,44 × 4,30 × 1,94 м проходит с запасом 0,5 м с боков и
# 0,4 м сверху; внутри бокс 4,9 × 6,55 м — багги на veh_slot стоит целиком, над ямой.
# Круг качества 2026-12-07: K.hq() + K2.install_hq() + плитки PAL_P2_T (литой бетон, бетон пола с масляными пятнами,
# прокат с окалиной, оцинковка); круглое 64 (мелочь 32/16); выгрузка 2048/1024.
# Тона: светлые блоки / тёмная крыша, яма / синие ворота. Высота 3,5 м (труба 4,2 м).
# Подвижное: gate_l, gate_r (створки на петлях, ось Z у краёв проёма; открыть: gate_l −100°, gate_r +100° — ДОГОВОР: ровно 100°, use стоит правее замаха gate_r; замок, номер
# и ручки — на створках), lamp (GarageLamp, горит при сборке); пустышки veh_slot (центр машины на полу бокса, перёд — к
# воротам, −Y), use, bubble, ready.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/garage_1/build_garage_1.py        (→ garage_1.blend)
#   art/source/lib/brun.sh art/source/garage_1/export_garage_1.py       (→ art/export/garage_1.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/garage_1.glb cells=5x7 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/garage_1.glb kind=building
#   art/source/lib/brun.sh art/source/garage_1/check_vehicle.py garage_1 out=<папка>   (багги в проёме и на veh_slot)
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'p2c_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT
from lib.nodes import hx, fm, mixc, maprange, sepxyz, combxyz, noise, world_normal
import p2c_kit as C

K.reset()
K.hq()                       # круг качества: круглое 64, фаски 2 сегмента
K2.install_hq()             # + фактуры круга качества и плитки PAL_P2_T
B = K.Building('garage_1', cells=(5, 7))

# ---------- размеры ----------
X0, X1 = -2.7, 2.7
YF, YB = -2.3, 4.75
WH = 3.0                      # верх кладки: 10 рядов по 0,3
T = 0.25
BL, BH = 0.6, 0.3
GX0, GX1 = -1.8, 1.8
GZ = 2.5
RY0, RY1 = YF - 0.4, YB + 0.18
RZF, RZB = 3.36, 3.12


def roof_z(y):
    return RZF + (RZB - RZF) * (y - RY0) / (RY1 - RY0)


# ---------- узоры модели ----------
def digit17(x0, z0, h, col='#E9E6DC'):
    """номер бокса «17» белой краской кистью по трафарету: штрихи в текстуре створки, местами стёрт"""
    w = h * 0.17

    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        u, v = fm(nt, 'SUBTRACT', x, x0), fm(nt, 'SUBTRACT', z, z0)

        def bar(a, a0, a1, b, b0, b1):
            s = 0.005
            return fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', maprange(nt, a, a0 - s, a0 + s, 0.0, 1.0), maprange(nt, a, a1 - s, a1 + s, 1.0, 0.0)),
                      fm(nt, 'MULTIPLY', maprange(nt, b, b0 - s, b0 + s, 0.0, 1.0), maprange(nt, b, b1 - s, b1 + s, 1.0, 0.0)))
        one = fm(nt, 'MAXIMUM', bar(u, h * 0.16, h * 0.16 + w, v, 0.0, h), bar(fm(nt, 'SUBTRACT', u, fm(nt, 'MULTIPLY', v, 0.9)), -h * 0.74, -h * 0.74 + w * 1.5, v, h * 0.72, h))
        sh = fm(nt, 'SUBTRACT', u, fm(nt, 'MULTIPLY', v, 0.38))
        sev = fm(nt, 'MAXIMUM', bar(u, h * 0.52, h * 1.1, v, h - w, h), bar(sh, h * 0.54, h * 0.54 + w * 1.1, v, 0.0, h - w * 0.5))
        k = fm(nt, 'MAXIMUM', one, sev)
        k = fm(nt, 'MULTIPLY', k, maprange(nt, noise(nt, p, 7.0, 2.0, (2.0, 4.0, 9.0)), 0.52, 0.62, 0.95, 0.35))
        k = fm(nt, 'MULTIPLY', k, fm(nt, 'LESS_THAN', sepxyz(nt, world_normal(nt))[1], -0.7))   # только лицевая сторона: изнутри не зеркалится
        return mixc(nt, k, c, hx(col))
    return ex


def lap_lines(nt, p, n, c):
    """битумные швы полос рубероида: чёрная промазка вдоль нижнего края полосы, рваная"""
    x, y, z = sepxyz(nt, p)
    w = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 3.0, 2.0, (1.0, 7.0, 2.0)), 0.5), 0.14)
    f = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', fm(nt, 'SUBTRACT', y, RY0 - 10 * SW), w), SW))
    k = maprange(nt, f, 0.04, 0.085, 1.0, 0.0)
    return mixc(nt, fm(nt, 'MULTIPLY', k, 0.75), c, hx('#1B1B1C'))


def moss(nt, p, n, c):
    """мох и наносы у нижнего (заднего) края крыши, крупными пятнами"""
    y = sepxyz(nt, p)[1]
    nz = noise(nt, p, 1.4, 2.0, (6.0, 1.0, 3.0))
    k = maprange(nt, fm(nt, 'ADD', fm(nt, 'MULTIPLY', y, 0.12), nz), 0.98, 1.16, 0.0, 0.6)
    return mixc(nt, k, c, hx('#5F5C4C'))


# ---------- палитра модели ----------
NST = 7
SW = (RY1 - RY0) / NST
K.PAL['block_c'] = ('concrete_poured', '#CDC8BB', 0.2, 1.7, dict(under='#ABA79C', fade='#D8D4C9'), dict(contrast=1.1, seed=0.21, along='Z'))
K.PAL['mortar'] = ('concrete_poured', '#8C877D', 0.2, 2.0, dict(under='#827D74', fade='#96918A'), dict(contrast=0.6))
K.PAL['belt_c'] = ('concrete_poured', '#A9A59B', 0.2, 1.9, dict(under='#94908A', fade='#B6B2A8'), dict(contrast=0.9, along='Z'))
K.PAL['apron_c'] = ('concrete_poured', '#A7A39A', 0.2, 2.3, dict(under='#94908A', fade='#B4B0A8'), dict(contrast=0.9, seed=0.41))
K.PAL['floor_o'] = ('concrete_oily', '#A09C95', 0.2, 2.2, dict(under='#77736D', fade='#A6A29B'), dict(contrast=0.75))
for k_, (col, sd) in enumerate((('#42423E', 0.1), ('#4D4C47', 0.47), ('#393A3C', 0.83))):      # рубероид трёх возрастов
    K.PAL['felt%d' % k_] = ('rubber_black', col, 0.15, 2.9, dict(under='#2C2C2C', fade=col), dict(contrast=0.35, along='X', bump=0.25, seed=sd))
K.PAL['steel_mz'] = ('steel_millscale', '#4E565E', 0.3, 1.0, dict(under='#5A4636', fade='#5E6870'), dict(contrast=0.7, along='Z', bump=0.1))
K.PAL['steel_mx'] = ('steel_millscale', '#4E565E', 0.3, 1.0, dict(under='#5A4636', fade='#5E6870'), dict(contrast=0.7, along='X', bump=0.1))
K.PAL['zinc'] = ('zinc_galvanized', '#ACB2B6', 0.1, 0.9, dict(under='#8E9498', fade='#BEC3C6'), dict(contrast=0.45, along='Z', bump=0.08))
K.PAL['blue'] = ('paint_blue_chipped', '#2C69B4', 0.45, 2.1, dict(under='#5A5650', fade='#4079BC', peel=dict(thr=0.72, scale=1.3, col='#6E5140', soft=0.02)),
                 dict(contrast=0.42, along='Z', bump=0.3))

m = {}
dr = dict(col='#8B8475', amt=0.4, scale=2.0)
m['block_x'] = K2.mat_x('block_c', name='B_block_x', dirt=0.7, z=(0.0, 0.5), edge_thr=0.64, nscale=2.0,
                        extra=K2.chain(C.block_tint(X0, 0.0, BL, BH, 'x', 0.82, 1.06), C.drips(WH, 1.5, **dr)))
m['block_y'] = K2.mat_x('block_c', name='B_block_y', dirt=0.7, z=(0.0, 0.5), edge_thr=0.64, nscale=2.0,
                        extra=K2.chain(C.block_tint(YF, 0.0, BL, BH, 'y', 0.82, 1.06), C.drips(WH, 1.5, **dr)))
m['mortar'] = K2.mat_x('mortar', name='B_mortar', dirt=0.5, z=(0.0, 0.5))
m['belt'] = K2.mat_x('belt_c', name='B_belt', dirt=0.0, extra=C.drips(3.4, 0.4, col='#7E786C', amt=0.5, scale=3.0, seed=3.0))
m['apron'] = K2.mat_x('apron_c', name='B_apron', dirt=0.0, fade=0.3,
                      extra=K2.chain(C.seams('x', 2.0, w=0.03, amt=0.75, col='#55524C', off=1.0), C.tracks((-0.98, 0.98), 0.5, -6.5, -4.6, amt=0.55)))
m['floor'] = K2.mat_x('floor_o', name='B_floor_oily', dirt=0.0, fade=0.0, extra=C.tracks((-0.98, 0.98), 0.42, -2.3, 4.6, amt=0.3))
for k_ in range(3):
    m['felt%d' % k_] = K2.mat_x('felt%d' % k_, name='B_felt%d' % k_, dirt=0.0, fade=0.0, extra=K2.chain(lap_lines, moss), spec=dict(cav=0.3))
m['blue'] = K2.mat_x('blue', name='B_gate_blue', dirt=0.25, z=(0.0, 0.4), extra=C.rust_low(0.42))
m['blue_r'] = K2.mat_x('blue', name='B_gate_blue_r', dirt=0.25, z=(0.0, 0.4), extra=K2.chain(digit17(0.46, 1.5, 0.52), C.rust_low(0.42)))
m['steel_z'] = K2.mat_x('steel_mz', name='B_steel_z', dirt=0.5)
m['steel_x'] = K2.mat_x('steel_mx', name='B_steel_x', dirt=0.2)
m['zinc'] = K2.mat_x('zinc', name='B_zinc', dirt=0.3, extra=K2.sheen('#F0F3F5', 0.2, 0.8, 0.97))
m['pipe'] = K2.mat_x('zinc', name='B_zinc_pipe', dirt=0.0, spec=dict(lo=0.1), extra=K2.soot(4.25, 0.75, amt=0.85))
m['olive'] = K2.mat_x('olive', name='B_drum_olive', dirt=0.5, extra=C.rust_low(0.3), spec=dict(width=1.1))
m['plank'] = K2.mat_x('old_h', name='B_bench_plank', dirt=0.3, spec=dict(along='Y'))
for k_ in ('graphite', 'rubber', 'hz_y', 'enamel'):
    m[k_] = K2.mat_x(k_, dirt=0.3)


def jar(nt, p):
    """плафон лампы: ярче у нити, к краям стекла темнее"""
    z = sepxyz(nt, p)[2]
    k = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, LZ - 0.16)), 0.02, 0.13, 1.0, 0.0)
    return mixc(nt, k, (0.22, 0.12, 0.035, 1), (0.5, 0.36, 0.16, 1))


LY, LZ = YF - 0.62, 3.08
m['lamp'] = C.glow_mat('GarageLamp', jar, base='#F2E6CC')
B.node('Details')

# ---------- площадка и пол ----------
B.add('apron', K.box((6.0, 2.7, 0.1), (0, -3.65, 0.05), r=0.03), m['apron'])
B.add('floor', K.box((X1 - X0 - 2 * T, YB - YF - 2 * T + 0.3, 0.1), (0, (YF + YB) / 2 - 0.15, 0.05)), m['floor'], uvw=0.7)
PIT = 1.35
B.add('pit', K.box((0.9, 4.0, 0.012), (0, PIT, 0.106)), m['graphite'])
B.add('pit_rim', K.merge(*[K.box((0.08, 4.16, 0.04), (s * 0.49, PIT, 0.12)) for s in (-1, 1)],
                         *[K.box((0.9, 0.08, 0.04), (0, PIT + s * 2.04, 0.12)) for s in (-1, 1)]), m['hz_y'], 'Details')
B.add('pit_boards', K.merge(*[K.box((1.06, 0.22, 0.04), (0, PIT + 1.3 + k * 0.26, 0.16)) for k in range(2)]), m['plank'], 'Details')

# ---------- стены: сердечник (раствор в швах, изнутри — затирка) и кладка снаружи ----------
d_ = 0.02
B.add('wall_core', K.merge(*[K.box((T - d_, YB - YF - 2 * d_, WH), (s * (X1 - d_ - (T - d_) / 2), (YF + YB) / 2, WH / 2)) for s in (-1, 1)],
                           K.box((X1 - X0 - 2 * T, T - d_, WH), (0, YB - d_ - (T - d_) / 2, WH / 2)),
                           *[K.box((GX0 - 0.06 - X0 - T, T - d_, WH), (s * (X1 - T + GX1 + 0.06) / 2, YF + d_ + (T - d_) / 2, WH / 2)) for s in (-1, 1)],
                           K.box((GX1 - GX0 + 0.12, T - d_, WH - GZ - 0.1), (0, YF + d_ + (T - d_) / 2, (WH + GZ + 0.1) / 2))), m['mortar'])
hole = [(GX0 - 0.06, GX1 + 0.06, 0.0, GZ + 0.19)]
B.add('blocks_x', K.merge(C.block_skin(X0, X1, 0.0, 10, YF + d_, -1, 'X', BL, BH, d=d_, holes=hole),
                          C.block_skin(X0, X1, 0.0, 10, YB - d_, 1, 'X', BL, BH, d=d_)), m['block_x'])
B.add('blocks_y', K.merge(C.block_skin(YF, YB, 0.0, 10, X1 - d_, 1, 'Y', BL, BH, d=d_, shift=1),
                          C.block_skin(YF, YB, 0.0, 10, X0 + d_, -1, 'Y', BL, BH, d=d_, shift=1)), m['block_y'])
belt = K.merge(*[K.box((T + 0.02, YB - YF + 0.04, 0.4), (s * (X1 - T / 2 + 0.01), (YF + YB) / 2, WH + 0.2)) for s in (-1, 1)],
               *[K.box((X1 - X0 - 2 * T, T + 0.02, 0.4), (0, y, WH + 0.2)) for y in (YF + T / 2 - 0.01, YB - T / 2 + 0.01)])
for v in belt.verts:
    if v.co.z > WH + 0.1:
        v.co.z = roof_z(v.co.y) - 0.05
B.add('belt', belt, m['belt'])
B.add('lintel', K.merge(K.box((GX1 - GX0 + 0.5, 0.14, 0.24), (0, YF - 0.0, GZ + 0.07), r=0.012)), m['steel_x'])
B.add('gate_jambs', K.merge(*[K.box((0.14, 0.16, GZ + 0.02), (s * (GX1 + 0.02), YF + 0.0, GZ / 2), r=0.01) for s in (-1, 1)]), m['steel_z'])

# ---------- крыша: плита, полосы рубероида внахлёст, заплаты ----------
B.add('roof', K2.roof_slope(X0 - 0.16, X1 + 0.16, RY0, RY1, RZF, RZB, 0.1), m['belt'])
for k in range(NST):
    ya, yb = RY0 + SW * k, min(RY0 + SW * (k + 1) + 0.12, RY1)
    dz = 0.066 + 0.016 * (k % 2)                     # соседние полосы на разной высоте — ступенька нахлёста видна
    B.add('felt_%d' % k, K.box((X1 - X0 + 0.36, yb - ya, 0.03), (0, (ya + yb) / 2, roof_z((ya + yb) / 2) + dz), rot=(-math.degrees(math.atan2(RZF - RZB, RY1 - RY0)), 0, 0)),
          m['felt%d' % ((k * 2) % 3 if k != 4 else 1)])
SL = -math.degrees(math.atan2(RZF - RZB, RY1 - RY0))
ptc = []
for x, y, w, l, a in ((-1.15, 0.35, 1.25, 0.85, 7), (1.45, 2.55, 0.8, 1.15, -9)):
    ptc.append(K.box((w, l, 0.02), (x, y, roof_z(y) + 0.105), rot=(SL, 0, a)))
B.add('roof_patches', K.merge(*ptc), K2.mat_x('felt1', name='B_felt_patch', dirt=0.0, fade=0.0, spec=dict(seed=0.3),
                                            extra=lambda nt, p, n, c: mixc(nt, 1.0, c, (1.75, 1.7, 1.6, 1.0), 'MULTIPLY')), 'Details')
B.add('patch_tar', K.merge(*[K.box((w + 0.13, l + 0.13, 0.012), (x, y, roof_z(y) + 0.1), rot=(SL, 0, a + 2)) for x, y, w, l, a in ((-1.15, 0.35, 1.25, 0.85, 7), (1.45, 2.55, 0.8, 1.15, -9))]),
      m['graphite'], 'Details')
fs = K.box((X1 - X0 + 0.44, 0.04, 0.2), (0, RY0 - 0.01, RZF - 0.0))
B.add('roof_edge', K.merge(fs, *[K.box((0.04, RY1 - RY0, 0.2), (s * (X1 + 0.2), (RY0 + RY1) / 2, (RZF + RZB) / 2), rot=(SL, 0, 0)) for s in (-1, 1)]), m['zinc'])
# водосток сзади
GYB = RY1 + 0.07
B.add('gutter', K.merge(C.rtube([(X0 - 0.15, GYB, RZB - 0.02), (X1 + 0.15, GYB, RZB - 0.07)], 0.065, 32, True),
                        C.rtube([(X1 - 0.12, GYB, RZB - 0.08), (X1 - 0.12, GYB - 0.02, RZB - 0.25), (X1 - 0.12, YB + 0.08, RZB - 0.5), (X1 - 0.12, YB + 0.08, 0.3),
                                 (X1 - 0.12, YB + 0.24, 0.12)], 0.05, 32, True)), m['zinc'])
B.add('gutter_clips', K.merge(*[C.ring((X1 - 0.12, YB + 0.08, z), 0.056, 0.04, 0.014, 'Z', 12) for z in (0.8, 2.1)]), m['steel_z'], 'Details')
# труба буржуйки
SX, SY = -1.75, 3.55
B.add('stove_pipe', K.merge(C.lathe([(0.16, 0.0), (0.16, 0.03), (0.1, 0.1), (0.1, 0.82)], (SX, SY, roof_z(SY) + 0.08), cap0=False),
                            C.lathe([(0.2, 0.0), (0.2, 0.015), (0.0, 0.12)], (SX, SY, roof_z(SY) + 0.97), cap0=False),
                            *[K.box((0.02, 0.02, 0.16), (SX + 0.09 * math.cos(a), SY + 0.09 * math.sin(a), roof_z(SY) + 0.94)) for a in (0.5, 2.6, 4.7)]), m['pipe'])


def tyre(c, R=0.36, w=0.2, tilt=None):
    """шина, 64 по кругу; шашки протектора — нодами (tread)"""
    pr = [(R * 0.8, 0.0), (R, 0.05), (R, w - 0.05), (R * 0.82, w), (R * 0.6, w - 0.02), (R * 0.58, 0.02)]
    bm = K.HQ['raw_lathe'](pr, 64, cap0=False, cap1=False)
    if tilt:
        bm.transform(tilt)
    geo.move(bm, Vector(c))
    return bm




def tread(cx, cy, R=0.36, n=30):
    """шашки протектора на боку шины: тёмные канавки ёлочкой; на боковине — светлое кольцо потёртости"""
    def ex(nt, p, n_, c):
        x, y, z = sepxyz(nt, p)
        u, v = fm(nt, 'SUBTRACT', x, cx), fm(nt, 'SUBTRACT', y, cy)
        rr = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', u, u), fm(nt, 'MULTIPLY', v, v)))
        f = fm(nt, 'FRACT', fm(nt, 'ADD', 50.0, fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'ARCTAN2', v, u), n / (2 * math.pi)), fm(nt, 'MULTIPLY', z, 4.0))))
        side = maprange(nt, rr, R * 0.95, R * 0.97, 0.0, 1.0)
        c = mixc(nt, fm(nt, 'MULTIPLY', side, maprange(nt, f, 0.62, 0.7, 0.0, 0.85)), c, hx('#0E0E0F'))
        ring = fm(nt, 'MULTIPLY', maprange(nt, rr, R * 0.76, R * 0.8, 0.0, 1.0), maprange(nt, rr, R * 0.86, R * 0.9, 1.0, 0.0))
        return mixc(nt, fm(nt, 'MULTIPLY', ring, 0.4), c, hx('#6A6864'))
    return ex


RTY = 1.9
TY1, TY2 = (0.55, RTY - 0.9), (X1 + 0.42, 2.95)
B.add('roof_tyre', tyre(TY1 + (roof_z(TY1[1]) + 0.08,), tilt=Matrix.Rotation(math.radians(SL), 4, 'X')), K2.mat_x('rubber', name='B_tyre_roof', dirt=0.0, extra=tread(*TY1)))

# ---------- синие ворота (gate_l, gate_r) ----------
GY = YF - 0.1
ZB = 0.13                                              # зазор над площадкой


def leaf(nd, x0, x1, hinge_x, wicket=False):
    B.node(nd, (hinge_x, GY, 0.05))
    cx, zc, hh = (x0 + x1) / 2, (ZB + GZ) / 2, GZ - ZB
    mt = m['blue'] if wicket else m['blue_r']
    B.add(nd + '_sheet', K.box((x1 - x0 - 0.02, 0.03, hh), (cx, GY, zc)), mt, nd)
    st = [K.box((x1 - x0 - 0.2, 0.05, 0.09), (cx, GY - 0.035, z), r=0.008) for z in (ZB + 0.045, GZ - 0.045)]
    st += [K.box((0.09, 0.05, hh), (x, GY - 0.035, zc), r=0.008) for x in (x0 + 0.055, x1 - 0.055)]
    if not wicket:
        st += [K.box((x1 - x0 - 0.2, 0.05, 0.08), (cx, GY - 0.035, 1.3), r=0.008),
               K.beam((x0 + 0.1, GY - 0.03, ZB + 0.09), (x1 - 0.1, GY - 0.03, 1.26), 0.04, 0.07, up=(0, 0, 1))]
    B.add(nd + '_frame', K.merge(*st), m['blue'], nd)
    hg = [C.lathe([(0.04, -0.12), (0.04, 0.12)], (hinge_x, GY - 0.03, z), 'Z', 32) for z in (0.5, GZ - 0.45)]
    s = 1 if x1 > hinge_x else -1
    hg += [K.box((0.5, 0.012, 0.07), (hinge_x + s * 0.27, GY - 0.066, z), r=0.004) for z in (0.5, GZ - 0.45)]          # стрелы петель
    B.add(nd + '_hinges', K.merge(*hg), m['steel_x'], nd)
    if wicket:                          # калитка в левой створке: рамка, петли, ручка
        wx0, wx1, wz0, wz1 = x0 + 0.42, x1 - 0.2, 0.36, 2.12
        B.add(nd + '_gap', K.box((wx1 - wx0 + 0.08, 0.008, wz1 - wz0 + 0.08), ((wx0 + wx1) / 2, GY - 0.017, (wz0 + wz1) / 2)), m['graphite'], nd)
        B.add(nd + '_wicket', K.merge(K.box((wx1 - wx0, 0.03, wz1 - wz0), ((wx0 + wx1) / 2, GY - 0.03, (wz0 + wz1) / 2)),
                                      *[K.box((wx1 - wx0 - 0.12, 0.03, 0.06), ((wx0 + wx1) / 2, GY - 0.05, z), r=0.006) for z in (wz0 + 0.03, 1.24, wz1 - 0.03)],
                                      *[K.box((0.06, 0.03, wz1 - wz0), (x, GY - 0.05, (wz0 + wz1) / 2), r=0.006) for x in (wx0 + 0.03, wx1 - 0.03)]), m['blue'], nd)
        B.add(nd + '_wicket_hw', K.merge(K.box((0.05, 0.06, 0.2), (wx1 - 0.03, GY - 0.09, 1.05), r=0.012),
                                         *[C.lathe([(0.026, -0.07), (0.026, 0.07)], (wx0 - 0.02, GY - 0.05, z), 'Z', 24) for z in (0.62, 1.86)]), m['steel_z'], nd)


leaf('gate_l', GX0, 0.0, GX0, wicket=True)
leaf('gate_r', 0.0, GX1, GX1)
# проушины и навесной замок — на правой створке
B.add('hasp', K.merge(K.box((0.3, 0.02, 0.1), (0.06, GY - 0.07, 1.3), r=0.006),
                      K.box((0.14, 0.06, 0.13), (-0.02, GY - 0.11, 1.15), r=0.018)), m['zinc'], 'gate_r')
B.add('padlock_shackle', C.rtube(K2.spline([(-0.065, GY - 0.11, 1.2), (-0.065, GY - 0.11, 1.28), (-0.02, GY - 0.11, 1.33),
                                            (0.025, GY - 0.11, 1.28), (0.025, GY - 0.11, 1.2)], 3), 0.013, 10), m['steel_z'], 'gate_r')

# ---------- лампа-плафон над воротами (lamp), счётчик, проводка ----------
B.node('lamp', (0, LY, LZ))
B.add('lamp_arm', C.rtube(K2.spline([(0, YF - 0.0, 2.86), (0, YF - 0.3, 2.86), (0, LY + 0.1, 3.0), (0, LY + 0.02, LZ + 0.12), (0, LY, LZ + 0.02)], 4), 0.026, 12), m['steel_z'], 'lamp')
B.add('lamp_cap', K.merge(C.lathe([(0.0, 0.09), (0.06, 0.08), (0.12, 0.02), (0.125, -0.02)], (0, LY, LZ), seg=32, cap1=False)), m['steel_z'], 'lamp')
B.add('lamp_jar', C.lathe([(0.1, -0.02), (0.11, -0.1), (0.1, -0.22), (0.06, -0.29), (0.0, -0.31)], (0, LY, LZ), seg=32, cap0=False), m['lamp'], 'lamp', nocull=1)
B.add('lamp_cage', K.merge(C.ring((0, LY, LZ - 0.13), 0.126, 0.018, 0.012, 'Z', 32),
                           *[C.rtube([(0.125 * math.cos(a), LY + 0.125 * math.sin(a), LZ - 0.02), (0.128 * math.cos(a), LY + 0.128 * math.sin(a), LZ - 0.16),
                                      (0.08 * math.cos(a), LY + 0.08 * math.sin(a), LZ - 0.3), (0, LY, LZ - 0.335)], 0.008, 4) for a in [k * math.pi / 3 for k in range(6)]]),
      m['steel_z'], 'lamp')
B.add('meter_box', K.merge(K.box((0.36, 0.16, 0.48), (2.28, YF - 0.08, 1.62), r=0.02), K.box((0.42, 0.22, 0.03), (2.28, YF - 0.09, 1.88), rot=(8, 0, 0))), m['steel_z'])
B.add('meter_glass', K.box((0.2, 0.012, 0.14), (2.28, YF - 0.164, 1.7)), m['enamel'], 'Details')
B.add('cable', K.merge(C.rtube([(0.04, YF - 0.02, 2.9), (2.28, YF - 0.02, 2.9), (2.28, YF - 0.03, 1.85)], 0.016, 8),
                       C.rtube([(2.36, YF - 0.03, 1.4), (2.36, YF - 0.03, 0.1)], 0.02, 8)), K2.mat_x('copper_s', name='B_wire_copper', dirt=0.0), 'Details')

# ---------- снаружи: бочка и шины (восток), лавка (запад) ----------
DX_, DY_ = X1 + 0.42, 4.05
B.add('drum', C.lathe([(0.0, 0.85), (0.27, 0.85), (0.275, 0.88), (0.295, 0.88), (0.288, 0.6), (0.305, 0.585), (0.288, 0.57), (0.288, 0.31), (0.305, 0.295),
                       (0.288, 0.28), (0.288, 0.0)][::-1], (DX_, DY_, 0.0), cap0=False), m['olive'])
B.add('drum_plug', C.lathe([(0.04, 0.0), (0.04, 0.03), (0.0, 0.035)], (DX_ + 0.12, DY_ - 0.1, 0.85), 'Z', 16), m['zinc'], 'Details')
B.add('tyres', K.merge(tyre(TY2 + (0.0,)), tyre((TY2[0] + 0.02, TY2[1] - 0.02, 0.2))), K2.mat_x('rubber', name='B_tyre_yard', dirt=0.3, extra=tread(*TY2)))
B.add('seat_blocks', K.merge(*[K.box((0.3, 0.3, 0.42), (X0 - 0.27, y, 0.21), r=0.02) for y in (0.3, 1.7)]), m['belt'])
B.add('seat_plank', K.box((0.34, 2.0, 0.06), (X0 - 0.27, 1.0, 0.45), r=0.012, rot=(0, 0, 1.5)), m['plank'])
# внутри у задней стены — полка с канистрами (видно при открытых воротах)
SHY = YB - T - 0.3
B.add('shelf', K.merge(*[K.box((1.9, 0.45, 0.04), (-1.2, SHY, z)) for z in (0.5, 1.2)],
                       *[K.box((0.05, 0.05, 1.5), (-1.2 + dx, SHY + dy, 0.75)) for dx in (-0.93, 0.93) for dy in (-0.2, 0.2)]), m['steel_z'])
B.add('jerrycans', K.merge(*[K.box((0.34, 0.18, 0.46), (-1.8 + k * 0.42, SHY, 0.75), r=0.03) for k in range(3)],
                           K.box((0.5, 0.3, 0.26), (-0.7, SHY, 1.35), r=0.02)), m['olive'])

# ---------- пустышки ----------
B.empty('veh_slot', (0.0, 1.2, 0.1), (0, 0, 0))
B.empty('use', (2.95, -3.1, 0), K.FACE_N)          # правее замаха gate_r (открытие 100°), у щитка
B.empty('bubble', (0.0, 1.0, 4.4))
B.empty('ready', (-1.3, -3.15, 3.0))

C.finish(B, os.path.join(HERE, 'garage_1.blend'))

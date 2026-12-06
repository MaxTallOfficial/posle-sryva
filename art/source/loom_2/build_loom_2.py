# Ткацкий станок ур. 2 — loom_2 (Каталог 2.3, таблица уровней): эпоха «крепко». Механический ткацкий станок на
# стальной станине (слева сзади: нити основы, ремизки, батан, товарный вал, электромотор с маховиком на ремне) и
# пропиточная линия вдоль фасада: ткань идёт с товарного вала в чёрную ванну с золотистым маслом через три вала,
# выходит чёрной прорезиненной и поднимается на сушильную раму (справа, 2,4 м), с неё наматывается в чёрный рулон.
# Слева спереди — корзина льна (fiber_in), справа спереди — стеллаж чёрных рулонов (out_rolls, 3 ступени).
# Рецепт виден: 40 досок (настил, корзина, стеллаж), 10 стали (станина, рама, валы), 5 масла (ванна, канистра).
# Площадка 3 × 2,5 м → 2 × 2 клетки (3 × 3 м), как у ур. 1. Фасад — юг (−Y). Высота 2,4 м.
# Круг правок 2026-12-06 (ревью P2, пакет 1): рама и боковины — прокат, сушильная рама — лента из ванны вверх,
# поверху вправо и двумя петлями разной глубины обратно к рулону (графит с блеском), сливной кран вместо торца вала.
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлая сталь / чёрные рулоны и ванна / золотистое масло.
# Подвижное: rollers → roller_1…3 (валы пропитки, ось Y), batan (качается вокруг оси X), heddles (ход по Z),
# flywheel (маховик мотора, ось X), take_up (рулон на сушилке, ось X), out_rolls → out_rolls_1…3;
# пустышки fx_drip (капли масла под рамой).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/loom_2/build_loom_2.py        (→ loom_2.blend)
#   python3 art/source/lib/blender_run.py art/source/loom_2/export_loom_2.py       (→ art/export/loom_2.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/loom_2.glb cells=2x2 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/loom_2.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('loom_2', cells=(2, 2))
m = K2.mats('steel_l', 'steel_d', 'graphite', 'rubber', 'black', 'oil', 'canvas', 'plank', 'plank_y', 'yellow', 'blue',
           'enamel', 'burlap', 'tin', 'old_h')
rnd = random.Random(52)
# круг правок: пропитанная ткань — графит с резиновым блеском, светлее рулонов (kit_p2.PAL_P2_R 'fabric_g')
m['fab'] = K2.mat_x('fabric_g', name='B_fabric_g', dirt=0.15, edge_thr=0.9, extra=K2.sheen('#8C929C', 0.45, 0.6, 0.95),
                    spec=dict(hi=4.0))
B.node('Details')

# ---------- настил ----------
B.add('deck', K.merge(*[K.box((2.7, 0.24, 0.04), (0.0, -0.95 + i * 0.25, 0.02)) for i in range(8)]), m['plank'])
B.add('deck_bearers', K.merge(*[K.box((0.08, 2.0, 0.03), (x, 0.0, 0.005)) for x in (-1.2, 0.0, 1.2)]), m['old_h'])

# ---------- механический станок (слева сзади) ----------
LX, LY = -0.75, -0.25
from mathutils import Matrix
MR = Matrix.Translation((LX, LY, 0)) @ Matrix.Rotation(math.radians(90), 4, 'Z') @ Matrix.Translation((-LX, -LY, 0))


def RA(nm, bm, *a, **kw):
    return B.add(nm, K2.IT.xf(bm, MR), *a, **kw)


def RN(nd, loc, *a, **kw):
    return B.node(nd, tuple(MR @ Vector(loc)), *a, **kw)

W, D, H = 1.2, 0.95, 1.45
fr = []
for x in (LX - W / 2, LX + W / 2):
    fr += [K.box((0.08, 0.08, H), (x, LY + s * D / 2, 0.04 + H / 2)) for s in (-1, 1)]
    fr += [K.box((0.08, D, 0.08), (x, LY, z)) for z in (0.3, H)]
fr += [K.box((W, 0.08, 0.08), (LX, LY + s * D / 2, z)) for s in (-1, 1) for z in (0.3,)]
fr += [K.box((W, 0.08, 0.08), (LX, LY + D / 2, H))]
K2.rolled(B, 'loom_frame', fr, M=MR)              # прокат: рисунок вдоль стойки и балки
K2.rolled(B, 'frame_sides', [K.box((0.03, D - 0.1, 0.9), (x, LY, 0.8)) for x in (LX - W / 2, LX + W / 2)], M=MR)
# навой (сзади) и товарный вал (спереди)
RA('warp_beam', K.merge(K.cyl((LX - W / 2 + 0.05, LY + 0.36, 0.95), (LX + W / 2 - 0.05, LY + 0.36, 0.95), 0.13, 16)), m['blue'])
RA('cloth_beam', K.merge(K.cyl((LX - W / 2 + 0.05, LY - 0.4, 0.72), (LX + W / 2 - 0.05, LY - 0.4, 0.72), 0.1, 16)), m['canvas'])
# нити основы: полотно от навоя к батану
RA('warp', K.merge(K.box((W - 0.2, 0.62, 0.012), (LX, LY + 0.02, 1.0), rot=(-3, 0, 0))), m['yellow'])
# нити основы поверх полотна: 42 нити, крашеные группами (синие и некрашеный лён), Ø 1 см — 6 граней
_thr = {0: [], 1: []}
for k in range(42):
    x = LX - (W - 0.24) / 2 + (W - 0.24) * k / 41
    _thr[(k // 6) % 2].append(K.HQ['raw_tube']([(x, LY + 0.33, 1.022), (x, LY - 0.29, 0.99)], 0.005, 6, cap=False))
RA('warp_b', K.merge(*_thr[0]), m['blue'], 'Details')
RA('warp_c', K.merge(*_thr[1]), m['canvas'], 'Details')
RN('heddles', (LX, LY + 0.1, 1.15))
# ремизки: две рамы (верх, низ, бока) с вертикальными галевами-проволоками
_hd, _hw = [], []
for dy in (-0.05, 0.05):
    _hd += [K.box((W - 0.16, 0.03, 0.04), (LX, LY + 0.1 + dy, z)) for z in (0.93, 1.31)]
    _hd += [K.box((0.03, 0.03, 0.42), (LX + s * (W - 0.19) / 2, LY + 0.1 + dy, 1.12)) for s in (-1, 1)]
    for k in range(28):
        x = LX - (W - 0.26) / 2 + (W - 0.26) * k / 27
        _hw.append(K.HQ['raw_tube']([(x, LY + 0.1 + dy, 0.95), (x, LY + 0.1 + dy, 1.29)], 0.003, 4, cap=False))
RA('heddles', K.merge(*_hd), m['steel_d'], 'heddles')
RA('heddle_wires', K.merge(*_hw), K2.roll_mat('z'), 'heddles')
RN('batan', (LX, LY - 0.18, 0.35))
RA('batan', K.merge(K.box((W - 0.14, 0.1, 0.1), (LX, LY - 0.18, 1.0)),
                       *[K.box((0.05, 0.05, 0.65), (LX + s * (W / 2 - 0.1), LY - 0.18, 0.68)) for s in (-1, 1)]), m['steel_d'], 'batan')
# мотор и маховик сбоку (восток станка)
RA('motor', K.merge(K.cyl((LX + W / 2 + 0.05, LY + 0.2, 0.35), (LX + W / 2 + 0.38, LY + 0.2, 0.35), 0.15, 14),
                       K.box((0.3, 0.3, 0.06), (LX + W / 2 + 0.22, LY + 0.2, 0.18))), m['enamel'])
RN('flywheel', (LX + W / 2 + 0.08, LY - 0.1, 0.9))
RA('flywheel', KP.spoked_wheel((LX + W / 2 + 0.08, LY - 0.1, 0.9), 0.32, 0.035, 5, axis='X'), m['steel_d'], 'flywheel')
RA('belt', K.merge(K.beam((LX + W / 2 + 0.12, LY + 0.2, 0.47), (LX + W / 2 + 0.12, LY - 0.1, 1.2), 0.025, 0.05),
                      K.beam((LX + W / 2 + 0.12, LY + 0.2, 0.23), (LX + W / 2 + 0.12, LY - 0.1, 0.58), 0.025, 0.05)),
      m['rubber'], 'Details')

# ---------- пропиточная линия: ванна с маслом и три вала ----------
BX, BY = 0.2, -0.25
BW, BD = 0.85, 0.7
B.add('bath', K.merge(K.box((BW, BD, 0.06), (BX, BY, 0.42)),
                      K.box((BW, 0.05, 0.4), (BX, BY - BD / 2, 0.62)), K.box((BW, 0.05, 0.4), (BX, BY + BD / 2, 0.62)),
                      K.box((0.05, BD, 0.4), (BX - BW / 2, BY, 0.62)), K.box((0.05, BD, 0.4), (BX + BW / 2, BY, 0.62))), m['black'])
B.add('bath_legs', K.merge(*[K.box((0.06, 0.06, 0.4), (BX + sx * (BW / 2 - 0.05), BY + sy * (BD / 2 - 0.05), 0.2))
                             for sx in (-1, 1) for sy in (-1, 1)]), m['steel_d'])
B.add('oil_surface', K.box((BW - 0.1, BD - 0.1, 0.02), (BX, BY, 0.74)), m['oil'])
B.add('bath_rim', K.merge(K.box((BW + 0.06, 0.06, 0.04), (BX, BY - BD / 2, 0.84)), K.box((BW + 0.06, 0.06, 0.04), (BX, BY + BD / 2, 0.84))),
      K2.roll_mat('x'))
B.node('rollers', (BX, BY, 0.8))
RZS = ((BX - 0.32, 1.02), (BX, 0.66), (BX + 0.32, 1.02))
for k, (x, z) in enumerate(RZS):
    nd = 'roller_%d' % (k + 1)
    B.node(nd, (x, BY, z), parent='rollers')
    e = 0.06 if k != 1 else -0.03             # нижний вал — в масле, внутри ванны (прежде торец торчал белым окошком)
    B.add(nd, K.merge(K.cyl((x, BY - BD / 2 - e, z), (x, BY + BD / 2 + e, z), 0.07, 14)), K2.roll_mat('y'), nd)
B.add('roller_cheeks', K.merge(*[K.box((0.9, 0.04, 0.12), (BX, BY + s * (BD / 2 + 0.08), 1.02)) for s in (-1, 1)],
                               *[K.box((0.04, 0.04, 0.5), (BX + dx, BY + s * (BD / 2 + 0.08), 0.8)) for dx in (-0.32, 0.32) for s in (-1, 1)]),
      m['steel_d'])
# ткань: светлая до ванны, чёрная после
FW = 0.6
B.add('fabric_in', K.merge(K.beam((LX + 0.42, BY, 0.82), (BX - 0.32, BY, 1.09), FW, 0.012, up=(0, 0, 1))), m['canvas'])
B.add('fabric_dip', K.merge(K.beam((BX - 0.32, BY, 0.95), (BX - 0.03, BY, 0.59), 0.012, FW, up=(0, 1, 0))), m['canvas'])
# сливной кран спереди у дна ванны (вместо торца вала)
VX_ = BX + 0.28
B.add('bath_drain', K.merge(K.HQ['raw_tube']([(VX_, BY - BD / 2 + 0.01, 0.5), (VX_, BY - BD / 2 - 0.08, 0.5)], 0.018, 32),
                            K.HQ['raw_tube']([(VX_, BY - BD / 2 - 0.08, 0.5), (VX_, BY - BD / 2 - 0.14, 0.5)], 0.026, 32),
                            K.HQ['raw_tube']([(VX_, BY - BD / 2 - 0.14, 0.5), (VX_, BY - BD / 2 - 0.165, 0.49),
                                              (VX_, BY - BD / 2 - 0.17, 0.43)], 0.014, 16)), m['steel_d'], 'Details')
B.add('bath_drain_lever', K.box((0.13, 0.022, 0.02), (VX_ + 0.06, BY - BD / 2 - 0.11, 0.535), r=0.006), m['yellow'], 'Details')

# ---------- сушильная рама справа: лента из ванны вверх, поверху вправо и петлями обратно влево ----------
# (с игровой камеры с юго-востока ближняя ветвь — петля, а не сплошное полотно до земли: петли, просветы
# и мягкие изгибы читаются; последняя ветвь — у дальнего, левого края рамы, к товарному рулону)
DX0, DX1 = 0.77, 1.39
DY0, DY1 = BY - 0.42, BY + 0.42
DZ = 2.68
TKX = 0.97                                  # товарный рулон — под последней ветвью
K2.rolled(B, 'dryer_frame', [K.box((0.06, 0.06, DZ), (x, y, DZ / 2)) for x in (DX0, DX1) for y in (DY0, DY1)] +
          [K.box((0.06, DY1 - DY0, 0.06), (x, (DY0 + DY1) / 2, DZ)) for x in (DX0, DX1)] +
          [K.box((DX1 - DX0, 0.06, 0.06), ((DX0 + DX1) / 2, y, z)) for y in (DY0, DY1) for z in (DZ, 0.5)])
RR = 0.05
RG, RC = (0.83, 2.55), (1.31, 2.55)         # верхние валы: входной и дальний
RB, RA = (1.09, 2.3), (0.87, 2.3)           # валы петель
B.add('dryer_rolls', K.merge(*[K.cyl((x, DY0, z), (x, DY1, z), RR, 12) for x, z in (RG, RC, RB, RA)]), m['steel_d'])
rt = RR + 0.006
L1, L2 = 1.56, 1.28                         # петли разной глубины: дальняя глубже и видна под ближней
path = [(BX + 0.03, 0.59), (BX + 0.22, 0.86)]
path += K2.arc_pts(BX + 0.32, 1.02, 0.076, 175, 60, 4)
path += K2.arc_pts(RG[0], RG[1], rt, 180, 90, 4)
path += K2.arc_pts(RC[0], RC[1], rt, 90, 0, 4)
path += K2.arc_pts((RC[0] + rt + RB[0] + rt) / 2, L1, (RC[0] - RB[0]) / 2, 0, -180, 10)
path += K2.arc_pts(RB[0], RB[1], rt, 0, 180, 6)
path += K2.arc_pts((RB[0] - rt + RA[0] + rt) / 2, L2, (RB[0] - RA[0] - 2 * rt) / 2, 0, -180, 6)
path += K2.arc_pts(RA[0], RA[1], rt, 0, 180, 6)
path += [(RA[0] - rt, 1.5), (TKX - 0.18, 0.86)]
path += K2.arc_pts(TKX, 0.75, 0.176, 170, 225, 3)
B.add('fabric_festoon', K2.ribbon(path, BY - FW / 2, BY + FW / 2, 0.012), m['fab'])
B.node('take_up', (TKX, BY, 0.75))
B.add('take_up', K.merge(K.cyl((TKX, BY - 0.33, 0.75), (TKX, BY + 0.33, 0.75), 0.17, 16)),
      m['black'], 'take_up')
B.add('take_up_axle', K.cyl((TKX, DY0 - 0.04, 0.75), (TKX, DY1 + 0.04, 0.75), 0.03, 8), m['steel_d'])
B.add('drip_tray', K.box((0.56, 0.9, 0.05), ((DX0 + DX1) / 2 + 0.04, BY, 0.065)), m['tin'])
B.add('drips', K.merge(K.box((0.4, 0.7, 0.012), ((DX0 + DX1) / 2 + 0.06, BY, 0.095))), m['oil'], 'Details')
# канистра масла у ванны
B.add('oil_can', K.merge(K.box((0.28, 0.16, 0.36), (BX - 0.15, BY + 0.62, 0.22), r=0.02),
                         K.cyl((BX - 0.08, BY + 0.62, 0.4), (BX - 0.08, BY + 0.62, 0.46), 0.03, 8)), m['yellow'])

# ---------- корзина льна слева спереди (fiber_in) ----------
FX, FY = -1.15, -1.12
B.add('basket', K2.lathe_at([(0.0, 0.04), (0.22, 0.04), (0.3, 0.45), (0.27, 0.45), (0.19, 0.08), (0.0, 0.08)], (FX, FY, 0.0), 14),
      m['burlap'])
B.add('flax', K.merge(*[K.cyl((FX + rnd.uniform(-0.12, 0.12), FY + rnd.uniform(-0.12, 0.12), 0.25),
                              (FX + rnd.uniform(-0.25, 0.25), FY + rnd.uniform(-0.2, 0.2), 0.62), 0.035, 5) for _ in range(9)]),
      m['canvas'], 'Details')

# ---------- стеллаж рулонов справа спереди (out_rolls) ----------
RX, RY = 0.75, -1.0
B.add('roll_rack', K.merge(K.box((0.95, 0.42, 0.04), (RX, RY, 0.36)),
                           *[K.box((0.05, 0.05, 0.36), (RX + dx, RY + dy, 0.18)) for dx in (-0.44, 0.44) for dy in (-0.17, 0.17)]),
      m['plank_y'])
B.node('out_rolls', (RX, RY, 0.38))
for s in range(3):
    nd = 'out_rolls_%d' % (s + 1)
    x = RX - 0.3 + s * 0.3
    B.node(nd, (x, RY, 0.38), parent='out_rolls')
    B.add(nd, K.merge(K.cyl((x, RY - 0.18, 0.5), (x, RY + 0.18, 0.5), 0.12, 14)), m['black'], nd)
B.add('cable', K.tube([(LX - 0.2, LY + W / 2 + 0.38, 0.35), (LX - 0.5, LY + W / 2 + 0.5, 0.1), (LX - 0.65, LY + W / 2 + 0.5, 0.04)],
                      0.016, 5), m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (-0.45, -1.35, 0), K.FACE_N)
B.empty('fiber_in', (FX, FY, 0.55))
B.empty('bubble', (-0.75, 0.2, 2.6))
B.empty('ready', (0.6, -1.35, 1.7))
B.empty('fx_drip', (1.15, BY, 0.6))           # капли с петель (место — как раньше)

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'loom_2.blend'))

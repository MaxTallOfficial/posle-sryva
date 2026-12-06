# Ткацкий станок ур. 2 — loom_2 (Каталог 2.3, таблица уровней): эпоха «крепко». Механический ткацкий станок на
# стальной станине (слева сзади: нити основы, ремизки, батан, товарный вал, электромотор с маховиком на ремне) и
# пропиточная линия вдоль фасада: ткань идёт с товарного вала в чёрную ванну с золотистым маслом через три вала,
# выходит чёрной прорезиненной и поднимается на сушильную раму (справа, 2,4 м), с неё наматывается в чёрный рулон.
# Слева спереди — корзина льна (fiber_in), справа спереди — стеллаж чёрных рулонов (out_rolls, 3 ступени).
# Рецепт виден: 40 досок (настил, корзина, стеллаж), 10 стали (станина, рама, валы), 5 масла (ванна, канистра).
# Площадка 3 × 2,5 м → 2 × 2 клетки (3 × 3 м), как у ур. 1. Фасад — юг (−Y). Высота 2,4 м.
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
K2.install()
B = K.Building('loom_2', cells=(2, 2))
m = K2.mats('steel_l', 'steel_d', 'graphite', 'rubber', 'black', 'oil', 'canvas', 'plank', 'plank_y', 'yellow', 'blue',
           'enamel', 'burlap', 'tin', 'old_h')
rnd = random.Random(52)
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
RA('loom_frame', K.merge(*fr), m['steel_l'])
RA('frame_sides', K.merge(*[K.box((0.03, D - 0.1, 0.9), (x, LY, 0.8)) for x in (LX - W / 2, LX + W / 2)]), m['steel_l'])
# навой (сзади) и товарный вал (спереди)
RA('warp_beam', K.merge(K.cyl((LX - W / 2 + 0.05, LY + 0.36, 0.95), (LX + W / 2 - 0.05, LY + 0.36, 0.95), 0.13, 16)), m['blue'])
RA('cloth_beam', K.merge(K.cyl((LX - W / 2 + 0.05, LY - 0.4, 0.72), (LX + W / 2 - 0.05, LY - 0.4, 0.72), 0.1, 16)), m['canvas'])
# нити основы: полотно от навоя к батану
RA('warp', K.merge(K.box((W - 0.2, 0.62, 0.012), (LX, LY + 0.02, 1.0), rot=(-3, 0, 0))), m['yellow'])
RA('warp_b', K.merge(*[K.box((0.04, 0.62, 0.014), (LX - 0.45 + k * 0.15, LY + 0.02, 1.003), rot=(-3, 0, 0)) for k in range(7)]),
      m['blue'], 'Details')
RN('heddles', (LX, LY + 0.1, 1.15))
RA('heddles', K.merge(*[K.box((W - 0.16, 0.04, 0.42), (LX, LY + 0.1 + dy, 1.12)) for dy in (-0.05, 0.05)]), m['steel_d'], 'heddles')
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
      m['steel_l'])
B.node('rollers', (BX, BY, 0.8))
RZS = ((BX - 0.32, 1.02), (BX, 0.66), (BX + 0.32, 1.02))
for k, (x, z) in enumerate(RZS):
    nd = 'roller_%d' % (k + 1)
    B.node(nd, (x, BY, z), parent='rollers')
    B.add(nd, K.merge(K.cyl((x, BY - BD / 2 - 0.06, z), (x, BY + BD / 2 + 0.06, z), 0.07, 14)), m['steel_l'], nd)
B.add('roller_cheeks', K.merge(*[K.box((0.9, 0.04, 0.12), (BX, BY + s * (BD / 2 + 0.08), 1.02)) for s in (-1, 1)],
                               *[K.box((0.04, 0.04, 0.5), (BX + dx, BY + s * (BD / 2 + 0.08), 0.8)) for dx in (-0.32, 0.32) for s in (-1, 1)]),
      m['steel_d'])
# ткань: светлая до ванны, чёрная после
FW = 0.6
B.add('fabric_in', K.merge(K.beam((LX + 0.42, BY, 0.82), (BX - 0.32, BY, 1.09), FW, 0.012, up=(0, 0, 1))), m['canvas'])
B.add('fabric_dip', K.merge(K.beam((BX - 0.32, BY, 0.95), (BX - 0.03, BY, 0.59), 0.012, FW, up=(0, 1, 0))), m['canvas'])
B.add('fabric_out', K.merge(K.beam((BX + 0.03, BY, 0.59), (BX + 0.32, BY, 0.95), 0.012, FW, up=(0, 1, 0)),
                            K.beam((BX + 0.36, BY, 1.08), (1.0, BY, 2.28), 0.012, FW, up=(0, 1, 0))), m['black'])

# ---------- сушильная рама справа ----------
DX0, DX1 = 0.95, 1.35
DY0, DY1 = BY - 0.42, BY + 0.42
B.add('dryer_frame', K.merge(*[K.box((0.06, 0.06, 2.35), (x, y, 1.175)) for x in (DX0, DX1) for y in (DY0, DY1)],
                             *[K.box((0.06, DY1 - DY0, 0.06), (x, (DY0 + DY1) / 2, 2.35)) for x in (DX0, DX1)],
                             *[K.box((DX1 - DX0, 0.06, 0.06), ((DX0 + DX1) / 2, y, z)) for y in (DY0, DY1) for z in (2.35, 0.5)]),
      m['steel_l'])
B.add('dryer_rolls', K.merge(*[K.cyl((x, DY0, 2.28), (x, DY1, 2.28), 0.05, 12) for x in (DX0 + 0.05, DX1 - 0.05)]), m['steel_d'])
B.add('fabric_festoon', K.merge(K.beam((DX0 + 0.05, BY, 2.33), (DX1 - 0.05, BY, 2.33), 0.012, FW, up=(0, 1, 0)),
                                K.beam((DX1 - 0.02, BY, 2.28), (DX1 - 0.02, BY, 0.9), FW, 0.012, up=(1, 0, 0)),
                                K.beam((DX0 + 0.12, BY, 2.2), (DX0 + 0.12, BY, 1.15), FW, 0.012, up=(1, 0, 0))), m['black'])
B.node('take_up', ((DX0 + DX1) / 2, BY, 0.75))
B.add('take_up', K.merge(K.cyl(((DX0 + DX1) / 2 - 0.0, BY - 0.33, 0.75), ((DX0 + DX1) / 2, BY + 0.33, 0.75), 0.17, 16)),
      m['black'], 'take_up')
B.add('take_up_axle', K.cyl(((DX0 + DX1) / 2, DY0 - 0.04, 0.75), ((DX0 + DX1) / 2, DY1 + 0.04, 0.75), 0.03, 8), m['steel_d'])
B.add('drip_tray', K.box((0.5, 0.9, 0.05), ((DX0 + DX1) / 2, BY, 0.065)), m['tin'])
B.add('drips', K.merge(K.box((0.36, 0.7, 0.012), ((DX0 + DX1) / 2, BY, 0.095))), m['oil'], 'Details')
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
B.empty('fx_drip', ((DX0 + DX1) / 2, BY, 0.6))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'loom_2.blend'))

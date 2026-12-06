# Патронный пресс ур. 3 — ammo_press_3 (Каталог 2.3, таблица уровней): эпоха «трофейное». Закрытый бокс из
# блоков (бронебойные снаряжают за стенкой), верх и восточный бок обшиты дюралем на заклёпках; в фасаде —
# гермодверь бункера со штурвалом в раме с жёлто-чёрной разметкой ГО (рецепт виден: 4 гермомеханизма);
# на крыше — воронка-бункер подачи на раме (примета издалека, 3,0 м); из восточной стены выходит лоток
# выдачи с лентой на стол с коробками бронебойных патронов (out_boxes, 3 ступени); сзади — вытяжная труба.
# Рецепт: 40 блоков (бокс), 20 легированной стали (рама воронки, дверь), 10 дюраля (обшивка).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м), как у ур. 1–2. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлый дюраль / тёмный бокс (блоки под копотью, дверь) / жёлто-чёрная разметка ГО на двери.
# Подвижное: hopper (воронка трясётся), hatch (гермодверь на петлях, ось Z) → hermo_wheel (штурвал, ось Y),
# belt (лента выдачи — сдвиг текстуры), out_boxes → out_boxes_1…3.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/ammo_press_3/build_ammo_press_3.py        (→ ammo_press_3.blend)
#   python3 art/source/lib/blender_run.py art/source/ammo_press_3/export_ammo_press_3.py       (→ art/export/ammo_press_3.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/ammo_press_3.glb cells=3x2 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/ammo_press_3.glb kind=building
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
B = K.Building('ammo_press_3', cells=(3, 2))
m = K2.mats('block', 'dural', 'alloy', 'steel_d', 'steel_l', 'hz_y', 'hz_k', 'rubber', 'graphite', 'brass', 'concrete',
           'white_p')
rnd = random.Random(63)
B.node('Details')

# ---------- бокс из блоков ----------
X0, X1, Y0, Y1 = -1.35, 0.55, -0.55, 0.95
NR = 11
ZT = NR * 0.2
B.add('slab', K.box((X1 - X0 + 0.3, Y1 - Y0 + 0.3, 0.1), ((X0 + X1) / 2, (Y0 + Y1) / 2, 0.05), r=0.02), m['concrete'])
DX0, DX1 = -0.75, 0.05                         # проём двери в фасаде
walls = [KP.block_wall(X0, DX0, Y0 + 0.1, 0.1, NR, t=0.2, seed=1, r=0.0),
         KP.block_wall(DX1, X1, Y0 + 0.1, 0.1, NR, t=0.2, seed=2, r=0.0),
         KP.block_wall(DX0, DX1, Y0 + 0.1, 0.1 + 1.8, 2, t=0.2, seed=3, r=0.0),
         KP.block_wall(X0, X1, Y1 - 0.1, 0.1, NR, t=0.2, seed=4, r=0.0),
         KP.block_wall(Y0 + 0.2, Y1 - 0.2, X0 + 0.1, 0.1, NR, t=0.2, seed=5, along='Y', r=0.0)]
B.add('box_walls', K.merge(*walls), m['block'])
# дюраль: крыша с выносом и восточный бок
B.add('roof', K.merge(K.box((X1 - X0 + 0.16, Y1 - Y0 + 0.16, 0.06), ((X0 + X1) / 2, (Y0 + Y1) / 2, ZT + 0.13)),
                      K.box((X1 - X0 + 0.16, 0.04, 0.16), ((X0 + X1) / 2, Y0 - 0.06, ZT + 0.08))), m['dural'])
_sh, _fo = K2.seam_roof(X0 - 0.07, X1 + 0.07, Y0 - 0.07, Y1 + 0.07, ZT + 0.172, ZT + 0.172, n=4, t=0.02)   # листы с фальцами
B.add('roof_sheets', _sh, m['dural'])
B.add('roof_folds', _fo, m['dural'])
pan = [K.box((0.04, (Y1 - Y0) / 3 - 0.01, ZT - 0.05), (X1 + 0.02, Y0 + (Y1 - Y0) * (k + 0.5) / 3, 0.1 + (ZT - 0.05) / 2))
       for k in range(3)]
B.add('east_cladding', K.merge(*pan), m['dural'])
B.add('cladding_rivets', K.merge(*[K2.rivets((X1 + 0.045, Y0 + 0.05, z), (X1 + 0.045, Y1 - 0.05, z), 9, 0.018, 'X')
                                   for z in (0.25, 1.2, ZT - 0.05)],
                                 K2.rivets((X0, Y0 - 0.085, ZT + 0.08), (X1, Y0 - 0.085, ZT + 0.08), 10, 0.018, 'Y')),
      m['dural'], 'Details')

# ---------- гермодверь: рама с разметкой ГО, створка, штурвал ----------
DCX, DZ0, DZ1 = (DX0 + DX1) / 2, 0.12, 1.9
FY = Y0 - 0.02
B.add('door_frame', K.merge(K.box((DX1 - DX0 + 0.2, 0.12, 0.12), (DCX, FY, DZ1 + 0.02)),
                            K.box((0.12, 0.12, DZ1 - DZ0), (DX0 - 0.04, FY, (DZ0 + DZ1) / 2)),
                            K.box((0.12, 0.12, DZ1 - DZ0), (DX1 + 0.04, FY, (DZ0 + DZ1) / 2)),
                            K.box((DX1 - DX0 + 0.2, 0.14, 0.1), (DCX, FY, DZ0 - 0.0))), m['alloy'])
hy, hk = [], []
for p0, p1 in (((DX0 - 0.1, FY - 0.065, DZ1 + 0.02), (DX1 + 0.1, FY - 0.065, DZ1 + 0.02)),
               ((DX0 - 0.04, FY - 0.065, DZ0 + 0.05), (DX0 - 0.04, FY - 0.065, DZ1 - 0.04)),
               ((DX1 + 0.04, FY - 0.065, DZ0 + 0.05), (DX1 + 0.04, FY - 0.065, DZ1 - 0.04))):
    a, b = K2.hazard_band(p0, p1, 0.1, 0.012, 8, up=(0, 1, 0) if p0[2] == p1[2] else (1, 0, 0))
    hy.append(a)
    hk.append(b)
B.add('door_stripes_y', K.merge(*hy), m['hz_y'])
B.add('door_stripes_k', K.merge(*hk), m['hz_k'])
B.node('hatch', (DX0 + 0.02, FY - 0.06, DZ0))
B.add('door_leaf', K.merge(K.box((DX1 - DX0 - 0.06, 0.1, DZ1 - DZ0 - 0.08), (DCX, FY - 0.08, (DZ0 + DZ1) / 2), r=0.06),
                           K.box((DX1 - DX0 - 0.22, 0.03, DZ1 - DZ0 - 0.3), (DCX, FY - 0.14, (DZ0 + DZ1) / 2), r=0.04)),
      m['alloy'], 'hatch')
B.add('door_hinges', K.merge(*[K.cyl((DX0 + 0.0, FY - 0.08, z - 0.12), (DX0 + 0.0, FY - 0.08, z + 0.12), 0.05, 10)
                               for z in (DZ0 + 0.35, DZ1 - 0.35)]), m['steel_d'], 'hatch')
B.add('door_dogs', K.merge(*[K.box((0.12, 0.05, 0.06), (DX1 - 0.06, FY - 0.14, z)) for z in (DZ0 + 0.3, (DZ0 + DZ1) / 2, DZ1 - 0.3)]),
      m['steel_d'], 'hatch')
B.node('hermo_wheel', (DCX, FY - 0.2, (DZ0 + DZ1) / 2 + 0.05), parent='hatch')
B.add('hermo_wheel', K2.handwheel((DCX, FY - 0.2, (DZ0 + DZ1) / 2 + 0.05), 0.25, axis='Y', spokes=4), m['hz_y'], 'hermo_wheel')

# ---------- воронка-бункер на крыше (hopper трясётся) ----------
HX, HY = -0.55, 0.3
HZ = ZT + 0.16
B.add('hopper_frame', K.merge(*[K.box((0.06, 0.06, 0.55), (HX + sx * 0.38, HY + sy * 0.32, HZ + 0.275)) for sx in (-1, 1) for sy in (-1, 1)],
                              *[K.box((0.82, 0.06, 0.06), (HX, HY + sy * 0.32, HZ + 0.5)) for sy in (-1, 1)]), m['alloy'])
B.node('hopper', (HX, HY, HZ + 0.4))
hop = geo.bm_lathe([(0.1, HZ + 0.15), (0.12, HZ + 0.15), (0.55, HZ + 0.75), (0.55, HZ + 0.9), (0.5, HZ + 0.9), (0.0, HZ + 0.6)], seg=4)
for v in hop.verts:
    v.co.rotate(__import__('mathutils').Euler((0, 0, math.radians(45))))
    v.co.y *= 0.85
geo.move(hop, Vector((HX, HY, 0)))
B.add('hopper', hop, m['dural'], 'hopper')
B.add('hopper_neck', K.cyl((HX, HY, HZ + 0.18), (HX, HY, HZ - 0.02), 0.09, 10), m['steel_d'], 'hopper')
B.add('hopper_load', K.merge(*[K.HQ['raw_tube']([(HX - 0.25 + i * 0.1, HY - 0.2 + j * 0.1, HZ + 0.84),
                                                  (HX - 0.25 + i * 0.1, HY - 0.2 + j * 0.1, HZ + 0.88)], 0.03, 16)
                               for i in range(6) for j in range(5)]), m['brass'], 'Details')      # гильзы россыпью: 16 граней
B.add('vibrator', K.box((0.16, 0.14, 0.14), (HX + 0.4, HY, HZ + 0.62), r=0.02), m['graphite'], 'hopper')
B.add('vent', K.merge(K.cyl((0.2, 0.65, HZ), (0.2, 0.65, 2.95), 0.09, 12), K.cyl((0.2, 0.65, 2.95), (0.2, 0.65, 3.0), 0.14, 12)),
      m['steel_d'])

# ---------- лоток выдачи с лентой (belt) и стол готового ----------
CY = -0.05
CZ0, CZ1 = 1.05, 0.95
CX0, CX1 = X1 + 0.04, 1.6
B.add('conveyor_frame', K.merge(*[K.box((CX1 - CX0, 0.05, 0.12), ((CX0 + CX1) / 2, CY + s * 0.2, (CZ0 + CZ1) / 2 - 0.04)) for s in (-1, 1)],
                                *[K.box((0.05, 0.05, CZ1 - 0.1), (x, CY + s * 0.2, (CZ1 - 0.1) / 2)) for x in (CX1 - 0.1,) for s in (-1, 1)],
                                *[K.cyl((x, CY - 0.2, (CZ0 + CZ1) / 2), (x, CY + 0.2, (CZ0 + CZ1) / 2), 0.05, 10) for x in (CX0 + 0.05, CX1 - 0.05)]),
      m['steel_d'])
B.node('belt', ((CX0 + CX1) / 2, CY, (CZ0 + CZ1) / 2 + 0.06))
B.add('belt', K.box((CX1 - CX0, 0.36, 0.02), ((CX0 + CX1) / 2, CY, (CZ0 + CZ1) / 2 + 0.055)), m['rubber'], 'belt')
B.add('wall_port', K.box((0.1, 0.5, 0.36), (X1 + 0.06, CY, CZ0 + 0.12)), m['alloy'])
B.add('flaps', K.box((0.03, 0.4, 0.26), (X1 + 0.12, CY, CZ0 + 0.14)), m['rubber'], 'Details')
OX, OY, OZ = 1.6, -0.85, 0.85
B.add('out_table', K.merge(K.box((0.7, 0.5, 0.05), (OX, OY, OZ - 0.025)),
                           *[K.box((0.05, 0.05, OZ - 0.05), (OX + dx, OY + dy, (OZ - 0.05) / 2)) for dx in (-0.3, 0.3) for dy in (-0.2, 0.2)]),
      m['steel_d'])
B.node('out_boxes', (OX, OY, OZ))
for s in range(3):
    nd = 'out_boxes_%d' % (s + 1)
    z = OZ + s * 0.12
    B.node(nd, (OX, OY, z), parent='out_boxes')
    bx = [K.box((0.2, 0.14, 0.11), (OX + dx, OY + dy, z + 0.055), r=0.008, rot=(0, 0, rnd.uniform(-6, 6)))
          for dx, dy in ((-0.11, -0.08), (0.11, -0.08), (0.0, 0.1))]
    B.add(nd, K.merge(*bx), K.mat('olive'), nd)
B.add('cable', K.tube([(X1 + 0.05, 0.7, 1.6), (X1 + 0.25, 0.8, 0.8), (X1 + 0.3, 0.85, 0.03)], 0.02, 5), m['rubber'], 'Details')
B.add('stencil', K.box((0.5, 0.02, 0.3), (-1.0, Y0 - 0.005, 1.35)), m['hz_y'], 'Details')

# ---------- пустышки ----------
B.empty('use', (1.0, -1.25, 0), K.FACE_N)
B.empty('bubble', (-0.55, 0.3, 3.6))
B.empty('ready', (1.55, -0.85, 1.65))
B.empty('fx_belt', (CX1, CY, CZ1 + 0.1))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'ammo_press_3.blend'))

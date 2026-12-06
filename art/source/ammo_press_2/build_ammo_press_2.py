# Патронный пресс ур. 2 — ammo_press_2 (Каталог 2.3, таблица уровней): эпоха «крепко». Револьверный пресс:
# стальная станина-тумба, задняя колонна с вылетом, сверху — поворотная головка-диск на 4 матрицы (turret,
# примета издалека, 2,6 м); электромотор с открытой медной обмоткой (акцент) на полу справа, ремень к шкиву
# на колонне; слева — стол подачи с лотками латунных гильз и пуль, справа спереди — стальной стол с
# коробками стальных патронов (out_boxes, 3 ступени). Пол — настил из блоков, позади — низкая стенка из блоков
# со стальной полкой (рецепт: 40 блоков, 20 стали, 10 меди).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м), как у ур. 1. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлая сталь / тёмная станина / медь обмотки.
# Подвижное: turret (головка поворачивается на четверть за цикл, ось Z), ram (шток вниз по Z), pulley (шкив
# на колонне, ось X), out_boxes → out_boxes_1…3.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/ammo_press_2/build_ammo_press_2.py        (→ ammo_press_2.blend)
#   python3 art/source/lib/blender_run.py art/source/ammo_press_2/export_ammo_press_2.py       (→ art/export/ammo_press_2.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/ammo_press_2.glb cells=3x2 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/ammo_press_2.glb kind=building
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
B = K.Building('ammo_press_2', cells=(3, 2))
m = K2.mats('steel_l', 'steel_d', 'graphite', 'block_l', 'copper', 'brass', 'rubber', 'cardboard', 'enamel', 'iron_c',
           'tin', 'yellow')
rnd = random.Random(62)
B.node('Details')

# ---------- пол из блоков, низкая стенка сзади с полкой ----------
fl = []
for i in range(6):
    for j in range(4):
        x = -1.5 + i * 0.6 + (0.3 if j % 2 else 0) * 0.5
        fl.append(K.box((0.58, 0.38, 0.06), (x, -0.55 + j * 0.4, 0.03), r=0.008))
B.add('floor_blocks', K.merge(*fl), m['block_l'])
B.add('back_wall', KP.block_wall(-1.9, 1.9, 1.05, 0.0, 6, bl=0.4, bh=0.2, t=0.2, seed=6, top_jag=1), m['block_l'])
B.add('wall_shelf', K.merge(K.box((1.6, 0.26, 0.04), (-0.9, 0.85, 1.25)),
                            *[K.box((0.04, 0.22, 0.2), (x, 0.86, 1.13)) for x in (-1.55, -0.25)]), m['steel_d'])
B.add('shelf_tins', K.merge(*[KP.jar((-1.45 + k * 0.22, 0.85, 1.27), 0.08, 0.16, 10) for k in range(5)]), m['copper'], 'Details')

# ---------- станина-тумба и колонна ----------
PX, PY = -0.05, 0.25
B.add('press_base', K.merge(K.box((1.0, 0.85, 0.9), (PX, PY, 0.51), r=0.03), K.box((1.12, 0.95, 0.06), (PX, PY, 0.99), r=0.01)),
      m['steel_d'])
B.add('base_door', K.merge(K.box((0.5, 0.03, 0.6), (PX - 0.18, PY - 0.44, 0.5), r=0.01)), m['steel_d'])
B.add('base_handle', K.box((0.03, 0.04, 0.16), (PX + 0.02, PY - 0.47, 0.55)), m['steel_l'], 'Details')
B.add('column', K.merge(K.box((0.36, 0.3, 1.5), (PX, PY + 0.28, 1.75), r=0.03),
                        K.box((0.42, 0.62, 0.32), (PX, PY + 0.06, 2.2), r=0.04)), m['graphite'])
# головка-диск на 4 матрицы
TCX, TCY = PX, PY - 0.12
B.node('turret', (TCX, TCY, 2.36))
tur = [K.disc((TCX, TCY, 2.42), 0.5, 0.12, 'Z', 24), K.disc((TCX, TCY, 2.52), 0.16, 0.08, 'Z', 14)]
for k in range(4):
    a = math.radians(45 + 90 * k)
    x, y = TCX + 0.34 * math.cos(a), TCY + 0.34 * math.sin(a)
    tur.append(K.cyl((x, y, 2.6), (x, y, 2.18), 0.085, 12))
    tur.append(K.cyl((x, y, 2.62), (x, y, 2.66), 0.06, 10))
B.add('turret', K.merge(*tur), m['steel_l'], 'turret')
B.add('turret_marks', K.merge(*[K.box((0.08, 0.02, 0.06), (TCX + 0.505 * math.cos(math.radians(90 * k)),
                                                          TCY + 0.505 * math.sin(math.radians(90 * k)), 2.42),
                                      rot=(0, 0, 90 * k + 90)) for k in range(4)]), m['yellow'], 'turret')
B.node('ram', (PX, PY - 0.12, 2.04))
B.add('ram', K.merge(K.cyl((PX, PY - 0.12, 2.06), (PX, PY - 0.12, 1.32), 0.06, 12),
                     K.cyl((PX, PY - 0.12, 1.4), (PX, PY - 0.12, 1.3), 0.1, 12)), m['steel_l'], 'ram')
B.add('die_plate', K.merge(K.disc((PX, PY - 0.12, 1.06), 0.3, 0.08, 'Z', 20),
                           K.cyl((PX, PY - 0.12, 1.1), (PX, PY - 0.12, 1.18), 0.09, 12)), m['steel_l'])
# шкив на колонне, ремень к мотору
QX = PX + 0.24
B.node('pulley', (QX, PY + 0.28, 2.0))
B.add('pulley', KP.spoked_wheel((QX, PY + 0.28, 2.0), 0.24, 0.035, 4, axis='X'), m['steel_l'], 'pulley')
MX, MY = 0.95, 0.5
B.add('belt', K.merge(K.beam((QX + 0.02, PY + 0.28 + 0.23, 2.0), (MX - 0.25, MY + 0.12, 0.42), 0.025, 0.06),
                      K.beam((QX + 0.02, PY + 0.28 - 0.23, 2.0), (MX - 0.25, MY - 0.12, 0.42), 0.025, 0.06)), m['rubber'])

# ---------- мотор с открытой медной обмоткой ----------
B.add('motor_frame', K.merge(K.box((0.7, 0.55, 0.08), (MX, MY, 0.1), r=0.01),
                             *[K2.lathe_at([(0.0, 0.0), (0.3, 0.0), (0.3, 0.06), (0.0, 0.06)], (MX + s * 0.27, MY, 0.42), 18)
                               for s in (-1, 1)]), m['steel_d'])
# обмотка: одно тело вращения 64 сегмента с волнистым профилем — 5 витков (4 точки на виток), вместо 5 торов
prof = []
for i in range(21):
    t_ = i / 4.0
    prof.append((0.25 + 0.05 * math.cos(2 * math.pi * t_), -0.225 + 0.09 * t_))
coil = geo.bm_lathe(prof, seg=64, axis='X', cap0=False, cap1=False)
geo.move(coil, Vector((MX, MY, 0.42)))
B.add('motor_coils', coil, m['copper'], smooth=True)
B.add('motor_end', K.merge(*[K.disc((MX + s * 0.3, MY, 0.42), 0.3, 0.06, 'X', 18) for s in (-1, 1)],
                           K.cyl((MX - 0.33, MY, 0.42), (MX - 0.42, MY, 0.42), 0.06, 10)), m['steel_d'])
B.add('motor_feet', K.merge(*[K.box((0.1, 0.5, 0.26), (MX + s * 0.3, MY, 0.24)) for s in (-1, 1)]), m['steel_d'])
B.add('motor_box', K.box((0.18, 0.14, 0.14), (MX, MY - 0.32, 0.6), r=0.01), m['graphite'], 'Details')
B.add('cable', K.tube([(MX, MY - 0.32, 0.55), (MX + 0.3, MY - 0.2, 0.2), (MX + 0.5, MY + 0.2, 0.04)], 0.018, 5), m['rubber'], 'Details')

# ---------- стол подачи слева: лотки гильз и пуль ----------
FX, FY, FZ = -1.2, -0.1, 0.9
B.add('feed_table', K.merge(K.box((0.9, 0.6, 0.05), (FX, FY, FZ - 0.025)),
                            *[K.box((0.05, 0.05, FZ - 0.05), (FX + dx, FY + dy, (FZ - 0.05) / 2)) for dx in (-0.4, 0.4) for dy in (-0.25, 0.25)]),
      m['steel_d'])
B.add('trays', K.merge(K.box((0.34, 0.26, 0.05), (FX - 0.2, FY - 0.08, FZ + 0.025)), K.box((0.34, 0.26, 0.05), (FX + 0.2, FY - 0.08, FZ + 0.025))),
      m['tin'])
cases = []
for t, (ox, mat) in enumerate(((FX - 0.2, 'brass'), (FX + 0.2, 'iron_c'))):
    pts = [K.HQ['raw_lathe']([(0.0, FZ + 0.05), (0.022, FZ + 0.05), (0.022, FZ + 0.1), (0.014, FZ + 0.115), (0.0, FZ + 0.118)], seg=16)
           for i in range(4) for j in range(4)]                     # гильзы Ø 4,4 см — мелочь, их 32: 16 граней
    for b_, (i, j) in zip(pts, [(i, j) for i in range(4) for j in range(4)]):
        geo.move(b_, Vector((ox - 0.12 + i * 0.08, FY - 0.17 + j * 0.06, 0)))
    B.add('cases_%d' % t, K.merge(*pts), m[mat], 'Details')
B.add('chute', K.merge(K.beam((FX + 0.4, FY + 0.15, FZ + 0.05), (PX - 0.3, PY - 0.12, 1.12), 0.12, 0.03)), m['steel_l'])

# ---------- стол готового справа спереди (out_boxes) ----------
OX, OY, OZ = 1.25, -0.8, 0.85
B.add('out_table', K.merge(K.box((0.8, 0.55, 0.05), (OX, OY, OZ - 0.025)),
                           *[K.box((0.05, 0.05, OZ - 0.05), (OX + dx, OY + dy, (OZ - 0.05) / 2)) for dx in (-0.35, 0.35) for dy in (-0.22, 0.22)]),
      m['steel_d'])
B.node('out_boxes', (OX, OY, OZ))
for s in range(3):
    nd = 'out_boxes_%d' % (s + 1)
    z = OZ + s * 0.12
    B.node(nd, (OX, OY, z), parent='out_boxes')
    bx = [K.box((0.2, 0.14, 0.11), (OX + dx, OY + dy, z + 0.055), r=0.008, rot=(0, 0, rnd.uniform(-6, 6)))
          for dx, dy in ((-0.11, -0.08), (0.11, -0.08), (0.0, 0.1))]
    B.add(nd, K.merge(*bx), m['cardboard'], nd)
B.add('slide', K.merge(K.beam((PX + 0.3, PY - 0.3, 1.05), (OX - 0.2, OY + 0.1, OZ + 0.1), 0.14, 0.03)), m['steel_l'])

# ---------- пустышки ----------
B.empty('use', (0.75, -1.25, 0), K.FACE_N)
B.empty('bubble', (-0.9, 0.5, 2.7))
B.empty('ready', (1.25, -0.8, 1.6))
B.empty('fx_press', (PX, PY - 0.12, 1.2))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'ammo_press_2.blend'))

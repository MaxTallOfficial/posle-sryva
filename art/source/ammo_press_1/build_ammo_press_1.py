# Патронный пресс ур. 1 — ammo_press_1 (Каталог 2.3, таблица уровней): тяжёлый верстак с крупным ручным прессом
# для снаряжения патронов — чугунная О-образная станина, шток с матрицей, длинный рычаг с шаром; на столе —
# порохомер-воронка, лотки с латунными гильзами и пулями; позади — защитная стенка из светлых блоков в рост
# (порох) с короткими боковыми щёками, на ней полка с банками пороха и табличка; под столом — бочонок пороха;
# справа на столе — коробки готовых патронов (out_boxes, 3 ступени).
# Рецепт виден: 30 блоков (стенка), 20 железа (станина пресса, уголки), 5 меди (латунь гильз, медные банки).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м). Фасад — юг (−Y). Высота 2,4 м (стенка с полкой).
# Круг качества 2026-12-06: K.hq (круглое 64: шток, рычаг, порохомер, бочонок, банки), О-станина 32 × 40,
# блоки — concrete_cinder, коробки — гофрокартон, бочонок — орех, огнетушитель на стенке; гильзы и пули в лотках —
# мелочь Details по 16 сегментов (их 28).
# Тона: светлые блоки стенки / тёмная станина пресса / латунь гильз.
# Подвижное («идёт работа»): lever — рычаг качается (шарнир по X), ram — шток опускается (вдоль Z).
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/ammo_press_1/build_ammo_press_1.py                         (→ ammo_press_1.blend)
#   $T/brun.sh -f art/source/ammo_press_1/ammo_press_1.blend art/source/ammo_press_1/export_ammo_press_1.py   (→ art/export/ammo_press_1.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/ammo_press_1.glb cells=3x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/ammo_press_1.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, items_s2 as IT, geo

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
KP.install_hq()             # ткань, жесть, картон, эмаль, стекло — с читаемым рисунком (kit_p1.PAL_P1_HQ)
B = K.Building('ammo_press_1', cells=(3, 2))
K.PAL['block_l'] = ('concrete_cinder', '#C2BEB2', 0.3, 0.8, dict(under='#A8A294', fade='#D0CCC2'), {})
m = K.mats('block_l', 'plank', 'old', 'old_h', 'dark', 'iron_c', 'steel', 'steel_l', 'brass', 'copper', 'graphite',
           'cardboard', 'enamel', 'rubber', 'soot', 'yellow', 'walnut', 'white')
rnd = random.Random(71)
B.node('Details')


def small_cyl(x, y, z0, z1, r, seg=16):
    """гильза или пуля в лотке (мелочь из Details, Ø 3–4 см): 16 сегментов — их здесь десятки"""
    bm = K.HQ['raw_lathe']([(0.0, z0), (r, z0), (r, z1), (r * 0.6, z1 + r * 0.4), (0.0, z1 + r * 0.5)], seg=seg)
    geo.move(bm, Vector((x, y, 0)))
    return bm

# ---------- защитная стенка из блоков (в рост) со щёками ----------
WY = 0.95
WX0, WX1 = -1.75, 1.75
B.add('wall', K.merge(KP.block_wall(WX0, WX1, WY, 0.0, 10, seed=5, top_jag=1),
                      KP.block_wall(WY - 0.75, WY - 0.1, WX0 + 0.1, 0.0, 8, seed=6, along='Y'),
                      KP.block_wall(WY - 0.75, WY - 0.1, WX1 - 0.1, 0.0, 8, seed=7, along='Y')), m['block_l'])
# полка на уголках с банками пороха и табличка
B.add('wall_shelf', K.box((1.4, 0.22, 0.035), (-0.6, WY - 0.21, 1.62)), m['plank'])
B.add('wall_brackets', K.merge(*[K.beam((x, WY - 0.12, 1.4), (x, WY - 0.3, 1.6), 0.03, 0.025) for x in (-1.15, -0.05)]),
      m['iron_c'])
B.add('powder_tins', K.merge(*[KP.jar((-1.1 + k * 0.26, WY - 0.21, 1.64), 0.07, 0.17, 10) for k in range(3)]),
      m['copper'], 'Details')
B.add('sign', K.box((0.5, 0.02, 0.34), (0.75, WY - 0.11, 1.55)), m['enamel'], 'Details')
B.add('sign_mark', K.merge(K.box((0.06, 0.006, 0.17), (0.75, WY - 0.122, 1.6)),
                           K.box((0.06, 0.006, 0.05), (0.75, WY - 0.122, 1.45))), m['soot'], 'Details')

# ---------- тяжёлый верстак ----------
TX0, TX1, TY0, TY1, TZ = -1.25, 1.25, -0.22, 0.56, 0.9
B.add('bench_top', K.merge(*[K.box((TX1 - TX0, (TY1 - TY0) / 4 - 0.01, 0.09),
                                   ((TX0 + TX1) / 2, TY0 + (TY1 - TY0) / 8 + k * (TY1 - TY0) / 4, TZ - 0.045), r=0.008)
                             for k in range(4)]), m['plank'])
legs = []
for x in (TX0 + 0.1, 0.0, TX1 - 0.1):
    for y in (TY0 + 0.08, TY1 - 0.08):
        legs.append(K.beam((x, y, 0), (x, y, TZ - 0.09), 0.12, r=0.01))
    legs.append(K.beam((x, TY0 + 0.08, 0.25), (x, TY1 - 0.08, 0.25), 0.08))
legs.append(K.beam((TX0 + 0.1, TY1 - 0.08, 0.25), (TX1 - 0.1, TY1 - 0.08, 0.25), 0.08))
B.add('bench_legs', K.merge(*legs), m['old'])
B.add('bench_shelf', K.merge(*[K.box((TX1 - TX0 - 0.2, 0.18, 0.03), (0, TY0 + 0.2 + k * 0.2, 0.3)) for k in range(3)]),
      m['old_h'])

# ---------- пресс: О-станина на плите, шток, рычаг ----------
PX, PY = 0.2, 0.06
BASE = TZ
B.add('press_base', K.box((0.44, 0.5, 0.06), (PX, PY + 0.04, BASE + 0.03), r=0.015), m['iron_c'])
# О-станина в плоскости YZ: скруглённый прямоугольник-труба
o_pts = []
ry, rz, rc = 0.17, 0.3, 0.1
cy, cz = PY + 0.06, BASE + 0.06 + rz + 0.04
for k in range(41):
    t = k / 40.0 * 2 * math.pi
    y = cy + (ry) * math.cos(t)
    z = cz + (rz) * math.sin(t)
    o_pts.append((PX, y, z))
frame = IT.bm_sweep([Vector(p) for p in o_pts], 0.055, 0.075, seg=32, cap0=False, cap1=False, up=(1, 0, 0))
B.add('press_frame', K.merge(frame, K.box((0.13, 0.12, 0.12), (PX, cy - ry, cz + rz - 0.02), r=0.02),
                             K.box((0.14, 0.16, 0.1), (PX, cy, BASE + 0.1), r=0.02)), m['iron_c'])
# шток (ram) с матрицей
RY = cy - ry
B.node('ram', (PX, RY, cz + rz))
B.add('ram', K.merge(K.cyl((PX, RY, cz - 0.08), (PX, RY, cz + rz + 0.12), 0.035, 10),
                     K.cyl((PX, RY, cz - 0.14), (PX, RY, cz - 0.08), 0.05, 10)), m['steel_l'], 'ram')
# рычаг (lever): шарнир на верхней задней части станины, ручка уходит вперёд-вниз, шар на конце
LP = Vector((PX + 0.09, cy + 0.02, cz + rz + 0.05))
B.node('lever', tuple(LP))
tip = LP + Vector((0.72, -0.62, -0.08))       # рычаг — вправо-вперёд, под правую руку героя у use
B.add('lever', K.merge(K.cyl(tuple(LP + Vector((-0.12, 0, 0))), tuple(LP + Vector((0.04, 0, 0))), 0.035, 8),
                       K.cyl(tuple(LP), tuple(LP + Vector((0.12, -0.16, 0.02))), 0.03, 8),
                       K.cyl(tuple(LP + Vector((0.12, -0.16, 0.02))), tuple(tip), 0.022, 8)), m['steel'], 'lever')
ball = geo.bm_ico(0.06, 2)
geo.move(ball, tip)
B.add('lever_ball', ball, m['graphite'], 'lever', smooth=True)
# порохомер-воронка на кронштейне
hop = geo.bm_lathe([(0.03, 0.0), (0.03, 0.06), (0.09, 0.16), (0.09, 0.3), (0.0, 0.3)], seg=12)
geo.move(hop, Vector((PX - 0.2, PY + 0.08, BASE + 0.45)))
B.add('powder_measure', K.merge(K.cyl((PX - 0.2, PY + 0.08, BASE + 0.05), (PX - 0.2, PY + 0.08, BASE + 0.45), 0.02, 6), hop),
      m['graphite'])

# ---------- лотки с гильзами и пулями, банки ----------
def tray(cx, cy_, mat_top):
    t = [K.box((0.32, 0.22, 0.05), (cx, cy_, TZ + 0.025), r=0.01)]
    tops = [small_cyl(cx - 0.11 + i * 0.073, cy_ - 0.06 + j * 0.06, TZ + 0.04, TZ + 0.095, 0.02)
            for i in range(4) for j in range(3)]
    return K.merge(*t), K.merge(*tops)


t1, c1 = tray(-0.45, 0.05, 'brass')
t2, c2 = tray(-0.85, 0.12, 'steel')
B.add('trays', K.merge(t1, t2), m['dark'])
B.add('cases', c1, m['brass'], 'Details', smooth=True)
B.add('bullets', c2, m['copper'], 'Details', smooth=True)
B.add('case_box', K.merge(K.box((0.3, 0.24, 0.12), (-0.55, 0.38, TZ + 0.06))), m['cardboard'])
B.add('case_pile', K.merge(*[small_cyl(-0.65 + i * 0.07, 0.36 + (i % 2) * 0.05, TZ + 0.12, TZ + 0.17, 0.022)
                             for i in range(4)]), m['brass'], 'Details', smooth=True)

# ---------- бочонок пороха под столом ----------
keg = geo.bm_lathe([(0.0, 0.0), (0.17, 0.0), (0.2, 0.18), (0.17, 0.38), (0.0, 0.38)], seg=14)
geo.move(keg, Vector((-0.75, 0.25, 0.32)))
B.add('keg', keg, m['walnut'], smooth=True)
B.add('keg_hoops', K.merge(K.cyl((-0.75, 0.25, 0.38), (-0.75, 0.25, 0.41), 0.2, 14),
                           K.cyl((-0.75, 0.25, 0.6), (-0.75, 0.25, 0.63), 0.2, 14)), m['iron_c'], 'Details')

# ---------- коробки готовых патронов (out_boxes, 3 ступени) ----------
OX, OY = 0.85, 0.2
B.node('out_boxes', (OX, OY, TZ))
for s in range(3):
    nd = 'out_boxes_%d' % (s + 1)
    z = TZ + s * 0.12
    B.node(nd, (OX, OY, z), parent='out_boxes')
    bx = [K.box((0.2, 0.14, 0.11), (OX + dx, OY + dy, z + 0.055), r=0.008, rot=(0, 0, rnd.uniform(-6, 6)))
          for dx, dy in ((-0.11, -0.08), (0.11, -0.08), (0.0, 0.1))]
    B.add(nd, K.merge(*bx), m['cardboard'], nd)
    B.add(nd + '_band', K.merge(*[K.box((0.205, 0.145, 0.03), (OX + dx, OY + dy, z + 0.055)) for dx, dy in ((-0.11, -0.08),)]),
          m['yellow'], nd)

# огнетушитель на стенке у пресса — порох рядом (красный нельзя: только Надзор; корпус белый эмалированный)
ext = geo.bm_lathe([(0.0, 0.0), (0.075, 0.0), (0.08, 0.02), (0.08, 0.42), (0.06, 0.48), (0.025, 0.5), (0.0, 0.5)], seg=64)
geo.move(ext, Vector((1.45, WY - 0.2, 0.55)))
B.add('extinguisher', ext, m['white'], smooth=True)
B.add('extinguisher_head', K.merge(K.cyl((1.45, WY - 0.2, 1.05), (1.45, WY - 0.2, 1.11), 0.025),
                                   K.box((0.14, 0.03, 0.02), (1.5, WY - 0.2, 1.12), r=0.006),
                                   K.tube([(1.45, WY - 0.25, 1.08), (1.38, WY - 0.3, 0.9), (1.38, WY - 0.28, 0.7)], 0.012)),
      m['graphite'], smooth=True)
# ---------- пустышки ----------
B.empty('use', (1.1, -1.0, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.3, 2.9))
B.empty('ready', (0.85, 0.12, 1.9))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'ammo_press_1.blend'))

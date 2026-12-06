# Верстак ур. 5 — workbench_5 (Каталог 2.2, таблица уровней): эпоха «ладно». Справа — клетка Фарадея из медной
# сетки (куб около 1 м на стальном поддоне) для проверки ЭМИ — новый главный механизм и примета издалека;
# у задней стены — стойка с силовыми модулями в белых корпусах (рецепт виден: 4 силовых модуля, литий);
# на крыше — солнечная панель на наклонной раме и янтарный фонарь Опекуна на стойке. Будка — дюраль на
# заклёпках по раме из тёмной легированной стали, стол из тёмной стали; синие тиски — примета верстака.
# Площадка 3 × 2,5 м → 2 × 2 клетки (3 × 3 м). Фасад — юг (−Y). Высота с фонарём 3,2 м.
# Круг правок 2026-12-06 (ревью P2, пакет 1): модули — на открытой полке 2 × 2 под столом (стойка у задней стены
# и тумба убраны), кабели к клетке; клетка — медная трубка и круглые прутья Ø 1,6 см с шагом 7 см, светлая медь с
# бликом, патина в узлах; фонарь — янтарное стекло.
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлый дюраль и белые корпуса модулей / тёмная сталь / медная сетка клетки.
# Подвижное: vise (винт тисков), cage_door (дверца клетки на петлях, ось Z), arc_glow (дуга внутри клетки —
# материал WB5Arc, холодный голубой, вспыхивает при крафте ЭМИ), lamp (лампа под крышей, WB5Lamp),
# beacon (янтарный фонарь на крыше, WB5Beacon). Пустышка fx_arc — центр клетки (искры по сетке).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/workbench_5/build_workbench_5.py        (→ workbench_5.blend)
#   python3 art/source/lib/blender_run.py art/source/workbench_5/export_workbench_5.py       (→ art/export/workbench_5.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/workbench_5.glb cells=2x2 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/workbench_5.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('workbench_5', cells=(2, 2))
m = K2.mats('plank', 'alloy', 'dural', 'steel_d', 'steel_l', 'blue', 'rubber', 'graphite', 'glass_c', 'tin', 'rust',
           'white_p', 'solar', 'copper_m', 'block_l', 'enamel')
m['lamp'] = K.mat('enamel', name='WB5Lamp', emit=('#FFC36B', 3.0))
m['arc'] = K2.mat('white_p', name='WB5Arc', emit=('#9ED8FF', 3.0))
m['beacon'] = K2.mat_x('amber_g', name='WB5Beacon', emit=('#FFB030', 3.0), dirt=0.0)    # янтарное стекло фонаря и полосок
# круг правок: модули — белый пластик мягче, грязь по низу нижнего ряда; медь клетки — светлая, блик, патина только в узлах
m['white_mod'] = K2.mat_x('white_p', name='B_white_mod', z=(0.06, 0.26), dirt=0.45, fade=0.5, spec=dict(lo=0.2))
B.node('Details')
GX0_ = 0.35                                   # левый край клетки (кабели модулей)
m['cu'] = K2.mat_x('copper_b', name='B_copper_cage', dirt=0.25,
                   extra=K2.chain(K2.patina_at([0.12, 1.12]), K2.sheen('#FFE0C4', 0.5, 0.62, 0.95)), spec=dict(hi=2.0))

# ---------- будка: рама из легированной стали, дюралевая обшивка (зад, запад), крыша ----------
ZF, ZB = 2.8, 2.5
YF, YB = -1.12, 1.0
XL, XR = -1.36, 1.32


def roof_z(y):
    return ZF + (y - YF) * (ZB - ZF) / (YB - YF)


PF, PB = -0.96, 0.92
posts = []
for x in (XL + 0.07, XR - 0.07):
    for y in (PF, PB):
        h = roof_z(y) - 0.14
        posts += [K.box((0.05, 0.1, h), (x, y, h / 2)), K.box((0.12, 0.025, h), (x, y - 0.05, h / 2)),
                  K.box((0.12, 0.025, h), (x, y + 0.05, h / 2)), K.box((0.22, 0.22, 0.03), (x, y, 0.015))]
B.add('posts', K.merge(*posts), m['alloy'])
B.add('purlins', K.merge(K.box((XR - XL, 0.1, 0.14), ((XL + XR) / 2, PF, roof_z(PF) - 0.08)),
                         K.box((XR - XL, 0.1, 0.14), ((XL + XR) / 2, PB, roof_z(PB) - 0.08))), m['alloy'])
# крыша: три листа дюраля внахлёст с фальцами вдоль ската (геометрия), отогнутый передний край; заклёпки по прогонам
NS = 3
WS = (XR - XL + 0.1) / NS
sheets, folds = [], []
for k in range(NS):
    x0 = XL - 0.05 + WS * k
    sheets.append(K2.roof_slope(x0 - 0.01, x0 + WS + 0.01, YF, YB, ZF + 0.006 * (k % 2), ZB + 0.006 * (k % 2), 0.025))
for k in range(1, NS):
    x = XL - 0.05 + WS * k
    folds.append(K2.roof_slope(x - 0.018, x + 0.018, YF, YB, ZF + 0.035, ZB + 0.035, 0.05))
sheets.append(K.box((XR - XL + 0.1, 0.03, 0.12), ((XL + XR) / 2, YF, ZF - 0.05)))
B.add('roof', K.merge(*sheets), m['dural'])
B.add('roof_folds', K.merge(*folds), m['dural'])
rv = []
for y in (PF, PB):
    for i in range(10):
        x = XL + (XR - XL) * (i + 0.5) / 10
        rv.append(K.HQ['raw_disc']((x, y, roof_z(y) + 0.03), 0.02, 0.016, 'Z', 16))
B.add('roof_rivets', K.merge(*rv), m['dural'], 'Details')
pan, seams = [], []
H0 = 0.1
for i in range(4):
    w = (XR - XL - 0.14) / 4
    x = XL + 0.07 + w * (i + 0.5)
    h = roof_z(PB) - 0.16 - H0
    pan.append(K.box((w - 0.006, 0.025, h), (x, PB + 0.065, H0 + h / 2)))
    seams.append(K.box((0.05, 0.03, h), (XL + 0.07 + w * i, PB + 0.085, H0 + h / 2)))
for i in range(3):
    w = (PB - PF) / 3
    y = PF + w * (i + 0.5)
    h = roof_z(y) - 0.16 - H0
    pan.append(K.box((0.025, w - 0.006, h), (XL, y, H0 + h / 2)))
    seams.append(K.box((0.03, 0.05, h), (XL - 0.02, PF + w * i, H0 + h / 2)))
B.add('walls', K.merge(*pan), m['dural'])
B.add('wall_seams', K.merge(*seams), m['dural'], 'Details')

# ---------- солнечная панель на крыше и янтарный фонарь ----------
SPX, SPY = -0.45, 0.05
fr, gl = K2.solar_panel((SPX, SPY, roof_z(SPY) + 0.42), 1.5, 0.95, 28)
B.add('solar_frame', fr, K2.roll_mat('x'))
B.add('solar_glass', gl, m['solar'])
_s = math.sin(math.radians(28))
B.add('solar_legs', K.merge(*[K.cyl((SPX + dx, SPY + dy, roof_z(SPY + dy)), (SPX + dx, SPY + dy, roof_z(SPY) + 0.42 + dy * _s - 0.03),
                                    0.025, 6) for dx in (-0.6, 0.6) for dy in (-0.36, 0.36)]), m['steel_d'])
BX, BY = XR - 0.12, PF + 0.08
B.add('beacon_post', K.cyl((BX, BY, roof_z(BY)), (BX, BY, 3.0), 0.03, 8), m['steel_d'])
B.node('beacon', (BX, BY, 3.0))
B.add('beacon_cap', K.merge(K.disc((BX, BY, 3.0), 0.09, 0.03, 'Z', 12), K.disc((BX, BY, 3.2), 0.1, 0.04, 'Z', 12)),
      m['white_p'], 'beacon')
B.add('beacon_glass', K.cyl((BX, BY, 3.015), (BX, BY, 3.18), 0.075, 12), m['beacon'], 'beacon')
B.add('solar_cable', K.tube([(SPX + 0.75, SPY, roof_z(SPY) + 0.35), (XR - 0.1, PB - 0.05, roof_z(PB) + 0.02),
                             (XR - 0.1, PB + 0.12, roof_z(PB) - 0.1), (XR - 0.1, PB + 0.12, 0.03)], 0.014, 5),
      m['rubber'], 'Details')

# ---------- стол из тёмной стали, синие тиски ----------
TZ = 0.92
TX0, TX1, TY0, TY1 = -1.24, 0.2, -0.62, 0.15
B.add('bench_top', K.box((TX1 - TX0, TY1 - TY0, 0.07), ((TX0 + TX1) / 2, (TY0 + TY1) / 2, TZ - 0.035), r=0.012),
      m['alloy'])
fr = []
for x in (TX0 + 0.06, TX1 - 0.06):
    for y in (TY0 + 0.06, TY1 - 0.06):
        fr.append(K.box((0.08, 0.08, TZ - 0.07), (x, y, (TZ - 0.07) / 2)))
    fr.append(K.box((0.06, TY1 - TY0 - 0.12, 0.06), (x, (TY0 + TY1) / 2, 0.24)))
B.add('bench_frame', K.merge(*fr), m['alloy'])
VX, VY = -0.15, TY0
B.add('vise_body', K.merge(K.box((0.26, 0.36, 0.12), (VX, VY + 0.12, TZ + 0.06), r=0.02),
                           K.box((0.34, 0.1, 0.22), (VX, VY + 0.03, TZ + 0.17), r=0.025),
                           K.box((0.34, 0.1, 0.22), (VX, VY - 0.15, TZ + 0.17), r=0.025),
                           K.box((0.15, 0.24, 0.09), (VX, VY - 0.06, TZ + 0.075), r=0.012)), m['blue'])
B.node('vise', (VX, VY - 0.22, TZ + 0.14))
B.add('vise_screw', K.merge(K.cyl((VX, VY - 0.2, TZ + 0.14), (VX, VY - 0.33, TZ + 0.14), 0.028, 8),
                            K.cyl((VX - 0.2, VY - 0.33, TZ + 0.14), (VX + 0.2, VY - 0.33, TZ + 0.14), 0.017, 6),
                            K.disc((VX - 0.21, VY - 0.33, TZ + 0.14), 0.032, 0.035, 'X', 8),
                            K.disc((VX + 0.21, VY - 0.33, TZ + 0.14), 0.032, 0.035, 'X', 8)), K2.roll_mat('x'), 'vise')
B.node('workpiece', (VX, VY - 0.06, TZ + 0.26))
B.add('workpiece', K.box((0.5, 0.04, 0.07), (VX, VY - 0.06, TZ + 0.3)), m['rust'], 'workpiece')
# на столе — тестер в белом корпусе с экраном
B.add('tester', K.box((0.36, 0.26, 0.2), (-0.75, -0.05, TZ + 0.1), r=0.03), m['white_p'])
B.add('tester_screen', K.box((0.24, 0.02, 0.1), (-0.75, -0.185, TZ + 0.12)), K.mat('glass'),
      'Details')

# ---------- открытая полка под столом: 2 × 2 силовых модуля (рецепт: 4 модуля), янтарные полоски к камере ----------
SX0, SX1 = TX0 + 0.1, TX0 + 0.74
SY0, SY1 = TY0 + 0.05, TY1 - 0.04
shelf = [K.box((0.03, SY1 - SY0, 0.8), (x, (SY0 + SY1) / 2, 0.42)) for x in (SX0, SX1)]
shelf += [K.box((SX1 - SX0 + 0.03, SY1 - SY0, 0.025), ((SX0 + SX1) / 2, (SY0 + SY1) / 2, z)) for z in (0.05, 0.46)]
B.add('module_shelf', K.merge(*shelf), m['steel_d'])
mods, lights, cab = [], [], []
for z in (0.065, 0.475):
    for k in range(2):
        x = SX0 + 0.17 + k * 0.3
        mods.append(K.box((0.26, 0.34, 0.33), (x, SY0 + 0.19, z + 0.165), r=0.03))
        lights.append(K.box((0.16, 0.02, 0.035), (x, SY0 + 0.012, z + 0.25)))
        lights.append(K.box((0.05, 0.02, 0.035), (x - 0.08, SY0 + 0.012, z + 0.18)))
        # кабели от модулей к клетке: за полкой вниз, по полу к основанию клетки
        cab.append(K.HQ['raw_tube'](K2.spline([(x, SY0 + 0.37, z + 0.2), (x + 0.04, SY1 + 0.05, max(0.03, z - 0.1)),
                                               (x + 0.3, SY1 + 0.1, 0.016), (0.05, 0.2 + 0.03 * k, 0.016),
                                               (GX0_ - 0.08, 0.05 + 0.03 * k + 0.06 * (z > 0.2), 0.03),
                                               (GX0_ - 0.04, 0.05 + 0.03 * k + 0.06 * (z > 0.2), 0.07)], 2), 0.012, 8, cap=False))
B.add('modules', K.merge(*mods), m['white_mod'])
B.add('module_lights', K.merge(*lights), m['beacon'], 'Details')
B.add('module_cables', K.merge(*cab), m['rubber'], 'Details')

# ---------- клетка Фарадея из медной сетки ----------
GX0, GX1, GY0, GY1 = 0.35, 1.25, -0.45, 0.5
GZ0, GZ1 = 0.12, 1.12
B.add('cage_base', K.box((GX1 - GX0 + 0.1, GY1 - GY0 + 0.1, 0.12), ((GX0 + GX1) / 2, (GY0 + GY1) / 2, 0.06), r=0.015),
      m['steel_d'])
TR_ = 0.02                                   # медная трубка рамы
cub = [((x, y, GZ0), (x, y, GZ1)) for x in (GX0, GX1) for y in (GY0, GY1)]
cub += [((GX0, y, z), (GX1, y, z)) for y in (GY0, GY1) for z in (GZ0, GZ1)]
cub += [((x, GY0, z), (x, GY1, z)) for x in (GX0, GX1) for z in (GZ0, GZ1)]
B.add('cage_frame', K.merge(*[K.HQ['raw_tube']([a, b], TR_, 32) for a, b in cub]), m['cu'])
BR_, PITCH = 0.0079, 0.07                     # прутья Ø 1,6 см (правило мелкого: 16 граней), шаг 7 см


def bars(a0, a1, fn):
    n = max(2, int(round((a1 - a0) / PITCH)))
    return [fn(a0 + (a1 - a0) * i / n) for i in range(1, n)]


rods = bars(GX0, GX1, lambda x: K.HQ['raw_tube']([(x, GY1, GZ0), (x, GY1, GZ1)], BR_, 16, cap=False))
rods += bars(GY0, GY1, lambda y: K.HQ['raw_tube']([(GX0, y, GZ0), (GX0, y, GZ1)], BR_, 16, cap=False))
rods += bars(GY0, GY1, lambda y: K.HQ['raw_tube']([(GX1, y, GZ0), (GX1, y, GZ1)], BR_, 16, cap=False))
rods += bars(GX0, GX1, lambda x: K.HQ['raw_tube']([(x, GY0, GZ1), (x, GY1, GZ1)], BR_, 16, cap=False))
ZS = (GZ0 + (GZ1 - GZ0) / 3, GZ0 + 2 * (GZ1 - GZ0) / 3)
for z in ZS:                                  # плоские стяжки поперёк прутьев
    rods += [K.box((GX1 - GX0, 0.006, 0.022), ((GX0 + GX1) / 2, GY1 + 0.009, z)),
             K.box((0.006, GY1 - GY0, 0.022), (GX0 - 0.009, (GY0 + GY1) / 2, z)),
             K.box((0.006, GY1 - GY0, 0.022), (GX1 + 0.009, (GY0 + GY1) / 2, z))]
B.add('cage_mesh', K.merge(*rods), m['cu'])
# дверца (лицевая сторона), петли слева — ось Z у GX0: рама из трубки, прутья, стяжки
B.node('cage_door', (GX0 + 0.03, GY0, GZ0))
DY_ = GY0 - 0.02
dx0, dx1, dz0, dz1 = GX0 + 0.05, GX1 - 0.05, GZ0 + 0.05, GZ1 - 0.05
door = [K.HQ['raw_tube']([(dx0, DY_, dz0), (dx1, DY_, dz0), (dx1, DY_, dz1), (dx0, DY_, dz1), (dx0, DY_, dz0 - 0.001)], 0.016, 32, cap=False)]
door += bars(dx0, dx1, lambda x: K.HQ['raw_tube']([(x, DY_, dz0), (x, DY_, dz1)], BR_, 16, cap=False))
door += [K.box((dx1 - dx0, 0.006, 0.022), ((dx0 + dx1) / 2, DY_ - 0.009, z)) for z in ZS]
B.add('cage_door', K.merge(*door), m['cu'], 'cage_door')
B.add('cage_handle', K.box((0.04, 0.06, 0.18), (GX1 - 0.1, GY0 - 0.06, 0.62)), m['graphite'], 'cage_door')
# внутри: изолятор-стойка, на нём граната-«образец»; разрядник (два электрода) — дуга между ними
CX, CY = (GX0 + GX1) / 2, (GY0 + GY1) / 2
B.add('cage_stand', K.merge(K.cyl((CX, CY, GZ0), (CX, CY, 0.42), 0.05, 10), K.disc((CX, CY, 0.43), 0.14, 0.03, 'Z', 14)),
      m['white_p'])
B.add('cage_sample', K.merge(K2.sphere((CX, CY, 0.53), 0.08), K.cyl((CX, CY, 0.6), (CX, CY, 0.66), 0.03, 8)),
      K.mat('olive'))
B.add('electrodes', K.merge(K.cyl((GX0 + 0.12, CY + 0.3, GZ1), (CX - 0.12, CY + 0.12, 0.8), 0.02, 6),
                            K.cyl((GX1 - 0.12, CY + 0.3, GZ1), (CX + 0.12, CY + 0.12, 0.8), 0.02, 6),
                            K2.sphere((CX - 0.12, CY + 0.12, 0.8), 0.04, 1), K2.sphere((CX + 0.12, CY + 0.12, 0.8), 0.04, 1)),
      m['cu'])
B.node('arc_glow', (CX, CY + 0.12, 0.8))
arc = K.tube([(CX - 0.09, CY + 0.12, 0.8), (CX - 0.04, CY + 0.12, 0.85), (CX + 0.02, CY + 0.12, 0.77),
              (CX + 0.09, CY + 0.12, 0.81)], 0.016, 5)
B.add('arc', arc, m['arc'], 'arc_glow')
B.add('cage_ground', K.tube([(GX1, GY1 - 0.05, 0.2), (GX1 + 0.05, GY1 + 0.05, 0.05), (GX1 + 0.02, GY1 + 0.25, 0.02)], 0.012, 5),
      m['cu'], 'Details')

# ---------- лампа под крышей над столом ----------
QX, QY = -0.6, -0.4
B.node('lamp', (QX, QY, roof_z(QY) - 0.05))
B.add('lamp_body', K.merge(K.box((0.7, 0.14, 0.06), (QX, QY, roof_z(QY) - 0.1), r=0.02),
                           K.cyl((QX - 0.3, QY, roof_z(QY) - 0.07), (QX - 0.3, QY, roof_z(QY)), 0.01, 4),
                           K.cyl((QX + 0.3, QY, roof_z(QY) - 0.07), (QX + 0.3, QY, roof_z(QY)), 0.01, 4)),
      m['white_p'], 'lamp')
B.add('lamp_tube', K.box((0.62, 0.08, 0.02), (QX, QY, roof_z(QY) - 0.135)), m['lamp'], 'lamp')

# ---------- пустышки ----------
B.empty('use', (0.15, -1.3, 0), K.FACE_N)
B.empty('bubble', (-0.4, 0.0, 3.5))
B.empty('ready', (-0.75, -1.45, 2.1))
B.empty('out_top', (-1.0, -0.4, TZ))
B.empty('out_top_2', (-0.5, -0.42, TZ))
B.empty('fx_work', (VX, VY - 0.06, TZ + 0.34))
B.empty('fx_arc', (CX, CY, 0.62))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'workbench_5.blend'))

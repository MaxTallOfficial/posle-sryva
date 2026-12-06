# Верстак ур. 5 — workbench_5 (Каталог 2.2, таблица уровней): эпоха «ладно». Справа — клетка Фарадея из медной
# сетки (куб около 1 м на стальном поддоне) для проверки ЭМИ — новый главный механизм и примета издалека;
# у задней стены — стойка с силовыми модулями в белых корпусах (рецепт виден: 4 силовых модуля, литий);
# на крыше — солнечная панель на наклонной раме и янтарный фонарь Опекуна на стойке. Будка — дюраль на
# заклёпках по раме из тёмной легированной стали, стол из тёмной стали; синие тиски — примета верстака.
# Площадка 3 × 2,5 м → 2 × 2 клетки (3 × 3 м). Фасад — юг (−Y). Высота с фонарём 3,2 м.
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
K2.install()
B = K.Building('workbench_5', cells=(2, 2))
m = K2.mats('plank', 'alloy', 'dural', 'steel_d', 'steel_l', 'blue', 'rubber', 'graphite', 'glass_c', 'tin', 'rust',
           'white_p', 'solar', 'copper_m', 'block_l', 'enamel')
m['lamp'] = K.mat('enamel', name='WB5Lamp', emit=('#FFC36B', 3.0))
m['arc'] = K2.mat('white_p', name='WB5Arc', emit=('#9ED8FF', 3.0))
m['beacon'] = K2.mat('white_p', name='WB5Beacon', emit=('#FFB030', 3.0))
B.node('Details')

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
B.add('roof', K.merge(K2.roof_slope(XL - 0.05, XR + 0.05, YF, YB, ZF, ZB, 0.03),
                      K.box((XR - XL + 0.1, 0.03, 0.12), ((XL + XR) / 2, YF, ZF - 0.05))), m['dural'])
rv = []
for x in (XL + 0.02, -0.02, XR - 0.02):
    for i in range(9):
        y = YF + 0.1 + (YB - YF - 0.2) * (i + 0.5) / 9
        rv.append(K.disc((x, y, roof_z(y) + 0.035), 0.022, 0.02, 'Z', 6))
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
B.add('solar_frame', fr, m['steel_l'])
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
CX0, CX1 = TX0 + 0.1, TX0 + 0.66
B.add('bench_cabinet', K.box((CX1 - CX0, TY1 - TY0 - 0.14, TZ - 0.32), ((CX0 + CX1) / 2, (TY0 + TY1) / 2 + 0.02,
                                                                        0.24 + (TZ - 0.32) / 2 - 0.02)), m['white_p'])
df, dh = K2.drawers(CX0 + 0.02, CX1 - 0.02, 0.24, TZ - 0.1, TY0 + 0.09, 3)
B.add('bench_drawers', df, m['white_p'])
B.add('drawer_handles', dh, m['graphite'], 'Details')
VX, VY = -0.15, TY0
B.add('vise_body', K.merge(K.box((0.26, 0.36, 0.12), (VX, VY + 0.12, TZ + 0.06), r=0.02),
                           K.box((0.34, 0.1, 0.22), (VX, VY + 0.03, TZ + 0.17), r=0.025),
                           K.box((0.34, 0.1, 0.22), (VX, VY - 0.15, TZ + 0.17), r=0.025),
                           K.box((0.15, 0.24, 0.09), (VX, VY - 0.06, TZ + 0.075), r=0.012)), m['blue'])
B.node('vise', (VX, VY - 0.22, TZ + 0.14))
B.add('vise_screw', K.merge(K.cyl((VX, VY - 0.2, TZ + 0.14), (VX, VY - 0.33, TZ + 0.14), 0.028, 8),
                            K.cyl((VX - 0.2, VY - 0.33, TZ + 0.14), (VX + 0.2, VY - 0.33, TZ + 0.14), 0.017, 6),
                            K.disc((VX - 0.21, VY - 0.33, TZ + 0.14), 0.032, 0.035, 'X', 8),
                            K.disc((VX + 0.21, VY - 0.33, TZ + 0.14), 0.032, 0.035, 'X', 8)), m['steel_l'], 'vise')
B.node('workpiece', (VX, VY - 0.06, TZ + 0.26))
B.add('workpiece', K.box((0.5, 0.04, 0.07), (VX, VY - 0.06, TZ + 0.3)), m['rust'], 'workpiece')
# на столе — тестер в белом корпусе с экраном
B.add('tester', K.box((0.36, 0.26, 0.2), (-0.75, -0.05, TZ + 0.1), r=0.03), m['white_p'])
B.add('tester_screen', K.box((0.24, 0.02, 0.1), (-0.75, -0.185, TZ + 0.12)), K.mat('glass'),
      'Details')

# ---------- стойка силовых модулей у задней стены ----------
RX0, RX1 = -1.2, -0.25
RY = 0.68
B.add('module_rack', K.merge(*[K.box((0.05, 0.36, 2.0), (x, RY, 1.1)) for x in (RX0, RX1)],
                             *[K.box((RX1 - RX0 + 0.05, 0.36, 0.04), ((RX0 + RX1) / 2, RY, z)) for z in (1.1, 1.52, 1.94)]),
      m['steel_d'])
mods, lights = [], []
for z in (1.12, 1.54):
    for k in range(3):
        x = RX0 + 0.17 + k * 0.3
        mods.append(K.box((0.24, 0.3, 0.36), (x, RY - 0.01, z + 0.2), r=0.03))
        lights.append(K.box((0.12, 0.02, 0.04), (x, RY - 0.17, z + 0.3)))
B.add('modules', K.merge(*mods), m['white_p'])
B.add('module_lights', K.merge(*lights), m['beacon'], 'Details')
B.add('module_cables', K.merge(*[K.tube([(RX0 + 0.17 + k * 0.3, RY + 0.15, 1.3), (RX0 + 0.17 + k * 0.3, RY + 0.2, 1.0),
                                         (0.3, RY + 0.18, 0.6), (0.62, 0.4, 0.15)], 0.016, 5) for k in range(3)]),
      m['rubber'], 'Details')

# ---------- клетка Фарадея из медной сетки ----------
GX0, GX1, GY0, GY1 = 0.35, 1.25, -0.45, 0.5
GZ0, GZ1 = 0.12, 1.12
B.add('cage_base', K.box((GX1 - GX0 + 0.1, GY1 - GY0 + 0.1, 0.12), ((GX0 + GX1) / 2, (GY0 + GY1) / 2, 0.06), r=0.015),
      m['steel_d'])
edges = []
for x in (GX0, GX1):
    for y in (GY0, GY1):
        edges.append(K.box((0.05, 0.05, GZ1 - GZ0), (x, y, (GZ0 + GZ1) / 2)))
for z in (GZ0, GZ1):
    edges.append(K.box((GX1 - GX0, 0.05, 0.05), ((GX0 + GX1) / 2, GY0, z)))
    edges.append(K.box((GX1 - GX0, 0.05, 0.05), ((GX0 + GX1) / 2, GY1, z)))
    edges.append(K.box((0.05, GY1 - GY0, 0.05), (GX0, (GY0 + GY1) / 2, z)))
    edges.append(K.box((0.05, GY1 - GY0, 0.05), (GX1, (GY0 + GY1) / 2, z)))
B.add('cage_frame', K.merge(*edges), m['copper_m'])
mesh = [K2.grid(GX0, GX1, GZ0, GZ1, GY1, 6, 6, 0.01),
        K2.grid(GY0, GY1, GZ0, GZ1, GX0, 6, 6, 0.01, along='Y'),
        K2.grid(GY0, GY1, GZ0, GZ1, GX1, 6, 6, 0.01, along='Y')]
top = []
for i in range(7):
    x = GX0 + (GX1 - GX0) * i / 6
    top.append(K.cyl((x, GY0, GZ1), (x, GY1, GZ1), 0.009, 4, cap=False))
    y = GY0 + (GY1 - GY0) * i / 6
    top.append(K.cyl((GX0, y, GZ1), (GX1, y, GZ1), 0.009, 4, cap=False))
B.add('cage_mesh', K.merge(*mesh, *top), m['copper_m'])
# дверца (лицевая сторона), петли слева — ось Z у GX0
B.node('cage_door', (GX0 + 0.03, GY0, GZ0))
door = [K2.grid(GX0 + 0.05, GX1 - 0.05, GZ0 + 0.05, GZ1 - 0.05, GY0 - 0.02, 6, 6, 0.01),
        K.box((GX1 - GX0 - 0.08, 0.04, 0.04), ((GX0 + GX1) / 2, GY0 - 0.02, GZ0 + 0.05)),
        K.box((GX1 - GX0 - 0.08, 0.04, 0.04), ((GX0 + GX1) / 2, GY0 - 0.02, GZ1 - 0.05)),
        K.box((0.04, 0.04, GZ1 - GZ0 - 0.1), (GX0 + 0.05, GY0 - 0.02, (GZ0 + GZ1) / 2)),
        K.box((0.04, 0.04, GZ1 - GZ0 - 0.1), (GX1 - 0.05, GY0 - 0.02, (GZ0 + GZ1) / 2))]
B.add('cage_door', K.merge(*door), m['copper_m'], 'cage_door')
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
      m['copper_m'])
B.node('arc_glow', (CX, CY + 0.12, 0.8))
arc = K.tube([(CX - 0.09, CY + 0.12, 0.8), (CX - 0.04, CY + 0.12, 0.85), (CX + 0.02, CY + 0.12, 0.77),
              (CX + 0.09, CY + 0.12, 0.81)], 0.016, 5)
B.add('arc', arc, m['arc'], 'arc_glow')
B.add('cage_ground', K.tube([(GX1, GY1 - 0.05, 0.2), (GX1 + 0.05, GY1 + 0.05, 0.05), (GX1 + 0.02, GY1 + 0.25, 0.02)], 0.012, 5),
      m['copper_m'], 'Details')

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

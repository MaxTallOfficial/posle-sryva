# Верстак ур. 3 — workbench_3 (Каталог 2.2, таблица уровней): эпоха «крепко». Деревянный стол заменён слесарным
# верстаком на сварной стальной раме с тумбой ящиков; справа на тумбе — точило с двумя кругами в кожухах
# (новый главный механизм, «идёт работа» — круги крутятся, веер искр из fx_sparks); у задней стены — стальной
# шкаф для инструментов; навес из выгоревшего профлиста на стальных стойках, бока и зад зашиты досками —
# будка, открытая к камере (восточный бок зашит только в задней половине, чтобы точило было видно).
# Синие тиски крупнее прежних — примета верстака на всех уровнях.
# Рецепт виден: 40 досок (обшивка будки), 30 блоков (фундаментные блоки под стойками и цоколь), 10 стали (рама,
# шкаф, стойки). Площадка 3 × 2,5 м → 2 × 2 клетки (3 × 3 м), как у ур. 1–2. Фасад — юг (−Y). Высота 2,9 м.
# Круг правок 2026-12-06 (ревью P2, пакет 1): столешница и кожух мотора точила — прокат (steel_r) вместо литья.
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлая сталь столешницы, светлые доски / графитовые ящики и шкаф, стальные стойки / синие тиски.
# Подвижное: vise (винт тисков), grinder (вал с кругами точила, ось X), lamp (лампа, материал WB3Lamp).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/workbench_3/build_workbench_3.py        (→ workbench_3.blend)
#   python3 art/source/lib/blender_run.py art/source/workbench_3/export_workbench_3.py       (→ art/export/workbench_3.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/workbench_3.glb cells=2x2 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/workbench_3.glb kind=building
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
B = K.Building('workbench_3', cells=(2, 2))
m = K2.mats('plank_v', 'plank', 'steel_d', 'steel_l', 'blue', 'rubber', 'graphite', 'corr', 'block_l', 'iron_c',
           'enamel', 'tin', 'cardboard', 'rust', 'stone')
m['lamp'] = K.mat('enamel', name='WB3Lamp', emit=('#FFC36B', 3.0))
rnd = random.Random(13)
B.node('Details')

# ---------- слесарный верстак на сварной раме ----------
TZ = 0.92
TX0, TX1, TY0, TY1 = -1.28, 0.42, -0.62, 0.12
B.add('bench_top', K.box((TX1 - TX0, TY1 - TY0, 0.06), ((TX0 + TX1) / 2, (TY0 + TY1) / 2, TZ - 0.03), r=0.01),
      K2.roll_mat('x'))                    # прокат (kit_p2.PAL_P2_R): лист без раковин литья
fr = []
for x in (TX0 + 0.05, TX1 - 0.05):
    for y in (TY0 + 0.05, TY1 - 0.05):
        fr.append(K.box((0.07, 0.07, TZ - 0.06), (x, y, (TZ - 0.06) / 2)))
    fr.append(K.box((0.06, TY1 - TY0 - 0.1, 0.06), (x, (TY0 + TY1) / 2, 0.16)))
fr.append(K.box((TX1 - TX0 - 0.1, 0.06, 0.06), ((TX0 + TX1) / 2, TY1 - 0.05, 0.16)))
fr.append(K.box((TX1 - TX0, 0.05, 0.1), ((TX0 + TX1) / 2, TY0 + 0.025, TZ - 0.11)))       # передний пояс
B.add('bench_frame', K.merge(*fr), m['steel_d'])
# тумба с ящиками под левой половиной
CX0, CX1 = TX0 + 0.1, TX0 + 0.72
B.add('bench_cabinet', K.box((CX1 - CX0, TY1 - TY0 - 0.12, TZ - 0.32), ((CX0 + CX1) / 2, (TY0 + TY1) / 2 + 0.02,
                                                                        0.22 + (TZ - 0.32) / 2 - 0.02)), m['graphite'])
df, dh = K2.drawers(CX0 + 0.02, CX1 - 0.02, 0.22, TZ - 0.14, TY0 + 0.08, 3)
B.add('bench_drawers', df, m['graphite'])
B.add('drawer_handles', dh, m['steel_l'], 'Details')
# нижняя полка — стальной лист, на нём ящик с обрезками
B.add('low_shelf', K.box((TX1 - CX1 - 0.1, TY1 - TY0 - 0.12, 0.025), ((CX1 + TX1) / 2, (TY0 + TY1) / 2, 0.2)),
      m['steel_d'])
B.add('scrap_box', K.box((0.4, 0.34, 0.18), ((CX1 + TX1) / 2, -0.24, 0.3), r=0.01, rot=(0, 0, -5)), m['cardboard'])

# ---------- синие тиски, крупнее прежних (vise: винт крутится) ----------
VX, VY = 0.12, TY0
B.add('vise_body', K.merge(K.box((0.26, 0.36, 0.12), (VX, VY + 0.12, TZ + 0.06), r=0.02),
                           K.box((0.34, 0.1, 0.22), (VX, VY + 0.03, TZ + 0.17), r=0.025),
                           K.box((0.34, 0.1, 0.22), (VX, VY - 0.15, TZ + 0.17), r=0.025),
                           K.box((0.15, 0.24, 0.09), (VX, VY - 0.06, TZ + 0.075), r=0.012)), m['blue'])
B.node('vise', (VX, VY - 0.22, TZ + 0.14))
B.add('vise_screw', K.merge(K.cyl((VX, VY - 0.2, TZ + 0.14), (VX, VY - 0.33, TZ + 0.14), 0.028, 8),
                            K.cyl((VX - 0.2, VY - 0.33, TZ + 0.14), (VX + 0.2, VY - 0.33, TZ + 0.14), 0.017, 6),
                            K.disc((VX - 0.21, VY - 0.33, TZ + 0.14), 0.032, 0.035, 'X', 8),
                            K.disc((VX + 0.21, VY - 0.33, TZ + 0.14), 0.032, 0.035, 'X', 8)), m['steel_d'], 'vise')
B.node('workpiece', (VX, VY - 0.06, TZ + 0.26))
B.add('workpiece', K.box((0.5, 0.04, 0.07), (VX, VY - 0.06, TZ + 0.3)), m['rust'], 'workpiece')

# ---------- точило на тумбе (grinder: вал с кругами, ось X) ----------
GX, GY = 0.92, -0.42
B.add('grinder_stand', K.merge(K.box((0.4, 0.4, 0.05), (GX, GY, 0.025), r=0.01),
                               K.cyl((GX, GY, 0.05), (GX, GY, 0.86), 0.06, 10),
                               K.box((0.26, 0.2, 0.04), (GX, GY, 0.88), r=0.01)), m['steel_d'])
B.add('grinder_motor', K.merge(K.cyl((GX - 0.16, GY, 1.03), (GX + 0.16, GY, 1.03), 0.11, 20),
                               K.cyl((GX - 0.2, GY, 1.03), (GX + 0.2, GY, 1.03), 0.075, 16),
                               K.box((0.2, 0.18, 0.1), (GX, GY, 0.93), r=0.02)), K2.roll_mat('x'))
guards = []
for s in (-1, 1):
    gx = GX + s * 0.29
    g = geo.bm_lathe([(0.0, -0.05), (0.15, -0.05), (0.175, -0.03), (0.175, 0.03), (0.15, 0.05), (0.0, 0.05)], seg=24, axis='X')
    geo.move(g, Vector((gx, GY, 1.03)))
    guards.append(g)
    guards.append(K.box((0.1, 0.2, 0.18), (gx, GY + 0.07, 1.0), r=0.03))
B.add('grinder_guards', K.merge(*guards), m['blue'])
B.node('grinder', (GX, GY, 1.03))
wheels = [K.cyl((GX - 0.36, GY, 1.03), (GX + 0.36, GY, 1.03), 0.02, 6)]
for s in (-1, 1):
    wheels.append(K.disc((GX + s * 0.29, GY - 0.0, 1.03), 0.15, 0.06, 'X', 24))
B.add('grinder_wheels', K.merge(*wheels), m['stone'], 'grinder')
B.add('grinder_rests', K.merge(*[K.box((0.08, 0.1, 0.02), (GX + s * 0.29, GY - 0.2, 0.98)) for s in (-1, 1)]),
      m['steel_d'], 'Details')
B.add('grinder_cable', K.tube([(GX, GY + 0.1, 0.93), (GX + 0.05, GY + 0.16, 0.5), (GX + 0.1, GY + 0.2, 0.02)],
                              0.012, 5), m['rubber'], 'Details')

# ---------- стальной шкаф для инструментов у задней стены ----------
SX, SY = -0.75, 0.62
B.add('tool_cabinet', K.box((0.9, 0.42, 1.85), (SX, SY, 0.925), r=0.015), m['graphite'])
B.add('cabinet_doors', K.merge(K.box((0.43, 0.03, 1.72), (SX - 0.225, SY - 0.22, 0.95), r=0.008),
                               K.box((0.43, 0.03, 1.72), (SX + 0.225, SY - 0.22, 0.95), r=0.008)), m['graphite'])
B.add('cabinet_handles', K.merge(K.box((0.025, 0.035, 0.2), (SX - 0.03, SY - 0.245, 1.0)),
                                 K.box((0.025, 0.035, 0.2), (SX + 0.03, SY - 0.245, 1.0)),
                                 K.box((0.28, 0.01, 0.2), (SX - 0.225, SY - 0.24, 1.55))), m['steel_l'], 'Details')
# щит с инструментами справа от шкафа на задней стене
B.add('tool_board', K.box((0.8, 0.03, 0.6), (0.2, 0.86, 1.45)), m['plank_v'])
# настоящие инструменты на щите: молоток, разводной ключ, ножовка, две отвёртки; крючки — гвозди
_wood = K.mat('plank')
B.add('board_handles', K.merge(K.cyl((-0.15, 0.83, 1.3), (-0.15, 0.83, 1.56), 0.016),                 # молоток
                               K.cyl((0.33, 0.83, 1.32), (0.33, 0.83, 1.42), 0.016),                  # отвёртки
                               K.cyl((0.42, 0.83, 1.34), (0.42, 0.83, 1.44), 0.016),
                               K.box((0.05, 0.025, 0.12), (0.05, 0.83, 1.66), r=0.01)), _wood, 'Details')   # ручка ножовки
_saw = K.HQ['raw_tube']([(0.05, 0.835, 1.6), (0.05, 0.835, 1.7), (0.24, 0.835, 1.7), (0.24, 0.835, 1.6)], 0.008, 12, cap=False)
B.add('board_tools', K.merge(K.box((0.12, 0.03, 0.04), (-0.15, 0.83, 1.58), r=0.006),                # бойок молотка
                             K.box((0.03, 0.02, 0.26), (-0.0, 0.83, 1.33), r=0.005),                 # ключ: рукоять
                             K.box((0.07, 0.02, 0.05), (-0.0, 0.83, 1.48), r=0.008),                 # ключ: губки
                             K.box((0.2, 0.004, 0.035), (0.145, 0.832, 1.61)),                      # полотно ножовки
                             _saw,
                             K.cyl((0.33, 0.83, 1.42), (0.33, 0.83, 1.55), 0.004),                  # жала отвёрток
                             K.cyl((0.42, 0.83, 1.44), (0.42, 0.83, 1.56), 0.004),
                             *[K.cyl((x, 0.845, z), (x, 0.80, z), 0.004) for x, z in ((-0.15, 1.6), (0.0, 1.52), (0.145, 1.72),
                                                                                    (0.33, 1.57), (0.42, 1.58))]),
      m['steel_l'], 'Details')

# ---------- будка: стальные стойки на блоках, обшивка досками, навес из профлиста ----------
ZF, ZB = 2.90, 2.55
YF, YB = -1.12, 1.0
XL, XR = -1.37, 1.34


def roof_z(y):
    return ZF + (y - YF) * (ZB - ZF) / (YB - YF)


PF, PB = -0.95, 0.94
posts, pads = [], []
for x in (XL + 0.06, XR - 0.06):
    for y in (PF, PB):
        posts.append(K.box((0.08, 0.08, roof_z(y) - 0.2), (x, y, 0.1 + (roof_z(y) - 0.2) / 2)))
        pads.append(K.box((0.26, 0.26, 0.12), (x, y, 0.06), r=0.012))
B.add('posts', K.merge(*posts), m['steel_d'])
B.add('post_pads', K.merge(*pads), m['block_l'])
B.add('purlins', K.merge(K.box((XR - XL, 0.08, 0.12), ((XL + XR) / 2, PF, roof_z(PF) - 0.1)),
                         K.box((XR - XL, 0.08, 0.12), ((XL + XR) / 2, PB, roof_z(PB) - 0.1))), m['steel_d'])
B.add('roof', K2.corr_roof(XL - 0.04, XR + 0.04, YF, YB, ZF + 0.02, ZB + 0.02), K.mat('sheet'))
# обшивка: зад и запад — доски на всю высоту, восток — в задней половине
sid = []
nb = 9
for i in range(nb):                                   # зад (вертикальные доски)
    w = (XR - XL - 0.1) / nb
    x = XL + 0.05 + w * (i + 0.5)
    sid.append(K.box((w - 0.01, 0.03, roof_z(PB) - 0.2), (x + rnd.uniform(-0.005, 0.005), PB + 0.06,
                                                         (roof_z(PB) - 0.2) / 2 + 0.06)))
for i in range(6):                                    # запад
    w = (PB - PF) / 6
    y = PF + w * (i + 0.5)
    h = roof_z(y) - 0.22
    sid.append(K.box((0.03, w - 0.01, h), (XL + 0.0, y, h / 2 + 0.07)))
for i in range(3):                                    # восток, задняя половина
    w = 0.3
    y = PB - w * (i + 0.5)
    h = roof_z(y) - 0.22
    sid.append(K.box((0.03, w - 0.01, h), (XR - 0.0, y, h / 2 + 0.07)))
B.add('walls', K.merge(*sid), m['plank_v'])
B.add('wall_rails', K.merge(K.box((0.05, PB - PF, 0.08), (XL + 0.04, (PF + PB) / 2, 1.1)),
                            K.box((XR - XL, 0.05, 0.08), ((XL + XR) / 2, PB + 0.02, 1.1)),
                            K.box((0.05, 0.9, 0.08), (XR - 0.04, PB - 0.45, 1.1))), m['steel_d'])

# ---------- лампа под навесом (lamp: горит при крафте) ----------
LX, LY = -0.4, -0.3
B.node('lamp', (LX, LY, roof_z(LY) - 0.05))
B.add('lamp_rod', K.cyl((LX, LY, roof_z(LY) - 0.05), (LX, LY, 2.12), 0.01, 4), m['rubber'], 'lamp')
shade = geo.bm_lathe([(0.03, 0.0), (0.2, -0.1), (0.21, -0.12), (0.18, -0.12), (0.0, -0.02)], seg=14)
geo.move(shade, Vector((LX, LY, 2.12)))
B.add('lamp_shade', shade, m['blue'], 'lamp')
B.add('lamp_bulb', K2.sphere((LX, LY, 2.02), 0.055), m['lamp'], 'lamp', smooth=True)
B.add('lamp_cable', K.tube([(LX, LY, roof_z(LY) - 0.12), (LX, PB - 0.08, roof_z(PB) - 0.2),
                            (XL + 0.12, PB - 0.08, roof_z(PB) - 0.2), (XL + 0.12, PB - 0.08, 0.03)], 0.012, 5),
      m['rubber'], 'Details')

# ---------- вывеска «крепко»: синяя доска с белым гаечным ключом над фасадом ----------
B.add('sign', K.box((1.0, 0.04, 0.32), (-0.55, PF - 0.06, roof_z(PF) - 0.34), r=0.01), m['blue'])
key = K.merge(K.box((0.5, 0.02, 0.06), (-0.55, PF - 0.09, roof_z(PF) - 0.34), rot=(0, 25, 0)),
              K.disc((-0.77, PF - 0.09, roof_z(PF) - 0.24), 0.07, 0.02, 'Y', 10),
              K.disc((-0.33, PF - 0.09, roof_z(PF) - 0.44), 0.07, 0.02, 'Y', 10))
B.add('sign_key', key, m['enamel'], 'Details')
B.add('sign_hooks', K.merge(*[K.cyl((x, PF - 0.06, roof_z(PF) - 0.18), (x, PF - 0.0, roof_z(PF) - 0.1), 0.012, 4)
                              for x in (-0.95, -0.15)]), m['steel_d'], 'Details')
# болты на опорах и раме, масленка и банка на столешнице, катушка кабеля на западной стене
B.add('bolts', K.merge(*[K2.rivets((x - 0.08, y - 0.135, 0.09), (x + 0.08, y - 0.135, 0.09), 2, 0.02, 'Y')
                         for x in (XL + 0.06, XR - 0.06) for y in (PF, PB)],
                       K2.rivets((TX0 + 0.05, TY0 - 0.003, TZ - 0.11), (TX1 - 0.05, TY0 - 0.003, TZ - 0.11), 6, 0.018, 'Y')),
      m['steel_l'], 'Details')
can = K.merge(KP.jar((-1.12, -0.05, TZ), 0.08, 0.14, 12), K.cyl((-1.12, -0.05, TZ + 0.14), (-1.0, -0.12, TZ + 0.3), 0.012, 5))
B.add('oil_can', can, m['blue'], 'Details')
B.add('paint_tin', KP.jar((-0.2, -0.0, TZ), 0.09, 0.16, 12), m['tin'], 'Details')
reel = K.merge(K.disc((XL + 0.08, 0.1, 1.55), 0.22, 0.03, 'X', 18), K.disc((XL + 0.24, 0.1, 1.55), 0.22, 0.03, 'X', 18),
               K.cyl((XL + 0.08, 0.1, 1.55), (XL + 0.24, 0.1, 1.55), 0.14, 16))
B.add('cable_reel', reel, m['rubber'])
# снаружи на задней стене — две стальные поперечины (зад не пустой)
B.add('back_rails', K.merge(*[K.box((XR - XL - 0.1, 0.05, 0.08), ((XL + XR) / 2, PB + 0.1, z)) for z in (0.5, 1.8)]),
      m['steel_d'])

# ---------- пустышки ----------
B.empty('use', (0.55, -1.25, 0), K.FACE_N)
B.empty('bubble', (-0.4, 0.0, 3.35))
B.empty('ready', (-0.7, -1.45, 2.2))
B.empty('out_top', (-0.9, -0.3, TZ))
B.empty('out_top_2', (-0.4, -0.3, TZ))
B.empty('fx_work', (VX, VY - 0.06, TZ + 0.34))
B.empty('fx_sparks', (GX - 0.29, GY - 0.16, 1.0), (0, 0, 180))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'workbench_3.blend'))

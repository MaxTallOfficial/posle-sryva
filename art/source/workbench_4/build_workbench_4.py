# Верстак ур. 4 — workbench_4 (Каталог 2.2, таблица уровней): эпоха «трофейное». Будка из тёмной легированной
# стали, обшитая дюралем на заклёпках (зад и запад, восток — задняя половина); крыша — дюралевые листы на
# заклёпках, передний край 3,0 м. Новый главный механизм — вытяжной зонт над левой половиной стола с трубой выше
# крыши и вентилятором (дымовые смеси); на кронштейне у правого края стола — лампа-лупа (набор взломщика).
# Стол — из тёмной легированной стали с пятнами побежалости; синие тиски — примета верстака.
# Рецепт виден: 30 досок (настил пола под столом, полка), 20 легированной стали (рама, стол, стойки), 10 дюраля
# (обшивка, крыша, зонт). Площадка 3 × 2,5 м → 2 × 2 клетки (3 × 3 м). Фасад — юг (−Y).
# Круг правок 2026-12-06 (ревью P2, пакет 1): труба с воротниками и винт тисков — прокат (steel_r) вместо литья,
# дюраль — вмятин меньше (kit_p2.PAL_P2_R).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлый блестящий дюраль / тёмная легированная сталь / синие тиски.
# Подвижное: vise (винт тисков), loupe (лупа поворачивается на шарнире), fan (крыльчатка на трубе), lamp (WB4Lamp).
# Пустышка smoke — над трубой (лёгкий дым, пока идёт крафт).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/workbench_4/build_workbench_4.py        (→ workbench_4.blend)
#   python3 art/source/lib/blender_run.py art/source/workbench_4/export_workbench_4.py       (→ art/export/workbench_4.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/workbench_4.glb cells=2x2 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/workbench_4.glb kind=building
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
B = K.Building('workbench_4', cells=(2, 2))
m = K2.mats('plank', 'plank_y', 'alloy', 'dural', 'steel_l', 'blue', 'rubber', 'graphite', 'glass_c', 'tin', 'cardboard',
           'rust', 'enamel', 'brass', 'block_l')
m['lamp'] = K.mat('enamel', name='WB4Lamp', emit=('#FFC36B', 3.0))
rnd = random.Random(14)
B.node('Details')

# ---------- будка: стойки из легированной стали, дюралевая обшивка и крыша ----------
ZF, ZB = 3.0, 2.62
YF, YB = -1.15, 1.02
XL, XR = -1.36, 1.32


def roof_z(y):
    return ZF + (y - YF) * (ZB - ZF) / (YB - YF)


PF, PB = -0.98, 0.94
posts, flanges = [], []
for x in (XL + 0.07, XR - 0.07):
    for y in (PF, PB):
        h = roof_z(y) - 0.14
        posts.append(K.box((0.05, 0.1, h), (x, y, h / 2)))                       # двутавр: стенка
        flanges.append(K.box((0.12, 0.025, h), (x, y - 0.05, h / 2)))
        flanges.append(K.box((0.12, 0.025, h), (x, y + 0.05, h / 2)))
        flanges.append(K.box((0.22, 0.22, 0.03), (x, y, 0.015)))                 # опорная плита
B.add('posts', K.merge(*posts, *flanges), m['alloy'])
B.add('purlins', K.merge(K.box((XR - XL, 0.1, 0.14), ((XL + XR) / 2, PF, roof_z(PF) - 0.08)),
                         K.box((XR - XL, 0.1, 0.14), ((XL + XR) / 2, PB, roof_z(PB) - 0.08)),
                         K.beam((0.0, PF, roof_z(PF) - 0.06), (0.0, PB, roof_z(PB) - 0.06), 0.08, 0.1)), m['alloy'])
# крыша: три листа дюраля внахлёст с фальцами (стоячие швы вдоль ската — геометрия), отогнутый передний край,
# заклёпки рядами по прогонам (шляпки 16 граней — мелочь)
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
# обшивка панелями дюраля (зад, запад, восток — задняя половина), на швах накладки
pan, seams = [], []
H0 = 0.12
for i in range(4):
    w = (XR - XL - 0.14) / 4
    x = XL + 0.07 + w * (i + 0.5)
    h = roof_z(PB) - 0.16 - H0
    pan.append(K.box((w - 0.006, 0.025, h), (x, PB + 0.065, H0 + h / 2)))
    seams.append(K.box((0.05, 0.03, h), (XL + 0.07 + w * i, PB + 0.085, H0 + h / 2)))
for side, x, ys in (('w', XL, (PF, PB)), ('e', XR, (0.05, PB))):
    n = 3 if side == 'w' else 2
    for i in range(n):
        w = (ys[1] - ys[0]) / n
        y = ys[0] + w * (i + 0.5)
        h = roof_z(y) - 0.16 - H0
        pan.append(K.box((0.025, w - 0.006, h), (x, y, H0 + h / 2)))
        seams.append(K.box((0.03, 0.05, h), (x + (0.02 if side == 'e' else -0.02), ys[0] + w * i, H0 + h / 2)))
B.add('walls', K.merge(*pan), m['dural'])
B.add('wall_seams', K.merge(*seams), m['dural'], 'Details')
# цоколь из блоков под обшивкой
B.add('plinth', K.merge(K.box((XR - XL, 0.2, 0.12), ((XL + XR) / 2, PB + 0.06, 0.06)),
                        K.box((0.2, PB - PF, 0.12), (XL, (PF + PB) / 2, 0.06)),
                        K.box((0.2, PB - 0.05, 0.12), (XR, (0.05 + PB) / 2, 0.06))), m['block_l'])

# ---------- стол из легированной стали, синие тиски ----------
TZ = 0.92
TX0, TX1, TY0, TY1 = -1.25, 0.5, -0.62, 0.18
B.add('floor_boards', K.merge(*[K.box((TX1 - TX0 + 0.3, 0.19, 0.04), ((TX0 + TX1) / 2, TY0 + 0.1 + i * 0.2, 0.02))
                                for i in range(4)]), m['plank'])
B.add('bench_top', K.box((TX1 - TX0, TY1 - TY0, 0.07), ((TX0 + TX1) / 2, (TY0 + TY1) / 2, TZ - 0.035), r=0.012),
      m['alloy'])
fr = []
for x in (TX0 + 0.06, TX1 - 0.06):
    for y in (TY0 + 0.06, TY1 - 0.06):
        fr.append(K.box((0.08, 0.08, TZ - 0.07), (x, y, (TZ - 0.07) / 2 + 0.04)))
    fr.append(K.box((0.06, TY1 - TY0 - 0.12, 0.06), (x, (TY0 + TY1) / 2, 0.24)))
B.add('bench_frame', K.merge(*fr), m['alloy'])
CX0, CX1 = TX1 - 0.68, TX1 - 0.1
B.add('bench_cabinet', K.box((CX1 - CX0, TY1 - TY0 - 0.14, TZ - 0.36), ((CX0 + CX1) / 2, (TY0 + TY1) / 2 + 0.02,
                                                                        0.28 + (TZ - 0.36) / 2 - 0.02)), m['alloy'])
df, dh = K2.drawers(CX0 + 0.02, CX1 - 0.02, 0.28, TZ - 0.12, TY0 + 0.09, 3)
B.add('bench_drawers', df, m['alloy'])
B.add('drawer_handles', dh, m['dural'], 'Details')
VX, VY = 0.05, TY0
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

# ---------- вытяжной зонт над левой половиной стола, труба выше крыши ----------
HX, HY = -0.72, -0.1
hood = geo.bm_lathe([(0.0, 2.32), (0.16, 2.32), (0.16, 2.2), (0.62, 1.86), (0.62, 1.78), (0.0, 1.78)], seg=4)
for v in hood.verts:
    v.co.rotate(__import__('mathutils').Euler((0, 0, math.radians(45))))
    v.co.y *= 0.82
geo.move(hood, Vector((HX, HY, 0)))
B.add('hood', hood, m['dural'])
B.add('hood_rim', K.merge(*[K.box((0.88 if a == 0 else 0.03, 0.03 if a == 0 else 0.73, 0.06), c)
                            for a, c in ((0, (HX, HY - 0.36, 1.81)), (0, (HX, HY + 0.36, 1.81)),
                                         (1, (HX - 0.44, HY, 1.81)), (1, (HX + 0.44, HY, 1.81)))]), m['alloy'])
PZ1 = 3.75
B.add('duct', K.merge(K.cyl((HX, HY, 2.3), (HX, HY, PZ1), 0.13, 14),
                      K.cyl((HX, HY, 2.6), (HX, HY, 2.68), 0.16, 14),
                      K.cyl((HX, HY, roof_z(HY) + 0.02), (HX, HY, roof_z(HY) + 0.1), 0.2, 14)), K2.roll_mat('z'))   # прокат
cap = geo.bm_lathe([(0.0, 0.18), (0.26, 0.0), (0.24, -0.02), (0.0, 0.14)], seg=14)
geo.move(cap, Vector((HX, HY, PZ1 + 0.12)))
B.add('duct_cap', K.merge(cap, *[K.cyl((HX + 0.11 * math.cos(a), HY + 0.11 * math.sin(a), PZ1 - 0.02),
                                       (HX + 0.11 * math.cos(a), HY + 0.11 * math.sin(a), PZ1 + 0.13), 0.012, 4)
                                 for a in (0.5, 2.6, 4.7)]), m['dural'])
# вентилятор: кожух на трубе, крыльчатка видна сквозь решётку спереди
B.add('fan_box', K.merge(K.cyl((HX, HY - 0.05, 2.95), (HX, HY - 0.3, 2.95), 0.22, 16)), m['alloy'])
B.node('fan', (HX, HY - 0.31, 2.95), (90, 0, 0))
blades = [K.disc((HX, HY - 0.31, 2.95), 0.05, 0.03, 'Y', 8)]
for k in range(4):
    a = math.radians(45 + 90 * k)
    blades.append(K.box((0.17, 0.012, 0.07), (HX + 0.1 * math.cos(a), HY - 0.31, 2.95 + 0.1 * math.sin(a)),
                        rot=(0, -math.degrees(a), 0)))
B.add('fan_blades', K.merge(*blades), m['blue'], 'fan')
from mathutils import Matrix
gr = K.merge(geo.bm_torus(0.21, 0.018, seg=16, rseg=4), K.box((0.42, 0.02, 0.02), (0, 0, 0)), K.box((0.02, 0.42, 0.02), (0, 0, 0)))
B.add('fan_grille', K2.IT.xf(gr, Matrix.Translation((HX, HY - 0.33, 2.95)) @ Matrix.Rotation(math.radians(90), 4, 'X')),
      m['alloy'], 'Details')
# под зонтом — лоток с банками смесей
B.add('mix_tray', K.box((0.6, 0.34, 0.04), (HX, -0.2, TZ + 0.02), r=0.008), m['tin'])
B.add('mix_jars', K.merge(KP.jar((HX - 0.18, -0.2, TZ + 0.04), 0.06, 0.13, 10), KP.jar((HX, -0.16, TZ + 0.04), 0.07, 0.16, 10),
                          KP.jar((HX + 0.17, -0.22, TZ + 0.04), 0.055, 0.11, 10)), m['glass_c'], 'Details')

# ---------- лампа-лупа на шарнирном кронштейне (loupe: поворачивается) ----------
LX, LY = 0.42, -0.5
B.add('loupe_clamp', K.merge(K.box((0.1, 0.12, 0.12), (LX, LY, TZ + 0.02), r=0.01),
                             K.cyl((LX, LY, TZ + 0.05), (LX, LY, TZ + 0.5), 0.022, 8),
                             K.cyl((LX, LY, TZ + 0.5), (LX - 0.25, LY - 0.05, TZ + 0.78), 0.02, 8)), m['blue'])
B.node('loupe', (LX - 0.25, LY - 0.05, TZ + 0.78))
ring = geo.bm_torus(0.13, 0.035, seg=18, rseg=6)
geo.move(ring, Vector((0, 0, 0)))
lens = geo.bm_cyl(0.11, 0.015, 18, 'Z')
lp = K.merge(K.cyl((LX - 0.25, LY - 0.05, TZ + 0.78), (LX - 0.42, LY - 0.08, TZ + 0.62), 0.018, 6))
B.add('loupe_arm', lp, m['blue'], 'loupe')
from mathutils import Matrix
Ml = Matrix.Translation((LX - 0.48, LY - 0.1, TZ + 0.56)) @ Matrix.Rotation(math.radians(-25), 4, 'Y')
B.add('loupe_ring', K2.IT.xf(ring, Ml), m['enamel'], 'loupe')
B.add('loupe_lens', K2.IT.xf(lens, Ml), m['glass_c'], 'loupe')

# ---------- лампа под навесом справа (lamp) ----------
QX, QY = 0.75, -0.3
B.node('lamp', (QX, QY, roof_z(QY) - 0.05))
B.add('lamp_rod', K.cyl((QX, QY, roof_z(QY) - 0.05), (QX, QY, 2.2), 0.01, 4), m['rubber'], 'lamp')
shade = geo.bm_lathe([(0.03, 0.0), (0.2, -0.1), (0.21, -0.12), (0.18, -0.12), (0.0, -0.02)], seg=14)
geo.move(shade, Vector((QX, QY, 2.2)))
B.add('lamp_shade', shade, m['dural'], 'lamp')
B.add('lamp_bulb', K2.sphere((QX, QY, 2.1), 0.055), m['lamp'], 'lamp', smooth=True)

# ---------- справа: стеллаж с ящиками взломщика у восточной стены ----------
RX = 1.05
B.add('rack', K.merge(*[K.box((0.04, 0.04, 1.6), (RX + dx, 0.62 + dy, 0.8)) for dx in (-0.25, 0.25) for dy in (-0.2, 0.2)],
                      *[K.box((0.56, 0.46, 0.03), (RX, 0.62, z)) for z in (0.4, 0.9, 1.4)]), m['alloy'])
B.add('rack_boxes', K.merge(K.box((0.42, 0.36, 0.2), (RX, 0.6, 0.52), r=0.01),
                            K.box((0.3, 0.3, 0.16), (RX - 0.08, 0.6, 1.0), r=0.01, rot=(0, 0, 6)),
                            K.box((0.22, 0.3, 0.26), (RX + 0.12, 0.62, 1.545), r=0.01)), K.mat('olive'))
B.add('rack_case', K.box((0.44, 0.3, 0.12), (RX + 0.0, 0.66, 1.08), r=0.02), m['blue'], 'Details')
B.add('cable', K.tube([(HX + 0.13, HY, 2.45), (XL + 0.12, PB - 0.1, 2.45), (XL + 0.12, PB - 0.1, 0.03)], 0.012, 5),
      m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (0.6, -1.3, 0), K.FACE_N)
B.empty('bubble', (0.2, 0.0, 3.4))
B.empty('ready', (-0.25, -1.5, 2.25))
B.empty('out_top', (-0.95, -0.42, TZ))
B.empty('out_top_2', (-0.45, -0.42, TZ))
B.empty('fx_work', (VX, VY - 0.06, TZ + 0.34))
B.empty('smoke', (HX, HY, PZ1 + 0.35))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'workbench_4.blend'))

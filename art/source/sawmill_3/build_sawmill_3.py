# Лесопилка ур. 3 — sawmill_3 (Каталог 2.3, таблица уровней): эпоха «крепко». Цех-навес на сварных стальных
# фермах (светлая сталь), под ним — многопильный станок (тёмный корпус, сверху кожух пил с прорезью — видны
# верхушки дисков) с жёлтым роликовым рольгангом подачи слева и столом выхода справа; в северо-восточном углу —
# циклон-пылеуловитель: конус на ножках с трубой выше крыши (4,5 м) — примета издалека; от станка к циклону —
# труба аспирации. Штабель брёвен слева (log_in), доски спереди справа (out_stack, 3 ступени).
# Рецепт виден: 60 досок (кровля-обрешётка, настил), 40 блоков (фундамент станка и опоры циклона), 10 стали
# (фермы, станок, циклон). Площадка 5 × 3 м → 3 × 2 клетки (4,5 × 3 м), как у ур. 1–2. Фасад — юг (−Y).
# Круг правок 2026-12-06 (ревью P2, пакет 1): фермы, циклон, труба и аспирация — прокат (steel_r*) вместо литья,
# блоки опор — шлакоблок (kit_p2.PAL_P2_R).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлая сталь ферм и циклона / тёмный станок / жёлтый рольганг.
# Подвижное: rollers → roller_1…6 (каждый крутится вокруг своей оси Y), saws (вал с пилами, ось Y),
# log_feed (бревно на рольганге, ползёт к пилам), out_stack → out_stack_1…3; пустышки cyclone_puff (выброс
# опилок над циклоном), fx_sawdust (опилки у пил).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/sawmill_3/build_sawmill_3.py        (→ sawmill_3.blend)
#   python3 art/source/lib/blender_run.py art/source/sawmill_3/export_sawmill_3.py       (→ art/export/sawmill_3.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/sawmill_3.glb cells=3x2 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/sawmill_3.glb kind=building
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
B = K.Building('sawmill_3', cells=(3, 2))
m = K2.mats('plank_v', 'plank', 'steel_l', 'steel_d', 'graphite', 'yellow', 'rubber', 'corr', 'block_l', 'bark',
           'endgrain', 'dark', 'enamel', 'iron_c')
B.node('Details')

# ---------- фермы цеха: колонны, наклонный верхний пояс, нижний пояс, раскосы ----------
X0, X1 = -2.08, 0.84
PF, PB = -1.2, 1.2
ZF, ZB = 3.3, 2.9                 # верх колонн спереди и сзади (скат на север)
ZL = 2.55                          # нижний пояс


def rz(y):
    return ZF + (y - PF) * (ZB - ZF) / (PB - PF)


TR = (-2.0, -0.62, 0.76)
cols, chords, webs = [], [], []
for x in TR:
    for y in (PF, PB):
        cols.append(K.box((0.12, 0.12, rz(y)), (x, y, rz(y) / 2)))
    chords.append(K.beam((x, PF - 0.15, rz(PF - 0.15) + 0.05), (x, PB + 0.15, rz(PB + 0.15) + 0.05), 0.1, 0.12))
    chords.append(K.beam((x, PF, ZL), (x, PB, ZL), 0.08, 0.08))
    n = 4
    for i in range(n):
        ya = PF + (PB - PF) * i / n
        yb = PF + (PB - PF) * (i + 1) / n
        if i % 2 == 0:
            webs.append(K.beam((x, ya, ZL), (x, yb, rz(yb)), 0.05, 0.05))
        else:
            webs.append(K.beam((x, ya, rz(ya)), (x, yb, ZL), 0.05, 0.05))
K2.rolled(B, 'columns', cols)               # фермы — прокат: рисунок вдоль колонны, пояса и раскоса
K2.rolled(B, 'truss_chords', chords)
K2.rolled(B, 'truss_webs', webs)
B.add('col_pads', K.merge(*[K.box((0.3, 0.3, 0.12), (x, y, 0.06), r=0.012) for x in TR for y in (PF, PB)]), m['block_l'])
B.add('purlins', K.merge(*[K.box((X1 - X0, 0.08, 0.08), ((X0 + X1) / 2, y, rz(y) + 0.15)) for y in (-1.05, -0.35, 0.35, 1.05)]),
      m['steel_d'])
# кровля: три плоских листа профлиста (рёбра — фактурой), между ними отверстие под трубу циклона
CYX, CYY = 1.5, 0.5
sheets = []
for xa, xb in ((X0 - 0.05, -0.6), (-0.64, X1 + 0.05)):
    sheets.append(K2.corr_roof(xa, xb, PF - 0.2, PB + 0.2, rz(PF - 0.2) + 0.22, rz(PB + 0.2) + 0.22))
B.add('roof', K.merge(*sheets), K.mat('sheet'))

# ---------- рольганг подачи (rollers → roller_k) ----------
YC = -0.15
RZ = 0.78
RX0, RX1 = -1.55, -0.55
B.add('conveyor_frame', K.merge(K.box((RX1 - RX0 + 0.1, 0.06, 0.12), ((RX0 + RX1) / 2, YC - 0.36, RZ - 0.08)),
                                K.box((RX1 - RX0 + 0.1, 0.06, 0.12), ((RX0 + RX1) / 2, YC + 0.36, RZ - 0.08)),
                                *[K.box((0.06, 0.06, RZ - 0.1), (x, YC + s * 0.36, (RZ - 0.1) / 2))
                                  for x in (RX0 + 0.05, RX1 - 0.05) for s in (-1, 1)],
                                *[K.box((0.05, 0.72, 0.05), (x, YC, 0.25)) for x in (RX0 + 0.05, RX1 - 0.05)]),
      m['steel_d'])
B.node('rollers', (RX0, YC, RZ))
nR = 6
for k in range(nR):
    x = RX0 + 0.1 + k * (RX1 - RX0 - 0.2) / (nR - 1)
    nd = 'roller_%d' % (k + 1)
    B.node(nd, (x, YC, RZ), parent='rollers')
    B.add(nd, K.merge(K.cyl((x, YC - 0.32, RZ), (x, YC + 0.32, RZ), 0.06, 12),
                      K.cyl((x, YC - 0.37, RZ), (x, YC + 0.37, RZ), 0.02, 6)), m['yellow'], nd)
B.node('log_feed', (RX0 + 0.3, YC, RZ + 0.2))
B.add('log_feed', K.log((RX0 - 0.15, YC, RZ + 0.2), (RX1 + 0.1, YC, RZ + 0.2), 0.15, seed=7),
      [m['bark'], m['endgrain']], 'log_feed')

# ---------- многопильный станок ----------
MX0, MX1 = -0.55, 0.35
B.add('machine_plinth', K.box((MX1 - MX0 + 0.2, 1.1, 0.14), ((MX0 + MX1) / 2, YC, 0.07), r=0.015), m['block_l'])
B.add('machine_body', K.merge(K.box((MX1 - MX0, 0.9, 0.7), ((MX0 + MX1) / 2, YC, 0.49), r=0.03),
                              K.box((MX1 - MX0 - 0.1, 0.8, 0.06), ((MX0 + MX1) / 2, YC, 0.87))), m['graphite'])
# кожух пил: короб над столом с прорезью спереди; пилы видны в прорези
B.add('saw_hood', K.merge(K.box((0.5, 0.86, 0.06), ((MX0 + MX1) / 2, YC, 1.4), r=0.02),
                          K.box((0.5, 0.06, 0.5), ((MX0 + MX1) / 2, YC + 0.4, 1.15)),
                          K.box((0.06, 0.86, 0.5), (MX0 + 0.22, YC, 1.15)),
                          K.box((0.06, 0.86, 0.5), (MX1 - 0.22, YC, 1.15))), m['yellow'])
B.node('saws', ((MX0 + MX1) / 2, YC, 1.0))
blades = [K.cyl(((MX0 + MX1) / 2, YC - 0.36, 1.0), ((MX0 + MX1) / 2, YC + 0.36, 1.0), 0.035, 8)]
for k in range(4):
    blades.append(K.disc(((MX0 + MX1) / 2, YC - 0.24 + k * 0.16, 1.0), 0.3, 0.02, 'Y', 24))
B.add('saw_blades', K.merge(*blades), m['steel_l'], 'saws')
# прижимные ролики подачи над входом, мотор сбоку сзади с ремнём
B.add('press_rolls', K.merge(*[K.cyl((MX0 - 0.02, YC - 0.32, z), (MX0 - 0.02, YC + 0.32, z), 0.07, 12) for z in (1.15,)],
                             K.box((0.14, 0.06, 0.5), (MX0 - 0.02, YC - 0.38, 1.1)),
                             K.box((0.14, 0.06, 0.5), (MX0 - 0.02, YC + 0.38, 1.1))), m['steel_d'])
B.add('motor', K.merge(K.cyl(((MX0 + MX1) / 2 - 0.25, YC + 0.65, 0.5), ((MX0 + MX1) / 2 + 0.25, YC + 0.65, 0.5), 0.2, 16),
                       K.box((0.4, 0.36, 0.08), ((MX0 + MX1) / 2, YC + 0.65, 0.28))), m['enamel'])
B.add('belt_guard', K.box((0.12, 0.5, 0.7), (MX1 + 0.02, YC + 0.42, 0.75), r=0.04), m['yellow'])
B.add('control_box', K.box((0.3, 0.14, 0.4), (MX0 + 0.15, YC - 0.53, 1.0), r=0.02), m['steel_d'])
B.add('control_buttons', K.merge(K.disc((MX0 + 0.1, YC - 0.61, 1.06), 0.035, 0.03, 'Y', 10),
                                 K.disc((MX0 + 0.2, YC - 0.61, 1.06), 0.035, 0.03, 'Y', 10)), m['yellow'], 'Details')
# стол выхода
OX0, OX1 = MX1, 1.15
B.add('out_table', K.merge(K.box((OX1 - OX0, 0.8, 0.05), ((OX0 + OX1) / 2, YC, RZ + 0.05)),
                           *[K.box((0.06, 0.06, RZ), (x, YC + s * 0.34, RZ / 2)) for x in (OX1 - 0.05,) for s in (-1, 1)]),
      m['steel_d'])
B.add('out_boards', K.merge(*[K.box((0.75, 0.13, 0.04), ((OX0 + OX1) / 2 + 0.05, YC - 0.24 + k * 0.16, RZ + 0.095))
                              for k in range(4)]), m['plank_v'])

# ---------- циклон в северо-восточном углу, труба выше крыши ----------
CR = 0.5
cyc = geo.bm_lathe([(0.07, 1.25), (0.1, 1.25), (CR, 2.35), (CR, 3.2), (0.22, 3.36), (0.0, 3.36)], seg=20)
geo.move(cyc, Vector((CYX, CYY, 0)))
B.add('cyclone', cyc, K2.roll_mat('z'))           # циклон — гнутый лист проката
bands = [K2.band_arc(CR + 0.015, 0.06, 0.03, 0.0, 360.0, 64) for _ in range(2)]      # плоские бандажи
geo.move(bands[0], Vector((CYX, CYY, 2.37)))
geo.move(bands[1], Vector((CYX, CYY, 3.15)))
B.add('cyclone_bands', K.merge(*bands), m['steel_d'])
B.add('cyclone_ring', K.merge(*[K.beam((CYX + 0.58 * math.cos(a), CYY + 0.58 * math.sin(a), 0.9), (CYX + 0.58 * math.cos(b), CYY + 0.58 * math.sin(b), 0.9), 0.05) for a, b in ((math.radians(45 + 90 * k), math.radians(135 + 90 * k)) for k in range(4))]), m['steel_d'])
B.add('cyclone_legs', K.merge(*[K.beam((CYX + 0.62 * math.cos(a), CYY + 0.62 * math.sin(a), 0.12), 
                                       (CYX + CR * math.cos(a), CYY + CR * math.sin(a), 2.4), 0.08)
                                for a in (math.radians(45 + 90 * k) for k in range(4))]), m['steel_d'])
B.add('cyclone_pads', K.merge(*[K.box((0.24, 0.24, 0.12), (CYX + 0.62 * math.cos(a), CYY + 0.62 * math.sin(a), 0.06), r=0.01)
                                for a in (math.radians(45 + 90 * k) for k in range(4))]), m['block_l'])
B.add('cyclone_pipe', K.merge(K.cyl((CYX, CYY, 3.3), (CYX, CYY, 4.45), 0.14, 14),
                              K.cyl((CYX, CYY, 3.9), (CYX, CYY, 3.98), 0.17, 14)), K2.roll_mat('z'))
cap = geo.bm_lathe([(0.0, 0.16), (0.24, 0.0), (0.22, -0.02), (0.0, 0.12)], seg=14)
geo.move(cap, Vector((CYX, CYY, 4.58)))
B.add('pipe_cap', K.merge(cap, *[K.cyl((CYX + 0.1 * math.cos(a), CYY + 0.1 * math.sin(a), 4.43),
                                       (CYX + 0.1 * math.cos(a), CYY + 0.1 * math.sin(a), 4.58), 0.012, 4)
                                 for a in (0.5, 2.6, 4.7)]), m['steel_d'])
# мешок под конусом и труба аспирации от кожуха пил к циклону (вход сбоку по касательной)
B.add('dust_bag', KP.sack((CYX, CYY, 0.12), 0.42, 0.42, 0.95, tie=False, seed=3), K.mat('sack'))
B.add('aspiration', K.tube([((MX0 + MX1) / 2, YC + 0.1, 1.43), ((MX0 + MX1) / 2, YC + 0.1, 2.3),
                            (CYX - 0.7, CYY - 0.45, 2.3), (CYX - 0.1, CYY - CR + 0.02, 2.9)], 0.1, 10), K2.roll_mat('x'))

# ---------- штабель брёвен слева (log_in) ----------
LX = -1.82
B.add('log_pile', K.merge(*[K.log((LX + dx, 0.1, 0.15 + z), (LX + dx, 1.25, 0.15 + z), 0.15, seed=30 + i)
                           for i, (dx, z) in enumerate(((-0.15, 0), (0.15, 0), (0.0, 0.26)))]),
      [m['bark'], m['endgrain']])
B.add('pile_stakes', K.merge(K.box((0.06, 0.06, 0.6), (LX - 0.33, 0.35, 0.3)), K.box((0.06, 0.06, 0.6), (LX - 0.33, 1.0, 0.3))),
      m['steel_d'])

# ---------- доски спереди справа (out_stack, 3 ступени) ----------
SX, SY = 1.3, -0.98
B.add('bearers', K.merge(K.beam((SX - 0.5, SY - 0.2, 0.04), (SX - 0.5, SY + 0.2, 0.04), 0.08),
                         K.beam((SX + 0.5, SY - 0.2, 0.04), (SX + 0.5, SY + 0.2, 0.04), 0.08)), m['dark'])
B.node('out_stack', (SX, SY, 0.08))
for s in range(3):
    nd = 'out_stack_%d' % (s + 1)
    z = 0.08 + s * 0.09
    B.node(nd, (SX, SY, z), parent='out_stack')
    B.add(nd, K.board_stack(2, 3, 1.2, 0.15, 0.045, (SX, SY, z), along='X', seed=s + 3), m['plank_v'], nd)
B.add('sawdust', K.merge(K.box((0.9, 0.5, 0.03), (-0.05, YC - 0.75, 0.015), r=0.012)), m['endgrain'], 'Details')
B.add('cable', K.tube([((MX0 + MX1) / 2 + 0.25, YC + 0.75, 0.5), (0.76, PB - 0.1, 0.3), (0.76, PB - 0.1, 0.02)], 0.016, 5),
      m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (-1.35, -1.3, 0), K.FACE_N)
B.empty('bubble', (-0.1, 0.2, 3.9))
B.empty('ready', (1.3, -1.35, 2.15))
B.empty('log_in', (LX, 0.6, 0.75))
B.empty('fx_sawdust', ((MX0 + MX1) / 2 + 0.3, YC - 0.3, 0.95))
B.empty('cyclone_puff', (CYX, CYY, 4.75))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'sawmill_3.blend'))

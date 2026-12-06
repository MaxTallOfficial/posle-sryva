# Лесопилка ур. 2 — sawmill_2 (Каталог 2.3, таблица уровней): ленточная пилорама. Рельсы на шпалах из светлых
# блоков вдоль площадки, по ним ходит портал (тёмная сварная рама на колёсах) с горизонтальной ленточной пилой:
# два шкива в жёлтых кожухах по бокам бревна, между ними — лента, сверху мотор; бревно лежит на стальных
# поперечинах и прижато упорами. Навес из досок на четырёх столбах (столбы на блоках).
# Рецепт виден: 40 досок (навес, штабель), 20 блоков (шпалы, подставки столбов), 10 железа (рельсы, портал).
# Площадка по ТЗ 5 × 3 м → 3 × 2 клетки (4,5 × 3 м), как у ур. 1. Фасад — юг (−Y). Высота 3,0 м.
# Тона: светлые блоки и доски навеса / тёмные рельсы и портал / жёлтые кожухи шкивов.
# Навес — над задней полосой (y 0,5…1,4), портал и ход по рельсам с игровой камеры открыты.
# Круг качества 2026-12-06: K.hq (круглое 64: шкивы, колёса тележки, мотор, бревно), фаски 2 сегмента, рисунок
# фактур ярче; канистра у рельсов и багор-кантовка у штабеля.
# Подвижное («идёт работа»): carriage ходит по рельсам вдоль X (от −0,6 до +1,5 м от исходного места), band —
# лента (сдвиг текстуры по U), log_feed — бревно (уменьшается/сменяется игрой).
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/sawmill_2/build_sawmill_2.py                         (→ sawmill_2.blend)
#   $T/brun.sh -f art/source/sawmill_2/sawmill_2.blend art/source/sawmill_2/export_sawmill_2.py   (→ art/export/sawmill_2.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/sawmill_2.glb cells=3x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/sawmill_2.glb kind=building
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
B = K.Building('sawmill_2', cells=(3, 2))
m = K.mats('plank_y', 'plank_v', 'old', 'old_h', 'dark', 'steel', 'steel_l', 'yellow', 'rubber', 'graphite',
           'block_l', 'iron_c', 'enamel', 'bark', 'endgrain')
rnd = random.Random(21)
B.node('Details')

YC = 0.25                       # ось пути
G = 0.55                        # полуширина колеи
RX0, RX1 = -1.42, 1.78          # рельсы по X
RZ = 0.2                        # верх шпал

# ---------- шпалы из блоков, рельсы ----------
sl = []
for i, x in enumerate([RX0 + 0.15 + k * 0.565 for k in range(6)]):
    for j in range(4):
        y = YC - 0.75 + 0.2 + j * 0.37
        sl.append(K.box((0.36, 0.35, 0.19), (x + rnd.uniform(-0.02, 0.02), y, 0.095), r=0.012,
                        rot=(0, 0, rnd.uniform(-2, 2))))
B.add('sleepers', K.merge(*sl), m['block_l'])
rails = []
for s in (-1, 1):
    y = YC + s * G
    rails.append(K.box((RX1 - RX0, 0.1, 0.03), ((RX0 + RX1) / 2, y, RZ + 0.015)))
    rails.append(K.box((RX1 - RX0, 0.035, 0.07), ((RX0 + RX1) / 2, y, RZ + 0.065)))
    rails.append(K.box((RX1 - RX0, 0.07, 0.03), ((RX0 + RX1) / 2, y, RZ + 0.11)))
    for x in (RX0 + 0.03, RX1 - 0.03):                 # упоры на концах
        rails.append(K.box((0.06, 0.14, 0.16), (x, y, RZ + 0.08)))
B.add('rails', K.merge(*rails), m['steel'])
# ложе бревна: стальные поперечины на шпалах (между рельсами)
BZ = RZ + 0.16
bunks = []
for x in (-1.0, -0.15, 0.7, 1.5):
    bunks.append(K.box((0.1, 2 * G - 0.18, 0.1), (x, YC, BZ - 0.05)))
    bunks.append(K.box((0.06, 0.06, 0.22), (x, YC + 0.32, BZ + 0.11)))      # упор-прижим за бревном
B.add('bunks', K.merge(*bunks), m['iron_c'])

# ---------- бревно (log_feed) ----------
LR = 0.25
LZ = BZ + LR
B.node('log_feed', (0.3, YC, LZ))
B.add('log_feed', K.log((-1.3, YC + 0.02, LZ), (1.68, YC - 0.02, LZ), LR, seed=5, seg=10, wobble=0.05),
      [m['bark'], m['endgrain']], 'log_feed')
# снятый горбыль и опил на бревне — верх отпилен ровной плоскостью (светлая полоса пропила)
B.add('log_cut', K.box((1.6, 0.34, 0.02), (0.85, YC, LZ + LR - 0.03)), m['endgrain'], 'log_feed')

# ---------- портал с ленточной пилой (carriage) ----------
CX = -0.55
B.node('carriage', (CX, YC, RZ + 0.13))
fr = []
for s in (-1, 1):
    y = YC + s * G
    for dx in (-0.28, 0.28):
        fr.append(K.box((0.08, 0.08, 1.5), (CX + dx, y, RZ + 0.2 + 0.75), r=0.008))
    fr.append(K.box((0.72, 0.12, 0.1), (CX, y, RZ + 0.2), r=0.01))                 # нижняя тележка
    fr.append(K.box((0.66, 0.08, 0.08), (CX, y, RZ + 1.62), r=0.008))
    fr.append(K.beam((CX - 0.28, y, RZ + 0.35), (CX + 0.28, y, RZ + 1.3), 0.05, 0.05))
for dx in (-0.28, 0.28):
    fr.append(K.box((0.08, 2 * G + 0.08, 0.1), (CX + dx, YC, RZ + 1.68), r=0.008))   # верхние перекладины
B.add('carriage_frame', K.merge(*fr), m['steel'], 'carriage')
wh = []
for s in (-1, 1):
    for dx in (-0.22, 0.22):
        wh.append(K.disc((CX + dx, YC + s * (G + 0.065), RZ + 0.16), 0.08, 0.05, 'Y', 12))
B.add('carriage_wheels', K.merge(*wh), m['graphite'], 'carriage')
# головка пилы: балка-салазки поперёк, на ней два шкива в жёлтых кожухах (ось — Z), между ними лента
HZ = LZ + 0.12                         # высота ленты: срезает верх бревна
WR = 0.3
W0, W1 = YC - G - 0.22, YC + G + 0.22  # центры шкивов по Y
B.add('saw_beam', K.merge(K.box((0.14, W1 - W0, 0.14), (CX + 0.22, YC, HZ + 0.17), r=0.01),
                          K.box((0.08, 0.08, 1.62 - (HZ + 0.17) + RZ), (CX + 0.22, YC - G + 0.05, (HZ + 0.17 + RZ + 1.62) / 2)),
                          K.box((0.08, 0.08, 1.62 - (HZ + 0.17) + RZ), (CX + 0.22, YC + G - 0.05, (HZ + 0.17 + RZ + 1.62) / 2))),
      m['iron_c'], 'carriage')


def housing(cy):
    """кожух шкива: плоский цилиндр с откусанным краем со стороны ленты (D-форма)"""
    prof = [(0.0, -0.11), (WR + 0.06, -0.11), (WR + 0.08, -0.08), (WR + 0.08, 0.08), (WR + 0.06, 0.11), (0.0, 0.11)]
    bm = geo.bm_lathe(prof, seg=18)
    geo.move(bm, Vector((CX, cy, HZ + 0.02)))
    return bm


B.add('wheel_covers', K.merge(housing(W0), housing(W1),
                              K.box((0.16, W1 - W0 - 2 * WR, 0.16), (CX + WR, YC, HZ + 0.02), r=0.02)),   # кожух обратной ветви
      m['yellow'], 'carriage')
B.node('band', (CX - WR - 0.005, YC, HZ), parent='carriage')
B.add('band', K.box((0.012, W1 - W0, 0.07), (CX - WR - 0.005, YC, HZ)), m['steel_l'], 'band')
# мотор на кожухе дальнего шкива (бензиновый, с баком) и ручка оператора
B.add('motor', K.merge(K.box((0.36, 0.32, 0.3), (CX + 0.02, W1 + 0.02, HZ + 0.3), r=0.04),
                       K.cyl((CX + 0.02, W1 + 0.02, HZ + 0.45), (CX + 0.02, W1 + 0.02, HZ + 0.56), 0.11, 12)),
      m['enamel'], 'carriage')
B.add('motor_dark', K.merge(K.box((0.22, 0.12, 0.2), (CX - 0.12, W1 + 0.2, HZ + 0.25), r=0.02),
                            K.cyl((CX + 0.1, W1 - 0.1, HZ + 0.56), (CX + 0.1, W1 - 0.1, HZ + 0.63), 0.03, 8)),
      m['graphite'], 'carriage')
B.add('push_handle', K.tube([(CX - 0.28, YC - G, RZ + 1.0), (CX - 0.55, YC - G - 0.05, RZ + 1.05),
                             (CX - 0.55, YC - G - 0.05, RZ + 1.35), (CX - 0.28, YC - G, RZ + 1.4)], 0.022, 6),
      m['rubber'], 'carriage')

# ---------- навес из досок на четырёх столбах (на блоках) ----------
PXs = (-1.98, 1.98)
PF, PB = 0.52, 1.4
ZF, ZB = 3.0, 2.62
slope = (ZB - ZF) / (PB - PF)


def rz(y):
    return ZF + (y - PF) * slope


posts, peds = [], []
for x in PXs:
    for y in (PF, PB):
        peds.append(K.box((0.36, 0.36, 0.2), (x, y, 0.1), r=0.015, rot=(0, 0, rnd.uniform(-5, 5))))
        posts.append(K.beam((x, y, 0.2), (x, y, rz(y) - 0.13), 0.13, r=0.012))
B.add('post_blocks', K.merge(*peds), m['block_l'])
B.add('posts', K.merge(*posts), m['old'])
B.add('purlins', K.merge(K.beam((PXs[0] - 0.12, PF, rz(PF) - 0.07), (PXs[1] + 0.12, PF, rz(PF) - 0.07), 0.12),
                         K.beam((PXs[0] - 0.12, PB, rz(PB) - 0.07), (PXs[1] + 0.12, PB, rz(PB) - 0.07), 0.12)),
      m['old_h'])
B.add('braces', K.merge(*[K.beam((x, PF, rz(PF) - 0.65), (x + s * 0.5, PF, rz(PF) - 0.12), 0.07)
                          for x, s in ((PXs[0], 1), (PXs[1], -1))]), m['old'])
y0, y1 = PF - 0.32, PB + 0.06
boards = []
n = 13
W = PXs[1] - PXs[0] + 0.24
for i in range(n):
    w = W / n
    x = PXs[0] - 0.12 + w / 2 + i * w
    dy = rnd.uniform(-0.04, 0.04)
    boards.append(K.beam((x, y0 + dy, rz(y0 + dy) + 0.02), (x, y1 + dy, rz(y1 + dy) + 0.02), w - 0.012, 0.035))
B.add('roof', K.merge(*boards), m['plank_y'])
# поперечные планки по кровле (прижимы)
B.add('roof_battens', K.merge(*[K.box((W + 0.05, 0.07, 0.03), (0.01, y, rz(y) + 0.055)) for y in (PF + 0.15, PB - 0.15)]),
      m['old_h'])

# ---------- штабель брёвен слева (log_in) ----------
LX = -1.88
B.add('log_pile', K.merge(*[K.log((LX + dx, -0.92, 0.15 + z), (LX + dx, 0.32, 0.15 + z), 0.15, seed=30 + i)
                           for i, (dx, z) in enumerate(((-0.15, 0), (0.15, 0), (0.0, 0.26)))]),
      [m['bark'], m['endgrain']])
B.add('pile_stakes', K.merge(K.beam((LX - 0.3, -0.7, 0), (LX - 0.3, -0.7, 0.55), 0.06),
                             K.beam((LX - 0.3, 0.15, 0), (LX - 0.3, 0.15, 0.55), 0.06)), m['dark'])

# ---------- доски спереди справа (out_stack, 3 ступени) ----------
SX, SY = 1.25, -1.1
B.add('bearers', K.merge(K.beam((SX - 0.55, SY - 0.2, 0.04), (SX - 0.55, SY + 0.2, 0.04), 0.08),
                         K.beam((SX + 0.55, SY - 0.2, 0.04), (SX + 0.55, SY + 0.2, 0.04), 0.08)), m['dark'])
B.node('out_stack', (SX, SY, 0.08))
for s in range(3):
    nd = 'out_stack_%d' % (s + 1)
    z = 0.08 + s * 0.09
    B.node(nd, (SX, SY, z), parent='out_stack')
    B.add(nd, K.board_stack(2, 3, 1.3, 0.16, 0.045, (SX, SY, z), along='X', seed=s + 3), m['plank_v'], nd)

# канистра с бензином у правого конца рельсов и багор-кантовка у штабеля (инструмент пильщика)
B.add('jerrycan', K.merge(K.box((0.18, 0.36, 0.46), (RX1 + 0.25, YC + 0.75, 0.23), r=0.02),
                          K.box((0.1, 0.03, 0.06), (RX1 + 0.25, YC + 0.62, 0.49), r=0.01),
                          K.cyl((RX1 + 0.25, YC + 0.85, 0.46), (RX1 + 0.25, YC + 0.9, 0.53), 0.025)),
      m['graphite'], smooth=True)
B.add('peavey', K.merge(K.cyl((LX + 0.32, -1.05, 0.02), (LX + 0.42, -0.6, 1.25), 0.02),
                        K.tube([(LX + 0.39, -0.72, 0.95), (LX + 0.52, -0.78, 0.9), (LX + 0.56, -0.85, 0.78)], 0.012)),
      m['steel'], smooth=True)
# опилки под порталом и у шпал
B.add('sawdust', K.merge(K.box((1.1, 0.5, 0.03), (0.3, YC - G - 0.2, 0.015), r=0.012),
                         K.box((0.6, 0.35, 0.05), (-0.1, YC - G - 0.25, 0.025), r=0.02)), m['endgrain'], 'Details')

# ---------- пустышки ----------
B.empty('use', (-1.3, -1.25, 0), K.FACE_N)
B.empty('bubble', (0.2, 0.25, 3.5))
B.empty('ready', (1.2, -0.9, 2.1))
B.empty('log_in', (LX, -0.3, 0.75))
B.empty('fx_sawdust', (CX - WR - 0.05, YC - G - 0.1, HZ))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'sawmill_2.blend'))

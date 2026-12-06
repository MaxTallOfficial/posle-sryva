# Рудный инкубатор ур. 1 — ore_incubator_1 (Каталог 2.6): своя выдуманная вещь из двух настоящих — гальванической
# ванны (металл нарастает на электродах) и плёночной теплицы. Короб-грядка из светлых блоков, над ним — дуги
# теплицы вдоль X; плёнка натянута на северную половину, с южной стороны закатана в рулон (ванны видны с игровой
# камеры); внутри — 2 ванны из тёмной легированной стали с медными шинами и штангами-электродами, на штангах
# нарастают друзы рудных кристаллов (crystal_1…2), у затравок — кварц; холодный бело-голубой свет раствора.
# Число ванн = числу ячеек (2) — видно издалека. Рецепт: 40 блоков (короб), 20 легированной стали (ванны), 10 кварца.
# Площадка (Предложение Каталога) 5 × 4 м → 3 × 3 клетки (4,5 × 4,5 м) — та же у ур. 2–3. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлая плёнка и блоки / тёмные ванны / холодный бело-голубой свет (IncGlow).
# Подвижное: crystal_1…2 (друзы растут в 3 ступени — масштаб узла), bath_glow_1…2 (раствор, IncGlow, пузырьки);
# пустышки cell_1…2 (центр ячейки, сбор), use, bubble, ready.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/ore_incubator_1/build_ore_incubator_1.py        (→ ore_incubator_1.blend)
#   python3 art/source/lib/blender_run.py art/source/ore_incubator_1/export_ore_incubator_1.py       (→ art/export/ore_incubator_1.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/ore_incubator_1.glb cells=3x3 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/ore_incubator_1.glb kind=building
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
B = K.Building('ore_incubator_1', cells=(3, 3))
m = K2.mats('block_l', 'alloy', 'steel_d', 'steel_l', 'copper', 'canvas', 'glass_c', 'rubber', 'plank', 'iron_c', 'stone')
m['film'] = K.mat('tarp', name='B_film')
m['glow'] = K2.mat('white_p', name='IncGlow', emit=('#BFE8FF', 3.0))
B.node('Details')

X0, X1, Y0, Y1 = -2.0, 2.0, -1.55, 1.55
BH = 0.5
B.add('bed_walls', K.merge(KP.block_wall(X0, X1, Y0 + 0.1, 0.0, 3, t=0.2, seed=1, r=0.0), KP.block_wall(X0, X1, Y1 - 0.1, 0.0, 3, t=0.2, seed=2, r=0.0),
                           KP.block_wall(Y0 + 0.2, Y1 - 0.2, X0 + 0.1, 0.0, 3, t=0.2, seed=3, along='Y', r=0.0),
                           KP.block_wall(Y0 + 0.2, Y1 - 0.2, X1 - 0.1, 0.0, 3, t=0.2, seed=4, along='Y', r=0.0)), m['block_l'])
FZ = 0.6
B.add('bed_floor', K.box((X1 - X0 - 0.4, Y1 - Y0 - 0.4, 0.05), (0, 0, FZ - 0.025)), m['plank'])

# ---------- дуги теплицы вдоль X, плёнка на северной половине, рулон с юга ----------
RA_, RH = (Y1 - Y0) / 2 - 0.05, 2.15
N = 12


def hoop(t):
    a = math.pi * t                       # 0 — юг, 1 — север
    return (-RA_ * math.cos(a), FZ + RH * math.sin(a))


arcs = []
for x in [X0 + 0.15 + (X1 - X0 - 0.3) * k / 4 for k in range(5)]:
    for i in range(N):
        y0, z0 = hoop(i / N)
        y1, z1 = hoop((i + 1) / N)
        arcs.append(K.beam((x, y0, z0), (x, y1, z1), 0.04, 0.04, up=(1, 0, 0)))
arcs.append(K.box((X1 - X0 - 0.3, 0.05, 0.05), (0, 0, FZ + RH)))
B.add('hoops', K.merge(*arcs), m['steel_l'])
import bmesh
film = bmesh.new()
rows = []
for i in range(N // 2 - 1, N + 1):
    y, z = hoop(i / N)
    rows.append((film.verts.new((X0 + 0.12, y * 1.01, z + 0.01)), film.verts.new((X1 - 0.12, y * 1.01, z + 0.01))))
for a, b in zip(rows[:-1], rows[1:]):
    film.faces.new((a[0], a[1], b[1], b[0]))
for f in film.faces:
    f.normal_update()
    if f.normal.z < 0 and f.normal.y < 0.5:
        f.normal_flip()
B.add('film', film, m['film'])
# торцы плёнкой (запад, восток) — северная половина
ends = []
for x, sgn in ((X0 + 0.12, -1), (X1 - 0.12, 1)):
    bm = bmesh.new()
    c = bm.verts.new((x, 0, FZ))
    vs = [bm.verts.new((x, hoop(i / N)[0], hoop(i / N)[1])) for i in range(N // 2 - 1, N + 1)]
    for a, b in zip(vs[:-1], vs[1:]):
        f = bm.faces.new((c, a, b) if sgn > 0 else (c, b, a))
    ends.append(bm)
B.add('film_ends', K.merge(*ends), m['film'])
ry, rz = hoop(N // 2 - 1.5)
B.add('film_roll', K.cyl((X0 + 0.12, ry - 0.05, rz), (X1 - 0.12, ry - 0.05, rz), 0.09, 10), m['film'])
B.add('roll_ties', K.merge(*[K.cyl((x, ry - 0.05, rz + 0.12), (x, ry - 0.05, rz - 0.12), 0.015, 4) for x in (-1.2, 0.0, 1.2)]), m['rubber'], 'Details')

# ---------- 2 ванны со штангами, кристаллы ----------
for k, bx in enumerate((-0.85, 0.85)):
    n = k + 1
    by = -0.05
    W, D, H = 1.25, 0.8, 0.5
    B.add('bath_%d' % n, K.merge(K.box((W, D, 0.05), (bx, by, FZ + 0.12)),
                                 K.box((W, 0.05, H), (bx, by - D / 2, FZ + 0.1 + H / 2)), K.box((W, 0.05, H), (bx, by + D / 2, FZ + 0.1 + H / 2)),
                                 K.box((0.05, D, H), (bx - W / 2, by, FZ + 0.1 + H / 2)), K.box((0.05, D, H), (bx + W / 2, by, FZ + 0.1 + H / 2)),
                                 *[K.box((0.08, 0.08, 0.12), (bx + sx * (W / 2 - 0.08), by + sy * (D / 2 - 0.08), FZ + 0.06)) for sx in (-1, 1) for sy in (-1, 1)]),
          m['alloy'])
    B.node('bath_glow_%d' % n, (bx, by, FZ + 0.5))
    B.add('bath_glow_%d' % n, K.box((W - 0.1, D - 0.1, 0.02), (bx, by, FZ + 0.5)), m['glow'], 'bath_glow_%d' % n)
    B.add('busbars_%d' % n, K.merge(*[K.box((W + 0.1, 0.06, 0.06), (bx, by + s * (D / 2 + 0.02), FZ + 0.66)) for s in (-1, 1)]), m['copper'])
    B.add('rods_%d' % n, K.merge(*[K.cyl((bx + dx, by - D / 2 - 0.04, FZ + 0.7), (bx + dx, by + D / 2 + 0.04, FZ + 0.7), 0.025, 8)
                                  for dx in (-0.35, 0.0, 0.35)]), m['steel_l'])
    B.node('crystal_%d' % n, (bx, by, FZ + 0.72))
    B.add('crystal_%d' % n, K.merge(*[K2.crystal_cluster((bx + dx, by + dy, FZ + 0.72), 0.32, 4, seed=10 * n + j)
                                      for j, (dx, dy) in enumerate(((-0.35, -0.12), (0.0, 0.1), (0.35, -0.08)))]), m['iron_c'], 'crystal_%d' % n)
    B.add('quartz_%d' % n, K.merge(*[K2.crystal_cluster((bx + dx, by - D / 2 - 0.12, FZ + 0.02), 0.16, 3, seed=50 + n * 3 + j, spread=0.05)
                                     for j, dx in enumerate((-0.4, 0.4))]), m['glass_c'], 'Details')
    B.empty('cell_%d' % n, (bx, by, FZ + 0.75))
B.add('wires', K.merge(K.tube([(-1.5, 0.37, FZ + 0.66), (-1.75, 0.6, FZ + 0.3), (-1.75, 1.0, FZ + 0.05)], 0.02, 5),
                       K.tube([(1.5, 0.37, FZ + 0.66), (1.75, 0.6, FZ + 0.3), (1.75, 1.0, FZ + 0.05)], 0.02, 5),
                       K.tube([(-1.75, 1.0, FZ + 0.05), (0.0, 1.2, FZ + 0.05), (1.75, 1.0, FZ + 0.05)], 0.02, 5)), m['copper'], 'Details')
B.add('rectifier', K.merge(K.box((0.5, 0.35, 0.4), (0.0, 1.2, FZ + 0.2), r=0.02)), m['steel_d'])
B.add('cable', K.tube([(0.2, 1.38, FZ + 0.2), (0.4, Y1 + 0.15, 0.3), (0.5, Y1 + 0.3, 0.02)], 0.018, 5), m['rubber'], 'Details')
# ступенька к грядке
B.add('step', K.box((0.8, 0.35, 0.25), (0.6, Y0 - 0.2, 0.125), r=0.01), m['block_l'])

# ---------- пустышки ----------
B.empty('use', (0.6, -1.95, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.3, 3.3))
B.empty('ready', (-0.85, -1.2, 2.0))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'ore_incubator_1.blend'))

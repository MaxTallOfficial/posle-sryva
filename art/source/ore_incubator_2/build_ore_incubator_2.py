# Рудный инкубатор ур. 2 — ore_incubator_2 (Каталог 2.6): своя выдуманная вещь, эпоха «трофейное» → «ладно».
# Купол на геодезическом дюралевом каркасе (стойки — рёбра икосферы) на низком кольце из блоков; северная половина
# купола зашита дюралевыми треугольниками, южная открыта (ванны видны с игровой камеры); внутри — 4 ванны из тёмной
# стали с голубым рассолом (акцент), на штангах нарастают друзы руды (crystal_1…4); у северной стены — стойка
# литиевых батарей в белых корпусах (рецепт: 10 лития, 20 дюраля). Число ванн = числу ячеек (4).
# Площадка 5 × 4 м → 3 × 3 клетки (4,5 × 4,5 м), как у ур. 1. Фасад — юг (−Y). Высота 3,5 м.
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлый дюраль / тёмные ванны / голубой рассол (Inc2Brine — светится).
# Подвижное: crystal_1…4 (рост в 3 ступени), brine_1…4 (рассол, пузырьки); пустышки cell_1…4, use, bubble, ready.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/ore_incubator_2/build_ore_incubator_2.py        (→ ore_incubator_2.blend)
#   python3 art/source/lib/blender_run.py art/source/ore_incubator_2/export_ore_incubator_2.py       (→ art/export/ore_incubator_2.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/ore_incubator_2.glb cells=3x3 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/ore_incubator_2.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('ore_incubator_2', cells=(3, 3))
m = K2.mats('block_l', 'dural', 'alloy', 'steel_d', 'steel_l', 'white_p', 'rubber', 'concrete', 'copper', 'iron_c', 'glass_c')
m['brine'] = K2.mat('white_p', name='Inc2Brine', emit=('#3FA8FF', 3.0))
m['led'] = K2.mat('white_p', name='Inc2Led', emit=('#FFB030', 3.0))
B.node('Details')

R = 2.05
ZR = 0.4                        # верх кольца из блоков
B.add('slab', K.disc((0, 0, 0.05), R + 0.12, 0.1, 'Z', 24), m['concrete'])
ring = []
n = 20
for i in range(2):
    for k in range(n):
        a = 2 * math.pi * (k + (0.5 if i else 0)) / n
        if -math.pi * 0.62 < a - 2 * math.pi < -math.pi * 0.38 or -math.pi * 0.62 < a < -math.pi * 0.38:
            pass
        bl = K.box((2 * math.pi * R / n - 0.02, 0.22, 0.19), (0, 0, 0))
        M = __import__('mathutils').Matrix.Translation((R * math.cos(a), R * math.sin(a), 0.1 + 0.1 + i * 0.2 - 0.0)) @ \
            __import__('mathutils').Matrix.Rotation(a + math.pi / 2, 4, 'Z')
        ring.append(K2.IT.xf(bl, M))
B.add('ring_wall', K.merge(*ring), m['block_l'])

# ---------- геодезический купол: рёбра икосферы (верхняя полусфера) ----------
ico = geo.bm_ico(1.0, 2)
HD = 3.1 - ZR                   # высота купола над кольцом
struts, panels = [], []
seen = set()


def P(v):
    return Vector((v.co.x * R, v.co.y * R, ZR + max(v.co.z, 0.0) * HD))


for e in ico.edges:
    a, b = e.verts
    if a.co.z < -0.02 or b.co.z < -0.02:
        continue
    struts.append(K.beam(tuple(P(a)), tuple(P(b)), 0.05, 0.05))
pbm = bmesh.new()
for f in ico.faces:
    c = sum((v.co for v in f.verts), Vector()) / 3
    if c.z < 0.05 or c.y < -0.1:
        continue
    vs = [pbm.verts.new(tuple(P(v) * 1.0)) for v in f.verts]
    pbm.faces.new(vs)
for f in pbm.faces:
    f.normal_update()
    cc = f.calc_center_median()
    if f.normal.dot(cc - Vector((0, 0, ZR))) < 0:
        f.normal_flip()
B.add('dome_struts', K.merge(*struts), m['steel_l'])
B.add('dome_panels', pbm, m['dural'])
B.add('dome_hubs', K.merge(*[K2.sphere(tuple(P(v)), 0.06, 1) for v in ico.verts if v.co.z > -0.02]), m['steel_d'], 'Details')
B.add('vent_cap', K.merge(K.cyl((0, 0, ZR + HD - 0.05), (0, 0, ZR + HD + 0.35), 0.16, 12), K.disc((0, 0, ZR + HD + 0.38), 0.26, 0.05, 'Z', 12)),
      m['steel_d'])

# ---------- 4 ванны с голубым рассолом ----------
FZ = 0.12
pos = [(-0.75, -0.6), (0.75, -0.6), (-0.75, 0.55), (0.75, 0.55)]
for k, (bx, by) in enumerate(pos):
    nn = k + 1
    W, D, H = 1.05, 0.7, 0.6
    B.add('bath_%d' % nn, K.merge(K.box((W, D, 0.05), (bx, by, FZ + 0.15)),
                                  K.box((W, 0.05, H), (bx, by - D / 2, FZ + 0.12 + H / 2)), K.box((W, 0.05, H), (bx, by + D / 2, FZ + 0.12 + H / 2)),
                                  K.box((0.05, D, H), (bx - W / 2, by, FZ + 0.12 + H / 2)), K.box((0.05, D, H), (bx + W / 2, by, FZ + 0.12 + H / 2)),
                                  *[K.box((0.08, 0.08, 0.15), (bx + sx * (W / 2 - 0.08), by + sy * (D / 2 - 0.08), FZ + 0.075)) for sx in (-1, 1) for sy in (-1, 1)]),
          m['alloy'])
    B.node('brine_%d' % nn, (bx, by, FZ + 0.62))
    B.add('brine_%d' % nn, K.box((W - 0.1, D - 0.1, 0.02), (bx, by, FZ + 0.62)), m['brine'], 'brine_%d' % nn)
    B.add('rods_%d' % nn, K.merge(*[K.cyl((bx + dx, by - D / 2 - 0.04, FZ + 0.78), (bx + dx, by + D / 2 + 0.04, FZ + 0.78), 0.025, 8) for dx in (-0.3, 0.3)],
                                  *[K.box((W + 0.08, 0.05, 0.05), (bx, by + s * (D / 2 + 0.02), FZ + 0.76)) for s in (-1, 1)]), m['copper'])
    B.node('crystal_%d' % nn, (bx, by, FZ + 0.8))
    B.add('crystal_%d' % nn, K.merge(*[K2.crystal_cluster((bx + dx, by, FZ + 0.8), 0.34, 4, seed=20 * nn + j) for j, dx in enumerate((-0.3, 0.3))]),
          m['iron_c'], 'crystal_%d' % nn)
    B.empty('cell_%d' % nn, (bx, by, FZ + 0.85))

# ---------- стойка литиевых батарей у северной стены ----------
SX, SY = 0.0, 1.55
B.add('battery_rack', K.merge(*[K.box((0.05, 0.4, 1.5), (SX + s * 0.55, SY, FZ + 0.75)) for s in (-1, 1)],
                              *[K.box((1.15, 0.4, 0.04), (SX, SY, FZ + z)) for z in (0.3, 0.8, 1.3)]), m['steel_d'])
bats, leds = [], []
for z in (0.32, 0.82):
    for k in range(4):
        x = SX - 0.39 + k * 0.26
        bats.append(K.box((0.2, 0.32, 0.4), (x, SY, FZ + z + 0.21), r=0.025))
        leds.append(K.box((0.1, 0.02, 0.03), (x, SY - 0.17, FZ + z + 0.32)))
B.add('batteries', K.merge(*bats), m['white_p'])
B.add('battery_leds', K.merge(*leds), m['led'], 'Details')
B.add('cables', K.merge(*[K.tube([(SX + s * 0.4, SY - 0.15, FZ + 0.4), (bx + s * 0.1, by + 0.4, FZ + 0.1), (bx, by + 0.37, FZ + 0.76)], 0.02, 5)
                          for s, (bx, by) in ((-1, pos[2]), (1, pos[3]))]), m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (0.45, -2.15, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.3, 4.0))
B.empty('ready', (-0.75, -1.45, 2.0))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'ore_incubator_2.blend'))

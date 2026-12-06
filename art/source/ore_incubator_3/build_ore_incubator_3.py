# Рудный инкубатор ур. 3 — ore_incubator_3 (Каталог 2.6): своя выдуманная вещь, эпоха «ладно» (военная техника).
# 6 автоклавов — горизонтальные цилиндры из тёмного титанового сплава с круглыми дверцами на струбцинах, в окошках
# дверец — холодный белый свет (Inc3Glow); два ряда по три: задний ряд поднят на стальную эстакаду, чтобы все
# дверцы смотрели на игровую камеру (число ячеек — 6 — видно издалека: ряд цилиндров); по бокам — шкафы с военными
# процессорами цвета оливы с рёбрами радиаторов (рецепт: 4 военных процессора, 20 титанового сплава); сверху —
# общий коллектор-труба. Внутри каждого автоклава — друза руды (crystal_k, видна при открытой дверце).
# Площадка 5 × 4 м → 3 × 3 клетки (4,5 × 4,5 м), как у ур. 1–2. Фасад — юг (−Y). Высота 3,5 м.
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: тёмный титан с отливом / олива шкафов / холодный белый свет в окошках дверец.
# Подвижное: door_1…6 (дверца на петле слева, ось Y→ шарнир по Z), crystal_1…6 (рост в 3 ступени),
# lights (индикаторы шкафов, Inc3Led — мигают); пустышки cell_1…6, use, bubble, ready.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/ore_incubator_3/build_ore_incubator_3.py        (→ ore_incubator_3.blend)
#   python3 art/source/lib/blender_run.py art/source/ore_incubator_3/export_ore_incubator_3.py       (→ art/export/ore_incubator_3.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/ore_incubator_3.glb cells=3x3 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/ore_incubator_3.glb kind=building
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
B = K.Building('ore_incubator_3', cells=(3, 3))
m = K2.mats('ti', 'alloy', 'steel_d', 'steel_l', 'olive', 'graphite', 'rubber', 'concrete', 'iron_c', 'hz_y', 'white_p')
m['glow'] = K2.mat('white_p', name='Inc3Glow', emit=('#E6F4FF', 3.0))
m['led'] = K2.mat('white_p', name='Inc3Led', emit=('#DDF2FF', 3.0))
B.node('Details')

B.add('slab', K.box((4.2, 4.1, 0.12), (0, 0, 0.06), r=0.02), m['concrete'])
B.add('slab_stripe', K2.hazard_band((-2.0, -1.98, 0.12), (2.0, -1.98, 0.12), 0.08, 0.01, 16)[0], m['hz_y'], 'Details')
R, L = 0.46, 1.5
XS = (-1.1, 0.0, 1.1)
ROWS = ((-0.75, 0.62), (0.95, 1.62))           # (центр по Y, высота оси)
# эстакада заднего ряда
B.add('gantry', K.merge(K.box((3.5, 1.7, 0.08), (0, ROWS[1][0], 1.08)),
                        *[K.box((0.12, 0.12, 1.0), (x, y, 0.58)) for x in (-1.7, -0.55, 0.55, 1.7) for y in (ROWS[1][0] - 0.75, ROWS[1][0] + 0.75)]),
      m['steel_d'])
B.add('stairs', K.merge(*[K.box((0.5, 0.25, 0.04), (1.95, -0.1 + i * 0.22, 0.2 + i * 0.2)) for i in range(5)],
                        K.beam((2.2, -0.2, 0.12), (2.2, 0.95, 1.1), 0.05, 0.08)), m['steel_d'])
k = 0
for (yc, zc) in ROWS:
    for x in XS:
        k += 1
        y0, y1 = yc - L / 2, yc + L / 2
        body = K2.lathe_at([(0.0, 0.0), (R * 0.7, 0.0), (R, 0.15), (R, L - 0.05), (R * 1.08, L - 0.05), (R * 1.08, L), (0.0, L)], (0, 0, 0), 20)
        body.transform(__import__('mathutils').Matrix.Rotation(math.radians(-90), 4, 'X'))       # ось вдоль −Y
        geo.move(body, Vector((x, y0, zc)))
        B.add('autoclave_%d' % k, body, m['ti'])
        B.add('saddles_%d' % k, K.merge(*[K.box((0.7, 0.14, zc - 0.25 - (1.12 if zc > 1 else 0.12)), (x, yy, (zc - 0.25 + (1.12 if zc > 1 else 0.12)) / 2))
                                          for yy in (y0 + 0.35, y1 - 0.3)]), m['steel_d'])
        bands = []
        for yy in (y0 + 0.55, y1 - 0.45):
            t = K2.band_arc(R + 0.02, 0.07, 0.035, 0.0, 360.0, 64)
            t.transform(__import__('mathutils').Matrix.Rotation(math.radians(90), 4, 'X'))
            geo.move(t, Vector((x, yy, zc)))
            bands.append(t)
        B.add('bands_%d' % k, K.merge(*bands), m['alloy'])
        # дверца со струбцинами и окошком (door_k — петля слева, ось Z)
        nd = 'door_%d' % k
        B.node(nd, (x - R, y0 - 0.08, zc))
        door = K.disc((x, y0 - 0.06, zc), R - 0.04, 0.1, 'Y', 20)
        B.add(nd, door, m['alloy'], nd)
        B.add(nd + '_clamps', K.merge(*[K.box((0.1, 0.12, 0.08), (x + (R - 0.02) * math.cos(a), y0 - 0.08, zc + (R - 0.02) * math.sin(a)),
                                              rot=(0, -math.degrees(a), 0)) for a in [j * math.pi / 3 for j in range(6)]],
                                      K.box((0.08, 0.1, 0.16), (x - R + 0.02, y0 - 0.08, zc))), m['steel_d'], nd)
        B.add(nd + '_window', K.disc((x, y0 - 0.115, zc), 0.16, 0.02, 'Y', 14), m['glow'], nd)
        B.node('crystal_%d' % k, (x, yc, zc - R * 0.6))
        B.add('crystal_%d' % k, K2.crystal_cluster((x, yc - 0.2, zc - R * 0.65), 0.42, 5, seed=30 + k, spread=0.18), m['iron_c'], 'crystal_%d' % k)
        B.empty('cell_%d' % k, (x, y0 - 0.15, zc))
# общий коллектор над задним рядом и патрубки
B.add('manifold', K.merge(K.cyl((-1.75, 1.5, 2.55), (1.75, 1.5, 2.55), 0.11, 12),
                          *[K.cyl((x, 1.5, 2.55), (x, 1.2, ROWS[1][1] + R - 0.02), 0.06, 8) for x in XS],
                          K.cyl((1.75, 1.5, 2.55), (1.75, 1.5, 3.3), 0.11, 12), K.cyl((1.75, 1.5, 3.3), (1.75, 1.5, 3.4), 0.16, 12)), m['steel_l'])
B.add('front_pipes', K.merge(*[K.tube([(x, -0.75 + L / 2 - 0.2, 0.62 + R - 0.02), (x, 0.0, 1.3), (x, 0.3, 1.13)], 0.05, 8) for x in XS]), m['steel_l'])

# ---------- шкафы военных процессоров (олива, радиаторы) ----------
for s, nm in ((-1, 'cab_w'), (1, 'cab_e')):
    cx = s * 1.92
    B.add(nm, K.box((0.42, 0.9, 1.9), (cx, -0.95, 1.07), r=0.03), m['olive'])
    B.add(nm + '_fins', K.merge(*[K.box((0.04, 0.8, 0.03), (cx + s * 0.23, -0.95, 0.45 + j * 0.09)) for j in range(9)]), m['graphite'])
    B.add(nm + '_lights', K.merge(*[K.box((0.06, 0.02, 0.03), (cx - s * 0.05, -1.41, 1.6 + j * 0.08)) for j in range(4)]), m['led'], 'Details')
    B.add(nm + '_stencil', K.box((0.26, 0.012, 0.16), (cx, -1.405, 1.2)), m['white_p'], 'Details')
B.add('cables', K.merge(K.tube([(-1.92, -0.5, 1.9), (-1.6, -0.2, 2.2), (-1.4, 1.0, 2.3)], 0.03, 6),
                        K.tube([(1.92, -0.5, 1.9), (1.6, -0.2, 2.2), (1.4, 1.0, 2.3)], 0.03, 6)), m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (0.55, -2.15, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.5, 3.6))
B.empty('ready', (-0.55, -1.75, 2.3))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'ore_incubator_3.blend'))

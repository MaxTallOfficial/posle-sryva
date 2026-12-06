# Стройка — construction (Каталог 2.1; ТЗ 4.3, 7.3): набор модулей в одну клетку 1,5 × 1,5 м, из них собирается
# стройка под любую площадку (игра ставит модуль в каждую клетку постройки и поворачивает на 90°).
# Один .glb, три корня (у каждого центр клетки на земле, точки bubble и fx_dust):
#   construction_scaffold — леса: четыре жерди по углам, два настила из досок, раскосы; 2,4 м;
#   construction_tarp     — те же леса, с фасада (−Y) свисает выгоревший брезентовый тент, подвязанный верёвками;
#   construction_pile     — куча материалов: доски на подкладках, камни, ведро с раствором, моток верёвки; 0,6 м.
# Тона: светлые свежие доски / тёмные жерди и тень тента / жёлтая лента-ограждение на лесах (акцент стройки).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/construction/build_construction.py   (→ construction.blend)
#   Blender -b art/source/construction/construction.blend --python art/source/construction/export_construction.py
#   python3 art/source/lib/building_shots.py: … -- art/export/construction.glb cells=1x1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/construction.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
m = K.mats('plank', 'plank_v', 'dark', 'tarp', 'yellow', 'stone', 'steel', 'block', 'rubber', 'cloth', 'lime')
H = 0.74            # половина клетки минус зазор


def scaffold(B, tarp=False, seed=0):
    rnd = random.Random(seed)
    poles = []
    for x in (-0.62, 0.62):
        for y in (-0.62, 0.62):
            poles.append(K.cyl((x + rnd.uniform(-0.02, 0.02), y, 0), (x, y + rnd.uniform(-0.02, 0.02), 2.4), 0.045, 7))
    B.add('poles', K.merge(*poles), m['dark'])
    ledg = []
    for z in (1.1, 2.15):
        for y in (-0.62, 0.62):
            ledg.append(K.cyl((-0.72, y, z), (0.72, y, z), 0.035, 6))
        for x in (-0.62, 0.62):
            ledg.append(K.cyl((x, -0.72, z - 0.06), (x, 0.72, z - 0.06), 0.035, 6))
    # раскосы на боках и сзади
    ledg.append(K.cyl((-0.62, 0.66, 0.1), (0.62, 0.66, 1.08), 0.03, 6))
    ledg.append(K.cyl((0.66, -0.62, 1.12), (0.66, 0.62, 2.1), 0.03, 6))
    ledg.append(K.cyl((-0.66, 0.62, 1.12), (-0.66, -0.62, 2.1), 0.03, 6))
    B.add('ledgers', K.merge(*ledg), m['dark'])
    deck = []
    for z in (1.16, 2.21):
        for i in range(4):
            deck.append(K.box((1.36 + rnd.uniform(-0.05, 0.1), 0.26, 0.035),
                              (rnd.uniform(-0.04, 0.04), -0.45 + i * 0.3, z + 0.02), rot=(0, 0, rnd.uniform(-2, 2))))
    B.add('decks', K.merge(*deck), m['plank'])
    # жёлтая лента-ограждение на верхнем ярусе спереди
    B.add('tape', K.merge(K.box((1.3, 0.01, 0.07), (0, -0.66, 1.65)), K.box((1.3, 0.01, 0.07), (0, -0.66, 2.7 - 0.25))),
          m['yellow'])
    if tarp:
        # тент: полотно с провисом, верх на верхнем настиле, низ подвязан на высоте 0,4 м
        bm = bmesh.new()
        geo.layers(bm)
        nx, nz = 6, 5
        grid = []
        for j in range(nz + 1):
            row = []
            t = j / nz
            z = 2.25 - t * 1.85
            for i in range(nx + 1):
                u = i / nx
                x = -0.7 + 1.4 * u
                sag = 0.07 * math.sin(math.pi * u) * math.sin(math.pi * t) + rnd.uniform(-0.01, 0.01)
                row.append(bm.verts.new((x, -0.7 - sag - 0.08 * t, z + 0.04 * math.sin(math.pi * u) * t)))
            grid.append(row)
        for j in range(nz):
            for i in range(nx):
                bm.faces.new((grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]))
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.012)
        B.add('tarp', bm, m['tarp'], smooth=True)
        B.add('ropes', K.merge(K.tube([(-0.7, -0.78, 0.4), (-0.64, -0.7, 0.2), (-0.62, -0.64, 0.05)], 0.008, 4),
                               K.tube([(0.7, -0.78, 0.4), (0.66, -0.7, 0.2), (0.62, -0.64, 0.05)], 0.008, 4)),
              m['cloth'])
    B.empty('bubble', (0, 0, 3.0))
    B.empty('fx_dust', (0, -0.4, 0.3))


def pile(B, seed=3):
    rnd = random.Random(seed)
    B.add('bearers', K.merge(K.beam((-0.55, -0.45, 0.04), (-0.55, 0.45, 0.04), 0.07),
                             K.beam((0.25, -0.45, 0.04), (0.25, 0.45, 0.04), 0.07)), m['dark'])
    B.add('boards', K.board_stack(3, 4, 1.3, 0.16, 0.04, (-0.15, 0.05, 0.075), along='X', seed=seed), m['plank'])
    stones = []
    for i in range(6):
        r = rnd.uniform(0.09, 0.14)
        bm = geo.bm_ico(r, 1, squash=0.7)
        geo.move(bm, Vector((0.25 + rnd.uniform(-0.2, 0.25), -0.5 + rnd.uniform(-0.08, 0.12), r * 0.5)))
        stones.append(bm)
    stones.append(K.box((0.38, 0.19, 0.19), (0.45, 0.48, 0.1), r=0.01, rot=(0, 0, 8)))
    stones.append(K.box((0.38, 0.19, 0.19), (0.45, 0.48, 0.29), r=0.01, rot=(0, 0, -6)))
    B.add('stones', K.merge(*stones[:6]), m['stone'])
    B.add('blocks', K.merge(*stones[6:]), m['block'])
    bucket = geo.bm_lathe([(0.0, 0.0), (0.12, 0.0), (0.15, 0.28), (0.13, 0.28), (0.11, 0.05), (0.0, 0.05)], seg=12)
    geo.move(bucket, Vector((-0.45, -0.52, 0.0)))
    B.add('bucket', bucket, m['steel'], smooth=True)
    B.add('mortar', K.disc((-0.45, -0.52, 0.24), 0.135, 0.02, 'Z', 12), m['lime'])
    B.empty('bubble', (0, 0, 1.4))
    B.empty('fx_dust', (0, -0.3, 0.2))


names = ['construction_scaffold', 'construction_tarp', 'construction_pile']
for k, nm in enumerate(names):
    B = K.Building(nm, cells=(1, 1))
    if nm == 'construction_pile':
        pile(B)
    else:
        scaffold(B, tarp=(nm == 'construction_tarp'), seed=k)
    print('TRIS', nm, B.tris())
B.save(os.path.join(HERE, 'construction.blend'), items=names)

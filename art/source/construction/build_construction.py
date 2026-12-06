# Стройка — construction (Каталог 2.1; ТЗ 4.3, 7.3): набор модулей в одну клетку 1,5 × 1,5 м, из них собирается
# стройка под любую площадку (игра ставит модуль в каждую клетку постройки и поворачивает на 90°).
# Один .glb, три корня (у каждого центр клетки на земле, точки bubble и fx_dust):
#   construction_scaffold — леса: четыре жерди по углам, два настила из досок, раскосы; 2,4 м;
#   construction_tarp     — те же леса, с фасада (−Y) свисает выгоревший брезентовый тент, подвязанный верёвками;
#   construction_pile     — куча материалов: доски на подкладках, камни, ведро с раствором, моток верёвки; 0,6 м.
# Тона: светлые свежие доски / тёмные жерди и тень тента / жёлтая лента-ограждение на лесах (акцент стройки).
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq), фаски в 2 сегмента, рисунок фактур ярче; хомуты на стыках
# жердей, бортовые доски, приставная лестница на лесах, у тента — люверсы и верёвки к колышкам; в куче — песок с
# воткнутой лопатой, ведро с дужкой, моток верёвки, шлакоблоки, камни. Модуль ставится в каждую клетку, поэтому
# бюджет модуля меньше, чем у постройки: 2–4 тыс.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/construction/build_construction.py                                         (→ .blend)
#   $T/brun.sh -f art/source/construction/construction.blend art/source/construction/export_construction.py
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/construction.glb cells=1x1 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/construction.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.hq()
K.PAL['block'] = ('concrete_cinder', '#ABA79C', 0.3, 0.8, dict(under='#8A867C', fade='#BAB6AC'), {})
K.PAL['tarp'] = ('linen_weave', '#C7BFA8', 0.15, 1.4, dict(under='#A89F86', fade='#D6D0BE'), dict(bump=0.3, contrast=1.1))
K.PAL['sand'] = ('stone_flint', '#C8B48A', 0.3, 0.4, dict(under='#AE9A70', fade='#D6C49C'), {})
K.PAL['rope'] = ('flax_fibers', '#BFA676', 0.4, 0.2, dict(under='#9A8458', fade='#CCB688'), {})
m = K.mats('plank', 'plank_v', 'dark', 'tarp', 'yellow', 'stone', 'steel', 'block', 'rubber', 'cloth', 'lime',
           'sand', 'rope', 'old', 'endgrain')
H = 0.74            # половина клетки минус зазор


def scaffold(B, tarp=False, seed=0):
    rnd = random.Random(seed)
    poles = []
    for x in (-0.62, 0.62):
        for y in (-0.62, 0.62):
            poles.append(K.cyl((x + rnd.uniform(-0.02, 0.02), y, 0), (x, y + rnd.uniform(-0.02, 0.02), 2.4), 0.045))
    B.add('poles', K.merge(*poles), m['dark'], smooth=True)
    # хомуты-стяжки на стыках (жердь к ригелю) и подкладные доски под жерди
    cl = [K.box((0.13, 0.13, 0.06), (x, y, z), r=0.012) for x in (-0.62, 0.62) for y in (-0.62, 0.62)
          for z in (1.08, 2.13)]
    B.add('clamps', K.merge(*cl), m['steel'])
    B.add('sole_boards', K.merge(*[K.box((0.24, 1.4, 0.035), (x, 0, 0.0175), r=0.006) for x in (-0.62, 0.62)]),
          m['old'])
    ledg = []
    for z in (1.1, 2.15):
        for y in (-0.62, 0.62):
            ledg.append(K.cyl((-0.72, y, z), (0.72, y, z), 0.035, cap=False))
        for x in (-0.62, 0.62):
            ledg.append(K.cyl((x, -0.72, z - 0.06), (x, 0.72, z - 0.06), 0.035, cap=False))
    # раскосы на боках и сзади
    ledg.append(K.cyl((-0.62, 0.66, 0.1), (0.62, 0.66, 1.08), 0.03, cap=False))
    ledg.append(K.cyl((0.66, -0.62, 1.12), (0.66, 0.62, 2.1), 0.03, cap=False))
    ledg.append(K.cyl((-0.66, 0.62, 1.12), (-0.66, -0.62, 2.1), 0.03, cap=False))
    B.add('ledgers', K.merge(*ledg), m['dark'], smooth=True)
    deck = []
    for z in (1.16, 2.21):
        for i in range(4):
            deck.append(K.box((1.36 + rnd.uniform(-0.05, 0.1), 0.26, 0.035),
                              (rnd.uniform(-0.04, 0.04), -0.45 + i * 0.3, z + 0.02), r=0.006,
                              rot=(0, 0, rnd.uniform(-2, 2))))
        deck.append(K.box((1.4, 0.03, 0.15), (0, 0.66, z + 0.11), r=0.006))                 # бортовая доска сзади
    B.add('decks', K.merge(*deck), m['plank'])
    if not tarp:
        # приставная лестница справа на нижний ярус
        lx = 0.78
        ld = [K.beam((lx, y0, 0), (lx, y0 + 0.12, 1.75), 0.05, 0.035, r=0.005) for y0 in (-0.45, -0.05)]
        ld += [K.box((0.035, 0.42, 0.03), (lx, -0.25 + 0.12 * z / 1.75, z), r=0.006)
               for z in (0.3, 0.6, 0.9, 1.2, 1.5)]
        B.add('ladder', K.merge(*ld), m['plank_v'])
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
        B.add('ropes', K.merge(K.tube([(-0.7, -0.78, 0.4), (-0.72, -0.85, 0.2), (-0.74, -0.9, 0.04)], 0.008),
                               K.tube([(0.7, -0.78, 0.4), (0.72, -0.85, 0.2), (0.74, -0.9, 0.04)], 0.008)),
              m['rope'], smooth=True)
        B.add('pegs', K.merge(*[K.box((0.03, 0.03, 0.12), (sx * 0.74, -0.9, 0.04), rot=(-20, 0, 0)) for sx in (-1, 1)]),
              m['endgrain'])
        B.add('grommets', K.merge(*[K.disc((x, -0.79 - 0.08 * (1 - 0.4 / 1.85), 0.4 + 0.02), 0.025, 0.012, 'Y')
                                    for x in (-0.68, 0.68)]), m['steel'], smooth=True)
    B.empty('bubble', (0, 0, 3.0))
    B.empty('fx_dust', (0, -0.4, 0.3))


def pile(B, seed=3):
    rnd = random.Random(seed)
    B.add('bearers', K.merge(K.beam((-0.55, -0.45, 0.04), (-0.55, 0.45, 0.04), 0.07, r=0.006),
                             K.beam((0.25, -0.45, 0.04), (0.25, 0.45, 0.04), 0.07, r=0.006)), m['dark'])
    B.add('boards', K.board_stack(3, 4, 1.3, 0.16, 0.04, (-0.15, 0.05, 0.075), along='X', seed=seed), m['plank'])
    stones = []
    for i in range(6):
        r = rnd.uniform(0.09, 0.14)
        bm = geo.bm_ico(r, 2, squash=0.7)
        geo.move(bm, Vector((0.25 + rnd.uniform(-0.2, 0.25), -0.5 + rnd.uniform(-0.08, 0.12), r * 0.5)))
        stones.append(bm)
    stones.append(K.box((0.38, 0.19, 0.19), (0.45, 0.48, 0.1), r=0.01, rot=(0, 0, 8)))
    stones.append(K.box((0.38, 0.19, 0.19), (0.45, 0.48, 0.29), r=0.01, rot=(0, 0, -6)))
    B.add('stones', K.merge(*stones[:6]), m['stone'])
    B.add('blocks', K.merge(*stones[6:]), m['block'])
    bucket = geo.bm_lathe([(0.0, 0.0), (0.12, 0.0), (0.15, 0.28), (0.16, 0.29), (0.14, 0.29), (0.0, 0.24)], seg=64,
                          mats=[0, 0, 0, 0, 1])
    geo.move(bucket, Vector((-0.45, -0.52, 0.0)))
    B.add('bucket', bucket, [m['steel'], m['lime']], smooth=True)
    hd = K.HQ['raw_torus'](0.155, 0.006, seg=32, rseg=6, arc=180)
    IT.xf(hd, Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Rotation(math.radians(-30), 4, 'Y'))
    geo.move(hd, Vector((-0.45, -0.52, 0.28)))
    B.add('bucket_handle', hd, m['steel'], smooth=True)
    # куча песка с воткнутой лопатой (сзади слева)
    sand = geo.bm_lathe([(0.0, 0.3), (0.12, 0.27), (0.3, 0.14), (0.42, 0.03), (0.46, 0.0), (0.0, 0.0)], seg=64)
    for v in sand.verts:
        v.co.x *= 1.0 + 0.12 * math.sin(3 * math.atan2(v.co.y, v.co.x))
    geo.move(sand, Vector((-0.38, 0.42, 0.0)))
    B.add('sand', sand, m['sand'], smooth=True)
    B.add('shovel_blade', K.box((0.22, 0.025, 0.26), (-0.35, 0.35, 0.3), r=0.01, rot=(-12, 0, 8)), m['steel'])
    B.add('shovel_handle', K.merge(K.cyl((-0.34, 0.33, 0.42), (-0.3, 0.2, 1.15), 0.018),
                                   K.box((0.14, 0.03, 0.03), (-0.3, 0.2, 1.16), r=0.008)), m['plank_v'], smooth=True)
    # моток верёвки на досках
    rope = K.HQ['raw_torus'](0.12, 0.03, seg=64, rseg=12)
    geo.move(rope, Vector((0.05, 0.05, 0.075 + 3 * 0.04 + 0.03)))
    B.add('rope_coil', rope, m['rope'], smooth=True)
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

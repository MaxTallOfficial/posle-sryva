# Копёр шахты ур. 2 — mine_headframe_2 (Каталог 2.6; уровень шахтёра 2): стальной решётчатый копёр — башня на
# четырёх ногах с крестовыми связями (7 м), на верху — площадка со шкивом; наклонный подкос к будке электролебёдки
# (тёмная будка из профлиста, внутри барабан — виден в проёме), на канате — жёлтая бадья. Устье — бетонный оголовок
# над землёй (тёмная вставка внутри; ям ниже нуля не делаем).
# Площадка 4 × 4 м → 3 × 3 клетки (4,5 × 4,5 м), как у ур. 1. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлая сталь / тёмная будка / жёлтая бадья.
# Подвижное: sheave (ось X), winch (барабан в будке, ось X), bucket (ход по Z); пустышки use, bubble, ready, out_pile.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/mine_headframe_2/build_mine_headframe_2.py        (→ mine_headframe_2.blend)
#   python3 art/source/lib/blender_run.py art/source/mine_headframe_2/export_mine_headframe_2.py       (→ art/export/mine_headframe_2.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/mine_headframe_2.glb cells=3x3 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/mine_headframe_2.glb kind=building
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
B = K.Building('mine_headframe_2', cells=(3, 3))
m = K2.mats('steel_l', 'steel_d', 'graphite', 'concrete', 'soot', 'yellow', 'rubber', 'stone', 'iron_c', 'corr', 'enamel', 'hz_y', 'hz_k')
rnd = random.Random(92)
B.node('Details')

SX, SY = -0.45, 0.35
S = 0.7
B.add('collar', K.merge(K.box((2 * S + 0.4, 0.2, 0.6), (SX, SY - S - 0.1, 0.3)), K.box((2 * S + 0.4, 0.2, 0.6), (SX, SY + S + 0.1, 0.3)),
                        K.box((0.2, 2 * S, 0.6), (SX - S - 0.1, SY, 0.3)), K.box((0.2, 2 * S, 0.6), (SX + S + 0.1, SY, 0.3))), m['concrete'])
B.add('shaft_dark', K.box((2 * S, 2 * S, 0.02), (SX, SY, 0.5)), m['soot'])
B.add('collar_stripes', K2.hazard_band((SX - S - 0.2, SY - S - 0.205, 0.5), (SX + S + 0.2, SY - S - 0.205, 0.5), 0.12, 0.01, 8, up=(0, 1, 0))[0],
      m['hz_y'], 'Details')

# ---------- решётчатая башня ----------
TOPZ = 6.3
b0, b1 = 1.0, 0.45                         # полуширина низа и верха
lat = []
cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]


def corner(i, z):
    t = z / TOPZ
    h = b0 + (b1 - b0) * t
    return (SX + cs[i][0] * h, SY + cs[i][1] * h, z)


for i in range(4):
    lat.append(K.beam(corner(i, 0.0), corner(i, TOPZ), 0.12, 0.12))
LV = [0.0, 1.6, 3.2, 4.8, TOPZ]
for a, b in zip(LV[:-1], LV[1:]):
    for i in range(4):
        j = (i + 1) % 4
        lat.append(K.beam(corner(i, b), corner(j, b), 0.07, 0.07))
        lat.append(K.beam(corner(i, a), corner(j, b), 0.05, 0.05))
        lat.append(K.beam(corner(j, a), corner(i, b), 0.05, 0.05))
B.add('lattice', K.merge(*lat), m['steel_l'])
B.add('feet', K.merge(*[K.box((0.35, 0.35, 0.15), corner(i, 0.075)) for i in range(4)]), m['concrete'])
B.add('top_deck', K.merge(K.box((1.3, 1.3, 0.06), (SX, SY, TOPZ + 0.03)),
                          *[K.box((1.3, 0.04, 0.04), (SX, SY + s * 0.63, TOPZ + 0.55)) for s in (-1, 1)],
                          *[K.box((0.04, 0.04, 0.55), (SX + dx * 0.63, SY + dy * 0.63, TOPZ + 0.3)) for dx in (-1, 1) for dy in (-1, 1)]), m['steel_d'])
B.add('ladder', K.merge(*[K.box((0.04, 0.04, TOPZ), (SX + b0 * 0.5 + dx, SY - 0.95 + 0.0, TOPZ / 2)) for dx in (-0.2, 0.2)],
                        *[K.box((0.4, 0.03, 0.03), (SX + b0 * 0.5, SY - 0.95, 0.3 + i * 0.35)) for i in range(17)]), m['steel_d'], 'Details')
B.node('sheave', (SX, SY, TOPZ + 0.5))
B.add('sheave', KP.spoked_wheel((SX, SY, TOPZ + 0.5), 0.45, 0.05, 8, axis='X'), m['yellow'], 'sheave')
B.add('sheave_mount', K.merge(*[K.box((0.08, 0.3, 0.55), (SX + s * 0.12, SY, TOPZ + 0.3)) for s in (-1, 1)]), m['steel_d'])

# ---------- будка электролебёдки справа, подкос ----------
HX, HY = 1.25, -0.95
HW, HD, HH = 1.3, 1.2, 1.9
B.add('hoist_house', K.merge(K.box((HW, HD, 0.1), (HX, HY, 0.05)),
                             K.box((HW, 0.05, HH), (HX, HY + HD / 2, HH / 2)), K.box((0.05, HD, HH), (HX + HW / 2, HY, HH / 2)),
                             K.box((0.05, HD, HH), (HX - HW / 2, HY, HH / 2)),
                             K.box((0.35, 0.05, HH), (HX - HW / 2 + 0.175, HY - HD / 2, HH / 2)), K.box((0.35, 0.05, HH), (HX + HW / 2 - 0.175, HY - HD / 2, HH / 2)),
                             K.box((HW - 0.7, 0.05, 0.5), (HX, HY - HD / 2, HH - 0.25))), m['graphite'])
B.add('house_roof', K2.corr_roof(HX - HW / 2 - 0.1, HX + HW / 2 + 0.1, HY - HD / 2 - 0.15, HY + HD / 2 + 0.1, HH + 0.15, HH), K.mat('sheet'))
B.node('winch', (HX, HY + 0.05, 0.75))
B.add('winch_drum', K.merge(K.cyl((HX - 0.35, HY + 0.05, 0.75), (HX + 0.35, HY + 0.05, 0.75), 0.28, 16)), m['steel_d'], 'winch')
B.add('winch_rope', K.cyl((HX - 0.3, HY + 0.05, 0.75), (HX + 0.3, HY + 0.05, 0.75), 0.3, 16), m['rubber'], 'winch')
B.add('winch_frame', K.merge(*[K.box((0.08, 0.5, 0.75), (HX + s * 0.42, HY + 0.05, 0.42)) for s in (-1, 1)],
                             K.cyl((HX + 0.46, HY + 0.05, 0.75), (HX + 0.62, HY + 0.05, 0.75), 0.12, 12)), m['enamel'])
B.add('rope_up', K.cyl((HX - 0.1, HY + 0.1, 1.0), (SX, SY - 0.45, TOPZ + 0.5), 0.022, 5), m['rubber'])
B.add('strut', K.beam((HX - 0.2, HY + 0.6, 0.1), corner(1, 4.0), 0.1, 0.1), m['steel_l'])

# ---------- бадья ----------
BZ = 2.4
B.node('bucket', (SX, SY + 0.45, BZ + 0.7))
B.add('bucket_rope', K.cyl((SX, SY + 0.45, TOPZ + 0.5), (SX, SY + 0.45, BZ + 0.72), 0.022, 5), m['rubber'], 'bucket')
bk = K2.lathe_at([(0.0, 0.0), (0.3, 0.0), (0.36, 0.56), (0.33, 0.56), (0.27, 0.05), (0.0, 0.05)], (SX, SY + 0.45, BZ), 16)
B.add('bucket', K.merge(bk, *[K.cyl((SX + s * 0.35, SY + 0.45, BZ + 0.5), (SX, SY + 0.45, BZ + 0.72), 0.016, 4) for s in (-1, 1)]), m['yellow'], 'bucket')
B.add('bucket_ore', K2.crystal_cluster((SX, SY + 0.45, BZ + 0.48), 0.16, 3, seed=6, spread=0.12), m['iron_c'], 'bucket')

# ---------- кучка руды ----------
pile = []
for k in range(9):
    r = rnd.uniform(0.09, 0.15)
    b_ = geo.bm_ico(r, 1, squash=0.75)
    a = rnd.uniform(0, 6.28)
    rr = rnd.uniform(0, 0.3)
    geo.move(b_, Vector((-1.5 + rr * math.cos(a), -1.5 + rr * math.sin(a) * 0.8, r * 0.6 + (0.1 if rr < 0.12 else 0))))
    pile.append(b_)
B.add('ore_pile', K.merge(*pile), m['stone'])
B.add('cable', K.tube([(HX + HW / 2, HY + 0.3, 1.2), (HX + HW / 2 + 0.2, HY + 0.4, 0.4), (HX + HW / 2 + 0.25, HY + 0.6, 0.02)], 0.02, 5), m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (0.35, -1.9, 0), K.FACE_N)
B.empty('bubble', (SX, SY, TOPZ + 1.4))
B.empty('ready', (-1.5, -1.5, 1.3))
B.empty('out_pile', (-1.5, -1.5, 0.0))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'mine_headframe_2.blend'))

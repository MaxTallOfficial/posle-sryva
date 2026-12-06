# Копёр шахты ур. 1 — mine_headframe_1 (Каталог 2.6; уровень шахтёра 1): деревянный А-образный копёр из брёвен
# над устьем шахты, на вершине — шкив (5 м), сбоку — ручная лебёдка-ворот с рукоятью, на канате — жёлтая бадья.
# Устье — сруб из брёвен над землёй (ям ниже нуля не делаем: тёмная вставка внутри сруба на уровне земли).
# Площадка 4 × 4 м → 3 × 3 клетки (4,5 × 4,5 м) — та же у ур. 2–3. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлые брёвна / тёмный ствол шахты / жёлтая бадья.
# Подвижное: sheave (шкив, ось X), winch (барабан ворота с рукоятью, ось X), bucket (бадья с канатом — ход по Z);
# пустышки use, bubble, ready, out_pile (кучка руды у сруба).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/mine_headframe_1/build_mine_headframe_1.py        (→ mine_headframe_1.blend)
#   python3 art/source/lib/blender_run.py art/source/mine_headframe_1/export_mine_headframe_1.py       (→ art/export/mine_headframe_1.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/mine_headframe_1.glb cells=3x3 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/mine_headframe_1.glb kind=building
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
B = K.Building('mine_headframe_1', cells=(3, 3))
m = K2.mats('bark', 'endgrain', 'plank_v', 'plank', 'dark', 'soot', 'yellow', 'steel_d', 'steel_l', 'rubber', 'stone', 'iron_c', 'earth')
logm = [m['plank_v'], m['endgrain']]
rnd = random.Random(91)
B.node('Details')

SX, SY = -0.2, 0.2              # ось ствола
S = 0.75                        # полуширина устья
# ---------- сруб устья ----------
crib = []
for i in range(4):
    z = 0.13 + i * 0.22
    if i % 2 == 0:
        crib += [K.log((SX - S - 0.25, SY + s * S, z), (SX + S + 0.25, SY + s * S, z), 0.13, seed=i * 4 + (s > 0)) for s in (-1, 1)]
    else:
        crib += [K.log((SX + s * S, SY - S - 0.25, z), (SX + s * S, SY + S + 0.25, z), 0.13, seed=i * 4 + 2 + (s > 0)) for s in (-1, 1)]
B.add('crib', K.merge(*crib), logm)
B.add('shaft_dark', K.box((2 * S - 0.1, 2 * S - 0.1, 0.02), (SX, SY, 0.85)), m['soot'])
B.add('collar_boards', K.merge(*[K.box((0.22, 2 * S + 0.3, 0.05), (SX + s * (S + 0.05), SY, 0.98)) for s in (-1, 1)]), m['plank'])

# ---------- А-рама: две пары ног-брёвен вдоль X, перекладина со шкивом ----------
TOPZ = 4.6
legs = []
for s in (-1, 1):
    legs.append(K.log((SX + s * 1.55, SY - 0.75, 0.0), (SX + s * 0.12, SY, TOPZ), 0.12, seed=20 + s))
    legs.append(K.log((SX + s * 1.55, SY + 0.75, 0.0), (SX + s * 0.12, SY, TOPZ), 0.12, seed=30 + s))
legs.append(K.log((SX - 0.95, SY - 0.45, 1.8), (SX + 0.95, SY - 0.45, 1.8), 0.08, seed=40))
legs.append(K.log((SX - 0.95, SY + 0.45, 1.8), (SX + 0.95, SY + 0.45, 1.8), 0.08, seed=41))
B.add('a_frame', K.merge(*legs), logm)
B.add('lashings', K.merge(*[K.cyl((SX + s * 0.18, SY, TOPZ - 0.15), (SX + s * 0.18, SY, TOPZ + 0.05), 0.15, 8) for s in (-1, 1)]), m['rubber'], 'Details')
B.add('axle_block', K.merge(K.box((0.5, 0.2, 0.18), (SX, SY, TOPZ + 0.12)), *[K.box((0.06, 0.06, 0.4), (SX + s * 0.18, SY, TOPZ + 0.3)) for s in (-1, 1)]),
      m['dark'])
B.node('sheave', (SX, SY, TOPZ + 0.4))
B.add('sheave', KP.spoked_wheel((SX, SY, TOPZ + 0.4), 0.32, 0.05, 6, axis='X'), m['steel_d'], 'sheave')

# ---------- ворот справа ----------
WX, WY, WZ = SX + 1.15, SY - 1.3, 0.85
B.add('winch_posts', K.merge(*[K.log((WX + dx, WY, 0.0), (WX + dx, WY, WZ + 0.15), 0.08, seed=50 + int(dx * 10)) for dx in (-0.55, 0.55)]), logm)
B.node('winch', (WX, WY, WZ))
B.add('winch_drum', K.merge(K.log((WX - 0.5, WY, WZ), (WX + 0.5, WY, WZ), 0.13, seed=60),
                            K.cyl((WX - 0.32, WY, WZ), (WX + 0.32, WY, WZ), 0.15, 10)), logm, 'winch')
B.add('winch_rope', K.cyl((WX - 0.3, WY, WZ), (WX + 0.3, WY, WZ), 0.16, 12), m['rubber'], 'winch')
B.add('winch_crank', K.merge(K.cyl((WX + 0.55, WY, WZ), (WX + 0.68, WY, WZ), 0.03, 6), K.box((0.04, 0.04, 0.4), (WX + 0.68, WY, WZ - 0.18)),
                             K.cyl((WX + 0.68, WY, WZ - 0.38), (WX + 0.85, WY, WZ - 0.38), 0.03, 6)), m['iron_c'], 'winch')
# канат: от барабана к шкиву
B.add('rope_up', K.cyl((WX - 0.1, WY + 0.1, WZ + 0.12), (SX + 0.0, SY - 0.32, TOPZ + 0.4), 0.02, 5), m['rubber'])

# ---------- бадья на канате (bucket) ----------
BZ = 1.7
B.node('bucket', (SX, SY + 0.32, BZ + 0.6))
B.add('bucket_rope', K.cyl((SX, SY + 0.32, TOPZ + 0.4), (SX, SY + 0.32, BZ + 0.62), 0.02, 5), m['rubber'], 'bucket')
bk = K2.lathe_at([(0.0, 0.0), (0.26, 0.0), (0.32, 0.5), (0.29, 0.5), (0.23, 0.05), (0.0, 0.05)], (SX, SY + 0.32, BZ), 14)
B.add('bucket', K.merge(bk, *[K.cyl((SX + s * 0.31, SY + 0.32, BZ + 0.45), (SX, SY + 0.32, BZ + 0.62), 0.015, 4) for s in (-1, 1)]),
      m['yellow'], 'bucket')
B.add('bucket_ore', K2.crystal_cluster((SX, SY + 0.32, BZ + 0.42), 0.14, 3, seed=5, spread=0.1), m['iron_c'], 'bucket')

# ---------- кучка руды у сруба, тачка-лоток ----------
pile = []
for k in range(8):
    r = rnd.uniform(0.09, 0.15)
    b_ = geo.bm_ico(r, 1, squash=0.75)
    a = rnd.uniform(0, 6.28)
    rr = rnd.uniform(0, 0.28)
    geo.move(b_, Vector((SX - 1.3 + rr * math.cos(a), SY - 1.35 + rr * math.sin(a) * 0.8, r * 0.6 + (0.1 if rr < 0.12 else 0))))
    pile.append(b_)
B.add('ore_pile', K.merge(*pile), m['stone'])
B.add('lamp_post', K.merge(K.log((SX + 1.2, SY + 1.4, 0), (SX + 1.2, SY + 1.4, 2.0), 0.06, seed=70)), logm)
B.add('lantern', K.merge(K.box((0.16, 0.16, 0.22), (SX + 1.2, SY + 1.25, 1.85), r=0.02)), m['steel_d'], 'Details')

# ---------- пустышки ----------
B.empty('use', (SX + 1.55, SY - 2.0, 0), K.FACE_N)
B.empty('bubble', (SX, SY, TOPZ + 1.2))
B.empty('ready', (SX - 1.3, SY - 1.35, 1.3))
B.empty('out_pile', (SX - 1.3, SY - 1.35, 0.0))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'mine_headframe_1.blend'))

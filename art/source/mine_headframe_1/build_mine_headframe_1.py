# Копёр шахты ур. 1 — mine_headframe_1 (Каталог 2.6; уровень шахтёра 1, эпоха «самострой»): деревянный А-образный
# копёр из ошкуренных брёвен над устьем шахты. Две А-рамы: передняя стоит над устьем (ноги — на запад и восток от
# сруба), задняя наклонена к вороту и держит тягу каната; на вершине — чугунный шкив на деревянных подушках. Внизу на
# юге — ручной ворот: барабан из бревна со щеками, намотанный пеньковый канат, две кривошипные рукояти. Канат идёт с
# барабана на шкив и вниз в устье, на нём жёлтая бадья с рудой. Устье — сруб из тёмных брёвен в четыре венца, внутри
# — тёмная бездна (ям ниже нуля не делаем), поперёк — две доски-мостки. У сруба — кучка руды (камень, железная и
# медная руда, уголь), в неё воткнута кирка; из устья торчит лестница.
# Размер: 3,95 × 4,1 м, высота 5,05 м; площадка 4 × 4 м → 3 × 3 клетки (4,5 × 4,5 м) — та же у ур. 2–3. Фасад — юг (−Y).
# Тона: светлые брёвна / тёмный сруб и бездна, чугунный шкив / жёлтая бадья.
# Фактуры (плитки Gemini, lib/tiles) — в своих кадрах деталей (mine_kit.add_framed): брёвна копра и ворота — wood_bleached
# цилиндрически вдоль бревна, сруб — wood_dark_oily вдоль бревна, торцы — wood_bleached + годичные кольца нодами, канат —
# rope_hemp вдоль каната, витки на барабане — нодами, шкив и рукояти — metal_cast_grey, бадья — paint_khaki_chipped
# (перекрашена в жёлтый, облезлые пятна), доски — wood_pallet_grey вдоль доски, руда — stone_flint / ore_iron_rock /
# ore_copper_rock / coal_facets. Износ (грязь снизу, выгорание сверху) — в осях модели (mine_kit.root_space).
# Подвижное: sheave (шкив, ось X), winch (барабан ворота с канатом и рукоятями, ось X), bucket (бадья — точка подвеса
# в дужке, ход по Z), rope (канат от шкива к бадье — точка вверху у шкива; при спуске бадьи игра тянет его по Z);
# пустышки use, bubble, ready, out_pile (кучка руды).
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/mine_headframe_1/build_mine_headframe_1.py        (→ mine_headframe_1.blend)
#   art/source/lib/brun.sh art/source/mine_headframe_1/export_mine_headframe_1.py       (→ art/export/mine_headframe_1.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py -- art/export/mine_headframe_1.glb cells=3x3 out=/private/tmp/claude-501/s/066565979106/scratchpad/bD/shots
#   art/source/lib/brun.sh art/source/lib/icon_render.py -- art/export/mine_headframe_1.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'mine_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo
import mine_kit as MK

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента
K2.install_hq()             # + палитра круга качества и плитки PAL_P2_T
B = K.Building('mine_headframe_1', cells=(3, 3))
MK.root_space(B)

# ---------- палитра модели ----------
_WL = dict(under='#A48E6A', fade='#DED2B6')
K.PAL['log_c'] = ('wood_bleached', '#CDBA96', 0.5, 0.8, _WL, dict(map='cyl', axis='X', length=1.2, turns=1.0, contrast=1.15, bump=0.5))
K.PAL['log_s'] = ('wood_bleached', '#CDBA96', 0.5, 0.8, _WL, dict(map='cyl', axis='X', length=0.85, turns=1.0, contrast=1.15, bump=0.5))
K.PAL['crib_c'] = ('wood_dark_oily', '#6C5642', 0.55, 0.8, dict(under='#5A4734', fade='#7E6A52'),
                   dict(map='cyl', axis='X', length=1.0, turns=1.0, contrast=1.0, bump=0.5))
K.PAL['end_c'] = ('wood_bleached', '#D6C29C', 0.3, 0.35, dict(under='#C0A880', fade='#E0CEA8'), dict(contrast=0.5, bump=0.2))
K.PAL['end_d'] = ('wood_dark_oily', '#7A6248', 0.3, 0.35, dict(under='#5E4A36', fade='#8A7258'), dict(contrast=0.5, bump=0.2))
K.PAL['rope_c'] = ('rope_hemp', '#B49B6A', 0.55, 0.2, dict(under='#96814F', fade='#C6B082'),
                   dict(map='cyl', axis='X', length=0.14, turns=1.0, contrast=1.0, bump=0.8))
K.PAL['coil_c'] = ('rope_hemp', '#B49B6A', 0.55, 0.2, dict(under='#96814F', fade='#C6B082'),
                   dict(map='cyl', axis='X', length=0.27, turns=4.0, contrast=0.9, bump=0.6))
K.PAL['board_c'] = ('wood_pallet_grey', '#9A9184', 0.45, 0.9, dict(under='#7A7266', fade='#ACA498'), dict(along='X', contrast=0.9))
K.PAL['ore_fe'] = ('ore_iron_rock', '#7A5440', 0.7, 0.35, dict(under='#5E4030', fade='#8A6450'), dict(contrast=1.0))
K.PAL['ore_cu'] = ('ore_copper_rock', '#5E7A6A', 0.7, 0.35, dict(under='#4A6052', fade='#6E8A7A'), dict(contrast=1.0))
K.PAL['stone_g'] = ('stone_flint', '#9A968C', 0.5, 0.5, dict(under='#7E7A72', fade='#AAA69C'), dict(contrast=1.0))

m = {}
m['log'] = K2.mat_x('log_c', name='B_log_c')
m['log_s'] = K2.mat_x('log_s', name='B_log_s')
m['crib'] = K2.mat_x('crib_c', name='B_crib_c', dirt=0.5)
m['end'] = K2.mat_x('end_c', name='B_end_c', extra=MK.rings_extra(34.0, 0.3), dirt=0.3)
m['end_d'] = K2.mat_x('end_d', name='B_end_d', extra=MK.rings_extra(34.0, 0.3, '#5E4A36', '#4E3C2A'), dirt=0.3)
m['rope'] = K2.mat_x('rope_c', name='B_rope_c', dirt=0.2, fade=0.3)
m['coil'] = MK.add_bump(K2.mat_x('coil_c', name='B_coil_c', dirt=0.1, fade=0.3, extra=MK.coil_extra(0.05)), MK.coil_h(0.05), 1.5)
m['iron'] = K2.mat_x('iron_c', name='B_iron_c', extra=K2.sheen('#8A9098', 0.35, 0.72, 0.97))
m['yellow'] = K2.mat_x('yellow', name='B_yellow', extra=K2.sheen('#FFE7A0', 0.25, 0.75, 0.97), dirt=0.5)
m['board'] = K2.mat_x('board_c', name='B_board_c', dirt=0.4)
K.PAL['abyss'] = ('wood_dark_oily', '#0D0C0B', 0.1, 0.8, dict(under='#0D0C0B', fade='#0D0C0B'), dict(contrast=0.3, bump=0.0))
m['soot'] = K2.mat_x('abyss', name='B_abyss', dirt=0.0, fade=0.0)
K.PAL['lining'] = ('wood_dark_oily', '#5A4836', 0.5, 0.8, dict(under='#4A3A2A', fade='#5A4836'), dict(along='Z', contrast=1.0))
m['lining'] = K2.mat_x('lining', name='B_lining', dirt=0.0, extra=MK.depth_extra(0.1, 0.72))
m['stone'] = K2.mat_x('stone_g', name='B_stone_g', dirt=0.2)
m['ore_fe'] = K2.mat_x('ore_fe', name='B_ore_fe', dirt=0.1)
m['ore_cu'] = K2.mat_x('ore_cu', name='B_ore_cu', dirt=0.1)
m['coal'] = K2.mat_x('coal_k', name='B_coal_k', dirt=0.0, fade=0.1, extra=K2.sheen('#9AA0AA', 0.5, 0.6, 0.95), spec=dict(hi=6.0))
m['earth'] = K2.mat_x('earth', name='B_earth', dirt=0.0)
m['steel'] = K2.mat_x('steel_d', name='B_steel_d')
LOG = [m['log'], m['end']]
LOGS = [m['log_s'], m['end']]
CRIB = [m['crib'], m['end_d']]
rnd = random.Random(91)
B.node('Details')

# ---------- основные размеры ----------
SY = 0.35                        # плоскость передней А-рамы и ось шкива (y)
SZ = 4.62                        # высота оси шкива
SR = 0.42                        # радиус шкива
RG = SR - 0.06 * 0.25            # радиус ручья (по нему идёт канат)
CX, CY = 0.0, SY + RG            # ось ствола шахты — под канатом бадьи
WY, WZ = -1.1, 0.92              # ось ворота
S = 0.72                         # полушаг брёвен сруба

# ---------- сруб устья: четыре венца тёмных брёвен, бездна, мостки ----------
for i in range(4):
    z = 0.12 + i * 0.2
    for s in (-1, 1):
        if i % 2 == 0:
            MK.log(B, 'crib_%d%s' % (i, 'ab'[s > 0]), (CX - S - 0.25, CY + s * S, z), (CX + S + 0.25, CY + s * S, z), 0.12, CRIB,
                   seed=i * 4 + (s > 0), wobble=0.07)
        else:
            MK.log(B, 'crib_%d%s' % (i, 'ab'[s > 0]), (CX + s * S, CY - S - 0.25, z), (CX + s * S, CY + S + 0.25, z), 0.12, CRIB,
                   seed=i * 4 + 2 + (s > 0), wobble=0.07)
SI = S - 0.09                    # изнутри сруб зашит стоячими досками: в щели между венцами не видно земли
B.add('shaft_dark', K.box((2 * SI, 2 * SI, 0.02), (CX, CY, 0.02)), m['soot'])
B.add('shaft_lining', K.merge(*[K.box((2 * SI, 0.04, 0.72), (CX, CY + s * SI, 0.37)) for s in (-1, 1)],
                              *[K.box((0.04, 2 * SI, 0.72), (CX + s * SI, CY, 0.37)) for s in (-1, 1)]), m['lining'])
ZT = 0.12 + 3 * 0.2 + 0.11       # верх сруба
B.add('walk_boards', K.merge(K.box((2 * S + 0.3, 0.2, 0.05), (CX, CY - S + 0.2, ZT + 0.02), r=0.008, rot=(0, 0, 1.5)),
                             K.box((2 * S + 0.3, 0.19, 0.05), (CX, CY + S - 0.19, ZT + 0.02), r=0.008, rot=(0, 0, -1.0))),
      m['board'])

# ---------- передняя А-рама над устьем, перекладина, оголовок ----------
TOPZ = SZ - 0.2
for s in (-1, 1):
    MK.log(B, 'leg_f%s' % 'ab'[s > 0], (s * 1.75, SY, 0.0), (s * 0.21, SY, TOPZ + 0.02), 0.12, LOG, seed=20 + s, ground=True)
xb = 1.75 - (1.75 - 0.21) * 2.8 / TOPZ
MK.log(B, 'crossbar', (-xb - 0.14, SY, 2.8), (xb + 0.14, SY, 2.8), 0.085, LOGS, seed=40)
for s in (-1, 1):                # оголовок из двух коротких брёвен: шкив проходит между ними
    MK.log(B, 'cap_%s' % 'ab'[s > 0], (s * 0.085, SY, TOPZ), (s * 0.6, SY, TOPZ), 0.11, LOG, seed=41 + (s > 0))
# ---------- задняя наклонная А-рама к вороту, боковые схватки ----------
BT, BF = (0.44, SY - 0.05, TOPZ - 0.02), (1.2, -1.95, 0.0)   # верх — рядом с передней ногой, под оголовком
for s in (-1, 1):
    MK.log(B, 'leg_b%s' % 'ab'[s > 0], (s * BF[0], BF[1], BF[2]), (s * BT[0], BT[1], BT[2]), 0.11, LOG, seed=30 + s, ground=True)


def on_leg_f(z, s):
    return (s * (1.75 - (1.75 - 0.21) * z / (TOPZ + 0.02)), SY, z)


def on_leg_b(z, s):
    t = z / BT[2]
    return (s * (BF[0] + (BT[0] - BF[0]) * t), BF[1] + (BT[1] - BF[1]) * t, z)


TZ = 1.75
for s in (-1, 1):
    a, b = Vector(on_leg_f(TZ, s)), Vector(on_leg_b(TZ, s))
    d = (b - a).normalized()
    MK.log(B, 'tie_%s' % 'ab'[s > 0], tuple(a - d * 0.14), tuple(b + d * 0.14), 0.075, LOGS, seed=50 + s)
# обвязка верёвкой в узлах (мелочь — без внутренних линий)
lash = []
for s in (-1, 1):
    for p0, p1 in ((on_leg_f(TOPZ - 0.42, s), on_leg_f(TOPZ - 0.2, s)), (on_leg_b(TOPZ - 0.5, s), on_leg_b(TOPZ - 0.28, s)),
                   (on_leg_f(TZ - 0.12, s), on_leg_f(TZ + 0.12, s))):
        lash.append((p0, p1))
for i, (p0, p1) in enumerate(lash):
    MK.rod(B, 'lash_%d' % i, p0, p1, 0.135 if i % 3 != 1 else 0.125, m['rope'], 'Details', seg=32, cap=False)

# подушки и ось шкива
B.add('pillow_blocks', K.merge(*[K.box((0.12, 0.3, 0.16), (s * 0.13, SY, TOPZ + 0.17), r=0.015) for s in (-1, 1)]), m['board'])
B.add('pillow_straps', K.merge(*[K.box((0.135, 0.06, 0.2), (s * 0.13, SY + d * 0.1, TOPZ + 0.16)) for s in (-1, 1) for d in (-1, 1)]),
      m['iron'], 'Details')
B.node('sheave', (0.0, SY, SZ))
rim, spk = MK.sheave((0.0, SY, SZ), SR, 'X', spokes=6, w=0.1, rim_t=0.06, flange=0.03, spoke_w=0.045)
B.add('sheave_rim', rim, m['iron'], 'sheave')
B.add('sheave_spokes', spk, m['iron'], 'sheave')
MK.rod(B, 'sheave_axle', (-0.22, SY, SZ), (0.22, SY, SZ), 0.03, m['steel'], 'sheave', seg=32)

# ---------- ручной ворот ----------
for s in (-1, 1):
    MK.log(B, 'winch_post_%s' % 'ab'[s > 0], (s * 0.72, WY, 0.0), (s * 0.72, WY, WZ + 0.16), 0.09, LOGS, seed=60 + s, ground=True)
B.add('winch_bearings', K.merge(*[K.box((0.2, 0.22, 0.07), (s * 0.72, WY, WZ - 0.06), r=0.01) for s in (-1, 1)]), m['iron'])
B.node('winch', (0.0, WY, WZ))
MK.log(B, 'winch_drum', (-0.68, WY, WZ), (0.68, WY, WZ), 0.11, LOGS, nd='winch', seed=61, wobble=0.03)
MK.rod(B, 'winch_coil', (-0.42, WY, WZ), (0.42, WY, WZ), 0.165, m['coil'], 'winch', cap=False)
for s in (-1, 1):
    MK.rod(B, 'winch_cheek_%s' % 'ab'[s > 0], (s * 0.42, WY, WZ), (s * 0.47, WY, WZ), 0.23, m['board'], 'winch')
cr = []
for s in (-1, 1):
    ph = 1 if s > 0 else -1                          # рукояти в противофазе
    xa = s * 0.84
    cr.append(K.box((0.05, 0.05, 0.42), (xa, WY, WZ - ph * 0.17)))
    cr.append(K.HQ['raw_tube']([(s * 0.66, WY, WZ), (s * 0.87, WY, WZ)], 0.03, 32))
B.add('winch_cranks', K.merge(*cr), m['iron'], 'winch')
for s in (-1, 1):
    ph = 1 if s > 0 else -1
    MK.rod(B, 'winch_grip_%s' % 'ab'[s > 0], (s * 0.84, WY, WZ - ph * 0.36), (s * 1.06, WY, WZ - ph * 0.36), 0.03, m['log_s'], 'winch')

# ---------- канат: с барабана на шкив; от шкива к бадье (узел rope) ----------
top_s = Vector((0.0, SY - RG, SZ))
dc = Vector((0.0, WY, WZ))
v = top_s - dc                   # касательная к виткам (r 0,17) с северной стороны барабана
phi, al = math.atan2(v.z, v.y), math.acos(0.17 / v.length)
p_dr = max((dc + Vector((0, math.cos(phi + k * al), math.sin(phi + k * al))) * 0.17 for k in (-1, 1)), key=lambda q: q.y)
MK.rod(B, 'rope_up', tuple(p_dr), tuple(top_s), 0.022, m['rope'], seg=32)

BZ = 1.25                        # дно бадьи
BR, BH = 0.32, 0.55
HOOK = BZ + BH + 0.32
B.node('rope', (CX, CY, SZ))
MK.rod(B, 'rope_down', (CX, CY, SZ), (CX, CY, HOOK + 0.12), 0.022, m['rope'], 'rope', seg=32)
B.node('bucket', (CX, CY, HOOK))
B.add('bucket', MK.kibble((CX, CY, BZ), BR, BH), m['yellow'], 'bucket')
B.add('bucket_bail', MK.bail((CX, CY, BZ), BR, BH, lift=0.32, axis='X'), m['iron'], 'bucket')
B.add('bucket_eyes', K.merge(*[K.HQ['raw_disc']((CX + s * (BR + 0.035), CY, BZ + BH * 0.78), 0.035, 0.03, 'X', 32) for s in (-1, 1)]),
      m['iron'], 'Details')
hk = K.HQ['raw_torus'](0.055, 0.014, seg=32, rseg=8)
hk.transform(__import__('mathutils').Matrix.Rotation(math.radians(90), 4, 'X'))
geo.move(hk, Vector((CX, CY, HOOK + 0.06)))
B.add('bucket_hook', hk, m['iron'], 'Details')
MK.heap_in(B, 'bucket_ore', (CX, CY, BZ + BH - 0.07), BR * 1.0, random.Random(5), [m['ore_fe'], m['ore_fe'], m['stone']], m['earth'], 'bucket', 0.095)

# ---------- кучка руды и кирка ----------
OX, OY = 1.62, -0.95             # к камере (юго-восток): кучку и ready ничто не загораживает
MK.ore_pile(B, 'ore_pile', (OX, OY, 0.0), 0.36, 0.3, random.Random(17),
            [(m['stone'], 5), (m['ore_fe'], 5), (m['ore_cu'], 3), (m['coal'], 3)], m['earth'])
MK.pick(B, (OX - 0.06, OY - 0.06, 0.3), (0.62, 0.62, 0.42), 0.72, m['log_s'], m['steel'])
# лестница в ствол: торчит из устья у западной стенки
MK.ladder(B, 'shaft_ladder', (CX - SI + 0.22, CY - 0.05, 0.05), (CX - SI + 0.02, CY - 0.05, 1.5), 0.36, (0, 1, 0), 4, 0.032, m['log_s'])

# ---------- пустышки ----------
B.empty('use', (0.0, -1.8, 0), K.FACE_N)
B.empty('bubble', (0.0, SY, SZ + 1.0))
B.empty('ready', (OX, OY, 1.3))
B.empty('out_pile', (OX, OY, 0.0))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'mine_headframe_1.blend'))

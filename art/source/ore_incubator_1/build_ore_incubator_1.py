# Рудный инкубатор ур. 1 — ore_incubator_1 (Каталог 2.6): своя выдуманная вещь из двух настоящих — гальванической
# ванны (металл нарастает на электродах) и плёночной теплицы. Короб-грядка из светлых блоков с бетонной крышкой, над ним —
# пять дуг теплицы; мутная плёнка с провисом между дугами закрывает север, с юга скатана в рулон — ванны видны с игровой
# камеры. Внутри — 2 ванны из тёмной легированной стали (рёбра, отбортовка, сливной вентиль): вдоль бортов медные шины
# на белых изоляторах, поперёк — штанги, на каждой нарастает друза руды (crystal_1…2); раствор светится холодным
# бело-голубым, с пузырьками; ночью плёнка подсвечена изнутри. Слева — выпрямитель с амперметром и медными жилами к шинам,
# справа — ящик кварца (затравка) и канистры с питательным раствором. На дне — щебень и дощатый трап.
# Число ванн = числу ячеек (2) — видно издалека. Рецепт: 40 блоков (короб), 20 легированной стали (ванны), 10 кварца.
# Площадка (Предложение Каталога) 5 × 4 м → 3 × 3 клетки (4,5 × 4,5 м) — та же у ур. 2–3. Фасад — юг (−Y). Высота 2,8 м.
# Круг качества 2026-12-07: K.hq() + K2.install_hq() + плитки PAL_P2_T (литой бетон, прокат с окалиной, медный лист,
# оцинковка); круглое 64 (мелочь 32/16); выгрузка 2048/1024.
# Тона: светлая плёнка и блоки / тёмные ванны / холодный бело-голубой свет (IncGlow).
# Подвижное: crystal_1…2 (друзы растут в 3 ступени — масштаб узла 0,35 / 0,7 / 1), bath_glow_1…2 (раствор, IncGlow:
# «идёт работа» — дышит ярче-тусклее, плёнка с тем же материалом — вместе с ним); пустышки cell_1…2 (центр ячейки,
# сбор), use, bubble, ready.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/ore_incubator_1/build_ore_incubator_1.py        (→ ore_incubator_1.blend)
#   art/source/lib/brun.sh art/source/ore_incubator_1/export_ore_incubator_1.py       (→ art/export/ore_incubator_1.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/ore_incubator_1.glb cells=3x3 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/ore_incubator_1.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'p2c_kit', 'inc_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'garage_1'))
sys.path.insert(0, HERE)
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT
from lib.nodes import hx, fm, mixc, maprange, sepxyz, combxyz, noise, put
import p2c_kit as C
import inc_kit as I

K.reset()
K.hq()                       # круг качества: круглое 64, фаски 2 сегмента
K2.install_hq()             # + фактуры круга качества и плитки PAL_P2_T
B = K.Building('ore_incubator_1', cells=(3, 3))
rnd = random.Random(11)

# ---------- размеры ----------
X0, X1, Y0, Y1 = -2.05, 2.05, -1.55, 1.8
WZ = 0.5                      # верх кладки короба
FZ = 0.4                      # щебень внутри
YC = (Y0 + Y1) / 2
RA, RH, HZ0 = (Y1 - Y0) / 2 - 0.12, 2.22, WZ + 0.05
BATHS = ((-0.93, 0.12), (0.93, 0.12))
BW, BD, BH_ = 1.36, 0.86, 0.62
BZ = FZ + 0.12                 # дно ванны
BT = BZ + BH_                  # борт ванны
LZ = BT - 0.07                 # зеркало раствора
HOOPS = [X0 + 0.2 + (X1 - X0 - 0.4) * k / 4 for k in range(5)]


def hoop(t, d=0.0):
    """точка дуги: t = 0 — юг, 1 — север; d — наружу"""
    a = math.pi * t
    return (YC - (RA + d) * math.cos(a), HZ0 + (RH + d) * math.sin(a))


# ---------- палитра ----------
K.PAL['block_c'] = ('concrete_poured', '#CBC6B9', 0.2, 1.5, dict(under='#ABA79C', fade='#D8D4C9'), dict(contrast=1.1, seed=0.21, along='Z'))
K.PAL['mortar'] = ('concrete_poured', '#8C877D', 0.2, 2.0, dict(under='#827D74', fade='#96918A'), dict(contrast=0.6))
K.PAL['cope_c'] = ('concrete_poured', '#B5B1A7', 0.2, 1.7, dict(under='#94908A', fade='#C0BCB3'), dict(contrast=0.95))
K.PAL['gravel'] = ('concrete_poured', '#8B877E', 0.2, 1.4, dict(under='#5E5B55', fade='#7C7972'), dict(contrast=0.7, bump=0.2))
for k_, ax in (('alloy_x', 'X'), ('alloy_z', 'Z')):
    K.PAL[k_] = ('steel_millscale', '#414753', 0.35, 1.0, dict(under='#5A5878', fade='#4E5460', peel=dict(thr=0.62, scale=1.6, col='#565A8A', soft=0.08, rim=0.0)),
                 dict(contrast=0.8, along=ax, bump=0.1))
K.PAL['steel_mz'] = ('steel_millscale', '#59626B', 0.3, 1.0, dict(under='#5A4636', fade='#66707A'), dict(contrast=0.7, along='Z', bump=0.1))
K.PAL['copper_s'] = ('copper_brushed', '#CF7B49', 0.6, 1.3, dict(under='#E9A57C', fade='#DC8E60'), dict(contrast=0.55, along='X', bump=0.08))
K.PAL['zinc'] = ('zinc_galvanized', '#AEB4B8', 0.1, 0.7, dict(under='#8E9498', fade='#C0C5C8'), dict(contrast=0.4, bump=0.06))
K.PAL['film'] = ('powder_white', '#D3DCDA', 0.1, 3.1, dict(under='#C2CCCA', fade='#E2E8E5'), dict(contrast=0.9, along='Z', bump=0.1, cav=0.2))
K.PAL['quartz'] = ('glass_frosted', '#DCE9EE', 0.1, 0.4, dict(under='#C4D6DE', fade='#EAF2F5'), dict(contrast=0.7, bump=0.05, edge=0.6, edge_col='#FFFFFF'))
K.PAL['pe_w'] = ('plastic_ivory', '#DDE2DE', 0.1, 1.1, dict(under='#BFC4BF', fade='#E8EBE6'), dict(contrast=0.6))

GL = [(x, y, LZ + 0.1) for x, y in BATHS]
m = {}
m['block_x'] = K2.mat_x('block_c', name='B_block_x', dirt=0.7, z=(0.0, 0.35), edge_thr=0.64, nscale=2.0, extra=C.block_tint(X0, 0.0, 0.5, 0.25, 'x', 0.82, 1.06))
m['block_y'] = K2.mat_x('block_c', name='B_block_y', dirt=0.7, z=(0.0, 0.35), edge_thr=0.64, nscale=2.0, extra=C.block_tint(Y0, 0.0, 0.5, 0.25, 'y', 0.82, 1.06))
m['mortar'] = K2.mat_x('mortar', name='B_mortar', dirt=0.5, z=(0.0, 0.5))
m['cope'] = K2.mat_x('cope_c', name='B_cope', dirt=0.0, edge_thr=0.6, extra=K2.chain(C.seams('x', 1.025, w=0.02, amt=0.6, off=2.05), I.spill(GL, 0.7, 1.5, amt=0.3)))
m['gravel'] = K2.mat_x('gravel', name='B_gravel', dirt=0.0, fade=0.0, extra=K2.chain(C.gravel(19.0, gap='#4A4741', lo=0.78, hi=1.25), I.spill(GL, 0.5, 1.3, amt=0.25)), spec=dict(lo=0.1, hi=1.6))
m['plank'] = K2.mat_x('plank', name='B_duckboard', dirt=0.0, extra=I.spill(GL, 0.6, 1.4, amt=0.25))
m['alloy_x'] = K2.mat_x('alloy_x', name='B_alloy_x', dirt=0.25, z=(FZ, BT), extra=K2.sheen('#A8B2C8', 0.3, 0.75, 0.97))
m['alloy_z'] = K2.mat_x('alloy_z', name='B_alloy_z', dirt=0.25, z=(FZ, BT))
m['steel_z'] = K2.mat_x('steel_mz', name='B_steel_z', dirt=0.2)
m['copper'] = K2.mat_x('copper_s', name='B_copper_bar', dirt=0.0, extra=K2.sheen('#FFD2B0', 0.4, 0.75, 0.96))
m['zinc'] = K2.mat_x('zinc', name='B_hoop_zinc', dirt=0.0, extra=K2.sheen('#F4F7F8', 0.35, 0.7, 0.96))
m['quartz'] = K2.mat_x('quartz', name='B_quartz', dirt=0.0, fade=0.0, extra=I.facets(0.8, 1.15))
m['pe'] = K2.mat_x('pe_w', name='B_canister', dirt=0.0)
m['ore'] = I.crystal_neutral(seed=1.0)          # IncCrystal: игра красит под руду
for k_ in ('rubber', 'graphite', 'enamel', 'yellow'):
    m[k_] = K2.mat_x(k_, dirt=0.0)
m['crate_z'] = K2.mat_x('old', name='B_batten', dirt=0.0)
m['crate'] = K2.mat_x('old_h', name='B_crate', dirt=0.0)
m['glow'] = C.glow_mat('IncGlow', C.liquid((0.07, 0.17, 0.23, 1), (0.18, 0.28, 0.32, 1), (0.34, 0.37, 0.37, 1), scale=5.5, bub=0.12), base='#4C7686')


def film_paint(nt, p, n, c):
    """плёнка: тени дуг просвечивают, складки от дуги к дуге, конденсат и зелень внизу"""
    x, y, z = sepxyz(nt, p)
    for hx_ in HOOPS:
        k = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, hx_)), 0.015, 0.06, 0.45, 0.0)
        c = mixc(nt, k, c, hx('#93A0A2'))
    f = noise(nt, p, 5.0, 2.0, (2.0, 1.0, 5.0), stretch=(1.0, 0.12, 0.12))
    c = C._mulk(nt, c, maprange(nt, f, 0.35, 0.65, 0.88, 1.06))
    g = maprange(nt, fm(nt, 'ADD', z, fm(nt, 'MULTIPLY', noise(nt, p, 2.2, 2.0, (4.0, 4.0, 1.0)), 0.6)), 0.75, 1.25, 0.6, 0.0)
    return mixc(nt, g, c, hx('#9AA58A'))


def film_glow(nt, p, n, c):
    """два мягких светлых пятна за ваннами: раствор подсвечивает плёнку изнутри (в цвете — свечение IncGlow
    теперь только у воды, его сдвигает игра)"""
    k = None
    for q in BATHS:
        d = maprange(nt, vm(nt, 'LENGTH', vm(nt, 'MULTIPLY', vm(nt, 'SUBTRACT', p, (q[0], 1.2, 1.25)), (1.0, 0.45, 0.9))), 0.15, 1.1, 1.0, 0.0)
        k = d if k is None else fm(nt, 'MAXIMUM', k, d)
    return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', k, k), 0.45), c, hx('#D8F0F8'))


from lib.nodes import vm
m['film'] = K2.mat_x('film', name='B_film', dirt=0.0, fade=0.4, extra=K2.chain(film_paint, film_glow))
B.node('Details')

# ---------- короб-грядка из блоков ----------
d_, TW = 0.02, 0.2
B.add('bed_core', K.merge(*[K.box((X1 - X0 - 2 * d_, TW - d_, WZ), (0, y, WZ / 2)) for y in (Y0 + d_ + (TW - d_) / 2, Y1 - d_ - (TW - d_) / 2)],
                          *[K.box((TW - d_, Y1 - Y0 - 2 * TW, WZ), (x, YC, WZ / 2)) for x in (X0 + d_ + (TW - d_) / 2, X1 - d_ - (TW - d_) / 2)]), m['mortar'])
B.add('bed_blocks_x', K.merge(C.block_skin(X0, X1, 0.0, 2, Y0 + d_, -1, 'X', 0.5, 0.25, d=d_), C.block_skin(X0, X1, 0.0, 2, Y1 - d_, 1, 'X', 0.5, 0.25, d=d_)), m['block_x'])
B.add('bed_blocks_y', K.merge(C.block_skin(Y0, Y1, 0.0, 2, X1 - d_, 1, 'Y', 0.5, 0.25, d=d_, shift=1), C.block_skin(Y0, Y1, 0.0, 2, X0 + d_, -1, 'Y', 0.5, 0.25, d=d_, shift=1)), m['block_y'])
B.add('bed_cope', K.merge(*[K.box((X1 - X0 + 0.08, TW + 0.06, 0.06), (0, y, WZ + 0.03), r=0.015) for y in (Y0 + TW / 2, Y1 - TW / 2)],
                          *[K.box((TW + 0.06, Y1 - Y0 - 2 * TW - 0.06, 0.06), (x, YC, WZ + 0.03), r=0.015) for x in (X0 + TW / 2, X1 - TW / 2)]), m['cope'])
B.add('bed_gravel', K.box((X1 - X0 - 0.36, Y1 - Y0 - 0.36, 0.04), (0, YC, FZ - 0.02)), m['gravel'])
B.add('duckboard', K.merge(*[K.box((3.5, 0.112, 0.035), (rnd.uniform(-0.03, 0.03), Y0 + 0.31 + 0.145 * k, FZ + 0.06), rot=(0, 0, rnd.uniform(-0.6, 0.6))) for k in range(5)],
                           *[K.box((0.08, 0.72, 0.04), (x, Y0 + 0.6, FZ + 0.02)) for x in (-1.4, 0.0, 1.4)]), m['plank'])
B.add('step', K.box((0.95, 0.36, 0.26), (0.6, Y0 - 0.17, 0.13), r=0.02), m['cope'])

# ---------- дуги теплицы ----------
NH = 28
B.add('hoops', K.merge(*[C.rtube([(x,) + hoop(i / NH) for i in range(NH + 1)], 0.026, 8) for x in HOOPS]), m['zinc'])
B.add('purlins', K.merge(*[C.rtube([(HOOPS[0] - 0.06,) + hoop(t, -0.05), (HOOPS[-1] + 0.06,) + hoop(t, -0.05)], 0.02, 8, True) for t in (0.16, 0.5)]), m['zinc'])
B.add('hoop_feet', K.merge(*[K.box((0.13, 0.12, 0.07), (x,) + (hoop(t)[0], WZ + 0.09)) for x in HOOPS for t in (0, 1)]), m['steel_z'], 'Details')

# ---------- плёнка: провис между дугами, снаружи и изнутри ----------
T0 = 0.43
NX, NT = 16, 14
FX0, FX1 = HOOPS[0] - 0.1, HOOPS[-1] + 0.1


def film_sheet(d, flip):
    bm = bmesh.new()
    geo.layers(bm)
    rows = []
    for i in range(NT + 1):
        t = T0 + (1.0 - T0) * i / NT
        row = []
        for j in range(NX + 1):
            x = HOOPS[0] + (HOOPS[-1] - HOOPS[0]) * j / NX
            sag = 0.045 * math.sin(math.pi * (j % 4) / 4) ** 2 * math.sin(math.pi * (0.15 + 0.85 * min(1, i / (NT * 0.8)))) ** 0.5 if i < NT else 0.0
            x = x + (FX0 - HOOPS[0] if j == 0 else FX1 - HOOPS[-1] if j == NX else 0.0)
            y, z = hoop(t, 0.032 + d - sag)
            row.append(bm.verts.new((x, y, max(z, WZ + 0.05))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(NX):
            f = (a[j], a[j + 1], b[j + 1], b[j])
            bm.faces.new(f if not flip else tuple(reversed(f)))
    bm.normal_update()
    if (sum(f.normal.z + f.normal.y for f in bm.faces) < 0) != flip:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


B.add('film', K.merge(film_sheet(0.006, False), film_sheet(-0.006, True)), m['film'], noocc=1, nocull=1)
# торцы плёнкой — только северная четверть, с планкой по краю
TE = 0.64


def film_end(x, sgn):
    bm = bmesh.new()
    geo.layers(bm)
    pts = [hoop(TE + (1 - TE) * i / 10, 0.02) for i in range(11)] + [(hoop(TE)[0], WZ + 0.05)]
    for s in (1, -1):
        f = bm.faces.new([bm.verts.new((x + 0.004 * s * sgn, y, z)) for y, z in pts])
        f.normal_update()
        if f.normal.x * s * sgn < 0:
            f.normal_flip()
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    return bm


B.add('film_ends', K.merge(film_end(HOOPS[0] - 0.03, -1), film_end(HOOPS[-1] + 0.03, 1)), m['film'], noocc=1, nocull=1)
ye, ze = hoop(TE)
B.add('end_battens', K.merge(*[K.box((0.05, 0.05, ze - WZ - 0.04), (x, ye, (ze + WZ + 0.04) / 2)) for x in (HOOPS[0] - 0.03, HOOPS[-1] + 0.03)]), m['crate_z'])
B.add('foot_batten', K.merge(K.box((FX1 - FX0, 0.05, 0.05), (0, hoop(1.0)[0] + 0.05, WZ + 0.1))), m['crate'])
# рулон скатанной плёнки: спираль в торцах, резиновые стяжки
ry, rz = hoop(T0, 0.1)
roll = []
for j in range(3):
    roll.append(C.lathe([(0.0, 0.0), (0.092 - 0.02 * j, 0.0), (0.092 - 0.02 * j, FX1 - FX0 + 0.05 * j), (0.0, FX1 - FX0 + 0.05 * j)], (FX0 - 0.025 * j, ry, rz), 'X', 32))
B.add('film_roll', K.merge(*roll), K2.mat_x('film', name='B_film_roll', dirt=0.0, fade=0.3,
                                           extra=lambda nt, p, n, c: C._mulk(nt, c, maprange(nt, noise(nt, p, 7.0, 2.0, (1.0, 2.0, 3.0), stretch=(0.1, 1.0, 1.0)), 0.35, 0.65, 0.84, 1.06))))
B.add('roll_ties', K.merge(*[C.ring((x + 0.1, ry, rz), 0.102, 0.035, 0.016, 'X', 20) for x in HOOPS[:4]]), m['rubber'], 'Details')

# ---------- 2 ванны со штангами, кристаллы ----------
for k, (bx, by) in enumerate(BATHS):
    n = k + 1
    t_ = 0.035
    tank = [K.box((BW, t_, BH_), (bx, by + s * (BD - t_) / 2, BZ + BH_ / 2)) for s in (-1, 1)]
    tank += [K.box((t_, BD - 2 * t_, BH_), (bx + s * (BW - t_) / 2, by, BZ + BH_ / 2)) for s in (-1, 1)]
    B.add('bath_%d' % n, K.merge(*tank), m['alloy_x'])
    rim = [K.box((BW + 0.12, 0.09, 0.035), (bx, by + s * (BD / 2 + 0.015), BT), r=0.008) for s in (-1, 1)]
    rim += [K.box((0.09, BD - 0.06, 0.035), (bx + s * (BW / 2 + 0.015), by, BT), r=0.008) for s in (-1, 1)]
    B.add('bath_rim_%d' % n, K.merge(*rim), m['alloy_x'])
    rib = [K.box((0.05, 0.045, BH_ - 0.02), (bx + dx, by + s * (BD / 2 + 0.02), BZ + BH_ / 2 - 0.01)) for s in (-1, 1) for dx in (-0.45, 0.0, 0.45)]
    rib += [K.box((0.045, 0.05, BH_ - 0.02), (bx + s * (BW / 2 + 0.02), by + dy, BZ + BH_ / 2 - 0.01)) for s in (-1, 1) for dy in (-0.2, 0.2)]
    rib += [K.box((0.1, 0.1, 0.13), (bx + sx * (BW / 2 - 0.08), by + sy * (BD / 2 - 0.08), FZ + 0.06)) for sx in (-1, 1) for sy in (-1, 1)]
    B.add('bath_ribs_%d' % n, K.merge(*rib), m['alloy_z'])
    nd = 'bath_glow_%d' % n
    B.node(nd, (bx, by, LZ))
    surf = bmesh.new()
    geo.layers(surf)
    hw, hd = BW / 2 - t_, BD / 2 - t_
    surf.faces.new([surf.verts.new((bx + sx * hw, by + sy * hd, LZ)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    B.add(nd, surf, m['glow'], nd, uvw=1.0, nocull=1, scroll=1.0)          # свой островок: игра сдвигает V (пузыри бегут)
    # медные шины на изоляторах
    BZ_ = BT + 0.1
    B.add('insulators_%d' % n, K.merge(*[C.lathe([(0.046, 0.0), (0.03, 0.035), (0.042, 0.075)], (bx + dx, by + s * (BD / 2 + 0.015), BT + 0.015), 'Z', 16, cap0=False, cap1=False)
                                        for s in (-1, 1) for dx in (-0.58, 0.58)]), m['enamel'], 'Details')
    B.add('busbars_%d' % n, K.merge(*[K.box((BW + 0.14, 0.07, 0.035), (bx, by + s * (BD / 2 + 0.015), BZ_), r=0.006) for s in (-1, 1)]), m['copper'])
    RZ = BZ_ + 0.045
    XR = (-0.42, 0.0, 0.42)
    B.add('rods_%d' % n, K.merge(*[C.rtube([(bx + dx, by - BD / 2 - 0.08, RZ), (bx + dx, by + BD / 2 + 0.08, RZ)], 0.028, 16, True) for dx in XR],
                                 *[K.box((0.085, 0.085, 0.06), (bx + dx, by + s * (BD / 2 + 0.015), BZ_ + 0.035)) for dx in XR for s in (-1, 1)]), m['copper'])
    nd = 'crystal_%d' % n
    B.node(nd, (bx, by, RZ))
    dr = []
    for j, (dx, dy, h) in enumerate(zip(XR, ((-0.1, 0.12, -0.06), (0.1, -0.08, 0.12))[k], ((0.42, 0.56, 0.36), (0.36, 0.46, 0.58))[k])):
        dr.append(I.druse((bx + dx, by + dy, RZ - 0.02), h, 8, seed=31 * n + j, spread=0.1))
        dr.append(I.druse((bx + dx, by - dy * 1.6, RZ + 0.01), h * 0.5, 5, seed=77 * n + j, spread=0.06))
        dr.append(I.druse((bx + dx, by + dy * 0.4, RZ + 0.02), h * 0.5, 5, seed=99 * n + j, spread=0.07, M=Matrix.Rotation(math.pi, 4, 'X')))
    B.add(nd, K.merge(*dr), m['ore'], nd, smooth=False, uvw=1.0)
    B.empty('cell_%d' % n, (bx, by, RZ + 0.1))
# сливной вентиль каждой ванны спереди
vl = []
for bx, by in BATHS:
    vx, vy = bx + 0.22, by - BD / 2
    vl += [C.lathe([(0.035, 0.0), (0.035, 0.16)], (vx, vy, BZ + 0.1), 'Y', 16), C.wheel((vx, vy - 0.13, BZ + 0.1), 0.08, 'Y')]
B.add('drain_valves', K.merge(*vl), K2.mat_x('blue', name='B_valve_blue', dirt=0.0), 'Details')

# ---------- выпрямитель с амперметром, жилы к шинам ----------
VX, VY = -1.62, Y0 + 0.38
B.add('rectifier', K.box((0.5, 0.36, 0.82), (VX, VY, FZ + 0.5), r=0.025), K2.mat_x('steel_mz', name='B_rect_grey', dirt=0.0, spec=dict(contrast=0.5, along='Z'),
      extra=lambda nt, p, n, c: mixc(nt, 1.0, c, (1.55, 1.55, 1.5, 1.0), 'MULTIPLY')))
B.add('rect_face', K.merge(K.box((0.4, 0.015, 0.2), (VX, VY - 0.186, FZ + 0.36)), *[K.box((0.4, 0.375, 0.018), (VX, VY, FZ + 0.16 + 0.045 * j)) for j in range(2)]), m['graphite'], 'Details')
B.add('rect_gauge', K.merge(C.lathe([(0.1, 0.0), (0.1, 0.03), (0.085, 0.035)], (VX, VY - 0.18, FZ + 0.7), 'Y', 32, cap0=False)), m['graphite'], 'Details')


def gauge(nt, p, n, c):
    """шкала амперметра: дуга, красный край и стрелка"""
    x, y, z = sepxyz(nt, p)
    u, v = fm(nt, 'SUBTRACT', x, VX), fm(nt, 'SUBTRACT', z, FZ + 0.67)
    r = vm(nt, 'LENGTH', combxyz(nt, u, v, 0.0))
    a = fm(nt, 'ARCTAN2', v, u)
    arc = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', r, 0.06), fm(nt, 'LESS_THAN', r, 0.078)), fm(nt, 'GREATER_THAN', v, 0.02))
    c = mixc(nt, arc, c, mixc(nt, fm(nt, 'LESS_THAN', a, 1.0), hx('#23262A'), hx('#C23A2C')))
    ndl = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', u, fm(nt, 'MULTIPLY', v, 0.35))), 0.006),
             fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', v, 0.0), fm(nt, 'LESS_THAN', v, 0.065)))
    return mixc(nt, ndl, c, hx('#1B1C1E'))


B.add('rect_dial', C.lathe([(0.086, 0.0), (0.086, 0.004)], (VX, VY - 0.212, FZ + 0.7), 'Y', 32, cap0=False), K2.mat_x('enamel', name='B_dial', dirt=0.0, spec=dict(contrast=0.2, keep=(0.02, 0.02), lo=0.02), extra=gauge), 'Details', uvw=2.0)
w_ = []
for (bx, by), s in ((BATHS[0], -1), (BATHS[1], -1)):
    tx = bx - BW / 2 - 0.06
    w_.append(K2.spline([(VX + 0.12, VY + 0.1, FZ + 0.92), (VX + 0.14, VY + 0.18, FZ + 1.08), ((VX + tx) / 2 + 0.06, by - BD / 2 - 0.18, FZ + (0.98 if tx < -1 else 0.42)), (tx + 0.02, by - BD / 2 + 0.015, BZ_ + 0.02)], 5))
B.add('wires', K.merge(*[C.rtube(q, 0.024, 10) for q in w_]), m['copper'], 'Details')
B.add('mains', C.rtube(K2.spline([(VX - 0.2, VY, FZ + 0.2), (X0 + 0.1, VY, WZ + 0.1), (X0 - 0.05, VY, 0.45), (X0 - 0.07, VY, 0.0)], 4), 0.022, 10), m['rubber'], 'Details')

# ---------- ящик кварца и канистры раствора справа ----------
QX, QY = 1.5, Y0 + 0.42
B.add('quartz_crate', K.merge(*[K.box((0.6, 0.025, 0.11), (QX, QY + s * 0.19, FZ + 0.15 + 0.125 * j)) for s in (-1, 1) for j in range(2)],
                              *[K.box((0.025, 0.36, 0.11), (QX + s * 0.29, QY, FZ + 0.15 + 0.125 * j)) for s in (-1, 1) for j in range(2)],
                              K.box((0.56, 0.36, 0.02), (QX, QY, FZ + 0.14))), m['crate'])
B.add('quartz', K.merge(*[I.druse((QX + dx, QY + dy, FZ + 0.16), h, 6, seed=200 + j, spread=0.08) for j, (dx, dy, h) in
                          enumerate(((-0.17, -0.04, 0.3), (0.03, 0.06, 0.36), (0.19, -0.05, 0.27)))]), m['quartz'], smooth=False, uvw=1.4)
CX, CY = 0.0, Y0 + 0.42
cn = []
for x, yw in ((-0.62, 5), (-0.3, -8)):
    cn += [K.box((0.26, 0.2, 0.34), (x, CY, FZ + 0.25), r=0.035, rot=(0, 0, yw)), K.box((0.13, 0.035, 0.035), (x + 0.03, CY, FZ + 0.47), r=0.01, rot=(0, 0, yw))]
B.add('canisters', K.merge(*cn), m['pe'])
B.add('canister_caps', K.merge(*[C.lathe([(0.035, 0.0), (0.035, 0.05)], (x, CY, FZ + 0.42), 'Z', 16, cap0=False) for x in (-0.71, -0.38)]), K2.mat_x('green', name='B_cap_green', dirt=0.0), 'Details')
B.add('canister_labels', K.merge(*[K.box((0.16, 0.206, 0.14), (x, CY, FZ + 0.24), rot=(0, 0, yw)) for x, yw in ((-0.62, 5), (-0.3, -8))]), K2.mat_x('green', name='B_cap_green', dirt=0.0), 'Details')

# ---------- пустышки ----------
B.empty('use', (0.6, -2.0, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.3, 3.3))
B.empty('ready', (-0.6, -1.05, 2.0))

C.finish(B, os.path.join(HERE, 'ore_incubator_1.blend'))

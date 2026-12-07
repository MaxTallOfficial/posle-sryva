# Рудный инкубатор ур. 2 — ore_incubator_2 (Каталог 2.6): своя выдуманная вещь, эпоха «трофейное» → «ладно».
# Геодезический купол (двухчастотный: 65 дюралевых трубок, 26 узлов-шайб) на низком бетонном кольце; север и запад
# зашиты треугольными панелями — дюраль разных листов и две белые панели корпорации, юг и восток открыты: ванны видны с
# игровой камеры. Внутри — 4 круглые ванны из тёмной легированной стали с голубым светящимся рассолом (акцент); над каждой —
# медная траверса с электродом, на нём нарастает друза октаэдров (crystal_1…4). Наверху — вытяжной колпак.
# В углах площадки вне купола: северо-восток — стойка литиевых батарей (белые корпуса, янтарные огоньки; рецепт:
# 10 лития, 20 дюраля), юго-запад — синяя бочка рассола с насосом. Число ванн = числу ячеек (4).
# Площадка 5 × 4 м → 3 × 3 клетки (4,5 × 4,5 м), как у ур. 1. Фасад — юг (−Y). Высота 3,5 м.
# Круг качества 2026-12-07: K.hq() + K2.install_hq() + плитки PAL_P2_T (литой бетон, прокат с окалиной, медный лист,
# белая порошковая краска, оцинковка); круглое 64 (мелочь 32/16); выгрузка 2048/1024.
# Тона: светлый дюраль / тёмные ванны / голубой рассол (Inc2Brine — светится).
# Подвижное: crystal_1…4 (рост в 3 ступени — масштаб узла 0,35 / 0,7 / 1), brine_1…4 (рассол: «идёт работа» — дышит и
# медленно вращается вокруг своей оси Z), огоньки батарей Inc2Led; пустышки cell_1…4, use, bubble, ready.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/ore_incubator_2/build_ore_incubator_2.py        (→ ore_incubator_2.blend)
#   art/source/lib/brun.sh art/source/ore_incubator_2/export_ore_incubator_2.py       (→ art/export/ore_incubator_2.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/ore_incubator_2.glb cells=3x3 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/ore_incubator_2.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'p2c_kit', 'inc_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'garage_1'))
sys.path.insert(0, os.path.join(HERE, '..', 'ore_incubator_1'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT
from lib.nodes import hx, fm, mixc, maprange, sepxyz, combxyz, noise, vm
import p2c_kit as C
import inc_kit as I

K.reset()
K.hq()                       # круг качества: круглое 64, фаски 2 сегмента
K2.install_hq()             # + фактуры круга качества и плитки PAL_P2_T
B = K.Building('ore_incubator_2', cells=(3, 3))
rnd = random.Random(5)

# ---------- размеры ----------
R = 1.95                      # радиус купола (оси трубок)
ZR = 0.5                      # верх кольца
HD = 3.12 - ZR                # высота купола над кольцом
FZ = 0.1
VATS = ((-0.7, -0.66), (0.7, -0.66), (-0.7, 0.66), (0.7, 0.66))
VR, VH = 0.53, 0.7             # ванна: радиус, высота борта над полом
LZ = FZ + VH - 0.07

# ---------- палитра ----------
K.PAL['ring_c'] = ('concrete_poured', '#B9B5AB', 0.2, 1.7, dict(under='#97938A', fade='#C4C0B7'), dict(contrast=1.0, along='Z'))
K.PAL['floor_c'] = ('concrete_poured', '#8F8C86', 0.2, 2.1, dict(under='#7C7973', fade='#989590'), dict(contrast=0.9, seed=0.4))
for k_, (col, sd) in enumerate((('#C3C8CC', 0.0), ('#AEB5BA', 0.37), ('#D2D6D8', 0.71))):
    K.PAL['dural%d' % k_] = ('tin_plate', col, 0.12, 2.6, dict(under='#A2A8AC', fade=col), dict(contrast=0.45, seed=sd, bump=0.1))
K.PAL['tube_d'] = ('tin_plate', '#B4BABF', 0.1, 1.4, dict(under='#D0D4D7', fade='#C2C7CB'), dict(contrast=0.4, along='X', bump=0.05))
K.PAL['white_pc'] = ('powder_white', '#EAE8E0', 0.15, 1.5, dict(under='#BDB9AE', fade='#F0EAD6'), dict(contrast=0.8, bump=0.08))
for k_, ax in (('alloy_x', 'X'), ('alloy_z', 'Z')):
    K.PAL[k_] = ('steel_millscale', '#414753', 0.35, 1.0, dict(under='#5A5878', fade='#4E5460', peel=dict(thr=0.62, scale=1.6, col='#565A8A', soft=0.08, rim=0.0)),
                 dict(contrast=0.8, along=ax, bump=0.1))
K.PAL['copper_s'] = ('copper_brushed', '#CF7B49', 0.6, 1.3, dict(under='#E9A57C', fade='#DC8E60'), dict(contrast=0.55, along='X', bump=0.08))
K.PAL['zinc'] = ('zinc_galvanized', '#AEB4B8', 0.1, 0.9, dict(under='#8E9498', fade='#C0C5C8'), dict(contrast=0.45, bump=0.06))
K.PAL['barrel_b'] = ('plastic_ivory', '#2F73C4', 0.1, 1.2, dict(under='#2A62A6', fade='#4C88CC'), dict(contrast=0.7, bump=0.1))

GL = [(x, y, LZ + 0.1) for x, y in VATS]
SP = I.spill(GL, 0.55, 1.35, col='#6FB8F0', amt=0.4)


def rivets_edge(nt, p, n, c):
    """лист дюраля: потёки от верхних швов"""
    return C.drips(3.0, 2.6, col='#8F8B84', amt=0.3, scale=2.6, thr=0.54, stretch=(1.0, 1.0, 0.1))(nt, p, n, c)


def ring_joints(nt, p, n, c):
    """стыки блоков бетонного кольца: 20 тёмных линий по кругу"""
    x, y, z = sepxyz(nt, p)
    a = fm(nt, 'ADD', 20.0, fm(nt, 'MULTIPLY', fm(nt, 'ARCTAN2', y, x), NSEG / (2 * math.pi)))
    c = C._mulk(nt, c, maprange(nt, C._white(nt, fm(nt, 'FLOOR', a), 1.0), 0.0, 1.0, 0.88, 1.06))
    return c


NSEG = 18
m = {}
m['ring'] = K2.mat_x('ring_c', name='B_ring', dirt=0.7, z=(0.05, 0.4), edge_thr=0.6, extra=ring_joints)
m['floor'] = K2.mat_x('floor_c', name='B_floor', dirt=0.0, fade=0.0, extra=SP)
for k_ in range(3):
    m['dural%d' % k_] = K2.mat_x('dural%d' % k_, name='B_panel%d' % k_, dirt=0.0, fade=0.3, extra=K2.chain(rivets_edge, K2.sheen('#F6F8FA', 0.25, 0.8, 0.97)))
m['white'] = K2.mat_x('white_pc', name='B_panel_w', dirt=0.0, fade=0.6)
m['dural_in'] = K2.mat_x('dural1', name='B_panel_in', dirt=0.0, fade=0.0, extra=I.spill([(0, 0, 0.8)], 0.8, 3.0, col='#86BCE4', amt=0.4))
m['tube'] = K2.mat_x('tube_d', name='B_strut', dirt=0.0, fade=0.2, extra=K2.sheen('#FFFFFF', 0.3, 0.7, 0.96))
m['alloy_x'] = K2.mat_x('alloy_x', name='B_alloy_x', dirt=0.0, extra=K2.sheen('#A8B2C8', 0.3, 0.75, 0.97))
m['alloy_z'] = K2.mat_x('alloy_z', name='B_alloy_z', dirt=0.3, z=(FZ, FZ + 0.5),
                        extra=K2.z_band((FZ + 0.16, FZ + 0.46), (FZ + 0.2, FZ + 0.5), '#8E949E', 0.8))
m['copper'] = K2.mat_x('copper_s', name='B_copper_bar', dirt=0.0, extra=K2.sheen('#FFD2B0', 0.4, 0.75, 0.96))
m['zinc'] = K2.mat_x('zinc', name='B_zinc', dirt=0.0, extra=K2.sheen('#F4F7F8', 0.3, 0.75, 0.96))
m['steel_z'] = K2.mat_x('steel_mz', name='B_steel_z', dirt=0.3)
m['barrel'] = K2.mat_x('barrel_b', name='B_barrel', dirt=0.5, extra=K2.sheen('#BFDCF6', 0.3, 0.75, 0.96))
m['ore'] = I.crystal_neutral(seed=2.0)          # IncCrystal: игра красит под руду
for k_ in ('rubber', 'graphite', 'enamel'):
    m[k_] = K2.mat_x(k_, dirt=0.0)


def brine(nt, p):
    """голубой рассол: глубина, светлые разводы, пузырьки; у электрода в центре ванны светлее"""
    c = C.liquid((0.008, 0.07, 0.2, 1), (0.02, 0.16, 0.36, 1), (0.2, 0.36, 0.42, 1), scale=6.5, seed=3.0, bub=0.12)(nt, p)
    k = None
    for q in VATS:
        d = maprange(nt, vm(nt, 'DISTANCE', p, (q[0], q[1], LZ)), 0.05, 0.34, 0.75, 0.0)
        k = d if k is None else fm(nt, 'MAXIMUM', k, d)
    return mixc(nt, k, c, (0.1, 0.33, 0.42, 1))


m['brine'] = C.glow_mat('Inc2Brine', brine, base='#2F6A94')
m['led'] = K2.mat('white_p', name='Inc2Led', emit=('#FFB030', 3.0))
B.node('Details')

# ---------- плита и бетонное кольцо с проходом ----------
B.add('slab', C.lathe([(R + 0.2, 0.0), (R + 0.2, FZ - 0.02), (R + 0.18, FZ), (0.0, FZ)], cap0=False), m['floor'], uvw=0.7)
DOOR = (-84.0, 12.0)           # проход: середина и полуширина, градусы
ring = []
for k in range(NSEG):
    a0, a1 = 360.0 * k / NSEG + 0.5, 360.0 * (k + 1) / NSEG - 0.5
    mid = ((a0 + a1) / 2 - DOOR[0] + 180) % 360 - 180
    if abs(mid) < DOOR[1]:
        continue
    b_ = K2.band_arc(R + 0.02, ZR - FZ, 0.2, a0, a1, 4)
    geo.move(b_, Vector((0, 0, (ZR + FZ) / 2)))
    ring.append(b_)
B.add('ring_wall', K.merge(*ring), m['ring'])
cap = []
for k in range(NSEG):
    a0, a1 = 360.0 * k / NSEG, 360.0 * (k + 1) / NSEG
    if abs(((a0 + a1) / 2 - DOOR[0] + 180) % 360 - 180) < DOOR[1]:
        continue
    b_ = K2.band_arc(R + 0.02, 0.035, 0.25, a0, a1, 4)
    geo.move(b_, Vector((0, 0, ZR + 0.017)))
    cap.append(b_)
B.add('ring_cap', K.merge(*cap), m['zinc'])

# ---------- геодезический купол 2V ----------
ico = bmesh.new()
phi = math.atan(0.5)
top_, bot_ = Vector((0, 0, 1)), Vector((0, 0, -1))
A0 = math.radians(18.0)
up5 = [Vector((math.cos(phi) * math.cos(A0 + 2 * math.pi * k / 5), math.cos(phi) * math.sin(A0 + 2 * math.pi * k / 5), math.sin(phi))) for k in range(5)]
dn5 = [Vector((math.cos(phi) * math.cos(A0 + 2 * math.pi * (k + 0.5) / 5), math.cos(phi) * math.sin(A0 + 2 * math.pi * (k + 0.5) / 5), -math.sin(phi))) for k in range(5)]
tri = []
for k in range(5):
    j = (k + 1) % 5
    tri += [(top_, up5[k], up5[j]), (up5[k], dn5[k], up5[j]), (up5[j], dn5[k], dn5[j])]


def key(v):
    return (round(v.x, 4), round(v.y, 4), round(v.z, 4))


faces = []
for a, b, c in tri:
    ab, bc, ca = [((p + q) / 2).normalized() for p, q in ((a, b), (b, c), (c, a))]
    faces += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
faces = [f for f in faces if min(v.z for v in f) > -0.02]
VT, ED = {}, {}
for f in faces:
    for v in f:
        VT[key(v)] = v
    for p, q in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
        ED[tuple(sorted((key(p), key(q))))] = (p, q)


def P(v, d=0.0):
    """вершина купола; d — наружу"""
    q = Vector((v.x * R, v.y * R, ZR + 0.04 + max(v.z, 0.0) * HD))
    return q + Vector((v.x, v.y, v.z)).normalized() * d


SIDE = Vector((-0.5, 0.866, 0.0))
closed = [f for f in faces if (sum(f, Vector()) / 3).dot(SIDE) > 0.02]
skip_strut = set()
for e, (p, q) in ED.items():                       # вход: нижняя трубка у прохода снята
    mid = (p + q) / 2
    ang = (math.degrees(math.atan2(mid.y, mid.x)) - DOOR[0] + 180) % 360 - 180
    if max(p.z, q.z) < 0.05 and abs(ang) < 18:
        skip_strut.add(e)
st_ = [C.rtube([tuple(P(p)), tuple(P(q))], 0.03, 8) for e, (p, q) in sorted(ED.items()) if e not in skip_strut]
B.add('dome_struts', K.merge(*st_), m['tube'])
hubs = []
for k_, v in sorted(VT.items()):
    h = C.lathe([(0.1, -0.02), (0.1, 0.01), (0.0, 0.034)], seg=16, cap0=False)
    nrm = Vector((v.x, v.y, v.z * R / HD)).normalized()
    h.transform(Matrix.Translation(P(v, 0.028)) @ nrm.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    hubs.append(h)
B.add('dome_hubs', K.merge(*hubs), m['steel_z'], 'Details')


def panel(f, bm=None):
    """треугольная панель с отбортовкой; возвращает bmesh и кольцо нижних вершин {ключ вершины купола: BMVert}"""
    bm = bm or bmesh.new()
    if not bm.loops.layers.uv:
        geo.layers(bm)
    c = sum((P(v) for v in f), Vector()) / 3
    o = [P(v).lerp(c, 0.055) for v in f]
    nrm = (o[1] - o[0]).cross(o[2] - o[0]).normalized()
    if nrm.dot(c - Vector((0, 0, ZR))) < 0:
        nrm = -nrm
    a = [bm.verts.new(q + nrm * 0.004) for q in o]
    b_ = [bm.verts.new(q.lerp(c, 0.07) + nrm * 0.03) for q in o]
    d = [bm.verts.new(q.lerp(c, 0.17) + nrm * 0.03) for q in o]
    e_ = [bm.verts.new(q.lerp(c, 0.21) + nrm * 0.016) for q in o]
    for r0, r1 in ((a, b_), (b_, d), (d, e_)):
        for i in range(3):
            j = (i + 1) % 3
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(e_)
    return bm, {key(v): a[i] for i, v in enumerate(f)}


def fix_out(bm):
    """все грани наружу от оси купола"""
    bm.normal_update()
    for fc in bm.faces:
        cc = fc.calc_center_median()
        if fc.normal.dot(cc - Vector((0, 0, ZR))) < 0:
            fc.normal_flip()
    return bm


# панели парами: две соседние треугольные панели связаны полоской под трубкой — в атласе ромб, а не два треугольника
closed.sort(key=lambda f: tuple(round(x, 3) for x in (sum(f, Vector()) / 3)))
fkeys = [set(key(v) for v in f) for f in closed]
pairs, used = [], set()
for i in range(len(closed)):
    if i in used:
        continue
    used.add(i)
    mate = next((j for j in range(len(closed)) if j not in used and len(fkeys[i] & fkeys[j]) == 2), None)
    if mate is not None:
        used.add(mate)
    pairs.append((i, mate))
grp = {}
for n_, (i, j) in enumerate(pairs):
    bm, ra = panel(closed[i])
    if j is not None:
        bm, rb = panel(closed[j], bm)
        sh = sorted(fkeys[i] & fkeys[j])
        bm.faces.new((ra[sh[0]], ra[sh[1]], rb[sh[1]], rb[sh[0]]))
    k_ = 'white' if n_ in (3, 7) else 'dural%d' % rnd.choice((0, 0, 1, 2))
    grp.setdefault(k_, []).append(fix_out(bm))
for k_, bs in sorted(grp.items()):
    B.add('dome_panels_' + k_, K.merge(*bs), m[k_], noocc=1, nocull=1)
# изнанка — сплошная оболочка по осям трубок (трубки видны изнутри наполовину), нормали внутрь
inn = bmesh.new()
geo.layers(inn)
iv = {}
for f in closed:
    vs = []
    for v in f:
        if key(v) not in iv:
            iv[key(v)] = inn.verts.new(P(v, -0.004))
        vs.append(iv[key(v)])
    inn.faces.new(vs)
fix_out(inn)
bmesh.ops.reverse_faces(inn, faces=inn.faces[:])
B.add('dome_panels_in', inn, m['dural_in'], uvw=0.6, noocc=1)
# вытяжной колпак на макушке
ZT = ZR + 0.04 + HD
B.add('vent_cap', C.lathe([(0.2, -0.04), (0.2, 0.03), (0.13, 0.05), (0.13, 0.2), (0.29, 0.22), (0.29, 0.25), (0.1, 0.36), (0.0, 0.37)], (0, 0, ZT), cap0=False), m['zinc'])

# ---------- 4 круглые ванны с голубым рассолом ----------
for k, (bx, by) in enumerate(VATS):
    n = k + 1
    vat = C.lathe([(VR - 0.02, 0.0), (VR, 0.03), (VR, VH - 0.04)], (bx, by, FZ), cap0=False, cap1=False)
    inner = C.lathe([(VR - 0.045, VH), (VR - 0.045, VH - 0.16)], (bx, by, FZ), cap0=False, cap1=False)
    B.add('vat_%d' % n, K.merge(vat, inner), m['alloy_z'])
    B.add('vat_rim_%d' % n, C.lathe([(VR, VH - 0.045), (VR + 0.045, VH - 0.04), (VR + 0.045, VH), (VR - 0.045, VH)], (bx, by, FZ), cap0=False, cap1=False), m['alloy_x'])
    nd = 'brine_%d' % n
    B.node(nd, (bx, by, LZ))
    B.add(nd, C.lathe([(VR - 0.04, 0.0), (0.0, 0.001)], (bx, by, LZ), cap0=False), m['brine'], nd, uvw=1.0, nocull=1, scroll=0.75)
    # траверса с электродом: две стойки на бортах, медная балка, стержень вниз
    ya = 38.0 if k in (0, 3) else -38.0
    M = Matrix.Translation((bx, by, 0)) @ Matrix.Rotation(math.radians(ya), 4, 'Z')
    tz = FZ + VH + 0.17
    B.add('posts_%d' % n, IT.xf(K.merge(*[K.box((0.06, 0.1, 0.2), (s * (VR + 0.01), 0, FZ + VH + 0.07), r=0.01) for s in (-1, 1)]), M), m['enamel'], 'Details')
    C.framed(B, 'crossbar_%d' % n, IT.xf(K.merge(K.box((2 * VR + 0.18, 0.075, 0.045), (0, 0, tz), r=0.008), K.box((0.14, 0.14, 0.07), (0, 0, tz), r=0.012),
                                                 C.rtube([(0, 0, tz), (0, 0, LZ - 0.02)], 0.035, 16)), M), M, m['copper'])
    nd = 'crystal_%d' % n
    B.node(nd, (bx, by, tz + 0.02))
    # друза вытянутых четырёхгранных призм на траверсе (ур. 2 — столбики, ур. 1 — шестигранные, ур. 3 — иглы)
    dr = [I.druse((0.02, 0, tz - 0.04), 0.56 + 0.04 * (k % 3), 9, seed=20 * n, spread=0.12, kind='column', lean=34),
          I.druse((0.31, 0.0, tz - 0.02), 0.3, 5, seed=20 * n + 1, spread=0.07, kind='column', lean=30),
          I.druse((-0.31, 0.0, tz - 0.02), 0.33, 5, seed=20 * n + 2, spread=0.07, kind='column', lean=30),
          I.druse((0, 0, tz - 0.02), 0.26, 5, seed=20 * n + 3, spread=0.08, kind='column', lean=36, M=Matrix.Rotation(math.pi, 4, 'X'))]
    B.add(nd, IT.xf(K.merge(*dr), M), m['ore'], nd, smooth=False, uvw=1.0)
    B.empty('cell_%d' % n, (bx, by, tz + 0.1))
# распределительный стояк в центре: столб и четыре трубки к ваннам
B.add('manifold', K.merge(C.lathe([(0.11, 0.0), (0.11, 0.9), (0.06, 0.97), (0.0, 0.98)], (0, 0, FZ), cap0=False, seg=64),
                          *[C.rtube(K2.spline([(0.0, 0.0, FZ + 0.8), (bx * 0.26, by * 0.26, FZ + 0.88), (bx * 0.44, by * 0.44, FZ + 0.86), (bx * 0.5, by * 0.5, FZ + VH - 0.06)], 3), 0.032, 10) for bx, by in VATS]), m['zinc'])
B.add('manifold_valves', K.merge(*[C.wheel((bx * 0.3, by * 0.3, FZ + 0.96), 0.065, 'Z', seg=24) for bx, by in VATS]), m['barrel'], 'Details')

# ---------- стойка литиевых батарей: северо-восточный угол ----------
SX, SY, SW, SD = 1.69, 1.84, 0.72, 0.42
B.add('battery_rack', K.merge(*[K.box((0.045, 0.045, 1.5), (SX + sx * (SW / 2 - 0.02), SY + sy * (SD / 2 - 0.02), 0.75)) for sx in (-1, 1) for sy in (-1, 1)],
                              *[K.box((SW, SD, 0.035), (SX, SY, z)) for z in (0.12, 0.58, 1.04)]), m['steel_z'])
B.add('battery_roof', K.box((SW + 0.12, SD + 0.14, 0.035), (SX, SY - 0.01, 1.53), r=0.01, rot=(5, 0, 0)), m['dural0'])
bats, caps, leds = [], [], []
K.HQ['bevel_seg'] = 1                                  # девять одинаковых корпусов: фаска в 1 сегмент
for z in (0.14, 0.6, 1.06):
    for k in range(3):
        x = SX - 0.215 + k * 0.215
        bats.append(K.box((0.195, SD - 0.06, 0.37), (x, SY - 0.01, z + 0.185), r=0.02))
        caps.append(K.box((0.2, SD - 0.055, 0.05), (x, SY - 0.01, z + 0.31)))
        leds.append(K.box((0.11, 0.012, 0.035), (x, SY - SD / 2 + 0.014, z + 0.2)))
K.HQ['bevel_seg'] = 2
B.add('batteries', K.merge(*bats), m['white'])
B.add('battery_bands', K.merge(*caps), m['graphite'], 'Details')
B.add('battery_leds', K.merge(*leds), m['led'], 'Details')
B.add('battery_cable', C.rtube(K2.spline([(SX - 0.2, SY - 0.1, 1.46), (SX - 0.5, SY - 0.2, 1.2), (1.18, 1.62, 0.75), (1.05, 1.45, ZR + 0.05), (0.95, 1.2, FZ + 0.03), (0.8, 1.1, FZ + 0.03)], 4), 0.028, 10), m['rubber'], 'Details')

# ---------- синяя бочка рассола с насосом: юго-западный угол ----------
QX, QY = -1.78, -1.78
B.add('barrel', C.lathe([(0.29, 0.0), (0.29, 0.3), (0.272, 0.33), (0.29, 0.36), (0.29, 0.62), (0.25, 0.71), (0.0, 0.72)], (QX, QY, 0.0), cap0=False), m['barrel'])
B.add('barrel_pump', K.merge(C.lathe([(0.06, 0.0), (0.06, 0.03), (0.035, 0.04), (0.035, 0.2), (0.07, 0.21), (0.07, 0.34), (0.0, 0.36)], (QX + 0.08, QY + 0.06, 0.72), seg=32, cap0=False)), m['graphite'])
B.add('barrel_hose', C.rtube(K2.spline([(QX + 0.1, QY + 0.06, 0.86), (QX + 0.26, QY + 0.2, 0.96), (-1.36, -1.42, 0.72), (-1.22, -1.28, ZR + 0.02), (-1.05, -1.02, FZ + VH + 0.06), (-0.98, -0.94, FZ + VH - 0.08)], 4), 0.032, 12), m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (0.25, -2.15, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.3, 4.1))
B.empty('ready', (-0.75, -1.6, 2.0))

C.finish(B, os.path.join(HERE, 'ore_incubator_2.blend'))

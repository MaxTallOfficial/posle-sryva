# Предметы P2, пакет 4а (поток 2) — старшие инструменты, контейнер art/export/items_p2a.glb (общий атлас).
# Тир виден по форме (Каталог 1.3): 2 — фабричная форма на болтах, светлая сталь, бирюзовая ткань; 2+ — усиленная
# (дол, прилив, ребро), тёмная легированная сталь с побежалостью, резина шины; 3 — облегчённая с вырезами, тёмный
# титан с отливом, рукоять-труба, оранжевый паракорд.
#   tool_axe_2        — лесной топор с вытянутым носком: полотно из листа в стальных щёках на двух болтах, клеймо
#                       кузнеца, ровное топорище-доска, бирюзовая обмотка. 0,80 м.
#   tool_axe_2p       — колун: полумесяц полотна, обух-молоток, дол вдоль полотна, рукоять в резине шины,
#                       побежалость у кромки. 0,85 м.
#   tool_axe_3        — полотно-«клюв» с тремя отверстиями облегчения, цельная рукоять-труба, паракорд. 0,90 м.
#   tool_pick_2       — двусторонняя кирка: клюв и узкое долото из проката, щёки на двух болтах. 0,90 м, голова 0,50.
#   tool_pick_2p      — голова с приливом и ребром, клюв круче, синие концы; резиновая рукоять со стальным подтоком.
#                       0,95 м, голова 0,55.
#   tool_pick_3       — титановая голова с вырезами, вольфрамовый конус на обжимном кольце, рукоять-труба. 0,95 / 0,55.
#   tool_shovel_2     — фабричная штыковая: полотно с ребром, тулейка на двух заклёпках, D-ручка из трубки,
#                       бирюзовая обмотка. 1,30 м.
#   tool_shovel_2p    — короче, заострённое полотно, широкая подножка, заточенный боковой край с побежалостью,
#                       резиновая D-ручка. 1,20 м.
#   tool_rod_2        — телескопическое удилище из стальных трубок, фабричная катушка, кольца-пропускники. 2,40 м.
#   tool_rod_2_folded — то же, сложенное до 0,90 м (на спине, back_tool).
#   bobber_2          — заводской поплавок: оранжевый верх, белый низ, антенна (акцент удочки 2; модель поплавка
#                       отдельная — Каталог 3.1).
#   tool_cutter_2p    — плазменный резак: горелка-«пистолет» с керамическим соплом и курком, толстый кабель к белому
#                       литиевому блоку (на поясе). 0,50 м + кабель.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p2a/build_items_p2a.py              (→ items_p2a.blend)
#   Blender -b art/source/items_p2a/items_p2a.blend --python art/source/items_p2a/export_items_p2a.py
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p2a.glb   (кадры)
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2a.glb kind=item \
#       roots=tool_rod_2_folded,bobber_2
#   … -- art/export/items_p2a.glb kind=item crop=auto crop_min=0.3 focus=tool_rod_2:butt,tool_cutter_2p:nozzle \
#       roots=tool_axe_2,tool_axe_2p,tool_axe_3,tool_pick_2,tool_pick_2p,tool_pick_3,tool_shovel_2,tool_shovel_2p,\
#             tool_rod_2,tool_cutter_2p
#       (обрезанный кадр длинных: голова / полотно / сопло вверху справа, удочка — хват с катушкой)
#
# Оси — lib/items_s2.py: начало — grip_r; рабочий конец −Z, конец рукояти +Z, кромка бьёт в −Y, ±X — плоские
# стороны (у лопат лицо полотна — −X, как у tools_t1).
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import geo, items_s2 as IT, items_p1 as K, items_p2 as Q, items_q as R
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco

rad = math.radians
Q.setup()
R.reset()
R.patch_round()        # круглое — 64 грани, мелочь < 1 см — 16, фаски в 2 сегмента (правило 2026-12-06)
R.patch_q_materials()  # металл и дерево тиров — с читаемым рисунком (риски, царапины, волокна)
STOW_R, BLADE_R = Q.STOW_R, Q.BLADE_R


def ellipse_mark(cy, cz, ry, rz, col, amt=1.0):
    """тёмное вытянутое пятно в плоскости YZ (дол, клеймо) — на обеих сторонах полотна"""
    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        dy = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', y, cy), ry)
        dz = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', z, cz), rz)
        d = fm(nt, 'ADD', fm(nt, 'MULTIPLY', dy, dy), fm(nt, 'MULTIPLY', dz, dz))
        return mixc(nt, maprange(nt, d, 1.0, 0.75, 0.0, amt), c, hx(col))
    return f


def stamp(cy, cz, r=0.009):
    """клеймо кузнеца: кольцо и точка (тоньше 1 см — текстурой)"""
    def f(nt, p, n, c):
        d = K.radial(nt, p, 'X', (cy, cz))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, d, r * 0.62, r * 0.72, 0.0, 1.0),
                        maprange(nt, d, r, r * 0.9, 0.0, 1.0)), c, hx('#3A3C40'))
        return mixc(nt, maprange(nt, d, r * 0.32, r * 0.22, 0.0, 1.0), c, hx('#3A3C40'))
    return f


def board_wrap(it, nd, z0, z1, w, t, m, s=0.003):
    return it.part('Wrap', Q.board(z0, z1, w + 2 * s, w + 2 * s, t + 2 * s, r=0.005), m, nd, uvw=1.0)


# ======================================================================================================
# ---------- tool_axe_2 ----------
A2Z = -0.33


def build_axe_2(off):
    it = IT.Item('tool_axe_2', off)
    Q.head_nodes(it, -0.16, A2Z, -0.05)
    m_bl = Q.steel('Axe2Blade', extra=Q.chain(Q.edge_strip('Y', -0.185, -0.168), stamp(-0.115, A2Z - 0.012)))
    m_ch = Q.dark_steel('Axe2Cheek', extra=Q.rust(0.35, 12.0, 21.0))
    m_hf = Q.wood('Axe2Haft', '#D9C19A', 0.5)
    # полотно из листа: вытянутый носок (верх, к −Z), ровные фаски
    poly = [(-0.010, A2Z - 0.036), (-0.060, A2Z - 0.046), (-0.115, A2Z - 0.068), (-0.160, A2Z - 0.098),
            (-0.176, A2Z - 0.094), (-0.182, A2Z - 0.060), (-0.186, A2Z - 0.015), (-0.184, A2Z + 0.025),
            (-0.172, A2Z + 0.056), (-0.150, A2Z + 0.064), (-0.100, A2Z + 0.050), (-0.050, A2Z + 0.040),
            (-0.010, A2Z + 0.038)]
    t_out = [0.0012 if y < -0.165 else 0.0042 for y, z in poly]
    it.part('Blade', IT.bm_slab(poly, t_out, 0.008, lambda y, z: 0.0045), m_bl, 'head', uvw=1.5, smooth=False)
    # стальные щёки: обнимают полотно и топорище, сзади сходятся в обух
    cp = [(-0.078, A2Z - 0.040), (0.040, A2Z - 0.040), (0.052, A2Z - 0.028), (0.052, A2Z + 0.030),
          (0.040, A2Z + 0.044), (-0.078, A2Z + 0.044), (-0.088, A2Z + 0.002)]
    for sx in (-1, 1):
        it.part('Cheek', K.prism(cp, 0.0032, off=sx * 0.0168), m_ch, 'head', uvw=1.2, smooth=False)
    it.part('Poll', K.box((0.030, 0.026, 0.078), 0.004, (0, 0.038, A2Z + 0.002)), m_ch, 'head', uvw=1.0)
    for z in (A2Z - 0.020, A2Z + 0.024):
        Q.bolt_pair(it, (0, -0.054, z), 'X', 0.021, r=0.0068, h=0.005)
    # топорище — ровная доска, к концу шире; бирюзовая обмотка хвата
    # круг 2: топорище — овальное фабричное с «пяткой» на конце (раньше — плоская доска, читалась как палка)
    it.part('HaftA', Q.oval_haft(-0.385, -0.16, 0.0135, 0.0205, 0.0135, 0.0205, n=3, cap1=False), m_hf, 'haft_a',
            uvw=1.0)
    it.part('HaftB', Q.oval_haft(-0.16, 0.42, 0.0135, 0.0205, 0.0140, 0.0235, n=6, cap0=False, bulge=0.18), m_hf,
            'haft_b', uvw=1.0)
    Q.wrap(it, 'haft_b', 0.20, 0.36, 0.0145, Q.cloth_wrap(), rx=0.0225 - 0.0145 + 0.0145)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.36))
    it.empty('blade', (0, -0.186, A2Z), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.08), STOW_R)
    return it


# ---------- tool_axe_2p ----------
A2PZ = -0.36


def build_axe_2p(off):
    it = IT.Item('tool_axe_2p', off)
    Q.head_nodes(it, -0.17, A2PZ, -0.04)
    m_hd = Q.alloy('Axe2pHead', Q.chain(Q.temper('Y', -0.198, -0.120),
                                        ellipse_mark(-0.090, A2PZ, 0.040, 0.010, '#1E2126', 0.9),
                                        Q.edge_strip('Y', 0.090, 0.082, '#8C9096')))
    m_hf = Q.wood('Axe2pHaft', '#8E6C4A', 0.5, tile='wood_dark_oily')
    # колун: симметричный полумесяц, толстый клин, обух-молоток
    poly = [(0.032, A2PZ - 0.040), (-0.030, A2PZ - 0.044), (-0.080, A2PZ - 0.062), (-0.130, A2PZ - 0.094),
            (-0.168, A2PZ - 0.108), (-0.188, A2PZ - 0.066), (-0.198, A2PZ), (-0.188, A2PZ + 0.066),
            (-0.168, A2PZ + 0.108), (-0.130, A2PZ + 0.094), (-0.080, A2PZ + 0.062), (-0.030, A2PZ + 0.044),
            (0.032, A2PZ + 0.040)]
    t_out = [0.0016 if y < -0.16 else (0.020 if y > -0.035 else 0.010) for y, z in poly]
    it.part('Head', IT.bm_slab(poly, t_out, 0.008, lambda y, z: 0.021 if y > -0.04 else max(
        0.006, 0.021 - (-0.04 - y) * 0.12)), m_hd, 'head', uvw=1.5, smooth=False)
    it.part('Poll', K.box((0.046, 0.060, 0.074), 0.006, (0, 0.058, A2PZ)), m_hd, 'head', uvw=1.2)
    # рукоять: овал тёмного дерева; верхняя половина — в резине шины с протектором, торец закрыт
    it.part('HaftA', Q.oval_haft(A2PZ - 0.045, -0.17, 0.0145, 0.021, n=3, cap1=False), m_hf, 'haft_a', uvw=1.0)
    it.part('HaftB', Q.oval_haft(-0.17, 0.13, 0.0145, 0.021, 0.0150, 0.022, n=3, cap0=False), m_hf, 'haft_b',
            uvw=1.0)
    it.part('Rubber', Q.oval_haft(0.10, 0.44, 0.0195, 0.0265, 0.020, 0.027, n=4, bulge=0.12), Q.rubber(),
            'haft_b', uvw=1.1)
    it.part('Wedge', K.box((0.006, 0.030, 0.006), 0.0015, (0, 0, A2PZ - 0.044)), Q.dark_steel(), 'Details', uvw=0.3)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.38))
    it.empty('blade', (0, -0.198, A2PZ), BLADE_R)
    it.empty('stow', (-0.03, 0.0, -0.10), STOW_R)
    return it


# ---------- tool_axe_3 ----------
A3Z = -0.36
TI_R = 0.0165           # рукоять-труба


def ti_haft(it, z0, zb, z1, m_tube, m_end, top_cap=True):
    """титановая труба-рукоять: haft_a (z0…zb), haft_b (zb…z1), торцевая пробка графита на z1"""
    it.part('HaftA', Q.cyl(TI_R, z0, zb, seg=10, cap1=False), m_tube, 'haft_a', uvw=1.0)
    it.part('HaftB', Q.cyl(TI_R, zb, z1, seg=10, cap0=False), m_tube, 'haft_b', uvw=1.0)
    if top_cap:
        it.part('EndCap', Q.lathe_at([(0.0, z1 + 0.018), (TI_R * 0.8, z1 + 0.016), (TI_R + 0.003, z1 + 0.008),
                                      (TI_R + 0.003, z1 - 0.010), (TI_R, z1 - 0.012)], seg=10, cap1=False),
                m_end, 'haft_b', uvw=0.6)


def build_axe_3(off):
    it = IT.Item('tool_axe_3', off)
    Q.head_nodes(it, -0.18, A3Z, -0.06)
    m_ti = Q.titanium('Axe3Ti', Q.edge_strip('Y', -0.205, -0.190, '#B9BCC8'))
    m_gr = Q.graphite()
    outer = [(0.020, A3Z - 0.050), (-0.040, A3Z - 0.052), (-0.100, A3Z - 0.072), (-0.160, A3Z - 0.104),
             (-0.212, A3Z - 0.124), (-0.205, A3Z - 0.086), (-0.196, A3Z - 0.034), (-0.192, A3Z + 0.020),
             (-0.178, A3Z + 0.062), (-0.150, A3Z + 0.090), (-0.120, A3Z + 0.080), (-0.080, A3Z + 0.056),
             (-0.030, A3Z + 0.046), (0.022, A3Z + 0.046), (0.052, A3Z + 0.030), (0.064, A3Z), (0.052, A3Z - 0.034)]
    holes = [Q.circle(-0.058, A3Z - 0.004, 0.011, 8), Q.circle(-0.098, A3Z + 0.000, 0.015, 10),
             Q.circle(-0.146, A3Z + 0.002, 0.019, 12)]
    it.part('Blade', Q.prism_holes(outer, holes, 0.0062), m_ti, 'head', uvw=1.5, smooth=False)
    it.part('Collar', Q.cyl(0.024, A3Z - 0.054, A3Z + 0.050, seg=10), m_ti, 'head', uvw=1.0)
    for z in (A3Z - 0.030, A3Z + 0.026):
        Q.hexbolt(it, (0.0, 0.026, z), 'Y', r=0.0055, h=0.006)
    ti_haft(it, A3Z + 0.04, -0.18, 0.45, Q.titanium('TiTube'), m_gr)
    Q.wrap(it, 'haft_b', 0.13, 0.43, TI_R, Q.paracord())
    Q.wrap(it, 'haft_a', A3Z + 0.06, A3Z + 0.13, TI_R, Q.paracord(), name='WrapNeck')
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.38))
    it.empty('blade', (0, -0.198, A3Z - 0.02), BLADE_R)
    it.empty('stow', (-0.03, 0.0, -0.10), STOW_R)
    return it


# ======================================================================================================
# ---------- tool_pick_2 ----------
P2Z = -0.40


def pick_bar(y0, y1, z0, bend, w0, w1, h0, h1, n=7, seg=4):
    """брус головы кирки от y0 к y1: изгиб к рукояти bend (по +Z) к концу, ширина по X w, высота по Z h"""
    pts, rx, rz = [], [], []
    for i in range(n):
        t = i / (n - 1)
        pts.append((0, y0 + (y1 - y0) * t, z0 + bend * t * t))
        rx.append(w0 + (w1 - w0) * t)
        rz.append(h0 + (h1 - h0) * t)
    return IT.bm_sweep(pts, rx, rz, seg=seg, up=(1, 0, 0), phase=0.5)


def build_pick_2(off):
    it = IT.Item('tool_pick_2', off)
    Q.head_nodes(it, -0.20, P2Z)
    m_hd = Q.steel('Pick2Head', extra=Q.edge_strip('absY', 0.25, 0.22, '#D6D8D4', 0.8))
    m_ch = Q.dark_steel('Pick2Cheek', extra=Q.rust(0.35, 12.0, 23.0))
    m_hf = Q.wood('Pick2Haft', '#D6BC92', 0.55)
    it.part('Beak', pick_bar(-0.028, -0.250, P2Z, 0.040, 0.014, 0.0025, 0.016, 0.0025), m_hd, 'head', uvw=1.3,
            smooth=False)
    it.part('Chisel', pick_bar(0.028, 0.240, P2Z, 0.030, 0.014, 0.013, 0.016, 0.0028), m_hd, 'head', uvw=1.3,
            smooth=False)
    it.part('Eye', K.box((0.034, 0.060, 0.036), 0.004, (0, 0, P2Z)), m_hd, 'head', uvw=1.0)
    # щёки — две пластины по бокам рукояти, на двух болтах
    for sx in (-1, 1):
        it.part('Cheek', K.box((0.005, 0.044, 0.120), 0.0015, (sx * 0.0195, 0, P2Z + 0.050)), m_ch, 'head', uvw=1.0)
    for z in (P2Z + 0.040, P2Z + 0.090):
        Q.bolt_pair(it, (0, 0, z), 'X', 0.024, r=0.0062, h=0.005)
    it.part('HaftA', Q.oval_haft(P2Z - 0.02, -0.20, 0.0168, 0.021, n=3, cap1=False), m_hf, 'haft_a', uvw=1.0)
    it.part('HaftB', Q.oval_haft(-0.20, 0.47, 0.0168, 0.021, 0.018, 0.0225, n=4, cap0=False, bulge=0.1), m_hf,
            'haft_b', uvw=1.0)
    Q.wrap(it, 'haft_b', 0.24, 0.44, 0.0225, Q.cloth_wrap(), rx=0.018)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.42))
    it.empty('tip', (0, -0.252, P2Z + 0.040), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.10), STOW_R)
    return it


# ---------- tool_pick_2p ----------
P2PZ = -0.43


def build_pick_2p(off):
    it = IT.Item('tool_pick_2p', off)
    Q.head_nodes(it, -0.22, P2PZ)
    m_hd = Q.alloy('Pick2pHead', Q.temper('absY', 0.275, 0.17))
    m_st = Q.alloy('Pick2pSteel')
    it.part('Beak', pick_bar(-0.030, -0.272, P2PZ, 0.085, 0.017, 0.003, 0.019, 0.003, n=8), m_hd, 'head', uvw=1.3,
            smooth=False)
    it.part('Adze', pick_bar(0.030, 0.255, P2PZ, 0.045, 0.017, 0.024, 0.019, 0.0030, n=7), m_hd, 'head', uvw=1.3,
            smooth=False)
    # прилив посередине: толстая втулка-бочка, сверху ребро жёсткости вдоль головы
    it.part('Boss', Q.lathe_at([(0.024, P2PZ + 0.040), (0.031, P2PZ + 0.020), (0.032, P2PZ - 0.012),
                                (0.026, P2PZ - 0.034), (0.0, P2PZ - 0.036)], seg=10, cap0=True), m_hd, 'head', uvw=1.1)
    rib = [(0, y, P2PZ - 0.019 + 0.020 * (y / 0.16) ** 2) for y in (-0.16, -0.08, 0.0, 0.08, 0.15)]
    it.part('Rib', K.tube(rib, 0.0045, [0.007, 0.010, 0.012, 0.010, 0.007], seg=4, up=(1, 0, 0)), m_hd, 'head',
            uvw=1.0)
    # рукоять: стальная труба, резина шины от середины до конца, стальной подток
    it.part('HaftA', Q.cyl(0.0155, P2PZ + 0.03, -0.22, seg=10, cap1=False), m_st, 'haft_a', uvw=1.0)
    it.part('HaftB', Q.cyl(0.0155, -0.22, -0.20, seg=10, cap0=False, cap1=False), m_st, 'haft_b', uvw=0.6)
    it.part('Rubber', Q.lathe_at([(0.0155, -0.21), (0.0205, -0.195), (0.0215, 0.20), (0.0225, 0.42),
                                  (0.0205, 0.44)], seg=10, cap0=False, cap1=True), Q.rubber(), 'haft_b', uvw=1.1)
    it.part('Ferrule', Q.lathe_at([(0.0215, 0.432), (0.0235, 0.440), (0.0225, 0.472), (0.012, 0.484),
                                   (0.0, 0.486)], seg=10, cap0=True), m_st, 'haft_b', uvw=0.6)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.40))
    it.empty('tip', (0, -0.274, P2PZ + 0.085), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.10), STOW_R)
    return it


# ---------- tool_pick_3 ----------
P3Z = -0.43


def build_pick_3(off):
    it = IT.Item('tool_pick_3', off)
    Q.head_nodes(it, -0.22, P3Z)
    m_ti = Q.titanium('Pick3Ti', base='#4C5060', seed=7.0)
    # плоская голова-пластина с вырезами: клюв (−Y) изогнут к рукояти, сзади — широкое тесло
    outer = [(0.030, P3Z - 0.030), (-0.060, P3Z - 0.030), (-0.130, P3Z - 0.018), (-0.190, P3Z + 0.006),
             (-0.232, P3Z + 0.034), (-0.236, P3Z + 0.052), (-0.224, P3Z + 0.054), (-0.180, P3Z + 0.030),
             (-0.120, P3Z + 0.018), (-0.060, P3Z + 0.022), (-0.024, P3Z + 0.034), (0.024, P3Z + 0.034),
             (0.080, P3Z + 0.020), (0.160, P3Z + 0.022), (0.226, P3Z + 0.040), (0.240, P3Z + 0.030),
             (0.238, P3Z - 0.010), (0.160, P3Z - 0.022), (0.090, P3Z - 0.032)]
    holes = [Q.circle(-0.072, P3Z - 0.004, 0.0135, 9, 1.4, 1.0), Q.circle(-0.142, P3Z + 0.004, 0.0105, 8, 1.5, 1.0),
             Q.circle(0.105, P3Z - 0.004, 0.012, 9, 1.6, 1.0)]
    it.part('Head', Q.prism_holes(outer, holes, 0.0085), m_ti, 'head', uvw=1.5, smooth=False)
    it.part('Collar', Q.cyl(0.025, P3Z - 0.036, P3Z + 0.058, seg=10), m_ti, 'head', uvw=1.0)
    # вольфрамовый конус на обжимном кольце — продолжает клюв
    d = Vector((-0.86, 0, 0.51)).normalized()
    base = Vector((0, -0.226, P3Z + 0.044))
    cone = Q.lathe_at([(0.0105, 0.0), (0.0105, 0.012), (0.0, 0.058)], axis='Z', seg=8)
    Mx = Matrix.Translation(base) @ d.to_track_quat('Z', 'X').to_matrix().to_4x4()
    it.part('WTip', IT.xf(cone, Mx), Q.tungsten(), 'head', uvw=0.8)
    it.part('Crimp', IT.xf(Q.lathe_at([(0.0128, -0.004), (0.0135, 0.0), (0.0135, 0.008), (0.0115, 0.012)],
                                      seg=8, cap0=False, cap1=False), Mx), Q.titanium('TiTube'), 'head', uvw=0.5)
    ti_haft(it, P3Z + 0.05, -0.22, 0.48, Q.titanium('TiTube'), Q.graphite())
    Q.wrap(it, 'haft_b', 0.20, 0.46, TI_R, Q.paracord())
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.42))
    tp = base + d * 0.058
    it.empty('tip', tuple(tp), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.10), STOW_R)
    return it


# ======================================================================================================
# ---------- лопаты ----------
def d_handle(it, m_loop, m_bar, zt=0.0, w=0.056, drop=0.11, r=0.0085, bar_r=0.0145, bar_m_wrap=True):
    """D-ручка: петля из трубки (в плоскости XZ, как Т-ручка tools_t1) и перекладина-хват"""
    pts = [(0, 0, zt - drop), (-w * 0.6, 0, zt - drop * 0.62), (-w, 0, zt - drop * 0.2), (-w, 0, zt),
           (w, 0, zt), (w, 0, zt - drop * 0.2), (w * 0.6, 0, zt - drop * 0.62), (0, 0, zt - drop)]
    it.part('DLoop', K.tube(pts, r, seg=8, up=(0, 1, 0)), m_loop, 'haft_b', uvw=0.9)
    it.part('DBar', Q.cyl(bar_r, -w + 0.004, w - 0.004, axis='X', seg=10, at=(0, 0, zt)), m_bar, 'haft_b', uvw=0.8)


def spade_blade(zt, half_w, length, tip_l, t=0.0026, pointed=False):
    if pointed:
        poly = [(half_w, zt), (half_w * 1.02, zt - length * 0.30), (half_w * 0.86, zt - length * 0.62),
                (half_w * 0.42, zt - length * 0.88), (0.0, zt - length), (-half_w * 0.42, zt - length * 0.88),
                (-half_w * 0.86, zt - length * 0.62), (-half_w * 1.02, zt - length * 0.30), (-half_w, zt)]
    else:
        poly = [(half_w, zt), (half_w * 1.04, zt - length * 0.32), (half_w, zt - length * 0.64),
                (half_w * 0.72, zt - length * 0.84), (0.0, zt - length), (-half_w * 0.72, zt - length * 0.84),
                (-half_w, zt - length * 0.64), (-half_w * 1.04, zt - length * 0.32), (-half_w, zt)]
    bm = IT.bm_slab(poly, t * 0.8, 0.006, lambda y, z: t)
    for v in bm.verts:                                     # выгиб: середина вперёд (−X), края назад
        yy = v.co.y / half_w
        v.co.x += 0.010 * yy * yy - 0.004
    return bm


S2T = -0.93


def build_shovel_2(off):
    it = IT.Item('tool_shovel_2', off)
    it.node('haft_b', (0, 0, 0))
    it.node('haft_a', (0, 0, -0.62))
    it.node('head', (0, 0, S2T))
    it.node('Details')
    m_bl = Q.steel('Shovel2Blade', extra=Q.edge_strip('-Z', -(S2T - 0.37), -(S2T - 0.33), '#D2D4D0', 0.8))
    m_sk = Q.dark_steel('Shovel2Socket', extra=Q.rust(0.3, 12.0, 25.0))
    m_hf = Q.wood('Shovel2Shaft', '#D8C29C', 0.6)
    d_handle(it, m_sk, Q.cloth_wrap('WrapTurqX', axis='X', pitch=0.012))
    it.part('ShaftB', Q.cyl(0.0205, -0.62, -0.10, seg=10, cap0=False), m_hf, 'haft_b', uvw=1.0)
    it.part('ShaftA', Q.cyl(0.0205, S2T + 0.05, -0.62, seg=10, cap1=False), m_hf, 'haft_a', uvw=1.0)
    it.part('Ferrule', Q.cyl(0.0225, -0.135, -0.085, seg=10), m_sk, 'haft_b', uvw=0.5)
    # тулейка: трубка, книзу сплющенная, на двух заклёпках
    it.part('Socket', IT.bm_sweep([(0, 0, S2T + 0.13), (0, 0, S2T + 0.02), (0, 0, S2T - 0.06)],
                                  [0.025, 0.025, 0.010], [0.025, 0.025, 0.034], seg=10, up=(0, 1, 0), cap0=False),
            m_sk, 'head', uvw=1.1)
    for z in (S2T + 0.10, S2T + 0.05):
        it.part('Rivet', Q.cyl(0.0058, -0.030, 0.030, axis='X', seg=16, at=(0, 0, z)), Q.dark_steel('BoltSteel',
                                                                                                    '#5C6064'),
                'Details', uvw=0.4)
    it.part('Blade', spade_blade(S2T, 0.112, 0.37, 0.1), m_bl, 'head', uvw=1.5, smooth=False)
    # ребро жёсткости по центру лица полотна (−X)
    it.part('Rib', K.tube([(-0.006, 0, S2T - 0.02), (-0.010, 0, S2T - 0.14), (-0.006, 0, S2T - 0.27)],
                          [0.006, 0.0055, 0.003], [0.009, 0.008, 0.004], seg=6, up=(1, 0, 0)), m_bl, 'head', uvw=0.8)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, -0.40))
    it.empty('blade', (0, 0, S2T - 0.37), (rad(90), 0, 0))
    it.empty('step', (0, 0.075, S2T + 0.003), (rad(-90), 0, rad(-90)))
    it.empty('stow', (-0.025, 0.0, -0.60), STOW_R)
    return it


S2PT = -0.82


def build_shovel_2p(off):
    it = IT.Item('tool_shovel_2p', off)
    it.node('haft_b', (0, 0, 0))
    it.node('haft_a', (0, 0, -0.52))
    it.node('head', (0, 0, S2PT))
    it.node('Details')
    L = 0.36
    m_bl = Q.alloy('Shovel2pBlade', Q.chain(Q.temper('-Y', 0.122, 0.085), Q.temper('-Z', -(S2PT - L), -(S2PT - L + 0.05),
                                                                                    bright=False)))
    m_st = Q.alloy('Shovel2pSteel', base='#43474E', seed=13.0)
    m_hf = Q.wood('Shovel2pShaft', '#B08E66', 0.6, tile='wood_dark_oily')
    d_handle(it, Q.rubber('RubberX', axis='X', pitch=0.02), Q.rubber('RubberX', axis='X', pitch=0.02), r=0.011,
             bar_r=0.017)
    it.part('ShaftB', Q.cyl(0.0205, -0.52, -0.10, seg=10, cap0=False), m_hf, 'haft_b', uvw=1.0)
    it.part('ShaftA', Q.cyl(0.0205, S2PT + 0.05, -0.52, seg=10, cap1=False), m_hf, 'haft_a', uvw=1.0)
    it.part('Socket', IT.bm_sweep([(0, 0, S2PT + 0.13), (0, 0, S2PT + 0.02), (0, 0, S2PT - 0.06)],
                                  [0.025, 0.025, 0.010], [0.025, 0.025, 0.034], seg=10, up=(0, 1, 0), cap0=False),
            m_st, 'head', uvw=1.1)
    for z in (S2PT + 0.10, S2PT + 0.05):
        it.part('Rivet', Q.cyl(0.0058, -0.030, 0.030, axis='X', seg=16, at=(0, 0, z)),
                Q.dark_steel('BoltSteel', '#5C6064'), 'Details', uvw=0.4)
    it.part('Blade', spade_blade(S2PT, 0.118, L, 0.1, pointed=True), m_bl, 'head', uvw=1.5, smooth=False)
    # широкая подножка: загнутая назад (+X) полка по верхнему краю полотна, с обеих сторон тулейки
    for sy in (-1, 1):
        it.part('Step', K.box((0.034, 0.088, 0.006), 0.002, (0.014, sy * 0.072, S2PT + 0.002)), m_st, 'head',
                uvw=0.8)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, -0.38))
    it.empty('blade', (0, 0, S2PT - L), (rad(90), 0, 0))
    it.empty('step', (0.016, 0.075, S2PT + 0.006), (rad(-90), 0, rad(-90)))
    it.empty('stow', (-0.025, 0.0, -0.52), STOW_R)
    return it


# ======================================================================================================
# ---------- tool_rod_2 / tool_rod_2_folded / bobber_2 ----------
RD2_SEC = [(0.26, -0.40, 0.0125), (-0.40, -0.92, 0.0098), (-0.92, -1.42, 0.0076), (-1.42, -1.84, 0.0058),
           (-1.84, -2.14, 0.0042)]       # колена: (от, до, радиус)
RD2_REEL = (0.0, 0.0, 0.10)


def rod_handle(it, nd, m_grip, m_steel, m_dark, m_seat):
    it.part('Grip', Q.lathe_at([(0.0125, 0.26), (0.020, 0.25), (0.021, 0.16), (0.0185, 0.14), (0.0125, 0.135)],
                               seg=10, cap0=True, cap1=False), m_grip, nd, uvw=1.0)
    it.part('ForeGrip', Q.lathe_at([(0.0125, 0.045), (0.0175, 0.035), (0.0180, -0.06), (0.0135, -0.075)], seg=10,
                                   cap0=False, cap1=False), m_grip, nd, uvw=1.0)
    it.part('ReelSeat', Q.cyl(0.0150, 0.045, 0.135, seg=10, cap0=False, cap1=False), m_seat, nd, uvw=0.8)


def spinning_reel(it, nd, m_body, m_spool, m_steel):
    """безынерционная катушка под удилищем (+Y): лапка, корпус, шпуля с леской, ручка"""
    cy, cz = 0.075, 0.09
    it.part('ReelFoot', K.box((0.012, 0.050, 0.040), 0.004, (0, 0.035, cz)), m_body, nd, uvw=0.6)
    it.part('ReelBody', Q.lathe_at([(0.0, -0.030), (0.026, -0.026), (0.030, 0.0), (0.026, 0.020), (0.0, 0.024)],
                                   axis='Z', seg=10, at=(0, cy, 0)), m_body, nd, uvw=1.0)
    it.parts[-1].data.transform(Matrix.Translation((0, 0, cz)))
    it.part('Spool', Q.lathe_at([(0.0, -0.068), (0.024, -0.066), (0.024, -0.062), (0.020, -0.058), (0.020, -0.036),
                                 (0.025, -0.032), (0.025, -0.028), (0.0, -0.026)], axis='Z', seg=12,
                                at=(0, cy, 0)), m_spool, 'reel', uvw=1.0)
    it.parts[-1].data.transform(Matrix.Translation((0, 0, cz)))
    it.part('Crank', K.tube([(0.030, cy, cz + 0.004), (0.050, cy, cz + 0.004), (0.054, cy + 0.030, cz + 0.004)],
                            0.0035, seg=5, up=(0, 0, 1)), m_steel, 'reel', uvw=0.4)
    it.part('Knob', Q.cyl(0.0065, -0.012, 0.012, axis='X', seg=8, at=(0, cy + 0.032, cz + 0.004)), m_body, 'reel',
            uvw=0.3)
    it.parts[-1].data.transform(Matrix.Translation((0.062, 0, 0)))


def spool_build(nt, g):
    p = texco(nt, None).outputs['Object']
    r = K.radial(nt, p, 'Z', (0.0, 0.075))
    c = mixc(nt, maprange(nt, r, 0.0215, 0.0225, 0.0, 1.0), hx('#E8E2D0'), hx('#2C2F34'))
    return mixc(nt, K.band(nt, sepxyz(nt, p)[2], 0.050, 0.054, 0.001), c, hx('#1FA79B'))


def build_rod_2(off):
    it = IT.Item('tool_rod_2', off)
    it.node('Body')
    it.node('reel', (0, 0.075, 0.09))
    par = None
    prev = 0.0
    for k in range(4):
        zb = RD2_SEC[k][1]
        it.node('rod_%d' % (k + 1), (0, 0, zb - prev), parent=par)
        par, prev = 'rod_%d' % (k + 1), zb
    it.node('Details')
    m_st = Q.steel('RodSteel', '#C0C4C6', gloss=0.6)
    m_dk = Q.dark_steel('ReelDark', '#2E3135')
    m_gr = Q.metal('RodGrip', '#3A3C40', tile='rubber_black', sat=0.1, gloss=0.15, width=0.1)
    rod_handle(it, 'Body', m_gr, m_st, m_dk, m_dk)
    spinning_reel(it, 'Body', m_dk, Q._cache('RodSpool', lambda: K.own('RodSpool', spool_build, gloss=0.3)), m_st)
    nodes = ['Body', 'rod_1', 'rod_2', 'rod_3', 'rod_4']
    for k, (z0, z1, r) in enumerate(RD2_SEC):
        z0 = min(z0, -0.075) if k == 0 else z0
        it.part('Sec%d' % k, Q.cyl(r, z0, z1, seg=8 if k < 3 else 6, cap0=(k == 0), cap1=(k == 4)), m_st, nodes[k],
                uvw=0.9)
        if k > 0:            # утолщение-замок колена
            it.part('Joint', Q.cyl(RD2_SEC[k - 1][2] + 0.0015, z0 + 0.012, z0 - 0.014, seg=8), m_dk, nodes[k],
                    uvw=0.4)
    # кольца-пропускники на ножках (под удилищем, +Y — со стороны катушки)
    for k, (zr, rr) in enumerate(((-0.30, 0.016), (-0.80, 0.012), (-1.30, 0.010), (-1.75, 0.008), (-2.08, 0.007))):
        r0 = RD2_SEC[k][2]
        nd = nodes[k]
        it.part('Guide', K.ring(rr, 0.0018, 8, 3, (0, r0 + rr + 0.010, zr), Matrix.Rotation(rad(90), 4, 'X')),
                m_st, nd, uvw=0.2)
        it.part('GuideFoot', K.box((0.004, 0.012, 0.016), 0.0012, (0, r0 + 0.005, zr)), m_dk, nd, uvw=0.2)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.20))
    it.empty('tip', (0, 0, RD2_SEC[-1][1]), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.80), STOW_R)
    return it


def build_rod_2_folded(off):
    it = IT.Item('tool_rod_2_folded', off)
    it.node('Body')
    it.node('reel', (0, 0.075, 0.09))
    it.node('Details')
    m_st = Q.steel('RodSteel', '#C0C4C6', gloss=0.6)
    m_dk = Q.dark_steel('ReelDark', '#2E3135')
    m_gr = Q.metal('RodGrip', '#3A3C40', tile='rubber_black', sat=0.1, gloss=0.15, width=0.1)
    rod_handle(it, 'Body', m_gr, m_st, m_dk, m_dk)
    spinning_reel(it, 'Body', m_dk, Q._C['RodSpool'], m_st)
    zf = -0.62               # колена вдвинуты в комель: видны только их торцы-замки и кончик
    it.part('Sec0', Q.cyl(RD2_SEC[0][2], -0.075, zf, seg=8, cap0=False), m_st, 'Body', uvw=0.9)
    for k in range(1, 5):
        z = zf - 0.012 * k
        it.part('Joint', Q.cyl(RD2_SEC[k - 1][2] + 0.0012, z + 0.012, z - 0.004, seg=8), m_dk, 'Body', uvw=0.3)
    it.part('Tip', Q.cyl(RD2_SEC[4][2], zf - 0.064, zf - 0.006, seg=6), m_st, 'Body', uvw=0.3)
    it.part('Guide', K.ring(0.016, 0.0018, 10, 3, (0, RD2_SEC[0][2] + 0.026, -0.30), Matrix.Rotation(rad(90), 4, 'X')),
            m_st, 'Body', uvw=0.2)
    it.part('GuideFoot', K.box((0.004, 0.012, 0.016), 0.0012, (0, RD2_SEC[0][2] + 0.005, -0.30)), m_dk, 'Body',
            uvw=0.2)
    it.empty('grip_r', (0, 0, 0))
    it.empty('stow', (-0.025, 0.0, -0.20), STOW_R)
    return it


def build_bobber_2(off):
    it = IT.Item('bobber_2', off)
    it.node('Body')
    it.node('Details')
    m_or = Q.plastic('BobberOrange', '#F07A1E', seed=31.0, gloss=0.6)
    m_wh = Q.plastic('BobberWhite', '#ECEAE2', seed=32.0, gloss=0.6)
    # веретено: низ белый (в воде), верх оранжевый; антенна; ушко снизу
    prof_lo = [(0.0, -0.075), (0.006, -0.070), (0.016, -0.040), (0.020, -0.012), (0.020, 0.0)]
    prof_hi = [(0.020, 0.0), (0.018, 0.016), (0.011, 0.034), (0.0045, 0.044), (0.0, 0.046)]
    it.part('Low', Q.lathe_at(prof_lo, seg=10, cap1=False), m_wh, 'Body', uvw=0.8)
    it.part('High', Q.lathe_at(prof_hi, seg=10, cap0=False), m_or, 'Body', uvw=0.8)
    it.part('Antenna', Q.cyl(0.0032, 0.044, 0.098, seg=6), m_or, 'Body', uvw=0.4)
    it.part('Eye', K.ring(0.0055, 0.0014, 8, 3, (0, 0, -0.081), Matrix.Rotation(rad(90), 4, 'X')),
            Q.dark_steel(), 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, 0))
    it.empty('line', (0, 0, 0.098))
    return it


# ======================================================================================================
# ---------- tool_cutter_2p ----------
# Горелка плазменного резака — «пистолет»: рукоять у начала (по Z), ствол горелки вперёд-вниз к −Z с изгибом к −Y,
# на конце керамическое сопло (дуга — свечение кольца), курок спереди рукояти. Сзади из рукояти выходит толстый
# кабель — петлёй к белому литиевому блоку (узел battery — на поясе, ставит игра).
CU_NZ = Vector((0, -0.066, -0.337))


def cut_glow_mask(nt, p):
    return maprange(nt, sepxyz(nt, p)[2], CU_NZ.z + 0.012, CU_NZ.z + 0.004, 0.0, 1.0)


def build_cutter_2p(off):
    it = IT.Item('tool_cutter_2p', off)
    it.node('Body')
    it.node('cable', (0, 0.012, 0.11))
    it.node('battery', (0.10, 0.10, 0.35))
    it.node('Details')
    m_gr = Q.graphite('CutterGrip', '#2D3034')
    m_al = Q.alloy("CutterBody", base="#5A606A", seed=41.0)
    m_cer = Q.plastic('Ceramic', '#E6DFCF', seed=42.0, tile='plaster_limewash', gloss=0.2,
                      extra=Q.spots('#6E6A62', 0.6, 30.0, 42.0, 0.62))
    m_bat = Q.plastic('LithiumWhite', '#E9E8E2', seed=43.0, gloss=0.5)
    m_cab = Q.metal('CutterCable', '#26282B', tile='rubber_black', sat=0.1, gloss=0.2, width=0.08)
    m_arc = Q.glow('CutterArc', off='#3E4A52', on='#A6DCF5', k=0.55, mask=cut_glow_mask)
    # рукоять-«пистолет»: наклонная, торцом к +Y; ствол горелки впереди неё (−Y), вдоль −Z
    it.part('Grip', K.tube([(0, -0.050, -0.028), (0, 0.0, -0.002), (0, 0.052, 0.026)], [0.017, 0.018, 0.019],
                           [0.023, 0.024, 0.025], seg=10, up=(1, 0, 0)), m_gr, 'Body', uvw=1.0)
    BY = -0.066
    it.part('Barrel', Q.lathe_at([(0.0, 0.075), (0.020, 0.074), (0.027, 0.062), (0.027, -0.020), (0.022, -0.060),
                                  (0.019, -0.200), (0.017, -0.262)], seg=12, at=(0, BY, 0), cap1=False),
            m_al, 'Body', uvw=1.1)
    it.part('Collar', Q.cyl(0.030, -0.030, 0.006, seg=12, at=(0, BY, 0)), m_gr, 'Body', uvw=0.5)
    # керамическое сопло (крупное, светлое) и кончик-электрод со свечением дуги
    it.part('Nozzle', Q.lathe_at([(0.017, -0.258), (0.0245, -0.268), (0.0235, -0.300), (0.0125, -0.330)], seg=12,
                                 at=(0, BY, 0), cap0=False, cap1=False), m_cer, 'Body', uvw=0.9)
    it.part('Tip', Q.lathe_at([(0.0125, -0.330), (0.0080, -0.336), (0.0, -0.337)], seg=8, at=(0, BY, 0),
                              cap0=False), m_arc, 'Body', uvw=0.4)
    # курок и скоба (между рукоятью и стволом)
    it.part('Trigger', K.tube([(0, -0.040, -0.040), (0, -0.026, -0.052), (0, -0.010, -0.048)], 0.0060, 0.0045, seg=4,
                              up=(1, 0, 0)), Q.dark_steel(), 'Details', uvw=0.3)
    it.part('Guard', K.tube([(0, -0.046, -0.030), (0, -0.030, -0.074), (0, 0.004, -0.070), (0, 0.020, -0.034)],
                            0.004, 0.003, seg=4, up=(1, 0, 0)), Q.dark_steel(), 'Details', uvw=0.3)
    # кабель: толстый, из торца рукояти петлёй к блоку
    cp = [(0, 0.056, 0.030), (0, 0.090, 0.060), (0.010, 0.110, 0.130), (0.040, 0.110, 0.200), (0.075, 0.104, 0.250),
          (0.096, 0.100, 0.300)]
    it.part('Cable', K.tube(cp, 0.0105, seg=8, up=(1, 0, 0)), m_cab, 'cable', uvw=1.0)
    it.part('Boot', K.tube([(0, 0.040, 0.020), (0, 0.068, 0.040)], 0.0150, seg=10, up=(1, 0, 0)), m_cab, 'Body',
            uvw=0.5)
    # литиевый блок на поясе: белый корпус из дрона, полоска заряда, клипса
    bc = Vector((0.10, 0.10, 0.375))
    it.part('Block', K.box((0.120, 0.050, 0.150), 0.012, tuple(bc)), m_bat, 'battery', uvw=1.2)
    it.part('Clip', K.box((0.050, 0.012, 0.090), 0.004, tuple(bc + Vector((0, 0.031, 0.0)))), m_gr, 'battery',
            uvw=0.6)
    m_led = Q.glow('ChargeStrip', off='#33403F', on='#A6DCF5', k=0.5)
    it.part('Charge', K.box((0.012, 0.006, 0.090), 0.002, tuple(bc + Vector((0.034, -0.026, 0.0)))), m_led,
            'battery', uvw=0.4)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0.0, 0.100, 0.110))
    it.empty('nozzle', tuple(CU_NZ), (0.0, math.pi, 0.0))
    it.empty('stow', (-0.03, 0.0, -0.10), STOW_R)
    return it


# ======================================================================================================
BUILDERS = {'tool_axe_2': build_axe_2, 'tool_axe_2p': build_axe_2p, 'tool_axe_3': build_axe_3,
            'tool_pick_2': build_pick_2, 'tool_pick_2p': build_pick_2p, 'tool_pick_3': build_pick_3,
            'tool_shovel_2': build_shovel_2, 'tool_shovel_2p': build_shovel_2p, 'tool_rod_2': build_rod_2,
            'tool_rod_2_folded': build_rod_2_folded, 'bobber_2': build_bobber_2, 'tool_cutter_2p': build_cutter_2p}
ORDER = list(BUILDERS)
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((1.5 * k, 0.0, 0.0))
Q.finish(HERE, 'items_p2a', ORDER)

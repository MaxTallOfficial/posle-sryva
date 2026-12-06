# Инструменты и холодное оружие героя тира 0 (найденное) и 1 (самодельное) — поток 2, один контейнер
# art/export/tools_t1.glb с общим атласом (Каталог 3.1, 3.2; ТЗ 5):
#   tool_axe_rusty — ржавый топор (тир 0, найден у ворот): плотницкий топор с узким полотном, трещина топорища
#                    замотана синей изолентой. 0,72 м. Износ «заброшенное».
#   tool_axe_1     — топор тир 1: широкое полотно с «бородой» из автомобильной рессоры (дыра под центровой болт
#                    рессоры), сварной обух со швами, топорище из доски, обмотка медной проволокой. 0,8 м.
#   tool_pick_1    — кирка тир 1 (кайло): клюв и плоское тесло, голова из кованой полосы на сварке, рукоять из
#                    бруска, хомут выкрашен в жёлтый. 0,9 м, голова 0,5 м.
#   tool_shovel_1  — лопата тир 1: штыковое полотно вырезано из дорожного знака (сквозь ржавчину — синяя краска
#                    и белые полосы), трубка-тулейка на заклёпках, черенок-жердь с Т-ручкой. 1,3 м.
#   wpn_pipe       — труба: водопроводная стальная труба с чугунным угольником на конце, видна резьба; рукоять —
#                    жёлтая изолента поверх тряпки. 0,75 м.
# Силуэты (Каталог 3.1): топоры — короткая рукоять с полотном вбок (ржавый — узкое прямое полотно, тир 1 —
# широкое с крюком бороды и квадратным обухом); кирка — Т с длинной головой; лопата — самая длинная, с полотном
# и Т-ручкой; труба — палка с «молотком» угольника.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/tools_t1/build_tools_t1.py                (→ tools_t1.blend)
#   Blender -b art/source/tools_t1/tools_t1.blend --python art/source/tools_t1/export_tools_t1.py
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/tools_t1.glb   (кадры)
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/tools_t1.glb crop=auto  (значки, обрезанный кадр)
#
# Оси (как у tools_hero.glb — lib/items_s2.py): начало — grip_r; рабочий конец — −Z Blender (−Y glTF), конец
# рукояти — +Z; куда бьёт кромка — −Y Blender (+Z glTF); ±X — плоские стороны (у лопаты лицо полотна — −X).
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler

for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, geo, look, look_s2, items_s2 as IT, items_q as R
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz, vm, put, S
from lib.toon import toon_mat, worn

rad = math.radians
look_s2.install()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
toon.get_toon()
toon.set_space(None)
R.patch_round()        # круглое — 64 грани, мелочь < 1 см — 16, фаски в 2 сегмента (правило 2026-12-06)
MUD = hx('#5E5843')
SPEC = {}


def gen(base, tile, sat=0.3, width=0.3, k=1.0, **kw):
    d = dict(kind='gen', tile=tile, width=width, sat=sat, base=base, k=k, keep=(0.06, 0.06), cav=0.45, edge=0.25,
             bump=0.6, cav_d=0.006, edge_r=0.0015, contrast=1.8)      # круг 2: рисунок фактуры ярче
    d.update(kw)
    return d


def M(name, spec=None, **kw):
    if spec is not None:
        SPEC[name] = spec
        look.set_model(SPEC)
    return toon_mat(name, **kw)


def wood_spec(base, length=0.45, sat=0.5, tile='wood_bleached', **kw):
    return gen(base, tile, sat=sat, map='cyl', axis='Z', length=min(length, 0.3), turns=1.0, k=1.0, cav=0.5,
               edge=0.2, bump=0.8, **kw)


STOW_R = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, -1))).to_euler()     # оси stow (шапка export_tools_stone.py)
BLADE_R = (0.0, math.pi, 0.0)                                         # оси blade / tip


# ======================================================================================================
# ---------- общие материалы ----------
def rust_spots(nt, p, c, amt=1.0, scale=14.0, seed=0.0, col='#7A4326'):
    n = noise(nt, p, scale, 2.0, (seed, 3.0, 1.0))
    m = maprange(nt, n, 0.52, 0.56, 0.0, amt)
    return mixc(nt, m, c, hx(col))


def edge_strip(nt, p, c, ymax, col='#C9CBC6', soft=0.004):
    """светлая заточенная полоса у кромки (y < ymax)"""
    y = sepxyz(nt, p)[1]
    return mixc(nt, maprange(nt, y, ymax + soft, ymax - soft, 0.0, 1.0), c, hx(col))


# ======================================================================================================
# ---------- tool_axe_rusty ----------
AXR_HZ = -0.30          # центр головы


def axr_head_extra(nt, p, n, c):
    c = edge_strip(nt, p, c, -0.128, '#BEC0BA')
    return c


def axr_haft_extra(nt, p, n, c):
    # трещина топорища: тёмная линия по передней грани, концы видны из-под изоленты
    x, y, z = sepxyz(nt, p)
    cr = noise(nt, p, 40.0, 1.0, (1.0, 0.0, 0.0), stretch=(1.0, 1.0, 0.05))
    line = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', cr, 0.5),
                                                                          0.01))), 0.0022, 0.0008, 0.0, 1.0)
    reg = fm(nt, 'MULTIPLY', maprange(nt, z, -0.25, -0.23, 0.0, 1.0), maprange(nt, z, -0.06, -0.08, 0.0, 1.0))
    front = maprange(nt, y, -0.005, -0.015, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', line, reg), front), c, hx('#2A211A'))
    # затёртость хвата у grip_r и grip_l — светлее
    g = fm(nt, 'MAXIMUM', maprange(nt, fm(nt, 'ABSOLUTE', z), 0.07, 0.03, 0.0, 1.0),
           maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, 0.30)), 0.06, 0.02, 0.0, 1.0))
    return mixc(nt, fm(nt, 'MULTIPLY', g, 0.35), c, hx('#9C8466'))


M_AXR_HEAD = M('AxrHead', gen('#6E4A34', 'rust_iron', sat=0.7, width=0.18, keep=(0.10, 0.06), edge=0.3),
               build=worn(hx('#6E4A34'), hx('#4A3226'), hx('#7C5238'), MUD, -1, -1, edge_thr=0.5, nscale=12.0,
                          seed=1.0, fade_amt=0.3, dirt_amt=0.0, extra=axr_head_extra), gloss=0.15)
M_AXR_HAFT = M('AxrHaft', wood_spec('#6B5848', tile='wood_dark_oily', sat=0.6, length=0.5),
               build=worn(hx('#6B5848'), hx('#4E4034'), hx('#7D6A58'), MUD, -1, -1, edge_thr=0.6, nscale=6.0,
                          seed=2.0, fade_amt=0.3, dirt_amt=0.0, extra=R.chain(R.grain('Z', 28.0, 0.5, '#3A2C22'), axr_haft_extra)))
M_AXR_END = M('AxrEnd', dict(kind='own'), color=hx('#4E4034'))
M_TAPE_BLUE = M('AxrTape', dict(kind='tape', base='#3367C9'), build=lambda nt, g: hx('#3367C9'), gloss=0.2)


def axe_profile_rusty():
    """контур головы плотницкого топора в плоскости YZ (y — к лезвию −, z от центра головы, + — к рукояти)"""
    pts = [(0.034, -0.030), (0.036, 0.0), (0.034, 0.034),            # обух
           (0.012, 0.040), (-0.030, 0.040),                           # низ проуха
           (-0.060, 0.048), (-0.095, 0.070), (-0.122, 0.092),         # низ полотна — к пятке
           (-0.134, 0.090), (-0.146, 0.060), (-0.152, 0.020), (-0.152, -0.015), (-0.148, -0.040),   # лезвие
           (-0.138, -0.050), (-0.090, -0.042), (-0.030, -0.034), (0.010, -0.034)]                   # верх
    return pts


def build_axe_rusty(off):
    it = IT.Item('tool_axe_rusty', off)
    zh = AXR_HZ
    it.node('haft_b', (0, 0, 0))
    it.node('haft_a', (0, 0, -0.14))
    it.node('head', (0, -0.05, zh))
    # голова: клин — толстый у обуха и проуха, к лезвию тоньше; полоса у контура — фаска и заточка
    poly = [(y, zh + z) for y, z in axe_profile_rusty()]
    t_out = [0.0015 if y < -0.125 else (0.020 if y > -0.035 else 0.006) for y, z in poly]

    def t_in(y, z):
        return 0.021 if y > -0.03 else max(0.0045, 0.021 - (-0.03 - y) * 0.15)
    bm = IT.bm_slab(poly, t_out, 0.008, t_in)
    it.part('Head', bm, M_AXR_HEAD, 'head', uvw=1.5, smooth=False)
    # топорище: овальное, лёгкий S-изгиб, к концу — утолщение-«пятка»
    zs = [-0.372, -0.33, -0.25, -0.14, -0.04, 0.06, 0.16, 0.25, 0.31, 0.345, 0.355]
    ys = [0.0, 0.0, 0.002, 0.004, 0.004, 0.002, -0.002, -0.006, -0.010, -0.012, -0.012]
    rx = [0.015, 0.015, 0.0155, 0.016, 0.016, 0.016, 0.0165, 0.017, 0.018, 0.018, 0.012]
    ry = [0.019, 0.019, 0.020, 0.021, 0.021, 0.021, 0.022, 0.023, 0.026, 0.026, 0.018]
    pts = [(0, y, z) for y, z in zip(ys, zs)]
    cut = 4                                              # излом — у трещины под изолентой (кольцо 3 → z −0.14)
    bm = IT.bm_sweep(pts[:cut], rx[:cut], ry[:cut], seg=8, up=(0, 1, 0), mats=[0] * (cut - 1), cap_mat=1)
    it.part('HaftA', bm, [M_AXR_HAFT, M_AXR_END], 'haft_a', uvw=1.0)
    bm = IT.bm_sweep(pts[cut - 1:], rx[cut - 1:], ry[cut - 1:], seg=8, up=(0, 1, 0), mats=[0] * (len(pts) - cut),
                     cap_mat=1)
    it.part('HaftB', bm, [M_AXR_HAFT, M_AXR_END], 'haft_b', uvw=1.0)
    # изолента: три витка-полосы со ступенькой, поверх трещины
    for k, (z0, z1) in enumerate(((-0.215, -0.17), (-0.18, -0.135), (-0.145, -0.10))):
        zz = [z0, z1]
        bm = IT.bm_sweep([(0, 0.003, z) for z in zz], [0.0175 + 0.0008 * k] * 2, [0.0225 + 0.0008 * k] * 2,
                         seg=8, up=(0, 1, 0), cap0=False, cap1=False)
        it.part('Tape%d' % k, bm, M_TAPE_BLUE, 'haft_a', uvw=1.2)
    # хвост изоленты отстал и висит
    bm = IT.bm_sweep([(0.012, -0.018, -0.104), (0.016, -0.028, -0.09), (0.018, -0.034, -0.072)], 0.009, 0.0012,
                     seg=4, up=(1, 0, 0))
    it.part('TapeTail', bm, M_TAPE_BLUE, 'haft_a', uvw=0.8)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, -0.006, 0.30))
    it.empty('blade', (0, -0.152, zh + 0.02), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.06), STOW_R)
    return it


# ======================================================================================================
# ---------- tool_axe_1 ----------
AX1_HZ = -0.33


def ax1_head_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    c = edge_strip(nt, p, c, -0.150, '#C6C8C2')
    # дыра под центровой болт рессоры: тёмный кружок с ободком (на обеих сторонах полотна)
    d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', y, -0.085), fm(nt, 'SUBTRACT', y, -0.085)),
                          fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', z, AX1_HZ + 0.01),
                             fm(nt, 'SUBTRACT', z, AX1_HZ + 0.01))))
    c = mixc(nt, maprange(nt, d, 0.0135, 0.0120, 0.0, 1.0), c, hx('#7A746A'))
    c = mixc(nt, maprange(nt, d, 0.0105, 0.0095, 0.0, 1.0), c, hx('#141210'))
    # следы рессоры: полоса окалины вдоль полотна
    sc_ = noise(nt, p, 9.0, 2.0, (2.0, 0.0, 1.0), stretch=(1.0, 0.25, 1.0))
    return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, sc_, 0.55, 0.62, 0.0, 1.0), 0.5), c, hx('#2C2C2E'))


def ax1_weld_build(nt, g):
    p = texco(nt, None).outputs['Object']
    rip = noise(nt, p, 260.0, 1.0)
    c = mixc(nt, maprange(nt, rip, 0.4, 0.6, 0.0, 1.0), hx('#3B3836'), hx('#6E655C'))
    return mixc(nt, maprange(nt, noise(nt, p, 40.0, 1.0, (1, 2, 3)), 0.55, 0.62, 0.0, 0.7), c, hx('#5A3A28'))


def board_haft_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    g = fm(nt, 'MAXIMUM', maprange(nt, fm(nt, 'ABSOLUTE', z), 0.07, 0.03, 0.0, 1.0),
           maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, 0.36)), 0.06, 0.02, 0.0, 1.0))
    c = mixc(nt, fm(nt, 'MULTIPLY', g, 0.30), c, hx('#B49A78'))
    # торец доски у конца — потемнел
    return mixc(nt, maprange(nt, z, 0.38, 0.40, 0.0, 0.6), c, hx('#8C7458'))


M_AX1_HEAD = M('Ax1Head', gen('#46484B', 'steel_dull', sat=0.3, width=0.2, keep=(0.10, 0.06), edge=0.35),
               build=worn(hx('#46484B'), hx('#5E6063'), hx('#4E5053'), MUD, -1, -1, edge_thr=0.5, nscale=12.0,
                          seed=3.0, fade_amt=0.3, dirt_amt=0.0, extra=lambda nt, p, n, c: rust_spots(
                              nt, p, R.chain(R.brushed('Y', 0.25), R.scratches(seed=3.0, col='#A6AAAE'))(
                                  nt, p, n, ax1_head_extra(nt, p, n, c)), 0.6, 10.0, 3.0)), gloss=0.2)
M_AX1_POLL = M('Ax1Poll', gen('#3E3F41', 'rust_iron', sat=0.25, width=0.12, edge=0.35),
               build=worn(hx('#3E3F41'), hx('#5A5B5D'), hx('#47484A'), MUD, -1, -1, edge_thr=0.5, nscale=14.0,
                          seed=4.0, dirt_amt=0.0, extra=lambda nt, p, n, c: rust_spots(nt, p, c, 0.7, 12.0, 4.0)),
               gloss=0.2)
M_WELD = M('Weld', dict(kind='own'), build=ax1_weld_build)
M_AX1_HAFT = M('Ax1Haft', gen('#D2BA94', 'wood_bleached', sat=0.7, width=0.25, along='Z', k=1.0, cav=0.5, edge=0.25,
                              bump=0.8),
               build=worn(hx('#D2BA94'), hx('#B59B78'), hx('#DCC8A6'), MUD, -1, -1, edge_thr=0.55, nscale=6.0,
                          seed=5.0, fade_amt=0.3, dirt_amt=0.0, extra=R.chain(R.grain('Z', 28.0, 0.5), board_haft_extra)))
M_COPPER = M('CopperWire', gen('#C4733A', 'steel_dull', sat=0.0, width=0.06, edge=0.5, k=1.0),
             build=worn(hx('#C4733A'), hx('#E09A60'), hx('#B8774A'), MUD, -1, -1, nscale=60.0, seed=6.0,
                        dirt_amt=0.0, peel=dict(thr=0.66, scale=40.0, col=hx('#6E8C70'), rim=0.0)), gloss=0.5)


def axe_profile_1():
    """широкое полотно с бородой: рессора — толстая полоса, срезанная наискось; борода — крюк к рукояти"""
    return [(0.022, -0.036), (0.022, 0.040),                          # к обуху (обух — отдельный блок)
            (-0.030, 0.044), (-0.050, 0.060), (-0.075, 0.095), (-0.105, 0.135), (-0.122, 0.150),   # борода
            (-0.140, 0.146), (-0.152, 0.118), (-0.160, 0.075), (-0.166, 0.030),                   # лезвие
            (-0.168, -0.010), (-0.166, -0.045), (-0.158, -0.068),
            (-0.140, -0.072), (-0.090, -0.062), (-0.040, -0.050), (0.000, -0.044)]                # верх


def build_axe_1(off):
    it = IT.Item('tool_axe_1', off)
    zh = AX1_HZ
    it.node('haft_b', (0, 0, 0))
    it.node('haft_a', (0, 0, -0.16))
    it.node('head', (0, -0.05, zh))
    poly = [(y, zh + z) for y, z in axe_profile_1()]
    t_out = [0.0016 if y < -0.140 else (0.0090 if y > -0.03 else 0.0050) for y, z in poly]

    def t_in(y, z):
        return 0.0095 if y > -0.06 else max(0.0045, 0.0095 - (-0.06 - y) * 0.06)
    bm = IT.bm_slab(poly, t_out, 0.009, t_in)
    it.part('Blade', bm, M_AX1_HEAD, 'head', uvw=1.5, smooth=False)
    # проух: две щеки из полосы, обнимают топорище; сварной обух — квадратный брусок сзади
    for sx in (-1, 1):
        bm = IT.bm_cbox((0.006, 0.050, 0.085), 0.0015, (sx * 0.0145, -0.002, zh + 0.002))
        it.part('Cheek', bm, M_AX1_POLL, 'head', uvw=1.2)
    bm = IT.bm_cbox((0.036, 0.034, 0.072), 0.004, (0.0, 0.040, zh + 0.002))
    it.part('Poll', bm, M_AX1_POLL, 'head', uvw=1.3)
    # сварные швы: валики по стыку обуха и щёк, щёк и полотна
    for sx in (-1, 1):
        pts = [(sx * 0.0185, 0.022, zh - 0.034 + 0.068 * i / 5) for i in range(6)]
        it.part('WeldPoll', IT.bm_sweep(pts, 0.0032, seg=5, jit=0.25, seed=int(10 + sx)), M_WELD, 'head', uvw=0.8)
        pts = [(sx * 0.010, -0.027, zh - 0.040 + 0.082 * i / 6) for i in range(7)]
        it.part('WeldBlade', IT.bm_sweep(pts, 0.0028, seg=5, jit=0.25, seed=int(20 + sx)), M_WELD, 'head', uvw=0.8)
    # топорище из доски: прямоугольное с фаской, к концу чуть шире; верх проходит сквозь проух
    def board(z0, z1, w0, w1):
        bm = IT.bm_cbox((0.024, 1.0, 1.0), 0.004)
        for v in bm.verts:
            t = (v.co.z + 0.5)
            z = z0 + (z1 - z0) * t
            w = w0 + (w1 - w0) * t
            v.co = Vector((v.co.x, v.co.y * w, z))
        return bm
    it.part('HaftA', board(-0.375, -0.16, 0.040, 0.041), M_AX1_HAFT, 'haft_a', uvw=1.0)
    it.part('HaftB', board(-0.16, 0.40, 0.041, 0.050), M_AX1_HAFT, 'haft_b', uvw=1.0)
    # медная проволока: обмотка под головой (держит полотно, чтобы не сползало)
    pts = []
    turns = 8
    for i in range(turns * 8 + 1):
        a = 2 * math.pi * i / 8
        z = -0.292 + 0.0085 * i / 8
        pts.append((0.0145 * math.cos(a) * 1.05, 0.0245 * math.sin(a) * 1.02, z))
    it.part('Wire', IT.bm_sweep(pts, 0.0030, seg=3, up=(0, 0, 1)), M_COPPER, 'haft_a', uvw=0.6)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0.0, 0.36))
    it.empty('blade', (0, -0.166, zh + 0.03), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.08), STOW_R)
    return it


# ======================================================================================================
# ---------- tool_pick_1 ----------
PK_HZ = -0.40


def pick_head_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # окалина и следы ковки — тёмные пятна; кончики клюва и тесла — светлые, сбиты о камень
    tipm = fm(nt, 'MAXIMUM', maprange(nt, y, -0.22, -0.26, 0.0, 1.0), maprange(nt, y, 0.19, 0.225, 0.0, 1.0))
    c = mixc(nt, fm(nt, 'MULTIPLY', tipm, 0.8), c, hx('#B2B3AE'))
    return rust_spots(nt, p, c, 0.6, 11.0, 7.0)


def clamp_extra(nt, p, n, c):
    return c


M_PK_HEAD = M('PickHead', gen('#3F4143', 'rust_iron', sat=0.2, width=0.2, keep=(0.10, 0.06), edge=0.35),
              build=worn(hx('#3F4143'), hx('#5C5E60'), hx('#484A4C'), MUD, -1, -1, edge_thr=0.5, nscale=10.0, seed=7.0,
                         dirt_amt=0.0, extra=pick_head_extra), gloss=0.2)
M_PK_HAFT = M('PickHaft', gen('#C9AE86', 'wood_bleached', sat=0.7, width=0.25, along='Z', cav=0.5, edge=0.25,
                              bump=0.8),
              build=worn(hx('#C9AE86'), hx('#A88E6C'), hx('#D6BE98'), MUD, -1, -1, edge_thr=0.55, nscale=5.0, seed=8.0,
                         fade_amt=0.3, dirt_amt=0.0,
                         extra=lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', maprange(
                             nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', sepxyz(nt, p)[2], 0.40)), 0.06, 0.02, 0.0, 1.0),
                             0.3), R.grain('Z', 28.0, 0.5)(nt, p, n, c), hx('#A68C6A'))))
M_PK_CLAMP = M('PickClamp', gen('#E3B22C', 'paint_khaki_chipped', sat=0.0, width=0.25, keep=None, edge=0.3),
               build=worn(hx('#E3B22C'), hx('#5A5652'), hx('#EAC45A'), MUD, -1, -1, edge_thr=0.42, nscale=40.0,
                          seed=9.0, fade_amt=0.4, dirt_amt=0.0,
                          peel=dict(thr=0.60, scale=26.0, col=hx('#6A4A34'), rim=0.3)), gloss=0.2)
M_BOLT = M('ToolBolt', gen('#5E6164', 'steel_dull', sat=0.3, width=0.08, edge=0.5),
           build=worn(hx('#5E6164'), hx('#7C7F82'), hx('#66696C'), MUD, -1, -1, nscale=40.0, dirt_amt=0.0,
                      extra=lambda nt, p, n, c: rust_spots(nt, p, c, 0.5, 60.0, 2.0)), gloss=0.4)


def build_pick_1(off):
    it = IT.Item('tool_pick_1', off)
    zh = PK_HZ
    it.node('haft_b', (0, 0, 0))
    it.node('haft_a', (0, 0, -0.20))
    it.node('head', (0, -0.0, zh))
    # клюв: от проуха вперёд (−Y), сужается в остриё и загибается к рукояти (+Z)
    pts, rx, rz = [], [], []
    for i in range(8):
        t = i / 7
        y = -0.035 - 0.235 * t
        z = zh + 0.050 * t * t
        pts.append((0, y, z))
        rx.append(0.017 * (1 - t) ** 0.9 + 0.0025)
        rz.append(0.020 * (1 - t) ** 0.8 + 0.0025)
    bm = IT.bm_sweep(pts, rx, rz, seg=6, up=(1, 0, 0), phase=0.5)
    it.part('Pick', bm, M_PK_HEAD, 'head', uvw=1.3, smooth=False)
    # тесло: назад (+Y), плоское, расширяется и истончается к кромке, тоже загнуто к рукояти
    pts, rx, rz = [], [], []
    for i in range(7):
        t = i / 6
        y = 0.035 + 0.19 * t
        z = zh + 0.040 * t * t
        pts.append((0, y, z))
        rx.append(0.017 + 0.020 * t)
        rz.append(0.019 * (1 - t) + 0.0025)
    bm = IT.bm_sweep(pts, rx, rz, seg=6, up=(1, 0, 0), phase=0.5)
    it.part('Adze', bm, M_PK_HEAD, 'head', uvw=1.3, smooth=False)
    # проух — кованая втулка-коробка на сварке вокруг рукояти
    bm = IT.bm_cbox((0.052, 0.078, 0.070), 0.006, (0, 0, zh + 0.004))
    it.part('Eye', bm, M_PK_HEAD, 'head', uvw=1.3)
    for sy in (-1, 1):
        pts = [(-0.027 + 0.054 * i / 5, sy * 0.039, zh + 0.039) for i in range(6)]
        it.part('WeldEye', IT.bm_sweep(pts, 0.0034, seg=5, jit=0.25, seed=30 + sy), M_WELD, 'head', uvw=0.8)
    # рукоять из бруска: прямоугольная с фаской, к концу чуть толще
    def bar(z0, z1, w0, w1, d0, d1):
        bm = IT.bm_cbox((1.0, 1.0, 1.0), 0.004)
        for v in bm.verts:
            t = (v.co.z + 0.5)
            v.co = Vector((v.co.x * (d0 + (d1 - d0) * t), v.co.y * (w0 + (w1 - w0) * t), z0 + (z1 - z0) * t))
        return bm
    it.part('HaftA', bar(zh - 0.03, -0.20, 0.044, 0.045, 0.034, 0.035), M_PK_HAFT, 'haft_a', uvw=1.0)
    it.part('HaftB', bar(-0.20, 0.47, 0.045, 0.050, 0.035, 0.038), M_PK_HAFT, 'haft_b', uvw=1.0)
    # хомут под головой: стальная лента, выкрашенная в жёлтый, с болтом-стяжкой
    bm = IT.bm_cbox((0.044, 0.055, 0.030), 0.004, (0, 0, zh + 0.070))
    it.part('Clamp', bm, M_PK_CLAMP, 'haft_a', uvw=1.4)
    bm = geo.bm_cyl(0.0065, 0.064, 8, axis='X')
    IT.xf(bm, Matrix.Translation((0, 0.034, zh + 0.070)))
    it.part('ClampBolt', bm, M_BOLT, 'haft_a', uvw=0.8)
    bm = IT.bm_cbox((0.010, 0.016, 0.022), 0.002, (0, 0.034, zh + 0.070))
    IT.xf(bm, Matrix.Identity(4))
    it.part('ClampEar', bm, M_PK_CLAMP, 'haft_a', uvw=0.8)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.42))
    it.empty('tip', (0, -0.272, zh + 0.050), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.10), STOW_R)
    return it


# ======================================================================================================
# ---------- tool_shovel_1 ----------
SH_TOP = -0.93          # верх полотна (тулейка)


def sign_image():
    """дорожный знак (синий с белой каймой и белой стрелкой) — кусок, из которого вырезано полотно"""
    c = IT.Canvas(256, 384)
    c.rect(0, 0, 1, 1, '#2C5FA8')
    c.rect(0.04, 0.03, 0.96, 0.97, '#E8E6DE', r=0.06)
    c.rect(0.10, 0.07, 0.90, 0.93, '#2C5FA8', r=0.05)
    c.line([(0.50, 0.15), (0.50, 0.66)], 0.20, '#E8E6DE')            # стрелка «прямо»
    c.line([(0.24, 0.58), (0.50, 0.86), (0.76, 0.58)], 0.17, '#E8E6DE')
    rust = c.noise_mask(7, 11, 0.50, 0.10)
    rust2 = c.noise_mask(17, 12, 0.58, 0.06)
    m = np.clip(rust * 0.85 + rust2 * 0.6, 0, 1)
    c._put(m, (0.48, 0.27, 0.15, 1.0))
    return c.image('shovel_sign')


IMG_SIGN = sign_image()


def blade_front_extra(nt, p, n, c):
    # лицо полотна (−X): кусок знака; кромка снизу — светлая сбитая
    c = IT.decal(nt, c, IMG_SIGN, p, (0, 0.12, SH_TOP - 0.37), (0, -1, 0), (0, 0, 1), 0.24, 0.38,
                 normal_axis=(0, -1), facing=0.2)
    z = sepxyz(nt, p)[2]
    return mixc(nt, maprange(nt, z, SH_TOP - 0.30, SH_TOP - 0.34, 0.0, 0.7), c, hx('#A6A49C'))


M_SH_BLADE = M('ShovelBlade', gen('#7A5236', 'rust_iron', sat=0.6, width=0.25, keep=(0.07, 0.05), edge=0.3),
               build=worn(hx('#7A5236'), hx('#5A3C28'), hx('#865C3E'), MUD, -1, -1, edge_thr=0.5, nscale=10.0,
                          seed=10.0, dirt_amt=0.0, extra=blade_front_extra), gloss=0.1)
M_SH_TUBE = M('ShovelTube', gen('#4A4440', 'rust_iron', sat=0.3, width=0.15, edge=0.3),
              build=worn(hx('#4A4440'), hx('#66605A'), hx('#524C48'), MUD, -1, -1, nscale=14.0, seed=11.0,
                         dirt_amt=0.0, extra=lambda nt, p, n, c: rust_spots(nt, p, c, 0.7, 12.0, 11.0)), gloss=0.2)
M_POLE = M('PoleShaft', wood_spec('#D8C6A6', length=0.6, sat=0.5),
           build=worn(hx('#D8C6A6'), hx('#B8A484'), hx('#E2D2B6'), MUD, -1, -1, edge_thr=0.6, nscale=5.0, seed=12.0,
                      fade_amt=0.3, dirt_amt=0.0,
                      extra=lambda nt, p, n, c: mixc(nt, maprange(nt, noise(
                          nt, p, 8.0, 2.0, (1, 1, 1), stretch=(1.0, 1.0, 0.2)), 0.60, 0.64, 0.0, 0.85),
                          R.grain('Z', 28.0, 0.45)(nt, p, n, c), hx('#6E5E4C'))))
M_POLE_END = M('PoleEnd', dict(kind='own'), color=hx('#E4D3AE'))
M_WIRE = M('ToolWire', dict(kind='wire'), build=worn(hx('#8F4D2A'), hx('#6A3820'), hx('#A8613A'), MUD, -1, -1,
                                                     nscale=30.0, seed=13.0, dirt_amt=0.0), gloss=0.1)


def build_shovel_1(off):
    it = IT.Item('tool_shovel_1', off)
    it.node('haft_b', (0, 0, 0))
    it.node('haft_a', (0, 0, -0.62))
    it.node('head', (0, 0, SH_TOP))
    # Т-ручка: короткая жердь поперёк, на проволоке
    bm = IT.bm_sweep([(-0.085, 0, 0.012), (-0.03, 0, 0.016), (0.03, 0, 0.016), (0.085, 0, 0.012)],
                     [0.017, 0.018, 0.018, 0.016], seg=7, up=(0, 0, 1), mats=[0, 0, 0], cap_mat=1, jit=0.06, seed=2)
    it.part('THandle', bm, [M_POLE, M_POLE_END], 'haft_b', uvw=1.0)
    for sx in (-1, 1):
        bm = geo.bm_torus(0.021, 0.0026, seg=8, rseg=4)
        IT.xf(bm, Matrix.Translation((sx * 0.022, 0, 0.012)) @ Matrix.Rotation(rad(90), 4, 'Y') @
              Matrix.Rotation(rad(sx * 30), 4, 'X'))
        it.part('TWire', bm, M_WIRE, 'haft_b', uvw=0.6)
    # черенок-жердь: чуть кривая, от Т-ручки до тулейки
    zs = [0.0, -0.15, -0.30, -0.45, -0.62]
    zs2 = [-0.62, -0.75, -0.88, SH_TOP - 0.06]
    wob = lambda z: (0.006 * math.sin(z * 5.0), 0.005 * math.sin(z * 3.3 + 1.0))
    pts = [(wob(z)[0], wob(z)[1], z) for z in zs]
    it.part('ShaftB', IT.bm_sweep(pts, [0.021, 0.0215, 0.022, 0.022, 0.0225], seg=8, up=(0, 1, 0), mats=[0] * 4,
                                  cap_mat=1, jit=0.05, seed=3), [M_POLE, M_POLE_END], 'haft_b', uvw=1.0)
    pts = [(wob(z)[0], wob(z)[1], z) for z in zs2]
    it.part('ShaftA', IT.bm_sweep(pts, [0.0225, 0.023, 0.023, 0.023], seg=8, up=(0, 1, 0), mats=[0] * 3,
                                  cap_mat=1, jit=0.05, seed=4), [M_POLE, M_POLE_END], 'haft_a', uvw=1.0)
    # тулейка: трубка, сплющенная внизу, на двух заклёпках
    zt = SH_TOP
    bm = IT.bm_sweep([(0, 0, zt + 0.07), (0, 0, zt - 0.02), (0, 0, zt - 0.09)], [0.027, 0.027, 0.012],
                     [0.027, 0.027, 0.030], seg=10, up=(0, 1, 0), cap0=False)
    it.part('Tube', bm, M_SH_TUBE, 'head', uvw=1.2)
    for z in (zt + 0.04, zt - 0.005):
        bm = geo.bm_cyl(0.0055, 0.060, 16, axis='X')
        IT.xf(bm, Matrix.Translation((0, 0, z)))
        it.part('Rivet', bm, M_BOLT, 'head', uvw=0.6)
    # полотно: штык из листа знака, края загнуты назад (жёсткость), середина чуть выгнута
    poly = [(0.110, zt), (0.115, zt - 0.10), (0.110, zt - 0.22), (0.085, zt - 0.29), (0.040, zt - 0.345),
            (0.0, zt - 0.37), (-0.040, zt - 0.345), (-0.085, zt - 0.29), (-0.110, zt - 0.22), (-0.115, zt - 0.10),
            (-0.110, zt)]
    bm = IT.bm_slab(poly, 0.0022, 0.006, lambda y, z: 0.0028)
    for v in bm.verts:                                     # выгиб: середина вперёд (−X), края назад
        yy = v.co.y / 0.115
        v.co.x += 0.012 * (yy * yy) - 0.004 - 0.006 * max(0.0, (zt - 0.05 - v.co.z)) * 0.0
    it.part('Blade', bm, M_SH_BLADE, 'head', uvw=1.5, smooth=False)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, -0.40))
    it.empty('blade', (0, 0, zt - 0.37), (rad(90), 0, 0))
    it.empty('step', (0, 0.075, zt + 0.003), (rad(-90), 0, rad(-90)))
    it.empty('stow', (-0.025, 0.0, -0.60), STOW_R)
    return it


# ======================================================================================================
# ---------- wpn_pipe ----------
PP_R = 0.022


def pipe_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # резьба у угольника — светлые кольца (сталь без цинка), шаг 6 мм
    th = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', z, 0.006)), 0.5))
    reg = fm(nt, 'MULTIPLY', maprange(nt, z, -0.62, -0.615, 0.0, 1.0), maprange(nt, z, -0.585, -0.59, 0.0, 1.0))
    c = mixc(nt, fm(nt, 'MULTIPLY', reg, maprange(nt, th, 0.18, 0.28, 0.35, 1.0)), c, hx('#B8B6AE'))
    return rust_spots(nt, p, c, 0.85, 8.0, 14.0, '#7A4A2E')


def rag_build(nt, g):
    p = texco(nt, None).outputs['Object']
    c = mixc(nt, maprange(nt, noise(nt, p, 30.0, 2.0), 0.35, 0.65, 0.0, 1.0), hx('#B7AE98'), hx('#8E8670'))
    c = mixc(nt, maprange(nt, noise(nt, p, 9.0, 2.0, (2, 2, 2)), 0.55, 0.62, 0.0, 0.6), c, hx('#6B5E4A'))
    return R.weave(0.005, 0.45)(nt, p, None, c)                                     # переплетение ткани


M_PIPE = M('PipeSteel', gen('#8A8C88', 'steel_dull', sat=0.3, width=0.3, keep=(0.10, 0.06), edge=0.3),
           build=worn(hx('#8A8C88'), hx('#A4A6A2'), hx('#959792'), MUD, -1, -1, edge_thr=0.5, nscale=6.0, seed=14.0,
                      dirt_amt=0.0, extra=R.chain(R.brushed('Z', 0.25), R.scratches(seed=14.0), pipe_extra)), gloss=0.2)
M_ELBOW = M('PipeElbow', gen('#4A4746', 'rust_iron', sat=0.25, width=0.15, keep=(0.10, 0.06), edge=0.35),
            build=worn(hx('#4A4746'), hx('#6A6664'), hx('#54504E'), MUD, -1, -1, edge_thr=0.5, nscale=12.0,
                       seed=15.0, dirt_amt=0.0,
                       extra=lambda nt, p, n, c: rust_spots(nt, p, c, 0.7, 10.0, 15.0, '#6E3E26')), gloss=0.15)
M_TAPE_Y = M('PipeTape', dict(kind='tape', base='#E7B81E'), build=lambda nt, g: hx('#E7B81E'), gloss=0.2)
M_RAG = M('PipeRag', dict(kind='own'), build=rag_build)
M_BORE = M('PipeBore', dict(kind='own'), color=hx('#1A1816'))


def build_pipe(off):
    it = IT.Item('wpn_pipe', off)
    it.node('haft_b', (0, 0, 0))
    it.node('haft_a', (0, 0, -0.34))
    it.node('head', (0, 0, -0.64))
    zend = -0.62                                     # где труба входит в угольник
    bm = IT.bm_sweep([(0, 0, 0.075), (0, 0, -0.34)], PP_R, seg=10, up=(0, 1, 0), mats=[0], cap_mat=1)
    it.part('PipeB', bm, [M_PIPE, M_BORE], 'haft_b', uvw=1.0)
    bm = IT.bm_sweep([(0, 0, -0.34), (0, 0, zend)], PP_R, seg=10, up=(0, 1, 0), mats=[0], cap0=False, cap1=False)
    it.part('PipeA', bm, [M_PIPE], 'haft_a', uvw=1.0)
    # угольник: литой колено 90°, раструбы с буртиками, выход — вперёд (−Y), в выходе — обрезок трубы с резьбой
    R0, RB = 0.031, 0.036
    zc = zend - 0.045                                 # центр колена
    pts = []
    for i in range(7):
        a = rad(90 * i / 6)
        pts.append((0, -0.045 * (1 - math.cos(a)) * 1.0 - 0.0, zend - 0.045 * math.sin(a)))
    # дуга колена: от (0,0,zend) вниз и вперёд до (0,-0.045, zc)
    bm = IT.bm_sweep(pts, R0, seg=10, up=(1, 0, 0), cap0=False, cap1=False)
    it.part('Elbow', bm, M_ELBOW, 'head', uvw=1.3)
    for c0, d in (((0, 0, zend + 0.012), (0, 0, 1)), ((0, -0.057, zc), (0, -1, 0))):
        c0, d = Vector(c0), Vector(d)
        bm = IT.bm_sweep([c0 - d * 0.014, c0 + d * 0.012], [RB, RB - 0.002], seg=10,
                         up=(1, 0, 0) if d.z else (0, 0, 1), cap0=False, cap1=True)
        it.part('ElbowHub', bm, M_ELBOW, 'head', uvw=1.3)
    bm = IT.bm_sweep([(0, -0.069, zc), (0, -0.092, zc)], PP_R, seg=10, up=(0, 0, 1), cap0=False, cap1=True, cap_mat=1)
    it.part('Nipple', bm, [M_PIPE, M_BORE], 'head', uvw=1.0)
    # рукоять: тряпка, поверх — жёлтая изолента витками со ступенькой; торец трубы открыт (тёмный)
    bm = IT.bm_sweep([(0, 0, -0.125), (0, 0, 0.068)], PP_R + 0.0045, seg=10, up=(0, 1, 0), cap0=False, cap1=False,
                     jit=0.12, seed=5)
    it.part('Rag', bm, M_RAG, 'haft_b', uvw=1.0)
    for k in range(4):
        z0 = -0.115 + k * 0.045
        bm = IT.bm_sweep([(0, 0, z0), (0, 0, z0 + 0.050)], PP_R + 0.0062 + 0.0006 * k, seg=10, up=(0, 1, 0),
                         cap0=False, cap1=False)
        it.part('Tape%d' % k, bm, M_TAPE_Y, 'haft_b', uvw=1.1)
    bm = IT.bm_sweep([(0.020, -0.018, -0.118), (0.026, -0.024, -0.14), (0.027, -0.026, -0.165)], 0.008, 0.0012,
                     seg=4, up=(1, 0, 0))
    it.part('RagTail', bm, M_RAG, 'haft_b', uvw=0.7)
    it.empty('grip_r', (0, 0, 0))
    it.empty('head', (0, -0.05, zc), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.30), STOW_R)
    return it


# ======================================================================================================
BUILDERS = {'tool_axe_rusty': build_axe_rusty, 'tool_axe_1': build_axe_1, 'tool_pick_1': build_pick_1,
            'tool_shovel_1': build_shovel_1, 'wpn_pipe': build_pipe}
ORDER = ['tool_axe_rusty', 'tool_axe_1', 'tool_pick_1', 'tool_shovel_1', 'wpn_pipe']
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((1.0 * k, 0.0, 0.0))
for it in IT.Item.ALL.values():
    print('ITEM', it.name, 'parts', len(it.parts), 'faces', sum(len(o.data.polygons) for o in it.parts))
bpy.context.scene['items'] = ','.join(ORDER)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'tools_t1.blend'))
print('SAVED BLEND tools_t1')

# Предметы P1, пакет 2а (поток 2) — оружие и боеприпасы, контейнер art/export/items_p1a.glb (общий атлас):
#   wpn_machete       — мачете: широкое изогнутое лезвие с брюшком и острым носом, светлая заточка, голубая заводская
#                       краска на пятке, рукоять — две плашки на гвоздях, синий темляк. 0,70 м, одной правой.
#   wpn_fireaxe       — пожарный топор: клин и пика, длинное прямое топорище в охре с белыми полосами ленты, голова
#                       без краски (красного нет — Каталог 5.1 №11). 1,05 м, двумя руками.
#   gun_sawnoff       — обрез двустволки: горизонтальные стволы отпилены коротко (свежий срез блестит), приклад
#                       отпилен до пистолетной рукояти и обмотан, на рукояти резинка с двумя запасными патронами,
#                       в казённике — латунные донца. 0,65 м.
#   gun_hunting_rifle — болтовая винтовка: ложа из трёх склеенных досок (слои видны), трубка прицела с кварцевой
#                       линзой (блик), бирюзовый тканевый ремень. 1,30 м.
#   ammo_steel        — стальные патроны: картонная коробка, перетянутая бечёвкой, сбоку окошко с ровными серыми
#                       патронами, синяя полоса-клеймо. 0,16 × 0,10 × 0,08.
#   thr_can_grenade   — самодельная граната: консервная банка, обмотанная проволокой, из запаянной крышки торчит
#                       белый тканевый фитиль. 0,15 × 0,15 × 0,18.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p1a/build_items_p1a.py              (→ items_p1a.blend)
#   Blender -b art/source/items_p1a/items_p1a.blend --python art/source/items_p1a/export_items_p1a.py
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p1a.glb   (кадры)
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1a.glb kind=item
#   затем длинные с обрезкой (как в Minecraft, решение пользователя):
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1a.glb kind=item crop=auto roots=wpn_machete,wpn_fireaxe,gun_hunting_rifle
#
# Оси — lib/items_s2.py: начало — grip_r. Холодное: рабочий конец −Z, конец рукояти +Z, кромка бьёт в −Y, ±X —
# плоские стороны. Огнестрел: ствол −Y, верх +Z. Мелочи: дном на −Z, «лицом» (окошко, наклейка) к −Y.
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'wpn_kit')]:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'items_p2c'))
from lib import geo, items_s2 as IT, items_p1 as K, items_p2 as Q
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz
import wpn_kit as W        # набор оружия: 64 сегмента на круглом, материалы, части (items_p2c/wpn_kit.py)

rad = math.radians
W.setup()
M, gen, worn = K.M, K.gen, K.worn
STOW_R = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, -1))).to_euler()     # оси stow — как у tools_t1 / tools_hero
BLADE_R = (0.0, math.pi, 0.0)                                         # оси blade / head: +Z glTF — куда бьёт


# ======================================================================================================
# ---------- wpn_machete ----------
# Образец — мачете, вырезанное из полотна ножовки по дереву: на обухе остались зубья, носок загнут крюком, на пятке
# клинка — голубая заводская краска пилы. Рукоять — две деревянные плашки на гвоздях-заклёпках. Тона: светлая
# заточка / тёмное полотно / голубая краска. Износ «рабочее»: зазубрины на кромке (текстура), ржавые пятна.
MH_Z0 = -0.086          # где клинок выходит из рукояти


def machete_blade_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # светлая заточенная полоса вдоль кромки (−Y) с зазубринами — тёмные щербинки
    edge = maprange(nt, fm(nt, 'SUBTRACT', y, fm(nt, 'MULTIPLY', fm(nt, 'ADD', z, 0.086), 0.06)), -0.024, -0.032,
                    0.0, 1.0)
    nick = maprange(nt, noise(nt, p, 60.0, 1.0, (2, 0, 0), stretch=(1, 1, 0.3)), 0.66, 0.70, 0.0, 1.0)
    c = mixc(nt, edge, c, hx('#C9CBC5'))
    c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', nick, edge), 0.8), c, hx('#4A4C4E'))
    # голубая краска пилы на пятке: до z = −0.20 с рваной границей
    br = fm(nt, 'ADD', z, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 18.0, 2.0, (5, 1, 0)), 0.5), 0.05))
    paint = fm(nt, 'MULTIPLY', maprange(nt, br, -0.215, -0.205, 0.0, 1.0), maprange(nt, y, -0.020, -0.016, 0.0, 1.0))
    chip = maprange(nt, noise(nt, p, 26.0, 2.0, (9, 3, 0)), 0.62, 0.65, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', paint, fm(nt, 'SUBTRACT', 1.0, chip)), c, hx('#3F86C8'))
    return K.rust_spots(nt, p, c, 0.55, 9.0, 3.0, '#7A4A2E', thr=0.60)


def grip_wood_extra(nt, p, n, c):
    return K.spots(nt, p, c, '#6E5034', 0.45, 22.0, 4.0)


M_MBLADE = M('MacheteBlade', gen('#575B5E', 'steel_dull', sat=0.2, width=0.2, keep=(0.10, 0.06), edge=0.35),
             build=worn('#575B5E', '#3E4144', '#5E6265', edge_thr=0.5, nscale=10.0, seed=1.0, fade_amt=0.15,
                        extra=machete_blade_extra), gloss=0.35)
M_MTANG = M('MacheteTang', gen('#4A4D50', 'steel_dull', sat=0.2, width=0.15, edge=0.3),
            build=worn('#4A4D50', nscale=20.0, seed=2.0), gloss=0.3)
M_MGRIP = M('MacheteGrip', K.wood('#B78B5C', length=0.2),
            build=worn('#B78B5C', '#8E6A44', '#C49A6A', edge_thr=0.55, nscale=12.0, seed=3.0, fade_amt=0.2,
                       extra=grip_wood_extra))
M_NAIL = M('NailHead', gen('#8C8E8D', 'steel_dull', sat=0.2, width=0.05, edge=0.5),
           build=worn('#8C8E8D', nscale=60.0, seed=4.0), gloss=0.4)


def build_machete(off):
    it = IT.Item('wpn_machete', off)
    it.node('haft_b', (0, 0, 0))
    it.node('head', (0, 0, MH_Z0))
    it.node('Details')
    # клинок: обух +Y, кромка −Y; широкое изогнутое лезвие, к носку расширяется брюшком, обух загибается к острию
    spine = [(0.019, MH_Z0 + 0.004), (0.021, -0.20), (0.019, -0.33), (0.012, -0.45), (0.000, -0.53), (-0.018, -0.585)]
    edge = [(-0.052, -0.617), (-0.064, -0.590), (-0.068, -0.53), (-0.062, -0.44), (-0.050, -0.32), (-0.040, -0.20),
            (-0.031, MH_Z0 + 0.004)]
    tip = [(-0.036, -0.612)]
    poly = Q.rounded(spine + tip + edge, 0.010, 4)
    poly = [p_ for p_ in poly]
    t_out = [0.0032 if a > -0.010 else 0.0010 for a, b in poly]
    bm = K.slab(poly, t_out, 0.0020, lambda a, b: 0.0036 if a > -0.020 else 0.0024)
    it.part('Blade', bm, M_MBLADE, 'head', uvw=1.3)
    # хвостовик в рукояти (виден в щели между плашками)
    it.part('Tang', K.box((0.007, 0.034, 0.168), 0.002, (0, -0.004, 0.0)), M_MTANG, 'haft_b', uvw=0.7)
    # плашки рукояти: контур с расширением у торца, полукруглые снаружи
    gp = [(-0.019, -0.084), (0.017, -0.084), (0.019, -0.02), (0.020, 0.05), (0.023, 0.078), (0.016, 0.092),
          (-0.010, 0.094), (-0.025, 0.084), (-0.022, 0.04), (-0.020, -0.02)]
    for sx in (-1, 1):
        bm = K.slab(Q.rounded(gp, 0.006, 4), 0.0035, 0.005, 0.0062, off=sx * 0.0095)
        it.part('GripPlate', bm, M_MGRIP, 'haft_b', uvw=1.2)
        for zr in (-0.055, 0.0, 0.060):
            bm = geo.bm_cyl(0.0046, 0.004, 16, axis='X')
            IT.xf(bm, K.T(sx * 0.0175, -0.002, zr))
            it.part('Nail', bm, M_NAIL, 'Details', uvw=0.5)
    # темляк: шнур через отверстие у торца рукояти
    it.part('LanyardHole', Q.cyl(0.0042, -0.0160, 0.0160, axis='X', at=(0, 0.004, 0.080)), W.bore_mat(), 'haft_b',
            uvw=0.05)
    pts = [(0.0, 0.004, 0.080)] + [(0.004 * math.sin(a), 0.004 + 0.022 * math.sin(a), 0.080 + 0.050 * (1 - math.cos(a)) * 0.5
                                    + 0.004 * math.sin(2 * a)) for a in [math.pi * 2 * k / 16 for k in range(1, 16)]]
    it.part('Lanyard', K.tube(pts + [pts[0]], 0.0028, seg=8, up=(1, 0, 0), cap0=False, cap1=False),
            Q.paracord('MachCord', '#2F6FB8', 'Z', 0.006, 5.0), 'Details', uvw=0.3)
    it.empty('grip_r', (0, 0, 0))
    it.empty('blade', (0, -0.058, -0.40), BLADE_R)
    it.empty('stow', (-0.02, 0.0, -0.20), STOW_R)
    return it


# ======================================================================================================
# ---------- wpn_fireaxe ----------
# Образец — пожарный топор: клиновидное полотно и пика на обухе, длинное прямое топорище с утолщением на конце.
# Красного нет: голова без краски (тёмная сталь, светлая заточка), топорище в охре с полосами белой
# светоотражающей ленты (лента облезает). Тона: белые полосы и кромка / тёмная голова / охра.
FX_HZ = -0.565          # центр головы
FX_TOP = -0.605         # торец топорища в проухе


def fax_head_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    c = mixc(nt, maprange(nt, y, -0.150, -0.160, 0.0, 1.0), c, hx('#CDCFC9'))       # заточка
    c = mixc(nt, maprange(nt, y, 0.180, 0.195, 0.0, 0.8), c, hx('#A9ABA6'))         # затёртое остриё пики
    return K.rust_spots(nt, p, c, 0.5, 11.0, 7.0, '#6E4630', thr=0.60)


def fax_haft_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # белые полосы светоотражающей ленты: две у головы, одна у торца; облезают по краям пятнами
    tape = fm(nt, 'MAXIMUM', fm(nt, 'MAXIMUM', K.band(nt, z, -0.42, -0.385), K.band(nt, z, -0.335, -0.30)),
              K.band(nt, z, 0.255, 0.29))
    peel = maprange(nt, noise(nt, p, 30.0, 2.0, (4, 4, 0)), 0.64, 0.67, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', tape, fm(nt, 'SUBTRACT', 1.0, peel)), c, hx('#EDEBE4'))
    # затёртость хвата: у grip_r и grip_l краска вытерта до дерева
    g = fm(nt, 'MAXIMUM', maprange(nt, fm(nt, 'ABSOLUTE', z), 0.07, 0.03, 0.0, 1.0),
           maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, 0.36)), 0.05, 0.02, 0.0, 1.0))
    wear = maprange(nt, noise(nt, p, 14.0, 2.0, (8, 1, 0)), 0.45, 0.55, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', g, wear), c, hx('#A88A62'))


M_FHEAD = M('FaxHead', gen('#505458', 'steel_dull', sat=0.2, width=0.2, keep=(0.10, 0.06), edge=0.4),
            build=worn('#505458', '#3A3D40', '#5A5E62', edge_thr=0.5, nscale=10.0, seed=11.0, fade_amt=0.15,
                       extra=fax_head_extra), gloss=0.35)
M_FHAFT = M('FaxHaft', gen('#C8912E', 'paint_khaki_chipped', sat=0.3, width=0.35, keep=(0.05, 0.05), edge=0.2,
                           bump=0.3),
            build=worn('#C8912E', '#8E6A44', '#D6A44A', edge_thr=0.55, nscale=8.0, seed=12.0, fade_amt=0.3,
                       extra=fax_haft_extra), gloss=0.2)
M_FWEDGE = M('FaxWedge', gen('#6E7174', 'steel_dull', sat=0.2, width=0.1), build=worn('#6E7174', nscale=30.0),
             gloss=0.3)


def build_fireaxe(off):
    it = IT.Item('wpn_fireaxe', off)
    it.node('haft_b', (0, 0, 0))
    it.node('haft_a', (0, 0, -0.22))
    it.node('head', (0, 0, FX_HZ))
    it.node('Details')
    # топорище: овал 0,030 × 0,044, к концу утолщение-«пятка», у головы чуть тоньше
    zs = [0.425, 0.418, 0.40, 0.36, 0.30, 0.0, -0.22]
    rx = [0.012, 0.0175, 0.0195, 0.0165, 0.0150, 0.0152, 0.0150]
    ry = [0.018, 0.0255, 0.0285, 0.0235, 0.0215, 0.0220, 0.0215]
    bm = K.tube([(0, 0.002 * (z > 0.35), z) for z in zs], rx, ry, seg=10, up=(1, 0, 0), cap0=True, cap1=False)
    it.part('HaftB', bm, M_FHAFT, 'haft_b', uvw=1.0)
    bm = K.tube([(0, 0, -0.22), (0, 0, -0.50), (0, 0, FX_TOP - 0.006)], [0.0150, 0.0142, 0.0136],
                [0.0215, 0.0205, 0.0195], seg=10, up=(1, 0, 0), cap0=False, cap1=True)
    it.part('HaftA', bm, M_FHAFT, 'haft_a', uvw=1.0)
    # голова: клин (−Y) и пика (+Y); dz > 0 — к рукояти
    hp = [(-0.024, -0.040), (-0.070, -0.046), (-0.118, -0.060), (-0.158, -0.080), (-0.171, -0.042),
          (-0.175, 0.000), (-0.171, 0.040), (-0.158, 0.072), (-0.118, 0.052), (-0.070, 0.041), (-0.024, 0.040),
          (0.026, 0.040), (0.070, 0.031), (0.130, 0.031), (0.185, 0.042), (0.212, 0.056), (0.188, 0.025),
          (0.130, 0.008), (0.070, -0.012), (0.026, -0.040)]
    hp = [(y * 1.06, dz * 1.25) for y, dz in Q.rounded(hp, 0.006, 3)]
    poly = [(y, FX_HZ + dz) for y, dz in hp]
    t_out = [0.0016 if y < -0.160 else (0.0035 if y > 0.19 else 0.0085) for y, dz in hp]

    def t_in(y, z):
        if abs(y) < 0.032:
            return 0.021
        if y < 0:
            return max(0.0040, 0.021 - (-y - 0.032) * 0.13)
        return max(0.0050, 0.017 - (y - 0.032) * 0.075)
    bm = K.slab(poly, t_out, 0.004, t_in)
    it.part('Head', bm, M_FHEAD, 'head', uvw=1.4)
    # клин в торце топорища (сверху головы, со стороны рабочего конца)
    it.part('Wedge', K.box((0.006, 0.030, 0.006), 0.0015, (0, 0, FX_TOP - 0.005)), M_FWEDGE, 'Details', uvw=0.4)
    # стальная обойма под головой и резиновый наконечник-пятка
    col = Q.lathe_at([(0.0, -0.500), (0.0165, -0.500), (0.0175, -0.504), (0.0175, -0.530), (0.0160, -0.534)],
                     cap0=False, cap1=False)
    for v in col.verts:
        v.co.y *= 1.42
    it.part('Collar', col, M_FWEDGE, 'haft_a', uvw=0.3)
    cap = Q.lathe_at([(0.0185, 0.392), (0.0205, 0.400), (0.0205, 0.424), (0.0150, 0.432), (0.0, 0.434)], cap0=False)
    for v in cap.verts:
        v.co.y *= 1.42
    it.part('ButtCap', cap, W.rubber_pad('AxeRubber'), 'haft_b', uvw=0.3)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.36))
    it.empty('blade', (0, -0.186, FX_HZ), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.12), STOW_R)
    return it


# ======================================================================================================
# ---------- gun_sawnoff ----------
# Образец — горизонтальная двустволка (ИЖ-58 / «бокфлинт»), отпиленная: воронёные стволы коротко (свежий спил —
# светлое кольцо на дульном срезе), светлая колодка с ключом и предохранителем, два спуска в скобе, деревянное
# цевьё с насечкой; приклад отпилен до пистолетной рукояти — рукоять обмотана чёрной изолентой, на торце свежий
# спил, на левом боку резинка с двумя запасными патронами (латунь и красная гильза — акцент). Переломка: узел
# break с шарниром внизу у передка колодки. 0,62 м.
SB_Z = 0.072            # ось стволов
SB_X = 0.0168           # стволы — ±X (правый — −X)
SB_R = 0.0160
SB_Y0, SB_Y1 = -0.132, -0.500      # казённый срез и дульный срез
SB_HINGE = (0.0, -0.132, 0.042)


def build_sawnoff(off):
    it = IT.Item('gun_sawnoff', off)
    it.node('Body')
    it.node('break', SB_HINGE)
    it.node('Details')
    m_br = W.blued('SawBarrel', '#434C58', 21.0)
    m_cut = W.bright('SawCut', '#D6D9DC', 22.0)
    m_act = W.parker('SawAction', '#4C5054', 23.0)
    m_wd = W.wood('SawWood', '#B87A44', 24.0)
    m_fe = W.wood('SawFore', '#A86C3A', 25.0, extra=W.checker(0.0034, 0.35, '#3A2210'))
    m_cutw = W.wood('SawWoodCut', '#E2C08E', 26.0, along='X', width=0.06, contrast=1.6)
    m_tape = W.tape('SawTape', '#2A2C31', 'Y', 0.010, 27.0)
    m_brass = Q.brass('Brass')
    m_hull = Q.plastic('ShellHull', '#B23A2E', seed=28.0, gloss=0.5)
    m_band = W.polymer('SawBand', '#2E3034', 29.0)
    # стволы с латунными донцами не видны (закрыты) — трубы с дульным спилом
    for sx in (-1, 1):
        x = sx * SB_X
        it.part('Barrel', W.barrel(SB_R, SB_Y0, SB_Y1 + 0.006, SB_Z, x=x, cap0=True), m_br, 'break', uvw=1.1)
        it.part('CutRing', Q.cyl(SB_R + 0.0003, SB_Y1 + 0.006, SB_Y1, axis='Y', at=(x, 0, SB_Z), cap0=False,
                                 cap1=False), m_cut, 'break', uvw=0.2)
        W.crown(it, SB_Y1, SB_Z, SB_R + 0.0003, 0.0108, m_cut, 'break', x=x, chamfer=0.0008)
    it.part('Rib', K.box((0.012, SB_Y0 - SB_Y1 - 0.004, 0.008), 0.002, (0, (SB_Y0 + SB_Y1) / 2, SB_Z + 0.0145)),
            m_br, 'break', uvw=0.6)
    it.part('UnderRib', K.box((0.012, SB_Y0 - SB_Y1 - 0.004, 0.008), 0.002, (0, (SB_Y0 + SB_Y1) / 2,
                                                                             SB_Z - 0.0140)), m_br, 'break', uvw=0.6)
    it.part('Bead', Q.lathe_at([(0.0, SB_Z + 0.019), (0.0030, SB_Z + 0.020), (0.0034, SB_Z + 0.023),
                                (0.0, SB_Z + 0.026)], at=(0, SB_Y1 + 0.010, 0)), m_brass, 'Details', uvw=0.1)
    # подствольный крюк и цевьё с насечкой
    it.part('Lump', K.box((0.026, 0.044, 0.022), 0.004, (0, SB_Y0 - 0.022, SB_Z - 0.030)), m_br, 'break', uvw=0.5)
    fp = [(-0.150, 0.058), (-0.276, 0.058), (-0.290, 0.050), (-0.286, 0.034), (-0.268, 0.028), (-0.160, 0.029),
          (-0.146, 0.040)]
    it.part('Forend', Q.side(fp, 0.0215, 0.006, 4), m_fe, 'break', uvw=1.1)
    it.part('ForendIron', K.box((0.020, 0.030, 0.006), 0.002, (0, -0.164, 0.027)), m_act, 'break', uvw=0.1)
    # колодка: светлая сталь, «щёчки» сбоку, ось шарнира
    act = [(-0.134, 0.034), (-0.040, 0.030), (-0.030, 0.050), (-0.032, 0.094), (-0.050, 0.100), (-0.124, 0.096),
           (-0.134, 0.088), (-0.138, 0.060)]
    it.part('Action', Q.side(act, 0.0300, 0.006, 4), m_act, 'Body', uvw=1.0)
    it.part('HingePin', Q.cyl(0.0075, -0.031, 0.031, axis='X', at=(0, SB_HINGE[1], SB_HINGE[2])), m_act, 'Body',
            uvw=0.2)
    for sx in (-1, 1):
        it.part('Fence', Q.lathe_at([(0.0, -0.002), (0.016, -0.001), (0.018, 0.004), (0.0, 0.006)], axis='Y',
                                    at=(sx * SB_X, -0.134, SB_Z)), m_act, 'Details', uvw=0.1)
    it.part('TopLever', K.box((0.010, 0.040, 0.007), 0.002, (0.008, -0.040, 0.101), Matrix.Rotation(0.3, 4, 'Z')),
            m_br, 'Details', uvw=0.2)
    it.part('Safety', K.box((0.010, 0.014, 0.005), 0.0015, (0, -0.060, 0.1005)), m_br, 'Details', uvw=0.05)
    # два спуска в скобе
    W.guard_trigger(it, -0.100, -0.034, 0.032, 0.030, m=m_br, trig=False)
    for k, y in enumerate((-0.078, -0.062)):
        it.part('Trigger', K.tube([(0, y, 0.034), (0, y - 0.003, 0.022), (0, y + 0.001, 0.012), (0, y + 0.006, 0.009)],
                                  0.0040, 0.0022, seg=16, up=(1, 0, 0)), m_br, 'Details', uvw=0.2)
    # рукоять — отпиленный приклад, обмотан изолентой; торец — свежий спил
    gp = [(-0.046, 0.100), (-0.010, 0.096), (0.024, 0.076), (0.048, 0.034), (0.068, -0.020), (0.078, -0.062),
          (0.040, -0.076), (0.024, -0.034), (0.004, 0.006), (-0.022, 0.030), (-0.046, 0.032)]
    it.part('Grip', Q.side(gp, 0.0215, 0.007, 4), m_wd, 'Body', uvw=1.2)
    cut = K.prism([(0.0790, -0.063), (0.0405, -0.0775), (0.0395, -0.0755), (0.0770, -0.0610)], 0.0195)
    it.part('GripCut', cut, m_cutw, 'Body', uvw=0.5, smooth=False, wnormal=False)
    A, B = Vector((0, 0.022, 0.030)), Vector((0, 0.060, -0.066))
    pts = [tuple(A.lerp(B, k / 6)) for k in range(7)]
    it.part('Tape', K.tube(pts, [0.0232] * 7, [0.0200, 0.0204, 0.0208, 0.0212, 0.0216, 0.0220, 0.0224], seg=64,
                           up=(1, 0, 0), cap0=False, cap1=False), m_tape, 'Body', uvw=0.8)
    for p in it.parts[-1].data.vertices:            # витки рельефом: чуть волнистый край каждого витка
        t = (Vector(p.co) - A).dot((B - A).normalized())
        k = 1.0 + 0.04 * (0.5 + 0.5 * math.cos(t / 0.010 * 2 * math.pi))
        c = A + (B - A).normalized() * t
        p.co = c + (Vector(p.co) - c) * k
    # резинка с двумя запасными патронами на левом боку рукояти (+X)
    gc, ax = Vector((0.034, 0.040, -0.016)), (B - A).normalized()
    perp = Vector((0, ax.z, -ax.y))
    ga = math.atan2(-ax.y, ax.z)
    it.part('Band', K.box((0.004, 0.050, 0.014), 0.0015, (0, 0, 0), Matrix.Rotation(ga + math.pi / 2, 4, 'X')),
            m_band, 'Details', uvw=0.2)
    it.parts[-1].data.transform(K.T(tuple(gc + Vector((0.008, 0, 0)))))
    for s_ in (-1, 1):
        prof = [(0.0, -0.034), (0.0108, -0.034), (0.0108, -0.026), (0.0098, -0.025), (0.0098, 0.030), (0.0, 0.030)]
        bm = W._ORIG['lathe'](prof, 32, 'Z', [0, 0, 0, 1, 1], None, False, True)
        q = gc + perp * (s_ * 0.0118)
        IT.xf(bm, K.T(tuple(q)) @ Matrix.Rotation(ga, 4, 'X'))
        it.part('SpareShell', bm, [m_brass, m_hull], 'Details', uvw=0.5)
    d = Vector((0, -0.022, 0.006))                       # начало — середина рукояти (grip_r)
    K.shift(it, tuple(d))
    W.icon_view(it, 33.0, -30.0)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', tuple(Vector((0, -0.215, 0.043)) + d))
    it.empty('muzzle_r', tuple(Vector((-SB_X, SB_Y1, SB_Z)) + d))
    it.empty('muzzle_l', tuple(Vector((SB_X, SB_Y1, SB_Z)) + d))
    it.empty('stow', (-0.03, -0.15, 0.05), STOW_R)
    return it


# ======================================================================================================
# ---------- gun_hunting_rifle ----------
# Образец — болтовая охотничья винтовка («Маузер» / «Мосинка» на гражданке). Рецепт виден: ложа склеена из трёх
# досок разного тона (слои вдоль ложи, клеевые швы), прицел — трубка с кварцевой линзой (холодный блик) на
# проволочных креплениях, ремень — бирюзовая стропа. Воронёный ствол и коробка, рукоять затвора с шаром справа,
# магазинная коробка со скобой, затыльник, антабки, мушка с намушником, целик. 1,30 м.
RF_BZ = 0.058           # ось ствола
RF_SZ = 0.112           # ось прицела
RF_MZ = -0.940          # дульный срез


def three_boards(nt, p, n, c):
    """три доски: верхняя светлая, средняя темнее, нижняя — тёплая; клеевые швы — тонкие тёмные линии"""
    x, y, z = sepxyz(nt, p)
    wav = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 4.0, 1.0, (1, 0, 0)), 0.5), 0.006)
    zz = fm(nt, 'ADD', z, wav)
    c = mixc(nt, maprange(nt, zz, 0.012, 0.010, 0.0, 1.0), c, mixc(nt, 1.0, c, (0.58, 0.48, 0.40, 1), 'MULTIPLY'))
    c = mixc(nt, maprange(nt, zz, -0.022, -0.024, 0.0, 1.0), c, mixc(nt, 1.0, c, (1.25, 1.10, 0.90, 1), 'MULTIPLY'))
    seam = fm(nt, 'MAXIMUM', K.band(nt, zz, 0.0090, 0.0130, 0.0005), K.band(nt, zz, -0.0250, -0.0210, 0.0005))
    return mixc(nt, fm(nt, 'MULTIPLY', seam, 0.85), c, hx('#3A2414'))


def lens_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    r = K.radial(nt, p, 'Y', (0.0, RF_SZ))
    c = mixc(nt, maprange(nt, r, 0.006, 0.018, 0.0, 1.0), hx('#BFE6F2'), hx('#2F6F94'))
    d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', x, 0.006), fm(nt, 'SUBTRACT', x, 0.006)),
                          fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', z, RF_SZ + 0.007),
                             fm(nt, 'SUBTRACT', z, RF_SZ + 0.007))))
    return mixc(nt, maprange(nt, d, 0.0060, 0.0042, 0.0, 1.0), c, hx('#FFFFFF'))


def build_rifle(off):
    it = IT.Item('gun_hunting_rifle', off)
    it.node('Body')
    it.node('bolt', (0, -0.040, RF_BZ))
    it.node('Details')
    m_st = W.wood('RifleStock', '#C8925A', 31.0, extra=three_boards, contrast=2.0)
    m_br = W.blued('RifleSteel', '#424B58', 32.0)
    m_sc = W.polymer('ScopeTube', '#33373D', 33.0)
    m_lens = K.M('ScopeLens', dict(kind='own'), build=lens_build, gloss=0.9)
    m_wire = W.rusty('ScopeWire', '#6A5A4E', 34.0)
    # ложа: приклад (пистолетная шейка, гребень) и цевьё
    butt = [(0.360, 0.046), (0.300, 0.054), (0.150, 0.048), (0.060, 0.034), (0.020, 0.038), (-0.010, 0.046),
            (-0.010, 0.012), (-0.040, 0.002), (-0.040, -0.010), (0.000, -0.020), (0.030, -0.040), (0.056, -0.066),
            (0.092, -0.062), (0.112, -0.046), (0.360, -0.080), (0.368, -0.040), (0.368, 0.020)]
    it.part('Butt', Q.side(butt, 0.0220, 0.007, 4), m_st, 'Body', uvw=1.4)
    fore = [(-0.006, 0.052), (-0.230, 0.050), (-0.640, 0.046), (-0.656, 0.038), (-0.650, 0.020),
            (-0.620, 0.010), (-0.230, 0.004), (-0.110, 0.002), (-0.040, 0.006), (-0.006, 0.014)]
    it.part('Fore', Q.side(fore, 0.0180, 0.006, 4), m_st, 'Body', uvw=1.4)
    it.part('ButtPad', Q.side([(0.366, 0.050), (0.380, 0.048), (0.380, -0.084), (0.366, -0.082)], 0.0225, 0.004, 3),
            W.rubber_pad('RiflePad'), 'Body', uvw=0.5)
    # коробка, ствол (сужается), мушка с намушником, целик
    it.part('Receiver', W.barrel(0.0170, 0.004, -0.215, RF_BZ, cap0=True, cap1=True), m_br, 'Body', uvw=1.0)
    it.part('Port', K.box((0.004, 0.050, 0.012), 0.0015, (-0.0168, -0.100, RF_BZ + 0.004)), W.bore_mat(), 'Body',
            uvw=0.1)
    it.part('Barrel', Q.lathe_at([(0.0150, -0.215), (0.0130, -0.400), (0.0108, RF_MZ)], axis='Y', at=(0, 0, RF_BZ),
                                 cap0=False, cap1=False), m_br, 'Body', uvw=1.2)
    W.crown(it, RF_MZ, RF_BZ, 0.0108, 0.0058, m_br)
    it.part('SightBase', Q.cyl(0.0125, RF_MZ + 0.008, RF_MZ + 0.024, axis='Y', at=(0, 0, RF_BZ)), m_br, 'Details',
            uvw=0.1)
    W.front_sight(it, RF_MZ + 0.016, RF_BZ + 0.011, 0.012, m_br)
    it.part('Hood', Q.lathe_at([(0.0110, RF_MZ + 0.006), (0.0110, RF_MZ + 0.026)], axis='Y',
                               at=(0, 0, RF_BZ + 0.014), cap0=False, cap1=False), m_br, 'Details', uvw=0.1)
    for p in it.parts[-1].data.vertices:
        if p.co.z < RF_BZ + 0.012:
            p.co.z = RF_BZ + 0.012
    W.rear_sight(it, -0.330, RF_BZ + 0.012, m_br, h=0.010, w=0.018)
    # затвор: хвост сзади коробки, рукоять вправо (−X) с шаром
    it.part('BoltTail', W.barrel(0.0120, 0.004, 0.036, RF_BZ, cap0=False, cap1=True), m_br, 'bolt', uvw=0.4)
    it.part('BoltArm', K.tube([(-0.010, -0.010, RF_BZ), (-0.032, -0.002, RF_BZ - 0.010),
                               (-0.042, 0.002, RF_BZ - 0.018)], 0.0048, seg=16, up=(0, 1, 0)), m_br, 'bolt', uvw=0.3)
    it.part('BoltKnob', geo.bm_ico(0.0100, 3), m_br, 'bolt', uvw=0.3)
    it.parts[-1].data.transform(K.T(-0.045, 0.003, RF_BZ - 0.021))
    # магазинная коробка со скобой
    it.part('Floorplate', K.box((0.024, 0.090, 0.008), 0.0025, (0, -0.110, 0.000)), m_br, 'Body', uvw=0.3)
    W.guard_trigger(it, -0.090, -0.018, 0.004, 0.030, m=m_br)
    # прицел: трубка, объектив с кварцевой линзой, крепления, перемотанные проволокой
    W.scope(it, -0.040, -0.314, RF_SZ, 0.0130, 0.0195, 0.0160, m_sc, lens_mat=m_lens, rings=(-0.080, -0.210),
            ring_base_z=RF_BZ + 0.012, turrets=True)
    for yy in (-0.080, -0.210):
        it.part('MountWire', K.ring(0.0175, 0.0020, 24, 6, (0, yy + 0.010, RF_SZ), Matrix.Rotation(rad(90), 4, 'X')),
                m_wire, 'Details', uvw=0.2)
    # ремень и антабки
    a = W.swivel(it, -0.560, 0.004)
    b = W.swivel(it, 0.250, -0.058)
    W.sling(it, a, b, 0.12, 0.014, m=W.strap('RifleSling', '#1FA8A0'))
    d = Vector((0, -0.034, 0.018))                       # начало — пистолетная шейка (grip_r)
    K.shift(it, tuple(d))
    W.icon_view(it)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', tuple(Vector((0, -0.420, 0.012)) + d))
    it.empty('muzzle', tuple(Vector((0, RF_MZ, RF_BZ)) + d))
    it.empty('eject', tuple(Vector((-0.018, -0.100, RF_BZ + 0.006)) + d), (0, rad(-90), 0))
    it.empty('fx_glint', tuple(Vector((0, -0.316, RF_SZ)) + d))
    it.empty('stow', tuple(Vector((-0.03, -0.20, 0.05)) + d), STOW_R)
    return it


# ======================================================================================================
# ---------- ammo_steel ----------
# Образец — картонная коробка патронов, перетянутая бечёвкой крест-накрест с узлом сверху; спереди окошко, в нём
# ровный ряд серых стальных патронов (головками вверх); синяя полоса-клеймо через крышку и бока. Тона: светлый
# картон / серые гильзы / синяя полоса. 0,16 × 0,10 × 0,08. Начало — центр коробки.
AW, AD, AH = 0.160, 0.100, 0.080


def ammo_front_img():
    c = K.canvas(320, 160)
    # окошко: тёмная прорезь, в ней 9 патронов (серые гильзы, тёмные пули сверху)
    c.rect(0.10, 0.22, 0.90, 0.72, '#2A2622', r=0.02)
    for i in range(9):
        u = 0.15 + i * 0.0875
        c.rect(u - 0.030, 0.24, u + 0.030, 0.56, '#A9ADB0', r=0.010)
        c.rect(u - 0.030, 0.24, u - 0.012, 0.56, '#C9CDD0')
        c.rect(u - 0.024, 0.56, u + 0.024, 0.66, '#5C6064', r=0.020)
        c.circle(u, 0.66, 0.024, '#5C6064')
    # надписи и синяя полоса снизу
    c.rect(0.0, 0.00, 1.0, 0.14, '#2E5FB0')
    K.scribble(c, 0.12, 0.88, 0.70, 2, 0.08, '#4A3E30', w=0.03, seed=3)
    return c.image('ammo_front')


def ammo_top_img():
    c = K.canvas(320, 200)
    c.rect(0.0, 0.40, 1.0, 0.62, '#2E5FB0')                  # синяя полоса через крышку
    c.rect(0.06, 0.70, 0.40, 0.92, '#2E5FB0', r=0.02)        # клеймо-штамп
    c.rect(0.08, 0.73, 0.38, 0.89, '#C9B088', r=0.02)
    c.circle(0.15, 0.81, 0.045, '#2E5FB0', ring=0.018)
    c.rect(0.22, 0.79, 0.35, 0.83, '#2E5FB0')
    K.scribble(c, 0.50, 0.85, 0.94, 2, 0.08, '#4A3E30', w=0.025, seed=5)
    K.wear_alpha(c, 6, 9, 0.72, 0.6)
    return c.image('ammo_top')


IMG_AFRONT = ammo_front_img()
IMG_ATOP = ammo_top_img()


def carton_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    c = IT.decal(nt, c, IMG_AFRONT, p, (-AW / 2, -AD / 2 - 0.001, -AH / 2), (1, 0, 0), (0, 0, 1), AW, AH,
                 normal_axis=(1, -1))
    c = IT.decal(nt, c, IMG_ATOP, p, (-AW / 2, -AD / 2, AH / 2), (1, 0, 0), (0, 1, 0), AW, AD, normal_axis=(2, 1))
    # синяя полоса на боках и сзади (продолжение полосы крышки)
    side = fm(nt, 'MULTIPLY', K.band(nt, y, -AD / 2 + 0.40 * AD, -AD / 2 + 0.62 * AD, 0.001),
              maprange(nt, fm(nt, 'ABSOLUTE', sepxyz(nt, texco(nt, None).outputs['Normal'])[2]), 0.5, 0.3, 0.0, 1.0))
    c = mixc(nt, side, c, hx('#2E5FB0'))
    # потёртые углы — темнее, пятна влаги
    return K.spots(nt, p, c, '#8E7350', 0.45, 12.0, 41.0)


M_CARTON = M('Carton', gen('#CDB287', 'plastic_ivory', sat=0.25, width=0.15, keep=(0.07, 0.05), edge=0.35,
                           edge_col='#8E7654', bump=0.3),
             build=worn('#CDB287', '#A68B62', '#D8C098', edge_thr=0.55, nscale=10.0, seed=41.0, fade_amt=0.3,
                        extra=carton_extra))
M_TWINE = M('Twine', gen('#7A5E3A', 'rubber_black', sat=0.3, width=0.04, edge=0.2, bump=0.5),
            build=worn('#7A5E3A', nscale=40.0, seed=42.0))


def build_ammo(off):
    it = IT.Item('ammo_steel', off)
    it.node('Body')
    it.node('Details')
    bm = K.box((AW, AD, AH), 0.005)
    for v in bm.verts:                                   # картон чуть просел посередине крышки
        if v.co.z > 0 and abs(v.co.x) < AW * 0.4:
            v.co.z -= 0.0015
    it.part('Box', bm, M_CARTON, 'Body', uvw=1.6)
    # крышка-клапан: тонкий нахлёст сверху по краю
    it.part('Flap', K.box((AW + 0.002, 0.020, 0.004), 0.0015, (0, AD / 2 - 0.009, AH / 2 + 0.0005)), M_CARTON,
            'Body', uvw=0.8)
    # бечёвка: петля вдоль и петля поперёк, узел сверху
    for ax, L, W in (('X', AW, AD), ('Y', AD, AW)):
        hw, hh = (AD / 2 + 0.002, AH / 2 + 0.002) if ax == 'X' else (AW / 2 + 0.002, AH / 2 + 0.002)
        pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh), (-hw, -hh)]
        if ax == 'X':
            pts3 = [(0.012, a, b) for a, b in pts]
        else:
            pts3 = [(a, -0.010, b) for a, b in pts]
        it.part('Twine' + ax, K.tube(pts3, 0.0024, seg=6, up=(1, 0, 0) if ax == 'X' else (0, 1, 0), cap0=False,
                                     cap1=False), M_TWINE, 'Details', uvw=0.4)
    it.part('Knot', geo.bm_ico(0.0062, 2), M_TWINE, 'Details', uvw=0.3)
    for sgn in (-1, 1):                                  # бантик: две петли
        it.part('Bow', K.ring(0.011, 0.0022, 24, 6, (0.012 + sgn * 0.011, -0.010, AH / 2 + 0.006),
                              Matrix.Rotation(rad(80), 4, 'X') @ Matrix.Diagonal((1.0, 0.55, 1.0, 1.0))), M_TWINE,
                'Details', uvw=0.3)
    it.parts[-1].data.transform(K.T(0.012, -0.010, AH / 2 + 0.004))
    it.part('KnotEnd', K.tube([(0.014, -0.010, AH / 2 + 0.004), (0.030, -0.022, AH / 2 + 0.003),
                               (0.044, -0.028, AH / 2 + 0.0025)], 0.0018, seg=4), M_TWINE, 'Details', uvw=0.3)
    it.empty('grip_r', (0, 0, 0))
    return it


# ======================================================================================================
# ---------- thr_can_grenade ----------
# Образец — консервная банка с запаянной крышкой, туго обмотанная по спирали проволокой (поверх — две петли
# через крышку), из пробитой крышки торчит белый тканевый фитиль с махрами. Обрывок бумажной этикетки — выцветший.
# Тона: светлая жесть / тёмная проволока / белый фитиль. 0,15 × 0,15 × 0,18. Начало — центр дна.
GR, GH = 0.058, 0.128


def grenade_tin_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    ang = K.angle(nt, p, 'Z')
    tear = noise(nt, p, 10.0, 2.0, (6, 2, 2))
    lab = fm(nt, 'MULTIPLY', K.band(nt, z, 0.035, 0.092, 0.002),
             maprange(nt, fm(nt, 'ADD', fm(nt, 'ABSOLUTE', fm(nt, 'ADD', ang, 0.6)), fm(nt, 'MULTIPLY', tear, 0.9)),
                      1.6, 1.4, 0.0, 1.0))
    c = mixc(nt, lab, c, hx('#CDBE98'))
    c = K.rust_spots(nt, p, c, 0.6, 9.0, 51.0, '#8A5A36', thr=0.58)
    # нагар у отверстия фитиля
    return c


def fuse_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    c = mixc(nt, maprange(nt, noise(nt, p, 60.0, 2.0), 0.35, 0.65, 0.0, 1.0), hx('#F0EDE4'), hx('#D8D3C6'))
    # пропитанный низ у крышки — сероватый, кончик опалён
    c = mixc(nt, maprange(nt, z, GH + 0.010, GH + 0.004, 0.0, 0.6), c, hx('#8E8A80'))
    return mixc(nt, maprange(nt, z, GH + 0.058, GH + 0.064, 0.0, 0.9), c, hx('#3A3632'))


M_GTIN = M('GrenadeTin', gen('#8E908C', 'steel_dull', sat=0.2, width=0.15, keep=(0.07, 0.05), edge=0.4),
           build=worn('#8E908C', '#6E706C', '#989A96', edge_thr=0.5, nscale=12.0, seed=51.0, fade_amt=0.2,
                      extra=grenade_tin_extra), gloss=0.4)
M_GWIRE = M('GrenadeWire', gen('#3A3836', 'steel_dull', sat=0.1, width=0.05, edge=0.4), build=worn('#3A3836', nscale=30.0, seed=52.0),
             gloss=0.3)
M_FUSE = M('Fuse', dict(kind='own'), build=fuse_build)
M_SOLDER = M('Solder', gen('#8E9294', 'steel_dull', sat=0.1, width=0.04), build=worn('#8E9294', nscale=50.0),
             gloss=0.5)


def build_grenade(off):
    it = IT.Item('thr_can_grenade', off)
    it.node('Body')
    it.node('Details')
    prof = [(0.0, 0.0), (GR - 0.003, 0.0), (GR, 0.004), (GR, GH - 0.005), (GR + 0.0025, GH - 0.002),
            (GR + 0.0025, GH), (GR - 0.003, GH + 0.001), (GR - 0.004, GH - 0.003), (0.0, GH - 0.003)]
    it.part('Can', K.lathe(prof, seg=64, cap0=False, cap1=False), M_GTIN, 'Body', uvw=1.3)
    # пайка вокруг отверстия фитиля — бугор олова
    it.part('Solder', K.lathe([(0.0, GH + 0.002), (0.010, GH + 0.001), (0.016, GH - 0.003)], seg=10, cap0=False,
                              cap1=False, at=(0.008, 0.004, 0)), M_SOLDER, 'Body', uvw=0.5)
    # проволока: спираль по боку и две петли через крышку
    it.part('Coil', IT.bm_helix(0.016, GH - 0.014, GR + 0.0035, 0.024, 0.0030, seg=4, ppt=10), M_GWIRE, 'Body',
            uvw=0.9)
    for a in (0.0, 90.0):
        pts = []
        for i in range(17):
            t = i / 16
            ang = math.pi * t
            pts.append((math.cos(ang) * (GR + 0.005), 0.0, GH * 0.55 + math.sin(ang) * (GH * 0.45 + 0.004)))
        bm = K.tube(pts, 0.0028, seg=4, up=(0, 1, 0))
        IT.xf(bm, Matrix.Rotation(rad(a + 20), 4, 'Z'))
        it.part('Loop', bm, M_GWIRE, 'Body', uvw=0.5)
    # фитиль: скрученная белая ткань, изогнут, кончик с махрами
    pts = [(0.008, 0.004, GH - 0.004), (0.008, 0.004, GH + 0.022), (0.013, 0.000, GH + 0.042),
           (0.024, -0.008, GH + 0.056), (0.034, -0.012, GH + 0.062)]
    it.part('Fuse', K.tube(pts, [0.0072, 0.0068, 0.0064, 0.0064, 0.0074], seg=6, up=(0, 0, 1), jit=0.12, seed=3),
            M_FUSE, 'Body', uvw=0.7)
    for k in range(3):
        a = rad(120 * k + 10)
        it.part('Fray', K.tube([(0.034, -0.012, GH + 0.062),
                                (0.034 + 0.010 * math.cos(a) + 0.006, -0.012 + 0.010 * math.sin(a) - 0.002,
                                 GH + 0.066)], 0.0018, seg=3), M_FUSE, 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, GH * 0.5))
    it.empty('fuse', (0.036, -0.013, GH + 0.063))
    return it


# ======================================================================================================
BUILDERS = {'wpn_machete': build_machete, 'wpn_fireaxe': build_fireaxe, 'gun_sawnoff': build_sawnoff,
            'gun_hunting_rifle': build_rifle, 'ammo_steel': build_ammo, 'thr_can_grenade': build_grenade}
ORDER = ['wpn_machete', 'wpn_fireaxe', 'gun_sawnoff', 'gun_hunting_rifle', 'ammo_steel', 'thr_can_grenade']
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((1.5 * k, 0.0, 0.0))
K.finish(HERE, 'items_p1a', ORDER)

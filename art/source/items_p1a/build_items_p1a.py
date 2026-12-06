# Предметы P1, пакет 2а (поток 2) — оружие и боеприпасы, контейнер art/export/items_p1a.glb (общий атлас):
#   wpn_machete       — мачете из полотна ножовки: зубья пилы на обухе, крюк на носке, голубая краска пилы на пятке,
#                       рукоять — две плашки на гвоздях. 0,70 м, одной правой.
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
#
# Оси — lib/items_s2.py: начало — grip_r. Холодное: рабочий конец −Z, конец рукояти +Z, кромка бьёт в −Y, ±X —
# плоские стороны. Огнестрел: ствол −Y, верх +Z. Мелочи: дном на −Z, «лицом» (окошко, наклейка) к −Y.
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import geo, items_s2 as IT, items_p1 as K
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz

rad = math.radians
K.setup()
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
    edge = maprange(nt, y, -0.022, -0.028, 0.0, 1.0)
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
    # клинок: обух +Y, кромка −Y; к носку сужается, носок загнут крюком к кромке
    teeth = []
    zz, pitch = -0.108, 0.024
    while zz - pitch > -0.50:
        teeth += [(0.021, zz), (0.034, zz - pitch * 0.35)]
        zz -= pitch
    teeth += [(0.0205, zz)]
    poly = [(0.021, MH_Z0 + 0.004)] + teeth + [(0.017, -0.52), (0.014, -0.56), (0.008, -0.598),
            (-0.006, -0.624), (-0.026, -0.636), (-0.046, -0.630), (-0.058, -0.613), (-0.054, -0.603),
            (-0.045, -0.602), (-0.037, -0.588), (-0.034, -0.55), (-0.033, -0.40), (-0.031, -0.20),
            (-0.029, MH_Z0 + 0.004)]
    t_out = [0.0032 if a > 0.0 else 0.0011 for a, b in poly]
    bm = K.slab(poly, t_out, 0.0016, lambda a, b: 0.0036 if a > -0.012 else 0.0024)
    it.part('Blade', bm, M_MBLADE, 'head', uvw=1.3)
    # хвостовик в рукояти (виден в щели между плашками)
    it.part('Tang', K.box((0.007, 0.034, 0.168), 0.002, (0, -0.004, 0.0)), M_MTANG, 'haft_b', uvw=0.7)
    # плашки рукояти: контур с расширением у торца, полукруглые снаружи
    gp = [(-0.019, -0.084), (0.017, -0.084), (0.019, -0.02), (0.020, 0.05), (0.023, 0.078), (0.016, 0.092),
          (-0.010, 0.094), (-0.025, 0.084), (-0.022, 0.04), (-0.020, -0.02)]
    for sx in (-1, 1):
        bm = K.slab(gp, 0.0035, 0.005, 0.0062, off=sx * 0.0095)
        it.part('GripPlate', bm, M_MGRIP, 'haft_b', uvw=1.2)
        for zr in (-0.055, 0.0, 0.060):
            bm = geo.bm_cyl(0.0046, 0.004, 8, axis='X')
            IT.xf(bm, K.T(sx * 0.0175, -0.002, zr))
            it.part('Nail', bm, M_NAIL, 'Details', uvw=0.5)
    it.empty('grip_r', (0, 0, 0))
    it.empty('blade', (0, -0.034, -0.40), BLADE_R)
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
    hp = [(y * 1.06, dz * 1.25) for y, dz in hp]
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
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, 0.36))
    it.empty('blade', (0, -0.186, FX_HZ), BLADE_R)
    it.empty('stow', (-0.025, 0.0, -0.12), STOW_R)
    return it


# ======================================================================================================
# ---------- gun_sawnoff ----------
# Образец — горизонтальная двустволка-«вертикалка» наоборот (стволы рядом), отпиленная: стволы коротко (свежий
# срез — светлое кольцо), приклад — до пистолетной рукояти (срез светлый), рукоять обмотана тёмной тряпичной лентой,
# на ней резинка с двумя запасными патронами (латунные донца — акцент). Переломка: узел break с шарниром внизу у
# передка колодки; в казённике — латунные донца патронов. Тона: светлое дерево и срезы / тёмные стволы / латунь.
SB_Z = 0.083            # ось стволов
SB_X = 0.0172           # стволы — ±X (правый — −X)
SB_R = 0.0165
SB_Y0, SB_Y1 = -0.168, -0.535      # казённый срез и дульный срез
SB_HINGE = (0.0, -0.166, 0.052)


def saw_cut_extra(nt, p, n, c):
    return K.spots(nt, p, c, '#8E9092', 0.4, 50.0, 3.0)


def sawn_wood_extra(nt, p, n, c):
    c = K.spots(nt, p, c, '#7E5C3A', 0.5, 18.0, 6.0)
    # обмотка рукояти тёмной тряпичной лентой: витки поперёк шейки (только на рукояти, y > −0,02)
    x, y, z = sepxyz(nt, p)
    s_ = fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', y, -0.004), 0.67),
            fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', z, 0.048), -0.74))         # вдоль шейки от колодки
    reg = K.band(nt, s_, 0.004, 0.085, 0.002)
    turn = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', s_, fm(nt, 'MULTIPLY', x, 0.25)),
                                                                     0.016)), 0.5))
    wc = mixc(nt, maprange(nt, turn, 0.36, 0.46, 0.0, 1.0), hx('#3E4452'), hx('#262A33'))
    wc = K.spots(nt, p, wc, '#5A5E66', 0.5, 30.0, 8.0)
    return mixc(nt, reg, c, wc)


M_SBARREL = M('SawBarrel', gen('#3E4246', 'steel_dull', sat=0.25, width=0.18, keep=(0.10, 0.06), edge=0.4),
              build=worn('#3E4246', '#2C2F32', '#4A4E52', edge_thr=0.5, nscale=10.0, seed=21.0, fade_amt=0.2,
                         extra=lambda nt, p, n, c: K.rust_spots(nt, p, c, 0.45, 12.0, 21.0, '#6E4630', thr=0.60)),
              gloss=0.4)
M_SCUT = M('SawCut', gen('#D2D4CF', 'steel_dull', sat=0.1, width=0.05, edge=0.2), build=worn('#D2D4CF', nscale=40.0,
                                                                                               extra=saw_cut_extra),
           gloss=0.7)
M_BORE = K.flat('GunBore', '#141414')
M_SWOOD = M('SawWood', K.wood('#C49A66', length=0.25),
            build=worn('#C49A66', '#9C7648', '#D0A876', edge_thr=0.55, nscale=10.0, seed=22.0, fade_amt=0.2,
                       extra=sawn_wood_extra))
M_SWOODCUT = K.own('SawWoodCut', lambda nt, g: mixc(nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 40.0,
                                                                         2.0), 0.4, 0.6, 0.0, 1.0),
                                                   hx('#E2C08E'), hx('#D2AC78')))
M_SWRAP = M('SawWrap', gen('#3C4250', 'rubber_black', sat=0.4, width=0.08, edge=0.2, bump=0.4),
            build=worn('#3C4250', nscale=20.0, seed=23.0, fade_amt=0.3))
M_BRASS = M('Brass', gen('#C9923E', 'steel_dull', sat=0.0, width=0.05, edge=0.5),
            build=worn('#C9923E', '#A07030', '#E0AC5A', nscale=40.0, seed=24.0), gloss=0.6)
M_HULL = M('ShellHull', gen('#5C6B3E', 'plastic_graphite', sat=0.3, width=0.06), build=worn('#5C6B3E', nscale=30.0))
M_SBAND = K.flat('SawBand', '#2A2A2C')


def build_sawnoff(off):
    it = IT.Item('gun_sawnoff', off)
    it.node('Body')
    it.node('break', SB_HINGE)
    it.node('Details')
    # стволы: стальная труба, у среза — светлое кольцо (свежий спил), торец — светлое кольцо и тёмный канал
    for sx in (-1, 1):
        prof = [(0.0, SB_Y0), (SB_R * 0.80, SB_Y0), (SB_R, SB_Y0 - 0.002), (SB_R, SB_Y1 + 0.010),
                (SB_R + 0.0004, SB_Y1 + 0.009), (SB_R, SB_Y1), (0.0105, SB_Y1), (0.0105, SB_Y1 + 0.020),
                (0.0, SB_Y1 + 0.020)]
        bm = geo.bm_lathe([(r, -h) for r, h in prof], seg=12, axis='Y', mats=[1, 0, 0, 0, 2, 2, 3, 3],
                          cap0=False, cap1=False)
        # ось лейки Y: _ax('Y', a, b, h) = (b, h, a) → высота по Y; минус — чтобы стволы смотрели в −Y
        for v in bm.verts:
            v.co.y = -v.co.y
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        IT.xf(bm, K.T(sx * SB_X, 0, SB_Z))
        it.part('Barrel', bm, [M_SBARREL, M_BRASS, M_SCUT, M_BORE], 'break', uvw=1.1, smooth=True)
    # прицельная планка между стволами и мушка
    it.part('Rib', K.box((0.010, SB_Y0 - SB_Y1 - 0.004, 0.006), 0.0018, (0, (SB_Y0 + SB_Y1) / 2, SB_Z + 0.0135)),
            M_SBARREL, 'break', uvw=0.6)
    it.part('Bead', geo.bm_ico(0.0032, 1), M_BRASS, 'Details', uvw=0.3)
    it.parts[-1].data.transform(K.T(0, SB_Y1 + 0.006, SB_Z + 0.019))
    # подствольный крюк (у шарнира) и цевьё
    it.part('Lump', K.box((0.026, 0.040, 0.020), 0.004, (0, SB_Y0 - 0.020, SB_Z - 0.026)), M_SBARREL, 'break',
            uvw=0.7)
    fp = [(-0.192, 0.066), (-0.300, 0.066), (-0.312, 0.058), (-0.308, 0.043), (-0.290, 0.036), (-0.200, 0.037),
          (-0.188, 0.046)]
    it.part('Forend', K.slab(fp, 0.017, 0.006, 0.0225), M_SWOOD, 'break', uvw=1.1)
    # колодка: стальной блок с боковыми «щёчками»; спереди — шарнирная ось
    it.part('Action', K.box((0.054, 0.120, 0.064), 0.008, (0, -0.105, 0.076)), M_SBARREL, 'Body', uvw=1.0)
    bm = geo.bm_cyl(0.0075, 0.058, 10, axis='X')
    IT.xf(bm, K.T(*SB_HINGE))
    it.part('HingePin', bm, M_SBARREL, 'Body', uvw=0.4)
    # рукоять: отпиленный приклад, пистолетная форма; торец — свежий спил
    gp = [(-0.050, 0.104), (-0.010, 0.100), (0.030, 0.086), (0.060, 0.050), (0.086, 0.004), (0.098, -0.060),
          (0.062, -0.080), (0.040, -0.040), (0.016, 0.010), (-0.020, 0.036), (-0.050, 0.046)]
    it.part('Grip', K.slab(gp, 0.016, 0.007, 0.0215), M_SWOOD, 'Body', uvw=1.2)
    # спил торца: плоская пластина по нижнему краю рукояти
    cut = K.prism([(0.0985, -0.062), (0.0615, -0.0815), (0.0605, -0.0795), (0.0965, -0.0605)], 0.0185)
    it.part('GripCut', cut, M_SWOODCUT, 'Body', uvw=0.7, smooth=False, wnormal=False)
    # обмотка рукояти: тёмная тряпичная лента (кольца поперёк рукояти)
    GA = 0.73                                            # наклон рукояти: ось (0, −0,67, 0,74)
    # обмотка — в текстуре рукояти (sawn_wood_extra): лента по шейке
    # резинка с двумя запасными патронами на левом боку рукояти (+X)
    gc, perp = Vector((0, 0.030, 0.010)), Vector((0, 0.74, 0.67))
    it.part('Band', K.box((0.004, 0.056, 0.016), 0.0015, tuple(gc + Vector((0.0435, 0, 0))),
                          Matrix.Rotation(GA, 4, 'X')), M_SBAND, 'Details', uvw=0.4)
    for k, s_ in enumerate((-1, 1)):
        prof = [(0.0, -0.034), (0.0102, -0.034), (0.0102, -0.026), (0.0090, -0.025), (0.0090, 0.030),
                (0.0, 0.030)]
        bm = geo.bm_lathe(prof, seg=8, axis='Z', mats=[0, 0, 0, 1, 1], cap0=False, cap1=False)
        q = gc + perp * (s_ * 0.0112) + Vector((0.032, 0, 0))
        IT.xf(bm, K.T(tuple(q)) @ Matrix.Rotation(GA, 4, 'X'))
        it.part('SpareShell', bm, [M_BRASS, M_HULL], 'Details', uvw=0.6)
    # спуск, скоба, ключ переломки сверху
    it.part('Guard', K.tube([(0, -0.098, 0.044), (0, -0.098, 0.018), (0, -0.076, 0.008), (0, -0.048, 0.010),
                             (0, -0.040, 0.040)], 0.0062, 0.0024, seg=4, up=(1, 0, 0)), M_SBARREL, 'Details', uvw=0.5)
    it.part('Trigger', K.tube([(0, -0.078, 0.044), (0, -0.080, 0.030), (0, -0.074, 0.020)], 0.0042, 0.003, seg=4,
                              up=(1, 0, 0)), M_SBARREL, 'Details', uvw=0.4)
    it.part('TopLever', K.box((0.010, 0.036, 0.007), 0.002, (0.006, -0.036, 0.110), Matrix.Rotation(0.3, 4, 'Z')),
            M_SBARREL, 'Details', uvw=0.4)
    K.shift(it, (0, -0.036, -0.012))                     # начало — середина рукояти (grip_r)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, -0.286, 0.028))
    it.empty('muzzle_r', (-SB_X, SB_Y1 - 0.036, SB_Z - 0.012))
    it.empty('muzzle_l', (SB_X, SB_Y1 - 0.036, SB_Z - 0.012))
    it.empty('stow', (-0.03, -0.15, 0.05), STOW_R)
    return it


# ======================================================================================================
# ---------- gun_hunting_rifle ----------
# Образец — болтовая охотничья винтовка. Рецепт виден: ложа склеена из трёх досок разного тона (слои вдоль ложи),
# прицел — трубка с кварцевой линзой (холодный блик), ремень — бирюзовая ткань. Тона: светлая ложа / тёмный ствол /
# блик линзы и бирюзовый ремень. Износ «рабочее».
RF_BZ = 0.058           # ось ствола
RF_SZ = 0.108           # ось прицела
RF_MZ = -0.940          # дульный срез


def stock_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    # три доски: верхняя светлая, средняя темнее, нижняя — тёплая; клеевые швы — тонкие тёмные линии
    wav = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 4.0, 1.0, (1, 0, 0)), 0.5), 0.006)
    zz = fm(nt, 'ADD', z, wav)
    c = mixc(nt, maprange(nt, zz, 0.010, 0.012, 0.0, 1.0), hx('#8A5A34'), hx('#D8B27C'))
    c = mixc(nt, maprange(nt, zz, -0.024, -0.022, 1.0, 0.0), c, hx('#C0905A'))
    seam = fm(nt, 'MAXIMUM', K.band(nt, zz, 0.0094, 0.0126, 0.0006), K.band(nt, zz, -0.0246, -0.0214, 0.0006))
    c = mixc(nt, fm(nt, 'MULTIPLY', seam, 0.8), c, hx('#4A3220'))
    # волокна вдоль ложи
    gr = noise(nt, p, 30.0, 2.0, (2, 0, 0), stretch=(1.0, 0.08, 1.0))
    c = mixc(nt, maprange(nt, gr, 0.55, 0.65, 0.0, 0.25), c, hx('#6E4C30'))
    # затёртость у шейки (хват) и пятна грязи по низу приклада
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', y), 0.06, 0.02, 0.0, 1.0), 0.3), c, hx('#E2C08E'))
    return K.spots(nt, p, c, '#6A5034', 0.4, 9.0, 31.0)


def lens_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    r = K.radial(nt, p, 'Y', (0.0, RF_SZ))
    c = mixc(nt, maprange(nt, r, 0.006, 0.016, 0.0, 1.0), hx('#BFE6F2'), hx('#3D7FA0'))
    # блик — белое пятно слева сверху
    d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', x, 0.005), fm(nt, 'SUBTRACT', x, 0.005)),
                          fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', z, RF_SZ + 0.006),
                             fm(nt, 'SUBTRACT', z, RF_SZ + 0.006))))
    return mixc(nt, maprange(nt, d, 0.0055, 0.0040, 0.0, 1.0), c, hx('#FFFFFF'))


M_RSTOCK = M('RifleStock', dict(kind='own'), build=stock_build, bump=lambda nt: noise(
    nt, texco(nt, None).outputs['Object'], 30.0, 2.0, stretch=(1.0, 0.08, 1.0)), bump_strength=0.3,
             bump_distance=0.001)
M_RSTEEL = M('RifleSteel', gen('#3F4347', 'steel_dull', sat=0.25, width=0.2, keep=(0.10, 0.06), edge=0.4),
             build=worn('#3F4347', '#2C2F32', '#4B4F53', edge_thr=0.5, nscale=8.0, seed=31.0, fade_amt=0.2,
                        extra=lambda nt, p, n, c: K.rust_spots(nt, p, c, 0.35, 9.0, 31.0, '#6E4630', thr=0.62)),
             gloss=0.4)
M_RSCOPE = M('ScopeTube', gen('#2E3236', 'plastic_graphite', sat=0.3, width=0.12, edge=0.35),
             build=worn('#2E3236', nscale=14.0, seed=32.0, fade_amt=0.3), gloss=0.3)
M_LENS = M('ScopeLens', dict(kind='own'), build=lens_build, gloss=0.9)
M_SLING = M('RifleSling', gen('#1FA8A0', 'plastic_ivory', sat=0.2, width=0.06, keep=(0.05, 0.05), edge=0.15,
                              bump=0.4),
            build=worn('#1FA8A0', '#16807A', '#3CB8B0', nscale=12.0, seed=33.0, fade_amt=0.4,
                       extra=lambda nt, p, n, c: K.spots(nt, p, c, '#17807A', 0.5, 16.0, 33.0)))
M_WIREW = M('ScopeWire', dict(kind='wire'), build=worn('#5A4A3E', nscale=30.0, seed=34.0), gloss=0.1)


def build_rifle(off):
    it = IT.Item('gun_hunting_rifle', off)
    it.node('Body')
    it.node('bolt', (0, -0.040, RF_BZ))
    it.node('Details')
    # ложа: профиль сбоку (y, z), толщина 0,044 у приклада, 0,036 у цевья (две части — разная толщина)
    butt = [(0.360, 0.046), (0.300, 0.052), (0.150, 0.046), (0.060, 0.032), (0.020, 0.036), (-0.010, 0.044),
            (-0.010, 0.012), (-0.040, 0.002), (-0.040, -0.010), (0.000, -0.020), (0.030, -0.040), (0.056, -0.064),
            (0.090, -0.060), (0.110, -0.044), (0.360, -0.076), (0.366, -0.040), (0.366, 0.020)]
    it.part('Butt', K.slab(butt, 0.016, 0.008, 0.0220), M_RSTOCK, 'Body', uvw=1.0)
    fore = [(-0.006, 0.050), (-0.230, 0.048), (-0.640, 0.044), (-0.655, 0.036), (-0.650, 0.020),
            (-0.620, 0.010), (-0.230, 0.004), (-0.110, 0.002), (-0.040, 0.006), (-0.006, 0.014)]
    it.part('Fore', K.slab(fore, 0.013, 0.006, 0.0180), M_RSTOCK, 'Body', uvw=1.0)
    # затыльник
    it.part('ButtPad', K.box((0.042, 0.010, 0.120), 0.004, (0, 0.368, -0.014), Matrix.Rotation(-0.10, 4, 'X')),
            M_RSCOPE, 'Body', uvw=0.6)
    # ствольная коробка и ствол
    bm = K.tube([(0, 0.000, RF_BZ), (0, -0.215, RF_BZ)], 0.0170, seg=12, up=(0, 0, 1))
    it.part('Receiver', bm, M_RSTEEL, 'Body', uvw=1.0)
    prof = [(0.0145, -0.215), (0.0125, -0.40), (0.0105, RF_MZ + 0.003), (0.0108, RF_MZ), (0.0055, RF_MZ),
            (0.0055, RF_MZ + 0.015), (0.0, RF_MZ + 0.015)]
    bm = geo.bm_lathe([(r, -h) for r, h in prof], seg=10, axis='Y', mats=[0, 0, 0, 0, 1, 1], cap0=False,
                      cap1=False)
    for v in bm.verts:
        v.co.y = -v.co.y
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    IT.xf(bm, K.T(0, 0, RF_BZ))
    it.part('Barrel', bm, [M_RSTEEL, M_BORE], 'Body', uvw=1.0)
    it.part('FrontSight', K.box((0.005, 0.014, 0.012), 0.0015, (0, RF_MZ + 0.012, RF_BZ + 0.014)), M_RSTEEL,
            'Details', uvw=0.3)
    # затвор: хвост сзади коробки и рукоять вправо (−X) с шаром
    bm = K.tube([(0, 0.000, RF_BZ), (0, 0.030, RF_BZ)], 0.0115, seg=10, up=(0, 0, 1))
    it.part('BoltTail', bm, M_RSTEEL, 'bolt', uvw=0.6)
    bm = K.tube([(-0.008, -0.010, RF_BZ), (-0.040, 0.000, RF_BZ - 0.016)], 0.0048, seg=6, up=(0, 1, 0))
    it.part('BoltArm', bm, M_RSTEEL, 'bolt', uvw=0.5)
    bm = geo.bm_ico(0.0098, 1)
    IT.xf(bm, K.T(-0.044, 0.001, RF_BZ - 0.019))
    it.part('BoltKnob', bm, M_RSTEEL, 'bolt', uvw=0.5)
    # прицел: трубка, раструб объектива, окуляр; линза — кварц с бликом
    prof = [(0.0, -0.040), (0.0150, -0.040), (0.0160, -0.050), (0.0130, -0.070), (0.0130, -0.230),
            (0.0185, -0.270), (0.0195, -0.312), (0.0172, -0.314)]
    bm = geo.bm_lathe([(r, -h) for r, h in prof], seg=12, axis='Y', cap0=False, cap1=False)
    for v in bm.verts:
        v.co.y = -v.co.y
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    IT.xf(bm, K.T(0, 0, RF_SZ))
    it.part('Scope', bm, M_RSCOPE, 'Body', uvw=1.0)
    it.part('Lens', K.disc(0.0172, -0.3125, 12, up=False, dome=0.003, axis='Y', cx=RF_SZ, cy=0.0), M_LENS, 'Body',
            uvw=2.0, wnormal=False)
    # K.disc: ось Y → (b, h, a) = (cy + …, h, cx + …): центр x = cy, z = cx
    for yy in (-0.080, -0.200):
        it.part('ScopeMount', K.box((0.016, 0.016, 0.030), 0.003, (0, yy, (RF_BZ + RF_SZ) / 2)), M_RSTEEL, 'Body',
                uvw=0.5)
        it.part('MountWire', K.ring(0.0145, 0.0022, 10, 4, (0, yy, RF_SZ), Matrix.Rotation(rad(90), 4, 'X')),
                M_WIREW, 'Details', uvw=0.4)
    # спуск и скоба
    it.part('Guard', K.tube([(0, -0.090, 0.008), (0, -0.090, -0.012), (0, -0.064, -0.026), (0, -0.030, -0.024),
                             (0, -0.018, -0.004)], 0.0062, 0.0024, seg=4, up=(1, 0, 0)), M_RSTEEL, 'Details', uvw=0.4)
    it.part('Trigger', K.tube([(0, -0.062, 0.004), (0, -0.064, -0.010), (0, -0.058, -0.018)], 0.0042, 0.003, seg=4,
                              up=(1, 0, 0)), M_RSTEEL, 'Details', uvw=0.3)
    # ремень: от антабки под цевьём к антабке приклада, провисает; плоская лента 0,032
    a, b = Vector((0, -0.560, 0.006)), Vector((0, 0.250, -0.064))
    pts = []
    for i in range(11):
        t = i / 10
        q = a.lerp(b, t)
        q.z -= 0.115 * math.sin(math.pi * t)
        q.x = 0.004 * math.sin(math.pi * t)
        pts.append(q)
    it.part('Sling', K.tube(pts, 0.0035, 0.016, seg=4, up=(0, 0, 1)), M_SLING, 'Body', uvw=0.9)
    for q in (a, b):
        it.part('Swivel', K.ring(0.0075, 0.0018, 8, 4, tuple(q + Vector((0, 0, 0.002))),
                                 Matrix.Rotation(rad(90), 4, 'Y')), M_RSTEEL, 'Details', uvw=0.3)
    d = Vector((0, -0.034, 0.018))                       # начало — пистолетная шейка (grip_r)
    K.shift(it, tuple(d))
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', tuple(Vector((0, -0.420, 0.012)) + d))
    it.empty('muzzle', tuple(Vector((0, RF_MZ, RF_BZ)) + d))
    it.empty('eject', tuple(Vector((-0.018, -0.120, RF_BZ + 0.006)) + d), (0, rad(-90), 0))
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
        it.part('Twine' + ax, K.tube(pts3, 0.0022, seg=4, up=(1, 0, 0) if ax == 'X' else (0, 1, 0), cap0=False,
                                     cap1=False), M_TWINE, 'Details', uvw=0.4)
    it.part('Knot', geo.bm_ico(0.0062, 1), M_TWINE, 'Details', uvw=0.3)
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


M_GTIN = M('GrenadeTin', gen('#BDBEB8', 'steel_dull', sat=0.2, width=0.15, keep=(0.07, 0.05), edge=0.4),
           build=worn('#BDBEB8', '#8E8F8A', '#C8C8C2', edge_thr=0.5, nscale=12.0, seed=51.0, fade_amt=0.2,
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
    it.part('Can', K.lathe(prof, seg=18, cap0=False, cap1=False), M_GTIN, 'Body', uvw=1.3)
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

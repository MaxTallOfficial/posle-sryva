# Предметы P1, пакет 2б (поток 2) — снаряжение, контейнер art/export/items_p1b.glb (общий атлас):
#   tool_rod_1    — удочка тир 1: удилище из ореховой жерди (2,2 м), катушка из консервной банки на гвозде,
#                   кольца-пропускники из проволоки, обмотка хвата льняной нитью; кости rod_1…4, узел reel.
#   bobber        — поплавок: пробка с белым пером, под ней на леске грузило-гайка (отдельная модель).
#   tool_cutter_1 — резак-болгарка: корпус из обрезка трубы, мотор с медной обмоткой наружу, диск в кожухе из
#                   консервной банки, сзади хомутом прикручена обычная батарея (рецепт виден). 0,55 м.
#   tool_lantern  — фонарь: круглая автомобильная фара с рифлёным стеклом в жестяном корпусе, сзади на проволоке
#                   коробка батареи, хомут-клипса на лямку. 0,18 × 0,14 × 0,16.
#   pack_cloth    — тканевый рюкзак: мешок-«сидор» из небелёной ткани на верёвке, синяя заплатка.
#                   0,45 × 0,25 × 0,55.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p1b/build_items_p1b.py              (→ items_p1b.blend)
#   Blender -b art/source/items_p1b/items_p1b.blend --python art/source/items_p1b/export_items_p1b.py
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p1b.glb   (кадры)
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1b.glb kind=item \
#       roots=bobber,tool_cutter_1,tool_lantern,pack_cloth
#   … -- art/export/items_p1b.glb kind=item crop=auto crop_min=0.3 roots=tool_rod_1 focus=tool_rod_1:butt
#       (значок удочки — обрезанный кадр: хват с катушкой и поплавком вверху справа, бланк уходит в левый нижний угол)
#
# Оси — lib/items_s2.py: начало — grip_r. Инструменты: рабочий конец −Z (у удочки — кончик, у резака — диск),
# конец рукояти +Z; ±X — бока. Фонарь: свет в −Y, верх +Z, начало — клипса (strap). Рюкзак: спина (лямки) +Y,
# лицо с заплаткой −Y, начало — узел горловины (за неё несут).
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import geo, items_s2 as IT, items_p1 as K, items_q as R
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz

rad = math.radians
K.setup()
R.reset()
R.patch_round()        # круглое — 64 грани, мелочь < 1 см — 16, фаски в 2 сегмента (правило 2026-12-06)
M, gen, worn = K.M, K.gen, K.worn
STOW_R = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, -1))).to_euler()


# ======================================================================================================
# ---------- tool_rod_1 ----------
# Образец — самодельная удочка: очищенная ореховая жердь с сучками (светлая), у комля — остатки коры; катушка —
# тёмная консервная банка на гвозде-оси с ручкой из гнутого гвоздя, на ней намотана льняная леска; три кольца из
# проволоки, примотанные нитью. Тона: светлая жердь / тёмная банка / белое перо поплавка (bobber).
# Кости: rod_1 … rod_4 — цепочкой от хвата к кончику (игра гнёт удилище при вываживании).
RD_BUTT, RD_TIP = 0.26, -1.94
RD_BONES = [-0.16, -0.62, -1.06, -1.48]      # точки костей rod_1…4 (по Z)


def rod_r(z):
    t = (RD_BUTT - z) / (RD_BUTT - RD_TIP)
    return 0.0165 * (1 - t) + 0.0042 * t


def rod_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # остатки коры у комля пятнами, сучки — тёмные кружки
    bark = fm(nt, 'MULTIPLY', maprange(nt, z, 0.02, 0.12, 0.0, 1.0),
              maprange(nt, noise(nt, p, 14.0, 2.0, (3, 1, 0)), 0.45, 0.50, 0.0, 1.0))
    c = mixc(nt, bark, c, hx('#6E5A44'))
    knot = maprange(nt, noise(nt, p, 22.0, 1.0, (7, 7, 0), stretch=(1.0, 1.0, 0.4)), 0.70, 0.73, 0.0, 0.8)
    return mixc(nt, knot, c, hx('#7A5E3E'))


def reel_build(nt, g):
    """банка-катушка: тёмная краска, на середине — намотанная светлая леска витками"""
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    c = hx('#3B4046')
    c = K.rust_spots(nt, p, c, 0.6, 30.0, 61.0, '#6E4630', thr=0.6)
    lx = fm(nt, 'SUBTRACT', x, RL_C[0])
    wound = K.band(nt, lx, -0.018, 0.018, 0.001)
    r = K.radial(nt, p, 'X', (RL_C[1], RL_C[2]))
    wound = fm(nt, 'MULTIPLY', wound, maprange(nt, r, 0.034, 0.036, 0.0, 1.0))
    turns = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', lx, 0.003)), 0.5))
    lc = mixc(nt, maprange(nt, turns, 0.30, 0.48, 0.0, 1.0), hx('#E6DCC4'), hx('#B8AC92'))
    return mixc(nt, wound, c, lc)


RL_C = (0.0, 0.058, 0.075)       # центр катушки (x, y, z)

M_ROD = R.wood('RodPole', '#D2BC90', axis='Z', length=0.5, seed=61.0, extra=rod_extra, grain_scale=30.0)
M_REEL = M('RodReel', dict(kind='own'), build=reel_build, gloss=0.3)
M_LINEN = R.cloth('LinenCord', '#E2D8BE', pitch=0.002, seed=62.0, width=0.03,
                  extra=R.chain(R.turns('Z', 0.0035, 0.55, '#8A7E62'), R.spots('#B8AC90', 0.5, 40.0, 62.0)))
M_NAIL = R.dark_metal('NailIron', '#6E7072', seed=63.0)
M_WIRE = R.dark_metal('GuideWire', '#5A5652', seed=64.0)
M_BLOCK = R.wood('ReelBlock', '#9E7A52', axis='Z', length=0.1, seed=65.0, tile='wood_dark_oily', grain_scale=70.0)


def cork_build(nt, g):
    p = texco(nt, None).outputs['Object']
    c = mixc(nt, maprange(nt, noise(nt, p, 120.0, 2.0), 0.3, 0.7, 0.0, 1.0), hx('#C9A672'), hx('#A88454'))
    c = mixc(nt, maprange(nt, noise(nt, p, 260.0, 1.0, (4, 4, 4)), 0.68, 0.72, 0.0, 0.7), c, hx('#6E5434'))
    z = sepxyz(nt, p)[2]
    c = mixc(nt, maprange(nt, z, -0.004, -0.010, 0.0, 0.45), c, hx('#7E6A4E'))     # подмокший низ
    paint = mixc(nt, maprange(nt, noise(nt, p, 90.0, 1.0, (9, 9, 9)), 0.66, 0.70, 0.0, 1.0), hx('#2E6BC6'),
                 hx('#C9A672'))                                                      # синяя краска, облезла точками
    return mixc(nt, maprange(nt, z, 0.006, 0.008, 0.0, 1.0), c, paint)


def feather_build(nt, g):
    p = texco(nt, None).outputs['Object']
    z = sepxyz(nt, p)[2]
    c = mixc(nt, maprange(nt, noise(nt, p, 40.0, 1.0), 0.4, 0.6, 0.0, 1.0), hx('#F4F2EC'), hx('#E2DED4'))
    return mixc(nt, maprange(nt, z, 0.090, 0.094, 0.0, 1.0), c, hx('#2E3034'))


M_CORK = M('Cork', dict(kind='own'), build=cork_build)
M_FEATHER = M('Feather', dict(kind='own'), build=feather_build, gloss=0.2)


def cork_build_s(nt, g):
    p = texco(nt, None).outputs['Object']
    c = mixc(nt, maprange(nt, noise(nt, p, 120.0, 2.0), 0.3, 0.7, 0.0, 1.0), hx('#C9A672'), hx('#A88454'))
    c = mixc(nt, maprange(nt, noise(nt, p, 260.0, 1.0, (4, 4, 4)), 0.68, 0.72, 0.0, 0.7), c, hx('#6E5434'))
    z = sepxyz(nt, p)[2]
    paint = mixc(nt, maprange(nt, noise(nt, p, 90.0, 1.0, (9, 9, 9)), 0.66, 0.70, 0.0, 1.0), hx('#2E6BC6'),
                 hx('#C9A672'))
    return mixc(nt, maprange(nt, z, -0.3085, -0.3105, 0.0, 1.0), c, paint)          # синий верх (смотрит к −Z)


def feather_build_s(nt, g):
    p = texco(nt, None).outputs['Object']
    z = sepxyz(nt, p)[2]
    c = mixc(nt, maprange(nt, noise(nt, p, 40.0, 1.0), 0.4, 0.6, 0.0, 1.0), hx('#F4F2EC'), hx('#E2DED4'))
    return mixc(nt, maprange(nt, z, -0.378, -0.382, 0.0, 1.0), c, hx('#2E3034'))


M_CORK_S = M('CorkStow', dict(kind='own'), build=cork_build_s)          # поплавок на удочке (без «ватерлинии»)
M_FEATHER_S = M('FeatherStow', dict(kind='own'), build=feather_build_s, gloss=0.2)

def build_rod(off):
    it = IT.Item('tool_rod_1', off)
    it.node('Body')
    it.node('reel', RL_C)
    par = None
    prev = 0.0
    for k, zb in enumerate(RD_BONES):
        it.node('rod_%d' % (k + 1), (0, 0, zb - prev), parent=par)
        par, prev = 'rod_%d' % (k + 1), zb
    it.node('Details')
    rnd = random.Random(61)
    # удилище: сегменты по костям; лёгкий изгиб и неровность жерди
    cuts = [RD_BUTT] + RD_BONES + [RD_TIP]
    nodes = ['Body'] + ['rod_%d' % (k + 1) for k in range(4)]
    for k in range(5):
        z0, z1 = cuts[k], cuts[k + 1]
        n = max(2, int(abs(z1 - z0) / 0.20) + 1)
        zs = [z0 + (z1 - z0) * i / (n - 1) for i in range(n)]
        pts = [(0.006 * math.sin(z * 2.1), 0.0, z) for z in zs]
        r = [rod_r(z) * (1.0 + 0.05 * math.sin(z * 37)) for z in zs]
        bm = K.tube(pts, r, seg=8 if k < 3 else 6, up=(0, 1, 0), cap0=(k == 0), cap1=(k == 4))
        it.part('Pole%d' % k, bm, M_ROD, nodes[k], uvw=0.9)
    # хват: обмотка льняной нитью
    bm = K.tube([(0, 0, 0.13), (0, 0, -0.10)], [rod_r(0.13) + 0.003, rod_r(-0.10) + 0.003], seg=8, up=(0, 1, 0),
                jit=0.05, seed=2, cap0=False, cap1=False)
    it.part('GripCord', bm, M_LINEN, 'Body', uvw=0.8)
    # катушка: колодка на жерди (+Y), гвоздь-ось по X, банка, ручка
    it.part('ReelBlock', K.box((0.030, 0.034, 0.090), 0.006, (0, 0.024, RL_C[2])), M_BLOCK, 'Body', uvw=0.6)
    for zz in (RL_C[2] - 0.036, RL_C[2] + 0.036):          # обмотка нитью — короткая гильза (витки в текстуре)
        rr = rod_r(zz) + 0.0030
        it.part('BlockCord', K.lathe([(rr - 0.002, zz - 0.006), (rr, zz - 0.005), (rr, zz + 0.005),
                                      (rr - 0.002, zz + 0.006)], seg=64, cap0=False, cap1=False, at=(0, 0.004, 0)),
                M_LINEN, 'Details', uvw=0.3)
    it.part('Axle', K.tube([(-0.034, RL_C[1], RL_C[2]), (0.036, RL_C[1], RL_C[2])], 0.0035, seg=6, up=(0, 0, 1)),
            M_NAIL, 'Body', uvw=0.3)
    it.part('ReelBracket', K.box((0.010, 0.040, 0.024), 0.003, (-0.030, 0.040, RL_C[2])), M_BLOCK, 'Body', uvw=0.3)
    prof = [(0.0, -0.024), (0.036, -0.024), (0.0385, -0.021), (0.0385, 0.021), (0.036, 0.024), (0.0, 0.024)]
    bm = geo.bm_lathe([(r, h) for r, h in prof], seg=14, axis='X', cap0=False, cap1=False)
    IT.xf(bm, K.T(*RL_C))
    it.part('ReelCan', bm, M_REEL, 'reel', uvw=1.4)
    it.part('Crank', K.tube([(0.026, RL_C[1], RL_C[2]), (0.030, RL_C[1] + 0.020, RL_C[2] + 0.012),
                             (0.046, RL_C[1] + 0.022, RL_C[2] + 0.014)], 0.0032, seg=5, up=(0, 0, 1)), M_NAIL, 'reel',
            uvw=0.3)
    # кольца-пропускники из проволоки (на сегментах костей)
    for k, zr in enumerate((-0.45, -0.95, -1.40, -1.80)):
        r0 = rod_r(zr)
        bm = K.ring(0.009, 0.0016, 8, 3, (0.006 * math.sin(zr * 2.1), r0 + 0.010, zr), Matrix.Rotation(rad(90), 4, 'X'))
        node = 'rod_%d' % (k + 1)
        it.part('Guide', bm, M_WIRE, node, uvw=0.2)
        rr = r0 + 0.0018
        it.part('GuideTie', K.lathe([(rr - 0.0015, zr - 0.007), (rr, zr - 0.006), (rr, zr + 0.006),
                                     (rr - 0.0015, zr + 0.007)], seg=64, cap0=False, cap1=False,
                                    at=(0.006 * math.sin(zr * 2.1), 0, 0)), M_LINEN, node, uvw=0.2)
    # круг 2: поплавок пристёгнут к удилищу у хвата (так носят удочку), леска от катушки — удочка узнаётся
    # на значке по катушке и поплавку. Отдельный узел bobber_stow: игра прячет его, когда поплавок заброшен
    # (заброшенный поплавок — отдельная модель bobber).
    it.node('bobber_stow', (0, 0.034, -0.30))
    BZ = Matrix.Translation((0.0, 0.034, -0.30)) @ Matrix.Rotation(rad(180), 4, 'X')
    prof = [(0.0, -0.034), (0.008, -0.031), (0.016, -0.022), (0.021, -0.008), (0.022, 0.004), (0.019, 0.016),
            (0.013, 0.026), (0.006, 0.032), (0.0, 0.034)]
    bm = K.lathe([(r * 0.9, h * 0.9) for r, h in prof], seg=64)
    IT.xf(bm, BZ)
    it.part('StowCork', bm, M_CORK_S, 'bobber_stow', uvw=1.2)
    bm = K.tube([(0, 0, 0.018), (0, 0, 0.090)], [0.0040, 0.0024], seg=16, up=(1, 0, 0))
    IT.xf(bm, BZ)
    it.part('StowQuill', bm, M_FEATHER_S, 'bobber_stow', uvw=0.6)
    bm = K.tube([(0, 0, -0.024), (0, 0, -0.036)], [0.0032, 0.0026], seg=16, up=(1, 0, 0))
    IT.xf(bm, BZ)
    it.part('StowQuillLow', bm, M_FEATHER_S, 'bobber_stow', uvw=0.3)
    # леска: с катушки вверх по удилищу к поплавку (тонкая — в Details)
    it.part('StowLine', K.tube([(0.0, RL_C[1] - 0.034, RL_C[2]), (0.0, 0.030, -0.10), (0.0, 0.034, -0.262)], 0.0012,
                               seg=4, up=(1, 0, 0)), M_LINEN, 'Details', uvw=0.1)
    it.empty('grip_r', (0, 0, 0))
    it.empty('grip_l', (0, 0, -0.42))
    zt = RD_TIP
    it.empty('tip', (0.006 * math.sin(zt * 2.1), 0, zt), (0.0, math.pi, 0.0))
    it.empty('stow', (-0.025, 0.0, -0.80), STOW_R)
    return it


# ---------- bobber ----------
# Поплавок из пробки (светлая, крупные поры), продетое гусиное перо — белое с тёмным кончиком; под пробкой на
# льняной леске — грузило-гайка. Начало — ватерлиния (середина пробки): игра ставит его на воду.
M_NUT = R.dark_metal('NutIron', '#6A6C6E', seed=71.0, extra=R.rust(0.5, 80.0, 71.0))


def build_bobber(off):
    it = IT.Item('bobber', off)
    it.node('Body')
    it.node('Details')
    # круг 2: пробка — вытянутая «груша» (как у настоящего самодельного поплавка), верх выкрашен синим
    prof = [(0.0, -0.034), (0.008, -0.031), (0.016, -0.022), (0.021, -0.008), (0.022, 0.004), (0.019, 0.016),
            (0.013, 0.026), (0.006, 0.032), (0.0, 0.034)]
    it.part('Cork', K.lathe(prof, seg=64), M_CORK, 'Body', uvw=1.4)
    it.part('Quill', K.tube([(0, 0, 0.020), (0, 0, 0.098)], [0.0042, 0.0026], seg=6, up=(1, 0, 0)), M_FEATHER, 'Body',
            uvw=0.8)
    it.part('QuillLow', K.tube([(0, 0, -0.028), (0, 0, -0.040)], [0.0035, 0.0028], seg=6, up=(1, 0, 0)), M_FEATHER,
            'Body', uvw=0.3)
    # леска к грузилу и гайка
    it.part('Line', K.tube([(0, 0, -0.040), (0.002, 0, -0.085)], 0.0011, seg=4, up=(1, 0, 0)), M_LINEN, 'Details',
            uvw=0.1)
    bm = geo.bm_lathe([(0.0062, -0.0035), (0.0062, 0.0035)], seg=6, axis='Z', cap0=True, cap1=True)
    IT.xf(bm, K.T(0.002, 0, -0.091))
    it.part('Nut', bm, M_NUT, 'Details', uvw=0.3, smooth=False, wnormal=False)
    it.empty('grip_r', (0, 0, 0))
    it.empty('line', (0, 0, 0.098))
    return it


# ======================================================================================================
# ---------- tool_cutter_1 ----------
# Образец — угловая шлифмашина «из гаража»: корпус — обрезок стальной трубы с тряпичной обмоткой хвата, посередине
# мотор с медной обмоткой наружу (между тремя стяжками), литой редуктор, диск в кожухе из половины консервной банки
# (светлый, с рёбрами), сбоку — ручка из болта с деревянной насадкой, сзади хомутом прикручена обычная батарея
# (свинцовая коробка с медными клеммами), провода к мотору. Тона: светлый кожух-банка / тёмный корпус / медь.
CT_DY, CT_DZ, CT_R = -0.046, -0.190, 0.078     # центр диска (смещён в −Y от редуктора), радиус


def copper_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    ph = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', z, 0.0045)), 0.5))
    c = mixc(nt, maprange(nt, ph, 0.30, 0.46, 0.0, 1.0), hx('#D88A48'), hx('#6A3A1E'))
    c = mixc(nt, maprange(nt, ph, 0.06, 0.16, 1.0, 0.0), c, hx('#F2B07A'))
    return mixc(nt, maprange(nt, noise(nt, p, 50.0, 2.0), 0.62, 0.66, 0.0, 0.7), c, hx('#6E9078'))


def guard_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # рёбра банки — светлые/тёмные кольца по радиусу на боку, вмятина-пятно, нагар от искр снизу
    c = K.spots(nt, p, c, '#7E7E78', 0.5, 14.0, 81.0)
    return K.rust_spots(nt, p, c, 0.5, 16.0, 82.0, '#8A5A36', thr=0.62)


def disc_build(nt, g):
    p = texco(nt, None).outputs['Object']
    r = K.radial(nt, p, 'Y', (0.0, CT_DZ))
    c = mixc(nt, maprange(nt, r, 0.060, 0.066, 0.0, 1.0), hx('#4E5256'), hx('#8A8E92'))     # затёртый край
    c = mixc(nt, maprange(nt, r, 0.024, 0.020, 0.0, 1.0), c, hx('#B9BCBE'))                 # шайба
    c = mixc(nt, maprange(nt, r, 0.008, 0.006, 0.0, 1.0), c, hx('#2A2A2A'))
    # волокна абразива — лёгкие радиальные штрихи
    ang = fm(nt, 'ARCTAN2', fm(nt, 'SUBTRACT', sepxyz(nt, p)[2], CT_DZ), sepxyz(nt, p)[0])
    st = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', ang, 0.21)), 0.5))
    return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, st, 0.40, 0.48, 0.0, 0.25),
                       maprange(nt, r, 0.026, 0.030, 0.0, 1.0)), c, hx('#2E3134'))


M_CBODY = R.dark_metal('CutterBody', '#3E4246', seed=81.0, extra=R.rust(0.4, 12.0, 83.0, '#6E4630', 0.6))
M_COPPER = M('MotorCopper', dict(kind='own'), build=copper_build, gloss=0.5)
M_GUARD = R.steel('CutterGuard', '#C4C5BF', axis='Y', seed=84.0, extra=guard_extra, width=0.08)
M_DISC = M('CutterDisc', dict(kind='own'), build=disc_build, gloss=0.3)
M_RAG = R.cloth('GripRag', '#8C8070', pitch=0.004, seed=85.0, width=0.08,
                extra=R.chain(R.turns('Z', 0.014, 0.45, '#4A4036', slant=2.0), R.spots('#5E5446', 0.5, 18.0, 85.0)))
M_BCASE = R.plastic('CutterBattery', '#34383C', 86.0, tile='plastic_graphite', grain_amt=0.35)
M_BLID = R.plastic('CutterBatLid', '#D6D2C6', 87.0)
M_TERM = R.steel('CopperTerm', '#C47A3F', seed=88.0, width=0.04)
M_CLAMP = R.steel('HoseClamp', '#B4B6B4', seed=89.0, width=0.04)
M_CABLE = R.rubber('CableBlack', '#2A2C2E', 90.0)
M_KNOB = R.wood('KnobWood', '#B08458', axis='X', length=0.1, seed=91.0, grain_scale=70.0)


def build_cutter(off):
    it = IT.Item('tool_cutter_1', off)
    it.node('Body')
    it.node('disc', (0, CT_DY, CT_DZ))
    it.node('battery', (0, 0.0, 0.205))
    it.node('Details')
    # корпус-труба: хват (сзади) с тряпичной обмоткой, мотор, переход к редуктору
    it.part('Tube', K.tube([(0, 0, 0.150), (0, 0, -0.030)], 0.026, seg=10, up=(0, 1, 0), cap0=True, cap1=False),
            M_CBODY, 'Body', uvw=1.0)
    it.part('Rag', K.tube([(0, 0, 0.120), (0, 0, -0.020)], 0.0295, seg=10, up=(0, 1, 0), jit=0.08, seed=4,
                          cap0=False, cap1=False), M_RAG, 'Body', uvw=0.9)
    it.part('Motor', K.tube([(0, 0, -0.030), (0, 0, -0.118)], 0.031, seg=10, up=(0, 1, 0), cap0=False, cap1=False),
            M_COPPER, 'Body', uvw=1.3)
    for k in range(3):
        a = rad(90 + 120 * k)
        it.part('MotorStrap', K.box((0.010, 0.010, 0.104), 0.003, (0.033 * math.cos(a), 0.033 * math.sin(a), -0.074),
                                    Matrix.Rotation(a, 4, 'Z')), M_CBODY, 'Body', uvw=0.5)
    for zz in (-0.030, -0.118):                              # стяжные кольца мотора — гильзы с фаской
        it.part('MotorRing', K.lathe([(0.030, zz - 0.006), (0.0345, zz - 0.005), (0.0365, zz - 0.003),
                                      (0.0365, zz + 0.003), (0.0345, zz + 0.005), (0.030, zz + 0.006)], seg=64,
                                     cap0=False, cap1=False), M_CBODY, 'Body', uvw=0.5)
    # редуктор: литой блок, шпиндель в −Y
    it.part('GearHead', K.box((0.060, 0.058, 0.070), 0.012, (0, -0.008, -0.158)), M_CBODY, 'Body', uvw=1.0)
    it.part('Spindle', K.tube([(0, -0.036, CT_DZ), (0, CT_DY - 0.006, CT_DZ)], 0.010, seg=8, up=(0, 0, 1)),
            M_CBODY, 'Body', uvw=0.3)
    # кожух из банки: дно (диск за кругом, +Y) и стенка на задней половине круга (к хвату, +Z)
    gr, gy0, gy1 = CT_R + 0.010, CT_DY + 0.010, CT_DY - 0.022
    it.part('GuardBack', K.disc(gr, -gy0, 18, up=True, axis='Y', cx=CT_DZ, cy=0.0), M_GUARD, 'Body', uvw=1.2,
            wnormal=False)
    # K.disc ось Y: координаты (b + cy, h, a + cx) — h = −y, нормаль +h; ниже переворачиваем по Y
    it.parts[-1].data.transform(Matrix.Scale(-1, 4, (0, 1, 0)))
    it.parts[-1].data.flip_normals()
    wall = bmesh.new()
    geo.layers(wall)
    seg = 48
    ra, rb = [], []
    for i in range(seg + 1):
        a = rad(-20 + 220 * i / seg)                       # дуга сверху (к хвату) с запасом
        x, z = gr * math.cos(a), CT_DZ + gr * math.sin(a)
        ra.append(wall.verts.new((x, gy0, z)))
        rb.append(wall.verts.new((x * 1.0, gy1, z)))
    for i in range(seg):
        wall.faces.new((ra[i], ra[i + 1], rb[i + 1], rb[i]))
    # закатанный край банки — валик
    K.shell_two_sided(wall, gap=0.0, axis=1)
    bmesh.ops.recalc_face_normals(wall, faces=wall.faces[:])
    it.part('GuardWall', wall, M_GUARD, 'Body', uvw=1.2, smooth=True, wnormal=False)
    pts = [(gr * math.cos(rad(-20 + 220 * i / seg)), gy1, CT_DZ + gr * math.sin(rad(-20 + 220 * i / seg)))
           for i in range(seg + 1)]
    it.part('GuardRim', K.tube(pts, 0.0035, seg=4, up=(0, 1, 0)), M_GUARD, 'Body', uvw=0.4)
    # диск
    bm = geo.bm_lathe([(0.0, -0.0025), (CT_R, -0.0025), (CT_R, 0.0025), (0.0, 0.0025)], seg=16, axis='Y',
                      cap0=False, cap1=False)
    IT.xf(bm, K.T(0, CT_DY, CT_DZ))
    it.part('Disc', bm, M_DISC, 'disc', uvw=1.6, smooth=False, wnormal=False)
    it.part('DiscNut', K.tube([(0, CT_DY - 0.0025, CT_DZ), (0, CT_DY - 0.010, CT_DZ)], 0.013, seg=6, up=(0, 0, 1)),
            M_CBODY, 'disc', uvw=0.3)
    # боковая ручка: болт в бок редуктора (+X) с деревянной насадкой
    it.part('SideBolt', K.tube([(0.030, -0.008, -0.150), (0.060, -0.008, -0.150)], 0.0065, seg=6, up=(0, 0, 1)),
            M_CBODY, 'Body', uvw=0.3)
    it.part('SideKnob', K.tube([(0.058, -0.008, -0.150), (0.150, -0.008, -0.150)], [0.017, 0.015], seg=8,
                               up=(0, 0, 1)), M_KNOB, 'Body', uvw=0.8)
    # батарея сзади: коробка с крышкой и клеммами, хомут вокруг трубы-корпуса и батареи
    it.part('BatCase', K.box((0.078, 0.060, 0.090), 0.007, (0, 0.0, 0.205)), M_BCASE, 'battery', uvw=1.0)
    it.part('BatLid', K.box((0.082, 0.064, 0.014), 0.005, (0, 0.0, 0.254)), M_BLID, 'battery', uvw=0.8)
    for sx in (-1, 1):
        it.part('Term', K.box((0.016, 0.016, 0.016), 0.003, (sx * 0.024, -0.014, 0.266)), M_TERM, 'battery', uvw=0.4)
    it.part('Clamp', K.tube([(0, 0, 0.0), (0, 0, 0.0001)], 1, seg=4), M_CLAMP, 'Details', uvw=0.1)
    it.parts[-1].data.clear_geometry()
    bpy.data.objects.remove(it.parts.pop(), do_unlink=True)
    it.part('ClampA', K.ring(0.031, 0.0035, 12, 4, (0, 0, 0.140)), M_CLAMP, 'Details', uvw=0.3)
    it.part('ClampB', K.box((0.084, 0.066, 0.010), 0.004, (0, 0.0, 0.180)), M_CLAMP, 'battery', uvw=0.4)
    it.part('ClampStrap', K.box((0.010, 0.006, 0.050), 0.002, (0.0, -0.032, 0.160)), M_CLAMP, 'Details', uvw=0.3)
    # провода от клемм к мотору (по боку корпуса)
    for sx, yy in ((-1, -0.020), (1, -0.024)):
        pts = [(sx * 0.024, -0.014, 0.272), (sx * 0.030, -0.040, 0.250), (sx * 0.022, -0.034, 0.140),
               (sx * 0.020, -0.034, 0.020), (sx * 0.012, -0.036, -0.030)]
        it.part('Cable', K.tube(pts, 0.0042, seg=5, up=(1, 0, 0)), M_CABLE, 'Details', uvw=0.4)
    it.empty('grip_r', (0, 0, 0.06))
    it.empty('grip_l', (0.110, -0.008, -0.150))
    it.empty('disc', (0, CT_DY, CT_DZ - CT_R), (0.0, math.pi, 0.0))
    it.empty('stow', (-0.03, 0.0, 0.0), STOW_R)
    K.shift(it, (0, 0, -0.06))
    it.empties['grip_r'].location = (0, 0, 0)
    return it


# ======================================================================================================
# ---------- tool_lantern ----------
# Образец — круглая автомобильная фара: рифлёное стекло (сетка призм) в хромированном ободке, жестяной корпус-чашка
# тёмного цвета, сзади на проволоке — коробка батареи (с двумя проводами), сверху хомут-клипса на лямку.
# Тона: светлое стекло / тёмный корпус / тёплый белый свет (свечение — материал LanternGlow, цвет и силу задаёт игра).
LN_R = 0.064                 # радиус стекла
LN_Y0 = -0.050               # плоскость стекла (свет в −Y)


def glass_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    # рифление: сетка призм — светлые и тёмные ромбы; по краю — тень ободка
    gu = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', x, 0.012)), 0.5))
    gv = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', z, LN_Z), 0.008)),
                               0.5))
    # круг 2: выключенная фара — серо-голубое стекло с призмами, за ним тёмный отражатель (в атлас); раньше стекло
    # было почти белым и вместе с картой свечения горело белым пятном на значке днём
    c = mixc(nt, maprange(nt, fm(nt, 'ADD', gu, gv), 0.30, 0.70, 0.0, 1.0), hx('#B4C2C6'), hx('#5E6E76'))
    r = K.radial(nt, p, 'Y', (LN_Z, 0.0))
    c = mixc(nt, maprange(nt, r, 0.016, 0.010, 0.0, 1.0), c, hx('#E8D8A8'))                 # лампа в центре
    c = mixc(nt, maprange(nt, r, 0.050, 0.062, 0.0, 0.6), c, hx('#3E4448'))
    # блик на стекле: косая светлая полоса слева сверху
    x2 = fm(nt, 'ADD', x, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', z, LN_Z), 0.8))
    c = mixc(nt, fm(nt, 'MULTIPLY', K.band(nt, x2, -0.040, -0.022, 0.004), 0.7), c, hx('#F4F8F8'))
    # свечение (карта LanternGlow): тёплое, не белое; ярче в центре — силу задаёт игра
    em = mixc(nt, maprange(nt, r, 0.020, 0.062, 0.0, 1.0), (0.42, 0.34, 0.20, 1.0), (0.16, 0.12, 0.07, 1.0))
    nt.links.new(em, g.inputs['Emit'])
    g.inputs['EmitStrength'].default_value = 0.0
    return c


LN_Z = 0.0                   # центр стекла по Z (начало — клипса сверху, ниже сдвиг)
M_LGLASS = M('LanternGlass', dict(kind='own'), build=glass_build, gloss=0.8)
M_LBODY = M('LanternBody', gen('#3C433E', 'paint_khaki_chipped', sat=0.3, width=0.10, keep=(0.06, 0.05), edge=0.5,
                               bump=0.4, contrast=1.8),
            build=worn('#3C433E', '#5A5E5A', '#46504A', edge_thr=0.5, nscale=10.0, seed=91.0, fade_amt=0.3,
                       extra=lambda nt, p, n, c: K.rust_spots(nt, p, c, 0.55, 14.0, 92.0, '#7A4A2E', thr=0.6)),
            gloss=0.3)
M_CHROME = R.steel('ChromeRim', '#C6CACA', axis='Y', seed=93.0, gloss=0.8, width=0.04,
                   extra=R.chain(R.hl_band('Y', amt=0.6), R.rust(0.35, 30.0, 93.0, '#7E6A56', 0.68)))
M_LBAT = R.plastic('LanternBattery', '#5E6266', 94.0, tile='plastic_graphite', grain_amt=0.3)
M_LWIRE = R.dark_metal('LanternWire', '#4A4642', seed=95.0)
M_LCABLE = R.rubber('LanternCable', '#2E5FB0', 96.0)


def build_lantern(off):
    it = IT.Item('tool_lantern', off)
    it.node('Body')
    it.node('Details')
    zc = -0.078                       # центр фары ниже клипсы
    global LN_Z
    LN_Z = zc
    # корпус-чашка: от ободка назад сужается
    prof = [(LN_R + 0.006, 0.0), (LN_R + 0.004, 0.020), (LN_R - 0.008, 0.050), (0.040, 0.072), (0.024, 0.080),
            (0.0, 0.082)]
    bm = geo.bm_lathe([(r, h) for r, h in prof], seg=18, axis='Y', cap0=False, cap1=False)
    IT.xf(bm, K.T(0, LN_Y0 + 0.012, zc))
    it.part('Bowl', bm, M_LBODY, 'Body', uvw=1.2)
    # ободок
    bm = geo.bm_lathe([(LN_R - 0.002, -0.004), (LN_R + 0.008, -0.002), (LN_R + 0.009, 0.012), (LN_R + 0.006, 0.014)],
                      seg=18, axis='Y', cap0=False, cap1=False)
    IT.xf(bm, K.T(0, LN_Y0, zc))
    it.part('Rim', bm, M_CHROME, 'Body', uvw=0.8)
    # стекло: выпуклое
    bm = K.disc(LN_R - 0.001, 0.0, 18, up=True, dome=0.010, axis='Y', cx=0.0, cy=0.0)
    bm.free()
    gl = geo.bm_lathe([(LN_R - 0.001, 0.0), (LN_R * 0.75, -0.006), (LN_R * 0.40, -0.0095), (0.0, -0.011)], seg=18,
                      axis='Y', cap0=False, cap1=False)
    IT.xf(gl, K.T(0, LN_Y0 - 0.002, zc))
    bmesh.ops.recalc_face_normals(gl, faces=gl.faces[:])
    it.part('Glass', gl, M_LGLASS, 'Body', uvw=2.2, wnormal=False)
    # коробка батареи сзади на двух проволоках
    it.part('BatBox', K.box((0.080, 0.042, 0.062), 0.006, (0, 0.080, zc - 0.004)), M_LBAT, 'Body', uvw=1.0)
    for sx in (-1, 1):
        it.part('BoxWire', K.tube([(sx * 0.028, 0.040, zc + 0.030), (sx * 0.030, 0.060, zc + 0.030),
                                   (sx * 0.030, 0.100, zc + 0.030), (sx * 0.030, 0.104, zc - 0.036),
                                   (sx * 0.030, 0.058, zc - 0.036), (sx * 0.026, 0.040, zc - 0.034)], 0.0025, seg=4,
                                  up=(1, 0, 0)), M_LWIRE, 'Details', uvw=0.3)
    # провода к фаре
    it.part('Cable', K.tube([(0.012, 0.060, zc + 0.024), (0.016, 0.046, zc + 0.040), (0.006, 0.034, zc + 0.030)],
                            0.0035, seg=5, up=(1, 0, 0)), M_LCABLE, 'Details', uvw=0.3)
    # хомут-клипса на лямку: полоса вокруг корпуса и петля-скоба сверху
    it.part('Band', K.ring(LN_R - 0.004, 0.0035, 18, 4, (0, LN_Y0 + 0.040, zc), Matrix.Rotation(rad(90), 4, 'X'),
                           flat=1.0), M_LWIRE, 'Body', uvw=0.5)
    clip = [(-0.022, LN_Y0 + 0.040, zc + LN_R - 0.002), (-0.022, LN_Y0 + 0.040, -0.004), (-0.016, LN_Y0 + 0.052, 0.008),
            (0.016, LN_Y0 + 0.052, 0.008), (0.022, LN_Y0 + 0.040, -0.004), (0.022, LN_Y0 + 0.040, zc + LN_R - 0.002)]
    it.part('Clip', K.tube(clip, 0.0042, 0.0130, seg=4, up=(0, 1, 0)), M_LWIRE, 'Body', uvw=0.5)
    it.empty('grip_r', (0, 0, 0))
    it.empty('strap', (0, LN_Y0 + 0.046, 0.002))
    it.empty('light', (0, LN_Y0 - 0.014, zc))
    return it


# ======================================================================================================
# ---------- pack_cloth ----------
# Образец — солдатский вещмешок-«сидор»: мешок из небелёной ткани, горловина стянута верёвкой и завязана, та же
# верёвка лямками идёт к нижним углам (углы завязаны «ушками»). Спереди — синяя заплатка с крупными стежками.
# Тона: светлая ткань / тёмная верёвка / синяя заплатка. 0,45 × 0,25 × 0,55. Начало — узел горловины.
PK_W, PK_D, PK_H = 0.40, 0.22, 0.44


def sack_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # складки: тёмные вертикальные полосы к горловине, грязь по низу, выцветший верх
    fold = noise(nt, p, 9.0, 2.0, (2, 0, 0), stretch=(1.0, 1.0, 0.25))
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, fold, 0.56, 0.66, 0.0, 0.35), maprange(nt, z, 0.20, 0.42, 0.3, 1.0)),
             c, hx('#9E9078'))
    c = mixc(nt, maprange(nt, z, 0.07, 0.01, 0.0, 0.6), c, hx('#8E7E60'))
    return K.spots(nt, p, c, '#A8987A', 0.45, 6.0, 101.0)


def patch_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    c = mixc(nt, maprange(nt, noise(nt, p, 50.0, 2.0), 0.35, 0.65, 0.0, 1.0), hx('#2F5FA8'), hx('#27508E'))
    # стежки по краю: светлые штрихи
    ex = fm(nt, 'SUBTRACT', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, PT_C[0])), PT_S[0] / 2 - 0.010)
    ez = fm(nt, 'SUBTRACT', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, PT_C[2])), PT_S[1] / 2 - 0.010)
    rimx = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', ex), 0.003, 0.0015, 0.0, 1.0),
              maprange(nt, ez, 0.0, -0.002, 0.0, 1.0))
    rimz = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', ez), 0.003, 0.0015, 0.0, 1.0),
              maprange(nt, ex, 0.0, -0.002, 0.0, 1.0))
    dash = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, z), 0.016)),
                                              0.5)), 0.18, 0.24, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MAXIMUM', rimx, rimz), dash), c, hx('#E8E2D0'))


PT_C = (0.04, -0.12, 0.17)
PT_S = (0.13, 0.11)
M_SACK = R.cloth('SackCloth', '#D2C7AE', pitch=0.007, seed=101.0, width=0.22, extra=sack_extra)
M_ROPE = R.cloth('Rope', '#6A5438', pitch=0.003, seed=102.0, width=0.05, tile='flax_fibers',
                 extra=R.spots('#7A6448', 0.5, 30.0, 102.0))
M_PATCH = M('SackPatch', dict(kind='own'), build=patch_build)


def build_pack(off):
    it = IT.Item('pack_cloth', off)
    it.node('Body')
    it.node('Details')
    rnd = random.Random(101)
    # мешок: скруглённая коробка, деформированная — низ осел и раздался, к горловине собирается
    bm = geo.bm_roundbox((PK_W, PK_D, PK_H), 0.09, 5, cuts=(4, 2, 6))
    for v in bm.verts:
        x, y, z = v.co
        t = (z + PK_H / 2) / PK_H                          # 0 — низ, 1 — верх
        k = 1.0 + 0.10 * math.sin(math.pi * min(t * 1.4, 1.0))
        if t > 0.62:                                        # к горловине — стягивается
            s_ = 1.0 - ((t - 0.62) / 0.38) ** 1.4 * 0.86
            k *= s_
        bulge = 1.0 + 0.04 * math.sin(x * 23 + z * 11) + 0.03 * math.sin(y * 31 - z * 7)
        y2 = y * k * bulge * (1.08 if y < 0 else 0.92)
        v.co = Vector((x * k * bulge, y2, z + PK_H / 2 + (0.035 * (t - 0.62) / 0.38 if t > 0.62 else 0.0)))
    it.part('Sack', bm, M_SACK, 'Body', uvw=1.0)
    ztop = PK_H + 0.035
    # горловина: собранная ткань — «юбочка» над верёвкой
    prof = [(0.040, ztop - 0.03), (0.034, ztop), (0.048, ztop + 0.035), (0.064, ztop + 0.060), (0.050, ztop + 0.066),
            (0.034, ztop + 0.050)]
    bm = geo.bm_lathe([(r, h) for r, h in prof], seg=12, axis='Z', cap0=False, cap1=True)
    for v in bm.verts:
        a = math.atan2(v.co.y, v.co.x)
        f = 1.0 + 0.18 * math.sin(a * 7)
        if v.co.z > ztop + 0.02:
            v.co.x *= f
            v.co.y *= f
    it.part('Neck', bm, M_SACK, 'Body', uvw=0.6)
    # верёвка: два витка на горловине и узел
    it.part('NeckRope', K.lathe([(0.034, ztop - 0.006), (0.040, ztop - 0.004), (0.043, ztop + 0.003),
                                 (0.043, ztop + 0.011), (0.040, ztop + 0.018), (0.034, ztop + 0.020)], seg=64,
                                cap0=False, cap1=False), M_ROPE, 'Body', uvw=0.5)      # два витка верёвки
    it.part('Knot', geo.bm_ico(0.014, 3), M_ROPE, 'Body', uvw=0.3)
    it.parts[-1].data.transform(K.T(0.0, 0.040, ztop + 0.010))
    # лямки: от узла сзади (+Y) по спине вниз к нижним углам; на углах — «ушки» ткани в петле
    for sx in (-1, 1):
        pts = [(0.006 * sx, 0.046, ztop + 0.006), (0.06 * sx, PK_D * 0.62, ztop - 0.06), (0.14 * sx, PK_D * 0.66, 0.30),
               (0.18 * sx, PK_D * 0.64, 0.16), (0.20 * sx, PK_D * 0.50, 0.050), (0.205 * sx, PK_D * 0.30, 0.030)]
        it.part('Strap', K.tube(pts, 0.0075, seg=6, up=(0, 1, 0)), M_ROPE, 'Body', uvw=0.6)
        ear = geo.bm_ico(0.024, 3)
        for v in ear.verts:
            v.co.x *= 1.3
        IT.xf(ear, K.T(0.205 * sx, PK_D * 0.30, 0.030))
        it.part('Ear', ear, M_SACK, 'Body', uvw=0.4)
        it.part('EarRope', K.ring(0.020, 0.0060, 10, 4, (0.198 * sx, PK_D * 0.30, 0.030), Matrix.Rotation(rad(90), 4, 'Y')),
                M_ROPE, 'Body', uvw=0.3)
    # заплатка спереди: лёгкая выпуклая пластина по поверхности мешка
    nu, nv = 5, 4
    pb = bmesh.new()
    geo.layers(pb)
    G = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            x = PT_C[0] + (i / nu - 0.5) * PT_S[0]
            z = PT_C[2] + (j / nv - 0.5) * PT_S[1]
            row.append(pb.verts.new((x, -0.5, z)))
        G.append(row)
    for j in range(nv):
        for i in range(nu):
            pb.faces.new((G[j][i], G[j + 1][i], G[j + 1][i + 1], G[j][i + 1]))
    patch = it.parts[0]
    # спроецировать вершины заплатки на мешок (луч +Y)
    bpy.context.view_layer.update()
    Minv = patch.matrix_world.inverted()
    dg = bpy.context.evaluated_depsgraph_get()
    for v in pb.verts:
        o = patch.matrix_world @ Vector((v.co.x, -0.5, v.co.z))
        ok, loc, nrm, idx = patch.evaluated_get(dg).ray_cast(Minv @ o, Vector((0, 1, 0)))
        if ok:
            v.co = loc + nrm * 0.004
    bmesh.ops.recalc_face_normals(pb, faces=pb.faces[:])
    for f in pb.faces:
        f.normal_update()
        if f.normal.y > 0:
            f.normal_flip()
    it.part('Patch', pb, M_PATCH, 'Details', uvw=1.4, wnormal=False)
    zn = ztop + 0.010
    K.shift(it, (0, 0, -zn))
    it.empty('grip_r', (0, 0, 0))
    # значок: камера спереди-слева сверху (лицо с заплаткой; иначе общий ракурс показывает спину с лямками)
    dv = Vector((-0.55, -1.0, 0.85))
    it.empty('icon_view', tuple(dv.normalized() * 1.5), (-dv).to_track_quat('-Z', 'Y').to_euler())
    return it


# ======================================================================================================
BUILDERS = {'tool_rod_1': build_rod, 'bobber': build_bobber, 'tool_cutter_1': build_cutter,
            'tool_lantern': build_lantern, 'pack_cloth': build_pack}
ORDER = ['tool_rod_1', 'bobber', 'tool_cutter_1', 'tool_lantern', 'pack_cloth']
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((2.5 * k, 0.0, 0.0))
K.finish(HERE, 'items_p1b', ORDER)

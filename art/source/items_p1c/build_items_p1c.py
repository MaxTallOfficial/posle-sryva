# Предметы P1, пакет 2в (поток 2) — медицина медика 1-го уровня, контейнер art/export/items_p1c.glb (общий атлас).
# «Мелочь в руке» — в 1,5 раза крупнее настоящей (Каталог 1.5). Красного нет (Каталог 1.9).
#   med_burn_salve — мазь от ожогов: плоская жестяная баночка с откручивающейся крышкой, на крышке ромашка.
#   med_antidote   — антидот: пузырёк тёмного янтарного стекла с белой пипеткой, светлая этикетка.
#   med_antistatic — антистатик: пульверизатор с курком от бытового средства, голубая жидкость.
#   med_tonic      — бодрящий состав: плоская фляжка с пробкой на верёвочке, жёлтая этикетка.
#   med_kit        — аптечка: жестяная коробка с ручкой и защёлками, на крышке белый крест на зелёном.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p1c/build_items_p1c.py              (→ items_p1c.blend)
#   Blender -b art/source/items_p1c/items_p1c.blend --python art/source/items_p1c/export_items_p1c.py
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p1c.glb   (кадры)
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1c.glb kind=resource
#
# Оси: дном на −Z, «лицом» (этикетка, носик, ручка) к −Y; начало — grip_r (где берёт правая рука).
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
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


def tin(name, base='#C2C3BD', seed=0.0, extra=None, rust=0.4, axis='Z', hl=True):
    # круг 3: жесть — фактура tin_plate (вмятины, следы прокатки, редкие точки ржавчины) + блик
    return R.tin(name, base, axis=axis, seed=seed, extra=extra, rust_amt=rust * 1.2, hl=hl, width=0.14)


def glass_mat(name, body, liquid=None, level=None, axis_z=0.0, hl='#FFFFFF', extra=None, tile=None, width=0.08,
              sat=0.0, contrast=2.0):
    """стекло: цвет тела (или жидкости ниже level), вертикальный блик слева спереди; tile — рисунок плитки
    (круг 3: plastic_amber — янтарное стекло, glass_frosted — матовый пластик); блик и жидкость другого оттенка
    остаются как есть"""
    def build(nt, g):
        p = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, p)
        c = hx(body)
        if liquid:
            c = mixc(nt, maprange(nt, z, level + 0.002, level - 0.002, 0.0, 1.0), c, hx(liquid))
        if extra:
            c = extra(nt, p, c)
        ang = K.angle(nt, p, 'Z')
        c = mixc(nt, fm(nt, 'MULTIPLY', K.band(nt, ang, -0.80, -0.48, 0.05), 0.62), c, hx(hl))
        c = mixc(nt, fm(nt, 'MULTIPLY', K.band(nt, ang, 0.95, 1.08, 0.03), 0.35), c, hx(hl))
        return c
    spec = dict(kind='own') if tile is None else gen(body, tile, sat=sat, width=width, contrast=contrast, edge=0.2,
                                                     bump=0.15, cav=0.2)
    return M(name, spec, build=build, gloss=0.9)


# ======================================================================================================
# ---------- med_burn_salve ----------
SV_R, SV_H = 0.050, 0.040


def daisy_img():
    c = K.canvas(256, 256)
    c.circle(0.5, 0.5, 0.46, '#2E6E8E')                     # синий круг этикетки
    c.circle(0.5, 0.5, 0.46, '#E8E4D4', ring=0.03)
    for k in range(12):
        a = 2 * math.pi * k / 12
        for t in (0.12, 0.17, 0.22, 0.27):
            c.circle(0.5 + math.cos(a) * t, 0.5 + math.sin(a) * t, 0.045, '#F4F2EA')
    c.circle(0.5, 0.5, 0.11, '#F2C230')
    c.circle(0.5, 0.5, 0.11, '#C9921E', ring=0.02)
    K.wear_alpha(c, 6, 3, 0.85, 0.4)
    return c.image('salve_daisy')


IMG_DAISY = daisy_img()
M_SVBODY = tin('SalveTin', '#C4C5BF', 1.0)
M_SVLID = tin('SalveLid', '#C4C5BF', 2.0, extra=lambda nt, p, n, c: IT.decal(
    nt, c, IMG_DAISY, p, (-0.042, -0.042, 0.0), (1, 0, 0), (0, 1, 0), 0.084, 0.084, normal_axis=(2, 1)))
M_SVRIM = R.steel('SalveRim', '#3E5A6E', axis='Z', seed=3.0, width=0.04, hl=True)


def build_salve(off):
    it = IT.Item('med_burn_salve', off)
    it.node('Body')
    it.node('lid', (0, 0, SV_H * 0.55))
    prof = [(0.0, 0.0), (SV_R - 0.003, 0.0), (SV_R, 0.003), (SV_R, SV_H * 0.55)]
    it.part('Jar', K.lathe(prof, seg=20, cap0=False, cap1=True), M_SVBODY, 'Body', uvw=1.2)
    prof = [(SV_R + 0.002, SV_H * 0.50), (SV_R + 0.003, SV_H * 0.53), (SV_R + 0.003, SV_H - 0.004),
            (SV_R, SV_H), (0.0, SV_H + 0.0015)]
    it.part('LidSide', K.lathe(prof[:4], seg=20, cap0=True, cap1=False), M_SVRIM, 'lid', uvw=1.0)
    it.part('LidTop', K.lathe([(SV_R, SV_H), (0.0, SV_H + 0.0015)], seg=20, cap0=False, cap1=False), M_SVLID,
            'lid', uvw=1.8)
    it.parts[-1].data.transform(Matrix.Identity(4))
    # закатанный край крышки и выпуклый поясок банки — как у настоящей жестянки с мазью
    it.part('LidBead', K.ring(SV_R + 0.0005, 0.0022, 64, 8, (0, 0, SV_H - 0.0012)), M_SVRIM, 'lid', uvw=0.3)
    it.part('JarBead', K.ring(SV_R + 0.0004, 0.0018, 64, 8, (0, 0, 0.0025)), M_SVBODY, 'Body', uvw=0.3)
    # чтобы decal крышки шёл от центра: координаты z сдвинуты не нужны (проекция по XY)
    it.empty('grip_r', (0, 0, SV_H / 2))
    K.shift(it, (0, 0, -SV_H / 2))
    it.empties['grip_r'].location = (0, 0, 0)
    return it


# ======================================================================================================
# ---------- med_antidote ----------
AD_R = 0.026


def antidote_label():
    c = K.canvas(256, 128)
    c.rect(0.0, 0.0, 1.0, 1.0, '#EAE4D2')
    c.rect(0.0, 0.80, 1.0, 1.0, '#2F7A4E')
    c.rect(0.40, 0.25, 0.60, 0.65, '#2F7A4E')
    c.rect(0.32, 0.36, 0.68, 0.54, '#2F7A4E')
    K.scribble(c, 0.08, 0.15, 0.92, 1, 0.1, '#5A5448', w=0.04, seed=4)
    return c.image('antidote_label')


IMG_ADL = antidote_label()
M_AMBER = glass_mat('AmberGlass', '#6A3612', tile='plastic_amber', width=0.06, sat=1.0, contrast=2.2)
M_ADLABEL = K.image_mat('AntidoteLabel', IMG_ADL, K.uv_wrap(0.018, 0.046, 2.8), under='#5A2E10')
M_BULB = R.plastic('PipetteBulb', '#ECEAE2', 11.0, extra=R.chain(R.spots('#C8C2B2', 0.5, 30.0, 11.0),
                                                                    R.hl_band('Z', amt=0.5)))
M_COLLAR = R.plastic('PipetteCollar', '#33373B', 12.0, tile='plastic_graphite', grain_amt=0.35)


def build_antidote(off):
    it = IT.Item('med_antidote', off)
    it.node('Body')
    prof = [(0.0, 0.0), (AD_R - 0.003, 0.0), (AD_R, 0.004), (AD_R, 0.070), (AD_R - 0.006, 0.080), (0.012, 0.086),
            (0.012, 0.094)]
    it.part('Vial', K.lathe(prof, seg=16, cap0=False, cap1=False), M_AMBER, 'Body', uvw=1.5)
    it.part('Label', K.band_mesh(AD_R + 0.0008, 0.018, 0.064, -1.4, 1.4, 10), M_ADLABEL, 'Body', uvw=1.6,
            wnormal=False)
    it.part('Collar', K.lathe([(0.0145, 0.090), (0.0150, 0.104), (0.0, 0.105)], seg=12, cap0=True, cap1=False),
            M_COLLAR, 'Body', uvw=0.5)
    prof = [(0.010, 0.104), (0.0125, 0.112), (0.0135, 0.128), (0.012, 0.142), (0.007, 0.150), (0.0, 0.152)]
    it.part('Bulb', K.lathe(prof, seg=12, cap0=False, cap1=False), M_BULB, 'Body', uvw=0.8)
    it.empty('grip_r', (0, 0, 0.045))
    return it


# ======================================================================================================
# ---------- med_antistatic ----------
# пульверизатор: бутылка овального сечения, голубая жидкость до 2/3 (пластик полупрозрачный — верх светлый),
# головка с носиком вперёд (−Y), тёмный курок.
def as_bottle_extra(nt, p, c):
    x, y, z = sepxyz(nt, p)
    # этикетка-полоса спереди: молния (знак «антистатик») белым на тёмном
    lab = fm(nt, 'MULTIPLY', K.band(nt, z, 0.050, 0.110, 0.002), maprange(nt, y, -0.010, -0.020, 0.0, 1.0))
    c = mixc(nt, lab, c, hx('#E8ECEC'))
    zz = fm(nt, 'SUBTRACT', z, 0.080)
    bolt = fm(nt, 'MULTIPLY', lab, maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'ADD', x, fm(nt, 'MULTIPLY', zz, 0.6))),
                                            0.007, 0.005, 0.0, 1.0))
    bolt = fm(nt, 'MULTIPLY', bolt, K.band(nt, zz, -0.022, 0.022, 0.002))
    return mixc(nt, bolt, c, hx('#2E5FB0'))


M_ASBOT = glass_mat('SprayBottle', '#DDE6E8', liquid='#3E9ED6', level=0.115, extra=as_bottle_extra, hl='#F8FBFC',
                    tile='glass_frosted', width=0.10, contrast=2.4)
M_ASHEAD = R.plastic('SprayHead', '#E6E4DC', 21.0)
M_ASTRIG = R.plastic('SprayTrigger', '#2E3236', 22.0, tile='plastic_graphite', grain_amt=0.35)


def build_antistatic(off):
    it = IT.Item('med_antistatic', off)
    it.node('Body')
    it.node('trigger', (0, -0.030, 0.205))
    it.node('Details')
    prof = [(0.0, 0.0), (0.040, 0.0), (0.045, 0.006), (0.046, 0.130), (0.040, 0.150), (0.020, 0.170), (0.016, 0.180)]
    bm = K.lathe(prof, seg=16, cap0=False, cap1=False)
    for v in bm.verts:
        v.co.y *= 0.62
    it.part('Bottle', bm, M_ASBOT, 'Body', uvw=1.4)
    # головка: колпак-шея и носик вперёд
    it.part('Cap', K.lathe([(0.020, 0.176), (0.021, 0.196), (0.0, 0.198)], seg=12, cap0=True, cap1=False), M_ASHEAD,
            'Body', uvw=0.5)
    it.part('Head', K.box((0.034, 0.090, 0.034), 0.010, (0, -0.020, 0.212)), M_ASHEAD, 'Body', uvw=0.9)
    it.part('Nozzle', K.tube([(0, -0.064, 0.214), (0, -0.080, 0.214)], 0.009, seg=8, up=(0, 0, 1)), M_ASHEAD, 'Body',
            uvw=0.3)
    it.part('Trigger', K.tube([(0, -0.040, 0.198), (0, -0.050, 0.170), (0, -0.044, 0.140)], 0.010, 0.006, seg=6,
                              up=(1, 0, 0)), M_ASTRIG, 'trigger', uvw=0.5)
    it.part('Tube', K.tube([(0, 0.0, 0.17), (0, 0.0, 0.02)], 0.0025, seg=4, up=(1, 0, 0)), M_ASTRIG, 'Details',
            uvw=0.2)
    it.empty('grip_r', (0, 0.0, 0.150))
    it.empty('fx_spray', (0, -0.081, 0.214), (rad(90), 0, 0))
    K.shift(it, (0, 0, -0.150))
    it.empties['grip_r'].location = (0, 0, 0)
    return it


# ======================================================================================================
# ---------- med_tonic ----------
TN_W, TN_D, TN_H = 0.120, 0.042, 0.150


def tonic_label():
    c = K.canvas(256, 192)
    c.rect(0.0, 0.0, 1.0, 1.0, '#F0C232', r=0.05)
    c.rect(0.06, 0.08, 0.94, 0.92, '#F0C232', r=0.05)
    c.circle(0.5, 0.58, 0.20, '#7A5A1E', ring=0.05)            # солнце — «бодрит»
    for k in range(8):
        a = 2 * math.pi * k / 8
        c.line([(0.5 + math.cos(a) * 0.27, 0.58 + math.sin(a) * 0.36),
                (0.5 + math.cos(a) * 0.36, 0.58 + math.sin(a) * 0.48)], 0.04, '#7A5A1E')
    K.scribble(c, 0.15, 0.18, 0.85, 1, 0.1, '#7A5A1E', w=0.05, seed=6)
    K.wear_alpha(c, 5, 7, 0.85, 0.5)
    return c.image('tonic_label')


IMG_TNL = tonic_label()
M_FLASK = tin('FlaskSteel', '#C9CBC6', 31.0, rust=0.2, axis='X', hl=False)
M_TNLABEL = K.image_mat('TonicLabel', IMG_TNL, K.uv_planar((-0.042, 0, 0.032), (1, 0, 0), (0, 0, 1), 0.084, 0.063),
                        under='#C9CBC6')
M_CORK = M('FlaskCork', dict(kind='own'), build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 150.0, 2.0), 0.3, 0.7, 0.0, 1.0), hx('#8A6440'),
    hx('#6E4C30')))
M_STRING = R.rope('FlaskString', '#8A6E48', seed=32.0, width=0.012)


def build_tonic(off):
    it = IT.Item('med_tonic', off)
    it.node('Body')
    it.node('Details')
    bm = geo.bm_roundbox((TN_W, TN_D, TN_H), 0.018, 5)
    for v in bm.verts:                                    # фляжка выгнута по телу
        v.co.y += -0.010 * (1 - (v.co.x / (TN_W / 2)) ** 2)
        if v.co.z > TN_H * 0.3:                            # плечики
            t = (v.co.z - TN_H * 0.3) / (TN_H * 0.2)
            v.co.x *= 1.0 - 0.08 * t
    IT.xf(bm, K.T(0, 0, TN_H / 2))
    it.part('Flask', bm, M_FLASK, 'Body', uvw=1.4)
    bm = K.plate(0.084, 0.063, 0.002, (0, -TN_D / 2 - 0.0012, 0.0635))
    for v in bm.verts:
        v.co.y += -0.010 * (1 - (v.co.x / (TN_W / 2)) ** 2)
    it.part('Label', bm, M_TNLABEL, 'Body', uvw=1.6)
    it.part('Neck', K.lathe([(0.016, TN_H - 0.004), (0.014, TN_H + 0.016), (0.016, TN_H + 0.020)], seg=12,
                            cap0=False, cap1=False, at=(0, -0.004, 0)), M_FLASK, 'Body', uvw=0.4)
    it.part('Cork', K.lathe([(0.0125, TN_H + 0.010), (0.0150, TN_H + 0.034), (0.0, TN_H + 0.036)], seg=10,
                            cap0=True, cap1=False, at=(0, -0.004, 0)), M_CORK, 'Body', uvw=0.5)
    # верёвочка от горлышка к пробке — петля сбоку
    pts = [(0.016, -0.004, TN_H + 0.012), (0.034, -0.008, TN_H + 0.004), (0.040, -0.010, TN_H + 0.020),
           (0.026, -0.008, TN_H + 0.034), (0.014, -0.004, TN_H + 0.030)]
    it.part('String', K.tube(pts, 0.0022, seg=4), M_STRING, 'Details', uvw=0.3)
    it.part('NeckTie', K.ring(0.0165, 0.0022, 10, 4, (0, -0.004, TN_H + 0.012)), M_STRING, 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, TN_H / 2))
    K.shift(it, (0, 0, -TN_H / 2))
    it.empties['grip_r'].location = (0, 0, 0)
    K.icon_view(it)
    return it


# ======================================================================================================
# ---------- med_kit ----------
# жестяная коробка 0,30 × 0,21 × 0,11, крышка на петлях сзади (узел lid), спереди ручка и две тёмные защёлки;
# на крышке — зелёный квадрат с белым крестом.
KW, KD, KH = 0.300, 0.210, 0.110
LH = 0.030


def kit_lid_img():
    c = K.canvas(300, 210)
    c.rect(0.26, 0.17, 0.74, 0.83, '#2F8A4E', r=0.03)
    c.rect(0.44, 0.27, 0.56, 0.73, '#F2F0E8')
    c.rect(0.33, 0.43, 0.67, 0.57, '#F2F0E8')
    return c.image('kit_lid')


IMG_KIT = kit_lid_img()
# круг 3: аптечка — жесть под светлой эмалью, фактура enamel_chipped: ровная эмаль и редкие крупные сколы (без
# мелкой ряби процедурных сколов)
M_KBOX = R.enamel_t('KitTin', '#D6D4CA', seed=41.0, width=0.55, sat=0.5, gloss=0.45, tseed=0.32)
M_KLID = R.enamel_t('KitLid', '#D6D4CA', seed=42.0, width=0.55, sat=0.5, gloss=0.45, tseed=0.32)
M_KSIGN = K.image_mat('KitSign', IMG_KIT, K.uv_planar((-KW / 2, -KD / 2, 0), (1, 0, 0), (0, 1, 0), KW, KD),
                      under='#B8B9B2')
M_KDARK = R.dark_metal('KitLatch', '#34383C', seed=43.0)


def build_kit(off):
    it = IT.Item('med_kit', off)
    it.node('Body')
    it.node('lid', (0, KD / 2, KH - LH))
    it.node('Details')
    it.part('Box', K.box((KW, KD, KH - LH), 0.010, (0, 0, (KH - LH) / 2)), M_KBOX, 'Body', uvw=1.1)
    # рёбра жёсткости — выпуклые полосы по бокам
    for sx in (-1, 1):
        it.part('Rib', K.box((0.004, KD * 0.7, 0.012), 0.002, (sx * (KW / 2 + 0.001), 0, 0.035)), M_KBOX, 'Body',
                uvw=0.3)
    bm = K.box((KW + 0.006, KD + 0.006, LH), 0.010, (0, 0, KH - LH / 2))
    for v in bm.verts:
        if v.co.z > KH - 0.004 and abs(v.co.x) < KW * 0.4 and abs(v.co.y) < KD * 0.35:
            v.co.z += 0.004
    it.part('Lid', bm, M_KLID, 'lid', uvw=1.2)
    it.part('Sign', K.plate(KW * 0.48, KD * 0.66, 0.002, (0, 0, KH + 0.0045), 'Z'), M_KSIGN, 'lid', uvw=1.8)
    # ручка спереди: скобы и перекладина
    for sx in (-1, 1):
        it.part('HandleLug', K.box((0.012, 0.012, 0.018), 0.003, (sx * 0.055, -KD / 2 - 0.004, KH - LH - 0.012)),
                M_KDARK, 'Body', uvw=0.3)
    it.part('Handle', K.tube([(-0.055, -KD / 2 - 0.010, KH - LH - 0.016), (-0.045, -KD / 2 - 0.030, KH - LH - 0.030),
                              (0.045, -KD / 2 - 0.030, KH - LH - 0.030), (0.055, -KD / 2 - 0.010, KH - LH - 0.016)],
                             0.0065, seg=6, up=(0, 0, 1)), M_KDARK, 'Body', uvw=0.6)
    for sx in (-1, 1):
        it.part('Latch', K.box((0.026, 0.008, 0.034), 0.003, (sx * 0.110, -KD / 2 - 0.004, KH - LH - 0.002)),
                M_KDARK, 'Details', uvw=0.4)
    for sx in (-1, 1):
        it.part('Hinge', K.tube([(sx * 0.10 - 0.025, KD / 2 + 0.004, KH - LH), (sx * 0.10 + 0.025, KD / 2 + 0.004,
                                                                                  KH - LH)], 0.005, seg=6),
                M_KDARK, 'Details', uvw=0.3)
    it.empty('grip_r', (0, -KD / 2 - 0.030, KH - LH - 0.030))
    d = Vector((0, KD / 2 + 0.030, -(KH - LH - 0.030)))
    K.shift(it, tuple(d))
    it.empties['grip_r'].location = (0, 0, 0)
    return it


# ======================================================================================================
BUILDERS = {'med_burn_salve': build_salve, 'med_antidote': build_antidote, 'med_antistatic': build_antistatic,
            'med_tonic': build_tonic, 'med_kit': build_kit}
ORDER = ['med_burn_salve', 'med_antidote', 'med_antistatic', 'med_tonic', 'med_kit']
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((0.6 * k, 0.0, 0.0))
K.finish(HERE, 'items_p1c', ORDER)

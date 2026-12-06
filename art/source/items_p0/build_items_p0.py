# Мелочи героя P0 (поток 2) — один контейнер art/export/items_p0.glb с общим атласом мелочей 1024² (Каталог 1.5):
#   bat_lead          — обычная батарея: свинцовый аккумулятор от мотоцикла, ручка-ремешок, две медные клеммы;
#   core_simple       — простое ядро: шайба «мозга» бытовой машины корпорации, чёрное стекло с остатками рожицы;
#   gun_zip_revolver  — самопал: револьвер на рамке типа S&W 686 со стволом 4" — круглый барабан на 6 с долами и
#                       гнёздами, прилит экстрактора, курок со спицей, круглая скоба, изогнутая ореховая рукоять;
#                       приметы самоделки — медная обмотка у рамки, хомут, заклёпки, изолента (переделка 2, 2026-12-06);
#   ammo_scrap        — самодельные патроны: жестяная банка с разнокалиберными гильзами;
#   med_bandage       — бинт: рулон небелёного льна, перевязанный ниткой, зелёная метка с белым крестом;
#   food_baked_potato — печёный картофель: две картофелины в лопухе, перевязанные травинкой;
#   bp_scrap_1…4      — обрывки чертежа: четыре четверти листа синьки, штамп места в углу;
#   note              — записка: сложенный тетрадный лист в клетку.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p0/build_items_p0.py            (→ items_p0.blend)
#   Blender -b art/source/items_p0/items_p0.blend --python art/source/items_p0/export_items_p0.py
#   python3 art/source/lib/blender_run.py art/source/items_p0/shots_items_p0.py -- [предметы]   (кадры по .glb)
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p0.glb
#
# Оси — lib/items_s2.py: начало — grip_r; мелочи «лицом» (крышка, надпись) к −Y, дном на −Z; у самопала ствол
# смотрит в −Y, верх — +Z. «Мелочь в руке» — в 1,5 раза крупнее настоящей (Каталог 1.5).
# Стиль — фактуры (направление D): материал = бесшовная фактура lib/tiles × наши крупные пятна (lib/look_s2.py).
# Правила качества 2026-12-06: круглое ≥ 64 сегментов (гильзы и пули — 24: диаметр 1,5–2 см), бумага — сетка 16 × 12,
# у самопала, ammo_scrap и med_bandage — пустышка icon_view (ракурс значка).
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'wpn_kit')]:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'items_p2c'))
from lib import toon, geo, look, look_s2, items_s2 as IT, items_p1 as K, items_p2 as Q
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, combxyz, vm, put, S
from lib.toon import toon_mat, worn
import wpn_kit as W        # набор оружия (items_p2c/wpn_kit.py): 64 сегмента на круглом, материалы, части

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
rad = math.radians
W.setup()                  # переделка 2026-12-06: сегменты круглого ≥ 64 (мелочь < 1 см — 16), фаски в 2 сегмента
look_s2.install()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
toon.get_toon()
toon.set_space(None)
MUD = hx('#5E5843')


def gen(base, tile, sat=0.3, width=0.3, k=1.0, **kw):
    d = dict(kind='gen', tile=tile, width=width, sat=sat, base=base, k=k, keep=(0.06, 0.06), cav=0.45, edge=0.25,
             bump=0.5, cav_d=0.006, edge_r=0.0015)
    d.update(kw)
    return d


SPEC = {}


def M(name, spec=None, **kw):
    if spec is not None:
        SPEC[name] = spec
        look.set_model(SPEC)
    return toon_mat(name, **kw)


# ======================================================================================================
# ---------- bat_lead: обычная батарея ----------
# Образец — свинцово-кислотный аккумулятор мотоцикла (12 В, 15 × 9 × 13 см) ×1,5 = 0,22 × 0,13 × 0,21 м с ручкой.
# Приметы: тёмный корпус-коробка, светлая крышка с полосой пробок банок, две медные клеммы-«кубики» с болтами по
# углам, ручка-ремешок дугой поверх. Запоминающаяся деталь — белёсо-зелёный налёт окиси у клемм и ремешок,
# прихваченный к ушкам проволокой (батарею собрал герой). Тона: светлая крышка / тёмный корпус / медь клемм.
# Износ «рабочее»: грязь по низу, затёртые кромки, потёки электролита по боку, налёт у клемм.
# Хват двумя руками за бока: grip_r — середина левого (−X) бока, grip_l — правого (+X); начало — grip_r.
BW, BD, BH, LH = 0.22, 0.13, 0.17, 0.03          # корпус: ширина, глубина, высота; крышка
BX = BW / 2                                       # центр по X (начало — у левого бока)
BZ0 = -0.095                                      # низ корпуса


def bat_label():
    c = IT.Canvas(256, 160)
    c.rect(0.0, 0.0, 1.0, 1.0, '#E3DCC8', r=0.04)
    c.rect(0.0, 0.70, 1.0, 1.0, '#2D3A4A', r=0.0)                 # тёмная шапка наклейки
    c.rect(0.07, 0.78, 0.55, 0.90, '#E3DCC8')                      # «название» — светлый брусок
    for k, w in enumerate((0.80, 0.62, 0.70)):                      # строки
        c.rect(0.07, 0.50 - k * 0.14, 0.07 + w, 0.56 - k * 0.14, '#5C5A54')
    c.circle(0.84, 0.18, 0.09, '#2D3A4A', ring=0.035)               # знак «не выбрасывать»
    c.line([(0.78, 0.10), (0.90, 0.26)], 0.03, '#2D3A4A')
    m = c.noise_mask(5, 3, 0.70, 0.06)                               # оборван уголок, потёрта
    c.a[..., 3] *= 1 - m * 0.8
    return c.image('bat_label')


def bat_lid_marks():
    """Крышка сверху: пробки банок (тёмные кружки на полосе), знаки «+» и «−» у клемм, налёт окиси."""
    c = IT.Canvas(256, 160)
    for i in range(6):
        u = 0.20 + i * 0.12
        c.circle(u, 0.58, 0.040, '#3A3C3E')
        c.line([(u - 0.022, 0.58), (u + 0.022, 0.58)], 0.012, '#6A6C6E')
    c.line([(0.06, 0.26), (0.13, 0.26)], 0.03, '#3A3C3E')            # «−» у левой клеммы
    c.line([(0.87, 0.26), (0.94, 0.26)], 0.03, '#3A3C3E')            # «+» у правой
    c.line([(0.905, 0.19), (0.905, 0.33)], 0.03, '#3A3C3E')
    for cu, cv, seed in ((0.15, 0.20, 4), (0.85, 0.20, 5)):          # налёт окиси у клемм
        d = np.sqrt((c.u - cu) ** 2 + ((c.v - cv) * 0.62) ** 2)
        m = c.noise_mask(14, seed, 0.40, 0.12) * np.clip((0.16 - d) / 0.05, 0, 1)
        c._put(m, (0.80, 0.86, 0.74, 0.85))
    return c.image('bat_lid_marks')


IMG_LABEL = bat_label()
IMG_LID = bat_lid_marks()


def bat_case_extra(nt, p, n, c):
    # наклейка спереди (−Y), потёки электролита по правому боку
    c = IT.decal(nt, c, IMG_LABEL, p, (BX - 0.07, -BD / 2 - 0.001, BZ0 + 0.06), (1, 0, 0), (0, 0, 1), 0.14, 0.088,
                 normal_axis=(1, -1))
    x, y, z = sepxyz(nt, p)
    drip = noise(nt, p, 30.0, 1.0, (1.0, 2.0, 0.0), stretch=(1.0, 1.0, 0.08))
    dm = fm(nt, 'MULTIPLY', maprange(nt, drip, 0.60, 0.66, 0.0, 1.0), maprange(nt, z, 0.07, -0.02, 0.0, 1.0))
    dm = fm(nt, 'MULTIPLY', dm, maprange(nt, x, BW - 0.06, BW - 0.03, 0.0, 1.0))
    return mixc(nt, fm(nt, 'MULTIPLY', dm, 0.55), c, hx('#8E9688'))


def bat_lid_extra(nt, p, n, c):
    return IT.decal(nt, c, IMG_LID, p, (0.0, -BD / 2, 0.0), (1, 0, 0), (0, 1, 0), BW, BD, normal_axis=(2, 1))


M_BCASE = M('BatCase', gen('#3C4045', 'plastic_graphite', sat=0.4, width=0.35, keep=(0.05, 0.05)),
            build=worn(hx('#3C4045'), hx('#5A5E62'), hx('#4A4E52'), MUD, BZ0, BZ0 + 0.05, edge_thr=0.55,
                       nscale=9.0, seed=1.0, fade_amt=0.4, dirt_amt=0.8, extra=bat_case_extra), gloss=0.2)
M_BLID = M('BatLid', gen('#D9D5C9', 'plastic_ivory', sat=0.2, width=0.3, keep=(0.05, 0.05)),
           build=worn(hx('#D9D5C9'), hx('#A9A79E'), hx('#E4DCC2'), MUD, -1, -1, edge_thr=0.5, nscale=10.0, seed=2.0,
                      fade_amt=0.5, extra=bat_lid_extra), gloss=0.3)
M_BCOPPER = M('BatCopper', gen('#C47A3F', 'steel_dull', sat=0.0, width=0.12, edge=0.5, keep=(0.08, 0.05)),
              build=worn(hx('#C47A3F'), hx('#E2A26A'), hx('#B5774A'), MUD, -1, -1, edge_thr=0.45, nscale=40.0,
                         seed=3.0, fade_amt=0.2, dirt_amt=0.0,
                         peel=dict(thr=0.62, scale=30.0, col=hx('#7FA08A'), rim=0.0)), gloss=0.5)
M_BBOLT = M('BatBolt', gen('#6D7072', 'steel_dull', sat=0.3, width=0.1, edge=0.5),
            build=worn(hx('#6D7072'), hx('#8A8D8F'), hx('#76797B'), MUD, -1, -1, nscale=40.0, dirt_amt=0.0),
            gloss=0.5)
M_BSTRAP = M('BatStrap', gen('#2F3134', 'rubber_black', sat=0.3, width=0.2),
             build=worn(hx('#2F3134'), hx('#4A4C4F'), hx('#45474A'), MUD, -1, -1, edge_thr=0.6, nscale=12.0, seed=4.0,
                        fade_amt=0.7))
M_BWIRE = M('BatWire', dict(kind='wire'), build=worn(hx('#8F4D2A'), hx('#6A3820'), hx('#A8613A'), MUD, -1, -1,
                                                      nscale=30.0, seed=5.0, dirt_amt=0.0), gloss=0.1)


def build_bat(off):
    it = IT.Item('bat_lead', off)
    it.node('Body')
    it.node('Details')
    # корпус: чуть сужается книзу (литьё), рёбра жёсткости на боках
    bm = IT.bm_cbox((BW, BD, BH), 0.009)
    for v in bm.verts:
        if v.co.z < 0:
            v.co.x *= 0.985
            v.co.y *= 0.97
    IT.xf(bm, Matrix.Translation((BX, 0, BZ0 + BH / 2)))
    it.part('Case', bm, M_BCASE, 'Body', uvw=1.0)
    for sx in (-1, 1):                                             # ушки ремешка — приливы на боках под крышкой
        bm = IT.bm_cbox((0.016, 0.05, 0.03), 0.004)
        IT.xf(bm, Matrix.Translation((BX + sx * (BW / 2 + 0.006), 0, BZ0 + BH - 0.02)))
        it.part('Lug', bm, M_BCASE, 'Body', uvw=0.8)
    # крышка с полосой пробок
    bm = IT.bm_cbox((BW + 0.006, BD + 0.006, LH), 0.007)
    IT.xf(bm, Matrix.Translation((BX, 0, BZ0 + BH + LH / 2 - 0.004)))
    it.part('Lid', bm, M_BLID, 'Body', uvw=1.3)
    ztop = BZ0 + BH + LH - 0.004
    bm = IT.bm_cbox((BW - 0.04, 0.032, 0.012), 0.004)
    IT.xf(bm, Matrix.Translation((BX, (0.58 - 0.5) * BD, ztop + 0.005)))
    it.part('Ridge', bm, M_BLID, 'Body', uvw=1.3)
    # клеммы: медные кубики с болтом, по передним углам
    for sx, nm in ((-1, 'TermMinus'), (1, 'TermPlus')):
        x = BX + sx * (BW / 2 - 0.035)
        y = -BD / 2 + 0.036
        bm = IT.bm_cbox((0.034, 0.030, 0.036), 0.004)
        IT.xf(bm, Matrix.Translation((x, y, ztop + 0.016)))
        it.part(nm, bm, M_BCOPPER, 'Body', uvw=1.6)
        bm = geo.bm_cyl(0.0085, 0.040, 8, axis='X')
        IT.xf(bm, Matrix.Translation((x, y, ztop + 0.022)))
        it.part(nm + 'Bolt', bm, M_BBOLT, 'Details', uvw=1.0)
    # ремешок: дугой поверх крышки от ушка до ушка, плоское сечение
    pts = []
    for i in range(13):
        t = i / 12
        a = math.pi * t
        pts.append((BX - math.cos(a) * (BW / 2 + 0.016), 0.0, BZ0 + BH - 0.02 + math.sin(a) * 0.115 +
                    (0.0 if 0.12 < t < 0.88 else 0.0)))
    bm = IT.bm_sweep(pts, 0.021, 0.0045, seg=4, up=(0, 1, 0), phase=0.5)
    it.part('Strap', bm, M_BSTRAP, 'Body', uvw=1.0)
    for sx in (-1, 1):                                             # проволока, которой ремешок прихвачен к ушку
        x = BX + sx * (BW / 2 + 0.017)
        bm = geo.bm_torus(0.019, 0.0028, seg=8, rseg=4)
        IT.xf(bm, Matrix.Translation((x, 0, BZ0 + BH - 0.012)) @ Matrix.Rotation(rad(90), 4, 'Y'))
        it.part('StrapWire', bm, M_BWIRE, 'Details', uvw=0.7)
    it.empty('grip_r', (0.0, 0.0, 0.0))
    it.empty('grip_l', (BW, 0.0, 0.0))
    # начало — grip_r: середина левого бока (корпус собран от x = 0), высота — середина корпуса
    zc = BZ0 + BH / 2 + 0.02
    for o in it.parts:
        o.data.transform(Matrix.Translation((0, 0, -zc)))
    it.empties['grip_l'].location = (BW, 0.0, 0.0)
    return it


# ======================================================================================================
# ---------- core_simple: простое ядро ----------
# Образец — модуль-«мозг» бытовой техники корпорации (как блок управления робота-пылесоса), шайба ⌀ 8 см ×1,5 =
# ⌀ 0,12 × 0,045 м. Приметы: белый глянцевый корпус-шайба со скошенными кромками, сверху утопленное чёрное стекло
# с точечной рожицей (как у газонокосильщика, только круглой), снизу контактная площадка, на боку ключ-выступ для
# гнезда и логотип корпорации — кольцо с дугой. Запоминающаяся деталь — остатки рожицы: из сетки точек горят
# только «глаз» и половина «улыбки», остальные погасли. Тона: белый пластик / чёрное стекло / свечение (в луте —
# холодное белое, в станке и работнике — янтарь: цвет задаёт игра, материал CoreGlow).
# Износ «слегка потрёпанное»→«рабочее»: пожелтел сверху, царапины на стекле, затёртая кромка.
CR, CH = 0.060, 0.045


def core_face():
    """Точечная рожица 9 × 9 на стекле: base — тёмные точки (все), glow — горящие (белым)."""
    base = IT.Canvas(256, 256)
    glow = IT.Canvas(256, 256)
    lit = {(2, 5), (3, 5), (2, 6), (3, 6),                            # левый глаз
           (2, 2), (3, 1), (4, 1), (5, 1)}                            # половина улыбки
    dead_eye = {(5, 5), (6, 5), (5, 6), (6, 6)}                       # правый глаз погас
    for i in range(9):
        for j in range(9):
            u, v = 0.1 + i * 0.1, 0.1 + j * 0.1
            if (u - 0.5) ** 2 + (v - 0.5) ** 2 > 0.40 ** 2:
                continue
            base.circle(u, v, 0.028, '#2B3038')
            if (i, j) in lit:
                base.circle(u, v, 0.032, '#C9CED6')
                glow.circle(u, v, 0.034, '#FFFFFF')
            elif (i, j) in dead_eye or (i, j) in {(6, 1), (7, 2)}:
                base.circle(u, v, 0.030, '#454B55')
    return base.image('core_face'), glow.image('core_face_glow')


IMG_FACE, IMG_GLOW = core_face()


def core_logo():
    c = IT.Canvas(128, 64)
    c.circle(0.25, 0.5, 0.17, '#8E959C', ring=0.06)
    c.line([(0.12, 0.30), (0.25, 0.22), (0.38, 0.30)], 0.05, '#8E959C')
    c.rect(0.50, 0.42, 0.92, 0.58, '#9AA0A6')
    return c.image('core_logo')


IMG_LOGO = core_logo()


def core_shell_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # логотип на боку, к камере (−Y): лента по окружности — развёртка по углу
    ang = fm(nt, 'ARCTAN2', x, fm(nt, 'MULTIPLY', y, -1.0))          # 0 — к −Y
    u = fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', ang, 1.1))
    v = fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', z, 0.016))
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = IMG_LOGO
    t.extension = 'CLIP'
    nt.links.new(combxyz(nt, u, v, 0.0), t.inputs['Vector'])
    c = mixc(nt, t.outputs['Alpha'], c, t.outputs['Color'])
    return c


def core_glass_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    u = fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', x, 0.084))
    v = fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', y, 0.084))
    base = nt.nodes.new('ShaderNodeTexImage')
    base.image = IMG_FACE
    base.extension = 'CLIP'
    nt.links.new(combxyz(nt, u, v, 0.0), base.inputs['Vector'])
    gl = nt.nodes.new('ShaderNodeTexImage')
    gl.image = IMG_GLOW
    gl.extension = 'CLIP'
    nt.links.new(combxyz(nt, u, v, 0.0), gl.inputs['Vector'])
    c = mixc(nt, base.outputs['Alpha'], hx('#0E1116'), base.outputs['Color'])
    # царапины на стекле — пара светлых дуг
    sc_ = noise(nt, p, 60.0, 1.0, (3.0, 1.0, 0.0), stretch=(1.0, 0.06, 1.0))
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, sc_, 0.70, 0.72, 0.0, 1.0), 0.35), c, hx('#4A5058'))
    em = mixc(nt, gl.outputs['Alpha'], (0, 0, 0, 1), (1, 1, 1, 1))
    nt.links.new(em, g.inputs['Emit'])
    g.inputs['EmitStrength'].default_value = 2.0
    return c


def IT_ring(nt, p):
    """золотые контакты снизу: кольцо из 8 площадок"""
    x, y, z = sepxyz(nt, p)
    r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, x), fm(nt, 'MULTIPLY', y, y)))
    ring = fm(nt, 'MULTIPLY', maprange(nt, r, 0.020, 0.022, 0.0, 1.0), maprange(nt, r, 0.030, 0.028, 0.0, 1.0))
    a = fm(nt, 'ARCTAN2', y, x)
    seg_ = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', a, 2 * math.pi / 8)), 0.5))
    return fm(nt, 'MULTIPLY', ring, maprange(nt, seg_, 0.30, 0.25, 0.0, 1.0))


M_CSHELL = M('CoreShell', gen('#ECEBE4', 'plastic_ivory', sat=0.2, width=0.2, keep=(0.05, 0.05), edge=0.15),
             build=worn(hx('#ECEBE4'), hx('#B8B6AE'), hx('#E6DCBC'), MUD, -0.03, -0.015, edge_thr=0.5,
                        nscale=18.0, seed=6.0, fade_amt=0.7, dirt_amt=0.5, extra=core_shell_extra), gloss=0.5,
             rim=1.0)
M_CGLASS = M('CoreGlow', dict(kind='own'), build=core_glass_build, gloss=0.8)
M_CBOTTOM = M('CoreBottom', gen('#34373B', 'plastic_graphite', sat=0.4, width=0.2),
              build=worn(hx('#34373B'), hx('#55595D'), hx('#3E4246'), MUD, -1, -1, nscale=20.0, dirt_amt=0.0,
                         extra=lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', IT_ring(nt, p), 1.0), c,
                                                        hx('#C9A050'))))


def disc(r, z, seg, up=True, dome=0.0):
    """круглая пластина (стекло, донце): кольцо + центр, нормаль вверх или вниз"""
    bm = bmesh.new()
    geo.layers(bm)
    c = bm.verts.new((0, 0, z + (dome if up else -dome)))
    ring = [bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z))
            for i in range(seg)]
    for i in range(seg):
        f = bm.faces.new((c, ring[i], ring[(i + 1) % seg]) if up else (c, ring[(i + 1) % seg], ring[i]))
    return bm


def build_core(off):
    it = IT.Item('core_simple', off)
    it.node('Body')
    z0, z1 = -CH / 2, CH / 2
    prof = [(0.040, z0 + 0.004), (0.050, z0), (CR - 0.004, z0 + 0.002), (CR, z0 + 0.008),
            (CR, -0.004), (CR - 0.003, -0.002), (CR - 0.003, 0.002), (CR, 0.004), (CR, z1 - 0.008),
            (CR - 0.006, z1), (0.047, z1), (0.044, z1 - 0.005)]
    bm = geo.bm_lathe(prof, seg=28, cap0=False, cap1=False)
    it.part('Shell', bm, [M_CSHELL], 'Body', uvw=1.6)
    it.part('Glass', disc(0.044, z1 - 0.005, 64, up=True, dome=0.001), [M_CGLASS], 'Body', uvw=2.6, wnormal=False)
    it.part('Contacts', disc(0.040, z0 + 0.004, 64, up=False, dome=0.0005), [M_CBOTTOM], 'Body', uvw=1.2,
            wnormal=False)
    # ключ-выступ сбоку (сзади, +Y), чтобы ядро входило в гнездо одной стороной
    bm = IT.bm_cbox((0.022, 0.012, 0.022), 0.003)
    IT.xf(bm, Matrix.Translation((0.0, CR + 0.004, -0.006)))
    it.part('Key', bm, M_CSHELL, 'Body', uvw=1.0)
    it.empty('grip_r', (0.0, 0.0, 0.0))
    return it


# ======================================================================================================
# ---------- gun_zip_revolver: самопал ----------
# Образец — револьвер на рамке типа S&W 686 / K-frame со стволом 4", переделанный «в гараже» (переделка 2: «кривой,
# не похож на револьвер»). Силуэт — настоящий: круглый барабан на 6 с шестью долами и гнёздами на торце, верхняя
# перемычка рамки с прорезью целика, круглый щит за барабаном, защёлка барабана; ствол ≈ 2 длины барабана, тонкий,
# с прилитом экстрактора на всю длину и мушкой-«рампой»; курок со спицей; круглая скоба и гнутый спуск; изогнутая
# деревянная рукоять под 113° к оси канала, с насечкой и винтом. Приметы самоделки — вторые: короткая медная
# обмотка у рамки (рецепт: медь), хомут у дула, заклёпки вместо винтов боковой крышки, рукоять перемотана изолентой.
# Масштаб ×1,25 к настоящему (мелочь в руке крупнее): длина 0,29 м. Тона: серая сталь / тёмные курок, спуск,
# скоба / орех рукояти; медь и рыжая вставка мушки — мелкие. Износ «рабочее»: риски шлифовки, редкие пятна
# ржавчины, затёртые кромки, лак рукояти стёрт.
# Оси: ствол — −Y, верх — +Z, начало — grip_r (середина рукояти). Профиль снят с бокового фото 686 (1 px = 0,55 мм).
GZ_B = 0.0935           # ось канала ствола (верхнее гнездо барабана)
GZ_C = 0.0770           # ось барабана
CYL_R = 0.0235          # радиус барабана
CYL_Y0, CYL_Y1 = -0.0660, -0.1180     # задний и передний торцы барабана
CH_R = 0.0165           # радиус окружности гнёзд
BAR_R = 0.0088          # радиус ствола
MUZ_Y = -0.2360         # дульный срез
FR_T = 0.0135           # полутолщина рамки
GRIP_C = (0.0078, -0.040)          # точка на оси рукояти (середина ленты)
GRIP_D = (0.368, -0.929)           # ось рукояти сверху вниз (21,6° от вертикали назад: 111,6° к оси канала)


def rust_spots(nt, p, c, amt=1.0, scale=14.0, seed=0.0, col='#7A4326'):
    nn = noise(nt, p, scale, 2.0, (seed, 3.0, 1.0))
    return mixc(nt, maprange(nt, nn, 0.55, 0.59, 0.0, amt), c, hx(col))


def cyl_front_build(nt, g):
    """торец барабана: 6 тёмных гнёзд с фаской по кругу и ось экстрактора"""
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    dz = fm(nt, 'SUBTRACT', z, GZ_C)
    c = hx('#6E7378')
    for k in range(6):
        a = math.pi / 2 + 2 * math.pi * k / 6
        cx, cz = CH_R * math.cos(a), CH_R * math.sin(a)
        d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', x, cx), fm(nt, 'SUBTRACT', x, cx)),
                              fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', dz, cz), fm(nt, 'SUBTRACT', dz, cz))))
        c = mixc(nt, maprange(nt, d, 0.0064, 0.0056, 0.0, 1.0), c, hx('#B4B9BE'))     # светлая фаска гнезда
        c = mixc(nt, maprange(nt, d, 0.0052, 0.0046, 0.0, 1.0), c, hx('#0E0E10'))     # гнездо
    d0 = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, x), fm(nt, 'MULTIPLY', dz, dz)))
    c = mixc(nt, maprange(nt, d0, 0.0042, 0.0036, 0.0, 1.0), c, hx('#3A3D40'))
    return mixc(nt, maprange(nt, d0, 0.0203, 0.0213, 0.0, 1.0), c, hx('#B0B5BA'))     # фаска кромки


def cyl_flute_extra(nt, p, n, c):
    """барабан: дно долов темнее (читаются шесть долов), кромки долов светлее"""
    x, y, z = sepxyz(nt, p)
    a = fm(nt, 'ARCTAN2', fm(nt, 'SUBTRACT', z, GZ_C), x)
    fl = fm(nt, 'ABSOLUTE', fm(nt, 'SINE', fm(nt, 'MULTIPLY', a, 3.0)))       # 0 — середина дола (0°, 60°…)
    yb = K.band(nt, y, -0.1115, -0.0745, 0.002)
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, fl, 0.62, 0.40, 0.0, 0.80), yb), c, hx('#2E3236'))
    return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, fl, 0.70, 0.86, 0.0, 0.45), yb), c, hx('#EEF2F6'))


def grip_extra(nt, p, n, c):
    """рукоять: насечка ромбом на поле посередине (гладкая рамка вокруг), тёмные пятна пота"""
    x, y, z = sepxyz(nt, p)
    dy, dz = fm(nt, 'SUBTRACT', y, GRIP_C[0]), fm(nt, 'SUBTRACT', z, GRIP_C[1])
    u = fm(nt, 'ADD', fm(nt, 'MULTIPLY', dy, GRIP_D[0]), fm(nt, 'MULTIPLY', dz, GRIP_D[1]))
    v = fm(nt, 'ADD', fm(nt, 'MULTIPLY', dy, -GRIP_D[1]), fm(nt, 'MULTIPLY', dz, GRIP_D[0]))
    m = fm(nt, 'MULTIPLY', K.band(nt, u, -0.044, -0.011, 0.0012), K.band(nt, v, -0.0125, 0.0125, 0.0012))
    ch = W.checker(0.0034, 0.80, '#1A0E08')(nt, p, n, c)
    c = mixc(nt, m, c, ch)
    nn = noise(nt, p, 22.0, 2.0, (4, 4, 4))
    return mixc(nt, maprange(nt, nn, 0.60, 0.66, 0.0, 0.35), c, hx('#4A2C16'))


M_GCYLF = M('GunCylFront', dict(kind='own'), build=cyl_front_build, gloss=0.4)


def fluted_cylinder(seg=72, depth=0.0046, w=19.0):
    """барабан на 6: тело вращения (72 = 6 × 12 сегментов, дол — по центру вершины), шесть долов с круглыми концами
    между гнёздами (0°, 60°…), фаски торцов; торцы закрыты"""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    rings_def = [(CYL_Y0, 0.0213, 0.0, 1), (CYL_Y0 - 0.0016, CYL_R, 0.0, 0), (-0.0735, CYL_R, 0.0, 0),
                 (-0.0765, CYL_R, 0.55, 0), (-0.0795, CYL_R, 0.92, 0), (-0.0830, CYL_R, 1.0, 0),
                 (-0.1030, CYL_R, 1.0, 0), (-0.1065, CYL_R, 0.92, 0), (-0.1095, CYL_R, 0.55, 0),
                 (-0.1125, CYL_R, 0.0, 0), (CYL_Y1 + 0.0016, CYL_R, 0.0, 1), (CYL_Y1, 0.0213, 0.0, 1)]
    rings = []
    for y, r, g, _e in rings_def:
        ring = []
        for i in range(seg):
            th = 2 * math.pi * i / seg
            dd = min(abs(((math.degrees(th) + 30.0) % 60.0) - 30.0), 60.0)    # до ближайшего дола
            f = 0.5 * (1 + math.cos(math.pi * dd / w)) if dd < w else 0.0
            rr = r - depth * f * g
            ring.append(bm.verts.new((rr * math.cos(th), y, GZ_C + rr * math.sin(th))))
        rings.append(ring)
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            if k == 0 or k == len(rings) - 2:          # фаски торцов — «кромка»
                f[elay] = 1.0
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def prism_y(poly_xz, y0, y1):
    """призма вдоль Y по выпуклому сечению [(x, z)] (хомут и обмотка поверх ствола с прилитом)"""
    bm = bmesh.new()
    geo.layers(bm)
    a = [bm.verts.new((x, y0, z)) for x, z in poly_xz]
    b = [bm.verts.new((x, y1, z)) for x, z in poly_xz]
    n = len(poly_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def barrel_section(grow, n_top=24, n_bot=6):
    """сечение «ствол + прилит»: полукруг ствола сверху, прямые бока прилита, скруглённый низ; grow — на сколько
    шире ствола"""
    R = BAR_R + grow
    xh = 0.0074 + grow
    zb, rb = 0.0695 - grow, 0.0040
    pts = []
    for k in range(n_top + 1):                       # сверху: от +X через верх к −X
        t = math.pi * k / n_top
        pts.append((R * math.cos(t), GZ_B + R * math.sin(t)))
    pts.append((-xh, GZ_B - 0.004))
    for k in range(n_bot + 1):                       # низ слева
        t = math.pi + (math.pi / 2) * k / n_bot
        pts.append((-xh + rb + rb * math.cos(t), zb + rb + rb * math.sin(t)))
    for k in range(n_bot + 1):                       # низ справа
        t = 1.5 * math.pi + (math.pi / 2) * k / n_bot
        pts.append((xh - rb + rb * math.cos(t), zb + rb + rb * math.sin(t)))
    pts.append((xh, GZ_B - 0.004))
    return pts


def tape_band(bm, c, d, u0, u1, grow):
    """изолента поверх рукояти: копия сетки рукояти bm, обрезанная плоскостями поперёк оси d (u = u0 и u = u1 от
    точки c), открытые края закрыты, сетка раздута по нормалям на grow"""
    no = Vector((0.0, d[0], d[1]))
    for u, keep_pos in ((u0, True), (u1, False)):
        co = Vector((0.0, c[0] + d[0] * u, c[1] + d[1] * u))
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=co,
                               plane_no=no, clear_inner=keep_pos, clear_outer=not keep_pos)
    bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * grow
    return bm


def build_gun(off):
    it = IT.Item('gun_zip_revolver', off)
    it.node('Body')
    it.node('cylinder', (0, (CYL_Y0 + CYL_Y1) / 2, GZ_C))
    it.node('hammer', (0, -0.0470, 0.0790))
    it.node('Details')
    m_st = W._M('RevSteel', '#6E7378', 'steel_dull',
                Q.chain(W.brush('Y', 0.18), Q.rust(0.35, 6.0, 31.0, '#7E4A2A', 0.70)), gloss=0.5, seed=31.0,
                sat=0.12, width=0.12, edge=0.8, edge_col='#E0E4E8', contrast=1.45)
    m_cy = W.bright('RevCyl', '#A0A6AC', 32.0, extra=cyl_flute_extra)
    m_dk = W.blued('RevDark', '#454B54', 33.0)
    m_wd = W.wood('RevWood', '#8A4A28', 34.0, along='Z', extra=grip_extra)
    m_cu = Q.metal('RevWire', '#C8743A', sat=0.0, gloss=0.6, seed=35.0, width=0.06, axis='Y',
                   extra=Q.chain(Q.turns('Y', 0.0022, '#4A220C', 0.65, slant=0.0),
                                 Q.spots('#6E9078', 0.45, 9.0, 35.0, 0.68)))
    m_cl = W.bright('ClampSteel', '#C2C6C8', 12.0)
    m_tp = W.tape('RevTape', '#2E3034', axis='Z', pitch=0.0050, seed=36.0)
    m_or = Q.flat('RevSightInsert', '#F07A1E')

    # --- рамка: верхняя перемычка над барабаном, окно, низ под барабаном, хвост к рукояти и «рог» над ней;
    # перед окна — узкая стойка (как у настоящей рамки): с ракурса 3/4 спереди виден торец барабана с гнёздами
    fr = [(-0.1215, 0.0525), (-0.0625, 0.0525), (-0.0625, 0.1015), (-0.1215, 0.1015), (-0.1215, 0.1080),
          (-0.0560, 0.1080), (-0.0540, 0.1000), (-0.0500, 0.0870), (-0.0400, 0.0790), (-0.0300, 0.0745),
          (-0.0160, 0.0705), (-0.0060, 0.0695), (-0.0010, 0.0670), (-0.0045, 0.0615), (-0.0070, 0.0540),
          (-0.0150, 0.0400), (-0.0300, 0.0260), (-0.0460, 0.0190), (-0.0540, 0.0180), (-0.0570, 0.0260),
          (-0.0620, 0.0340), (-0.1070, 0.0340), (-0.1215, 0.0385)]
    it.part('Frame', Q.side(fr, FR_T, 0.0025, 3, inset=0.0024), m_st, 'Body', uvw=1.2)
    post = [(-0.1200, 0.0370), (-0.1200, 0.1078), (-0.1300, 0.1060), (-0.1340, 0.1045), (-0.1340, 0.0500),
            (-0.1270, 0.0400)]
    it.part('FramePost', Q.side(post, 0.0095, 0.0020, 2, inset=0.0022), m_st, 'Body', uvw=0.6)
    # щит за барабаном — круглый, шире рамки
    it.part('RecoilShield', Q.lathe_at([(0.0245, -0.0625), (0.0245, -0.0575), (0.0215, -0.0540), (0.0, -0.0540)],
                                       axis='Y', at=(0, 0, GZ_C)), m_st, 'Body', uvw=0.6)
    # защёлка барабана (на видимом боку — самоделка) и заклёпки боковой крышки
    it.part('Latch', K.box((0.0040, 0.0120, 0.0075), 0.0016, (-FR_T - 0.0012, -0.0470, 0.0700)), m_dk, 'Details',
            uvw=0.1)
    for y, z in ((-0.0420, 0.0640), (-0.0230, 0.0610), (-0.0880, 0.0420)):
        for sx in (-1, 1):
            it.part('Rivet', Q.cyl(0.0022, sx * (FR_T - 0.0004), sx * (FR_T + 0.0010), axis='X', seg=16,
                                   at=(0, y, z)), m_dk, 'Details', uvw=0.05)
    W.rear_sight(it, -0.0590, 0.1078, m=m_dk, h=0.0055, w=0.0140)

    # --- барабан: шесть долов, торец с гнёздами, ось экстрактора
    it.part('Cylinder', fluted_cylinder(), m_cy, 'cylinder', uvw=1.3)
    it.part('CylFront', K.disc(0.0222, CYL_Y1 - 0.0002, 64, up=False, axis='Y', cx=GZ_C, cy=0.0), M_GCYLF,
            'cylinder', uvw=1.5, smooth=False, wnormal=False)
    it.part('Yoke', Q.cyl(0.0040, CYL_Y1 - 0.0002, -0.1225, axis='Y', seg=32, at=(0, 0, GZ_C)), m_st, 'cylinder',
            uvw=0.1)

    # --- ствол 4": тонкий, прилит экстрактора на всю длину, планка сверху, мушка-рампа с рыжей вставкой
    it.part('Barrel', W.barrel(BAR_R, -0.1220, MUZ_Y, GZ_B, cap0=False), m_st, 'Body', uvw=1.1)
    W.crown(it, MUZ_Y, GZ_B, BAR_R, 0.0040, m_st)
    lug = [(-0.1250, 0.0890), (MUZ_Y + 0.0004, 0.0890), (MUZ_Y + 0.0004, 0.0760), (MUZ_Y + 0.0040, 0.0695),
           (-0.1250, 0.0695)]
    it.part('Underlug', Q.side(lug, 0.0074, 0.0035, 3), m_st, 'Body', uvw=1.0)
    rib = [(-0.1300, GZ_B + 0.0040), (MUZ_Y + 0.0006, GZ_B + 0.0040), (MUZ_Y + 0.0006, 0.1040),
           (-0.1300, 0.1045)]
    it.part('Rib', Q.side(rib, 0.0040, 0.0012, 2), m_st, 'Body', uvw=0.8)
    ramp = [(-0.2140, 0.1030), (MUZ_Y + 0.0020, 0.1030), (MUZ_Y + 0.0020, 0.1125), (-0.2280, 0.1125)]
    it.part('FrontSight', Q.side(ramp, 0.0018, 0.0010, 1), m_st, 'Details', uvw=0.1)
    it.part('SightInsert', Q.side([(-0.2200, 0.1060), (-0.2160, 0.1040), (-0.2265, 0.1110), (-0.2275, 0.1110)],
                                  0.0020, 0.0, 1), m_or, 'Details', uvw=0.05)
    # самоделка: короткая медная обмотка у рамки и хомут у дула (поверх ствола с прилитом)
    it.part('Wire', prism_y(barrel_section(0.0014), -0.1385, -0.1505), m_cu, 'Details', uvw=0.4)
    it.part('Clamp', prism_y(barrel_section(0.0010), -0.2010, -0.2070), m_cl, 'Details', uvw=0.2)
    it.part('ClampLock', K.box((0.0060, 0.0090, 0.0075), 0.0012, (-BAR_R - 0.0045, -0.2040, 0.0860)), m_cl,
            'Details', uvw=0.1)
    Q.hexbolt(it, (-BAR_R - 0.0078, -0.2040, 0.0860), 'X', r=0.0020, h=0.0030, nd='Details', m=m_cl, seg=6)

    # --- курок со спицей (тёмный), круглая скоба и гнутый спуск
    hm = [(-0.0515, 0.0760), (-0.0515, 0.0935), (-0.0490, 0.1000), (-0.0440, 0.1020), (-0.0330, 0.0995),
          (-0.0215, 0.0950), (-0.0170, 0.0915), (-0.0200, 0.0880), (-0.0330, 0.0858), (-0.0410, 0.0815),
          (-0.0440, 0.0760)]
    it.part('Hammer', Q.side(hm, 0.0042, 0.0016, 2), m_dk, 'hammer', uvw=0.4)
    gpts = [(0, -0.1056, 0.0370), (0, -0.1052, 0.0250), (0, -0.1022, 0.0130), (0, -0.0952, 0.0040),
            (0, -0.0825, -0.0005), (0, -0.0690, 0.0015), (0, -0.0600, 0.0085), (0, -0.0558, 0.0160),
            (0, -0.0545, 0.0240)]
    it.part('Guard', W.tube16(gpts, 0.0042, 0.0026, up=(1, 0, 0)), m_st, 'Body', uvw=0.4)
    tr = [(0, -0.0790, 0.0360), (0, -0.0775, 0.0250), (0, -0.0790, 0.0155), (0, -0.0840, 0.0085),
          (0, -0.0895, 0.0058)]
    it.part('Trigger', K.tube(tr, 0.0038, 0.0021, seg=16, up=(1, 0, 0)), m_dk, 'Details', uvw=0.3)

    # --- рукоять: изогнутая, орех с насечкой, винт; перемотана изолентой внизу
    gp = [(-0.0055, 0.0644), (-0.00275, 0.0523), (0.0011, 0.0385), (0.00825, 0.0220), (0.0165, 0.00825),
          (0.02475, -0.0110), (0.0310, -0.0275), (0.0355, -0.0440), (0.0380, -0.0560), (0.0378, -0.0605),
          (0.0160, -0.0636), (-0.0170, -0.0614), (-0.0195, -0.0561), (-0.0190, -0.0440), (-0.0178, -0.0302),
          (-0.0178, -0.0138), (-0.0209, -0.0011), (-0.0286, 0.0066), (-0.0396, 0.0121), (-0.0484, 0.0165),
          (-0.0534, 0.0231), (-0.0550, 0.0292), (-0.0385, 0.0412), (-0.0220, 0.0539), (-0.0090, 0.0630)]
    gpr = Q.rounded(gp, 0.004, 3)
    it.part('Grip', Q.side(gpr, 0.0165, 0.0, 1, inset=0.0065, edge_ratio=0.5), m_wd, 'Body', uvw=1.2)
    band = tape_band(Q.side(gpr, 0.0165, 0.0, 1, inset=0.0065, edge_ratio=0.5), GRIP_C, GRIP_D, -0.0070, 0.0070,
                     0.0009)
    it.part('GripTape', band, m_tp, 'Details', uvw=0.5)
    sc = (GRIP_C[0] - 0.050 * GRIP_D[0], GRIP_C[1] - 0.050 * GRIP_D[1])
    for sx in (-1, 1):
        it.part('GripScrew', Q.lathe_at([(0.0038, sx * 0.0160), (0.0038, sx * 0.0168), (0.0030, sx * 0.0174),
                                         (0.0, sx * 0.0175)], axis='X', seg=32, at=(0, sc[0], sc[1])), m_cl,
                'Details', uvw=0.05)

    # значок: правый бок, чуть спереди (виден торец барабана с гнёздами) и чуть сверху, дуло вправо-вверх
    dv = Vector((-math.cos(rad(14)) * math.cos(rad(36)), -math.cos(rad(14)) * math.sin(rad(36)), math.sin(rad(14))))
    R = (-dv).to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(rad(-6), 3, 'Z')
    it.empty('icon_view', tuple(dv * 1.5), R.to_euler())
    it.empty('grip_r', (0, 0, 0))
    it.empty('muzzle', (0, MUZ_Y - 0.002, GZ_B))
    it.empty('stow', (0, 0, 0))
    return it


# ======================================================================================================
# ---------- ammo_scrap: самодельные патроны ----------
# Образец — жестяная банка из-под консервов (крышка вскрыта ножом и отогнута), в ней стоят разнокалиберные медные
# гильзы с кривыми свинцовыми пулями. 0,12 × 0,12 × 0,14. Запоминающаяся деталь — отогнутая зубчатая крышка.
# Тона: светлая жесть / тёмные пули / медь гильз. Начало — центр дна.
AR, AH = 0.058, 0.135


def tin_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # остаток бумажной этикетки: выцветшая полоса, оборвана
    ang = fm(nt, 'ARCTAN2', x, fm(nt, 'MULTIPLY', y, -1.0))
    lab = fm(nt, 'MULTIPLY', maprange(nt, z, 0.030, 0.034, 0.0, 1.0), maprange(nt, z, 0.100, 0.096, 0.0, 1.0))
    tear = noise(nt, p, 12.0, 2.0, (2.0, 2.0, 2.0))
    lab = fm(nt, 'MULTIPLY', lab, maprange(nt, fm(nt, 'ADD', fm(nt, 'ABSOLUTE', ang), fm(nt, 'MULTIPLY', tear, 1.2)),
                                           2.2, 2.0, 0.0, 1.0))
    lc = mixc(nt, maprange(nt, z, 0.05, 0.07, 0.0, 1.0), hx('#D9C9A0'), hx('#C8B48A'))
    lc = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, z, 0.060, 0.064, 0.0, 1.0), maprange(nt, z, 0.080, 0.076, 0.0, 1.0)),
              lc, hx('#5E7A8E'))                          # полоса на этикетке — выцветшая синяя
    c = mixc(nt, lab, c, lc)
    return rust_spots(nt, p, c, 0.6, 18.0, 31.0, '#8A5A36')


def brass_extra(nt, p, n, c):
    nn = noise(nt, p, 60.0, 2.0)
    return mixc(nt, maprange(nt, nn, 0.6, 0.66, 0.0, 0.6), c, hx('#6E5030'))


M_TIN = M('Tin', gen('#B9BAB4', 'steel_dull', sat=0.2, width=0.15, keep=(0.07, 0.05), edge=0.4),
          build=worn(hx('#B9BAB4'), hx('#8E8F8A'), hx('#C4C4BE'), MUD, 0.0, 0.03, edge_thr=0.5, nscale=20.0, seed=31.0,
                     fade_amt=0.2, dirt_amt=0.6, extra=tin_extra), gloss=0.4)
M_TIN_IN = M('TinInside', dict(kind='own'), color=hx('#3C3A36'))
M_BRASS = M('Brass', gen('#C8843E', 'steel_dull', sat=0.0, width=0.05, edge=0.5),
            build=worn(hx('#C8843E'), hx('#E2A462'), hx('#BE8448'), MUD, -1, -1, nscale=60.0, seed=32.0, dirt_amt=0.0,
                       extra=brass_extra), gloss=0.5)
M_LEAD = M('Lead', gen('#5E6164', 'steel_dull', sat=0.1, width=0.04, edge=0.3),
           build=worn(hx('#5E6164'), hx('#7E8184'), hx('#66696C'), MUD, -1, -1, nscale=60.0, seed=33.0, dirt_amt=0.0))


def build_ammo(off):
    rnd = random.Random(7)
    it = IT.Item('ammo_scrap', off)
    it.node('Body')
    # банка: рёбра жёсткости, закатанный верхний край
    prof = [(AR - 0.002, 0.0), (AR, 0.004), (AR, 0.040), (AR - 0.0025, 0.044), (AR, 0.048), (AR, 0.088),
            (AR - 0.0025, 0.092), (AR, 0.096), (AR + 0.002, AH - 0.001), (AR - 0.003, AH - 0.004)]
    bm = geo.bm_lathe(prof, seg=16, cap0=True, cap1=False)
    it.part('Can', bm, M_TIN, 'Body', uvw=1.2)
    # внутри: стенка и «дно» под гильзами (тёмное)
    bm = geo.bm_lathe([(AR - 0.003, AH - 0.004), (AR - 0.003, AH - 0.035), (0.0, AH - 0.035)], seg=18, cap0=False,
                      cap1=False)
    for f in bm.faces:
        f.normal_flip()
    it.part('CanInside', bm, M_TIN_IN, 'Body', uvw=0.4)
    # отогнутая крышка: диск на петле сзади, поднят на 115°, зубчатый край
    lid = bmesh.new()
    geo.layers(lid)
    c0 = lid.verts.new((0, 0, 0))
    ring = []
    for k in range(18):
        a = 2 * math.pi * k / 18
        r = (AR - 0.004) * (1.0 if k in (4, 5, 6) else rnd.uniform(0.90, 1.0))
        ring.append(lid.verts.new((r * math.cos(a), r * math.sin(a), 0)))
    for k in range(18):
        lid.faces.new((c0, ring[k], ring[(k + 1) % 18]))
    dup = bmesh.ops.duplicate(lid, geom=list(lid.faces) + list(lid.edges) + list(lid.verts))
    for g in dup['geom']:
        if isinstance(g, bmesh.types.BMVert):
            g.co.z -= 0.0012
        if isinstance(g, bmesh.types.BMFace):
            g.normal_flip()
    IT.xf(lid, Matrix.Translation((0, AR - 0.004, AH + 0.001)) @ Matrix.Rotation(rad(-115), 4, 'X') @
          Matrix.Translation((0, -(AR - 0.004), 0)))
    it.part('Lid', lid, M_TIN, 'Body', uvw=1.0, smooth=False)
    # гильзы с пулями: разной толщины и высоты, чуть вразнобой
    spots = [(0.0, 0.0), (0.026, 0.010), (-0.024, 0.014), (0.012, -0.026), (-0.018, -0.022), (0.004, 0.032),
             ]
    for k, (x, y) in enumerate(spots):
        r = rnd.choice((0.0075, 0.0085, 0.010, 0.011))
        top = AH - 0.012 + rnd.uniform(-0.008, 0.012)
        tilt = Matrix.Rotation(rnd.uniform(-0.18, 0.18), 4, 'X') @ Matrix.Rotation(rnd.uniform(-0.18, 0.18), 4, 'Y')
        T = Matrix.Translation((x, y, AH - 0.035)) @ tilt
        h = top - (AH - 0.035)
        bm = W._ORIG['lathe']([(r, 0.0), (r, h), (r * 0.9, h + 0.002)], 24, 'Z', None, None, False, False)
        IT.xf(bm, T)
        it.part('Case', bm, M_BRASS, 'Body', uvw=0.7, smooth=True)
        bl = r * 0.82
        bm = W._ORIG['lathe']([(bl, 0.0), (bl * 0.95, 0.010), (bl * 0.5, 0.017),
                               (0.0, 0.019 + rnd.uniform(-0.002, 0.003))], 24, 'Z', None, None, True, False)
        for v in bm.verts:                                   # кривые пули: перекос
            v.co.x += v.co.z * rnd.uniform(-0.25, 0.25)
        IT.xf(bm, T @ Matrix.Translation((0, 0, h + 0.001)))
        it.part('Bullet', bm, M_LEAD, 'Body', uvw=0.7)
    it.empty('grip_r', (0, -AR, 0.06))
    K.icon_view(it, (-0.45, -0.85, 1.25))              # значок: сверху-спереди — видно гильзы и отогнутую крышку
    return it


# ======================================================================================================
# ---------- med_bandage: бинт ----------
# Образец — скатанный бинт из небелёного льна, перевязан ниткой крест-накрест, бумажная обёртка-пояс с зелёной
# меткой и белым крестом (красного нет, Каталог 1.9). ⌀ 0,09 × 0,105 (×1,5). Хвост бинта свисает — по нему
# узнаётся рулон ткани, а не банка. Тона: светлый лён / тёмная нитка / зелёная метка. Начало — центр рулона.
BR_, BWD = 0.045, 0.105


def bandage_cross():
    c = IT.Canvas(128, 128)
    c.rect(0.08, 0.08, 0.92, 0.92, '#2F8A4E', r=0.08)
    c.rect(0.40, 0.20, 0.60, 0.80, '#F2F0E8')
    c.rect(0.20, 0.40, 0.80, 0.60, '#F2F0E8')
    return c.image('bandage_cross')


IMG_CROSS = bandage_cross()


def linen_end_build(nt, g):
    """торцы рулона: спираль слоёв"""
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', y, y), fm(nt, 'MULTIPLY', z, z)))
    a = fm(nt, 'ARCTAN2', z, y)
    ph = fm(nt, 'FRACT', fm(nt, 'ADD', fm(nt, 'DIVIDE', r, 0.0032), fm(nt, 'DIVIDE', a, 2 * math.pi)))
    c = mixc(nt, maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', ph, 0.5)), 0.30, 0.45, 0.0, 1.0),
             hx('#E2D8BF'), hx('#B8AC90'))
    return mixc(nt, maprange(nt, r, 0.009, 0.0075, 0.0, 1.0), c, hx('#3A342C'))


def wrapper_extra(nt, p, n, c):
    # метка спереди, чуть выше середины: проекция вдоль −Y (поверхность рулона там почти плоская)
    return IT.decal(nt, c, IMG_CROSS, p, (-0.019, 0.0, -0.010), (1, 0, 0), (0, 0, 1), 0.038, 0.038,
                    normal_axis=(1, -1), facing=0.35)


M_LINEN = M('Linen', gen('#E0D6BE', 'plastic_ivory', sat=0.3, width=0.12, keep=(0.07, 0.05), edge=0.15, bump=0.4),
            build=worn(hx('#E0D6BE'), hx('#C8BCA0'), hx('#E8E0CC'), MUD, -0.045, -0.03, edge_thr=0.6, nscale=14.0,
                       seed=41.0, fade_amt=0.2, dirt_amt=0.4))
M_LINEN_END = M('LinenEnd', dict(kind='own'), build=linen_end_build)
M_WRAPPER = M('BandageWrapper', gen('#D8CDB0', 'plastic_ivory', sat=0.2, width=0.12, keep=(0.07, 0.05), edge=0.2),
              build=worn(hx('#D8CDB0'), hx('#B8AC90'), hx('#E2D8BE'), MUD, -1, -1, nscale=18.0, seed=42.0,
                         dirt_amt=0.0, extra=wrapper_extra))
M_THREAD = M('Thread', dict(kind='own'), color=hx('#4A3A2C'))


def build_bandage(off):
    it = IT.Item('med_bandage', off)
    it.node('Body')
    it.node('Details')
    prof = [(BR_ - 0.003, -BWD / 2), (BR_, -BWD / 2 + 0.004), (BR_ + 0.0008, 0.0), (BR_, BWD / 2 - 0.004),
            (BR_ - 0.003, BWD / 2)]
    bm = geo.bm_lathe(prof, seg=16, axis='X', mats=[0, 0, 0, 0], cap0=False, cap1=False)
    it.part('Roll', bm, M_LINEN, 'Body', uvw=1.2)
    for sx in (-1, 1):                                       # торцы — спираль слоёв (веер треугольников, 64)
        it.part('RollEnd', K.disc(BR_ - 0.003, sx * BWD / 2, 64, up=sx > 0, axis='X'), M_LINEN_END, 'Body', uvw=1.2,
                smooth=False, wnormal=False)
    # обёртка-пояс
    bm = geo.bm_lathe([(BR_ + 0.0018, -0.026), (BR_ + 0.0022, 0.0), (BR_ + 0.0018, 0.026)], seg=16, axis='X',
                      cap0=False, cap1=False)
    it.part('Wrapper', bm, M_WRAPPER, 'Body', uvw=1.6)
    # хвост бинта: отмотался спереди снизу и свисает
    pts = [(0, -BR_ * math.cos(a), -BR_ * math.sin(a)) for a in (rad(20), rad(-10))] + \
          [(0, -BR_ - 0.010, -0.034), (0, -BR_ - 0.012, -0.046)]
    bm = IT.bm_sweep(pts, 0.044, 0.0016, seg=4, up=(1, 0, 0), phase=0.5)
    IT.xf(bm, Matrix.Translation((0.004, 0, 0)))
    it.part('Tail', bm, M_LINEN, 'Body', uvw=1.0)
    # нитка крест-накрест
    for sx in (-1, 1):
        bm = geo.bm_torus(BR_ + 0.0026, 0.0014, seg=16, rseg=3)
        IT.xf(bm, Matrix.Translation((sx * 0.036, 0, 0)) @ Matrix.Rotation(rad(90), 4, 'Y') @
              Matrix.Rotation(rad(sx * 8), 4, 'X'))
        it.part('Thread', bm, M_THREAD, 'Details', uvw=0.5)
    it.part('Knot', IT.bm_cbox((0.010, 0.008, 0.007), 0.002, (0.036, 0.0, BR_ + 0.004)), M_THREAD, 'Details',
            uvw=0.4)
    K.icon_view(it, (-1.0, -0.75, 0.80))              # значок: видно торец рулона со спиралью слоёв
    it.empty('grip_r', (0, 0, 0))
    return it


# ======================================================================================================
# ---------- food_baked_potato: печёный картофель ----------
# Образец — две печёные в золе картофелины, завёрнутые в лопух (лист подпалился и пожух — жёлто-бурый, на траве
# не теряется), перевязаны травинкой. 0,24 × 0,17 × 0,10. Запоминающаяся деталь — лопнувшая кожура одной
# картофелины, видна жёлтая мякоть. Тона: светлый пожухший лист / тёмная обугленная кожура / жёлтая мякоть.
def potato_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    c = mixc(nt, maprange(nt, noise(nt, p, 22.0, 2.0), 0.35, 0.65, 0.0, 1.0), hx('#8A6440'), hx('#6E4C30'))
    char = noise(nt, p, 9.0, 2.0, (3, 1, 2))
    c = mixc(nt, maprange(nt, char, 0.56, 0.62, 0.0, 0.9), c, hx('#2A2018'))       # обугленные пятна
    ash = noise(nt, p, 14.0, 2.0, (7, 7, 7))
    c = mixc(nt, maprange(nt, ash, 0.62, 0.66, 0.0, 0.6), c, hx('#A69C8C'))        # зола
    # трещина кожуры с мякотью — на верхней картофелине сверху (по свойству объекта 'split')
    from lib.shelter import obj_attr
    sp = obj_attr(nt, 'split')
    line = fm(nt, 'ABSOLUTE', fm(nt, 'ADD', fm(nt, 'SUBTRACT', y, 0.0), fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(
        nt, p, 30.0, 1.0), 0.5), 0.012)))
    crack = fm(nt, 'MULTIPLY', maprange(nt, line, 0.010, 0.006, 0.0, 1.0), sp)
    nz = sepxyz(nt, texco(nt, None).outputs['Normal'])[2]
    crack = fm(nt, 'MULTIPLY', crack, maprange(nt, nz, 0.3, 0.6, 0.0, 1.0))
    c = mixc(nt, crack, c, hx('#EBC765'))
    return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, line, 0.012, 0.010, 0.0, 1.0), fm(nt, 'MULTIPLY', sp,
                maprange(nt, line, 0.006, 0.0075, 0.0, 1.0))), c, hx('#3A2A1C'))


def leaf_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    c = mixc(nt, maprange(nt, noise(nt, p, 7.0, 2.0), 0.35, 0.65, 0.0, 1.0), hx('#B79A4E'), hx('#9C8440'))
    # жилки: средняя вдоль Y и боковые ёлочкой
    mid = maprange(nt, fm(nt, 'ABSOLUTE', x), 0.004, 0.002, 0.0, 1.0)
    side = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', y,
                                                                                     fm(nt, 'MULTIPLY', fm(nt, 'ABSOLUTE', x), 0.7)), 0.035)), 0.5))
    vein = fm(nt, 'MAXIMUM', mid, fm(nt, 'MULTIPLY', maprange(nt, side, 0.05, 0.02, 0.0, 0.8),
                                     maprange(nt, fm(nt, 'ABSOLUTE', x), 0.01, 0.02, 0.0, 1.0)))
    c = mixc(nt, vein, c, hx('#D9C585'))
    # подпалины по краю
    r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, x), fm(nt, 'MULTIPLY', y, y)))
    burn = fm(nt, 'ADD', fm(nt, 'DIVIDE', r, 0.12), fm(nt, 'MULTIPLY', noise(nt, p, 16.0, 2.0), 0.5))
    return mixc(nt, maprange(nt, burn, 1.05, 1.15, 0.0, 0.85), c, hx('#4A3A24'))


M_POTATO = M('PotatoSkin', dict(kind='own'), build=potato_build, bump=lambda nt: noise(
    nt, texco(nt, None).outputs['Object'], 40.0, 2.0), bump_strength=0.5, bump_distance=0.002)
M_LEAF = M('BurdockLeaf', dict(kind='own'), build=leaf_build)
M_GRASS = M('GrassTie', dict(kind='own'), build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 30.0, 1.0), 0.4, 0.6, 0.0, 1.0),
    hx('#8EA040'), hx('#B4B45A')))


def bm_potato(L, W, H, seed):
    rnd = random.Random(seed)
    bm = geo.bm_lathe([(0.0, -0.5)] + [(math.sin(math.pi * t / 6), -0.5 + t / 6) for t in range(1, 6)] + [(0.0, 0.5)],
                      seg=10, axis='X')
    for v in bm.verts:
        x, y, z = v.co
        k = 1.0 + 0.10 * math.sin(x * 9 + seed) * math.cos(y * 7 - seed) + rnd.uniform(-0.03, 0.03)
        v.co = Vector((x * L, y * W * 0.5 * k, z * H * 0.5 * k))
    return bm


def build_potato(off):
    it = IT.Item('food_baked_potato', off)
    it.node('Body')
    it.node('Details')
    # лист лопуха: сердцевидный, края подняты чашей вокруг картофелин
    nu, nv = 9, 7
    leaf = bmesh.new()
    geo.layers(leaf)
    grid = []
    for j in range(nv):
        row = []
        for i in range(nu):
            u = (i / (nu - 1)) * 2 - 1
            v = (j / (nv - 1)) * 2 - 1
            w = 0.125 * (1 - 0.25 * max(0, v) ** 2) * (0.75 + 0.25 * math.cos(v * 1.4))
            x = u * w
            y = v * 0.095 + (0.012 if abs(u) > 0.6 and v < -0.6 else 0.0)
            z = 0.004 + 0.060 * (abs(u) ** 2.2) + 0.018 * (abs(v) ** 2)
            row.append(leaf.verts.new((x, y, z)))
        grid.append(row)
    for j in range(nv - 1):
        for i in range(nu - 1):
            leaf.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(leaf, faces=leaf.faces[:])
    if leaf.faces[nu // 2 + (nu - 1) * (nv // 2)].normal.z < 0:
        for f in leaf.faces:
            f.normal_flip()
    dup = bmesh.ops.duplicate(leaf, geom=list(leaf.faces) + list(leaf.edges) + list(leaf.verts))
    for g in dup['geom']:
        if isinstance(g, bmesh.types.BMVert):
            g.co.z -= 0.0015
        if isinstance(g, bmesh.types.BMFace):
            g.normal_flip()
    it.part('Leaf', leaf, M_LEAF, 'Body', uvw=1.0, smooth=True, wnormal=False)
    for k, (x, y, z, L, W, H, yaw, split) in enumerate(((-0.040, 0.010, 0.040, 0.115, 0.078, 0.066, 12, 0),
                                                         (0.042, -0.006, 0.044, 0.110, 0.074, 0.070, -18, 1))):
        bm = bm_potato(L, W, H, 5 + k)
        IT.xf(bm, Matrix.Translation((x, y, z)) @ Matrix.Rotation(rad(90 + yaw), 4, 'Z') @ Matrix.Rotation(rad(8), 4, 'X'))
        it.part('Potato', bm, M_POTATO, 'Body', uvw=1.4, split=split)
    # травинка: обвязка поперёк свёртка
    pts = []
    for i in range(14):
        a = 2 * math.pi * i / 13
        pts.append((0.004 + 0.003 * math.sin(a * 2), 0.072 * math.cos(a), 0.044 + 0.050 * math.sin(a)))
    bm = IT.bm_sweep(pts, 0.0045, 0.0009, seg=4, up=(1, 0, 0), cap0=False, cap1=False)
    it.part('Tie', bm, M_GRASS, 'Details', uvw=0.6)
    it.part('TieEnd', IT.bm_sweep([(0.004, 0.0, 0.094), (0.02, -0.01, 0.10), (0.04, -0.02, 0.098)], 0.0045, 0.0009,
                                  seg=4, up=(0, 0, 1)), M_GRASS, 'Details', uvw=0.4)
    it.empty('grip_r', (0, 0, 0.05))
    return it


# ======================================================================================================
# ---------- bp_scrap_1…4: обрывки чертежа ----------
# Образец — синька: синяя бумага с белыми линиями чертежа. Лист 0,40 × 0,28 (×1,5) порван на четыре четверти
# (Работники 5: из четырёх обрывков собирается чертёж). Каждый обрывок: два ровных края листа и два рваных к центру;
# в своём углу листа — круглый штамп места (цвет штампа — акцент). Тона: белые линии / синяя бумага / штамп.
SW, SHT = 0.40, 0.28


def blueprint_image():
    c = IT.Canvas(1024, 716, bg=_c('#2B5A9C'))
    wl = '#E6EEF5'
    c.rect(0.02, 0.03, 0.98, 0.97, wl, r=0.0)
    c.rect(0.025, 0.037, 0.975, 0.963, '#2B5A9C')
    # сетка-разметка, бледная
    for i in range(1, 20):
        c.line([(i / 20, 0.04), (i / 20, 0.96)], 0.0012, (0.55, 0.68, 0.84, 0.45))
    for j in range(1, 14):
        c.line([(0.03, j / 14), (0.97, j / 14)], 0.0012, (0.55, 0.68, 0.84, 0.45))
    # машина-работник сбоку: корпус, колёса, манипулятор, — главная фигура через все четверти
    c.rect(0.28, 0.36, 0.72, 0.62, wl, r=0.02)
    c.rect(0.285, 0.367, 0.715, 0.613, '#2B5A9C', r=0.018)
    for cu in (0.36, 0.64):
        c.circle(cu, 0.30, 0.075, wl, ring=0.006)
        c.circle(cu, 0.30, 0.025, wl, ring=0.004)
    c.line([(0.50, 0.62), (0.50, 0.78), (0.66, 0.86), (0.80, 0.80)], 0.006, wl)
    c.circle(0.50, 0.78, 0.018, wl, ring=0.004)
    c.circle(0.66, 0.86, 0.014, wl, ring=0.004)
    c.line([(0.80, 0.80), (0.84, 0.76)], 0.005, wl)
    c.line([(0.80, 0.80), (0.85, 0.83)], 0.005, wl)
    c.circle(0.42, 0.50, 0.05, wl, ring=0.004)                       # гнездо ядра
    c.circle(0.42, 0.50, 0.02, wl)
    # размерные линии
    c.line([(0.28, 0.15), (0.72, 0.15)], 0.003, wl)
    for u in (0.28, 0.72):
        c.line([(u, 0.13), (u, 0.17)], 0.003, wl)
    c.line([(0.18, 0.36), (0.18, 0.62)], 0.003, wl)
    for v in (0.36, 0.62):
        c.line([(0.165, v), (0.195, v)], 0.003, wl)
    # спецификация слева сверху, штрихами
    for k in range(5):
        c.rect(0.06, 0.86 - k * 0.04, 0.06 + (0.16 if k % 2 else 0.12), 0.875 - k * 0.04, wl)
    # основная надпись справа снизу
    c.rect(0.74, 0.05, 0.96, 0.17, wl)
    c.rect(0.745, 0.057, 0.955, 0.163, '#2B5A9C')
    for k in range(3):
        c.rect(0.76, 0.07 + k * 0.03, 0.90, 0.08 + k * 0.03, wl)
    # потёртости и разводы
    m = c.noise_mask(5, 51, 0.62, 0.15)
    c._put(m * 0.35, (0.75, 0.82, 0.90, 1.0))
    return c


def _c(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.0,)


BP = blueprint_image()
STAMP_COL = '#8E4FC2'          # фиолетовый штамп места (акцент); цвет места — вопрос к дизайну
for cu, cv in ((0.10, 0.13), (0.90, 0.87), (0.10, 0.87), (0.90, 0.25)):
    BP.circle(cu, cv, 0.045, (0.56, 0.31, 0.76, 0.85), ring=0.010)
    BP.circle(cu, cv, 0.028, (0.56, 0.31, 0.76, 0.85), ring=0.005)
    BP.rect(cu - 0.020, cv - 0.006, cu + 0.020, cv + 0.006, (0.56, 0.31, 0.76, 0.85))
IMG_BP = BP.image('blueprint')
QUARTERS = {1: (-1, 1), 2: (1, 1), 3: (-1, -1), 4: (1, -1)}      # левая верхняя, правая верхняя, левая/правая нижние


def bp_front_build_for(k):
    sx, sy = QUARTERS[k]
    cx, cy = sx * SW / 4, sy * SHT / 4

    def build(nt, g):
        p = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, p)
        u = fm(nt, 'DIVIDE', fm(nt, 'ADD', x, cx + SW / 2), SW)
        v = fm(nt, 'DIVIDE', fm(nt, 'ADD', y, cy + SHT / 2), SHT)
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = IMG_BP
        t.extension = 'EXTEND'
        nt.links.new(combxyz(nt, u, v, 0.0), t.inputs['Vector'])
        c = t.outputs['Color']
        # сгибы и грязь
        fold = fm(nt, 'MINIMUM', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', u, 0.25)),
                  fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', u, 0.75)))
        c = mixc(nt, maprange(nt, fold, 0.004, 0.0, 0.0, 0.4), c, hx('#1E3E6E'))
        return mixc(nt, maprange(nt, noise(nt, p, 18.0, 2.0), 0.6, 0.66, 0.0, 0.35), c, hx('#4A5A60'))
    return build


M_BP_BACK = M('BpBack', dict(kind='own'), build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 12.0, 2.0), 0.4, 0.7, 0.0, 1.0),
    hx('#B9C6D4'), hx('#A2B2C4')))
M_BP = {k: M('BpFront%d' % k, dict(kind='own'), build=bp_front_build_for(k)) for k in QUARTERS}


def bm_paper(poly_fn, nu, nv, w, h, curl, seed, mat_front=0, mat_back=1, gap=0.0009):
    """лист бумаги w × h сеткой nu × nv с центром в нуле; poly_fn(u, v, x, y) → (x, y) — рваные края;
    изгиб curl(x, y) → z. Две стороны (лицо — материал 0, изнанка — 1)."""
    bm = bmesh.new()
    geo.layers(bm)
    G = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            x, y = (u - 0.5) * w, (v - 0.5) * h
            x, y = poly_fn(u, v, x, y)
            row.append(bm.verts.new((x, y, curl(x, y))))
        G.append(row)
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]))
            f.material_index = mat_front
    back = bm.copy()
    for v in back.verts:
        v.co.z -= gap
    for f in back.faces:
        f.normal_flip()
        f.material_index = mat_back
    return bm, back


def build_bp(k, off):
    sx, sy = QUARTERS[k]
    it = IT.Item('bp_scrap_%d' % k, off)
    it.node('Body')
    rnd = random.Random(60 + k)
    qw, qh = SW / 2, SHT / 2
    jag_x = [rnd.uniform(-0.010, 0.010) for _ in range(12)]
    jag_y = [rnd.uniform(-0.010, 0.010) for _ in range(12)]

    def tear(u, v, x, y):
        # рваные края — со стороны центра листа: по x — край u = 0 при sx > 0, u = 1 при sx < 0; по y аналогично
        torn_u = 0.0 if sx > 0 else 1.0
        torn_v = 0.0 if sy > 0 else 1.0
        if abs(u - torn_u) < 1e-6:
            x += jag_x[int(v * 10)] + (rnd.uniform(-0.004, 0.004))
        if abs(v - torn_v) < 1e-6:
            y += jag_y[int(u * 10)] + (rnd.uniform(-0.004, 0.004))
        return x, y

    curl = lambda x, y: 0.010 * ((x / qw * 2) ** 2) * (0.6 + 0.4 * sy * y / qh) + 0.004 * (y / qh * 2) ** 2 + 0.001
    bm, back = bm_paper(tear, 16, 12, qw, qh, curl, k)
    it.part('Sheet', bm, [M_BP[k], M_BP_BACK], 'Body', uvw=1.8, smooth=True, wnormal=False)
    it.part('SheetBack', back, [M_BP[k], M_BP_BACK], 'Body', uvw=0.45, smooth=True, wnormal=False)
    it.empty('grip_r', (0, 0, 0))
    return it


# ======================================================================================================
# ---------- note: записка ----------
# Образец — тетрадный лист в клетку, сложенный пополам (одна половина чуть приподнята), вырван из тетради — край
# у корешка рваный. Сверху — строки от руки. 0,17 × 0,24 в развороте (×1,5). Тона: светлая бумага / тёмные строки /
# синие клетки.
def note_image():
    c = IT.Canvas(512, 720, bg=_c('#EEEAE0'))
    for i in range(0, 34):
        c.line([(i / 33, 0), (i / 33, 1)], 0.0018, (0.55, 0.66, 0.84, 0.55))
    for j in range(0, 47):
        c.line([(0, j / 46), (1, j / 46)], 0.0018, (0.55, 0.66, 0.84, 0.55))
    rnd = random.Random(70)
    # строки от руки на верхней половине (v > 0.5): волнистые штрихи
    for line in range(7):
        v = 0.92 - line * 0.055
        u = 0.08 + rnd.uniform(0, 0.05)
        end = rnd.uniform(0.55, 0.92) if line < 6 else 0.40
        while u < end:
            w = rnd.uniform(0.04, 0.12)
            pts = [(u + w * t / 6, v + 0.008 * math.sin(t * 2.3 + line) + rnd.uniform(-0.003, 0.003)) for t in range(7)]
            c.line(pts, 0.006, '#2C3550')
            u += w + rnd.uniform(0.015, 0.03)
    # подчёркнутое слово и стрелка в конце
    c.line([(0.10, 0.52), (0.36, 0.53)], 0.005, '#2C3550')
    c.line([(0.44, 0.55), (0.62, 0.55), (0.58, 0.58)], 0.005, '#2C3550')
    m = c.noise_mask(4, 71, 0.62, 0.2)
    c._put(m * 0.3, (0.72, 0.66, 0.52, 1.0))
    return c.image('note')


IMG_NOTE = note_image()
NW, NH = 0.17, 0.24


def note_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    # развёртка: верхняя половина поднята по сгибу y = 0 — координата вдоль листа ≈ y + z (небольшой угол)
    along = fm(nt, 'ADD', y, fm(nt, 'MULTIPLY', z, 0.9))
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = IMG_NOTE
    t.extension = 'EXTEND'
    nt.links.new(combxyz(nt, fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', x, NW)), fm(nt, 'ADD', 0.5, fm(nt, 'DIVIDE', along, NH)),
                         0.0), t.inputs['Vector'])
    c = t.outputs['Color']
    fold = maprange(nt, fm(nt, 'ABSOLUTE', y), 0.003, 0.0, 0.0, 0.35)
    return mixc(nt, fold, c, hx('#8E887C'))


M_NOTE = M('NotePaper', dict(kind='own'), build=note_build)
M_NOTE_BACK = M('NoteBack', dict(kind='own'), build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 10.0, 2.0), 0.4, 0.7, 0.0, 1.0),
    hx('#E2DDD0'), hx('#D2CCBE')))


def build_note(off):
    it = IT.Item('note', off)
    it.node('Body')
    rnd = random.Random(72)
    jag = [rnd.uniform(-0.006, 0.004) for _ in range(12)]

    def tear(u, v, x, y):
        if u < 1e-6:                                             # край у корешка — рваный
            x += jag[int(v * 10)]
        return x, y

    def fold(x, y):
        # нижняя половина лежит, верхняя поднята по сгибу на 18°
        return 0.0012 + (max(0.0, y) * math.tan(rad(18)) if y > 0 else 0.0)
    bm, back = bm_paper(tear, 12, 16, NW, NH, fold, 72)
    it.part('Sheet', bm, [M_NOTE, M_NOTE_BACK], 'Body', uvw=1.8, smooth=False, wnormal=False)
    it.part('SheetBack', back, [M_NOTE, M_NOTE_BACK], 'Body', uvw=0.5, smooth=False, wnormal=False)
    it.empty('grip_r', (0, 0, 0))
    return it


# ======================================================================================================
BUILDERS = {'bat_lead': build_bat, 'core_simple': build_core, 'gun_zip_revolver': build_gun, 'ammo_scrap': build_ammo,
            'med_bandage': build_bandage, 'food_baked_potato': build_potato, 'note': build_note}
for _k in QUARTERS:
    BUILDERS['bp_scrap_%d' % _k] = (lambda k: (lambda off: build_bp(k, off)))(_k)
ORDER = ['bat_lead', 'core_simple', 'gun_zip_revolver', 'ammo_scrap', 'med_bandage', 'food_baked_potato',
         'bp_scrap_1', 'bp_scrap_2', 'bp_scrap_3', 'bp_scrap_4', 'note']
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((0.5 * k, 0.0, 0.0))
for it in IT.Item.ALL.values():
    tris = sum(len(o.data.polygons) for o in it.parts)
    print('ITEM', it.name, 'parts', len(it.parts), 'faces', tris)
bpy.context.scene['items'] = ','.join(ORDER)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'items_p0.blend'))
print('SAVED BLEND items_p0')

# Предметы P1, пакет 2д (поток 2) — ценные находки, контейнер art/export/items_p1e.glb (общий атлас).
# Форма — от производителя (Каталог 3.9): бункер 1-го тира — гражданская оборона (ГО); охранная техника Смотрителя.
# Красного нет даже у вещей Надзора. «Мелочь в руке» — в 1,5 раза крупнее настоящей.
#   card_1      — ключ-карта 1-го тира: пропуск ГО — пластиковая карта с жёлто-чёрной диагональной полосой, тёмной
#                 магнитной полосой и дыркой под шнурок, на шнурке.
#   core_bunker — ядро бункера: бронированная кассета с круглым стеклянным окошком (холодное мерцание) и запорным
#                 кольцом с рукоятками, как у гермодвери; ручка сверху.
#   core_boss_1 — ядро босса 1-го тира: гранёный блок в форме щита (охранная техника, Смотритель), светлые
#                 керамические грани на графитовом основании, вертикальная щель-«зрачок» с холодным свечением.
#   part_hermo  — гермомеханизм: штурвал-кремальера гермодвери — колесо со спицами, зубчатая рейка, два запорных
#                 ригеля с жёлто-чёрной разметкой ГО.
#   parcel      — посылка курьера: картонная коробка, крест-накрест фирменная лента службы доставки (бирюзовая —
#                 предложение Каталога 5.2), накладная, сбитые тёмные углы.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_p1e/build_items_p1e.py              (→ items_p1e.blend)
#   Blender -b art/source/items_p1e/items_p1e.blend --python art/source/items_p1e/export_items_p1e.py
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p1e.glb   (кадры)
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1e.glb kind=resource
#
# Оси: дном на −Z, «лицом» (окошко, знак, накладная) к −Y; начало — grip_r.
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


def plastic(name, base, seed=0.0, tile='plastic_ivory', gloss=0.4, extra=None, sat=0.0):
    # круг 2: полимер с зерном и светлыми кромками (раньше — облачные пятна фактуры шириной 0,45 м)
    return R.plastic(name, base, seed, gloss=gloss, extra=extra, tile=tile if tile != 'steel_dull' else
                     'plastic_graphite')


def glow_build(col_base, col_hi, ring_r, axis='Y', c0=(0.0, 0.0)):
    """стекло окошка: тёмное с холодным бликом; свечение (Emit) — мягкое пятно с яркой серединой"""
    def build(nt, g):
        p = texco(nt, None).outputs['Object']
        r = K.radial(nt, p, axis, c0)
        # круг 2: выключенное окошко (в атлас) — тёмное стекло с голубым ядром и косым бликом, не белое пятно
        c = mixc(nt, maprange(nt, r, ring_r * 0.15, ring_r * 0.75, 0.0, 1.0), hx(col_hi), hx(col_base))
        x, y, z = sepxyz(nt, p)
        a, b = {'Y': (x, z), 'Z': (x, y), 'X': (y, z)}[axis]
        d = fm(nt, 'SUBTRACT', fm(nt, 'SUBTRACT', b, c0[1]), fm(nt, 'SUBTRACT', a, c0[0]))     # к левому верху
        c = mixc(nt, fm(nt, 'MULTIPLY', K.band(nt, d, ring_r * 0.45, ring_r * 0.80, ring_r * 0.05), 0.75), c,
                 hx('#EAF6FA'))
        # свечение (карта): голубое × 0,5, ярче в середине — силу по состоянию задаёт игра
        em = mixc(nt, maprange(nt, r, ring_r * 0.15, ring_r * 0.95, 0.0, 1.0), (0.22, 0.40, 0.48, 1),
                  (0.05, 0.11, 0.15, 1))
        nt.links.new(em, g.inputs['Emit'])
        g.inputs['EmitStrength'].default_value = 0.0
        return c
    return build


# ======================================================================================================
# ---------- card_1 ----------
CD_W, CD_H, CD_T = 0.130, 0.082, 0.0055


def card_img():
    c = K.canvas(512, 324)
    c.rect(0, 0, 1, 1, '#ECEAE2')
    # жёлто-чёрная диагональная полоса ГО через карту
    for k in range(-6, 14):
        u0 = k * 0.09
        c.line([(u0, -0.1), (u0 + 0.55, 1.1)], 0.045, '#F0C020' if k % 2 else '#24262A')
    c.a[..., :3] = np.where((np.abs((c.u - 0.55) * 0.82 + (c.v - 0.5) * -0.57) < 0.14)[..., None], c.a[..., :3],
                            np.array(K.hexc('#ECEAE2')[:3], np.float32))
    # знак ГО (треугольник в круге), фото и строки
    c.circle(0.16, 0.74, 0.085, '#2E5FB0')
    c.line([(0.11, 0.70), (0.16, 0.80), (0.21, 0.70), (0.11, 0.70)], 0.02, '#F0C020')
    c.rect(0.70, 0.52, 0.90, 0.90, '#B8BCC0', r=0.01)
    c.circle(0.80, 0.78, 0.045, '#7E848A')
    c.rect(0.74, 0.55, 0.86, 0.66, '#7E848A', r=0.02)
    K.scribble(c, 0.08, 0.28, 0.45, 2, 0.10, '#3A3E44', w=0.025, seed=21)
    return c.image('card_face')


import numpy as np
IMG_CARD = card_img()
M_CARD = K.image_mat('CardFace', IMG_CARD, K.uv_planar((-CD_W / 2, -CD_H / 2, 0), (1, 0, 0), (0, 1, 0), CD_W, CD_H),
                     under='#ECEAE2', gloss=0.5,
                     post=lambda nt, p, c: K.spots(nt, p, c, '#B8B4A6', 0.35, 30.0, 21.0, thr=0.62))
M_CARDBACK = M('CardBack', dict(kind='own'), build=lambda nt, g: mixc(
    nt, K.band(nt, sepxyz(nt, texco(nt, None).outputs['Object'])[1], 0.010, 0.026, 0.0008), hx('#DCD9D0'),
    hx('#2A2C30')), gloss=0.4)
M_LANYARD = R.cloth('Lanyard', '#2E5FB0', pitch=0.0018, seed=22.0, width=0.03)
M_CLIPM = R.steel('LanyardClip', '#A8AAAA', seed=23.0, width=0.03)


def build_card(off):
    it = IT.Item('card_1', off)
    it.node('Body')
    it.node('Details')
    # карта: контур со скруглёнными углами и дыркой у короткого края (+X)
    poly = []
    r = 0.008
    for cx_, cy_, a0 in ((CD_W / 2 - r, -CD_H / 2 + r, -90), (CD_W / 2 - r, CD_H / 2 - r, 0),
                         (-CD_W / 2 + r, CD_H / 2 - r, 90), (-CD_W / 2 + r, -CD_H / 2 + r, 180)):
        for k in range(12):
            a = rad(a0 + 90 * k / 11)
            poly.append((cx_ + math.cos(a) * r, cy_ + math.sin(a) * r))
    bm = K.prism(poly, CD_T / 2, axis='Z', mat_side=1)
    for f in bm.faces:
        f.normal_update()
        if f.normal.z < -0.5:
            f.material_index = 1
    it.part('Card', bm, [M_CARD, M_CARDBACK], 'Body', uvw=2.0, smooth=False, wnormal=False)
    # дырка — тёмное кольцо-люверс
    it.part('Eyelet', K.ring(0.0060, 0.0016, 10, 4, (CD_W / 2 - 0.012, 0.0, 0.0)), M_CLIPM, 'Details', uvw=0.2)
    # шнурок: плоская лента петлёй, лежит рядом
    pts = []
    for i in range(17):
        a = 2 * math.pi * i / 16
        pts.append((CD_W / 2 - 0.012 + 0.045 + math.cos(a + math.pi) * 0.045 * 1.0,
                    math.sin(a + math.pi) * 0.060, -CD_T / 2 + 0.0016 + (0.0035 if 2 < i < 14 else 0.0)))
    it.part('Lanyard', K.tube(pts, 0.0016, 0.0060, seg=4, up=(0, 0, 1), cap0=False, cap1=False), M_LANYARD,
            'Details', uvw=0.6)
    it.part('Clip', K.box((0.014, 0.008, 0.005), 0.002, (CD_W / 2 - 0.004, 0.0, 0.0)), M_CLIPM, 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, 0))
    it.empty('card_tip', (-CD_W / 2, 0, 0), (0, rad(-90), 0))
    return it


# ======================================================================================================
# ---------- core_bunker ----------
CB_W, CB_D, CB_H = 0.140, 0.085, 0.170
CB_WR = 0.034               # радиус окошка
CB_WZ = 0.090               # центр окошка по Z


def cb_body_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # жёлто-чёрная полоса ГО внизу спереди, трафаретный номер
    stripe = fm(nt, 'MULTIPLY', K.band(nt, z, 0.012, 0.030, 0.001), maprange(nt, y, -0.030, -0.040, 0.0, 1.0))
    ph = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, z), 0.016))
    c = mixc(nt, stripe, c, mixc(nt, maprange(nt, ph, 0.48, 0.52, 0.0, 1.0), hx('#F0C020'), hx('#202226')))
    return K.spots(nt, p, c, '#24262A', 0.4, 9.0, 31.0)


M_CBODY = plastic('BunkerCase', '#3A3E44', 31.0, tile='steel_dull', sat=0.2, gloss=0.35, extra=cb_body_extra)
M_CBRING = R.steel('BunkerRing', '#C2C4C2', axis='Y', seed=32.0, width=0.05, hl=True)
M_CBGLOW = M('BunkerCoreGlow', dict(kind='own'), build=glow_build('#1A2630', '#3E9CC8', CB_WR, 'Y', (0.0, CB_WZ)),
             gloss=0.9)


def build_core_bunker(off):
    it = IT.Item('core_bunker', off)
    it.node('Body')
    it.node('ring', (0, -CB_D / 2 - 0.006, CB_WZ))
    it.node('Details')
    bm = K.box((CB_W, CB_D, CB_H), 0.014, (0, 0, CB_H / 2))
    it.part('Case', bm, M_CBODY, 'Body', uvw=1.4)
    # бронированные рёбра по бокам
    for sx in (-1, 1):
        for zz in (0.040, 0.130):
            it.part('Rib', K.box((0.010, CB_D * 0.8, 0.016), 0.004, (sx * (CB_W / 2 + 0.004), 0, zz)), M_CBODY, 'Body',
                    uvw=0.4)
    # окошко: стекло чуть утоплено, вокруг — запорное кольцо с четырьмя рукоятками
    it.part('Window', K.disc(CB_WR, -CB_D / 2 - 0.001, 16, up=False, dome=0.004, axis='Y', cx=CB_WZ, cy=0.0),
            M_CBGLOW, 'Body', uvw=2.4, wnormal=False)
    it.part('Ring', K.ring(CB_WR + 0.008, 0.0075, 18, 6, (0, -CB_D / 2 - 0.004, CB_WZ),
                           Matrix.Rotation(rad(90), 4, 'X'), flat=1.0), M_CBRING, 'ring', uvw=1.0)
    for k in range(4):
        a = rad(45 + 90 * k)
        cx_, cz_ = math.cos(a) * (CB_WR + 0.020), math.sin(a) * (CB_WR + 0.020)
        bm = K.box((0.020, 0.012, 0.012), 0.004, (0, 0, 0), Matrix.Rotation(-a, 4, 'Y'))
        IT.xf(bm, K.T(cx_, -CB_D / 2 - 0.006, CB_WZ + cz_))
        it.part('Lug', bm, M_CBRING, 'ring', uvw=0.3)
    # ручка сверху
    it.part('Handle', K.tube([(-0.040, 0, CB_H - 0.002), (-0.036, 0, CB_H + 0.026), (0.036, 0, CB_H + 0.026),
                              (0.040, 0, CB_H - 0.002)], 0.0075, seg=6, up=(0, 1, 0)), M_CBRING, 'Body', uvw=0.6)
    for sx in (-1, 1):
        for sz in (-1, 1):
            bm = geo.bm_cyl(0.0050, 0.004, 8, axis='Y')
            IT.xf(bm, K.T(sx * (CB_W / 2 - 0.016), -CB_D / 2 - 0.0015, CB_H / 2 + sz * (CB_H / 2 - 0.016)))
            it.part('Bolt', bm, M_CBRING, 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, CB_H + 0.026))
    it.empty('socket', (0, 0, 0))
    K.shift(it, (0, 0, -(CB_H + 0.026)))
    it.empties['grip_r'].location = (0, 0, 0)
    return it


# ======================================================================================================
# ---------- core_boss_1 ----------
# щит: контур (x, z) — плоский верх с заплечиками, стороны сходятся к острию внизу; грани — пирамидальный скос.
BS_T = 0.034                # полутолщина у середины


def boss_front_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # тонкие тёмные швы по граням и номер-полоска
    return K.spots(nt, p, c, '#9EA2A6', 0.35, 10.0, 41.0)


M_BSCER = plastic('BossCeramic', '#D9DBD8', 41.0, gloss=0.6, extra=boss_front_extra)
M_BSBACK = plastic('BossGraphite', '#2E3136', 42.0, tile='plastic_graphite', sat=0.3, gloss=0.3)


def _boss_glow(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    d = fm(nt, 'ABSOLUTE', x)
    c = mixc(nt, maprange(nt, d, 0.001, 0.007, 0.0, 1.0), hx('#5EB8E0'), hx('#1E3442'))     # выключенная щель
    c = mixc(nt, fm(nt, 'MULTIPLY', K.band(nt, z, 0.13, 0.15, 0.004), 0.6), c, hx('#DDF2FA'))  # блик
    em = mixc(nt, maprange(nt, d, 0.002, 0.008, 0.0, 1.0), (0.22, 0.40, 0.48, 1), (0.06, 0.12, 0.16, 1))
    nt.links.new(em, g.inputs['Emit'])
    g.inputs['EmitStrength'].default_value = 0.0
    return c


M_BSGLOW = M('BossCoreGlow', dict(kind='own'), build=_boss_glow, gloss=0.9)
M_PIN = R.steel('BossPin', '#C9A04A', seed=43.0, width=0.03)


def build_core_boss(off):
    it = IT.Item('core_boss_1', off)
    it.node('Body')
    it.node('Details')
    sh = [(-0.078, 0.190), (-0.050, 0.200), (0.050, 0.200), (0.078, 0.190), (0.080, 0.120), (0.066, 0.060),
          (0.036, 0.018), (0.0, 0.0), (-0.036, 0.018), (-0.066, 0.060), (-0.080, 0.120)]
    # лицо (−Y): светлый скошенный щит (slab по оси Y: точки (x, z)), основание — графитовая плита сзади
    front = K.slab(sh, 0.006, 0.020, lambda a, b: BS_T, axis='Y')
    # slab симметричен по Y: оставим переднюю половину — сдвиг назад и сплющивание задней
    for v in front.verts:
        if v.co.y > 0:
            v.co.y = 0.0
        v.co.y -= 0.004
    it.part('Shield', front, M_BSCER, 'Body', uvw=1.4)
    back = K.prism([(x * 0.94, 0.006 + z * 0.94) for x, z in sh], 0.012, axis='Y', off=0.010)
    it.part('Base', back, M_BSBACK, 'Body', uvw=0.8, smooth=False, wnormal=False)
    # щель-зрачок: вертикальная светящаяся полоса посередине лица
    slit = K.box((0.014, 0.008, 0.100), 0.004, (0, -BS_T - 0.003, 0.110))
    it.part('Slit', slit, M_BSGLOW, 'Body', uvw=1.6)
    for sx in (-1, 1):
        bm = geo.bm_cyl(0.0045, 0.004, 8, axis='Y')
        IT.xf(bm, K.T(sx * 0.052, -0.022, 0.175))
        it.part('Bolt', bm, M_BSBACK, 'Details', uvw=0.2)
    # контакты снизу у острия — разъём
    it.part('Plug', K.box((0.030, 0.020, 0.014), 0.003, (0, 0.006, 0.004)), M_BSBACK, 'Body', uvw=0.3)
    # круг 2: графитовая рамка по контуру щита, ободок щели и пара контактов разъёма — щит читается как деталь
    # машины, а не как плоская пластина
    loop = []
    n = len(sh)
    for i in range(n):
        a_, b_ = Vector(sh[i]), Vector(sh[(i + 1) % n])
        for k in range(4):
            q = a_.lerp(b_, k / 4)
            loop.append((q.x * 0.985, -0.006, 0.003 + q.y * 0.985))
    loop.append(loop[0])
    it.part('Frame', K.tube(loop, 0.0048, 0.0048, seg=16, up=(0, 1, 0), cap0=False, cap1=False), M_BSBACK, 'Body',
            uvw=0.8)
    it.part('SlitRim', K.box((0.024, 0.010, 0.112), 0.004, (0, -BS_T + 0.001, 0.110)), M_BSBACK, 'Body', uvw=0.5)
    for sx in (-1, 1):
        it.part('Pin', K.tube([(sx * 0.009, 0.006, 0.002), (sx * 0.009, 0.006, -0.010)], 0.0030, seg=16,
                              up=(1, 0, 0)), M_PIN, 'Details', uvw=0.2)
    it.empty('grip_r', (0, 0, 0.10))
    it.empty('socket', (0, 0.006, 0.0))
    K.shift(it, (0, 0, -0.10))
    it.empties['grip_r'].location = (0, 0, 0)
    K.icon_view(it)
    return it


# ======================================================================================================
# ---------- part_hermo ----------
HW_R = 0.120                # радиус штурвала
HW_Z = 0.150                # высота оси штурвала (стоит на ригелях)


def rack_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # зубья рейки — сверху тёмные/светлые полосы; ригели — жёлто-чёрная разметка на концах
    ends = maprange(nt, fm(nt, 'ABSOLUTE', x), 0.150, 0.155, 0.0, 1.0)
    ph = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, z), 0.020))
    yb = mixc(nt, maprange(nt, ph, 0.48, 0.52, 0.0, 1.0), hx('#F0C020'), hx('#202226'))
    return mixc(nt, ends, c, yb)


M_HWHEEL = R.steel('HermoWheel', '#B9BCBA', axis='Y', seed=51.0, rust_amt=0.5, width=0.08)
M_HRACK = R.dark_metal('HermoRack', '#3A3E42', axis='X', seed=52.0, extra=rack_extra)


def build_hermo(off):
    it = IT.Item('part_hermo', off)
    it.node('Body')
    it.node('wheel', (0, -0.040, HW_Z))
    it.node('Details')
    # штурвал: обод, 4 спицы, ступица (в плоскости XZ, ось — Y)
    it.part('Rim', K.ring(HW_R, 0.011, 24, 6, (0, -0.040, HW_Z), Matrix.Rotation(rad(90), 4, 'X')), M_HWHEEL,
            'wheel', uvw=1.0)
    for k in range(4):
        a = rad(45 + 90 * k)
        it.part('Spoke', K.tube([(math.cos(a) * 0.020, -0.040, HW_Z + math.sin(a) * 0.020),
                                 (math.cos(a) * (HW_R - 0.006), -0.040, HW_Z + math.sin(a) * (HW_R - 0.006))], 0.0075,
                                seg=6, up=(0, 1, 0)), M_HWHEEL, 'wheel', uvw=0.5)
    it.part('Hub', K.tube([(0, -0.054, HW_Z), (0, -0.010, HW_Z)], 0.024, seg=10, up=(0, 0, 1)), M_HWHEEL, 'wheel',
            uvw=0.6)
    # шестерня за ступицей и зубчатая рейка поперёк (по X), ригели — толстые стержни из концов рейки
    gear = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        rr = 0.040 if i % 2 == 0 else 0.032
        gear.append((math.cos(a) * rr, math.sin(a) * rr))
    bm = K.prism(gear, 0.010, axis='Y', off=0.0)
    IT.xf(bm, K.T(0, 0.0, HW_Z))
    it.part('Gear', bm, M_HRACK, 'wheel', uvw=0.5, smooth=False, wnormal=False)
    teeth = [(-0.150, 0.0)]
    x = -0.150
    while x < 0.150:
        teeth += [(x + 0.006, 0.010), (x + 0.012, 0.010), (x + 0.018, 0.0)]
        x += 0.018
    teeth += [(0.150, 0.0), (0.150, -0.030), (-0.150, -0.030)]
    bm = K.prism(teeth, 0.012, axis='Y', off=0.006)
    IT.xf(bm, K.T(0, 0, HW_Z - 0.044))
    it.part('Rack', bm, M_HRACK, 'Body', uvw=1.0, smooth=False, wnormal=False)
    for sx in (-1, 1):
        it.part('Bolt', K.tube([(sx * 0.140, 0.006, HW_Z - 0.060), (sx * 0.210, 0.006, HW_Z - 0.060)], 0.019, seg=10,
                               up=(0, 0, 1)), M_HRACK, 'Body', uvw=0.8)
    # стойка-кронштейн, на котором всё держится (лежит на земле)
    it.part('Bracket', K.box((0.200, 0.050, 0.020), 0.005, (0, 0.006, 0.010)), M_HRACK, 'Body', uvw=0.6)
    it.part('Post', K.box((0.040, 0.030, HW_Z - 0.020), 0.006, (0, 0.016, (HW_Z - 0.020) / 2 + 0.010)), M_HRACK,
            'Body', uvw=0.6)
    for sx in (-1, 1):
        bm = geo.bm_cyl(0.0055, 0.006, 6, axis='Z')
        IT.xf(bm, K.T(sx * 0.080, 0.006, 0.022))
        it.part('Nut', bm, M_HWHEEL, 'Details', uvw=0.2, smooth=False, wnormal=False)
    it.empty('grip_r', (0, -0.040, HW_Z + HW_R))
    K.shift(it, (0, 0.040, -(HW_Z + HW_R)))
    it.empties['grip_r'].location = (0, 0, 0)
    K.icon_view(it)
    return it


# ======================================================================================================
# ---------- parcel ----------
PW, PD, PH = 0.380, 0.280, 0.240
TAPE = '#1FA8A0'


def waybill_img():
    c = K.canvas(256, 192)
    c.rect(0, 0, 1, 1, '#F2F0EA')
    c.rect(0, 0.80, 1, 1, TAPE)
    for k in range(10):                                         # штрихкод
        w = 0.012 if k % 3 else 0.024
        c.rect(0.08 + k * 0.035, 0.12, 0.08 + k * 0.035 + w, 0.40, '#24262A')
    K.scribble(c, 0.08, 0.68, 0.92, 3, 0.09, '#3A3E44', w=0.03, seed=61)
    c.circle(0.80, 0.25, 0.10, TAPE)
    return c.image('waybill')


IMG_WB = waybill_img()


def parcel_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    # фирменная лента: полоса по X через верх и бока, полоса по Y через верх и торцы; узор — стрелки
    nz = sepxyz(nt, texco(nt, None).outputs['Normal'])[2]
    tape_y = K.band(nt, y, -0.030, 0.030, 0.0008)      # вдоль X
    tape_x = K.band(nt, x, -0.030, 0.030, 0.0008)      # вдоль Y
    top = maprange(nt, nz, 0.5, 0.7, 0.0, 1.0)
    side_x = maprange(nt, fm(nt, 'ABSOLUTE', sepxyz(nt, texco(nt, None).outputs['Normal'])[0]), 0.5, 0.7, 0.0, 1.0)
    side_y = maprange(nt, fm(nt, 'ABSOLUTE', sepxyz(nt, texco(nt, None).outputs['Normal'])[1]), 0.5, 0.7, 0.0, 1.0)
    t = fm(nt, 'MAXIMUM', fm(nt, 'MULTIPLY', tape_y, fm(nt, 'MAXIMUM', top, side_x)),
           fm(nt, 'MULTIPLY', tape_x, fm(nt, 'MAXIMUM', top, side_y)))
    tc = mixc(nt, maprange(nt, fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, y), 0.05)), 0.45, 0.5, 0.0, 1.0),
              hx(TAPE), hx('#3CC0B8'))
    c = mixc(nt, t, c, tc)
    # сбитые углы и рёбра — темнее
    return K.spots(nt, p, c, '#8E7350', 0.45, 8.0, 62.0)


def kraft(nt, p, n, c):
    # картон: короткие волокна крафт-бумаги, светлые затёртые кромки, тёмные полосы гофры на торцах
    x, y, z = sepxyz(nt, p)
    f1 = noise(nt, p, 220.0, 1.0, (2, 7, 1), stretch=(1.0, 0.2, 1.0))
    c = mixc(nt, maprange(nt, f1, 0.60, 0.70, 0.0, 0.30), c, hx('#8E7048'))
    c = mixc(nt, maprange(nt, f1, 0.38, 0.30, 0.0, 0.25), c, hx('#E2CCA2'))
    return R.scratches(18.0, 0.7, '#E6D3AE', 63.0)(nt, p, n, c)


M_PCARTON = M('ParcelCarton', gen('#CBAE80', 'metal_cast_grey', sat=0.0, width=0.40, keep=(0.07, 0.05), edge=0.6,
                                  edge_col='#E8D6B0', bump=0.2, contrast=0.35),
              build=worn('#CBAE80', '#A68B62', '#D8C098', edge_thr=0.5, nscale=8.0, seed=61.0, fade_amt=0.3,
                         extra=R.chain(kraft, parcel_extra)))
M_WB = K.image_mat('Waybill', IMG_WB, K.uv_planar((-0.150, 0, 0.040), (1, 0, 0), (0, 0, 1), 0.110, 0.082),
                   under='#F2F0EA')


def build_parcel(off):
    it = IT.Item('parcel', off)
    it.node('Body')
    it.node('Details')
    bm = geo.bm_roundbox((PW, PD, PH), 0.008, 2, cuts=(10, 8, 6))
    IT.xf(bm, K.T(0, 0, PH / 2))
    for v in bm.verts:                      # помятый угол спереди справа сверху, просевшая крышка, вздутые бока
        dc = (Vector((PW / 2, -PD / 2, PH)) - v.co).length
        if dc < 0.09:
            v.co += Vector((-0.6, 0.6, -0.8)) * 0.020 * (1 - dc / 0.09) ** 2
        if v.co.z > PH - 0.002:
            v.co.z -= 0.010 * math.cos(v.co.x / PW * math.pi) * math.cos(v.co.y / PD * math.pi)
        elif 0.01 < v.co.z < PH - 0.01:
            k = 0.006 * math.sin(v.co.z / PH * math.pi)
            if abs(v.co.x) > PW / 2 - 0.002:
                v.co.x += math.copysign(k, v.co.x) * math.cos(v.co.y / PD * math.pi)
            if abs(v.co.y) > PD / 2 - 0.002:
                v.co.y += math.copysign(k, v.co.y) * math.cos(v.co.x / PW * math.pi)
    it.part('Box', bm, M_PCARTON, 'Body', uvw=1.0)
    it.part('Waybill', K.plate(0.110, 0.082, 0.0015, (-0.095, -PD / 2 - 0.001, 0.081)), M_WB, 'Details', uvw=1.4)
    it.empty('grip_r', (0, 0, PH / 2))
    it.empty('loot', (0, 0, PH))
    K.shift(it, (0, 0, -PH / 2))
    it.empties['grip_r'].location = (0, 0, 0)
    return it


# ======================================================================================================
BUILDERS = {'card_1': build_card, 'core_bunker': build_core_bunker, 'core_boss_1': build_core_boss,
            'part_hermo': build_hermo, 'parcel': build_parcel}
ORDER = ['card_1', 'core_bunker', 'core_boss_1', 'part_hermo', 'parcel']
for k, nm in enumerate(ORDER):
    BUILDERS[nm]((0.8 * k, 0.0, 0.0))
K.finish(HERE, 'items_p1e', ORDER)

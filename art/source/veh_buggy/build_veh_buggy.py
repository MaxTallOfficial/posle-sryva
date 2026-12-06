# Багги — veh_buggy (Каталог 3.10, План моделей 4ж): самодельный песчаный багги из стальных труб.
# Образец — сэндрейл (sandrail) на агрегатах «Фольксваген Жук»: трубчатая пространственная рама с дугами
# безопасности над двумя ковшеобразными сиденьями, открытый оппозитный двигатель воздушного охлаждения сзади
# (кожух вентилятора, жестяные кожухи цилиндров, глушитель с трубой), передняя подвеска на поперечной балке
# с продольными рычагами, широкие задние колёса. Приметы самоделки (Каталог): четыре разномастных колеса со
# свалки (белый штампованный диск с дорожной шиной, литой диск со спицами, два широких диска с грязевыми
# шинами — «ёлочка» и тракторная), руль — жёлто-чёрный штурвал гермодвери (рецепт: гермомеханизмы), багажник-
# корзина из уголка над мотором (тап — 10 ячеек), канистра топлива и мешок в корзине, изолента на дуге,
# крылья над задними колёсами из обрезков профлиста.
# Масштаб ×1,45 к настоящему (2,9 × 1,7 × 1,4 м) → 4,2 × 2,4 × 1,95 м. Площадка 2 × 3 клетки (3 × 4,5 м).
# Перёд машины — к −Y (к камере), начало — центр основания на земле.
# Тона: светлая сталь рамы / тёмные колёса, мотор, сиденья / жёлтый штурвал (акцент). Износ «рабочее».
# Подвижное: steer_fl, steer_fr (поворот колёс, шарнир — ось шкворня по Z) → wheel_fl, wheel_fr (вращение по X);
#   wheel_rl, wheel_rr; steering (штурвал гермодвери Ø0,72 м: шарнир — центр штурвала на оси колонки, локальная Z
#   узла в Blender = ось колонки (наклон 35° назад), в glTF это локальная Y — крутить вокруг неё);
#   свет — материал BuggyLight.
# Приборная панель — кусок рамы гермолюка с жёлто-чёрной разметкой; сиденья — графитовая ткань.
# Пустышки: seat (водитель, слева), seat_2 (пассажир), trunk (корзина, тап), use (у корзины справа — со стороны
#   камеры), enter_l, enter_r (у боковых проёмов рамы, лицом к машине), light_l, light_r, exhaust (срез трубы,
#   дым — к +Y), fx_smoke (над мотором), fx_dust_l, fx_dust_r (пыль из-под задних колёс).
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/veh_buggy/build_veh_buggy.py                                     (→ veh_buggy.blend)
#   $T/brun.sh -f art/source/veh_buggy/veh_buggy.blend art/source/veh_buggy/export_veh_buggy.py  (→ art/export/veh_buggy.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/veh_buggy.glb cells=2x3 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/veh_buggy.glb kind=building
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, items_s2 as IT, geo, veh_kit as V
from lib.nodes import hx, fm, mixc, maprange, sepxyz

K.reset()
K.hq()                      # круглое 64, фаски 2 сегмента, рисунок фактур ярче
KP.install_hq()
rad = math.radians
B = K.Building('veh_buggy', cells=(2, 3))
K.PAL['frame'] = ('steel_dull', '#B4B8BA', 0.25, 0.7, dict(under='#8A8C8C', fade='#C4C7C8',
                                                           peel=dict(thr=0.70, scale=1.4, col='#7A4A2E')), {})
K.PAL['tin_k'] = ('plastic_graphite', '#2E3135', 0.3, 0.5, dict(under='#44474A', fade='#3A3D41'), {})
K.PAL['hazard'] = ('paint_khaki_chipped', '#F0B81C', 0.12, 0.4, dict(under='#5A5650', fade='#F6CA48'), {})
K.PAL['enamel_w'] = ('enamel_chipped', '#E6E2D6', 0.5, 0.5, dict(under='#9A9488', fade='#F0ECE2',
                                                                 peel=dict(thr=0.66, scale=2.0, col='#7A4A2E')), {})
K.PAL['olive_c'] = ('paint_khaki_chipped', '#56603C', 0.25, 0.5, dict(under='#3E4430', fade='#66704A'), {})
K.PAL['seat_fab'] = ('linen_weave', '#3E4248', 0.15, 0.3, dict(under='#2E3136', fade='#686C72'), dict(bump=0.4, contrast=1.3))


def hatch_stripes(nt, p, n, c):
    """жёлто-чёрная диагональная разметка рамы гермолюка (полосы по 8 см)"""
    x, y, z = sepxyz(nt, p)
    fr = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, z), 0.16))
    tri = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fr, 0.5))
    return mixc(nt, maprange(nt, tri, 0.235, 0.265, 0.0, 1.0), c, hx('#1E1F21'))


m = {'frame': K.mat('frame', contrast=1.2)}       # рисунок проката без тёмной ряби
m['corr'] = K.mat('corr', contrast=1.15)           # полосы профлиста на 35 % спокойнее (было 1,8)
m['seat'] = K.mat('seat_fab')
m['hatch'] = K.mat('hazard', name='B_hatch', extra=hatch_stripes)
m.update(K.mats('iron_c', 'steel', 'graphite', 'tin_k', 'rubber', 'hazard', 'black', 'rust',
           'canvas', 'olive_c', 'corr', 'plank', 'steel_l', 'enamel_w', 'glass'))
m['light'] = K.mat('glass_c', name='BuggyLight', emit=('#FFE6B0', 3.0))
B.node('Details')
R_MAIN, R_SEC = 0.036, 0.027

# ---------- рама из труб ----------
L_RAIL = [(-0.34, -1.98, 0.46), (-0.62, -0.85, 0.34), (-0.62, 0.62, 0.34), (-0.42, 1.92, 0.52)]
L_NOSE = [(-0.30, -2.02, 0.80), (-0.59, -0.82, 0.93)]
HOOP_F = [(-0.62, -0.86, 0.34), (-0.50, -0.55, 1.62), (0.50, -0.55, 1.62), (0.62, -0.86, 0.34)]
HOOP_M = [(-0.62, 0.62, 0.34), (-0.56, 0.56, 1.90), (0.56, 0.56, 1.90), (0.62, 0.62, 0.34)]
L_STAY = [(-0.50, 0.57, 1.86), (-0.44, 1.90, 0.95), (-0.42, 1.92, 0.52)]
frame = [V.pipe(HOOP_F, R_MAIN, 0.16), V.pipe(HOOP_M, R_MAIN, 0.18)]
for sx in (1, -1):
    f = (lambda pts: pts) if sx > 0 else V.mirror_x
    frame += [V.pipe(f(L_RAIL), R_MAIN, 0.0), V.pipe(f(L_NOSE), R_SEC, 0.0),
              V.pipe(f(L_STAY), R_SEC, 0.0),
              K.cyl(f([(-0.34, -1.98, 0.46)])[0], f([(-0.30, -2.02, 0.80)])[0], R_SEC, cap=False),      # стойка носа
              K.cyl(f([(-0.50, -0.55, 1.62)])[0], f([(-0.52, 0.55, 1.90)])[0], R_SEC, cap=False),       # крыша
              K.cyl(f([(-0.585, -0.79, 0.93)])[0], f([(-0.605, 0.60, 0.95)])[0], R_SEC, cap=False),     # плечевая
              K.cyl(f([(-0.62, -0.25, 0.34)])[0], f([(-0.61, 0.58, 0.93)])[0], R_SEC, cap=False)]      # косынка двери
frame += [K.cyl((-0.34, -1.98, 0.46), (0.34, -1.98, 0.46), R_SEC, cap=False), K.cyl((-0.30, -2.02, 0.80), (0.30, -2.02, 0.80), R_SEC, cap=False),
          K.cyl((-0.44, 1.90, 0.95), (0.44, 1.90, 0.95), R_SEC, cap=False), K.cyl((-0.42, 1.92, 0.52), (0.42, 1.92, 0.52), R_SEC, cap=False),
          K.cyl((-0.61, 0.60, 1.05), (0.61, 0.60, 1.05), R_SEC, cap=False), K.cyl((-0.52, 0.55, 1.90), (0.44, 1.90, 0.95), R_SEC, cap=False)]
B.add('frame', K.merge(*frame), m['frame'], uvw=0.8, smooth=True)
# изолента на дуге и на носу — заплатки самоделки
tape = [K.cyl((-0.603, 0.605, 1.10), (-0.597, 0.598, 1.24), R_MAIN + 0.006, cap=False),
        K.cyl((0.546, -0.66, 1.30), (0.53, -0.62, 1.42), R_MAIN + 0.006, cap=False)]
B.add('tape', K.merge(*tape), m['black'], 'Details', uvw=0.3, smooth=True)

# ---------- пол, нос, приборная панель ----------
B.add('floor', K.box((1.22, 1.50, 0.025), (0, -0.12, 0.33), r=0.006), m['steel'], uvw=1.0)
nose = bmesh.new()
geo.layers(nose)
vs = [nose.verts.new(p) for p in ((-0.30, -2.00, 0.83), (0.30, -2.00, 0.83), (0.56, -0.84, 0.96), (-0.56, -0.84, 0.96))]
nose.faces.new(vs)
bmesh.ops.solidify(nose, geom=nose.faces[:], thickness=0.02)
B.add('nose_plate', nose, m['corr'], uvw=1.0)
# приборная панель — кусок толстой рамы гермолюка с разметкой, уплотнитель сверху, болты
B.add('hatch_frame', K.box((1.12, 0.12, 0.26), (0, -0.80, 1.00), r=0.03, rot=(15, 0, 0)), m['hatch'], uvw=0.6)
B.add('hatch_seal', K.box((1.06, 0.05, 0.03), (0, -0.838, 1.140), r=0.01, rot=(15, 0, 0)), m['black'], 'Details', uvw=0.2)
bolts = []
c15, s15 = math.cos(rad(15)), math.sin(rad(15))
for bx in (-0.46, -0.08, 0.30):
    for dz in (-0.08, 0.06):                         # по задней (к водителю) грани рамы
        b_ = K.HQ['raw_lathe']([(0.0, 0.0), (0.016, 0.0), (0.016, 0.012), (0.0, 0.014)], 16, 'Y')
        geo.move(b_, Vector((bx, -0.80 + 0.06 * c15 - s15 * dz - 0.004, 1.0 + 0.06 * s15 + c15 * dz)))
        bolts.append(b_)
B.add('hatch_bolts', K.merge(*bolts), m['steel_l'], 'Details', uvw=0.1, smooth=True)
B.add('gauge', K.disc((0.22, -0.735, 1.03), 0.05, 0.03, 'Y'), m['steel_l'], 'Details', uvw=0.2)

# ---------- передняя подвеска: балка и продольные рычаги ----------
YF, YR = -1.35, 1.45
susp = [K.cyl((-0.56, -1.44, 0.40), (0.56, -1.44, 0.40), 0.045), K.cyl((-0.56, -1.44, 0.58), (0.56, -1.44, 0.58), 0.045)]
for sx, zc in ((-1, 0.42), (1, 0.44)):
    susp += [K.cyl((sx * 0.56, -1.44, 0.40), (sx * 0.80, YF, zc - 0.03), 0.028, cap=False),
             K.cyl((sx * 0.56, -1.44, 0.58), (sx * 0.80, YF, zc + 0.10), 0.028, cap=False),
             ]
for sx, zc in ((-1, 0.52), (1, 0.50)):                                                         # задние рычаги и полуоси
    susp += [K.cyl((sx * 0.46, 1.10, 0.42), (sx * 0.80, YR, zc), 0.032, cap=False),
             K.cyl((sx * 0.18, YR - 0.05, 0.50), (sx * 0.80, YR, zc), 0.036, cap=False),
             ]
B.add('suspension', K.merge(*susp), m['iron_c'], uvw=0.6, smooth=True)

# ---------- мотор «Жука» сзади ----------
B.add('crankcase', K.merge(K.box((0.40, 0.46, 0.30), (0, 1.62, 0.56), r=0.05),
                           K.box((0.44, 0.30, 0.24), (0, 1.25, 0.52), r=0.05)), m['iron_c'], uvw=0.6)    # картер и коробка
for sx in (-1, 1):
    B.add('cyl_tin', K.box((0.24, 0.44, 0.22), (sx * 0.31, 1.64, 0.60), r=0.04), m['tin_k'], uvw=0.6)
    B.add('valve_cover', K.box((0.06, 0.40, 0.14), (sx * 0.455, 1.64, 0.58), r=0.025), m['iron_c'], uvw=0.3)
# кожух вентилятора («собачья будка»): круглый торец, вытянут по Y
shroud = geo.bm_lathe([(0.0, 1.38), (0.19, 1.41), (0.19, 1.87), (0.0, 1.90)], axis='Y')
geo.move(shroud, Vector((0, 0, 0.88)))
B.add('fan_shroud', shroud, m['tin_k'], uvw=0.6, smooth=True)
alt = geo.bm_lathe([(0.0, 1.30), (0.075, 1.31), (0.075, 1.51), (0.0, 1.52)], axis='Y')
geo.move(alt, Vector((0, 0, 1.10)))
B.add('alternator', alt, m['steel_l'], uvw=0.3, smooth=True)
af = geo.bm_lathe([(0.17, 0.0), (0.17, 0.11), (0.13, 0.14), (0.0, 0.145)], axis='Z', cap0=False)
geo.move(af, Vector((0, 1.60, 1.04)))
B.add('air_filter', af, m['steel_l'], uvw=0.4, smooth=True)
B.add('fan_belt', K.box((0.03, 0.10, 0.30), (0, 1.94, 0.95), r=0.01), m['black'], 'Details', uvw=0.1)
# глушитель и труба-«стингер» назад-вверх
B.add('muffler', K.merge(K.cyl((-0.36, 2.00, 0.52), (0.36, 2.00, 0.52), 0.085),
                         V.pipe([(0.20, 2.03, 0.50), (0.26, 2.10, 0.56), (0.30, 2.16, 0.70)], 0.035, 0.06, 1)),
      m['rust'], uvw=0.5, smooth=True)

# ---------- сиденья-ковши и штурвал ----------
for sx in (-0.30, 0.32):
    B.add('seat_pan', K.box((0.46, 0.50, 0.12), (sx, 0.05, 0.46), r=0.05), m['seat'], uvw=0.6)
    B.add('seat_back', K.box((0.46, 0.12, 0.66), (sx, 0.40, 0.84), r=0.05, rot=(14, 0, 0)), m['seat'], uvw=0.6)
    B.add('seat_frame', K.merge(K.box((0.40, 0.06, 0.10), (sx, 0.02, 0.37)), K.box((0.40, 0.06, 0.10), (sx, 0.36, 0.40))),
          m['graphite'], uvw=0.2)
    # ковш: боковые валики спинки и подушки, ремни безопасности (четырёхточечные)
    B.add('seat_bolster', K.merge(*[K.box((0.07, 0.17, 0.58), (sx + dx, 0.37, 0.86), r=0.03, rot=(14, 0, 0)) for dx in (-0.215, 0.215)],
                                  *[K.box((0.07, 0.46, 0.08), (sx + dx, 0.06, 0.55), r=0.03) for dx in (-0.215, 0.215)]),
          m['seat'], uvw=0.4)
    B.add('harness', K.merge(*[K.box((0.05, 0.015, 0.62), (sx + dx, 0.315, 0.88), rot=(14, 0, 0)) for dx in (-0.10, 0.10)],
                             K.box((0.40, 0.015, 0.05), (sx, -0.20, 0.53)), K.box((0.08, 0.02, 0.08), (sx, -0.205, 0.53))),
          m['black'], 'Details', uvw=0.1)
TILT = 35.0                                          # наклон колонки назад от вертикали
axis = Vector((0.0, math.sin(rad(TILT)), math.cos(rad(TILT))))
SC1 = Vector((-0.25, -0.33, 1.12))
SC0 = SC1 - axis * 0.78
WC = SC1 + axis * 0.05                               # центр штурвала — шарнир узла steering
B.add('steer_column', K.cyl(tuple(SC0), tuple(SC1 + axis * 0.02), 0.03, cap=False), m['graphite'], uvw=0.2, smooth=True)
B.add('column_bracket', K.beam((-0.25, -0.745, 0.95), tuple(SC0 + axis * 0.40), 0.05, 0.03), m['iron_c'], uvw=0.1)
# штурвал гермодвери: толстый обод Ø0,72 м, 4 спицы, ступица с большой гайкой шпинделя; локальная Z узла = ось колонки
B.node('steering', tuple(WC), rot=(-TILT, 0, 0))
Rw = Matrix.Rotation(rad(-TILT), 4, 'X')
RW = 0.32
rim = K.HQ['raw_torus'](RW, 0.042, seg=64, rseg=12)
spokes = [K.cyl((0.075 * math.cos(a), 0.075 * math.sin(a), 0.0), ((RW - 0.02) * math.cos(a), (RW - 0.02) * math.sin(a), 0.0),
                0.026, cap=False) for a in [rad(45 + 90 * k) for k in range(4)]]
hub = geo.bm_lathe([(0.095, -0.045), (0.095, 0.03), (0.07, 0.05)], axis='Z', cap0=False)
nut = K.HQ['raw_lathe']([(0.0, 0.05), (0.062, 0.05), (0.062, 0.115), (0.0, 0.115)], 6, 'Z')      # шестигранная гайка
for bm_, mm, nm in ((K.merge(rim, *spokes, hub), m['hazard'], 'hatch_wheel'), (nut, m['steel_l'], 'spindle_nut')):
    bm_.transform(Rw)
    geo.move(bm_, WC)
    B.add(nm, bm_, mm, 'steering', uvw=0.4, smooth=(nm != 'spindle_nut'))

# ---------- корзина-багажник из уголка над мотором ----------
BX, BY0, BY1, BZ = 0.56, 0.78, 1.88, 1.16
bars = [K.box((2 * BX, 0.04, 0.04), (0, y, BZ)) for y in (BY0, BY1)] + \
       [K.box((0.04, BY1 - BY0, 0.04), (x, (BY0 + BY1) / 2, BZ)) for x in (-BX, BX)] + \
       [K.box((2 * BX, 0.03, 0.03), (0, y, BZ + 0.26)) for y in (BY0, BY1)] + \
       [K.box((0.03, BY1 - BY0, 0.03), (x, (BY0 + BY1) / 2, BZ + 0.26)) for x in (-BX, BX)] + \
       [K.box((0.03, 0.03, 0.26), (x, y, BZ + 0.13)) for x in (-BX, BX) for y in (BY0, (BY0 + BY1) / 2, BY1)] + \
       [K.box((0.025, 0.025, 0.26), (x, y, BZ + 0.13)) for x in (-BX / 2, 0, BX / 2) for y in (BY0, BY1)] + \
       [K.box((0.025, 0.025, 0.26), (x, y, BZ + 0.13)) for x in (-BX, BX) for y in (BY0 + 0.27, BY1 - 0.27)]
floor_bars = [K.box((0.022, BY1 - BY0, 0.022), (x, (BY0 + BY1) / 2, BZ - 0.01)) for x in (-0.36, -0.12, 0.12, 0.36)] + \
             [K.box((2 * BX, 0.022, 0.022), (0, y, BZ - 0.01)) for y in (1.05, 1.33, 1.61)]
B.add('basket', K.merge(*bars, *floor_bars), m['rust'], uvw=0.5)
B.add('basket_posts', K.merge(*[K.box((0.035, 0.035, 0.24), (x, y, BZ - 0.13)) for x in (-0.42, 0.42) for y in (0.82, 1.84)]),
      m['iron_c'], uvw=0.2)
# груз: канистра, мешок, ящик
B.add('jerrycan', K.merge(K.box((0.20, 0.40, 0.30), (-0.30, 1.10, BZ + 0.16), r=0.03),
                          K.box((0.05, 0.14, 0.05), (-0.30, 1.04, BZ + 0.33), r=0.012)), m['olive_c'], uvw=0.5)
B.add('jerry_cap', K.box((0.06, 0.05, 0.06), (-0.30, 0.91, BZ + 0.27), r=0.01), m['iron_c'], 'Details', uvw=0.1)
B.add('sack', K.box((0.42, 0.40, 0.26), (0.18, 1.55, BZ + 0.14), r=0.09, rot=(0, 0, 12)), m['canvas'], uvw=0.5, smooth=True)
B.add('sack_tie', K.box((0.44, 0.04, 0.27), (0.18, 1.55, BZ + 0.145), rot=(0, 0, 12)), m['black'], 'Details', uvw=0.1)
B.add('crate', K.box((0.36, 0.30, 0.22), (0.20, 1.04, BZ + 0.12), r=0.01), m['plank'], uvw=0.6)

# ---------- крылья над задними колёсами из профлиста: дуга из 32 сегментов ----------
for sx, R in ((-1, 0.52), (1, 0.50)):
    B.add('fender', V.arc_sheet((sx * 1.00, YR, R - 0.02), R + 0.07, 20.0, 160.0, 0.44, 0.018, 32), m['corr'], uvw=0.8,
          smooth=True)
    B.add('fender_strut', K.beam((sx * 0.62, YR - 0.10, 0.90), (sx * 0.95, YR - 0.15, 1.04), 0.05, 0.012), m['iron_c'],
          'Details', uvw=0.1)

# ---------- фары на носу ----------
for sx in (-1, 1):
    hb = geo.bm_lathe([(0.0, 0.10), (0.10, 0.06), (0.10, 0.0)], axis='Y', cap1=False)
    geo.move(hb, Vector((sx * 0.22, -2.10, 0.92)))
    B.add('lamp_body', hb, m['graphite'], uvw=0.3, smooth=True)
    B.add('lamp_glass', K.disc((sx * 0.22, -2.105, 0.92), 0.085, 0.012, 'Y'), m['light'], uvw=0.2)
    B.add('lamp_bracket', K.box((0.03, 0.10, 0.12), (sx * 0.22, -2.02, 0.84)), m['iron_c'], 'Details', uvw=0.1)

# ---------- колёса (разномастные) ----------
B.node('steer_fl', (-0.80, YF, 0.42))
B.node('steer_fr', (0.80, YF, 0.44))
B.add('knuckle_fl', K.cyl((-0.80, YF, 0.30), (-0.80, YF, 0.56), 0.04, cap=False), m['iron_c'], 'steer_fl', uvw=0.1, smooth=True)
B.add('knuckle_fr', K.cyl((0.80, YF, 0.32), (0.80, YF, 0.58), 0.04, cap=False), m['iron_c'], 'steer_fr', uvw=0.1, smooth=True)
WH = [('wheel_fl', (-0.98, YF, 0.42), 0.42, 0.26, 0.24, -1, 'steer_fl', 'steel', 'enamel_w', 0.0, 32, 0.0),
      ('wheel_fr', (0.98, YF, 0.44), 0.44, 0.30, 0.25, 1, 'steer_fr', 'spokes', 'steel_l', 0.014, 32, 0.35),
      ('wheel_rl', (-1.00, YR, 0.52), 0.52, 0.44, 0.27, -1, 'base', 'wide', 'black', 0.034, 16, 0.5),
      ('wheel_rr', (1.00, YR, 0.50), 0.50, 0.40, 0.27, 1, 'base', 'wide', 'rust', 0.042, 16, 0.95)]   # зацепы ровно: 64 / n — целое
for nd, c, R, w, rr, side, par, rim, rim_key, lug, nl, chev in WH:
    mt = V.tire_mat('rubber', 'BuggyTire_' + nd[-2:], c, R, w, nl, chev)
    mr = V.rim_mat(rim_key, 'BuggyRim_' + nd[-2:], c, rr, rim, 6 if rim != 'wide' else 16)
    V.wheel(B, nd, c, R, w, rr, side, mt, mr, m['iron_c'], parent=par, lug=lug, n_lug=nl, chevron=chev, rim=rim,
            nuts=4 if rim == 'steel' else 5)

# ---------- пустышки ----------
B.empty('seat', (-0.30, 0.10, 0.52))
B.empty('seat_2', (0.32, 0.10, 0.52))
B.empty('trunk', (0.0, 1.33, BZ + 0.30))
B.empty('use', (1.25, 0.65, 0.0), (0, 0, -90))           # у корзины, перед правым задним колесом
B.empty('enter_l', (-1.20, -0.10, 0.0), (0, 0, 90))       # у боковых проёмов рамы, лицом к машине; водитель слева
B.empty('enter_r', (1.20, -0.10, 0.0), (0, 0, -90))
B.empty('light_l', (-0.22, -2.11, 0.92))
B.empty('light_r', (0.22, -2.11, 0.92))
B.empty('exhaust', (0.30, 2.17, 0.72))
B.empty('fx_smoke', (0.0, 1.62, 1.25))
B.empty('fx_dust_l', (-1.00, YR + 0.35, 0.05))
B.empty('fx_dust_r', (1.00, YR + 0.35, 0.05))

V.tris_by_node(B)
B.save(os.path.join(HERE, 'veh_buggy.blend'))

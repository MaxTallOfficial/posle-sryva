# Камнерезка ур. 3 — stonecutter_3 (Каталог 2.3, таблица уровней): эпоха «крепко». Гидравлический камнекол:
# высокая стальная П-рама (плоскостью к камере) с гидроцилиндром сверху (3,85 м — примета издалека), шток с
# ножом-клином опускается на камень, внизу — нижний нож на станине; сквозь раму проходит роликовый стол подачи
# (слева — подача, справа — выход). Сзади справа — маслостанция (бак, мотор, насос), от неё к цилиндру —
# синие шланги гидравлики (акцент). Слева — куча камня (stone_in), справа спереди — поддон блоков
# (out_pallet, 3 ступени). Пол — бетонная плита на блоках.
# Рецепт виден: 60 досок (поддон, настил у маслостанции), 40 блоков (основание), 10 стали (рама, стол, цилиндр).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м), как у ур. 1–2. Фасад — юг (−Y).
# Круг правок 2026-12-06 (ревью P2, пакет 1): П-рама — прокат без раковин, блоки — шлакоблок, два синих шланга
# с провисом по правой стойке на хомутах и по плите к маслостанции, муфты на концах.
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлая сталь рамы / тёмный цилиндр, станина / синие шланги.
# Подвижное: ram (шток с ножом, ход вниз по Z на 0,45 м), rollers → roller_1…8 (ось Y); пустышки fx_dust (у ножа),
# fx_water (форсунка пылеподавления на раме).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/stonecutter_3/build_stonecutter_3.py        (→ stonecutter_3.blend)
#   python3 art/source/lib/blender_run.py art/source/stonecutter_3/export_stonecutter_3.py       (→ art/export/stonecutter_3.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/stonecutter_3.glb cells=3x2 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/stonecutter_3.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('stonecutter_3', cells=(3, 2))
m = K2.mats('steel_l', 'steel_d', 'graphite', 'blue', 'rubber', 'stone', 'block_l', 'old_h', 'plank', 'enamel',
           'concrete', 'lime', 'yellow')
rnd = random.Random(33)
# круг правок: шланги — ровная синяя резина с бликом, без сколов; мокрая пыль на плите — без «дыр» побелки
m['hose'] = K2.mat_x('hose_b', name='B_hose_b', dirt=0.2, edge_thr=0.97, extra=K2.sheen('#86ACDF', 0.4, 0.65, 0.95),
                     spec=dict(hi=2.5))
m['lime'] = K2.mat_x('slurry', name='B_slurry', dirt=0.0)
B.node('Details')

# ---------- основание: бетонная плита на блоках ----------
B.add('slab', K.box((2.9, 1.5, 0.12), (0.0, -0.05, 0.06), r=0.02), m['concrete'])
B.add('slab_blocks', K.merge(*[K.box((0.4, 0.2, 0.06), (x, -0.82, 0.03)) for x in (-1.2, -0.6, 0.0, 0.6, 1.2)]),
      m['block_l'])
B.add('slurry', K.merge(K.box((0.9, 0.5, 0.025), (0.05, -0.5, 0.13), r=0.012)), m['lime'], 'Details')

# ---------- П-рама ----------
FX = 0.56
FZ = 3.0
YC = -0.1
# П-рама — прокат (kit_p2.rolled: рисунок вдоль стойки и балки, потёртости по рёбрам, ржавчина у пяток)
K2.rolled(B, 'frame_cols', [K.box((0.22, 0.34, FZ - 0.12), (s * FX, YC, 0.12 + (FZ - 0.12) / 2), r=0.012) for s in (-1, 1)] +
          [K.box((0.46, 0.6, 0.06), (s * FX, YC, 0.15)) for s in (-1, 1)])
K2.rolled(B, 'frame_beam', [K.box((2 * FX + 0.34, 0.4, 0.4), (0.0, YC, FZ + 0.08), r=0.015)])
K2.rolled(B, 'frame_ribs', [K.beam((s * (FX - 0.1), YC + d * 0.16, FZ - 0.5), (s * (FX - 0.45), YC + d * 0.16, FZ - 0.12), 0.06, 0.04)
                            for s in (-1, 1) for d in (-1, 1)])
B.add('frame_bolts', K.merge(*[K2.rivets((s * FX - 0.08, YC - 0.21, z), (s * FX + 0.08, YC - 0.21, z), 2, 0.025, 'Y')
                               for s in (-1, 1) for z in (0.18, FZ + 0.08)]), m['steel_d'], 'Details')
# гидроцилиндр сверху: гильза над балкой и под ней
B.add('cylinder', K.merge(K.cyl((0, YC, FZ + 0.28), (0, YC, 3.82), 0.2, 24),
                          K.cyl((0, YC, 3.78), (0, YC, 3.88), 0.24, 24),
                          K.cyl((0, YC, FZ + 0.26), (0, YC, FZ + 0.34), 0.26, 24),
                          K.cyl((0, YC, FZ - 0.12), (0, YC, 2.3), 0.17, 24),
                          K.cyl((0, YC, 2.3), (0, YC, 2.36), 0.21, 24)), m['graphite'])
# шток и нож (ram — ход вниз)
B.node('ram', (0, YC, 2.3))
K2.rolled(B, 'ram_rod', [K.cyl((0, YC, 2.3), (0, YC, 1.52), 0.07, 12)], 'ram')
B.add('ram_head', K.merge(K.box((0.62, 0.34, 0.16), (0, YC, 1.46), r=0.015),
                          K.box((0.66, 0.08, 0.06), (0, YC - 0.2, 1.5))), m['steel_d'], 'ram')
B.add('ram_guides', K.merge(*[K.box((0.08, 0.2, 0.3), (s * 0.4, YC, 1.48)) for s in (-1, 1)]), m['steel_d'], 'ram')
blade = K.merge(*[K.box((0.08, 0.3, 0.16), (x, YC, 1.32), rot=(0, 0, 0)) for x in (-0.18, 0.0, 0.18)])
B.add('ram_knives', blade, K2.roll_mat('x'), 'ram')
# нижний нож и станина между стойками
B.add('bed', K.merge(K.box((2 * FX - 0.22, 0.5, 0.5), (0, YC, 0.4), r=0.02)), m['steel_d'])
B.add('bed_knives', K.merge(*[K.box((0.08, 0.3, 0.1), (x, YC, 0.7)) for x in (-0.18, 0.0, 0.18)]), K2.roll_mat('x'))
# камень на станине и уже отколотые блоки
B.add('stone_block', K.merge(K.box((0.55, 0.36, 0.3), (-0.02, YC, 0.9), r=0.03, rot=(0, 0, 3))), m['stone'])

# ---------- роликовый стол: подача слева, выход справа ----------
RZ = 0.72
tables = []
for xa, xb in ((-1.55, -FX - 0.12), (FX + 0.12, 1.45)):
    tables += [K.box((xb - xa, 0.06, 0.1), ((xa + xb) / 2, YC + s * 0.3, RZ - 0.07)) for s in (-1, 1)]
    tables += [K.box((0.06, 0.06, RZ - 0.12), (x, YC + s * 0.3, 0.12 + (RZ - 0.12) / 2)) for x in (xa + 0.05, xb - 0.05) for s in (-1, 1)]
B.add('roller_frames', K.merge(*tables), m['steel_d'])
B.node('rollers', (0, YC, RZ))
xs = [-1.45, -1.2, -0.95, -0.72, 0.72, 0.95, 1.18, 1.38]
for k, x in enumerate(xs):
    nd = 'roller_%d' % (k + 1)
    B.node(nd, (x, YC, RZ), parent='rollers')
    B.add(nd, K.cyl((x, YC - 0.28, RZ), (x, YC + 0.28, RZ), 0.05, 16), K2.roll_mat('y'), nd)
B.add('feed_stone', K.box((0.5, 0.34, 0.26), (-1.1, YC, RZ + 0.18), r=0.03, rot=(0, 0, -4)), m['stone'])
B.add('split_blocks', K.merge(K.box((0.3, 0.2, 0.2), (1.0, YC - 0.08, RZ + 0.15), r=0.01, rot=(0, 0, 5)),
                              K.box((0.3, 0.2, 0.2), (1.05, YC + 0.14, RZ + 0.15), r=0.01, rot=(0, 0, -3))), m['block_l'])

# ---------- маслостанция сзади справа, синие шланги ----------
UX, UY = 1.25, 0.82
B.add('unit_deck', K.merge(*[K.box((1.2, 0.18, 0.04), (UX, UY - 0.27 + i * 0.19, 0.02)) for i in range(4)]), m['plank'])
B.add('unit_tank', K.box((1.0, 0.55, 0.55), (UX, UY, 0.33), r=0.03), m['graphite'])
B.add('unit_motor', K.merge(K.cyl((UX - 0.3, UY, 0.82), (UX + 0.15, UY, 0.82), 0.17, 24),
                            K.box((0.3, 0.3, 0.1), (UX - 0.08, UY, 0.65))), m['enamel'])
B.add('unit_pump', K.merge(K.cyl((UX + 0.15, UY, 0.82), (UX + 0.32, UY, 0.82), 0.1, 12),
                           K.cyl((UX + 0.36, UY - 0.12, 0.62), (UX + 0.36, UY - 0.12, 0.95), 0.05, 8)), m['steel_d'])
B.add('unit_gauge', K.merge(K.disc((UX + 0.36, UY - 0.2, 0.98), 0.07, 0.03, 'Y', 12)), m['yellow'], 'Details')
B.add('unit_lever', K.merge(K.cyl((UX - 0.3, UY - 0.28, 0.5), (UX - 0.36, UY - 0.38, 0.85), 0.018, 6),
                            K2.sphere((UX - 0.36, UY - 0.38, 0.87), 0.04, 1)), m['steel_d'], 'Details')
# два шланга Ø 4,4 см с провисом: от верхнего и нижнего штуцеров цилиндра петлёй к правой стойке, вниз по её
# наружной грани на трёх хомутах, за роликовым столом на плиту и по плите к баку; на концах — обжимные муфты
HR = 0.022
XO = FX + 0.11 + HR + 0.004
ya, yb = YC - 0.075, YC + 0.075
hose_a = K2.spline([(0.25, yb, 3.62), (0.45, yb, 3.56), (0.70, yb, 3.42), (0.80, yb, 3.2), (0.77, yb, 2.8), (XO, yb, 2.4),
                    (XO, yb, 2.15), (XO, yb, 1.55), (XO, yb, 1.0), (0.70, 0.13, 0.84), (0.715, 0.28, 0.66), (0.73, 0.31, 0.25),
                    (0.80, 0.36, 0.145), (0.95, 0.44, 0.15), (1.04, 0.47, 0.24), (1.04, 0.505, 0.33)],
                   [2, 2, 2, 2, 2, 1, 1, 1, 2, 2, 1, 2, 2, 1, 1])
hose_b = K2.spline([(0.148, YC - 0.148, 2.47), (0.28, YC - 0.225, 2.4), (0.5, YC - 0.24, 2.34), (0.66, YC - 0.215, 2.27),
                    (XO, ya, 2.15), (XO, ya, 1.55), (XO, ya, 1.0), (0.74, -0.02, 0.86), (0.77, 0.265, 0.7), (0.79, 0.3, 0.26),
                    (0.86, 0.34, 0.145), (1.02, 0.42, 0.15), (1.14, 0.47, 0.24), (1.14, 0.505, 0.33)],
                   [2, 2, 2, 1, 1, 1, 2, 2, 1, 2, 2, 1, 1])
B.add('hoses', K.merge(K.HQ['raw_tube'](hose_a, HR, 32, cap=False), K.HQ['raw_tube'](hose_b, HR, 32, cap=False)), m['hose'])
# обжимные муфты на концах шлангов (гильза и шестигранная гайка) — по направлению конца
fit = []
for hp in (hose_a, hose_b):
    for a_, b_ in ((hp[1], hp[0]), (hp[-2], hp[-1])):
        a_, b_ = Vector(a_), Vector(b_)
        d = (b_ - a_).normalized()
        fit.append(K.HQ['raw_tube']([tuple(b_ - d * 0.06), tuple(b_)], HR + 0.006, 32))          # гильза на шланге
        fit.append(K.HQ['raw_tube']([tuple(b_), tuple(b_ + d * 0.04)], HR + 0.011, 6))            # гайка до штуцера
B.add('hose_fittings', K.merge(*fit), m['steel_d'], 'Details')
# хомуты на наружной грани правой стойки: полоса поверх обоих шлангов и лапки к стойке
cl = []
for z in (2.15, 1.55, 1.0):
    cl += [K.box((0.012, 0.25, 0.035), (XO + HR + 0.006, YC, z)),
           *[K.box((XO + HR - FX - 0.11 + 0.012, 0.022, 0.035), ((FX + 0.11 + XO + HR + 0.012) / 2, YC + d * 0.125, z)) for d in (-1, 1)]]
B.add('hose_clamps', K.merge(*cl), m['steel_d'], 'Details')
B.add('cable', K.tube([(UX - 0.4, UY, 0.82), (UX - 0.6, UY + 0.2, 0.4), (UX - 0.7, UY + 0.25, 0.02)], 0.016, 5),
      m['rubber'], 'Details')
# форсунка пылеподавления на левой стойке
B.add('nozzle', K.merge(K.cyl((-FX + 0.11, YC - 0.15, 1.7), (-0.3, YC - 0.2, 1.6), 0.02, 6)), m['hose'], 'Details')

# ---------- куча камня слева (stone_in) ----------
SX0 = -1.72
st = []
for k in range(9):
    r = rnd.uniform(0.13, 0.2)
    b_ = geo.bm_ico(r, 1, squash=0.75)
    ang = rnd.uniform(0, 6.28)
    rr = rnd.uniform(0.0, 0.32)
    geo.move(b_, Vector((SX0 + rr * math.cos(ang), 0.75 + rr * math.sin(ang) * 0.9, r * 0.6 + (0.18 if rr < 0.15 else 0))))
    st.append(b_)
B.add('stone_pile', K.merge(*st), m['stone'])

# ---------- поддон блоков справа спереди (out_pallet, 3 ступени) ----------
QX, QY = 1.72, -0.9
pal = [K.box((0.66, 0.1, 0.03), (QX, QY - 0.3 + i * 0.15, 0.125)) for i in range(5)]
pal += [K.box((0.1, 0.72, 0.09), (QX + dx, QY, 0.065)) for dx in (-0.27, 0.0, 0.27)]
B.add('pallet', K.merge(*pal), m['old_h'])
B.node('out_pallet', (QX, QY, 0.14))
K.HQ['bevel_seg'] = 1              # блоки на поддоне: фаска в 1 сегмент (их 18, бюджет)
for s in range(3):
    nd = 'out_pallet_%d' % (s + 1)
    z = 0.14 + s * 0.2
    B.node(nd, (QX, QY, z), parent='out_pallet')
    bl = [K.box((0.3, 0.19, 0.19), (QX + dx, QY + dy, z + 0.095), r=0.01, rot=(0, 0, rnd.uniform(-2, 2)))
          for dx in (-0.16, 0.16) for dy in (-0.2, 0.0, 0.2)]
    B.add(nd, K.merge(*bl), m['block_l'], nd)
K.HQ['bevel_seg'] = 2

# ---------- пустышки ----------
B.empty('use', (-1.0, -1.25, 0), K.FACE_N)
B.empty('bubble', (-0.9, 0.2, 3.4))
B.empty('ready', (1.0, -1.1, 2.1))
B.empty('stone_in', (SX0, 0.75, 0.5))
B.empty('fx_dust', (0.0, YC - 0.22, 1.0))
B.empty('fx_water', (-0.3, YC - 0.2, 1.6))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'stonecutter_3.blend'))

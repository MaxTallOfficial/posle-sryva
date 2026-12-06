# Патронный пресс ур. 4 — ammo_press_4 (Каталог 2.3, таблица уровней): эпоха «ладно», военная техника.
# Военный автомат снаряжения: бронированный шкаф из тёмного титанового сплава с круглыми вырезами облегчения по
# бокам и трафаретной табличкой оборонного подрядчика; сверху — широкая круглая чаша вибробункера со спиральной
# дорожкой внутри (bowl, примета издалека), от её края по жёлобу (chute) патроны текут вниз к лотку выдачи;
# на фасаде — пульт с холодной белой индикацией; сзади — мачта датчика с холодным огнём (3,2 м).
# Справа спереди — стол с коробками вольфрамовых патронов (out_boxes, 3 ступени).
# Рецепт: 20 титанового сплава (шкаф, чаша), 10 легированной стали (рама, стол).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м), как у ур. 1–3. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: тёмный титан с сине-фиолетовым отливом / графит / холодная белая индикация (материал AP4Ind).
# Подвижное: bowl (чаша дрожит), chute (жёлоб; патроны по нему — сдвиг текстуры), out_boxes → out_boxes_1…3.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/ammo_press_4/build_ammo_press_4.py        (→ ammo_press_4.blend)
#   python3 art/source/lib/blender_run.py art/source/ammo_press_4/export_ammo_press_4.py       (→ art/export/ammo_press_4.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/ammo_press_4.glb cells=3x2 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/ammo_press_4.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('ammo_press_4', cells=(3, 2))
m = K2.mats('ti', 'alloy', 'graphite', 'steel_d', 'steel_l', 'rubber', 'olive', 'white_p', 'brass', 'concrete', 'hz_y',
           'hz_k')
m['ind'] = K2.mat('white_p', name='AP4Ind', emit=('#DDF2FF', 3.0))
rnd = random.Random(64)
B.node('Details')

# ---------- основание ----------
B.add('slab', K.box((3.4, 2.0, 0.1), (0.0, 0.0, 0.05), r=0.02), m['concrete'])
B.add('slab_edge', K.merge(*K2.hazard_band((-1.7, -1.0, 0.1), (1.7, -1.0, 0.1), 0.08, 0.012, 16, up=(0, 0, 1))[:1]), m['hz_y'], 'Details')

# ---------- бронешкаф ----------
CX, CY = -0.35, 0.25
W, D, H = 1.6, 1.1, 1.85
B.add('cabinet', K.merge(K.box((W, D, H), (CX, CY, 0.1 + H / 2), r=0.04),
                         K.box((W + 0.08, D + 0.08, 0.1), (CX, CY, 0.15), r=0.02),
                         K.box((W + 0.06, D + 0.06, 0.08), (CX, CY, 0.1 + H - 0.02), r=0.02)), m['ti'])
# вырезы облегчения: тёмные круглые гнёзда по бокам и на фасаде
holes = []
for i in range(3):
    for j in range(2):
        holes.append(K.disc((CX + W / 2 + 0.005, CY - 0.3 + i * 0.3, 0.55 + j * 0.55), 0.1, 0.03, 'X', 14))
        holes.append(K.disc((CX - W / 2 - 0.005, CY - 0.3 + i * 0.3, 0.55 + j * 0.55), 0.1, 0.03, 'X', 14))
for i in range(4):
    holes.append(K.disc((CX - 0.6 + i * 0.4, CY - D / 2 - 0.005, 0.4), 0.09, 0.03, 'Y', 14))
B.add('cutouts', K.merge(*holes), m['graphite'])
B.add('panel_seams', K.merge(K.box((0.025, 0.02, H - 0.3), (CX - 0.2, CY - D / 2 - 0.01, 0.1 + H / 2)),
                             K.box((W - 0.2, 0.02, 0.025), (CX, CY - D / 2 - 0.01, 0.75))), m['alloy'], 'Details')
# трафарет подрядчика (табличка) и пульт с индикацией
B.add('stencil_plate', K.box((0.6, 0.02, 0.3), (CX - 0.5, CY - D / 2 - 0.012, 1.35), r=0.01), m['olive'])
B.add('stencil_marks', K.merge(K.box((0.44, 0.012, 0.05), (CX - 0.5, CY - D / 2 - 0.024, 1.42)),
                               K.box((0.3, 0.012, 0.04), (CX - 0.57, CY - D / 2 - 0.024, 1.3)),
                               K.box((0.08, 0.012, 0.08), (CX - 0.28, CY - D / 2 - 0.024, 1.3))), m['white_p'], 'Details')
B.add('console', K.merge(K.box((0.6, 0.3, 0.36), (CX + 0.35, CY - D / 2 - 0.12, 1.15), r=0.03, rot=(20, 0, 0))), m['graphite'])
B.add('console_lights', K.merge(K.box((0.44, 0.02, 0.12), (CX + 0.35, CY - D / 2 - 0.3, 1.2), rot=(20, 0, 0)),
                                *[K.disc((CX + 0.2 + k * 0.1, CY - D / 2 - 0.25, 1.05), 0.025, 0.02, 'Y', 8) for k in range(4)]),
      m['ind'], 'Details')
B.add('handles', K.merge(*[K.box((0.04, 0.05, 0.3), (CX + s * 0.7, CY - D / 2 - 0.03, 1.0)) for s in (-1, 1)]), m['steel_l'], 'Details')

# ---------- вибробункер сверху (bowl) ----------
BZ = 0.1 + H
BX, BY = CX, CY + 0.05
B.add('bowl_stand', K.merge(K.cyl((BX, BY, BZ), (BX, BY, BZ + 0.3), 0.3, 16), K.disc((BX, BY, BZ + 0.32), 0.45, 0.05, 'Z', 20)),
      m['graphite'])
B.node('bowl', (BX, BY, BZ + 0.35))
bowl = geo.bm_lathe([(0.0, BZ + 0.35), (0.6, BZ + 0.35), (0.82, BZ + 0.48), (0.84, BZ + 0.82), (0.79, BZ + 0.82),
                     (0.77, BZ + 0.52), (0.55, BZ + 0.43), (0.0, BZ + 0.45)], seg=28)
geo.move(bowl, Vector((BX, BY, 0)))
B.add('bowl', bowl, m['ti'], 'bowl')
B.add('bowl_cone', K2.lathe_at([(0.0, 0.0), (0.3, 0.0), (0.0, 0.22)], (BX, BY, BZ + 0.45), 16), m['alloy'], 'bowl')
spiral = IT.bm_helix(BZ + 0.48, BZ + 0.8, 0.72, 0.11, 0.035, seg=4, ppt=24, cx=BX, cy=BY)
B.add('bowl_track', spiral, m['steel_l'], 'bowl')
B.add('bowl_load', K.merge(*[K.HQ['raw_tube']([(BX + r * math.cos(a), BY + r * math.sin(a), BZ + 0.46), (BX + r * math.cos(a), BY + r * math.sin(a), BZ + 0.53)], 0.03, 16)
                             for r in (0.38, 0.5, 0.62) for a in [k * 0.5 + r for k in range(12)]]), m['brass'], 'Details')
# жёлоб: от края чаши по фасаду вниз к лотку
B.node('chute', (BX + 0.8, BY - 0.2, BZ + 0.75))
chute_pts = [(BX + 0.8, BY - 0.2, BZ + 0.75), (BX + 1.0, BY - 0.35, BZ + 0.45), (BX + 1.08, CY - D / 2 - 0.05, 1.3),
             (BX + 1.1, CY - D / 2 - 0.25, 1.05)]
segs = []
for a, b in zip(chute_pts[:-1], chute_pts[1:]):
    segs.append(K.beam(a, b, 0.16, 0.03))
    segs.append(K.beam((a[0], a[1], a[2] + 0.04), (b[0], b[1], b[2] + 0.04), 0.18, 0.02, up=(1, 0, 0)))
B.add('chute', K.merge(*segs), m['steel_l'], 'chute')
B.add('chute_rounds', K.merge(*[K.cyl((p[0], p[1], p[2] + 0.02), (p[0], p[1], p[2] + 0.08), 0.03, 6) for p in
                                [Vector(chute_pts[1]).lerp(Vector(chute_pts[2]), t) for t in (0.2, 0.45, 0.7)]]), m['brass'], 'Details')
B.add('chute_support', K.merge(K.box((0.05, 0.05, 1.0), (BX + 1.1, CY - D / 2 - 0.25, 0.55))), m['alloy'])
B.add('out_tray', K.box((0.36, 0.3, 0.06), (BX + 1.1, CY - D / 2 - 0.35, 1.0)), m['alloy'])

# ---------- мачта датчика с холодным огнём ----------
MX, MY = CX - 0.7, CY + 0.45
B.add('mast', K.merge(K.cyl((MX, MY, BZ), (MX, MY, 3.05), 0.035, 8), K.box((0.18, 0.12, 0.1), (MX, MY, 2.6), r=0.02)), m['alloy'])
B.add('mast_light', K.cyl((MX, MY, 3.05), (MX, MY, 3.18), 0.06, 10), m['ind'])
B.add('cables', K.merge(K.tube([(CX + W / 2, CY + 0.3, 0.4), (CX + W / 2 + 0.3, CY + 0.4, 0.2), (CX + W / 2 + 0.4, CY + 0.5, 0.11)], 0.03, 6),
                        K.tube([(MX, MY, 2.5), (MX - 0.1, MY + 0.08, 2.2), (CX - W / 2 + 0.05, CY + 0.45, BZ + 0.02)], 0.015, 5)),
      m['rubber'], 'Details')

# ---------- стол готового (out_boxes) ----------
OX, OY, OZ = 1.25, -0.6, 0.85
B.add('out_table', K.merge(K.box((0.8, 0.55, 0.05), (OX, OY, OZ - 0.025)),
                           *[K.box((0.05, 0.05, OZ - 0.1), (OX + dx, OY + dy, 0.1 + (OZ - 0.1) / 2)) for dx in (-0.35, 0.35) for dy in (-0.22, 0.22)]),
      m['alloy'])
B.node('out_boxes', (OX, OY, OZ))
for s in range(3):
    nd = 'out_boxes_%d' % (s + 1)
    z = OZ + s * 0.12
    B.node(nd, (OX, OY, z), parent='out_boxes')
    bx = [K.box((0.2, 0.14, 0.11), (OX + dx, OY + dy, z + 0.055), r=0.008, rot=(0, 0, rnd.uniform(-6, 6)))
          for dx, dy in ((-0.11, -0.08), (0.11, -0.08), (0.0, 0.1))]
    B.add(nd, K.merge(*bx), m['olive'], nd)

# ---------- пустышки ----------
B.empty('use', (0.85, -1.25, 0), K.FACE_N)
B.empty('bubble', (-1.2, -0.1, 3.0))
B.empty('ready', (1.25, -0.6, 1.65))
B.empty('fx_bowl', (BX, BY, BZ + 0.9))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'ammo_press_4.blend'))

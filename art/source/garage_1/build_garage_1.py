# Гараж ур. 1 — garage_1 (Каталог 2.5): бокс гаражного кооператива для багги. Стены из светлых блоков (кладка
# геометрией на фасаде и восточной стене — их видит игровая камера; запад и зад — оштукатуренные плиты), плоская
# крыша из рубероида с уклоном назад и козырьком, стальные распашные синие ворота (акцент) с ребрами жёсткости и
# калиткой, лампа над воротами, бетонная площадка перед боксом, табличка с номером бокса. Внутри — бетонный пол
# и смотровая яма (тёмная вставка в полу: ям ниже нуля не делаем), видна при открытых воротах.
# Рецепт: 60 блоков (стены), 30 стали (ворота, перемычка, козырёк), 10 меди (проводка лампы).
# Площадка (Предложение Каталога) 8 × 10 м → 5 × 7 клеток (7,5 × 10,5 м) — та же у garage_2. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлые блоки / тёмная крыша, яма / синие ворота. Высота 3,5 м.
# Подвижное: gate_l, gate_r (створки на петлях, ось Z у краёв проёма), lamp (GarageLamp, горит при сборке);
# пустышки veh_slot (центр машины на полу бокса, перёд — к воротам), use, bubble, ready.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/garage_1/build_garage_1.py        (→ garage_1.blend)
#   python3 art/source/lib/blender_run.py art/source/garage_1/export_garage_1.py       (→ art/export/garage_1.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/garage_1.glb cells=5x7 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/garage_1.glb kind=building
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
B = K.Building('garage_1', cells=(5, 7))
m = K2.mats('block_l', 'lime', 'black', 'blue', 'steel_d', 'steel_l', 'concrete', 'soot', 'rubber', 'enamel', 'hz_y',
            'graphite', 'rust')
m['lamp'] = K.mat('enamel', name='GarageLamp', emit=('#FFD9A0', 3.0))
B.node('Details')

X0, X1 = -2.7, 2.7
YF, YB = -2.3, 5.05
WH = 3.0
T = 0.25
GX0, GX1 = -1.8, 1.8
GZ = 2.5
# ---------- площадка и пол ----------
B.add('apron', K.box((X1 - X0 + 0.6, 2.7, 0.1), (0, -3.75, 0.05), r=0.03), m['concrete'])
B.add('apron_joints', K.merge(*[K.box((0.03, 2.6, 0.012), (x, -3.75, 0.105)) for x in (-1.0, 1.0)]), m['soot'], 'Details')
B.add('floor', K.box((X1 - X0 - 2 * T, YB - YF - 2 * T, 0.1), (0, (YF + YB) / 2, 0.05)), m['concrete'])
B.add('pit', K.box((0.9, 4.2, 0.012), (0, 1.6, 0.106)), m['soot'])
B.add('pit_rim', K.merge(*[K.box((0.06, 4.3, 0.02), (s * 0.48, 1.6, 0.11)) for s in (-1, 1)]), m['hz_y'], 'Details')

# ---------- стены ----------
# фасад: простенки и перемычка из блоков
wall = [KP.block_wall(X0, GX0 - 0.05, YF + T / 2, 0.0, 15, bl=0.4, bh=0.2, t=T, seed=1, r=0.0),
        KP.block_wall(GX1 + 0.05, X1, YF + T / 2, 0.0, 15, bl=0.4, bh=0.2, t=T, seed=2, r=0.0),
        KP.block_wall(GX0 - 0.05, GX1 + 0.05, YF + T / 2, GZ + 0.1, 2, bl=0.4, bh=0.2, t=T, seed=3, r=0.0),
        KP.block_wall(YF + T, YB - T, X1 - T / 2, 0.0, 15, bl=0.6, bh=0.2, t=T, seed=4, along='Y', r=0.0)]
B.add('block_walls', K.merge(*wall), m['block_l'])
B.add('plaster_walls', K.merge(K.box((T, YB - YF - T, WH), (X0 + T / 2, (YF + YB) / 2 + T / 2, WH / 2)),
                               K.box((X1 - X0 - T, T, WH), (-T / 2, YB - T / 2, WH / 2))), m['lime'])
B.add('lintel', K.box((GX1 - GX0 + 0.3, 0.12, 0.14), (0, YF - 0.02, GZ + 0.04)), m['steel_d'])
B.add('gate_jambs', K.merge(*[K.box((0.1, 0.14, GZ), (x, YF - 0.02, GZ / 2)) for x in (GX0 - 0.03, GX1 + 0.03)]), m['steel_d'])
# ---------- крыша из рубероида с козырьком ----------
RZF, RZB = 3.35, 3.1
B.add('roof', K2.roof_slope(X0 - 0.15, X1 + 0.15, YF - 0.35, YB + 0.15, RZF, RZB, 0.12), K.mat('rubber'))
B.add('roof_felt', K2.felt_roof(X0 - 0.12, X1 + 0.12, YF - 0.33, YB + 0.13, RZF + 0.06, RZB + 0.06, n=7, t=0.02),
      K.mat('rubber'))                                       # рубероид полосами внахлёст
B.add('roof_edge', K.merge(K.box((X1 - X0 + 0.34, 0.06, 0.2), (0, YF - 0.37, RZF - 0.06)),
                           K.box((0.06, YB - YF + 0.5, 0.2), (X1 + 0.17, (YF + YB) / 2 - 0.1, (RZF + RZB) / 2 - 0.06)),
                           K.box((0.06, YB - YF + 0.5, 0.2), (X0 - 0.17, (YF + YB) / 2 - 0.1, (RZF + RZB) / 2 - 0.06))), m['steel_d'])
B.add('roof_patch', K.merge(K.box((1.2, 0.9, 0.02), (-1.0, 1.0, (RZF + RZB) / 2 + 0.08), rot=(-2, 0, 8))), m['graphite'], 'Details')
B.add('roof_fill', K.merge(K.box((X1 - X0, T, RZF - WH), (0, YF + T / 2, WH + (RZF - WH) / 2)),
                           K.box((T, YB - YF, RZB - WH + 0.1), (X1 - T / 2, (YF + YB) / 2, WH + (RZB - WH + 0.1) / 2))), m['lime'])

# ---------- синие ворота (gate_l, gate_r) ----------
LW = (GX1 - GX0) / 2
GY = YF - 0.08


def leaf(nd, x0, x1, hinge_x, wicket=False):
    B.node(nd, (hinge_x, GY, 0.05))
    cx = (x0 + x1) / 2
    B.add(nd + '_sheet', K.box((x1 - x0 - 0.02, 0.05, GZ - 0.1), (cx, GY, 0.05 + (GZ - 0.1) / 2)), m['blue'], nd)
    st = [K.box((x1 - x0 - 0.06, 0.06, 0.08), (cx, GY - 0.05, z)) for z in (0.3, 1.25, GZ - 0.25)]
    st += [K.beam((x0 + 0.06, GY - 0.05, 0.35), (x1 - 0.06, GY - 0.05, 1.2), 0.06, 0.04, up=(0, 1, 0)),
           K.beam((x0 + 0.06, GY - 0.05, 1.3), (x1 - 0.06, GY - 0.05, GZ - 0.3), 0.06, 0.04, up=(0, 1, 0))]
    st += [K.box((0.08, 0.06, GZ - 0.1), (x, GY - 0.05, 0.05 + (GZ - 0.1) / 2)) for x in (x0 + 0.04, x1 - 0.04)]
    B.add(nd + '_frame', K.merge(*st), m['blue'], nd)
    B.add(nd + '_hinges', K.merge(*[K.cyl((hinge_x, GY - 0.02, z - 0.1), (hinge_x, GY - 0.02, z + 0.1), 0.04, 8) for z in (0.5, GZ - 0.5)]),
          m['steel_d'], nd)
    if wicket:
        B.add(nd + '_wicket', K.merge(K.box((0.9, 0.02, 1.9), (cx - 0.1, GY - 0.03, 1.05))), m['blue'], nd)


leaf('gate_l', GX0, 0.0, GX0)
leaf('gate_r', 0.0, GX1, GX1)
B.add('hasp', K.merge(K.box((0.3, 0.06, 0.12), (0.0, GY - 0.1, 1.15)), K.box((0.08, 0.08, 0.14), (0.0, GY - 0.15, 1.08))), m['steel_d'], 'Details')
B.add('gate_rust', K.merge(K.box((0.5, 0.012, 0.25), (-1.1, GY - 0.03, 0.2)), K.box((0.35, 0.012, 0.2), (1.2, GY - 0.03, 0.18))), m['rust'], 'Details')

# ---------- лампа над воротами, табличка ----------
B.node('lamp', (0, YF - 0.4, GZ + 0.55))
shade = geo.bm_lathe([(0.04, 0.0), (0.24, -0.1), (0.25, -0.12), (0.22, -0.12), (0.0, -0.02)], seg=14)
geo.move(shade, Vector((0, YF - 0.45, GZ + 0.62)))
B.add('lamp_shade', K.merge(shade, K.beam((0, YF - 0.0, GZ + 0.6), (0, YF - 0.45, GZ + 0.66), 0.04, 0.04)), m['enamel'], 'lamp')
B.add('lamp_bulb', K2.sphere((0, YF - 0.45, GZ + 0.53), 0.06), m['lamp'], 'lamp', smooth=True)
B.add('number_plate', K.box((0.5, 0.03, 0.3), (1.95 + 0.25, YF - 0.0, 2.3), r=0.01), m['hz_y'])
B.add('number_digits', K.merge(K.box((0.06, 0.012, 0.18), (2.12, YF - 0.022, 2.3)), K.box((0.14, 0.012, 0.04), (2.27, YF - 0.022, 2.37)),
                               K.box((0.05, 0.012, 0.18), (2.3, YF - 0.022, 2.3), rot=(0, 20, 0))), m['graphite'], 'Details')
B.add('cable', K.tube([(0.3, YF - 0.02, GZ + 0.62), (2.4, YF - 0.02, GZ + 0.62), (2.4, YF - 0.02, 0.02)], 0.015, 5), m['rubber'], 'Details')
# у восточной стены — бочка и колесо
B.add('drum', K.merge(K.cyl((X1 + 0.45, 3.8, 0.0), (X1 + 0.45, 3.8, 0.85), 0.29, 14)), m['blue'])
B.add('tyres', K.merge(*[K.disc((X1 + 0.4, 2.8, 0.1 + k * 0.2), 0.32, 0.19, 'Z', 16) for k in range(3)]), m['rubber'])

# ---------- пустышки ----------
B.empty('veh_slot', (0.0, 1.5, 0.1), (0, 0, 0))
B.empty('use', (2.0, -3.2, 0), K.FACE_N)
B.empty('bubble', (0.0, 1.0, 4.3))
B.empty('ready', (-1.2, -2.9, 3.0))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'garage_1.blend'))

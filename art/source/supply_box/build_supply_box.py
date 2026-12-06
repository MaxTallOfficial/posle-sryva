# Ящик снабжения — supply_box (Каталог 2.6): отсюда носильщик 2-го уровня берёт батареи; ставится игроком на
# зачищенной локации. Деревянный ларь на стальных ножках с откидной крышкой (крышка приоткрыта на петлях), внутри —
# ложемент на 6 гнёзд для батарей (видно, сколько осталось: bat_1…6 — отдельные узлы); на углу — шест с янтарным
# фонариком, как у точки работника. Рецепт: 10 досок, 4 железа (ножки, оковка углов, петли).
# Размер по Каталогу 1 × 1 м, высота 0,9 м (с фонарём 1,7 м) → 1 × 1 клетка (1,5 × 1,5 м). Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлые доски / тёмные ножки и оковка / янтарный фонарик (материал SupplyLamp).
# Подвижное: lid (крышка, шарнир по оси X у задней кромки), lamp (фонарик), bat_1…6 (батареи в гнёздах).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/supply_box/build_supply_box.py        (→ supply_box.blend)
#   python3 art/source/lib/blender_run.py art/source/supply_box/export_supply_box.py       (→ art/export/supply_box.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/supply_box.glb cells=1x1 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/supply_box.glb kind=building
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
B = K.Building('supply_box', cells=(1, 1))
m = K2.mats('plank', 'plank_v', 'steel_d', 'steel_l', 'rubber', 'graphite', 'cloth', 'enamel', 'yellow')
m['lamp'] = K.mat('white', name='SupplyLamp', emit=('#FFB030', 3.0))
B.node('Details')

W, D = 1.0, 0.7
Z0, Z1 = 0.25, 0.8
# ---------- ножки, корпус из досок ----------
B.add('legs', K.merge(*[K.box((0.07, 0.07, Z0 + 0.1), (sx * (W / 2 - 0.05), sy * (D / 2 - 0.05), (Z0 + 0.1) / 2))
                        for sx in (-1, 1) for sy in (-1, 1)]), m['steel_d'])
B.add('bottom', K.box((W - 0.04, D - 0.04, 0.04), (0, 0, Z0 + 0.02)), m['plank'])
bd = []
nb = 3
h = (Z1 - Z0) / nb
for i in range(nb):
    z = Z0 + h * (i + 0.5)
    bd += [K.box((W, 0.035, h - 0.01), (0, -D / 2 + 0.0175, z), r=0.004), K.box((W, 0.035, h - 0.01), (0, D / 2 - 0.0175, z), r=0.004),
           K.box((0.035, D - 0.07, h - 0.01), (-W / 2 + 0.0175, 0, z), r=0.004), K.box((0.035, D - 0.07, h - 0.01), (W / 2 - 0.0175, 0, z), r=0.004)]
B.add('box_boards', K.merge(*bd), m['plank'])
B.add('corner_irons', K.merge(*[K.box((0.08, 0.08, Z1 - Z0 + 0.02), (sx * (W / 2 - 0.02), sy * (D / 2 - 0.02), (Z0 + Z1) / 2))
                                for sx in (-1, 1) for sy in (-1, 1)]), m['steel_d'])
B.add('stencil', K.merge(K.box((0.36, 0.01, 0.16), (0, -D / 2 - 0.004, (Z0 + Z1) / 2), r=0.003)), m['yellow'], 'Details')
B.add('stencil_bolt', K.merge(K.box((0.05, 0.01, 0.12), (0.02, -D / 2 - 0.01, (Z0 + Z1) / 2), rot=(0, 25, 0)),
                              K.box((0.05, 0.01, 0.06), (-0.03, -D / 2 - 0.01, (Z0 + Z1) / 2 + 0.03))), m['graphite'], 'Details')
B.add('handles', K.merge(*[K.box((0.03, 0.06, 0.18), (s * (W / 2 + 0.03), 0, Z1 - 0.15)) for s in (-1, 1)]), m['steel_d'], 'Details')

# ---------- ложемент на 6 батарей ----------
B.add('cradle', K.box((W - 0.1, D - 0.1, 0.12), (0, 0, Z1 - 0.2), r=0.01), m['cloth'])
for k in range(6):
    i, j = k % 3, k // 3
    x, y = -0.28 + i * 0.28, -0.12 + j * 0.24
    nd = 'bat_%d' % (k + 1)
    B.node(nd, (x, y, Z1 - 0.14))
    B.add(nd, K.merge(K.box((0.16, 0.1, 0.2), (x, y, Z1 - 0.04), r=0.012), K.cyl((x + 0.04, y, Z1 + 0.06), (x + 0.04, y, Z1 + 0.085), 0.018, 6),
                      K.cyl((x - 0.04, y, Z1 + 0.06), (x - 0.04, y, Z1 + 0.085), 0.018, 6)), m['enamel'], nd)
    B.add(nd + '_band', K.box((0.165, 0.105, 0.04), (x, y, Z1 + 0.0)), m['yellow'], nd)

# ---------- крышка (lid), приоткрыта на 60° вокруг задней кромки ----------
B.node('lid', (0, D / 2, Z1))
from mathutils import Matrix
MLID = Matrix.Translation((0, D / 2, Z1)) @ Matrix.Rotation(math.radians(-60), 4, 'X') @ Matrix.Translation((0, -D / 2, -Z1))
lid_b = [K.box((W + 0.04, D / 3 - 0.008, 0.04), (0, D / 2 - D / 6 - k * D / 3, Z1 + 0.02), r=0.004) for k in range(3)]
B.add('lid_boards', K2.IT.xf(K.merge(*lid_b), MLID), m['plank_v'], 'lid')
B.add('lid_irons', K2.IT.xf(K.merge(K.box((W + 0.06, 0.06, 0.05), (0, -D / 2 + 0.03, Z1 + 0.025)),
                                     *[K.box((0.06, D, 0.05), (s * (W / 2 - 0.02), 0, Z1 + 0.025)) for s in (-1, 1)]), MLID), m['steel_d'], 'lid')
B.add('hinges', K.merge(*[K.cyl((x - 0.07, D / 2, Z1), (x + 0.07, D / 2, Z1), 0.025, 8) for x in (-0.3, 0.3)]), m['steel_d'], 'Details')

# ---------- шест с янтарным фонариком на правом заднем углу ----------
PX, PY = W / 2 - 0.0, D / 2 + 0.04
B.add('pole', K.merge(K.cyl((PX, PY, 0.0), (PX, PY, 1.5), 0.025, 8), K.box((0.06, 0.06, 0.2), (PX, PY - 0.04, Z1 - 0.1))), m['steel_d'])
B.node('lamp', (PX, PY, 1.55))
B.add('lamp_cap', K.merge(K.disc((PX, PY, 1.5), 0.07, 0.03, 'Z', 12), K.disc((PX, PY, 1.68), 0.08, 0.04, 'Z', 12),
                          *[K.cyl((PX + 0.06 * math.cos(a), PY + 0.06 * math.sin(a), 1.5), (PX + 0.06 * math.cos(a), PY + 0.06 * math.sin(a), 1.68), 0.008, 4)
                            for a in (0.4, 2.5, 4.6)]), m['steel_d'], 'lamp')
B.add('lamp_glass', K.cyl((PX, PY, 1.515), (PX, PY, 1.665), 0.05, 12), m['lamp'], 'lamp')

# ---------- крепёж и мелочи: заклёпки оковки, засов, кабель фонаря, зарядный щиток сбоку ----------
B.add('corner_rivets', K.merge(*[K2.rivets((sx * (W / 2 + 0.005), sy * (D / 2 - 0.02), Z0 + 0.05), (sx * (W / 2 + 0.005), sy * (D / 2 - 0.02), Z1 - 0.05), 4, 0.016, 'X')
                                 for sx in (-1, 1) for sy in (-1, 1)]), m['steel_l'], 'Details')
B.add('hasp', K.merge(K.box((0.12, 0.03, 0.14), (0, -D / 2 - 0.02, Z1 - 0.08), r=0.01), K.cyl((0, -D / 2 - 0.05, Z1 - 0.13), (0, -D / 2 - 0.05, Z1 - 0.03), 0.03, 24)),
      m['steel_d'], 'Details')
B.add('charger', K.merge(K.box((0.08, 0.3, 0.24), (-W / 2 - 0.05, 0.05, Z0 + 0.3), r=0.015),
                         K.disc((-W / 2 - 0.095, 0.0, Z0 + 0.34), 0.04, 0.02, 'X', 24)), m['graphite'])
B.add('charger_led', K.disc((-W / 2 - 0.095, 0.12, Z0 + 0.34), 0.02, 0.02, 'X', 12), m['lamp'], 'Details')
B.add('lamp_cable', K.tube([(PX - 0.03, PY + 0.03, 1.48), (PX - 0.03, PY + 0.03, Z1), (-W / 2 - 0.05, D / 2 - 0.1, Z0 + 0.4), (-W / 2 - 0.05, 0.15, Z0 + 0.4)], 0.012, 8),
      m['rubber'], 'Details')
B.add('feet', K.merge(*[K.box((0.14, 0.14, 0.03), (sx * (W / 2 - 0.05), sy * (D / 2 - 0.05), 0.015)) for sx in (-1, 1) for sy in (-1, 1)]), m['steel_d'])

# ---------- пустышки ----------
B.empty('use', (0.0, -0.75, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.0, 1.6))
B.empty('ready', (-0.3, -0.2, 1.4))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'supply_box.blend'))

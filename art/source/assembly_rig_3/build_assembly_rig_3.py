# Станок ур. 3 — assembly_rig_3 (Каталог 2.5, таблица уровней): эпоха «крепко». Мастерская с металлическими
# стенами (запад и север, покраска, вывеска) на бетонной плите; вдоль площадки — кран-балка на стальных стойках с
# электрической талью и кабелем-пультом; рядом с местом сборки — найденный промышленный манипулятор на поворотной
# тумбе с облезлой жёлтой краской (новый главный механизм, примета издалека, 4,0 м с поднятой рукой); сварочный
# аппарат на тележке с кабелями; на северной стене — щиток с платами (рецепт: 10 проводов, 5 плат,
# 4 сервопривода); стол с синими тисками и ящиком ядра у правого переднего угла (как у ур. 1–2).
# Площадка 6 × 5 м → 4 × 3 клетки (6 × 4,5 м), как у ур. 1–2. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлый металл стен / тёмные тумба, кабели, балка / жёлтый манипулятор.
# Подвижное: arm_1 (поворот тумбы, ось Z) → arm_2 (плечо, ось X') → arm_3 (локоть), trolley → hoist → chain → hook,
# core_socket (CoreGlow, янтарь), panel_lights (RigPanel — мигает щиток); пустышки slot_1, fx_weld.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/assembly_rig_3/build_assembly_rig_3.py        (→ assembly_rig_3.blend)
#   python3 art/source/lib/blender_run.py art/source/assembly_rig_3/export_assembly_rig_3.py       (→ art/export/assembly_rig_3.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/assembly_rig_3.glb cells=4x3 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/assembly_rig_3.glb kind=building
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
B = K.Building('assembly_rig_3', cells=(4, 3))
m = K2.mats('sheet', 'steel_d', 'steel_l', 'graphite', 'yellow', 'blue', 'rubber', 'concrete', 'block_l', 'plank',
           'corr', 'green', 'cloth', 'enamel', 'iron_c', 'steel')
m['glow'] = K.mat('rust', name='CoreGlow', emit=('#FFB030', 0.0))
m['panel'] = K.mat('white', name='RigPanel', emit=('#9CFF8A', 3.0))
rnd = random.Random(73)
B.node('Details')

# ---------- плита и стены ----------
X0, X1, Y0, Y1 = -2.75, 2.75, -1.95, 1.98
DZ = 0.12
B.add('slab', K.box((X1 - X0, Y1 - Y0, DZ), (0, (Y0 + Y1) / 2, DZ / 2), r=0.02), m['concrete'])
B.add('slab_blocks', K.merge(*[K.box((0.4, 0.2, 0.1), (x, Y0 - 0.0, 0.05), r=0.01) for x in [X0 + 0.25 + 0.42 * i for i in range(13)]]),
      m['block_l'])
WH = 3.3
wall, ribs = [], []
n = 10
for i in range(n):                                    # север
    w = (X1 - X0) / n
    wall.append(K.box((w - 0.01, 0.04, WH), (X0 + w * (i + 0.5), Y1 - 0.02, DZ + WH / 2)))
    ribs.append(K.box((0.08, 0.08, WH), (X0 + w * i + 0.0, Y1 - 0.08, DZ + WH / 2)))
for i in range(6):                                    # запад, задние две трети
    w = (Y1 - (-0.6)) / 6
    wall.append(K.box((0.04, w - 0.01, WH), (X0 + 0.02, -0.6 + w * (i + 0.5), DZ + WH / 2)))
    ribs.append(K.box((0.08, 0.08, WH), (X0 + 0.08, -0.6 + w * i, DZ + WH / 2)))
B.add('walls', K.merge(*wall), m['sheet'])
B.add('wall_ribs', K.merge(*ribs, K.box((X1 - X0, 0.08, 0.1), (0, Y1 - 0.08, DZ + WH)), K.box((0.08, Y1 + 0.6, 0.1), (X0 + 0.08, (Y1 - 0.6) / 2, DZ + WH))),
      m['steel_d'])
B.add('wall_band', K.merge(K.box((X1 - X0, 0.02, 0.5), (0, Y1 - 0.045, DZ + 0.25)), K.box((0.02, Y1 + 0.6, 0.5), (X0 + 0.045, (Y1 - 0.6) / 2, DZ + 0.25))),
      m['blue'])
# навес над задней полосой
B.add('awning', K2.corr_roof(X0 - 0.05, X1 + 0.05, 0.85, Y1 + 0.1, 3.75, 3.5), K.mat('sheet'))
B.add('awning_brackets', K.merge(*[K.beam((x, Y1 - 0.08, 2.9), (x, 0.95, 3.7), 0.06, 0.08) for x in (-2.0, 0.0, 2.0)]), m['steel_d'])
# вывеска на северной стене
B.add('sign', K.box((1.6, 0.05, 0.4), (-0.3, Y1 - 0.12, 3.05), r=0.01), m['yellow'])
B.add('sign_gear', K.merge(KP.spoked_wheel((-0.85, Y1 - 0.15, 3.05), 0.13, 0.03, 6, axis='Y'),
                           K.box((0.8, 0.02, 0.07), (-0.15, Y1 - 0.15, 3.1)), K.box((0.6, 0.02, 0.07), (-0.25, Y1 - 0.15, 2.98))),
      m['graphite'], 'Details')

# ---------- кран-балка и электроталь ----------
CY = -0.1
BZ = 3.45
B.add('crane_posts', K.merge(*[K.box((0.16, 0.16, BZ - DZ), (x, CY, DZ + (BZ - DZ) / 2)) for x in (-2.5, 1.55)],
                             *[K.box((0.4, 0.4, 0.03), (x, CY, DZ + 0.015)) for x in (-2.5, 1.55)],
                             *[K.beam((x, CY, BZ - 0.7), (x + s * 0.5, CY, BZ - 0.1), 0.07, 0.07) for x, s in ((-2.5, 1), (1.55, -1))]),
      m['steel_d'])
B.add('crane_beam', K.merge(K.box((4.4, 0.08, 0.3), (-0.475, CY, BZ + 0.05)), K.box((4.4, 0.2, 0.03), (-0.475, CY, BZ - 0.1)),
                            K.box((4.4, 0.2, 0.03), (-0.475, CY, BZ + 0.2))), m['graphite'])
TXc = -0.6
B.node('trolley', (TXc, CY, BZ - 0.12))
B.add('trolley', K.merge(K.box((0.36, 0.06, 0.22), (TXc, CY - 0.14, BZ - 0.15)), K.box((0.36, 0.06, 0.22), (TXc, CY + 0.14, BZ - 0.15)),
                         *[K.disc((TXc + dx, CY + s * 0.08, BZ - 0.08), 0.05, 0.03, 'Y', 10) for dx in (-0.12, 0.12) for s in (-1, 1)]),
      m['steel_d'], 'trolley')
HZ = BZ - 0.28
B.node('hoist', (TXc, CY, HZ), parent='trolley')
B.add('hoist_body', K.merge(K.cyl((TXc - 0.3, CY, HZ - 0.12), (TXc + 0.3, CY, HZ - 0.12), 0.15, 16),
                            K.box((0.22, 0.26, 0.26), (TXc + 0.38, CY, HZ - 0.12), r=0.03)), m['blue'], 'hoist')
B.add('pendant', K.merge(K.cyl((TXc + 0.38, CY - 0.05, HZ - 0.26), (TXc + 0.42, CY - 0.4, 1.35), 0.012, 4),
                         K.box((0.09, 0.07, 0.24), (TXc + 0.42, CY - 0.4, 1.25), r=0.02)), m['graphite'], 'hoist')
CHZ = 1.85
B.node('chain', (TXc, CY, HZ - 0.28), parent='hoist')
links = []
z, k = HZ - 0.3, 0
while z > CHZ + 0.1:
    links.append(K.box((0.012, 0.05, 0.08), (TXc, CY, z)) if k % 2 else K.box((0.05, 0.012, 0.08), (TXc, CY, z)))
    z -= 0.07
    k += 1
B.add('chain', K.merge(*links), m['steel'], 'chain')
B.node('hook', (TXc, CY, CHZ), parent='chain')
hook = IT.bm_sweep([Vector(p) for p in ((TXc, CY, CHZ + 0.06), (TXc, CY, CHZ - 0.1), (TXc + 0.06, CY, CHZ - 0.16),
                                         (TXc + 0.11, CY, CHZ - 0.1), (TXc + 0.1, CY, CHZ - 0.05))], 0.02, seg=6, up=(0, 1, 0))
B.add('hook', K.merge(hook, K.box((0.1, 0.1, 0.12), (TXc, CY, CHZ + 0.08))), m['steel_d'], 'hook')

# ---------- манипулятор на поворотной тумбе ----------
AX, AY = 0.75, 0.75
B.add('arm_pedestal', K.merge(K.cyl((AX, AY, DZ), (AX, AY, 0.75), 0.28, 18), K.box((0.8, 0.8, 0.08), (AX, AY, DZ + 0.04), r=0.02)),
      m['graphite'])
B.add('pedestal_bolts', K.merge(*[K.disc((AX + 0.33 * math.cos(a), AY + 0.33 * math.sin(a), DZ + 0.09), 0.03, 0.03, 'Z', 6)
                                  for a in [k * math.pi / 2 + 0.78 for k in range(4)]]), m['steel_l'], 'Details')
B.node('arm_1', (AX, AY, 0.75))
B.add('arm_turret', K.merge(K.cyl((AX, AY, 0.75), (AX, AY, 1.05), 0.3, 18),
                            K.box((0.42, 0.36, 0.5), (AX, AY, 1.25), r=0.06)), m['yellow'], 'arm_1')
# плечо: ось вдоль X у верха тумбы; рука наклонена вперёд-влево к месту сборки
SZ = 1.35
B.node('arm_2', (AX, AY, SZ), parent='arm_1')
EL = Vector((AX - 0.35, AY - 0.25, 2.55))
B.add('arm_shoulder', K.merge(K.cyl((AX - 0.25, AY, SZ), (AX + 0.25, AY, SZ), 0.17, 16)), m['graphite'], 'arm_2')
B.add('arm_upper', K.merge(K.beam((AX, AY, SZ), tuple(EL), 0.26, 0.3, up=(1, 0, 0), r=0.04)), m['yellow'], 'arm_2')
B.node('arm_3', tuple(EL), parent='arm_2')
WR = Vector((TXc + 0.35, CY - 0.1, 1.75))
B.add('arm_elbow', K.merge(K.cyl((EL.x - 0.2, EL.y, EL.z), (EL.x + 0.2, EL.y, EL.z), 0.14, 16)), m['graphite'], 'arm_3')
B.add('arm_fore', K.merge(K.beam(tuple(EL), tuple(WR), 0.2, 0.22, up=(1, 0, 0), r=0.03),
                          K.cyl(tuple(WR), tuple(WR + (WR - EL).normalized() * 0.18), 0.08, 12)), m['yellow'], 'arm_3')
tip = WR + (WR - EL).normalized() * 0.18
B.add('arm_torch', K.merge(K.cyl(tuple(tip), tuple(tip + Vector((0.0, -0.05, -0.22))), 0.03, 8)), m['steel_l'], 'arm_3')
B.add('arm_cables', K.merge(K.tube([(AX + 0.2, AY + 0.15, 1.2), (AX + 0.25, AY + 0.1, 2.0), (EL.x + 0.15, EL.y + 0.1, EL.z + 0.1)], 0.025, 6),
                            K.tube([(AX, AY + 0.28, 0.6), (AX + 0.3, AY + 0.6, 0.3), (AX + 0.4, AY + 0.9, DZ + 0.02)], 0.03, 6)),
      m['rubber'], 'Details')

# ---------- сварочный аппарат на тележке ----------
WX, WY = -2.05, -0.95
B.add('welder_cart', K.merge(K.box((0.6, 0.4, 0.04), (WX, WY, 0.35)),
                             *[K.disc((WX + dx, WY + dy, 0.12), 0.1, 0.05, 'X', 12) for dx in (-0.25, 0.25) for dy in (-0.15, 0.15)],
                             K.beam((WX + 0.3, WY, 0.35), (WX + 0.42, WY, 1.0), 0.03)), m['steel_d'])
B.add('welder', K.merge(K.box((0.5, 0.36, 0.42), (WX, WY, 0.58), r=0.03)), m['blue'])
B.add('welder_face', K.merge(*[K.disc((WX - 0.12 + k * 0.12, WY - 0.19, 0.62), 0.035, 0.03, 'Y', 8) for k in range(3)]), m['enamel'], 'Details')
B.add('gas_bottle', K.merge(K.cyl((WX - 0.2, WY + 0.25, DZ), (WX - 0.2, WY + 0.25, 1.2), 0.11, 12),
                            K2.sphere((WX - 0.2, WY + 0.25, 1.2), 0.11, 1)), m['green'])
B.add('weld_cables', K.merge(K.tube([(WX + 0.2, WY - 0.18, 0.5), (WX + 0.8, WY - 0.6, DZ + 0.02), (TXc - 0.2, CY - 0.4, DZ + 0.02)], 0.022, 5),
                             K.tube([(WX + 0.1, WY - 0.18, 0.45), (WX + 0.4, WY - 0.5, DZ + 0.02), (WX + 1.0, WY - 0.2, DZ + 0.02)], 0.022, 5)),
      m['rubber'], 'Details')

# ---------- щиток с платами на северной стене ----------
PX = 1.85
B.add('panel_box', K.merge(K.box((0.9, 0.22, 1.1), (PX, Y1 - 0.15, 1.6), r=0.02)), m['steel_d'])
B.add('panel_door', K.box((0.42, 0.03, 1.0), (PX + 0.22, Y1 - 0.27, 1.6), r=0.01, rot=(0, 0, -70)), m['steel_d'])
B.add('boards', K.merge(*[K.box((0.32, 0.02, 0.22), (PX - 0.15, Y1 - 0.265, 1.25 + k * 0.27)) for k in range(3)]), m['green'])
B.add('panel_lights', K.merge(*[K.box((0.05, 0.02, 0.03), (PX + 0.08, Y1 - 0.27, 1.22 + k * 0.12)) for k in range(6)]), m['panel'], 'Details')
B.add('panel_conduit', K.merge(K.cyl((PX, Y1 - 0.12, 2.15), (PX, Y1 - 0.12, 3.3), 0.04, 8),
                               K.cyl((PX - 0.3, Y1 - 0.12, 1.05), (PX - 0.3, Y1 - 0.12, DZ), 0.04, 8)), m['rubber'], 'Details')

# ---------- стол с тисками и ящиком ядра (правый передний угол) ----------
TX, TY, TZ = 2.05, -1.25, 0.95
B.add('table_frame', K.merge(*[K.box((0.06, 0.06, TZ - DZ - 0.05), (TX + dx, TY + dy, DZ + (TZ - DZ - 0.05) / 2)) for dx in (-0.55, 0.55) for dy in (-0.28, 0.28)],
                             K.box((1.1, 0.04, 0.04), (TX, TY + 0.28, 0.4))), m['steel_d'])
B.add('table_top', K.box((1.3, 0.7, 0.05), (TX, TY, TZ - 0.025), r=0.01), m['steel_l'])
B.add('vise', K.merge(K.box((0.14, 0.2, 0.08), (TX - 0.42, TY - 0.2, TZ + 0.04)),
                      K.box((0.18, 0.05, 0.13), (TX - 0.42, TY - 0.32, TZ + 0.07)),
                      K.box((0.18, 0.05, 0.13), (TX - 0.42, TY - 0.1, TZ + 0.07))), m['blue'])
B.add('vise_screw', K.merge(K.cyl((TX - 0.42, TY - 0.35, TZ + 0.06), (TX - 0.42, TY - 0.45, TZ + 0.06), 0.015, 6),
                            K.cyl((TX - 0.5, TY - 0.45, TZ + 0.06), (TX - 0.34, TY - 0.45, TZ + 0.06), 0.01, 5)), m['steel'], 'Details')
QX, QY = TX + 0.22, TY - 0.02
B.add('core_box', K.merge(K.box((0.46, 0.36, 0.04), (QX, QY, TZ + 0.02)),
                          K.box((0.46, 0.04, 0.16), (QX, QY - 0.16, TZ + 0.1)), K.box((0.46, 0.04, 0.16), (QX, QY + 0.16, TZ + 0.1)),
                          K.box((0.04, 0.32, 0.16), (QX - 0.21, QY, TZ + 0.1)), K.box((0.04, 0.32, 0.16), (QX + 0.21, QY, TZ + 0.1))),
      m['steel_d'])
B.add('core_pad', K.box((0.38, 0.28, 0.08), (QX, QY, TZ + 0.08), r=0.03), m['cloth'])
B.add('core_socket', K.merge(K.disc((QX, QY, TZ + 0.125), 0.08, 0.012, 'Z', 14)), m['glow'])
B.add('parts_bin', K.merge(K.box((0.5, 0.4, 0.3), (TX + 0.2, TY + 0.0, 0.3), r=0.02)), m['blue'])

# ---------- пустышки ----------
B.empty('slot_1', (TXc, -1.25, DZ), (0, 0, 0))
B.empty('core_socket', (QX, QY, TZ + 0.13))
B.empty('fx_weld', (tip.x, tip.y - 0.05, tip.z - 0.25))
B.empty('use', (TX + 0.1, TY - 0.85, 0), K.FACE_N)
B.empty('bubble', (TXc, CY, BZ + 1.0))
B.empty('ready', (TXc + 0.3, CY - 0.9, 2.7))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'assembly_rig_3.blend'))

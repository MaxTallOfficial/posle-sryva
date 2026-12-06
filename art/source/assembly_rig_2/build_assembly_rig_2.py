# Станок ур. 2 — assembly_rig_2 (Каталог 2.5, таблица уровней): полузакрытый бокс. Под местом сборки —
# смотровая яма, обложенная светлыми блоками (дно тёмное, в яму ведёт лесенка); П-рама ур. 1 заменена кран-балкой
# (двутавр на двух стальных стойках) вдоль длинной стороны, по ней ездит тележка с жёлтой ручной талью; дощатые
# стенки с запада и севера, навес из профлиста над задней половиной (кран-балку с игровой камеры не закрывает);
# дощатый настил на блоках; стол с синими тисками и ящиком ядра у правого переднего угла (как у ур. 1).
# Рецепт виден: 120 досок (стенки, настил), 80 блоков (яма, опоры настила), 40 железа (кран-балка, стойки).
# Площадка 6 × 5 м → 4 × 3 клетки (6 × 4,5 м), как у ур. 1. Фасад — юг (−Y). Высота 3,8 м (передний край навеса).
# Круг качества 2026-12-06: K.hq (круглое 64: колёса тележки, барабан тали, бочонок, колесо), профлист навеса —
# рёбрами геометрии, звенья грузовой цепи кольцами, крюк 64, бочка с маслом и воронкой, лежак механика у ямы.
# Тона: светлые блоки ямы и доски / тёмная балка и стойки / жёлтая таль, янтарь ядра при сборке.
# Подвижное («идёт работа»): trolley ездит по балке вдоль X (−1,6 … +1,6 м), hoist — корпус тали, chain → hook
# опускаются; core_socket светится (материал CoreGlow, силу задаёт игра); fx_weld — искры.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/assembly_rig_2/build_assembly_rig_2.py                         (→ assembly_rig_2.blend)
#   $T/brun.sh -f art/source/assembly_rig_2/assembly_rig_2.blend art/source/assembly_rig_2/export_assembly_rig_2.py   (→ art/export/assembly_rig_2.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/assembly_rig_2.glb cells=4x3 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/assembly_rig_2.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, items_s2 as IT, geo

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
KP.install_hq()             # ткань, жесть, картон, эмаль, стекло — с читаемым рисунком (kit_p1.PAL_P1_HQ)
B = K.Building('assembly_rig_2', cells=(4, 3))
m = K.mats('plank', 'plank_v', 'old', 'old_h', 'dark', 'steel', 'steel_l', 'yellow', 'rubber', 'graphite', 'corr',
           'block_l', 'iron_c', 'cloth', 'rust', 'blue', 'soot')
m['glow'] = K.mat('rust', name='CoreGlow', emit=('#FFB030', 0.0))
rnd = random.Random(23)
B.node('Details')

DX0, DX1, DY0, DY1 = -2.82, 1.3, -1.75, 2.0     # бокс: настил
DZ = 0.36                                       # верх настила
PX0, PX1, PY0, PY1 = -2.15, 0.35, -0.5, 0.5     # проём ямы (внутренний край кладки)
CY = 0.0                                        # ось балки

# ---------- яма: кладка блоков по периметру (2 ряда над землёй), тёмное дно, лесенка ----------
T = 0.2
pit = [KP.block_wall(PX0 - T, PX1 + T, PY0 - T / 2, 0.0, 2, t=T, seed=1, bh=0.2),
       KP.block_wall(PX0 - T, PX1 + T, PY1 + T / 2, 0.0, 2, t=T, seed=2, bh=0.2),
       KP.block_wall(PY0, PY1, PX0 - T / 2, 0.0, 2, t=T, seed=3, bh=0.2, along='Y'),
       KP.block_wall(PY0, PY1, PX1 + T / 2, 0.0, 2, t=T, seed=4, bh=0.2, along='Y')]
B.add('pit_blocks', K.merge(*pit), m['block_l'])
# обвязка-уголок по краю ямы
B.add('pit_edge', K.merge(K.box((PX1 - PX0 + 2 * T, 0.06, 0.04), ((PX0 + PX1) / 2, PY0 - 0.03, 0.42)),
                          K.box((PX1 - PX0 + 2 * T, 0.06, 0.04), ((PX0 + PX1) / 2, PY1 + 0.03, 0.42))), m['steel'])
B.add('pit_floor', K.box((PX1 - PX0, PY1 - PY0, 0.03), ((PX0 + PX1) / 2, CY, 0.015)), m['soot'])
# лесенка у восточного торца ямы
lad = [K.box((0.04, 0.04, 0.6), (PX1 - 0.12, y, 0.28), rot=(0, -12, 0)) for y in (-0.2, 0.2)]
lad += [K.box((0.035, 0.42, 0.035), (PX1 - 0.12 - (0.05 + z) * 0.21 + 0.06, 0.0, 0.08 + z)) for z in (0.0, 0.16, 0.32)]
B.add('pit_ladder', K.merge(*lad), m['old'], 'Details')

# ---------- настил на блоках (вокруг ямы) ----------
piers = []
for x in (-2.65, -1.2, 0.8, 1.15):
    for y in (-1.55, 1.8):
        piers.append(K.box((0.36, 0.2, 0.2), (x, y, 0.1), r=0.01))
for x in (-2.65, 0.8):
    piers.append(K.box((0.36, 0.2, 0.2), (x, 1.0, 0.1), r=0.01))
B.add('deck_piers', K.merge(*piers), m['block_l'])
B.add('deck_joists', K.merge(*[K.beam((x, DY0, 0.25), (x, DY1, 0.25), 0.1, 0.1) for x in (-2.65, 0.8, 1.15)],
                             K.beam((DX0, -1.55, 0.25), (DX1, -1.55, 0.25), 0.1, 0.1),
                             K.beam((DX0, 1.8, 0.25), (DX1, 1.8, 0.25), 0.1, 0.1)), m['dark'])
boards = []
n = 15
bw = (DY1 - DY0) / n
for i in range(n):
    y = DY0 + bw / 2 + i * bw
    if PY0 - T - 0.02 < y < PY1 + T + 0.02:
        segs = [(DX0, PX0 - T - 0.01), (PX1 + T + 0.01, DX1)]
    else:
        segs = [(DX0 + rnd.uniform(-0.06, 0.0), DX1 + rnd.uniform(0.0, 0.06))]
    for a, b in segs:
        if b - a > 0.1:
            boards.append(K.box((b - a, bw - 0.014, 0.04), ((a + b) / 2, y, DZ - 0.02)))
B.add('deck', K.merge(*boards), m['plank'])

# ---------- дощатые стенки (запад и север), стойки ----------
WH = 2.7
wall = []
WX = DX0 + 0.04
for i, y in enumerate([DY0 + 0.1 + k * 0.205 for k in range(18)]):
    if y > DY1 - 0.05:
        break
    wall.append(K.box((0.035, 0.19, WH - rnd.uniform(0, 0.12)), (WX, y, DZ + (WH) / 2 - 0.03)))
WY = DY1 - 0.04
for x in [DX0 + 0.12 + k * 0.205 for k in range(21)]:
    if x > DX1 - 0.05:
        break
    wall.append(K.box((0.19, 0.035, WH + 0.4 - rnd.uniform(0, 0.12)), (x, WY, DZ + (WH + 0.4) / 2 - 0.03)))
B.add('walls', K.merge(*wall), m['plank_v'])
B.add('wall_rails', K.merge(K.beam((WX + 0.05, DY0, DZ + 0.5), (WX + 0.05, DY1, DZ + 0.5), 0.06, 0.1),
                            K.beam((WX + 0.05, DY0, DZ + 2.2), (WX + 0.05, DY1, DZ + 2.2), 0.06, 0.1),
                            K.beam((DX0, WY - 0.05, DZ + 0.5), (DX1, WY - 0.05, DZ + 0.5), 0.06, 0.1),
                            K.beam((DX0, WY - 0.05, DZ + 2.4), (DX1, WY - 0.05, DZ + 2.4), 0.06, 0.1)), m['old_h'])

# навес из профлиста над задней половиной: от y = 0,55 (3,8 м) назад к стене
RF, RB = 0.55, DY1 + 0.15
ZF, ZB = 3.8, 3.22


def rz(y):
    return ZF + (y - RF) * (ZB - ZF) / (RB - RF)


rposts = [K.beam((x, RF + 0.08, DZ), (x, RF + 0.08, rz(RF + 0.08) - 0.1), 0.13, r=0.01) for x in (DX0 + 0.1, DX1 - 0.08)]
rposts += [K.beam((x, WY - 0.12, DZ), (x, WY - 0.12, rz(WY - 0.12) - 0.1), 0.13, r=0.01) for x in (DX0 + 0.1, DX1 - 0.08)]
B.add('roof_posts', K.merge(*rposts), m['old'])
B.add('roof_purlins', K.merge(K.beam((DX0 - 0.1, RF + 0.08, rz(RF + 0.08) - 0.06), (DX1 + 0.1, RF + 0.08, rz(RF + 0.08) - 0.06), 0.11),
                              K.beam((DX0 - 0.1, WY - 0.12, rz(WY - 0.12) - 0.06), (DX1 + 0.1, WY - 0.12, rz(WY - 0.12) - 0.06), 0.11)),
      m['old_h'])
a_ = math.atan2(ZB - ZF, RB - RF)
L = math.hypot(RB - RF, ZF - ZB)
sheets = []
nsh = 4
SW = (DX1 - DX0 + 0.3) / nsh
for k in range(nsh):                                   # профлист внахлёст, рёбра — геометрия
    x = DX0 - 0.15 + SW / 2 + k * SW
    sheets.append(K.corrugated(SW + 0.06, L, Matrix.Translation((x, RF, ZF + 0.01 + (k % 2) * 0.03)) @
                               Matrix.Rotation(a_, 4, 'X'), period=0.15, height=0.03))
B.add('roof', K.merge(*sheets), m['corr'])

# ---------- кран-балка: двутавр на двух стойках ----------
BZ = 3.15                                       # низ балки
BX0, BX1 = -2.62, 1.12
cols = []
for x in (BX0, BX1):
    cols.append(K.box((0.18, 0.18, BZ - DZ), (x, CY, DZ + (BZ - DZ) / 2)))
    cols.append(K.box((0.36, 0.36, 0.04), (x, CY, DZ + 0.02)))
    s = 1 if x < 0 else -1
    cols.append(K.beam((x, CY, BZ - 0.65), (x + s * 0.6, CY, BZ - 0.02), 0.08, 0.08))
B.add('crane_cols', K.merge(*cols), m['iron_c'])
B.add('crane_beam', K.merge(K.box((BX1 - BX0 + 0.3, 0.22, 0.035), ((BX0 + BX1) / 2, CY, BZ + 0.0175)),
                            K.box((BX1 - BX0 + 0.3, 0.05, 0.26), ((BX0 + BX1) / 2, CY, BZ + 0.16)),
                            K.box((BX1 - BX0 + 0.3, 0.22, 0.035), ((BX0 + BX1) / 2, CY, BZ + 0.31))), m['steel'])
B.add('beam_stops', K.merge(*[K.box((0.06, 0.26, 0.12), (x, CY, BZ - 0.04)) for x in (BX0 + 0.25, BX1 - 0.25)]),
      m['yellow'], 'Details')

# ---------- тележка, таль, цепь, крюк ----------
TXc = -0.9
B.node('trolley', (TXc, CY, BZ))
B.add('trolley', K.merge(K.box((0.32, 0.06, 0.24), (TXc, CY - 0.15, BZ - 0.02)),
                         K.box((0.32, 0.06, 0.24), (TXc, CY + 0.15, BZ - 0.02)),
                         K.box((0.12, 0.36, 0.06), (TXc, CY, BZ - 0.15)),
                         *[K.disc((TXc + dx, CY + s * 0.1, BZ + 0.07), 0.05, 0.03, 'Y', 10) for dx in (-0.1, 0.1) for s in (-1, 1)]),
      m['graphite'], 'trolley')
HZ = BZ - 0.18
B.node('hoist', (TXc, CY, HZ), parent='trolley')
B.add('hoist_body', K.merge(K.box((0.32, 0.24, 0.34), (TXc, CY, HZ - 0.24), r=0.045),
                            K.disc((TXc, CY - 0.15, HZ - 0.22), 0.18, 0.05, 'Y', 16)), m['yellow'], 'hoist')
B.add('hand_chain', K.merge(K.cyl((TXc - 0.04, CY - 0.18, HZ - 0.32), (TXc - 0.04, CY - 0.18, 1.3), 0.012, 4),
                            K.cyl((TXc + 0.04, CY - 0.18, HZ - 0.32), (TXc + 0.04, CY - 0.18, 1.25), 0.012, 4)),
      m['steel'], 'hoist')
CHZ = 1.7
B.node('chain', (TXc, CY, HZ - 0.42), parent='hoist')
links = []
z = HZ - 0.44
k = 0
while z > CHZ + 0.1:                     # звенья — овальные кольца, через одно повёрнуты
    t = K.HQ['raw_torus'](0.03, 0.009, seg=12, rseg=6)
    IT.xf(t, Matrix.Rotation(math.radians(90 * (k % 2)), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X') @
          Matrix.Diagonal((0.62, 1.0, 1.0, 1.0)) @ Matrix.Rotation(math.radians(90), 4, 'Z'))
    geo.move(t, Vector((TXc, CY, z)))
    links.append(t)
    z -= 0.065
    k += 1
B.add('chain', K.merge(*links), m['steel'], 'chain')
B.node('hook', (TXc, CY, CHZ), parent='chain')
hook = IT.bm_sweep([Vector(p) for p in ((TXc, CY, CHZ + 0.06), (TXc, CY, CHZ - 0.1), (TXc + 0.06, CY, CHZ - 0.16),
                                         (TXc + 0.11, CY, CHZ - 0.1), (TXc + 0.1, CY, CHZ - 0.05))], 0.02, seg=64,
                   up=(0, 1, 0))
B.add('hook', K.merge(hook, K.box((0.08, 0.08, 0.1), (TXc, CY, CHZ + 0.08), r=0.012)), m['steel'], 'hook', smooth=True)

# ---------- стол с тисками и ящик ядра (правый передний угол, как у ур. 1) ----------
TX, TY, TZ = 2.12, -1.05, 0.9
legs = [K.beam((TX + dx, TY + dy, 0), (TX + dx, TY + dy, TZ - 0.04), 0.07) for dx in (-0.55, 0.55) for dy in (-0.3, 0.3)]
legs.append(K.beam((TX - 0.55, TY + 0.3, 0.3), (TX + 0.55, TY + 0.3, 0.3), 0.05))
legs.append(K.beam((TX - 0.55, TY - 0.3, 0.3), (TX + 0.55, TY - 0.3, 0.3), 0.05))
B.add('table_legs', K.merge(*legs), m['old'])
B.add('table_top', K.merge(*[K.box((1.3, 0.24, 0.05), (TX, TY - 0.25 + i * 0.25, TZ - 0.02)) for i in range(3)]), m['plank'])
B.add('vise', K.merge(K.box((0.14, 0.2, 0.08), (TX - 0.42, TY - 0.25, TZ + 0.05)),
                      K.box((0.16, 0.05, 0.12), (TX - 0.42, TY - 0.37, TZ + 0.07)),
                      K.box((0.16, 0.05, 0.12), (TX - 0.42, TY - 0.15, TZ + 0.07))), m['blue'])
B.add('vise_screw', K.merge(K.cyl((TX - 0.42, TY - 0.4, TZ + 0.06), (TX - 0.42, TY - 0.5, TZ + 0.06), 0.015, 6),
                            K.cyl((TX - 0.5, TY - 0.5, TZ + 0.06), (TX - 0.34, TY - 0.5, TZ + 0.06), 0.01, 5)), m['steel'],
      'Details')
QX, QY = TX + 0.22, TY - 0.05
B.add('core_box', K.merge(K.box((0.46, 0.36, 0.04), (QX, QY, TZ + 0.02)),
                          K.box((0.46, 0.04, 0.16), (QX, QY - 0.16, TZ + 0.1)),
                          K.box((0.46, 0.04, 0.16), (QX, QY + 0.16, TZ + 0.1)),
                          K.box((0.04, 0.32, 0.16), (QX - 0.21, QY, TZ + 0.1)),
                          K.box((0.04, 0.32, 0.16), (QX + 0.21, QY, TZ + 0.1))), m['plank_v'])
B.add('core_pad', K.box((0.38, 0.28, 0.08), (QX, QY, TZ + 0.08), r=0.03), m['cloth'])
B.add('core_socket', K.merge(K.disc((QX, QY, TZ + 0.125), 0.08, 0.012, 'Z', 14)), m['glow'])
# под столом — сварочный аппарат-ящик с кабелем к раме
B.add('welder', K.box((0.44, 0.3, 0.34), (TX - 0.15, TY + 0.05, 0.17), r=0.03), m['graphite'])
B.add('welder_cable', K.tube([(TX - 0.15, TY + 0.22, 0.25), (TX - 0.6, TY + 0.6, 0.03), (1.0, -0.4, DZ + 0.02),
                              (0.3, -0.6, DZ + 0.02)], 0.016, 5), m['rubber'], 'Details')

# ---------- у стен: стеллаж с запчастями и колесо, бочонок-корпус ----------
B.add('rack', K.merge(*[K.box((0.04, 1.2, 0.04), (WX + 0.35, 1.05, DZ + z)) for z in (0.6, 1.2)],
                      *[K.box((0.35, 1.22, 0.03), (WX + 0.2, 1.05, DZ + z + 0.035)) for z in (0.6, 1.2)],
                      *[K.box((0.04, 0.04, 1.4), (WX + 0.35, y, DZ + 0.7)) for y in (0.46, 1.64)]), m['old_h'])
B.add('rack_parts', K.merge(K.box((0.26, 0.3, 0.2), (WX + 0.2, 0.8, DZ + 0.75), r=0.02),
                            K.cyl((WX + 0.2, 1.3, DZ + 0.65), (WX + 0.2, 1.3, DZ + 0.95), 0.12, 10),
                            K.box((0.24, 0.4, 0.14), (WX + 0.2, 1.1, DZ + 1.32), r=0.02)), m['steel_l'], 'Details')
B.add('spare_wheel', K.merge(K.disc((0.55, 1.45, DZ + 0.06), 0.26, 0.12, 'Z', 16)), m['rubber'])
B.add('spare_drum', K.merge(K.cyl((-0.1, 1.5, DZ), (-0.1, 1.5, DZ + 0.55), 0.24, 14)), m['steel_l'], smooth=True)
# бочка с маслом и воронкой у северной стены, лежак-«каталка» механика у ямы
od = geo.bm_lathe([(0.0, 0.0), (0.28, 0.0), (0.29, 0.02), (0.29, 0.28), (0.3, 0.3), (0.29, 0.32), (0.29, 0.6),
                   (0.3, 0.62), (0.29, 0.64), (0.29, 0.88), (0.0, 0.88)], seg=64)
geo.move(od, Vector((0.75, 1.55, DZ)))
B.add('oil_drum', od, m['rust'], smooth=True)
fn = geo.bm_lathe([(0.02, 0.0), (0.03, 0.0), (0.12, 0.14), (0.11, 0.14), (0.02, 0.01)], seg=64)
geo.move(fn, Vector((0.68, 1.5, DZ + 0.88)))
B.add('oil_funnel', fn, m['steel_l'], smooth=True)
CRX, CRY = 0.75, -0.95
B.add('creeper', K.merge(K.box((0.42, 1.0, 0.04), (CRX, CRY, DZ + 0.09), r=0.012),
                         K.box((0.3, 0.2, 0.05), (CRX, CRY + 0.38, DZ + 0.13), r=0.02)), m['red'] if 'red' in m else
      m['graphite'])
B.add('creeper_wheels', K.merge(*[K.disc((CRX + sx * 0.17, CRY + sy * 0.42, DZ + 0.035), 0.035, 0.03, 'X')
                                  for sx in (-1, 1) for sy in (-1, 1)]), m['rubber'], smooth=True)

# ---------- пустышки ----------
B.empty('slot_1', (-0.6, -1.15, DZ), (0, 0, 0))              # здесь встаёт готовый работник, лицом на юг
B.empty('core_socket', (QX, QY, TZ + 0.13))
B.empty('fx_weld', (TXc + 0.15, CY - 0.25, 1.3))
B.empty('use', (TX + 0.1, TY - 0.85, 0), K.FACE_N)
B.empty('bubble', (TXc, CY, BZ + 1.0))
B.empty('ready', (TXc + 0.2, CY - 0.75, 2.6))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'assembly_rig_2.blend'))

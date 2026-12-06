# Швейный стол — sewing_table (Каталог 2.2): старая ножная швейная машинка на чугунной станине — две ажурные
# боковины, решётчатая педаль, большое маховое колесо справа, ремень к маховику машинки; чёрная машинка «горбом»
# с золотыми полосами; табурет перед столом (seat); слева манекен-торс на треноге, справа вешалка-рейка с
# отрезами ткани; на столе банки с красителем и свёрток готового (out_bundle).
# Площадка по Каталогу 2,5 × 2 м → 2 × 1 клетки (3 × 1,5 м): 2,5 → 3 (вверх), 2 → 1,5 (вниз на 0,5 м — модель
# вписывается с отступом 0,1–0,2 м). Фасад — юг (−Y). Высота 1,8 м (вешалка).
# Круг качества 2026-12-06: K.hq (круглое 64: маховики, колёсики, табурет, манекен, свёрток, банки), ткань и
# манекен — фактура linen_weave, отрез камуфляжа, рулон кожи, подушечка с булавками и катушки ниток.
# Тона: светлая ткань на рейке и бежевый манекен / чёрная машинка и чугун станины / золотые полосы машинки.
# Подвижное («идёт работа»): wheel — маховик машинки (ось X), flywheel — маховое колесо станины (ось X),
# pedal — педаль качается (ось X), needle — игла ходит вверх-вниз. Герой садится на seat и качает педаль.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/sewing_table/build_sewing_table.py                         (→ sewing_table.blend)
#   $T/brun.sh -f art/source/sewing_table/sewing_table.blend art/source/sewing_table/export_sewing_table.py   (→ art/export/sewing_table.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/sewing_table.glb cells=2x1 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/sewing_table.glb kind=building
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
B = K.Building('sewing_table', cells=(2, 1))
K.PAL['cloth'] = ('linen_weave', '#D8CDB4', 0.25, 0.5, dict(under='#B8AC94', fade='#E4DCC8'), dict(bump=0.4, contrast=1.15))
# корпус машинки и педаль — чугун под чёрной эмалью со сколами (стиппл полимера читался как вязаная ткань)
K.PAL['black'] = ('enamel_chipped', '#232427', 0.15, 0.45, dict(under='#4A4C50', fade='#303236'), dict(contrast=1.1))
K.PAL['camo'] = ('fabric_camo', '#7E7A5E', 0.7, 0.6, dict(under='#5E5A44', fade='#8E8A6E'), dict(bump=0.3, contrast=1.0))
m = K.mats('plank', 'dark', 'old', 'iron_c', 'black', 'gold', 'leather', 'camo', 'walnut', 'steel_l', 'steel', 'rubber', 'cloth', 'canvas',
           'tin', 'blue', 'yellow', 'teal', 'plank_v', 'old_h')
K.PAL['beige'] = ('linen_weave', '#D2B48C', 0.3, 0.3, dict(under='#B89A72', fade='#DCC4A0'), dict(bump=0.3, contrast=1.1))
m['beige'] = K.mat('beige')
rnd = random.Random(41)
B.node('Details')

# ---------- столешница ----------
TX0, TX1, TY0, TY1, TZ = -0.36, 0.86, -0.2, 0.42, 0.8
B.add('table_top', K.merge(K.box((TX1 - TX0, TY1 - TY0, 0.045), ((TX0 + TX1) / 2, (TY0 + TY1) / 2, TZ - 0.0225), r=0.01),
                           K.box((TX1 - TX0 - 0.08, TY1 - TY0 - 0.08, 0.1), ((TX0 + TX1) / 2, (TY0 + TY1) / 2, TZ - 0.1))),
      m['plank'])
# ящички под столешницей слева
B.add('drawers', K.merge(K.box((0.34, 0.5, 0.2), (TX0 + 0.22, (TY0 + TY1) / 2, TZ - 0.2), r=0.01)), m['dark'])
B.add('drawer_knobs', K.merge(*[K.disc((TX0 + 0.22, TY0 + 0.03, TZ - z), 0.022, 0.02, 'Y', 8) for z in (0.15, 0.27)]),
      m['gold'], 'Details')

# ---------- чугунная станина: две ажурные боковины ----------
FY0, FY1 = TY0 + 0.06, TY1 - 0.06


def side_frame(x):
    p = []
    p.append(K.box((0.06, FY1 - FY0 + 0.16, 0.05), (x, (FY0 + FY1) / 2, 0.035), r=0.01))              # лапа
    for y in (FY0 + 0.03, FY1 - 0.03):
        p.append(K.box((0.05, 0.06, TZ - 0.17), (x, y, (TZ - 0.17) / 2 + 0.05)))                         # ноги
        p.append(K.disc((x, y + (0.07 if y > 0.1 else -0.07), 0.04), 0.04, 0.05, 'X', 8))                # колёсики
    p.append(K.beam((x, FY0 + 0.03, 0.12), (x, FY1 - 0.03, TZ - 0.2), 0.04, 0.035))                        # раскосы
    p.append(K.beam((x, FY1 - 0.03, 0.12), (x, FY0 + 0.03, TZ - 0.2), 0.04, 0.035))
    ring = geo.bm_torus(0.1, 0.018, seg=14, rseg=4)
    ring.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    geo.move(ring, Vector((x, (FY0 + FY1) / 2, 0.44)))
    p.append(ring)                                                                                          # завиток
    p.append(K.box((0.06, FY1 - FY0 + 0.06, 0.05), (x, (FY0 + FY1) / 2, TZ - 0.15)))
    return K.merge(*p)


SX0, SX1 = -0.22, 0.74
B.add('stand', K.merge(side_frame(SX0), side_frame(SX1),
                       K.beam((SX0, (FY0 + FY1) / 2, 0.3), (SX1, (FY0 + FY1) / 2, 0.3), 0.03, 0.03)), m['iron_c'])

# ---------- педаль (pedal, качается вокруг X) ----------
PZ = 0.14
PY = (FY0 + FY1) / 2 - 0.02
B.node('pedal', (0.26, PY, PZ))
ped = [K.box((0.82, 0.34, 0.02), (0.26, PY, PZ), r=0.006)]
B.add('pedal', K.merge(*ped, K.cyl((SX0 + 0.03, PY, PZ - 0.02), (SX1 - 0.03, PY, PZ - 0.02), 0.015, 6)), m['iron_c'],
      'pedal')
B.add('pedal_slots', K.merge(*[K.box((0.06, 0.26, 0.012), (0.26 + dx, PY, PZ + 0.012)) for dx in (-0.27, -0.09, 0.09, 0.27)]),
      m['black'], 'pedal')

# ---------- маховое колесо станины (flywheel) ----------
FWX, FWY, FWZ, FWR = SX1 - 0.07, (FY0 + FY1) / 2 + 0.04, 0.45, 0.24
B.node('flywheel', (FWX, FWY, FWZ))
B.add('flywheel', KP.spoked_wheel((FWX, FWY, FWZ), FWR, 0.022, 6, axis='X', seg=22), m['iron_c'], 'flywheel')
B.add('pitman', K.cyl((FWX - 0.04, FWY + 0.09, FWZ - 0.05), (FWX - 0.06, PY + 0.1, PZ + 0.01), 0.012, 5), m['steel'],
      'Details')

# ---------- машинка: платформа, стойка, рукав с «горбом», голова; золотые полосы ----------
MX0, MX1 = -0.12, 0.6
MY = 0.12
B.add('machine_bed', K.box((MX1 - MX0 + 0.06, 0.26, 0.06), ((MX0 + MX1) / 2, MY, TZ + 0.03), r=0.02), m['black'])
arm = [K.box((0.16, 0.18, 0.3), (MX1 - 0.07, MY + 0.02, TZ + 0.2), r=0.06),                           # стойка
       K.box((MX1 - MX0 - 0.05, 0.14, 0.12), ((MX0 + MX1) / 2 + 0.02, MY + 0.02, TZ + 0.33), r=0.05),  # рукав
       K.box((0.13, 0.16, 0.22), (MX0 + 0.05, MY + 0.01, TZ + 0.24), r=0.04)]                           # голова
hump = geo.bm_lathe([(0.0, 0.0), (0.09, 0.0), (0.085, 0.05), (0.06, 0.09), (0.0, 0.1)], seg=12, axis='Z')
for v in hump.verts:
    v.co.y *= 0.8
geo.move(hump, Vector((MX1 - 0.12, MY + 0.02, TZ + 0.37)))
arm.append(hump)
B.add('machine_arm', K.merge(*arm), m['black'])
# золотые полосы-узоры: по рукаву и вокруг головы (накладка над поверхностью)
B.add('gold_trim', K.merge(K.box((MX1 - MX0 - 0.2, 0.004, 0.025), ((MX0 + MX1) / 2 + 0.0, MY - 0.052, TZ + 0.34)),
                           K.box((0.09, 0.004, 0.025), (MX0 + 0.05, MY - 0.072, TZ + 0.3)),
                           K.box((0.1, 0.004, 0.025), (MX1 - 0.07, MY - 0.073, TZ + 0.2)),
                           K.disc((MX1 - 0.07, MY - 0.074, TZ + 0.1), 0.032, 0.006, 'Y', 12)), m['gold'], 'Details')
B.add('spool', K.merge(K.cyl((MX1 - 0.2, MY + 0.02, TZ + 0.39), (MX1 - 0.2, MY + 0.02, TZ + 0.46), 0.025, 8)),
      m['teal'], 'Details')
# маховичок машинки (wheel, ось X) — справа на стойке
HWX = MX1 + 0.04
B.node('wheel', (HWX, MY + 0.02, TZ + 0.26))
B.add('wheel', K.merge(KP.spoked_wheel((HWX, MY + 0.02, TZ + 0.26), 0.11, 0.016, 4, axis='X', seg=16),
                       K.disc((HWX + 0.02, MY + 0.02, TZ + 0.26), 0.04, 0.04, 'X', 10)), m['steel_l'], 'wheel')
# ремень: от махового колеса вверх сквозь стол к маховичку
B.add('belt', K.merge(K.cyl((FWX, FWY - FWR + 0.02, FWZ), (HWX - 0.01, MY + 0.02 - 0.1, TZ + 0.26), 0.008, 4),
                      K.cyl((FWX, FWY + FWR - 0.02, FWZ), (HWX - 0.01, MY + 0.02 + 0.1, TZ + 0.26), 0.008, 4)),
      m['dark'], 'Details')
# игла (needle) и лапка
B.node('needle', (MX0 + 0.04, MY - 0.03, TZ + 0.13))
B.add('needle', K.merge(K.cyl((MX0 + 0.04, MY - 0.03, TZ + 0.15), (MX0 + 0.04, MY - 0.03, TZ + 0.08), 0.008, 6),
                        K.cyl((MX0 + 0.04, MY - 0.03, TZ + 0.08), (MX0 + 0.04, MY - 0.03, TZ + 0.065), 0.004, 4)),
      m['steel_l'], 'needle')
B.add('presser', K.merge(K.cyl((MX0 + 0.08, MY - 0.03, TZ + 0.15), (MX0 + 0.08, MY - 0.03, TZ + 0.075), 0.009, 6),
                         K.box((0.05, 0.03, 0.012), (MX0 + 0.07, MY - 0.03, TZ + 0.07))), m['steel'], 'Details')
# ткань под иглой
B.add('work_cloth', K.box((0.42, 0.3, 0.008), (MX0 + 0.02, MY - 0.06, TZ + 0.064), rot=(0, 0, 8)), m['canvas'])

# ---------- банки с красителем и ножницы на столе ----------
jars = [KP.jar((TX1 - 0.12 - k * 0.12, TY1 - 0.1, TZ), 0.045, 0.12, 10) for k in range(2)]
B.add('dye_glass', K.merge(*jars), m['tin'], 'Details')
B.add('dye_lids', K.merge(K.cyl((TX1 - 0.12, TY1 - 0.1, TZ + 0.12), (TX1 - 0.12, TY1 - 0.1, TZ + 0.14), 0.04, 10)),
      m['blue'], 'Details')
B.add('dye_lids2', K.merge(K.cyl((TX1 - 0.23, TY1 - 0.1, TZ + 0.12), (TX1 - 0.23, TY1 - 0.1, TZ + 0.14), 0.04, 10)),
      m['yellow'], 'Details')
B.add('dye_lids3', K.merge(K.cyl((TX1 - 0.34, TY1 - 0.1, TZ + 0.12), (TX1 - 0.34, TY1 - 0.1, TZ + 0.14), 0.04, 10)),
      m['teal'], 'Details')

# ---------- свёрток готового (out_bundle) ----------
OBX, OBY = TX0 + 0.16, TY0 + 0.2
B.node('out_bundle', (OBX, OBY, TZ))
bund = geo.bm_lathe([(0.0, -0.17), (0.07, -0.16), (0.09, -0.1), (0.09, 0.1), (0.07, 0.16), (0.0, 0.17)], seg=10, axis='Y')
for v in bund.verts:
    v.co.z *= 0.7
geo.move(bund, Vector((OBX, OBY, TZ + 0.065)))
B.add('out_bundle', bund, m['cloth'], 'out_bundle')
tie = geo.bm_torus(0.088, 0.008, seg=12, rseg=4)
tie.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
for v in tie.verts:
    v.co.z *= 0.7
geo.move(tie, Vector((OBX, OBY - 0.04, TZ + 0.065)))
B.add('bundle_tie', tie, m['dark'], 'out_bundle')

# ---------- табурет (seat) ----------
STX, STY = 0.12, -0.5
B.add('stool_seat', K.disc((STX, STY, 0.47), 0.17, 0.05, 'Z', 14), m['plank'])
B.add('stool_legs', K.merge(*[K.beam((STX + 0.11 * math.cos(a), STY + 0.11 * math.sin(a), 0.45),
                                     (STX + 0.17 * math.cos(a), STY + 0.17 * math.sin(a), 0.0), 0.04)
                              for a in (0.5, 2.6, 4.7)]), m['old'])

# ---------- манекен-торс на треноге ----------
MNX, MNY = -1.0, 0.1
torso = geo.bm_lathe([(0.0, 0.0), (0.15, 0.0), (0.17, 0.08), (0.14, 0.22), (0.13, 0.3), (0.17, 0.42), (0.18, 0.5),
                      (0.14, 0.6), (0.06, 0.65), (0.05, 0.7), (0.0, 0.71)], seg=14)
for v in torso.verts:
    v.co.y *= 0.72
geo.move(torso, Vector((MNX, MNY, 0.98)))
B.add('mannequin', torso, m['beige'], smooth=True)
B.add('mannequin_stand', K.merge(K.cyl((MNX, MNY, 0.1), (MNX, MNY, 1.0), 0.02, 8),
                                 K.disc((MNX, MNY, 1.71), 0.035, 0.03, 'Z', 8),
                                 *[K.beam((MNX, MNY, 0.32), (MNX + 0.3 * math.cos(a), MNY + 0.3 * math.sin(a), 0.0), 0.03)
                                   for a in (0.9, 3.0, 5.1)]), m['dark'])
# сантиметровая лента на шее манекена
B.add('tape', K.merge(K.box((0.025, 0.006, 0.36), (MNX - 0.07, MNY - 0.115, 1.47), rot=(0, 6, 0)),
                      K.box((0.025, 0.006, 0.32), (MNX + 0.07, MNY - 0.115, 1.49), rot=(0, -6, 0))), m['yellow'], 'Details')
B.empty('mannequin', (MNX, MNY, 1.3))

# ---------- вешалка-рейка с отрезами ткани ----------
RX, RY = 1.18, 0.12
B.add('rack', K.merge(K.cyl((RX - 0.22, RY, 0.0), (RX - 0.22, RY, 1.74), 0.022, 8),
                      K.cyl((RX + 0.22, RY, 0.0), (RX + 0.22, RY, 1.74), 0.022, 8),
                      K.cyl((RX - 0.27, RY, 1.72), (RX + 0.27, RY, 1.72), 0.02, 8),
                      K.box((0.08, 0.5, 0.04), (RX - 0.22, RY, 0.02)),
                      K.box((0.08, 0.5, 0.04), (RX + 0.22, RY, 0.02))), m['old'])
cloths = []
for k, (dx, h, c) in enumerate(((-0.13, 0.85, 'canvas'), (0.0, 1.05, 'cloth'), (0.13, 0.75, 'canvas'))):
    x = RX + dx
    for s in (-1, 1):
        cloths.append((K.box((0.1, 0.012, h), (x, RY + s * 0.045, 1.72 - h / 2), rot=(s * 3, 0, 0)), c))
B.add('cloth_a', K.merge(*[b for b, c in cloths if c == 'canvas']), m['canvas'])
B.add('cloth_b', K.merge(*[b for b, c in cloths if c == 'cloth']), m['cloth'])
# на вешалке ещё отрез армейской ткани (камуфляж); у ножки — рулон кожи на полу
B.add('cloth_camo', K.merge(*[K.box((0.12, 0.012, 0.95), (RX + 0.22 - 0.03, RY + s * 0.045, 1.72 - 0.475), rot=(s * 3, 0, 0))
                              for s in (-1, 1)]), m['camo'])
B.add('leather_roll', K.cyl((RX - 0.45, -0.35, 0.09), (RX + 0.05, -0.42, 0.09), 0.09), m['leather'], smooth=True)
# подушечка с булавками и катушки ниток на столе
B.add('pincushion', K.merge(K.disc((TX1 - 0.18, TY0 + 0.12, TZ + 0.025), 0.05, 0.05, 'Z')), m['red'] if 'red' in m else
      m['blue'], smooth=True)
B.add('thread_spools', K.merge(*[K.cyl((TX1 - 0.32 + k * 0.06, TY0 + 0.1, TZ), (TX1 - 0.32 + k * 0.06, TY0 + 0.1, TZ + 0.06),
                                       0.018) for k in range(3)]), m['teal'], 'Details', smooth=True)

# ---------- пустышки ----------
B.empty('seat', (STX, STY, 0.47), K.FACE_N)
B.empty('use', (STX + 0.05, -0.62, 0), K.FACE_N)
B.empty('bubble', (0.15, 0.1, 2.25))
B.empty('ready', (-0.45, -0.35, 1.55))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'sewing_table.blend'))

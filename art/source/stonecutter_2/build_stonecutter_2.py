# Камнерезка ур. 2 — stonecutter_2 (Каталог 2.3, таблица уровней): мостовая пила по камню. Портал из двух
# тёмных стальных стоек и двутавра-моста над столом; по мосту ездит головка (каретка, колонна, мотор, диск в
# кожухе); на столе — каменная плита с пропилами; пол из светлых блоков; синяя бочка с водой поднята на площадку
# левой стойки, шланг идёт к диску. Слева куча камня (stone_in), справа поддон блоков (out_pallet, 3 ступени).
# Рецепт виден: 40 досок (поддон, площадка бочки, настил-трап), 20 блоков (пол), 10 железа (портал, стол).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м), как у ур. 1. Фасад — юг (−Y). Высота 3,2 м (верх бочки).
# Круг качества 2026-12-06: K.hq (круглое 64: диск, кожух, моторы, бочка), блоки — фактура concrete_cinder,
# 32 сегмента напайки на диске, подвесной пульт с моста, лом у кучи, ведро со шламом.
# Тона: белая каменная пыль, светлые блоки пола / тёмный портал / синяя бочка.
# Подвижное («идёт работа»): bridge_head ездит по мосту вдоль X (±0,8 м), disc крутится (ось Y).
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/stonecutter_2/build_stonecutter_2.py                         (→ stonecutter_2.blend)
#   $T/brun.sh -f art/source/stonecutter_2/stonecutter_2.blend art/source/stonecutter_2/export_stonecutter_2.py   (→ art/export/stonecutter_2.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/stonecutter_2.glb cells=3x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/stonecutter_2.glb kind=building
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
K.PAL['block_l'] = ('concrete_cinder', '#C2BEB2', 0.3, 0.8, dict(under='#A8A294', fade='#D0CCC2'), {})
# бочка — полиэтилен (зерно полимера, без сколов краски: сколы на пластике давали рябь),
# диск пилы — ровная светлая сталь (пятна steel_dull при контрасте 1,8 делали его «каменным»)
K.PAL['barrel_pe'] = ('polymer_stippled', '#2F6DB5', 0.5, 0.2, dict(under='#2A5A92', fade='#4A86C8'), dict(contrast=0.8))
K.PAL['blade'] = ('steel_dull', '#B0B4B6', 0.15, 0.45, dict(under='#9A9C9C', fade='#C0C3C4'), dict(contrast=0.9))
B = K.Building('stonecutter_2', cells=(3, 2))
m = K.mats('steel', 'steel_l', 'graphite', 'blue', 'rubber', 'stone', 'block', 'block_l', 'old_h', 'plank',
           'lime', 'iron_c', 'enamel', 'dark', 'barrel_pe', 'blade')
rnd = random.Random(31)
B.node('Details')

# ---------- пол из блоков (плашмя, со швами) ----------
FX0, FX1, FY0, FY1 = -1.5, 1.42, -0.75, 1.05
fl = []
y = FY0
row = 0
while y < FY1 - 0.05:
    x = FX0 - (0.2 if row % 2 else 0.0)
    while x < FX1 - 0.05:
        a, b = max(x, FX0), min(x + 0.4, FX1)
        if b - a > 0.08:
            fl.append(K.box((b - a - 0.015, 0.185, 0.07 + rnd.uniform(-0.008, 0.008)), ((a + b) / 2, y + 0.1, 0.035)))
        x += 0.4
    y += 0.2
    row += 1
B.add('floor', K.merge(*fl), m['block_l'])
# белая пыль-шлам на полу под столом
B.add('slurry', K.merge(K.box((1.7, 0.95, 0.02), (0.05, 0.12, 0.08), r=0.01),
                        K.box((0.6, 0.5, 0.02), (0.55, -0.45, 0.075), r=0.01)), m['lime'], 'Details')

# ---------- стол на стальной раме, каменная плита ----------
TX, TY0, TY1, TZ = 0.95, -0.35, 0.6, 0.86
legs = []
for x in (-TX + 0.06, TX - 0.06):
    for yy in (TY0 + 0.06, TY1 - 0.06):
        legs.append(K.box((0.08, 0.08, TZ - 0.07), (x, yy, 0.07 + (TZ - 0.07) / 2)))
    legs.append(K.box((0.06, TY1 - TY0 - 0.1, 0.06), (x, (TY0 + TY1) / 2, 0.35)))
legs.append(K.box((2 * TX - 0.1, 0.06, 0.06), (0, TY1 - 0.06, 0.35)))
B.add('table_frame', K.merge(*legs), m['iron_c'])
B.add('table_top', K.merge(K.box((2 * TX, TY1 - TY0, 0.06), (0, (TY0 + TY1) / 2, TZ - 0.03)),
                           K.box((2 * TX, 0.05, 0.1), (0, TY0 + 0.02, TZ - 0.01))), m['steel'])
# плита: два куска по обе стороны пропила и отрезанная полоса
SZ = TZ + 0.07
B.add('slab', K.merge(K.box((0.82, 0.72, 0.14), (-0.45, 0.12, SZ), r=0.02, rot=(0, 0, 1)),
                      K.box((0.56, 0.72, 0.14), (0.3, 0.12, SZ), r=0.02),
                      K.box((0.22, 0.7, 0.14), (0.75, 0.1, SZ), r=0.02, rot=(0, 0, -3))), m['stone'])

# ---------- портал: две стойки, мост-двутавр ----------
PX = 1.28
PY = 0.12
ZB0 = 2.4                         # низ моста
cols = []
for s in (-1, 1):
    x = s * PX
    cols.append(K.box((0.2, 0.26, ZB0), (x, PY, 0.07 + ZB0 / 2 - 0.035)))
    cols.append(K.box((0.44, 0.6, 0.06), (x, PY, 0.1)))
    cols.append(K.beam((x, PY - 0.28, 0.12), (x, PY - 0.08, 0.9), 0.07, 0.07))     # подкосы
    cols.append(K.beam((x, PY + 0.28, 0.12), (x, PY + 0.08, 0.9), 0.07, 0.07))
B.add('columns', K.merge(*cols), m['iron_c'])
bridge = K.merge(K.box((2 * PX + 0.36, 0.26, 0.04), (0, PY, ZB0 + 0.02)),
                 K.box((2 * PX + 0.36, 0.05, 0.26), (0, PY, ZB0 + 0.17)),
                 K.box((2 * PX + 0.36, 0.26, 0.04), (0, PY, ZB0 + 0.32)))
B.add('bridge', bridge, m['steel'])
# привод хода головки: мотор на правом конце моста и цепь
B.add('bridge_motor', K.merge(K.cyl((PX + 0.05, PY - 0.2, ZB0 + 0.17), (PX + 0.05, PY - 0.45, ZB0 + 0.17), 0.11, 12),
                              K.box((0.2, 0.16, 0.2), (PX + 0.05, PY - 0.2, ZB0 + 0.17))), m['enamel'])

# ---------- головка (bridge_head) и диск (disc) ----------
HX = -0.1
B.node('bridge_head', (HX, PY, ZB0))
B.add('head_carriage', K.merge(K.box((0.42, 0.42, 0.42), (HX, PY, ZB0 + 0.17), r=0.03)), m['graphite'],
      'bridge_head')
B.add('head_column', K.merge(K.box((0.16, 0.16, 1.05), (HX, PY - 0.06, ZB0 - 0.52), r=0.015)), m['steel_l'],
      'bridge_head')
DY = PY - 0.22
DZ = SZ + 0.2
DR = 0.42
B.add('head_motor', K.merge(K.cyl((HX, PY + 0.02, DZ + 0.22), (HX, PY + 0.4, DZ + 0.22), 0.15, 14),
                            K.box((0.3, 0.2, 0.32), (HX, PY - 0.05, DZ + 0.3), r=0.03)), m['enamel'], 'bridge_head')
# кожух диска — полукруг сверху (ось Y)
hood = geo.bm_lathe([(0.0, -0.06), (DR + 0.06, -0.06), (DR + 0.06, 0.06), (0.0, 0.06)], seg=20, axis='Y')
for v in hood.verts:
    if v.co.z < -0.02:
        v.co.z = -0.02 + (v.co.z + 0.02) * 0.05
geo.move(hood, Vector((HX, DY - 0.03, DZ)))
B.add('disc_guard', hood, m['steel_l'], 'bridge_head')
B.node('disc', (HX, DY - 0.1, DZ), parent='bridge_head')
teeth = []
for k in range(32):
    a = 2 * math.pi * k / 32
    teeth.append(K.box((0.06, 0.016, 0.03), (HX + (DR + 0.005) * math.cos(a), DY - 0.1, DZ + (DR + 0.005) * math.sin(a)),
                       rot=(0, -math.degrees(a), 0)))
B.add('disc', K.merge(K.disc((HX, DY - 0.1, DZ), DR, 0.012, 'Y', 24), K.disc((HX, DY - 0.1, DZ), 0.09, 0.05, 'Y', 12),
                      *teeth), m['blade'], 'disc', smooth=True)
# пульт управления на кабеле с моста (жёлтый корпус, две кнопки) — у оператора
B.add('pendant_cable', K.cyl((HX + 0.35, PY - 0.14, ZB0), (HX + 0.35, PY - 0.42, 1.3), 0.008), m['rubber'], 'bridge_head',
      smooth=True)
B.add('pendant', K.box((0.09, 0.07, 0.22), (HX + 0.35, PY - 0.43, 1.2), r=0.015), m['graphite'], 'bridge_head')
B.add('pendant_btns', K.merge(*[K.disc((HX + 0.35, PY - 0.47, 1.2 + dz), 0.018, 0.015, 'Y') for dz in (-0.05, 0.04)]),
      m['blue'], 'bridge_head', smooth=True)

# ---------- синяя бочка с водой на площадке левой стойки ----------
BX, BY, BZ = -PX - 0.42, PY + 0.15, 2.18
B.add('barrel_deck', K.merge(K.box((0.7, 0.7, 0.05), (BX + 0.12, BY, BZ - 0.03)),
                             K.beam((-PX - 0.1, BY - 0.3, BZ - 0.06), (BX - 0.15, BY - 0.3, BZ - 0.06), 0.06),
                             K.beam((-PX - 0.1, BY + 0.3, BZ - 0.06), (BX - 0.15, BY + 0.3, BZ - 0.06), 0.06),
                             K.beam((-PX - 0.1, BY - 0.3, BZ - 0.75), (BX - 0.15, BY - 0.3, BZ - 0.08), 0.05),
                             K.beam((-PX - 0.1, BY + 0.3, BZ - 0.75), (BX - 0.15, BY + 0.3, BZ - 0.08), 0.05)),
      m['plank'])
brl = geo.bm_lathe([(0.0, 0.0), (0.26, 0.0), (0.29, 0.1), (0.3, 0.45), (0.29, 0.8), (0.26, 0.9), (0.2, 0.92),
                    (0.0, 0.92)], seg=18)
geo.move(brl, Vector((BX + 0.05, BY, BZ)))
B.add('barrel', brl, m['barrel_pe'], smooth=True)
B.add('barrel_bands', K.merge(K.cyl((BX + 0.05, BY, BZ + 0.3), (BX + 0.05, BY, BZ + 0.34), 0.305, 18),
                              K.cyl((BX + 0.05, BY, BZ + 0.6), (BX + 0.05, BY, BZ + 0.64), 0.305, 18)), m['blue'], 'Details')
# шланг: из бочки — вдоль моста — вниз по колонне головки к кожуху
B.add('hose', K.tube([(BX + 0.3, BY - 0.15, BZ + 0.1), (-PX + 0.05, PY - 0.2, BZ + 0.1), (-0.6, PY - 0.2, ZB0 - 0.05),
                      (HX - 0.15, PY - 0.15, ZB0 - 0.2), (HX - 0.13, PY - 0.17, DZ + 0.5), (HX - 0.12, DY - 0.05, DZ + DR + 0.05)],
                     0.028, 6), m['rubber'], 'Details')

# ---------- куча камня слева (stone_in) ----------
SX0 = -1.72
st = []
for k in range(9):
    r = rnd.uniform(0.13, 0.2)
    b_ = geo.bm_ico(r, 2, squash=0.75)
    ang = rnd.uniform(0, 6.28)
    rr = rnd.uniform(0.0, 0.32)
    geo.move(b_, Vector((SX0 + rr * math.cos(ang), -0.95 + rr * math.sin(ang) * 0.9, r * 0.6 + (0.18 if rr < 0.15 else 0))))
    st.append(b_)
B.add('stone_pile', K.merge(*st), m['stone'])
# лом-монтировка у кучи и ведро со шламом у стола
B.add('crowbar', K.tube([(SX0 + 0.45, -1.25, 0.02), (SX0 + 0.5, -1.15, 0.9), (SX0 + 0.44, -1.1, 0.97)], 0.016),
      m['steel'], smooth=True)
bk = geo.bm_lathe([(0.0, 0.0), (0.12, 0.0), (0.15, 0.27), (0.16, 0.28), (0.14, 0.28), (0.0, 0.22)], seg=64,
                  mats=[0, 0, 0, 0, 1])
geo.move(bk, Vector((TX + 0.2, TY0 - 0.3, 0.07)))
B.add('bucket', bk, [m['enamel'], m['lime']], smooth=True)

# ---------- поддон блоков справа (out_pallet, 3 ступени) ----------
QX, QY = 1.82, -0.6
pal = [K.box((0.66, 0.1, 0.03), (QX, QY - 0.4 + i * 0.2, 0.125)) for i in range(5)]
pal += [K.box((0.1, 0.92, 0.09), (QX + dx, QY, 0.065)) for dx in (-0.27, 0.0, 0.27)]
pal += [K.box((0.66, 0.1, 0.02), (QX, QY + dy, 0.01)) for dy in (-0.4, 0.4)]
B.add('pallet', K.merge(*pal), m['old_h'])
B.node('out_pallet', (QX, QY, 0.14))
for s in range(3):
    nd = 'out_pallet_%d' % (s + 1)
    z = 0.14 + s * 0.2
    B.node(nd, (QX, QY, z), parent='out_pallet')
    bl = [K.box((0.3, 0.19, 0.19), (QX + dx, QY + dy, z + 0.095), r=0.01, rot=(0, 0, rnd.uniform(-2, 2)))
          for dx in (-0.16, 0.16) for dy in (-0.3, 0.0, 0.3)]
    B.add(nd, K.merge(*bl), m['block_l'], nd)

# ---------- пустышки ----------
B.empty('use', (-0.95, -1.2, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.1, 3.6))
B.empty('ready', (0.75, -1.05, 2.0))
B.empty('stone_in', (SX0, -0.95, 0.5))
B.empty('fx_dust', (HX - 0.25, DY - 0.1, SZ + 0.1))
B.empty('fx_water', (HX - 0.12, DY - 0.05, DZ + DR + 0.05))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'stonecutter_2.blend'))

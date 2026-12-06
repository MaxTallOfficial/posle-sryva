# Верстак ур. 2 — workbench_2 (Каталог 2.2, таблица уровней; ТЗ 7.5): тот же столярный верстак с синими тисками,
# но к нему пристроена задняя стенка из светлых блоков по грудь с полками, справа — найденный напольный
# сверлильный станок (колонна, голова с кожухом ремня, мотор сзади, трёхрогий штурвальчик подачи), над столом —
# лампочка на проводе. Навес — выгоревший профлист (решение 2026-12-05), передний край 2,8 м.
# Рецепт виден: 30 досок (столешница, полки), 20 блоков (стенка), 10 железа (сверлилка, уголки полок).
# Площадка 3 × 2,5 м → 2 × 2 клетки (3 × 3 м), как у ур. 1. Фасад — юг (−Y).
# Тона: светлые блоки и столешница / тёмная колонна станка, старые столбы / синие тиски; ночью тёплая лампа.
# Круг качества 2026-12-06: K.hq (круглое 64: колонна, шпиндель, патрон, мотор, винт тисков, лампа), профлист
# навеса — рёбрами геометрии с шайбами на прогонах, моток проволоки, фактуры жести и картона с рисунком.
# Подвижное («идёт работа»): drill_spindle крутится, drill_lever (штурвальчик) поворачивается, винт тисков vise;
# lamp горит (материал WB2Lamp), пока идёт крафт; workpiece — заготовка в тисках (видна во время крафта).
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/workbench_2/build_workbench_2.py                         (→ workbench_2.blend)
#   $T/brun.sh -f art/source/workbench_2/workbench_2.blend art/source/workbench_2/export_workbench_2.py   (→ art/export/workbench_2.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/workbench_2.glb cells=2x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/workbench_2.glb kind=building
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
B = K.Building('workbench_2', cells=(2, 2))
m = K.mats('plank', 'plank_v', 'old', 'old_h', 'dark', 'steel', 'steel_l', 'blue', 'rubber', 'graphite', 'corr',
           'block_l', 'iron_c', 'enamel', 'tin', 'cardboard', 'brass', 'rust')
m['lamp'] = K.mat('enamel', name='WB2Lamp', emit=('#FFC36B', 3.0))
rnd = random.Random(12)
B.node('Details')

# ---------- столешница и ноги ----------
TZ, TT = 0.90, 0.08
TX0, TX1, TY0, TY1 = -1.25, 0.55, -0.50, 0.16
boards = []
nb = 4
for i in range(nb):
    w = (TY1 - TY0) / nb
    y = TY0 + w / 2 + i * w
    boards.append(K.box(((TX1 - TX0) + rnd.uniform(-0.03, 0.03), w - 0.008, TT), ((TX0 + TX1) / 2, y, TZ - TT / 2),
                        r=0.008))
B.add('table_top', K.merge(*boards), m['plank'])
legs = []
for x in (TX0 + 0.1, TX1 - 0.1):
    for y in (TY0 + 0.08, TY1 - 0.08):
        legs.append(K.beam((x, y, 0), (x, y, TZ - TT), 0.11, r=0.01))
    legs.append(K.beam((x, TY0 + 0.08, 0.22), (x, TY1 - 0.08, 0.22), 0.07))
legs.append(K.beam((TX0 + 0.1, TY1 - 0.08, 0.22), (TX1 - 0.1, TY1 - 0.08, 0.22), 0.07))
legs.append(K.beam((TX0 + 0.1, TY0 + 0.08, TZ - TT - 0.06), (TX1 - 0.1, TY0 + 0.08, TZ - TT - 0.06), 0.06, 0.1))
B.add('table_legs', K.merge(*legs), m['old'])
# нижняя полка: доски на перекладинах, на ней ящик с обрезками
B.add('low_shelf', K.merge(*[K.box((TX1 - TX0 - 0.26, 0.15, 0.03), ((TX0 + TX1) / 2, TY0 + 0.15 + i * 0.17, 0.27))
                             for i in range(3)]), m['plank_v'])
B.add('scrap_box', K.box((0.42, 0.3, 0.2), (-0.75, -0.1, 0.39), r=0.01, rot=(0, 0, 4)), m['cardboard'])

# ---------- синие тиски (vise: винт и вороток крутятся) ----------
VX, VY = 0.22, TY0
B.add('vise_body', K.merge(K.box((0.2, 0.3, 0.1), (VX, VY + 0.1, TZ + 0.05), r=0.015),          # основание
                           K.box((0.26, 0.08, 0.17), (VX, VY + 0.02, TZ + 0.13), r=0.02),        # неподвижная губка
                           K.box((0.26, 0.08, 0.17), (VX, VY - 0.13, TZ + 0.13), r=0.02),        # подвижная губка
                           K.box((0.12, 0.2, 0.07), (VX, VY - 0.05, TZ + 0.06), r=0.01)), m['blue'])
B.node('vise', (VX, VY - 0.2, TZ + 0.11))
B.add('vise_screw', K.merge(K.cyl((VX, VY - 0.17, TZ + 0.11), (VX, VY - 0.27, TZ + 0.11), 0.022, 8),
                            K.cyl((VX - 0.16, VY - 0.27, TZ + 0.11), (VX + 0.16, VY - 0.27, TZ + 0.11), 0.014, 6),
                            K.disc((VX - 0.17, VY - 0.27, TZ + 0.11), 0.026, 0.03, 'X', 8),
                            K.disc((VX + 0.17, VY - 0.27, TZ + 0.11), 0.026, 0.03, 'X', 8)), m['steel'], 'vise')
B.node('workpiece', (VX, VY - 0.055, TZ + 0.2))
B.add('workpiece', K.box((0.42, 0.035, 0.06), (VX, VY - 0.055, TZ + 0.24)), m['rust'], 'workpiece')

# ---------- задняя стенка из блоков по грудь, полки ----------
WY = 0.44
WX0, WX1 = -1.42, 1.42
B.add('block_wall', KP.block_wall(WX0, WX1, WY, 0.0, 7, bl=0.4, bh=0.2, t=0.2, seed=3), m['block_l'])
# верх стенки — доска-полка с выносом вперёд
B.add('wall_cap', K.box((WX1 - WX0 + 0.06, 0.32, 0.04), ((WX0 + WX1) / 2, WY - 0.05, 1.42), r=0.006), m['plank'])
# полка на стальных уголках на лицевой стороне стенки, над столом
SH_Z = 1.17
B.add('shelf', K.box((1.3, 0.2, 0.035), (-0.45, WY - 0.2, SH_Z), r=0.005), m['plank'])
B.add('shelf_brackets', K.merge(*[K.merge(K.box((0.03, 0.18, 0.02), (x, WY - 0.19, SH_Z - 0.03)),
                                          K.beam((x, WY - 0.11, SH_Z - 0.22), (x, WY - 0.27, SH_Z - 0.04), 0.025, 0.02))
                                  for x in (-0.98, 0.08)]), m['steel'])
items = []
for k, (x, r, h) in enumerate(((-1.0, 0.055, 0.14), (-0.86, 0.05, 0.11), (-0.73, 0.06, 0.15))):
    items.append(KP.jar((x, WY - 0.2, SH_Z + 0.018), r, h, 10))
B.add('shelf_jars', K.merge(*items), m['tin'], 'Details')
B.add('shelf_boxes', K.merge(K.box((0.24, 0.16, 0.12), (-0.38, WY - 0.2, SH_Z + 0.078), rot=(0, 0, -3)),
                             K.box((0.18, 0.15, 0.09), (-0.12, WY - 0.2, SH_Z + 0.063), rot=(0, 0, 5))),
      m['cardboard'], 'Details')
# на верхней доске стенки: банки с краской и рулон проволоки
B.add('cap_items', K.merge(KP.jar((-1.18, WY - 0.06, 1.44), 0.09, 0.18, 12), KP.jar((-0.98, WY - 0.04, 1.44), 0.07, 0.13, 10)),
      m['blue'], 'Details')
coil = K.HQ['raw_torus'](0.1, 0.03, seg=64, rseg=8)
geo.move(coil, Vector((0.42, WY - 0.06, 1.47)))
B.add('wire_coil', coil, m['brass'], 'Details', smooth=True)

# ---------- навес из выгоревшего профлиста на старых столбах ----------
RX0, RX1 = -1.48, 0.86
RF, RB = -0.80, 0.86                 # перёд и зад листа по Y
ZF, ZB = 2.80, 2.42


def roof_z(y):
    return ZF + (y - RF) * (ZB - ZF) / (RB - RF)


posts = []
PF, PB = -0.66, 0.68
for x in (-1.36, 0.72):
    posts.append(K.beam((x, PF, 0), (x, PF, roof_z(PF) - 0.12), 0.12, r=0.01))
    posts.append(K.beam((x, PB, 0), (x, PB, roof_z(PB) - 0.12), 0.12, r=0.01))
B.add('posts', K.merge(*posts), m['old'])
B.add('purlins', K.merge(K.beam((RX0 + 0.02, PF, roof_z(PF) - 0.07), (RX1 - 0.02, PF, roof_z(PF) - 0.07), 0.1, 0.1),
                         K.beam((RX0 + 0.02, PB, roof_z(PB) - 0.07), (RX1 - 0.02, PB, roof_z(PB) - 0.07), 0.1, 0.1),
                         K.beam((-0.32, PF - 0.05, roof_z(PF - 0.05) - 0.06),
                                (-0.32, PB + 0.05, roof_z(PB + 0.05) - 0.06), 0.08, 0.08)), m['old_h'])
B.add('braces', K.merge(*[K.beam((x, PF, roof_z(PF) - 0.7), (x + s * 0.45, PF, roof_z(PF) - 0.14), 0.06, 0.06)
                          for x, s in ((-1.36, 1), (0.72, -1))]), m['old'])
# профлист: два листа внахлёст, рёбра — геометрия (волна 0,15 м, высота 3 см)
a_ = math.atan2(ZB - ZF, RB - RF)
L = math.hypot(RB - RF, ZF - ZB)
sheets = [K.corrugated(1.25, L, Matrix.Translation((RX0 + 0.6, RF, ZF + 0.01)) @ Matrix.Rotation(a_, 4, 'X'),
                       period=0.15, height=0.03),
          K.corrugated(1.25, L + 0.02, Matrix.Translation((RX1 - 0.6, RF - 0.01, ZF + 0.035)) @ Matrix.Rotation(a_, 4, 'X'),
                       period=0.15, height=0.03)]
B.add('roof', K.merge(*sheets), m['corr'])
# прижимные шайбы-«пятаки» на гребнях вдоль прогонов (мелочь — в Details)
B.add('roof_washers', K.merge(*[K.HQ['raw_disc']((x, y, roof_z(y) + 0.06), 0.02, 0.01, 'Z', 16)   # шайбы Ø 4 см: 16
                                for x in (-1.3, -0.9, -0.5, -0.1, 0.3, 0.7) for y in (PF, PB)]), m['steel'], 'Details',
      smooth=True)

# ---------- лампочка на проводе (lamp: качается, светится при крафте) ----------
LX, LY = -0.45, -0.18
LZ0 = roof_z(LY) - 0.03
B.node('lamp', (LX, LY, LZ0))
B.add('lamp_wire', K.cyl((LX, LY, LZ0), (LX, LY, 2.02), 0.008, 4), m['rubber'], 'lamp')
shade = geo.bm_lathe([(0.03, 0.0), (0.16, -0.07), (0.17, -0.09), (0.15, -0.09), (0.0, -0.01)], seg=12)
geo.move(shade, Vector((LX, LY, 1.97)))
B.add('lamp_socket', K.merge(K.cyl((LX, LY, 2.04), (LX, LY, 1.94), 0.03, 8), shade), m['enamel'], 'lamp')
bulb = geo.bm_ico(0.055, 2)
geo.move(bulb, Vector((LX, LY, 1.88)))
B.add('lamp_bulb', bulb, m['lamp'], 'lamp', smooth=True)
# провод лампы — вдоль прогона к столбу и вниз в землю
B.add('lamp_cable', K.tube([(LX, LY, LZ0), (LX, PF + 0.06, roof_z(PF) - 0.14), (0.66, PF + 0.06, roof_z(PF) - 0.14),
                            (0.66, PF + 0.06, 0.02)], 0.009, 4), m['rubber'], 'Details')

# ---------- сверлильный станок (колонна, голова, мотор, штурвальчик подачи) ----------
DX, DY = 1.04, 0.06                  # ось колонны (стенка — за станком)
B.add('drill_base', K.merge(K.box((0.48, 0.62, 0.08), (DX, DY - 0.12, 0.04), r=0.02),
                            K.box((0.3, 0.3, 0.05), (DX, DY - 0.24, 0.1), r=0.01)), m['iron_c'])
B.add('drill_column', K.cyl((DX, DY, 0.08), (DX, DY, 1.98), 0.065, 12), m['iron_c'])
# стол станка на кронштейне
B.add('drill_table', K.merge(K.disc((DX, DY - 0.3, 0.96), 0.2, 0.05, 'Z', 16),
                             K.box((0.1, 0.32, 0.08), (DX, DY - 0.15, 0.93)),
                             K.cyl((DX, DY, 0.9), (DX, DY, 1.0), 0.09, 12)), m['iron_c'])
# голова: литой корпус, сверху кожух ремня (скругл.), мотор сзади
HY = DY - 0.2
B.add('drill_head', K.merge(K.box((0.3, 0.46, 0.34), (DX, HY + 0.05, 1.72), r=0.05),
                            K.cyl((DX, DY, 1.55), (DX, DY, 1.9), 0.1, 12)), m['graphite'])
B.add('drill_guard', K.merge(K.box((0.34, 0.72, 0.16), (DX, DY - 0.08, 2.0), r=0.07)), m['steel_l'])
B.add('drill_motor', K.merge(K.cyl((DX, DY + 0.27, 1.58), (DX, DY + 0.27, 1.92), 0.12, 14),
                             K.box((0.16, 0.12, 0.1), (DX, DY + 0.16, 1.8))), m['enamel'])
B.add('drill_quill', K.cyl((DX, HY - 0.06, 1.55), (DX, HY - 0.06, 1.42), 0.045, 10), m['steel_l'])
B.node('drill_spindle', (DX, HY - 0.06, 1.42))
chuck = geo.bm_lathe([(0.0, 1.20), (0.012, 1.20), (0.012, 1.31), (0.03, 1.31), (0.045, 1.36), (0.045, 1.42),
                      (0.0, 1.42)], seg=10)
geo.move(chuck, Vector((DX, HY - 0.06, 0)))
B.add('drill_chuck', chuck, m['steel'], 'drill_spindle')
# штурвальчик подачи: три рукоятки с шарами на правом боку головы, ось по X
B.node('drill_lever', (DX + 0.17, HY + 0.05, 1.68))
arms = [K.cyl((DX + 0.16, HY + 0.05, 1.68), (DX + 0.24, HY + 0.05, 1.68), 0.035, 10)]
for k in range(3):
    a = math.radians(90 + 120 * k)
    e = Vector((DX + 0.25, HY + 0.05 + 0.24 * math.cos(a), 1.68 + 0.24 * math.sin(a)))
    arms.append(K.cyl((DX + 0.24, HY + 0.05, 1.68), tuple(e), 0.014, 6))
    b_ = geo.bm_ico(0.034, 1)
    geo.move(b_, e)
    arms.append(b_)
B.add('drill_lever', K.merge(*arms), m['steel_l'], 'drill_lever')
B.add('drill_switch', K.box((0.05, 0.06, 0.04), (DX + 0.15, HY - 0.15, 1.62)), m['blue'], 'Details')   # кнопка «пуск»
B.add('drill_cable', K.tube([(DX, DY + 0.38, 1.7), (DX + 0.05, DY + 0.46, 1.2), (DX + 0.12, DY + 0.42, 0.3),
                             (DX + 0.2, DY + 0.3, 0.02)], 0.012, 5), m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (0.78, -1.08, 0), K.FACE_N)
B.empty('bubble', (-0.3, 0.0, 3.25))
B.empty('ready', (-0.55, -1.08, 2.05))
B.empty('out_top', (-0.95, -0.2, TZ))
B.empty('out_top_2', (-0.42, -0.24, TZ))
B.empty('fx_work', (VX, VY - 0.055, TZ + 0.28))
B.empty('fx_drill', (DX, HY - 0.06, 1.02))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'workbench_2.blend'))

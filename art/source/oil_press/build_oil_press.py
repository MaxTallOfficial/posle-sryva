# Маслобойня — oil_press (Каталог 2.3): винтовой пресс. Светлая дощатая П-рама из толстого бруса на промасленных
# лежнях; в центре — открытый пустой дощатый ящик на четырёх ножках с решётчатым дном, под ним мелкий железный
# поддон; сквозь верхнюю балку идёт тёмный железный винт с толстой дощатой плитой (уши плиты — в прорезях стоек),
# на балке — колесо-гайка со спицами; моторчик на балке крутит колесо через цепь; из правого борта поддона две
# прямые медные трубки под уклон к низкой пустой полке (бутыли, мешки, бидоны и стеллаж — в запретах).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м). Фасад — юг (−Y). Высота 2,7 м (верх винта).
# Тона: светлая рама / тёмный железный винт и колесо / медные трубки.
# Износ «рабочее»: лежни и низ стоек тёмные, промасленные.
# Подвижное («идёт работа»): screw — винт с плитой опускается на 0,25 без вращения; wheel — колесо-гайка крутится
# на месте (отдельный узел на base); drip — капля из трубки (эффект игры).
#
# Приёмка 2026-12-12: убраны мешки, бутыли, бидоны, стеллаж; справа низкая пустая полка под концом трубки.
# Повторная 2026-12-13: бочка заменена ящиком (в forbid «barrels»), трубки по настилу — прямыми под уклон.
# Пересборка с выгрузкой и значком: art/source/tripo/oil_press_fix.py
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/oil_press/build_oil_press.py                         (→ oil_press.blend)
#   $T/brun.sh -f art/source/oil_press/oil_press.blend art/source/oil_press/export_oil_press.py   (→ art/export/oil_press.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/oil_press.glb cells=3x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/oil_press.glb kind=building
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
B = K.Building('oil_press', cells=(3, 2))
m = K.mats('plank', 'plank_v', 'old', 'old_h', 'dark', 'iron_c', 'steel', 'steel_l', 'copper', 'enamel', 'graphite',
           'burlap', 'oil', 'glass_c', 'rubber', 'coal', 'walnut', 'rope', 'tin')
rnd = random.Random(61)
B.node('Details')

PX, PY = -0.65, 0.12                   # ось винта
UX = 0.9                               # полуразнос стоек
BZ0, BZ1 = 2.0, 2.3                    # верхняя балка

# ---------- лежни и помост ----------
B.add('sills', K.merge(*[K.beam((PX - 1.3, PY + dy, 0.09), (PX + 1.3, PY + dy, 0.09), 0.24, 0.18) for dy in (-0.92, 0.0, 0.92)]), m['dark'])
B.add('deck', K.merge(*[K.box((2.5, 0.205, 0.06), (PX, PY - 1.05 + k * 0.21, 0.21)) for k in range(11)]), m['old_h'])

# ---------- П-рама: стойки и верхняя балка, подкосы ----------
fr = []
for s in (-1, 1):
    fr.append(K.beam((PX + s * UX, PY, 0.18), (PX + s * UX, PY, BZ1 + 0.06), 0.3, r=0.02))
    fr.append(K.beam((PX + s * (UX + 0.34), PY, 0.18), (PX + s * UX, PY, 0.95), 0.12, 0.14))
fr.append(K.beam((PX - UX - 0.28, PY, (BZ0 + BZ1) / 2), (PX + UX + 0.28, PY, (BZ0 + BZ1) / 2), 0.36, BZ1 - BZ0, r=0.02))
fr.append(K.beam((PX - UX, PY, BZ0 - 0.4), (PX - UX + 0.35, PY, BZ0 - 0.02), 0.09, 0.1))
fr.append(K.beam((PX + UX, PY, BZ0 - 0.4), (PX + UX - 0.35, PY, BZ0 - 0.02), 0.09, 0.1))
B.add('frame', K.merge(*fr), m['plank_v'])
B.add('frame_feet', K.merge(*[K.box((0.34, 0.34, 0.3), (PX + s * UX, PY, 0.33)) for s in (-1, 1)]), m['dark'])
# стальные накладки-пластины на стыках балки
B.add('plates', K.merge(*[K.box((0.38, 0.29, 0.02), (PX + s * UX, PY - 0.18 + 0.135, (BZ0 + BZ1) / 2)) for s in (-1, 1)],
                        K.box((0.3, 0.4, 0.06), (PX, PY, BZ1 + 0.03))), m['iron_c'])

# ---------- короб пресса на ножках и поддон под ним (повторная приёмка 2026-12-13: вместо бочки — ящик) ----------
BW, BD = 1.06, 0.94                    # короб по осям ножек-углов
BB, BT = 0.74, 1.12                    # дно и верх короба (верх — по пояс)
DECK = 0.24                            # верх помоста
corners = [(PX + sx * BW / 2, PY + sy * BD / 2) for sx in (-1, 1) for sy in (-1, 1)]
B.add('box_legs', K.merge(*[K.box((0.1, 0.1, BT - DECK), (x, y, (BT + DECK) / 2), r=0.012) for x, y in corners]), m['walnut'])
walls = []
for k in range(2):                     # по две доски на стенку, щель между ними
    z = BB + 0.095 + k * 0.19
    walls += [K.box((BW - 0.08, 0.05, 0.178), (PX, PY + s_ * BD / 2, z), r=0.01) for s_ in (-1, 1)]
    walls += [K.box((0.05, BD - 0.08, 0.178), (PX + s_ * BW / 2, PY, z), r=0.01) for s_ in (-1, 1)]
B.add('box_walls', K.merge(*walls), m['plank'])
B.add('box_floor', K.merge(*[K.box((0.11, BD - 0.06, 0.04), (PX - 0.4 + k * 0.16, PY, BB + 0.02)) for k in range(6)]), m['old_h'])
B.add('box_iron', K.merge(*[K.box((0.13, 0.13, 0.05), (x, y, z), r=0.006) for x, y in corners for z in (BB + 0.05, BT - 0.04)]), m['iron_c'])
# мелкий железный поддон под решётчатым дном: дно и четыре борта, пустой; лежит на двух брусках между ножками
TW, TD, TZ = 1.0, 0.88, 0.54
B.add('tray', K.merge(K.box((TW, TD, 0.02), (PX, PY, TZ)),
                      *[K.box((TW, 0.025, 0.08), (PX, PY + s_ * TD / 2, TZ + 0.04), r=0.006) for s_ in (-1, 1)],
                      *[K.box((0.025, TD, 0.08), (PX + s_ * TW / 2, PY, TZ + 0.04), r=0.006) for s_ in (-1, 1)]), m['steel'])
B.add('tray_rails', K.merge(*[K.box((BW, 0.07, 0.07), (PX, PY + s_ * 0.3, TZ - 0.05)) for s_ in (-1, 1)],
                            *[K.box((0.07, BD, 0.07), (PX + s_ * BW / 2, PY, TZ - 0.05)) for s_ in (-1, 1)]), m['walnut'])

# ---------- прорези стоек для ушей плиты ----------
B.add('slots', K.merge(*[K.box((0.012, 0.09, 1.0), (PX + s_ * (UX - 0.156), PY, 1.38)) for s_ in (-1, 1)]), m['graphite'], 'Details')

# ---------- винт с прижимной плитой (screw) и колесо-гайка на балке (wheel) ----------
PZ0, PT = 1.22, 0.14                   # низ и толщина плиты; ход вниз 0,25 — плита входит в короб
SCT = 2.60                             # верх винта = высота вещи по записи
B.node('screw', (PX, PY, BZ1))
B.add('screw_rod', K.merge(K.cyl((PX, PY, PZ0 + PT), (PX, PY, SCT), 0.09, 10),
                           K.cyl((PX, PY, PZ0 + PT), (PX, PY, PZ0 + PT + 0.09), 0.16, 12),
                           IT.bm_helix(PZ0 + PT + 0.08, SCT - 0.04, 0.095, 0.12, 0.026, seg=4, ppt=10, cx=PX, cy=PY)),
      m['iron_c'], 'screw')
B.add('press_plate', K.merge(*[K.box((0.9, 0.195, PT), (PX, PY - 0.3 + k * 0.2, PZ0 + PT / 2), r=0.012) for k in range(4)]),
      m['walnut'], 'screw')
B.add('press_iron', K.merge(*[K.box((0.93, 0.025, 0.07), (PX, PY + s_ * 0.405, PZ0 + PT / 2)) for s_ in (-1, 1)],
                            *[K.box((0.025, 0.82, 0.07), (PX + s_ * 0.455, PY, PZ0 + PT / 2)) for s_ in (-1, 1)],
                            *[K.box((0.29, 0.08, 0.09), (PX + s_ * 0.6, PY, PZ0 + PT / 2), r=0.01) for s_ in (-1, 1)],
                            *[K.cyl((PX + s_ * 0.66, PY - 0.075, PZ0 + PT / 2), (PX + s_ * 0.66, PY + 0.075, PZ0 + PT / 2), 0.035, 10)
                              for s_ in (-1, 1)]), m['iron_c'], 'screw')
WZ = 2.47
B.node('wheel', (PX, PY, WZ))          # гайка: крутится на балке, вниз с винтом не уезжает
B.add('wheel', K.merge(KP.spoked_wheel((PX, PY, WZ), 0.68, 0.045, 6, axis='Z', seg=26, hub_r=0.15),
                       *[K.cyl((PX + 0.68 * math.cos(a), PY + 0.68 * math.sin(a), WZ),
                               (PX + 0.68 * math.cos(a), PY + 0.68 * math.sin(a), WZ + 0.12), 0.03, 6)
                         for a in (0.3, 0.3 + 2.094, 0.3 + 4.189)]), m['iron_c'], 'wheel')
B.add('wheel_sprocket', K.disc((PX, PY, WZ - 0.07), 0.15, 0.03, 'Z', 16), m['steel'], 'wheel')

# ---------- моторчик на балке и цепь к вороту ----------
MX = PX + UX + 0.05
B.add('motor', K.merge(K.cyl((MX, PY - 0.0, BZ1 + 0.05), (MX, PY, BZ1 + 0.3), 0.12, 14),
                       K.box((0.3, 0.26, 0.04), (MX, PY, BZ1 + 0.04))), m['enamel'])
B.add('motor_sprocket', K.merge(K.cyl((MX, PY, BZ1 + 0.3), (MX, PY, WZ - 0.05), 0.02, 6),
                                K.disc((MX, PY, WZ - 0.07), 0.07, 0.03, 'Z', 12)), m['steel'])
B.add('chain', K.merge(K.box((MX - PX, 0.02, 0.025), ((PX + MX) / 2 + 0.02, PY - 0.12, WZ - 0.07), rot=(0, 0, -4)),
                       K.box((MX - PX, 0.02, 0.025), ((PX + MX) / 2 + 0.02, PY + 0.12, WZ - 0.07), rot=(0, 0, 4))),
      m['graphite'], 'Details')
B.add('motor_cable', K.tube([(MX + 0.1, PY + 0.08, BZ1 + 0.15), (PX + UX + 0.12, PY + 0.1, BZ1 - 0.1),
                             (PX + UX + 0.12, PY + 0.12, 0.3), (PX + UX + 0.5, PY + 0.5, 0.02)], 0.012, 5),
      m['rubber'], 'Details')

# ---------- две прямые медные трубки из правого борта поддона, под уклон к полке ----------
SX, SY = 1.31, PY - 0.02
ZS = 0.10                              # верх полки
P0, P1 = (PX + TW / 2 - 0.02, TZ + 0.03), (SX - 0.22, 0.47)
B.add('copper_pipe', K.merge(*[K.tube([(P0[0], PY + dy, P0[1]), (P1[0], PY + dy, P1[1])], 0.035, 10) for dy in (-0.36, -0.24)]),
      m['copper'])
B.add('pipe_nuts', K.merge(*[K.cyl((PX + TW / 2, PY + dy, TZ + 0.029), (PX + TW / 2 + 0.05, PY + dy, TZ + 0.027), 0.052, 10)
                             for dy in (-0.36, -0.24)]), m['iron_c'], 'Details')

# ---------- низкая пустая полка справа (приёмка 2026-12-12: мешки, бутыли, бидоны и стеллаж — в запретах) ----------
B.add('shelf', K.merge(*[K.box((0.24, 2.2, 0.05), (SX + dx, SY, ZS - 0.025)) for dx in (-0.45, -0.2, 0.05, 0.3)],
                       *[K.box((0.9, 0.13, 0.05), (SX - 0.07, SY + dy, 0.025)) for dy in (-0.98, 0.98)]),
      m['plank'])
B.node('out_bottles', (SX, SY, ZS))                    # узлы готового остаются пустыми: геометрии нет
for s in range(3):
    B.node('out_bottles_%d' % (s + 1), (P1[0] if s == 0 else SX, PY - 0.3 + 0.5 * s, ZS), parent='out_bottles')

# ---------- пустышки ----------
B.empty('use', (PX - 0.4, -1.55, 0), K.FACE_N)
B.empty('bubble', (PX, PY, 3.15))
B.empty('ready', (SX - 0.1, SY - 0.6, 1.95))
B.empty('drip', (P1[0] + 0.01, PY - 0.3, P1[1] - 0.04))
B.empty('fill', (PX, PY, BT + 0.05))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'oil_press.blend'))

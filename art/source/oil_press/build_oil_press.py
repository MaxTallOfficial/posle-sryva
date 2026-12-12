# Маслобойня — oil_press (Каталог 2.3): винтовой пресс. Светлая дощатая П-рама из толстого бруса на промасленных
# лежнях; в центре — короб пресса (клеть из вертикальных реек на железных обручах) на поддоне-жёлобе; сквозь
# верхнюю балку идёт тёмный железный винт с нажимным диском, наверху — колесо-ворот со спицами; моторчик на
# балке крутит ворот через цепь; из жёлоба медная трубка выведена к низкой пустой полке справа (бутыли, мешки,
# бидоны и стеллаж — в запретах, убраны 2026-12-12).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м). Фасад — юг (−Y). Высота 2,6 м (колесо-ворот).
# Круг качества 2026-12-06: K.hq (круглое 64: винт, нажимной диск, ворот, поддон, бутыли, моторчик, трубка),
# клеть — орех wood_walnut, мешки — переплетение (два и открытый), обручи — плоские полосы 64, бидон у пресса;
# на полке по две бутыли на ступень (пробка — верхние полосы тела бутыли).
# Тона: светлая рама и мешки / тёмный железный винт и колесо / золотистое масло в бутылях.
# Износ «рабочее»: лежни и низ стоек тёмные, промасленные.
# Подвижное («идёт работа»): screw — винт с диском опускается и крутится (ось Z), wheel — колесо-ворот (дочерний
# узел винта, крутится вместе с ним); drip — капля из трубки (эффект игры).
#
# Приёмка 2026-12-12: убраны мешки, бутыли, бидоны, стеллаж; справа низкая пустая полка под концом трубки.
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

# ---------- жёлоб-поддон с носиком и короб-клеть ----------
TZ = 0.3
tray = geo.bm_lathe([(0.0, 0.0), (0.68, 0.0), (0.73, 0.1), (0.68, 0.1), (0.63, 0.03), (0.0, 0.03)], seg=22)
geo.move(tray, Vector((PX, PY, TZ - 0.05)))
B.add('tray', K.merge(tray, K.box((0.14, 0.3, 0.06), (PX, PY - 0.8, TZ + 0.0), rot=(-8, 0, 0))), m['steel'])
B.add('tray_oil', K.disc((PX, PY, TZ - 0.005), 0.63, 0.01, 'Z', 22), m['oil'])
CR, CZ0, CZ1 = 0.54, TZ, 1.15
slats = []
for k in range(20):
    a = 2 * math.pi * k / 20
    slats.append(K.box((0.11, 0.045, CZ1 - CZ0), (PX + CR * math.cos(a), PY + CR * math.sin(a), (CZ0 + CZ1) / 2),
                       rot=(0, 0, math.degrees(a) + 90)))
B.add('cage', K.merge(*slats), m['walnut'])
hoops = []
for z in (CZ0 + 0.12, CZ1 - 0.12):
    ri, ro, hh = CR + 0.005, CR + 0.03, 0.035                   # плоская полоса-обруч, сечение — прямоугольник
    t = K.HQ['raw_lathe']([(ri, -hh), (ro, -hh), (ro, hh), (ri, hh), (ri, -hh)], seg=64, cap0=False, cap1=False)
    geo.move(t, Vector((PX, PY, z)))
    hoops.append(t)
B.add('hoops', K.merge(*hoops), m['iron_c'])
# мезга внутри клети (видна сверху)
B.add('mash', K.disc((PX, PY, CZ1 - 0.2), CR - 0.02, 0.06, 'Z', 14), m['burlap'])

# ---------- винт с нажимным диском (screw) и колесо-ворот (wheel) ----------
B.node('screw', (PX, PY, BZ1))
B.add('screw_rod', K.merge(K.cyl((PX, PY, CZ1 - 0.08), (PX, PY, 2.55), 0.09, 10),
                           IT.bm_helix(CZ1 + 0.1, BZ0 - 0.02, 0.095, 0.12, 0.026, seg=4, ppt=10, cx=PX, cy=PY)),
      m['iron_c'], 'screw')
B.add('press_plate', K.merge(K.disc((PX, PY, CZ1 - 0.13), CR - 0.04, 0.08, 'Z', 16),
                             K.cyl((PX, PY, CZ1 - 0.1), (PX, PY, CZ1 + 0.02), 0.15, 10)), m['dark'], 'screw')
WZ = 2.47
B.node('wheel', (PX, PY, WZ), parent='screw')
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

# ---------- медные трубки из носика: концы над пустой низкой полкой ----------
SX, SY = 1.31, PY - 0.02
JX, JY = SX - 0.1, PY - 0.9
B.add('copper_pipe', K.merge(*[K.tube([(PX + dx, PY - 0.9, TZ - 0.02), (PX + dx, PY - 1.0 - dx * 0.6, 0.42), (PX + 0.75, PY - 1.04 - dx * 0.6, 0.52),
                                       (JX - 0.25, JY + dx, 0.52), (JX, JY + dx, 0.45)], 0.035, 8) for dx in (-0.06, 0.06)]), m['copper'])

# ---------- низкая пустая полка справа (приёмка 2026-12-12: мешки, бутыли, бидоны и стеллаж — в запретах) ----------
B.add('shelf', K.merge(*[K.box((0.24, 2.2, 0.06), (SX + dx, SY, 0.34)) for dx in (-0.45, -0.2, 0.05, 0.3)],
                       *[K.box((0.13, 0.13, 0.31), (SX + dx, SY + dy, 0.155)) for dx in (-0.5, 0.36) for dy in (-0.98, 0.98)],
                       *[K.box((0.9, 0.09, 0.09), (SX - 0.07, SY + dy, 0.265)) for dy in (-0.98, 0.98)]),
      m['plank'])
B.node('out_bottles', (SX, SY, 0.37))                  # узлы готового остаются пустыми: геометрии нет
for s in range(3):
    B.node('out_bottles_%d' % (s + 1), (SX, SY - 0.5 + 0.5 * s, 0.37), parent='out_bottles')

# ---------- пустышки ----------
B.empty('use', (PX - 0.4, -1.55, 0), K.FACE_N)
B.empty('bubble', (PX, PY, 3.15))
B.empty('ready', (SX - 0.1, SY - 0.6, 1.95))
B.empty('drip', (JX, JY, 0.45))
B.empty('fill', (PX, PY, CZ1 + 0.1))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'oil_press.blend'))

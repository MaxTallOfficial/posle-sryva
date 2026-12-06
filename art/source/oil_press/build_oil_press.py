# Маслобойня — oil_press (Каталог 2.3): винтовой пресс. Светлая дощатая П-рама из толстого бруса на промасленных
# лежнях; в центре — короб пресса (клеть из вертикальных реек на железных обручах) на поддоне-жёлобе; сквозь
# верхнюю балку идёт тёмный железный винт с нажимным диском, наверху — колесо-ворот со спицами; моторчик на
# балке крутит ворот через цепь; из жёлоба медная трубка сливает масло в бутыль; справа полка с бутылями
# золотистого масла (out_bottles, 3 ступени), слева мешки рапса (герой «загружает» — высыпает мешок в короб).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м). Фасад — юг (−Y). Высота 2,6 м (колесо-ворот).
# Круг качества 2026-12-06: K.hq (круглое 64: винт, нажимной диск, ворот, поддон, бутыли, моторчик, трубка),
# клеть — орех wood_walnut, мешки — переплетение (два и открытый), обручи — плоские полосы 64, бидон у пресса;
# на полке по две бутыли на ступень (пробка — верхние полосы тела бутыли).
# Тона: светлая рама и мешки / тёмный железный винт и колесо / золотистое масло в бутылях.
# Износ «рабочее»: лежни и низ стоек тёмные, промасленные.
# Подвижное («идёт работа»): screw — винт с диском опускается и крутится (ось Z), wheel — колесо-ворот (дочерний
# узел винта, крутится вместе с ним); drip — капля из трубки (эффект игры).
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

PX, PY = -0.45, 0.22                   # ось винта
UX = 0.62                              # полуразнос стоек
BZ0, BZ1 = 2.0, 2.3                    # верхняя балка

# ---------- лежни и помост ----------
B.add('sills', K.merge(K.beam((PX - 1.0, PY - 0.32, 0.09), (PX + 1.0, PY - 0.32, 0.09), 0.2, 0.18),
                       K.beam((PX - 1.0, PY + 0.32, 0.09), (PX + 1.0, PY + 0.32, 0.09), 0.2, 0.18)), m['dark'])
B.add('deck', K.merge(*[K.box((1.45, 0.17, 0.06), (PX, PY - 0.42 + k * 0.17, 0.21)) for k in range(6)]), m['old_h'])

# ---------- П-рама: стойки и верхняя балка, подкосы ----------
fr = []
for s in (-1, 1):
    fr.append(K.beam((PX + s * UX, PY, 0.18), (PX + s * UX, PY, BZ1 + 0.06), 0.22, r=0.015))
    fr.append(K.beam((PX + s * (UX + 0.45), PY, 0.18), (PX + s * UX, PY, 0.95), 0.1, 0.12))
fr.append(K.beam((PX - UX - 0.22, PY, (BZ0 + BZ1) / 2), (PX + UX + 0.22, PY, (BZ0 + BZ1) / 2), 0.26, BZ1 - BZ0, r=0.015))
fr.append(K.beam((PX - UX, PY, BZ0 - 0.4), (PX - UX + 0.35, PY, BZ0 - 0.02), 0.09, 0.1))
fr.append(K.beam((PX + UX, PY, BZ0 - 0.4), (PX + UX - 0.35, PY, BZ0 - 0.02), 0.09, 0.1))
B.add('frame', K.merge(*fr), m['plank_v'])
B.add('frame_feet', K.merge(*[K.box((0.25, 0.25, 0.3), (PX + s * UX, PY, 0.33)) for s in (-1, 1)]), m['dark'])
# стальные накладки-пластины на стыках балки
B.add('plates', K.merge(*[K.box((0.3, 0.29, 0.02), (PX + s * UX, PY - 0.125 - 0.01, (BZ0 + BZ1) / 2)) for s in (-1, 1)],
                        K.box((0.22, 0.3, 0.06), (PX, PY, BZ1 + 0.03))), m['iron_c'])

# ---------- жёлоб-поддон с носиком и короб-клеть ----------
TZ = 0.3
tray = geo.bm_lathe([(0.0, 0.0), (0.46, 0.0), (0.5, 0.1), (0.46, 0.1), (0.42, 0.03), (0.0, 0.03)], seg=18)
geo.move(tray, Vector((PX, PY, TZ - 0.05)))
B.add('tray', K.merge(tray, K.box((0.12, 0.3, 0.06), (PX, PY - 0.58, TZ + 0.0), rot=(-8, 0, 0))), m['steel'])
B.add('tray_oil', K.disc((PX, PY, TZ - 0.005), 0.42, 0.01, 'Z', 18), m['oil'])
CR, CZ0, CZ1 = 0.34, TZ, 1.05
slats = []
for k in range(14):
    a = 2 * math.pi * k / 14
    slats.append(K.box((0.1, 0.035, CZ1 - CZ0), (PX + CR * math.cos(a), PY + CR * math.sin(a), (CZ0 + CZ1) / 2),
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
B.add('screw_rod', K.merge(K.cyl((PX, PY, CZ1 - 0.08), (PX, PY, 2.55), 0.055, 10),
                           IT.bm_helix(CZ1 + 0.1, BZ0 - 0.02, 0.06, 0.1, 0.018, seg=4, ppt=10, cx=PX, cy=PY)),
      m['iron_c'], 'screw')
B.add('press_plate', K.merge(K.disc((PX, PY, CZ1 - 0.13), CR - 0.04, 0.08, 'Z', 16),
                             K.cyl((PX, PY, CZ1 - 0.1), (PX, PY, CZ1 + 0.02), 0.09, 10)), m['dark'], 'screw')
WZ = 2.47
B.node('wheel', (PX, PY, WZ), parent='screw')
B.add('wheel', K.merge(KP.spoked_wheel((PX, PY, WZ), 0.46, 0.03, 6, axis='Z', seg=22, hub_r=0.1),
                       *[K.cyl((PX + 0.46 * math.cos(a), PY + 0.46 * math.sin(a), WZ),
                               (PX + 0.46 * math.cos(a), PY + 0.46 * math.sin(a), WZ + 0.12), 0.022, 6)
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

# ---------- медная трубка из носика в бутыль-приёмник ----------
SPX, SPY = PX, PY - 0.72
B.add('copper_pipe', K.tube([(SPX, PY - 0.62, TZ - 0.02), (SPX, SPY, TZ - 0.04), (SPX + 0.4, SPY - 0.05, 0.42),
                             (SPX + 0.9, SPY - 0.08, 0.42), (SPX + 1.0, SPY - 0.08, 0.36)], 0.03, 8), m['copper'])
JX, JY = SPX + 1.0, SPY - 0.08
jug = KP.bottle((JX, JY, 0.0), 0.13, 0.36, 12)
B.add('jug', jug, m['oil'])
fun = geo.bm_lathe([(0.03, 0.0), (0.1, 0.09), (0.09, 0.09), (0.02, 0.0)], seg=10)
geo.move(fun, Vector((JX, JY, 0.34)))
B.add('jug_funnel', fun, m['copper'], 'Details')

# ---------- полка с бутылями справа (out_bottles, 3 ступени) ----------
SX, SY = 1.55, -0.2
B.add('shelf', K.merge(*[K.box((0.95, 0.36, 0.035), (SX, SY, z)) for z in (0.3, 0.75, 1.2)],
                       *[K.beam((SX + dx, SY + dy, 0), (SX + dx, SY + dy, 1.32), 0.06) for dx in (-0.43, 0.43) for dy in (-0.14, 0.14)]),
      m['plank'])
B.node('out_bottles', (SX, SY, 0.32))
for s, z in enumerate((0.32, 0.77, 1.22)):
    nd = 'out_bottles_%d' % (s + 1)
    B.node(nd, (SX, SY, z), parent='out_bottles')
    # две бутыли на ступень (64 сегмента, пробка — две верхние полосы того же тела, материал 1)
    bts = []
    for k in range(2):
        r_, h_ = 0.075, 0.3
        b_ = geo.bm_lathe([(0.0, 0.0), (r_, 0.0), (r_, h_ * 0.62), (r_ * 0.36, h_ * 0.8), (r_ * 0.34, h_ * 0.96),
                           (r_ * 0.4, h_ * 1.08), (0.0, h_ * 1.09)], seg=64, mats=[0, 0, 0, 0, 1, 1])
        geo.move(b_, Vector((SX - 0.2 + k * 0.38 + (s % 2) * 0.06, SY + (0.03 if k % 2 else -0.03), z)))
        bts.append(b_)
    B.add(nd, K.merge(*bts), [m['oil'], m['dark']], nd, smooth=True)

# ---------- мешки рапса слева ----------
KX, KY = -1.78, -0.25
B.add('sacks', K.merge(KP.sack((KX, KY - 0.35, 0.0), 0.42, 0.32, 0.55, yaw=10, seed=1),
                       KP.sack((KX + 0.05, KY + 0.15, 0.0), 0.44, 0.34, 0.6, yaw=-8, seed=2)), m['burlap'], smooth=True)
op = KP.sack((KX + 0.42, KY - 0.85, 0.0), 0.46, 0.36, 0.45, yaw=0, tie=False, seed=4)
B.add('sack_open', op, m['burlap'], smooth=True)
seeds = geo.bm_ico(0.18, 1, squash=0.45)
geo.move(seeds, Vector((KX + 0.42, KY - 0.85, 0.44)))
B.add('seeds', seeds, m['coal'], 'Details')

# ---------- бидон у пресса, моток верёвки на стойке ----------
can = geo.bm_lathe([(0.0, 0.0), (0.14, 0.0), (0.14, 0.32), (0.1, 0.38), (0.06, 0.4), (0.06, 0.44), (0.0, 0.44)], seg=64)
geo.move(can, Vector((PX - UX - 0.35, PY - 0.55, 0.0)))
B.add('milk_can', can, m['tin'], smooth=True)
# ---------- пустышки ----------
B.empty('use', (-1.05, -1.2, 0), K.FACE_N)
B.empty('bubble', (PX, PY, 3.15))
B.empty('ready', (SX - 0.1, SY - 0.55, 1.95))
B.empty('drip', (JX, JY, 0.4))
B.empty('fill', (PX, PY, CZ1 + 0.1))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'oil_press.blend'))

# Патронный пресс ур. 2 — ammo_press_2 (Каталог 2.3, таблица уровней): эпоха «крепко». Револьверный пресс —
# найденный заводской станок, починенный: тёмная стальная тумба и колонна с вылетом, сверху — светлая поворотная
# головка-диск на 4 матрицы (turret, примета издалека, верх 2,6 м); под ней тарелка штока с четырьмя патронами — каждый
# под своей матрицей (ram, ход вверх до 0,17 м). Привод: электромотор без кожуха — железо статора и медные лобовые части
# обмотки (акцент), клиновой ремень к маховику на валу колонны (pulley). Слева — магазин гильз с жёлобом к тарелке и
# стол с лотками латунных гильз и свинцовых пуль; справа — скат на стол готового с картонными коробками стальных
# патронов (out_boxes, 3 ступени: синяя полоса-клеймо, бечёвка — упаковка ammo_steel); ведро брака. Пол — бетон с
# масляными пятнами, позади — низкая стенка из блоков с полкой (рецепт: 40 блоков, 20 стали, 10 меди).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м), как у ур. 1. Фасад — юг (−Y).
# Круг качества 2026-12-07: K.hq() + K2.install_hq() + палитра прессов (ap_kit.py). Плитки Gemini: станина, столы —
# steel_millscale вдоль куска с бликом, рабочие части — tin_plate, обмотка и латунь — copper_brushed, блоки —
# concrete_poured, пол — concrete_oily, банки, лотки, ведро — zinc_galvanized, коробки — cardboard. Нодами: разнотон
# блоков, донца гильз и пули в лотках, окна маховика, пучки обмотки, пластины статора, проточка диска, клеймо.
# Тона: светлая сталь головки / тёмная станина / медь обмотки.
# Подвижное: turret (поворот на 90° за цикл, ось Z через центр диска), ram (шток вверх-вниз по Z), pulley (маховик,
# ось X), out_boxes → out_boxes_1…3. Пустышки: use, ready, bubble, fx_press (где матрица встречает патрон).
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/ammo_press_2/build_ammo_press_2.py                  (→ ammo_press_2.blend)
#   art/source/lib/brun.sh -f art/source/ammo_press_2/ammo_press_2.blend art/source/ammo_press_2/export_ammo_press_2.py
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/ammo_press_2.glb cells=3x2 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/ammo_press_2.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'ap_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo
import ap_kit as AP

K.reset()
K.hq()                       # круг качества: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества и плитки Gemini (PAL_P2_R, PAL_P2_T)
AP.install()                # + палитра прессов
B = K.Building('ammo_press_2', cells=(3, 2))
rnd = random.Random(62)
B.node('Details')
RAW_T, RAW_L, RAW_D = K.HQ['raw_tube'], K.HQ['raw_lathe'], K.HQ['raw_disc']

FL = 0.08                    # верх пола
m_floor = K2.mat_x('floor_o', dirt=0.1, fade=0.2)
m_blk = K2.mat_x('blk2', edge_thr=0.72, nscale=4.0, extra=AP.block_tint(-1.95, FL, axis='x', lo=0.86, hi=1.08))
m_steel = K.mat('steel_t', extra=K2.chain(K2.roll_streaks('x'), K2.sheen('#FFFFFF', 0.35, 0.72, 0.97)))
m_rub = K.mat('rubber')
m_zinc = K2.mat_x('zinc_p', dirt=0.3, extra=K2.chain(AP.brushed('z', 0.06, k=1.0, scale=70.0), K2.sheen('#FFFFFF', 0.4, 0.72, 0.97)))
m_yel = K.mat('yellow')

# ---------- пол и стенка из блоков с полкой ----------
B.add('floor_slab', K.box((3.9, 2.45, FL), (0.0, 0.02, FL / 2), r=0.02), m_floor)
# стенка: 5 рядов блоков 40 × 20 см (r = 0: светлую кромку даёт запекание), верх рваный
wall = KP.block_wall(-1.95, 1.95, 1.08, FL, 5, bl=0.4, bh=0.2, t=0.2, seed=6, top_jag=1, r=0.0)
# в швах нижних рядов — сердечник-раствор; боковые и верхние грани блоков внутри кладки не видны — в атлас не идут
ZC = FL + 0.8
bvh = __import__('mathutils.bvhtree', fromlist=['x']).BVHTree.FromBMesh(wall)
AP.cull_where(wall, lambda c, n: abs(n.y) < 0.5 and abs(c.x) < 1.93 and (c.z < ZC - 0.02) and (lambda h: h[0] is not None and h[3] < 0.03)(bvh.ray_cast(c + n * 0.001, n, 0.05)))
B.add('back_wall', wall, m_blk)
B.add('wall_core', K.box((3.86, 0.165, 0.79), (0, 1.08, FL + 0.395)), K2.mat_x('mortar'), uvw=0.15)
SHX = -1.25
AP.rolled_m(B, 'wall_shelf', [K.box((1.0, 0.24, 0.035), (SHX, 0.86, 0.86)),
                              *[K.box((0.035, 0.2, 0.16), (SHX + dx, 0.88, 0.76)) for dx in (-0.42, 0.42)]])
can = []
for k, (dx, h) in enumerate(((-0.3, 0.17), (-0.08, 0.17), (0.2, 0.12))):
    cb = RAW_L([(0.0, 0.0), (0.075, 0.0), (0.075, h - 0.012), (0.068, h), (0.0, h)], 32)    # мелочь: 32
    geo.move(cb, Vector((SHX + dx, 0.85, 0.878)))
    can.append(cb)
B.add('shelf_cans', K.merge(*can), m_zinc, 'Details')

# ---------- станина-тумба, колонна, вылет ----------
SHD = K2.sheen('#AEB8C4', 0.28, 0.74, 0.98)              # блик проката (сталь, а не крашеная доска)


def dark(nm, pieces, nd='base'):
    return AP.rolled_m(B, nm, pieces, nd, extra=SHD)


PX, PY = -0.15, 0.35
TZ = FL + 0.85 + 0.06                         # верх стола станины 0,99
CY_ = PY + 0.22                               # ось колонны
TCX, TCY = PX, PY - 0.41                      # ось головки и штока — перед колонной (тарелка 0,47 не задевает колонну)
dark('press_body', [K.box((1.0, 0.8, 0.85), (PX, PY, FL + 0.425), r=0.03),
                    K.box((1.1, 0.92, 0.06), (PX, PY, TZ - 0.03), r=0.012),
                    K.box((1.06, 0.86, 0.08), (PX, PY, FL + 0.04), r=0.012),
                    K.box((0.34, 0.3, 1.21), (PX, CY_, TZ + 0.605), r=0.03),
                    K.box((0.5, 0.36, 0.05), (PX, CY_ - 0.01, TZ + 0.025), r=0.012),
                    K.box((0.2, CY_ - TCY, 0.17), (PX, (CY_ + TCY) / 2, 2.115), r=0.02)])
B.add('base_door', K.box((0.5, 0.03, 0.56), (PX - 0.18, PY - 0.41, FL + 0.45), r=0.01), K2.mat_x('st_mz', name='B_st_mz_d', extra=SHD))
B.add('base_handle', K.box((0.03, 0.04, 0.16), (PX + 0.02, PY - 0.44, FL + 0.5), r=0.008), m_steel, 'Details')
# клеймо завода на тумбе: синяя табличка — рисунком
B.add('base_plate', K.box((0.24, 0.012, 0.12), (PX + 0.3, PY - 0.405, FL + 0.62)),
      K2.mat_x('steel_t', name='B_plate2', dirt=0.0, spec=AP.INK, extra=AP.decal_xz(AP.stencil_bars('ap2_plate', '#23262A', 4), PX + 0.185, FL + 0.565, 0.23, 0.11)), 'Details')

# ---------- головка-диск на 4 матрицы (turret): матрицы на 45°, 135°, 225°, 315° ----------
TZ0 = 2.34
DR = 0.40                                     # матрицы — гнёзда по кромке диска, выступают за обод
B.node('turret', (TCX, TCY, TZ0))
hub = RAW_L([(0.1, 2.03), (0.1, TZ0)], 64, 'Z', None, None, True, False)
B.add('turret_hub', geo.move(hub, Vector((TCX, TCY, 0))), m_steel)
at = lambda bm, x, y: geo.move(bm, Vector((x, y, 0)))
disc = RAW_L([(0.0, TZ0), (0.42, TZ0), (0.44, TZ0 + 0.02), (0.44, TZ0 + 0.08), (0.42, TZ0 + 0.1), (0.0, TZ0 + 0.1)], 64)
m_tur = K.mat('steel_t', name='B_turret', extra=K2.chain(AP.swirl((TCX, TCY), TZ0 + 0.09), K2.sheen('#FFFFFF', 0.4, 0.72, 0.97)),
              edge=0.6, edge_col='#DCE4EC')
B.add('turret', at(disc, TCX, TCY), m_tur, 'turret')
DIES, sock, band = [], [], []
for k in range(4):
    a = math.radians(45 + 90 * k)
    x, y = TCX + DR * math.cos(a), TCY + DR * math.sin(a)
    DIES.append((x, y))
    z1 = TZ0 + (0.22, 0.28, 0.22, 0.28)[k]          # гнёзда двух высот — поворот на четверть виден
    sock.append(at(RAW_L([(0.05, 2.22), (0.088, 2.25), (0.088, z1 - 0.025), (0.07, z1), (0.03, z1), (0.03, z1 - 0.02), (0.0, z1 - 0.02)], 32), x, y))
    band.append(at(RAW_L([(0.091, TZ0 + 0.115), (0.091, TZ0 + 0.165)], 32, 'Z', None, None, False, False), x, y))
m_sock = K.mat('steel_t', name='B_dies', extra=K2.chain(lambda nt, p, n, c: AP.mixc(nt, 0.35, c, AP.hx('#6E7884')), K2.sheen('#FFFFFF', 0.45, 0.72, 0.97)),
               edge=0.7, edge_col='#E2E8EE')
B.add('turret_dies', K.merge(*sock), m_sock, 'turret')
B.add('turret_bands', K.merge(*band), m_yel, 'turret')          # янтарные кольца на гнёздах: метки позиций
m_nut = K.mat('steel_t', name='B_nut', extra=lambda nt, p, n, c: AP.mixc(nt, 0.55, c, AP.hx('#55606B')), edge=0.6, edge_col='#B8C2CC')
B.add('turret_nut', at(RAW_L([(0.11, TZ0 + 0.1), (0.11, TZ0 + 0.17), (0.0, TZ0 + 0.17)], 6, 'Z', None, None, False, False), TCX, TCY), m_nut, 'turret')

# ---------- шток с тарелкой держателей: четыре патрона под четырьмя матрицами (ram: ход вверх 0,17 м) ----------
PZ = 1.76                                     # верх тарелки
B.node('ram', (TCX, TCY, TZ))
ram = RAW_L([(0.085, TZ - 0.02), (0.085, PZ - 0.14), (0.15, PZ - 0.06), (0.47, PZ - 0.06), (0.47, PZ), (0.0, PZ)], 64, 'Z', None, None, False, False)
# тарелка темнее головки (воронёная сталь): две светлые плоскости издалека сливались в один «барабан»
m_ram = K2.mat_x('steel_t', name='B_ram', dirt=0.0, fade=0.1, spec=dict(lo=0.2), extra=K2.chain(
    AP.swirl((TCX, TCY), PZ - 0.01), lambda nt, p, n, c: AP.mixc(nt, 0.72, c, AP.hx('#5F6871')), K2.sheen('#FFFFFF', 0.3, 0.72, 0.97)))
B.add('ram', at(ram, TCX, TCY), m_ram, 'ram')
B.add('ram_guide', at(RAW_L([(0.18, TZ), (0.18, TZ + 0.06), (0.125, TZ + 0.09), (0.125, TZ + 0.2), (0.085, TZ + 0.2)], 64, 'Z', None, None, False, False), TCX, TCY),
      K2.mat_x('st_mz', name='B_st_mz_rg', extra=SHD))
m_brass = K2.mat_x('brass_f', name='B_brass_case', dirt=0.0, fade=0.1, extra=K2.sheen('#FFF0C0', 0.45, 0.7, 0.97))
m_bul = K2.mat_x('lead', name='B_bullet', dirt=0.0, extra=K2.sheen('#E8ECF0', 0.5, 0.7, 0.97))
B.add('ram_rounds', AP.cases([((x, y, PZ), (0, 0, 1)) for x, y in DIES], 0.048, 0.15, tip=0.08, seg=32), [m_brass, m_bul], 'ram')

# ---------- подача: магазин гильз на кронштейне колонны, жёлоб к тарелке ----------
G0, G1 = (-0.98, 0.16, 2.1), (TCX - 0.47, TCY + 0.04, PZ + 0.035)
B.add('feed_chute', AP.channel(G0, G1, 0.13, 0.06, ties=(0.45,)), m_steel)
MF, LF = AP.frame_to(G0, G1)
fc = AP.cases([((0.16 + 0.105 * k, 0, 0.0), (0, 0, 1)) for k in range(4)], 0.04, 0.12)
fc.transform(MF)
m_mouth = K2.mat_x('lead', name='B_case_mouth', spec=dict(lo=0.1), dirt=0.0)
B.add('feed_cases', fc, [m_brass, m_mouth], 'Details')
mag = RAW_L([(0.1, 1.98), (0.17, 2.1), (0.17, 2.3), (0.18, 2.3), (0.18, 2.32), (0.15, 2.32), (0.15, 2.26)], 4, 'Z', None, None, True, False)
mag.transform(Matrix.Translation((-1.04, 0.16, 0)) @ Matrix.Rotation(math.radians(45), 4, 'Z') @ Matrix.Diagonal((1.25, 1.25, 1, 1)))
B.add('feed_mag', mag, m_zinc, smooth=False)
B.add('feed_mag_load', K.box((0.27, 0.27, 0.02), (-1.04, 0.16, 2.275)), K2.mat_x('brass_f', name='B_brass_mag', dirt=0.0, fade=0.1, spec=dict(lo=0.12), extra=AP.dots_xy(0.052, jit=1.6)), 'Details')
dark('feed_bracket', [K.beam((-1.04, 0.2, 2.0), (PX - 0.14, CY_, 1.62), 0.05, 0.05), K.box((0.05, 0.05, 1.1), (-1.04, 0.16, 1.43))])

# ---------- маховик на валу колонны (pulley, ось X), ремень вниз к мотору ----------
QX, QY, QZ = 0.44, CY_, 1.55
B.add('fly_shaft', RAW_T([(PX + 0.15, QY, QZ), (QX + 0.02, QY, QZ)], 0.05, 64, cap=False), m_steel)
B.node('pulley', (QX, QY, QZ))
m_fly = K2.mat_x('st_m', name='B_flywheel', spec=dict(lo=0.1), extra=K2.chain(
    AP.holes_disc((QX, QY, QZ), 'x', 0.12, 0.25, 4, mark=('#E2AE22', 0.3)), AP.rim_light((QX, QY, QZ), 0.27, 0.32)))
B.add('pulley', K.merge(K.disc((QX, QY, QZ), 0.32, 0.08, 'X'), K.disc((QX, QY, QZ), 0.085, 0.16, 'X')), m_fly, 'pulley')
MX, MY, MZ = 0.95, QY, 0.45
belt = [K.beam((QX, QY + s * 0.318, QZ), (QX, MY + s * 0.128, MZ), 0.022, 0.06, up=(1, 0, 0)) for s in (-1, 1)]
B.add('belt', K.merge(*belt), m_rub)

# ---------- электромотор: тёмный ребристый корпус статора с окном, медные лобовые пучки по торцам, щиты-крестовины ----------
WIN = AP.rects_mask([(MX - 0.11, MX + 0.11, MZ + 0.12, MZ + 0.31)], 'x', 'z')
WY = AP.band_mask('y', MY - 0.4, MY - 0.08)


def motor_win(nt, p, n, c):                   # окно в корпусе: медь обмотки с витками
    m = AP.fm(nt, 'MULTIPLY', WIN(nt, p), WY(nt, p))
    cu = AP.winding(MX, 0.022, col='#5A2E16', w=0.2)(nt, p, n, AP.hx('#C8743C'))
    return AP.mixc(nt, m, c, cu)


hous = RAW_L([(0.2, -0.22), (0.285, -0.22), (0.3, -0.205), (0.3, 0.205), (0.285, 0.22), (0.2, 0.22)], 64, 'X', None, None, False, False)
B.add('motor_core', geo.move(hous, Vector((MX, MY, MZ))), K2.mat_x('st_m', name='B_st_core', dirt=0.1, spec=AP.INK, extra=K2.chain(
    AP.fins((MX, MY, MZ), 28), SHD, motor_win)))
cop = []
for s in (-1, 1):
    c_ = RAW_L([(0.2, 0.215), (0.245, 0.235), (0.255, 0.27), (0.235, 0.3), (0.16, 0.305)], 64, 'X', None, None, False, False)
    if s < 0:
        c_.transform(Matrix.Scale(-1, 4, Vector((1, 0, 0))))
        bmesh.ops.reverse_faces(c_, faces=c_.faces[:])
    cop.append(geo.move(c_, Vector((MX, MY, MZ))))
B.add('motor_coil', K.merge(*cop), K2.mat_x('copper_w', dirt=0.1, fade=0.2, spec=dict(lo=0.15), extra=K2.chain(
    AP.winding_round((MX, MY, MZ), 30), K2.sheen('#FFD8B0', 0.4, 0.75, 0.97))))
sp = []
for s in (-1, 1):
    sp.append(RAW_D((MX + s * 0.305, MY, MZ), 0.215, 0.03, 'X', 64))      # торцевой щит закрывает медь: с торца видно только кольцо пучка
    sp.append(RAW_D((MX + s * 0.335, MY, MZ), 0.075, 0.05, 'X', 64))
    for k in range(3):
        a = math.radians(90 + 120 * k)
        sp.append(K.beam((MX + s * 0.325, MY + 0.06 * math.cos(a), MZ + 0.06 * math.sin(a)),
                         (MX + s * 0.25, MY + 0.285 * math.cos(a), MZ + 0.285 * math.sin(a)), 0.04, 0.035, up=(1, 0, 0)))
B.add('motor_bells', K.merge(*sp), K2.mat_x('st_mz', name='B_st_mz_bell', dirt=0.1, extra=SHD))
dark('motor_frame', [K.box((0.82, 0.56, 0.06), (MX, MY, FL + 0.03), r=0.012),
                     *[K.box((0.34, 0.09, 0.2), (MX, MY + s * 0.2, FL + 0.14), r=0.012) for s in (-1, 1)]])
B.add('motor_shaft', RAW_T([(MX - 0.3, MY, MZ), (QX - 0.05, MY, MZ)], 0.038, 64), m_steel)
B.add('motor_pulley', K.merge(K.disc((QX, MY, MZ), 0.13, 0.09, 'X'), K.disc((QX, MY, MZ), 0.06, 0.13, 'X')), m_steel)        # светлый шкив на валу: ремень видно куда
B.add('motor_box', K.box((0.2, 0.16, 0.12), (MX, MY, MZ + 0.35), r=0.012), K.mat('graphite'), 'Details')
cab = K2.spline([(MX + 0.09, MY, MZ + 0.36), (MX + 0.42, MY + 0.06, 0.62), (MX + 0.56, MY + 0.12, FL + 0.08), (MX + 0.8, MY + 0.2, FL + 0.02)], 4)
B.add('cable', RAW_T(cab, 0.022, 16, cap=True), m_rub, 'Details')

# ---------- стол снабженца слева: лотки гильз и пуль ----------
FX, FY, FZ = -1.35, -0.2, 0.9
dark('feed_table', [K.box((0.84, 0.62, 0.045), (FX, FY, FZ - 0.0225), r=0.008),
                    *[K.box((0.055, 0.055, FZ - FL - 0.045), (FX + dx, FY + dy, FL + (FZ - FL - 0.045) / 2)) for dx in (-0.36, 0.36) for dy in (-0.25, 0.25)],
                    K.box((0.7, 0.04, 0.04), (FX, FY + 0.25, FL + 0.22))])
# лоток: дно-рисунок в рамке, в лотке гильз — ряд патронов стоймя (геометрией)
fr = []
for dx in (-0.2, 0.2):
    fr += [K.box((0.36, 0.016, 0.055), (FX + dx, FY - 0.03 + s * 0.17, FZ + 0.0275)) for s in (-1, 1)]
    fr += [K.box((0.016, 0.324, 0.055), (FX + dx + s * 0.172, FY - 0.03, FZ + 0.0275)) for s in (-1, 1)]
B.add('trays', K.merge(*fr), m_zinc)
B.add('tray_cases', K.box((0.33, 0.324, 0.03), (FX - 0.2, FY - 0.03, FZ + 0.018)),
      K2.mat_x('brass_f', name='B_brass_cases', dirt=0.0, fade=0.1, spec=dict(lo=0.12), extra=AP.dots_xy(0.052, stagger=True)), 'Details', uvw=1.5)
B.add('tray_bullets', K.box((0.33, 0.324, 0.03), (FX + 0.2, FY - 0.03, FZ + 0.018)),
      K2.mat_x('lead', name='B_lead_bullets', dirt=0.0, fade=0.1, spec=dict(lo=0.12, hi=2.2), extra=AP.dots_xy(0.046, r_in=0.3, gap='#1A1C1E', tip='#C4C8CC')),
      'Details', uvw=1.5)
B.add('tray_rounds', AP.cases([((FX - 0.31 + 0.073 * i, FY + 0.09 - 0.07 * j, FZ + 0.03), (0, 0, 1)) for j in range(2) for i in range(4)], 0.028, 0.09), [m_brass, m_mouth], 'Details')

# ---------- стол готового справа спереди (out_boxes), скат от тарелки, ведро брака ----------
OX, OY, OZ = 1.25, -0.68, 0.85
dark('out_table', [K.box((0.84, 0.56, 0.045), (OX, OY, OZ - 0.0225), r=0.008),
                   *[K.box((0.055, 0.055, OZ - FL - 0.045), (OX + dx, OY + dy, FL + (OZ - FL - 0.045) / 2)) for dx in (-0.36, 0.36) for dy in (-0.22, 0.22)],
                   K.box((0.04, 0.4, 0.04), (OX + 0.36, OY, FL + 0.2))])
S0, S1 = (TCX + 0.43, TCY - 0.17, PZ - 0.03), (OX - 0.33, OY + 0.16, OZ + 0.15)
B.add('out_slide', AP.channel(S0, S1, 0.17, 0.06, ties=(0.3, 0.7)), m_steel)
MS, LS = AP.frame_to(S0, S1)
sr = AP.cases([((LS * k, 0, 0.04), (1, 0, 0)) for k in (0.28, 0.62)], 0.038, 0.12, tip=0.06)
sr.transform(MS)
B.add('slide_rounds', sr, [m_brass, m_bul], 'Details')
pm = MS @ Vector((LS * 0.3, 0, -0.03))
B.add('slide_strut', K.beam((pm.x, pm.y, pm.z), (PX + 0.46, PY - 0.36, TZ), 0.04, 0.04), K2.mat_x('st_mz', name='B_st_mz_s'))
B.add('slide_foot', K.box((0.2, 0.2, 0.12), (OX - 0.3, OY + 0.14, OZ + 0.06), r=0.01), m_zinc)
BX_ = (0.27, 0.17, 0.13)
ST = 0.135
zs = [OZ + s * ST for s in range(3)]
m_box = K2.mat_x('card_p', name='B_cardboard_ap2', dirt=0.1, spec=AP.INK, extra=K2.chain(
    K2.z_band([z + 0.07 for z in zs], [z + 0.105 for z in zs], '#2F62B8', 0.95), K2.z_band([z + 0.018 for z in zs], [z + 0.026 for z in zs], '#6E5638', 0.6)))
m_twine = K2.mat_x('twine_p', dirt=0.0)
B.node('out_boxes', (OX, OY, OZ))
K.HQ['bevel_seg'] = 1                         # коробок девять: фаска в 1 сегмент
for s in range(3):
    nd = 'out_boxes_%d' % (s + 1)
    z = zs[s]
    AP.subnode(B, nd, (OX, OY, z), 'out_boxes')
    bx, tw = [], []
    for dx, dy in ((-0.02, -0.15), (0.27, -0.13), (0.22, 0.09)):
        M = Matrix.Translation((OX + dx, OY + dy, z)) @ Matrix.Rotation(math.radians(rnd.uniform(-5, 5)), 4, 'Z')
        b = K.box(BX_, (0, 0, BX_[2] / 2), r=0.008)
        w = K.merge(K.box((0.014, BX_[1] + 0.01, BX_[2] + 0.006), (0.03, 0, BX_[2] / 2 + 0.002)), K.box((BX_[0] + 0.01, 0.014, 0.008), (0, 0, BX_[2] + 0.002)))
        b.transform(M)
        w.transform(M)
        bx.append(b)
        tw.append(w)
    B.add(nd, K.merge(*bx), m_box, nd)
    B.add(nd + '_twine', K.merge(*tw), m_twine, nd)
K.HQ['bevel_seg'] = 2
BK_X, BK_Y = 0.52, -0.5
B.add('reject_bucket', geo.move(RAW_L([(0.13, FL), (0.165, FL + 0.3), (0.175, FL + 0.3), (0.175, FL + 0.315), (0.155, FL + 0.315), (0.15, FL + 0.22)], 64, 'Z', None, None, False, False),
                                Vector((BK_X, BK_Y, 0))), m_zinc)
B.add('reject_cases', RAW_D((BK_X, BK_Y, FL + 0.23), 0.153, 0.02, 'Z', 32),
      K2.mat_x('brass_f', name='B_brass_reject', dirt=0.0, fade=0.1, spec=dict(lo=0.12), extra=AP.dots_xy(0.05, stagger=True, jit=2.0)), 'Details')

# ---------- пустышки ----------
B.empty('use', (0.75, -1.3, 0), K.FACE_N)
B.empty('bubble', (-0.9, 0.5, 2.7))
B.empty('ready', (OX + 0.12, OY, 1.75))
B.empty('fx_press', (DIES[3][0], DIES[3][1], 2.1))

# висит выше глаз героя: днища видно на уровне земли — не удалять
for _o in B.it.parts:
    if _o.name.split('.', 1)[-1] in ('turret', 'turret_dies', 'turret_hub', 'ram', 'out_slide', 'feed_chute', 'feed_mag', 'motor_coil', 'pulley'):
        _o['keep_bottom'] = 1
AP.autocull(B)
KP.tris_by_node(B)
AP.part_tris(B)
B.save(os.path.join(HERE, 'ammo_press_2.blend'))

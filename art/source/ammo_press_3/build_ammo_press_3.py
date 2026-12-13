# Патронный пресс ур. 3 — ammo_press_3 (Каталог 2.3, таблица уровней): эпоха «трофейное». Закрытый бокс из тёмных
# блоков (бронебойные снаряжают за стенкой), углы, крыша и восточный бок обшиты дюралем на заклёпках; в фасаде —
# гермодверь бункера со штурвалом в раме с косой жёлто-чёрной разметкой ГО (рецепт виден: 4 гермомеханизма);
# на крыше — квадратная воронка-бункер с латунью на пружинах (примета издалека, 3,05 м); из восточной стены сквозь
# резиновые шторки выходит лента выдачи с патронами в укупорочный ящик, рядом — стол с оливковыми цинками
# бронебойных (out_boxes, 3 ступени — упаковка ammo_ap). Сзади — вышибная панель (порох), сбоку — щиток.
# Рецепт: 40 блоков (бокс), 20 легированной стали (рама воронки, дверь), 10 дюраля (обшивка).
# Площадка по Каталогу 4 × 3 м → 3 × 2 клетки (4,5 × 3 м), как у ур. 1–2. Фасад — юг (−Y).
# Круг качества 2026-12-07: K.hq() + K2.install_hq() + палитра прессов (../ammo_press_2/ap_kit.py). Плитки Gemini:
# блоки и плита — concrete_poured, дюраль — tin_plate (крупно и мягко), дверь и рамы — steel_millscale вдоль куска с
# побежалостью, цинки — paint_khaki_chipped, гильзы — copper_brushed. Кладка — лицевые блоки на сердечнике (10
# треугольников на блок), разнотон блоков, косая разметка, заклёпки, знак и трафарет — нодами.
# Тона: светлый дюраль / тёмный бокс (блоки, дверь) / жёлто-чёрная разметка ГО на двери.
# Подвижное: hopper (воронка трясётся, ±5 мм), hatch (гермодверь; по ревью неподвижна, ниши нет — узел остаётся) →
# hermo_wheel (штурвал, ось Y), belt (планки ленты с патронами: петля — сдвиг узла на +X от 0 до 0,15 м и скачок
# назад; начало скрыто в стене, конец — в укупорочном ящике), out_boxes → out_boxes_1…3.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
# Загрузка у земли (2026-12-07, решение пользователя: воронка на 2,7–3 м, с земли не достать): ковшовый подъёмник у
# западной стены (AP.press_skip → ../smelter_2/skip_kit.py). Узлы skip (каретка), skip_bucket (бадья на шарнире);
# пустышки skip_low / skip_high / load. Наверху бадья опрокидывается на восток в неподвижный лоток feed_tray над
# воронкой. С игровой камеры подъёмник стоит слева за боксом и дверь, воронку и выдачу не закрывает. use перенесён к
# бадье (герой лицом на запад), щиток — на северную стену.
#
#   art/source/lib/brun.sh art/source/ammo_press_3/build_ammo_press_3.py                  (→ ammo_press_3.blend)
#   art/source/lib/brun.sh -f art/source/ammo_press_3/ammo_press_3.blend art/source/ammo_press_3/export_ammo_press_3.py
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/ammo_press_3.glb cells=3x2 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/ammo_press_3.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'ap_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'ammo_press_2'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo
import ap_kit as AP

K.reset()
K.hq()
K2.install_hq()
AP.install()
B = K.Building('ammo_press_3', cells=(3, 2))
rnd = random.Random(63)
B.node('Details')
RAW_T, RAW_L, RAW_D = K.HQ['raw_tube'], K.HQ['raw_lathe'], K.HQ['raw_disc']

# ---------- размеры бокса ----------
X0, X1, Y0, Y1 = -1.45, 0.45, -0.5, 0.95
SL, NR = 0.1, 10
ZT = SL + NR * 0.2                                # верх кладки 2,1
DX0, DX1, DZ1 = -0.85, -0.05, 1.9                # проём двери
BMX, BMY = (X0 + X1) / 2, (Y0 + Y1) / 2
PORT_Y, BELT_Z = 0.12, 1.0

m_slab = K2.mat_x('slab_c', dirt=0.15, fade=0.2)
m_core = K2.mat_x('mortar')
m_blk_x = K2.mat_x('blk3', name='B_blk3_x', edge_thr=0.7, dirt=0.5, z=(0.1, 0.5), extra=AP.block_tint(X0, SL, axis='x'))
m_blk_y = K2.mat_x('blk3', name='B_blk3_y', edge_thr=0.7, dirt=0.5, z=(0.1, 0.5), extra=AP.block_tint(Y0, SL, axis='y'))
DSH = AP.patches(0.07)                           # крупный мягкий перелив листа: дюраль, а не крашеная доска
m_dur = K2.mat_x('dural_ap', name='B_dural_roof', dirt=0.1, fade=0.25,
                 extra=K2.chain(AP.brushed('y', 0.045), DSH, AP.rivet_rows([('y', 'x', BMX + s, 0.16, 0.017, Y0) for s in (-0.93, -0.4, -0.28, 0.44, 0.56, 0.93)])))
zr = (SL + 0.1, 1.45, ZT - 0.08)
m_dur_e = K2.mat_x('dural_ap', name='B_dural_east', dirt=0.45, fade=0.2, z=(0.1, 0.45),
                   extra=K2.chain(AP.brushed('z', 0.045), DSH, AP.rivet_rows([('y', 'z', z, 0.145, 0.017, Y0) for z in zr])))
m_dur_c = K2.mat_x('dural_ap', name='B_dural_corner', dirt=0.45, fade=0.2, z=(0.1, 0.45),
                   extra=K2.chain(AP.brushed('z', 0.045), DSH, AP.rivet_rows([('z', 'x', x, 0.2, 0.017, 0.0) for x in (X0 + 0.045, X1 - 0.045)] +
                                                                      [('z', 'y', y, 0.2, 0.017, 0.0) for y in (Y0 + 0.045, Y1 - 0.045)])))
m_blkst = K2.mat_x('alloy_m', name='B_alloy_p')
m_steel = K.mat('steel_t', extra=K2.chain(K2.roll_streaks('x'), K2.sheen('#FFFFFF', 0.35, 0.72, 0.97)))
m_rub = K.mat('rubber')
m_yel = K2.mat_x('hz_y', name='B_hz_wheel', dirt=0.1)
m_graph = K2.mat_x('graph_s')

# ---------- плита, сердечник стен, лицевая кладка ----------
B.add('slab', K.box((X1 - X0 + 0.26, Y1 - Y0 + 0.3, SL), (BMX, BMY - 0.02, SL / 2), r=0.02), m_slab)
B.add('slab_out', K.box((1.58, 1.65, SL - 0.03), (X1 + 0.86, -0.16, (SL - 0.03) / 2), r=0.02), m_slab)
h = ZT - SL
core = K.merge(K.box((DX0 - X0, 0.2, h), ((X0 + DX0) / 2, Y0 + 0.1, SL + h / 2)),
               K.box((X1 - DX1, 0.2, h), ((DX1 + X1) / 2, Y0 + 0.1, SL + h / 2)),
               K.box((DX1 - DX0, 0.2, ZT - DZ1), (DCX := (DX0 + DX1) / 2, Y0 + 0.1, (DZ1 + ZT) / 2)),
               K.box((X1 - X0, 0.2, h), (BMX, Y1 - 0.1, SL + h / 2)),
               K.box((0.2, Y1 - Y0, h), (X0 + 0.1, BMY, SL + h / 2)),
               K.box((0.2, Y1 - Y0, h), (X1 - 0.1, BMY, SL + h / 2)))
AP.cull_where(core, lambda c, n: (X0 + 0.01 < c.x < X1 - 0.01 and Y0 + 0.01 < c.y < Y1 - 0.01) or abs(n.z) > 0.9 or c.x > X1 - 0.01)
B.add('walls_core', core, m_core)
door_hole = [(DX0 - 0.08, DX1 + 0.08, 0.0, DZ1 + 0.06)]
B.add('walls_x', AP.block_skin(X0, X1, SL, NR, Y0, -1, 'X', holes=door_hole), m_blk_x)
# северная и западная стены с игровой камеры не видны — в атласе им меньше места
B.add('walls_n', AP.block_skin(X0, X1, SL, NR, Y1, 1, 'X'), m_blk_x, uvw=0.55)
B.add('walls_y', AP.block_skin(Y0, Y1, SL, NR, X0, -1, 'Y'), m_blk_y, uvw=0.55)

# ---------- дюраль: углы, восточный бок, крыша ----------
cor = []
for x, sx in ((X0, -1), (X1, 1)):
    for y, sy in ((Y0, -1), (Y1, 1)):
        if sx < 0 or sy:
            cor.append(K.box((0.1, 0.012, h), (x - sx * 0.03, y + sy * 0.024, SL + h / 2)))
            if sx < 0:
                cor.append(K.box((0.012, 0.1, h), (x + sx * 0.024, y - sy * 0.03, SL + h / 2)))
B.add('corner_angles', K.merge(*cor), m_dur_c)
pan = []
for k in range(3):
    w = (Y1 - Y0 + 0.06) / 3
    pan.append(K.box((0.04, w - 0.014, h - 0.02), (X1 + 0.02 + 0.006 * (k % 2), Y0 - 0.03 + w * (k + 0.5), SL + h / 2 + 0.01)))
B.add('east_cladding', K.merge(*pan), m_dur_e)
RZ = ZT + 0.1                                     # верх крыши 2,2
RX, RY = (X1 - X0) / 2 + 0.1, (Y1 - Y0) / 2 + 0.1
B.add('roof', K.box((2 * RX, 2 * RY, 0.1), (BMX, BMY, ZT + 0.05), r=0.012), m_dur)
B.add('roof_folds', K.merge(*[K.box((0.036, 2 * RY, 0.035), (x, BMY, RZ + 0.015)) for x in (BMX - 0.34, BMX + 0.5)]), m_dur)

# ---------- гермодверь ----------
FY = Y0 - 0.03
m_frame = K2.mat_x('hz_y', name='B_door_frame', dirt=0.35, z=(0.1, 0.4), spec=AP.INK,
                   extra=AP.stripes_diag(lambda nt, p: 1.0, pitch=0.2, a='x', b='z', all3=True))
DZ0 = SL + 0.02
fr = K.merge(K.box((DX1 - DX0 + 0.3, 0.13, 0.15), (DCX, FY, DZ1 + 0.015), r=0.012),
             *[K.box((0.15, 0.13, DZ1 - DZ0 - 0.06), (x, FY, (DZ0 + DZ1) / 2 - 0.03), r=0.012) for x in (DX0 - 0.075, DX1 + 0.075)])
B.add('door_frame', fr, m_frame)
B.add('door_sill', K.box((DX1 - DX0, 0.24, 0.05), (DCX, FY + 0.02, DZ0 + 0.01), r=0.01), m_blkst)
B.node('hatch', (DX0 + 0.02, FY - 0.06, DZ0))
zc = (DZ0 + DZ1) / 2
m_leaf = K2.mat_x('alloy_mz', name='B_alloy_leaf', dirt=0.35, z=(0.1, 0.45), spec=AP.INK,
                  extra=AP.stripes_diag(AP.rects_mask([(DX0 + 0.12, DX1 - 0.12, 0.34, 0.5)]), pitch=0.2, a='x', b='z'))
leaf = [K.box((DX1 - DX0 - 0.03, 0.09, DZ1 - DZ0 - 0.09), (DCX, FY - 0.045, zc), r=0.03),
        K.box((DX1 - DX0 - 0.2, 0.03, DZ1 - DZ0 - 0.28), (DCX, FY - 0.1, zc), r=0.014)]
B.add('door_leaf', K.merge(*leaf), m_leaf, 'hatch')
B.add('door_hinges', K.merge(*[RAW_T([(DX0 - 0.005, FY - 0.105, z - 0.13), (DX0 - 0.005, FY - 0.105, z + 0.13)], 0.045, 64) for z in (DZ0 + 0.35, DZ1 - 0.35)],
                             *[K.box((0.22, 0.025, 0.12), (DX0 + 0.11, FY - 0.1, z), r=0.008) for z in (DZ0 + 0.35, DZ1 - 0.35)]), m_blkst, 'hatch')
B.add('door_dogs', K.merge(*[K.box((0.17, 0.045, 0.07), (DX1 - 0.04, FY - 0.13, z), r=0.012) for z in (DZ0 + 0.35, DZ1 - 0.35)],
                           *[K.box((0.025, 0.02, 0.5), (DX1 - 0.12, FY - 0.122, zc + s * 0.38)) for s in (-1, 1)]), m_steel, 'hatch')
WZ = zc + 0.1
AP.subnode(B, 'hermo_wheel', (DCX, FY - 0.21, WZ), 'hatch')
B.add('wheel_boss', RAW_T([(DCX, FY - 0.1, WZ), (DCX, FY - 0.2, WZ)], 0.07, 64, cap=False), m_steel, 'hatch')
B.add('hermo_wheel', K2.handwheel_lo((DCX, FY - 0.21, WZ), 0.25, axis='Y', spokes=4, tube=0.03, rseg=6), m_yel, 'hermo_wheel')
# дверь неподвижна (решение ревью): ниши за ней нет, проём закрыт сердечником стены — узел hatch остаётся по договору
B.add('door_back', K.box((DX1 - DX0, 0.03, DZ1 - DZ0), (DCX, Y0 + 0.1, zc)), K2.mat_x('mortar'), uvw=0.1)
# знак «взрывоопасно» слева от двери
SGX, SGZ, SGS = X0 + 0.275, 1.42, 0.34
m_sign = K2.mat_x('hz_y', name='B_blast_sign', dirt=0.0, fade=0.0, spec=AP.INK, extra=AP.decal_xz(AP.blast_sign(), SGX - SGS / 2, SGZ - SGS / 2, SGS, SGS))
B.add('blast_sign', K.box((SGS, 0.014, SGS), (SGX, Y0 - 0.026, SGZ)), m_sign, 'Details')

# ---------- воронка-бункер на крыше (hopper трясётся на пружинах) ----------
HX, HY = -0.62, 0.22
ky = 0.86
LX, LY = 0.47, 0.40
AP.rolled_m(B, 'hopper_frame', [*[K.box((0.065, 0.065, 0.52), (HX + sx * LX, HY + sy * LY, RZ + 0.26)) for sx in (-1, 1) for sy in (-1, 1)],
                                *[K.box((0.14, 0.14, 0.02), (HX + sx * LX, HY + sy * LY, RZ + 0.01)) for sx in (-1, 1) for sy in (-1, 1)],
                                *[K.box((2 * LX, 0.05, 0.06), (HX, HY + sy * LY, RZ + 0.36)) for sy in (-1, 1)],
                                *[K.box((0.05, 2 * LY, 0.06), (HX + sx * LX, HY, RZ + 0.36)) for sx in (-1, 1)]], prefix='alloy')
B.add('hopper_springs', K.merge(*[AP.spring((HX + sx * LX, HY + sy * LY, RZ + 0.52), 0.046, 0.11, seg=16) for sx in (-1, 1) for sy in (-1, 1)]), m_steel, 'Details')
B.node('hopper', (HX, HY, RZ + 0.52))
q = math.sqrt(2.0)
Z0h, Z1h, Z2h = RZ + 0.2, RZ + 0.66, RZ + 0.85
hop = RAW_L([(0.12 * q, Z0h), (0.5 * q, Z1h), (0.5 * q, Z2h - 0.03), (0.54 * q, Z2h - 0.03), (0.54 * q, Z2h), (0.475 * q, Z2h), (0.475 * q, Z1h), (0.3 * q, Z1h - 0.2)],
            4, 'Z', None, None, False, False)
hop.transform(Matrix.Translation((HX, HY, 0)) @ Matrix.Diagonal((1, ky, 1, 1)) @ Matrix.Rotation(math.radians(45), 4, 'Z'))
m_hop = K2.mat_x('dural_ap', name='B_dural_hop', dirt=0.0, fade=0.15,
                 extra=K2.chain(AP.brushed('x', 0.045), DSH, AP.rivet_rows([('x', 'z', Z1h + 0.05, 0.11, 0.016, HX), ('y', 'z', Z1h + 0.05, 0.11, 0.016, HY)])))
B.add('hopper', hop, m_hop, 'hopper', smooth=False)
B.add('hopper_lugs', K.merge(*[K.box((0.13, 0.13, 0.03), (HX + sx * LX, HY + sy * LY, RZ + 0.645)) for sx in (-1, 1) for sy in (-1, 1)]), m_blkst, 'hopper')
B.add('hopper_neck', RAW_T([(HX, HY, RZ + 0.24), (HX, HY, RZ)], 0.13, 64, cap=False), m_rub, 'hopper')
B.add('vibrator', K.merge(K.box((0.1, 0.2, 0.16), (HX + 0.4, HY, RZ + 0.47), r=0.015), RAW_T([(HX + 0.46, HY - 0.15, RZ + 0.47), (HX + 0.46, HY + 0.15, RZ + 0.47)], 0.07, 64)), m_graph, 'hopper')
# латунь в воронке: горка (донца — нодами) и гильзы россыпью сверху
LV = Z2h - 0.1
m_load = K2.mat_x('brass_f', name='B_brass_heap', dirt=0.0, fade=0.1, spec=dict(lo=0.12), extra=K2.chain(AP.brass_lumps(), K2.sheen('#FFF0C0', 0.4, 0.7, 0.97)))
m_brass = K2.mat_x('brass_f', name='B_brass_case', dirt=0.0, fade=0.1, extra=K2.sheen('#FFF0C0', 0.45, 0.7, 0.97))
m_mouth = K2.mat_x('lead', name='B_case_mouth', spec=dict(lo=0.1), dirt=0.0)
heap = RAW_L([(0.478 * q, LV - 0.06), (0.25 * q, LV - 0.015), (0.0, LV + 0.02)], 4, 'Z', None, None, False, False)
heap.transform(Matrix.Translation((HX, HY, 0)) @ Matrix.Diagonal((1, ky, 1, 1)) @ Matrix.Rotation(math.radians(45), 4, 'Z'))
B.add('hopper_load', heap, m_load, 'hopper', smooth=False)
pts = []
for i in range(5):
    for j in range(4):
        x, y = -0.36 + i * 0.18 + rnd.uniform(-0.035, 0.035), (-0.27 + j * 0.18 + rnd.uniform(-0.03, 0.03))
        a = rnd.uniform(0, 6.28)
        up = rnd.choice((0.15, 0.3, 1.2))
        zz = LV - 0.05 + 0.06 * (1 - max(abs(x), abs(y)) / 0.48)
        pts.append(((HX + x - 0.05 * math.cos(a), HY + y - 0.05 * math.sin(a), zz + (0.02 if up < 1 else -0.03)), (math.cos(a), math.sin(a), up)))
B.add('hopper_cases', AP.cases(pts, 0.032, 0.12), [m_brass, m_mouth], 'hopper')
# вытяжка с грибком
VX, VY = 0.12, 0.62
B.add('vent', geo.move(RAW_L([(0.13, RZ), (0.13, RZ + 0.03), (0.09, RZ + 0.04), (0.09, RZ + 0.42), (0.17, RZ + 0.42), (0.15, RZ + 0.49), (0.0, RZ + 0.54)], 64,
                             'Z', None, None, False, False), Vector((VX, VY, 0))), K2.mat_x('alloy_mz', name='B_alloy_vent', spec=dict(hi=1.8)))

# ---------- лента выдачи (belt) и укупорочный ящик ----------
CX0, CX1 = X1 + 0.04, 1.62
P_ = 0.15
B.add('wall_port', K.merge(*[K.box((0.1, 0.07, 0.44), (X1 + 0.08, PORT_Y + s * 0.255, BELT_Z + 0.08), r=0.01) for s in (-1, 1)],
                           K.box((0.1, 0.58, 0.07), (X1 + 0.08, PORT_Y, BELT_Z + 0.33), r=0.01)), m_frame)
B.add('port_dark', K.box((0.012, 0.46, 0.4), (X1 + 0.052, PORT_Y, BELT_Z + 0.1)), K.mat('hz_k'))
B.add('flaps', K.merge(*[K.box((0.012, 0.085, 0.2), (X1 + 0.1 + 0.006 * (k % 2), PORT_Y - 0.18 + k * 0.09, BELT_Z + 0.215), rot=(0, -8 - 5 * (k % 3), 0)) for k in range(5)]),
      m_rub, 'Details')
AP.rolled_m(B, 'conveyor_frame', [*[K.box((CX1 - CX0, 0.04, 0.13), ((CX0 + CX1) / 2, PORT_Y + s * 0.215, BELT_Z - 0.035), r=0.008) for s in (-1, 1)],
                                  *[K.box((0.055, 0.055, BELT_Z - 0.16), (0.95, PORT_Y + s * 0.215, 0.07 + (BELT_Z - 0.16) / 2)) for s in (-1, 1)],
                                  K.box((0.04, 0.4, 0.04), (0.95, PORT_Y, 0.35))], prefix='alloy')
B.add('belt_band', K.box((CX1 - CX0, 0.39, 0.014), ((CX0 + CX1) / 2, PORT_Y, BELT_Z - 0.007)), m_rub)
B.node('belt', (CX0, PORT_Y, BELT_Z))
xs = [CX0 - 0.03 + k * P_ for k in range(7)]
B.add('belt_cleats', K.merge(*[K.box((0.018, 0.36, 0.024), (x, PORT_Y, BELT_Z + 0.012)) for x in xs]), K2.mat_x('graph_s', name='B_cleat', spec=dict(hi=2.0), fade=1.0), 'belt')
m_tip = K2.mat_x('lead', name='B_ap_tip', dirt=0.0, spec=AP.INK, extra=lambda nt, p, n, c: AP.mixc(nt, 0.75, c, AP.hx('#24365E')))
B.add('belt_rounds', AP.cases([((x + P_ / 2, PORT_Y + 0.13, BELT_Z + 0.036), (0, -1, 0)) for x in xs[:-1]], 0.034, 0.17, tip=0.09), [m_brass, m_tip], 'belt')
# укупорочный ящик: лента уходит внутрь, цинки выходят на стол
UX0, UX1 = 1.36, 1.86
UXC = (UX0 + UX1) / 2
m_pack = K2.mat_x('dural_ap', name='B_dural_pack', dirt=0.15, fade=0.2, z=(0.5, 0.8),
                  extra=K2.chain(AP.brushed('z', 0.045), DSH, AP.rivet_rows([('x', 'z', z, 0.1, 0.014, UX0) for z in (0.86, 1.36)] + [('y', 'z', z, 0.1, 0.014, PORT_Y) for z in (0.86, 1.36)])))
B.add('packer', K.box((UX1 - UX0, 0.56, 0.6), (UXC, PORT_Y, 1.11), r=0.02), m_pack)
AP.rolled_m(B, 'packer_legs', [K.box((0.055, 0.055, 0.76), (UXC + sx * 0.2, PORT_Y + sy * 0.23, 0.07 + 0.37)) for sx in (-1, 1) for sy in (-1, 1)], prefix='alloy')
B.add('packer_mouth', K.merge(K.box((0.02, 0.4, 0.2), (UX0 - 0.004, PORT_Y, BELT_Z + 0.09)), K.box((0.32, 0.02, 0.2), (UXC, PORT_Y - 0.284, 0.98))), K.mat('hz_k'))
B.add('packer_band', K.box((UX1 - UX0 + 0.012, 0.572, 0.07), (UXC, PORT_Y, 1.27)), m_frame, 'Details')
B.add('packer_knob', K.merge(RAW_D((UXC + 0.12, PORT_Y - 0.1, 1.425), 0.05, 0.05, 'Z', 32), K.box((0.18, 0.14, 0.04), (UXC - 0.08, PORT_Y - 0.08, 1.42), r=0.01)), m_graph, 'Details')

# ---------- стол готового: цинки бронебойных ----------
OX, OY, OZ = 1.61, -0.56, 0.85
AP.rolled_m(B, 'out_table', [K.box((0.72, 0.78, 0.045), (OX, OY + 0.03, OZ - 0.0225), r=0.008),
                             *[K.box((0.055, 0.055, OZ - 0.045 - 0.0), (OX + dx, OY + 0.03 + dy, (OZ - 0.045) / 2)) for dx in (-0.31, 0.31) for dy in (-0.34, 0.3)],
                             K.box((0.62, 0.04, 0.04), (OX, OY + 0.03 - 0.34, 0.3))], prefix='alloy')
TW, TD, TH, ST = 0.27, 0.17, 0.15, 0.158
LAY = ((-0.15, -0.16, 2), (0.15, -0.16, -3), (0.0, 0.07, 4))
marks = []
for s in range(3):
    z = OZ + s * ST
    for dx, dy, _ in LAY[:2]:
        a = OX + dx
        marks += [(a - 0.1, a + 0.03, z + 0.075, z + 0.095), (a - 0.1, a + 0.1, z + 0.03, z + 0.042)]
        marks += [(a - 0.1 + 0.04 * k, a - 0.075 + 0.04 * k, z + 0.052, z + 0.066) for k in range(3)]
mk = AP.rects_mask(marks, soft=0.002)
front = AP.band_mask('y', OY - 0.3, OY - 0.235, 0.002)
lids = [OZ + s * ST + TH - 0.035 for s in range(3)]
m_tin = K2.mat_x('olive_p', name='B_olive_tin', dirt=0.1, spec=AP.INK, extra=K2.chain(
    K2.z_band(lids, [z + 0.008 for z in lids], '#262C1A', 0.8),
    lambda nt, p, n, c: AP.mixc(nt, AP.fm(nt, 'MULTIPLY', mk(nt, p), AP.fm(nt, 'MULTIPLY', front(nt, p), 0.9)), c, AP.hx('#E4E0D2'))))
B.node('out_boxes', (OX, OY, OZ))
K.HQ['bevel_seg'] = 1                             # цинков девять: фаска в 1 сегмент
for s in range(3):
    nd = 'out_boxes_%d' % (s + 1)
    z = OZ + s * ST
    AP.subnode(B, nd, (OX, OY, z), 'out_boxes')
    bx, la = [], []
    for dx, dy, rz in LAY:
        M = Matrix.Translation((OX + dx, OY + dy, z)) @ Matrix.Rotation(math.radians(rz + rnd.uniform(-2, 2)), 4, 'Z')
        b = K.box((TW, TD, TH), (0, 0, TH / 2), r=0.01)
        b.transform(M)
        bx.append(b)
        e = K.merge(K.box((0.04, 0.012, 0.05), (0.07, -TD / 2 - 0.005, TH - 0.03)), K.box((0.12, 0.02, 0.012), (0, 0, TH + 0.001)))
        e.transform(M)
        la.append(e)
    B.add(nd, K.merge(*bx), m_tin, nd)
    B.add(nd + '_latch', K.merge(*la), m_steel, nd)
K.HQ['bevel_seg'] = 2

# ---------- север: щиток с кабелем и вышибная панель (запад занят подъёмником) ----------
SWX = 0.23
B.add('switch_box', K.merge(K.box((0.38, 0.14, 0.56), (SWX, Y1 + 0.08, 1.35), r=0.015), K.box((0.3, 0.02, 0.46), (SWX, Y1 + 0.155, 1.35), r=0.006)), m_graph)
B.add('cable', K.merge(RAW_T([(SWX, Y1 + 0.07, 1.63), (SWX, Y1 + 0.07, ZT - 0.02)], 0.022, 16, cap=False),
                       RAW_T(K2.spline([(SWX, Y1 + 0.07, 1.08), (SWX + 0.01, Y1 + 0.08, 0.5), (SWX + 0.07, Y1 + 0.12, 0.14), (SWX + 0.25, Y1 + 0.3, 0.015)], 3), 0.022, 16)), m_rub, 'Details')
VPX = -0.45
B.add('blowout_frame', K.merge(*[K.box((0.94, 0.03, 0.09), (VPX, Y1 + 0.03, 1.35 + s * 0.425)) for s in (-1, 1)],
                               *[K.box((0.09, 0.03, 0.76), (VPX + s * 0.425, Y1 + 0.03, 1.35)) for s in (-1, 1)]), m_frame)
B.add('blowout_panel', K.box((0.76, 0.03, 0.76), (VPX, Y1 + 0.022, 1.35)),
      K2.mat_x('dural_ap', name='B_dural_blow', extra=AP.rivet_rows([('x', 'z', 1.35 + s * 0.34, 0.12, 0.016, VPX) for s in (-1, 1)])))

# ---------- подъёмник сырья: бадья у земли, направляющие, лоток над воронкой ----------
B.add('skip_pad', K.box((0.56, 1.93, 0.03), (-1.85, -0.385, 0.015), r=0.008), m_slab)
sk_m = dict(steel_d=K2.mat_x('alloy_mz', name='B_alloy_skip', spec=dict(hi=1.6)), iron_c=K2.mat_x('alloy_my', name='B_alloy_rail', spec=dict(hi=1.6)),
            steel_l=m_steel, hz_y=m_yel, hz_k=K.mat('hz_k'), rubber=m_rub)
m_bkt = K2.mat_x('dural_ap', name='B_dural_skip', dirt=0.2, fade=0.2, extra=K2.chain(AP.brushed('x', 0.045), DSH))
HL, HH = (-1.66, -0.95, 0.88), (-1.66, HY, 3.42)
sk = AP.press_skip(B, sk_m, m_bkt, HL, HH, m_graph, supports=((0.4, 0.0), (0.7, 0.0), (1.0, 0.0)), ties=(0.25, 0.55, 0.85),
                   top_ext=0.45, winch_dy=0.16, Lb=0.32, drop=0.63)
# распорка к стене бокса — под рельсами, вне пути каретки
_q = sk['Q0'].lerp(sk['Q1'], 0.7)
B.add('skip_tie', K.beam((sk['xc'] + 0.09, _q.y, _q.z - 0.28), (X0 - 0.01, _q.y, _q.z - 0.28), 0.05, 0.05), sk_m['steel_d'])
print('SKIP', sk['theta'], sk['Pf'], sk['Pt'], sk['mouth'])
# жёлто-чёрная кромка на южном (видимом) боку бадьи — акцент ГО, чтобы подъёмник читался издалека
py_, pk_ = K2.hazard_band((HL[0] - 0.41, HL[1] - 0.166, HL[2] + 0.1), (HL[0] - 0.03, HL[1] - 0.166, HL[2] + 0.1), 0.085, 0.012, 7, up=(0, -1, 0))
B.add('skip_stripe_y', py_, m_yel, 'skip_bucket')
B.add('skip_stripe_k', pk_, K.mat('hz_k'), 'skip_bucket')
# неподвижный лоток: из бадьи наверху — через край воронки (воронка под ним трясётся)
TP0, TP1 = (HH[0] + 0.08, HY, HH[2] - 0.18), (HX - 0.44, HY, Z2h + 0.07)
B.add('feed_tray', AP.channel(TP0, TP1, w=0.3, h=0.08, t=0.016), m_bkt, keep_bottom=1)
# стойки лотка — на крыше, восточнее пути бадьи
B.add('feed_tray_arm', K.merge(*[K.box((0.04, 0.04, TP0[2] - 0.05 - RZ), (-1.45, HY + s * 0.17, (TP0[2] - 0.05 + RZ) / 2)) for s in (-1, 1)]),
      sk_m['steel_d'])

# ---------- пустышки ----------
# use — у бадьи, герой лицом на запад: с игровой камеры не стоит перед бадьёй и не закрывает дверь
B.empty('use', (-1.18, -0.98, 0), (0, 0, 263))
B.empty('bubble', (HX, HY, 3.6))
B.empty('ready', (OX, OY, 1.75))
B.empty('fx_belt', (UX0, PORT_Y, BELT_Z + 0.15))

# висит выше глаз героя: днища видно на уровне земли — не удалять
for _o in B.it.parts:
    if _o.name.split('.', 1)[-1] in ('hopper', 'hopper_lugs', 'roof', 'vibrator', 'vent', 'packer', 'out_table_y', 'conveyor_frame_x', 'belt_band'):
        _o['keep_bottom'] = 1
AP.autocull(B)
KP.tris_by_node(B)
AP.part_tris(B)
B.save(os.path.join(HERE, 'ammo_press_3.blend'))

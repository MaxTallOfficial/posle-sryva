# Станок ур. 3 — assembly_rig_3 (Каталог 2.5, таблица уровней): эпоха «крепко». Цех под навесом на бетонном полу:
# стены (север, запад) — профлист, покрашенный светло-серой заводской краской, на стальном каркасе; вдоль
# площадки — кран-балка (двутавр на двух стойках с подкосами), по ней ездит электроталь-тельфер (барабан, мотор,
# канат в две ветви, обойма с крюком, кабель с пультом); рядом с местом сборки — найденный промышленный
# манипулятор на поворотной тумбе с облезлой жёлтой краской (новый главный механизм и примета издалека): тумба,
# карусель с мотором, плечо с пружинным балансиром, предплечье с блоком моторов кисти, сварочная горелка;
# у западной стены — сварочный аппарат на тележке с баллоном и кабелями; на северной стене — шкаф управления
# с открытой дверцей, внутри платы (рецепт: 10 проводов, 5 плат, 4 сервопривода — четыре мотора руки);
# над ним вывеска с шестернёй; стол с синими тисками и ящиком ядра у правого переднего угла (как у ур. 1–2).
# Площадка 6 × 5 м → 4 × 3 клетки (6 × 4,5 м), как у ур. 1–2. Фасад — юг (−Y). Высота 4,0 м (навес).
# Круг качества 2026-12-07: плитки Gemini через look (бетон пола с маслом, порошковая краска стен, оцинковка
# навеса, горячий прокат с окалиной вдоль балок), круглое 64 (мелочь 32/16), шарниры узлов — в осях модели
# (rig_kit.node_w); бюджет ~10 000.
# Тона: светло-серые стены и бетон / тёмные балки, тумба, кабели / жёлтый манипулятор и тельфер.
# Подвижное: arm_1 (карусель, ось Z) → arm_2 (плечо, локальная X — ось сустава) → arm_3 (локоть, локальная X);
# trolley → hoist → chain (канат) → hook; core_socket (CoreGlow, янтарь); panel_lights (RigPanel — мигает шкаф);
# пустышки slot_1, core_socket, fx_weld (у сопла горелки), use, bubble, ready.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/assembly_rig_3/build_assembly_rig_3.py        (→ assembly_rig_3.blend)
#   art/source/lib/brun.sh art/source/assembly_rig_3/export_assembly_rig_3.py       (→ art/export/assembly_rig_3.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/assembly_rig_3.glb cells=4x3 out=/private/tmp/claude-501/s/066565979106/scratchpad/bB/shots
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/assembly_rig_3.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'rig_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT
import rig_kit as RK

K.reset()
K.hq()
K2.install_hq()
# своя палитра (только в этом запуске): стены — профлист в светло-серой порошковой краске, облезлые места —
# оцинковка; шкаф — серый; жёлтая краска манипулятора облезла крупными пятнами до серого металла
K.PAL['wall_g'] = (RK.tile('powder_white'), '#B7BEC3', 0.15, 1.7, dict(under='#9EA5AA', fade='#C6CCD0',
                   peel=dict(thr=0.68, scale=1.1, col='#A7AEB2', rim=0.2)), dict(contrast=0.55, bump=0.1, along='Z'))
K.PAL['panel_g'] = (RK.tile('powder_white'), '#8A9298', 0.15, 0.9, dict(under='#6E767C', fade='#9AA2A8'), dict(contrast=0.6, bump=0.08))
_y = K.PAL['yellow']
K.PAL['yellow_r'] = (_y[0], '#E0A91E', _y[2], 0.7, dict(under='#5A5650', fade='#EBC048',
                     peel=dict(thr=0.63, scale=1.25, col='#6A6862', rim=0.25)), dict(_y[5], contrast=1.1))
K.PAL['zinc'] = (RK.tile('zinc_galvanized'), '#C6CCD0', 0.1, 1.1, dict(under='#A4AAAE', fade='#D4D9DC'), dict(contrast=0.35, bump=0.1))
K.PAL['concrete_o'] = (RK.tile('concrete_oily'), '#D8D5CD', 0.2, 2.6, dict(under='#B5B1A9', fade='#E0DDD5'), dict(contrast=0.7))

B = K.Building('assembly_rig_3', cells=(4, 3))
m = K2.mats('steel_d', 'steel_l', 'graphite', 'yellow', 'blue', 'rubber', 'concrete_o', 'iron_c', 'green',
            'canvas', 'steel', 'hz_k', 'zinc', 'panel_g')
m['wall'] = K2.mat_x('wall_g', z=(0.12, 0.55), dirt=0.5)
m['arm'] = K2.mat_x('yellow_r', dirt=0.35, z=(0.6, 1.0))
m['hoist'] = K2.mat_x('yellow_r', name='B_yellow_h', dirt=0.0, spec=dict(seed=0.41))
m['floor'] = K2.mat_x('concrete_o', z=(0.0, 0.0), dirt=0.0, spec=dict(seed=0.2))
m['glow'] = K.mat('rust', name='CoreGlow', emit=('#FFB030', 0.0))
m['pcb'] = K2.mat_x('green', name='B_pcb', dirt=0.0, fade=0.0, extra=RK.pcb(), spec=dict(contrast=0.4))
m['panel'] = K.mat('white', name='RigPanel', emit=('#9CFF8A', 3.0))
TEL = dict(body=m['hoist'], motor=m['graphite'], frame=m['steel_d'], rope=m['steel'], hook=m['steel_d'],
           pendant=m['graphite'])
rnd = random.Random(73)
B.node('Details')

# ---------- плита ----------
X0, X1, Y0, Y1 = -2.75, 2.75, -1.95, 1.98
DZ = 0.12
B.add('slab', K.box((X1 - X0, Y1 - Y0, DZ), (0, (Y0 + Y1) / 2, DZ / 2), r=0.03), m['floor'])

# ---------- стены из профлиста на каркасе (север целиком, запад — задние две трети) ----------
WH = 3.3
WY = Y1 - 0.04
WX = X0 + 0.04
WS = -0.6
B.add('walls', K.merge(RK.prof_wall(X0 + 0.02, X1, DZ, DZ + WH, WY, 'X'),
                       RK.prof_wall(WS, WY, DZ, DZ + WH, WX, 'Y')), m['wall'])
fr = []
for x in (X0 + 0.08, -1.4, 0.0, 1.4, X1 - 0.08):
    fr.append(K.box((0.1, 0.1, WH), (x, WY - 0.09, DZ + WH / 2)))
for y in (WS + 0.05, 0.7):
    fr.append(K.box((0.1, 0.1, WH), (WX + 0.09, y, DZ + WH / 2)))
GX0, GX1 = WX + 0.07, X1 - 0.06            # прогоны кончаются внутри стоек: в общей плоскости запекаются чёрные квадраты
fr += [K.box((GX1 - GX0, 0.12, 0.12), ((GX0 + GX1) / 2, WY - 0.1, DZ + WH - 0.05)), K.box((GX1 - GX0, 0.08, 0.08), ((GX0 + GX1) / 2, WY - 0.09, DZ + 1.2)),
       K.box((0.12, WY - WS - 0.1, 0.12), (WX + 0.1, (WY + WS) / 2 - 0.02, DZ + WH - 0.05)), K.box((0.08, WY - WS - 0.1, 0.08), (WX + 0.09, (WY + WS) / 2 - 0.02, DZ + 1.2))]
RK.mill(B, 'wall_frame', fr)

# ---------- навес из оцинкованного профлиста над задней полосой ----------
RF, RB, ZF, ZB = 0.75, Y1 + 0.12, 3.98, 3.62
B.add('awning', RK.roof_prof(X0 - 0.06, X1 + 0.06, RF, RB, ZF, ZB, period=0.2, height=0.035), m['zinc'])
aw = [K.beam((x, WY - 0.09, DZ + WH), (x, RF + 0.08, ZF - 0.11), 0.08, 0.1) for x in (X0 + 0.1, -1.4, 0.0, 1.4, X1 - 0.08)]
aw += [K.box((X1 - X0, 0.08, 0.1), (0, RF + 0.1, ZF - 0.12))]
aw += [K.box((0.08, 0.08, ZF - 0.1 - DZ), (x, RF + 0.1, DZ + (ZF - 0.1 - DZ) / 2)) for x in (X1 - 0.08,)]
RK.mill(B, 'awning_frame', aw)

# ---------- вывеска: жёлтая доска с тёмной шестернёй на переднем краю навеса (под навесом её не видно с камеры) ----------
SGX, SGY, SGZ = 1.72, RF - 0.02, ZF - 0.33
B.add('sign', K.box((1.7, 0.05, 0.44), (SGX, SGY, SGZ), r=0.012), m['yellow'])
B.add('sign_gear', K.merge(RK.gear_flat((SGX - 0.6, SGY - 0.03, SGZ), 0.17, 10, 0.02, 'Y'),
                           K.box((0.85, 0.015, 0.07), (SGX + 0.12, SGY - 0.03, SGZ + 0.08)),
                           K.box((0.6, 0.015, 0.07), (SGX + 0.0, SGY - 0.03, SGZ - 0.07))), m['hz_k'], 'Details')

# ---------- задняя сторона: жёлоб по низкому краю навеса, водосток, решётка вытяжки ----------
gut = K2.band_arc(0.085, X1 - X0 + 0.1, 0.012, 180.0, 360.0, 12)          # жёлоб-полутруба вдоль X
gut.transform(Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Rotation(math.radians(90), 4, 'Z'))
geo.move(gut, Vector((0, RB + 0.06, ZB - 0.02)))
DPX = X1 - 0.16
B.add('gutter', K.merge(gut, K.HQ['raw_tube']([(DPX, RB + 0.06, ZB - 0.1), (DPX, RB + 0.06, ZB - 0.2), (DPX, Y1 + 0.06, ZB - 0.36),
                                               (DPX, Y1 + 0.06, 0.2), (DPX, Y1 + 0.16, 0.1)], 0.05, 32)), m['zinc'])
VX0 = -1.2
B.add('vent', K.merge(K.box((1.0, 0.08, 0.06), (VX0, WY + 0.05, 2.83)), K.box((1.0, 0.08, 0.06), (VX0, WY + 0.05, 2.17)),
                      K.box((0.06, 0.08, 0.6), (VX0 - 0.47, WY + 0.05, 2.5)), K.box((0.06, 0.08, 0.6), (VX0 + 0.47, WY + 0.05, 2.5)),
                      *[K.box((0.88, 0.1, 0.015), (VX0, WY + 0.05, 2.28 + 0.11 * k), rot=(-38, 0, 0)) for k in range(5)]), m['panel_g'])
B.add('vent_dark', K.box((0.88, 0.02, 0.6), (VX0, WY + 0.015, 2.5)), m['hz_k'])

# ---------- кран-балка: двутавр на двух стойках с подкосами ----------
CY = -0.1
BZ = 3.3                                   # низ нижней полки
PXa, PXb = -2.42, 2.36                     # стойка не на одной линии с рукой для игровой камеры (x + y)
B.add('crane_beam', K.merge(*RK.ibeam((PXa - 0.16, CY, BZ), (PXb + 0.2, CY, BZ))), K.mat('steel_m'))
cp = [K.box((0.18, 0.18, BZ - DZ), (x, CY, DZ + (BZ - DZ) / 2)) for x in (PXa, PXb)]
cp += [K.beam((x, CY, BZ - 0.75), (x + s * 0.6, CY, BZ - 0.02), 0.08, 0.08) for x, s in ((PXa, 1), (PXb, -1))]
cp += [K.box((0.42, 0.42, 0.03), (x, CY, DZ + 0.015)) for x in (PXa, PXb)]
RK.mill(B, 'crane_posts', cp)
B.add('crane_bolts', K.merge(*[RK.hexnut((x + dx, CY + dy, DZ + 0.045), 0.024, 0.03)
                               for x in (PXa, PXb) for dx in (-0.15, 0.15) for dy in (-0.15, 0.15)]), m['steel_l'], 'Details')
# упоры на концах балки, жёлто-чёрные
B.add('beam_stops', K.merge(*[K.box((0.06, 0.2, 0.16), (x, CY, BZ - 0.08)) for x in (PXa - 0.12, PXb + 0.15)]), m['yellow'])

# ---------- электроталь-тельфер ----------
TXc = -0.6
HOOK_Z = 1.85
RK.telpher(B, TEL, (TXc, CY, BZ), 'X', '', HOOK_Z, flip=-1)

# ---------- манипулятор на поворотной тумбе ----------
AX, AY = 0.8, 0.72
TIP_T = Vector((TXc + 0.42, CY - 0.18, 1.62))        # куда смотрит горелка: к корпусу на крюке
dv = Vector((TIP_T.x - AX, TIP_T.y - AY, 0.0)).normalized()
av = Vector((-dv.y, dv.x, 0.0))                     # ось суставов (горизонтальная, поперёк руки)
YAW = math.degrees(math.atan2(av.y, av.x))
up = Vector((0, 0, 1))
base = Vector((AX, AY, DZ))
B.add('arm_pedestal', K.merge(K.box((0.82, 0.82, 0.08), (AX, AY, DZ + 0.04), r=0.02, rot=(0, 0, YAW)),
                              K.cyl((AX, AY, DZ + 0.08), (AX, AY, 0.7), 0.27)), m['iron_c'])
B.add('pedestal_bolts', K.merge(*[RK.hexnut((AX + 0.34 * math.cos(a), AY + 0.34 * math.sin(a), DZ + 0.1), 0.028, 0.04)
                                  for a in [math.radians(YAW) + k * math.pi / 2 + 0.785 for k in range(4)]]), m['steel_l'], 'Details')
# arm_1: карусель (поворот вокруг Z)
Z1 = 0.7
RK.node_w(B, 'arm_1', (AX, AY, Z1))           # поза покоя = единичный поворот (поворот карусели — в сетке)
car_c = base + up * 0.0 - dv * 0.06
B.add('arm_turret', K.merge(K.cyl((AX, AY, Z1), (AX, AY, Z1 + 0.16), 0.33),
                            K.box((0.52, 0.56, 0.46), (car_c.x, car_c.y, Z1 + 0.4), r=0.07, rot=(0, 0, YAW))), m['arm'], 'arm_1')
m1 = base - dv * 0.3 + av * 0.12
B.add('arm_motor_1', K.merge(K.cyl((m1.x, m1.y, Z1 + 0.18), (m1.x, m1.y, Z1 + 0.5), 0.09)), m['graphite'], 'arm_1')
# arm_2: плечо
S = Vector((AX, AY, 1.38)) + dv * 0.08
E = S + dv * 0.32 + up * 1.12
RK.node_w(B, 'arm_2', tuple(S), (0, 0, YAW), parent='arm_1')
B.add('arm_shoulder', K.merge(K.cyl(tuple(S - av * 0.27), tuple(S + av * 0.27), 0.19)), m['arm'], 'arm_2')
B.add('arm_upper', K.beam(tuple(S), tuple(E), 0.24, 0.34, up=tuple(av), r=0.05), m['arm'], 'arm_2')
B.add('arm_motor_2', K.merge(K.cyl(tuple(S + av * 0.27), tuple(S + av * 0.48), 0.12)), m['graphite'], 'arm_2')
bal0 = S - dv * 0.26 - av * 0.2 + up * 0.02
bal1 = S + (E - S) * 0.5 - av * 0.2 - dv * 0.05
B.add('arm_balancer', K.merge(K.HQ['raw_tube']([tuple(bal0), tuple(bal1)], 0.055, 32),
                              K.HQ['raw_tube']([tuple(bal0 - dv * 0.04), tuple(bal0 + (bal1 - bal0) * 0.45)], 0.07, 32)),
      m['graphite'], 'arm_2')
# arm_3: локоть, предплечье, кисть с горелкой
W = E + dv * 1.0 - up * 0.32
fd = (W - E).normalized()
RK.node_w(B, 'arm_3', tuple(E), (0, 0, YAW), parent='arm_2')
B.add('arm_elbow', K.merge(K.cyl(tuple(E - av * 0.22), tuple(E + av * 0.22), 0.16)), m['arm'], 'arm_3')
mp = E - fd * 0.24
B.add('arm_fore', K.merge(K.beam(tuple(mp), tuple(W - fd * 0.06), 0.2, 0.24, up=tuple(av), r=0.04),
                          K.beam(tuple(E - fd * 0.42), tuple(E - fd * 0.1), 0.3, 0.3, up=tuple(av), r=0.05)), m['arm'], 'arm_3')
mots = [K.HQ['raw_tube']([tuple(E - fd * 0.42 + av * o + up * 0.06), tuple(E - fd * 0.58 + av * o + up * 0.06)], 0.05, 32)
        for o in (-0.09, 0.0, 0.09)]
B.add('arm_wrist_motors', K.merge(*mots), m['graphite'], 'arm_3')
B.add('arm_wrist', K.merge(K.cyl(tuple(W - fd * 0.08), tuple(W + fd * 0.08), 0.095),
                           K.cyl(tuple(W + fd * 0.08 - av * 0.09), tuple(W + fd * 0.08 + av * 0.09), 0.085)), m['graphite'], 'arm_3')
T0 = W + fd * 0.1
T1 = T0 + fd * 0.12 - up * 0.1
T2 = T1 + fd * 0.06 - up * 0.2
torch = K.HQ['raw_tube']([tuple(T0), tuple(T1), tuple(T2)], 0.028, 32, cap=False)
noz = K.HQ['raw_lathe']([(0.0, 0.0), (0.03, 0.0), (0.024, -0.09), (0.0, -0.09)], 32)
geo.move(noz, T2)
B.add('arm_torch', K.merge(torch, noz), m['steel_l'], 'arm_3')
TIP = T2 - up * 0.1
# кабель-шланг по руке (Details: тонкий, без внутренних линий)
dress = K2.spline([tuple(base + up * 1.2 - dv * 0.3 - av * 0.24), tuple(S - dv * 0.12 - av * 0.3 + up * 0.25),
                   tuple(E - av * 0.26 + up * 0.12), tuple(E + fd * 0.5 - av * 0.16 + up * 0.14), tuple(W - av * 0.1 + up * 0.08)], 4)
B.add('arm_dress', K.HQ['raw_tube'](dress, 0.022, 10, cap=False), m['rubber'], 'Details')

# ---------- шкаф управления на северной стене, платы, лампы ----------
PX = 1.2                                   # не за стойкой навеса с игровой камеры
PZ = DZ + 1.36
B.add('panel_box', K.box((0.9, 0.26, 1.15), (PX, WY - 0.24, PZ), r=0.025), m['panel_g'])
B.add('panel_door', K.box((0.44, 0.03, 1.06), (PX + 0.62, WY - 0.52, PZ), r=0.01, rot=(0, 0, -62)), m['panel_g'])
B.add('boards', K.merge(*[K.box((0.34, 0.02, 0.22), (PX - 0.17, WY - 0.375, PZ - 0.32 + k * 0.28)) for k in range(3)]), m['pcb'])
B.add('panel_lights', K.merge(*[K.box((0.06, 0.02, 0.035), (PX + 0.18, WY - 0.38, PZ - 0.36 + k * 0.14)) for k in range(6)]),
      m['panel'], 'Details')
B.add('panel_conduit', K.merge(K.HQ['raw_tube']([(PX - 0.25, WY - 0.2, PZ + 0.58), (PX - 0.25, WY - 0.2, DZ + WH)], 0.035, 32),
                               K.HQ['raw_tube']([(PX + 0.25, WY - 0.2, PZ - 0.58), (PX + 0.25, WY - 0.2, DZ + 0.02)], 0.035, 32)),
      m['steel_d'])
# кабель от шкафа к тумбе робота по полу
fl = K2.spline([(PX + 0.25, WY - 0.24, DZ + 0.03), (PX + 0.3, WY - 0.55, DZ + 0.03), (AX + 0.5, AY + 0.22, DZ + 0.03),
                (AX + 0.18, AY + 0.18, DZ + 0.12)], 5)
B.add('floor_cable', K.HQ['raw_tube'](fl, 0.028, 8, cap=False), m['rubber'], 'Details')

# ---------- сварочный аппарат на тележке, баллон ----------
WX_, WY_ = -2.0, -0.95
cart = [K.box((0.62, 0.42, 0.04), (WX_, WY_, 0.34)), K.box((0.62, 0.04, 0.04), (WX_, WY_ - 0.19, 0.14)),
        K.box((0.04, 0.04, 0.3), (WX_ - 0.29, WY_ - 0.19, 0.22)), K.box((0.04, 0.04, 0.3), (WX_ + 0.29, WY_ - 0.19, 0.22)),
        K.box((0.04, 0.04, 0.3), (WX_ - 0.29, WY_ + 0.19, 0.22)), K.box((0.62, 0.04, 0.04), (WX_, WY_ + 0.19, 0.14)),
        K.beam((WX_ + 0.3, WY_ - 0.18, 0.34), (WX_ + 0.46, WY_ - 0.18, 1.02), 0.035, 0.035),
        K.beam((WX_ + 0.3, WY_ + 0.18, 0.34), (WX_ + 0.46, WY_ + 0.18, 1.02), 0.035, 0.035),
        K.HQ['raw_tube']([(WX_ + 0.46, WY_ - 0.2, 1.02), (WX_ + 0.46, WY_ + 0.2, 1.02)], 0.02, 32)]
B.add('welder_cart', K.merge(*cart), m['steel_d'])
B.add('welder_wheels', K.merge(*[K.disc((WX_ + 0.2, WY_ + s * 0.24, DZ + 0.13), 0.13, 0.05, 'Y') for s in (-1, 1)]), m['rubber'])
B.add('welder', K.box((0.52, 0.38, 0.44), (WX_, WY_, 0.58), r=0.035), m['blue'])
B.add('welder_face', K.merge(*[K.HQ['raw_disc']((WX_ - 0.13 + k * 0.13, WY_ - 0.2, 0.64), 0.035, 0.03, 'Y', 16) for k in range(3)],
                             *[K.box((0.3, 0.012, 0.018), (WX_, WY_ - 0.192, 0.47 + k * 0.035)) for k in range(3)]),
      m['graphite'], 'Details')
GBx, GBy = WX_ - 0.15, WY_ + 0.42
B.add('gas_bottle', K.merge(K2.lathe_at([(0.0, 0.0), (0.12, 0.0), (0.12, 1.0), (0.075, 1.12), (0.0, 1.16)], (GBx, GBy, DZ)),
                            K.HQ['raw_tube']([(GBx, GBy, DZ + 1.16), (GBx, GBy, DZ + 1.24)], 0.022, 32)), m['graphite'])
B.add('gas_valve', K.merge(K.HQ['raw_disc']((GBx, GBy, DZ + 1.25), 0.04, 0.02, 'Z', 16)), m['steel_l'], 'Details')
wc1 = K2.spline([(WX_ + 0.2, WY_ - 0.2, 0.5), (WX_ + 0.55, WY_ - 0.55, DZ + 0.03), (TXc - 0.4, CY - 0.75, DZ + 0.03),
                 (TXc + 0.1, CY - 0.55, DZ + 0.03)], 5)
wc2 = K2.spline([(WX_ + 0.05, WY_ - 0.2, 0.45), (WX_ + 0.25, WY_ - 0.6, DZ + 0.03), (WX_ + 0.9, WY_ - 0.4, DZ + 0.03),
                 (AX - 0.25, AY - 0.1, DZ + 0.03)], 5)
B.add('weld_cables', K.merge(K.HQ['raw_tube'](wc1, 0.02, 8, cap=False), K.HQ['raw_tube'](wc2, 0.02, 8, cap=False)),
      m['rubber'], 'Details')

# ---------- стол с тисками и ящиком ядра (правый передний угол) ----------
TX, TY, TZ = 2.05, -1.25, 0.95
tf = [K.box((0.06, 0.06, TZ - DZ - 0.05), (TX + dx, TY + dy, DZ + (TZ - DZ - 0.05) / 2)) for dx in (-0.57, 0.57) for dy in (-0.29, 0.29)]
tf += [K.box((1.16, 0.05, 0.05), (TX, TY + 0.29, 0.4)), K.box((1.16, 0.05, 0.05), (TX, TY - 0.29, 0.4)),
       K.box((1.17, 0.57, 0.025), (TX, TY, 0.4))]
RK.mill(B, 'table_frame', tf)
B.add('table_top', K.box((1.34, 0.72, 0.05), (TX, TY, TZ - 0.025), r=0.01), K2.roll_mat('x'))
VX = TX - 0.42
B.add('vise', K.merge(K.box((0.15, 0.22, 0.09), (VX, TY - 0.2, TZ + 0.045), r=0.015),
                      K.box((0.2, 0.06, 0.15), (VX, TY - 0.33, TZ + 0.075), r=0.015),
                      K.box((0.2, 0.06, 0.15), (VX, TY - 0.1, TZ + 0.075), r=0.015)), m['blue'])
B.add('vise_screw', K.merge(K.HQ['raw_tube']([(VX, TY - 0.36, TZ + 0.06), (VX, TY - 0.47, TZ + 0.06)], 0.016, 32),
                            K.HQ['raw_tube']([(VX - 0.09, TY - 0.47, TZ + 0.06), (VX + 0.09, TY - 0.47, TZ + 0.06)], 0.01, 16)),
      m['steel_l'], 'Details')
QX, QY = TX + 0.22, TY - 0.02
B.add('core_box', K.merge(K.box((0.46, 0.36, 0.04), (QX, QY, TZ + 0.02)),
                          K.box((0.46, 0.04, 0.16), (QX, QY - 0.16, TZ + 0.1)), K.box((0.46, 0.04, 0.16), (QX, QY + 0.16, TZ + 0.1)),
                          K.box((0.04, 0.32, 0.16), (QX - 0.21, QY, TZ + 0.1)), K.box((0.04, 0.32, 0.16), (QX + 0.21, QY, TZ + 0.1))),
      m['steel_d'])
B.add('core_pad', K.box((0.38, 0.28, 0.08), (QX, QY, TZ + 0.08), r=0.03), m['canvas'])
B.add('core_socket', K2.lathe_raw([(0.0, 0.014), (0.085, 0.014), (0.085, 0.0)], (QX, QY, TZ + 0.11), 64), m['glow'])
B.add('parts_bin', K.box((0.5, 0.42, 0.3), (TX + 0.15, TY + 0.02, 0.55), r=0.02), m['blue'])

# ---------- пустышки ----------
B.empty('slot_1', (TXc, -1.25, DZ))
B.empty('core_socket', (QX, QY, TZ + 0.13))
B.empty('fx_weld', tuple(TIP))
B.empty('use', (TX + 0.1, TY - 0.85, 0), K.FACE_N)
B.empty('bubble', (TXc, CY, ZF + 0.55))
B.empty('ready', (TXc + 0.3, -1.0, 2.7))

KP.tris_by_node(B)
RK.report(B)
B.save(os.path.join(HERE, 'assembly_rig_3.blend'))

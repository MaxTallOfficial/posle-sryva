# Верстак ур. 5 — workbench_5 (Каталог 2.2, таблица уровней): эпоха «ладно». Оболочка — белые панели корпорации
# Опекуна с янтарной полосой, тот же язык, что у assembly_rig_5 (решение пользователя 2026-12-07): две белые
# рамы-ребра со скруглённым плечом — от пятки у задней стены вверх и вперёд консолью, без передних стоек; крыша
# из трёх белых панелей перетекает по дуге в заднюю стену; панели на тёмной основе, сквозная янтарная полоса по
# задней и западной стенам, по рёбрам и по передней кромке, на кромке — знак-дуга Опекуна. Профиль с круглым
# затылком и открытый фасад отличают уровень от плоской будки на четырёх стойках (ур. 4) с игровой камеры и с 20 м.
# Справа — клетка Фарадея из медной сетки (куб около 1 м на стальном поддоне) для проверки ЭМИ; под столом —
# полка с 4 силовыми модулями; на крыше — солнечная панель и янтарный фонарь Опекуна; стол из тёмной
# легированной стали, синие тиски — примета верстака.
# Площадка 3 × 2,5 м → 2 × 2 клетки (3 × 3 м). Фасад — юг (−Y). Высота с фонарём 3,2 м.
# Тона: белые панели / тёмная сталь и графит / медная сетка клетки; акцент — янтарь.
# Подвижное: vise (винт тисков), cage_door (дверца клетки, петли СПРАВА, ось Z: открывается наружу поворотом
# на +100° вокруг вертикали, до точки use не достаёт), arc_glow (дуга внутри клетки — материал WB5Arc),
# lamp (лампа под крышей, WB5Lamp), beacon (янтарный фонарь, WB5Beacon; тем же материалом — янтарные полосы
# оболочки и модулей). Пустышка fx_arc — центр клетки.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/workbench_5/build_workbench_5.py        (→ workbench_5.blend)
#   art/source/lib/brun.sh -f art/source/workbench_5/workbench_5.blend art/source/workbench_5/export_workbench_5.py
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/workbench_5.glb cells=2x2 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/workbench_5.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
# белая порошковая краска — как на станке ур. 5 (тот же цвет и плитка powder_white с залеченным швом)
K.PAL['white_pc'] = (os.path.join(HERE, '..', 'assembly_rig_3', 'tiles', 'powder_white'), '#EAE8E1', 0.2, 2.3,
                     dict(under='#BDBAB0', fade='#F1ECDA'), dict(contrast=1.0, bump=0.08))
B = K.Building('workbench_5', cells=(2, 2))
m = K2.mats('alloy', 'steel_d', 'steel_l', 'blue', 'rubber', 'graphite', 'glass_c', 'tin', 'rust',
           'white_p', 'solar')
# edge_thr выше шума: на широких фасках белых коробок «скол по ребру» ложился серым прямоугольником
m['white'] = K2.mat_x('white_pc', name='B_white_w', z=(0.1, 0.6), dirt=0.3, fade=0.3, edge_thr=2.0)
m['white_r'] = K2.mat_x('white_pc', name='B_white_r', dirt=0.0, fade=0.5, spec=dict(seed=0.37), edge_thr=2.0)
m['lamp'] = K.mat('enamel', name='WB5Lamp', emit=('#FFC36B', 3.0))
m['arc'] = K2.mat('white_p', name='WB5Arc', emit=('#9ED8FF', 3.0))
m['beacon'] = K2.mat_x('amber_g', name='WB5Beacon', emit=('#FFB030', 3.0), dirt=0.0)    # янтарное стекло фонаря и полосок
# круг правок: модули — белый пластик мягче, грязь по низу нижнего ряда; медь клетки — светлая, блик, патина только в узлах
m['white_mod'] = K2.mat_x('white_p', name='B_white_mod', z=(0.06, 0.26), dirt=0.45, fade=0.5, spec=dict(lo=0.2))
B.node('Details')
GX0_ = 0.35                                   # левый край клетки (кабели модулей)
m['cu'] = K2.mat_x('copper_b', name='B_copper_cage', dirt=0.25,
                   extra=K2.chain(K2.patina_at([0.12, 1.12]), K2.sheen('#FFE0C4', 0.5, 0.62, 0.95)), spec=dict(hi=2.0))

# ---------- оболочка: две белые рамы со скруглённым плечом, крыша консолью, задняя и западная стены ----------
XL, XR = -1.30, 1.30                          # оси рам
YB = 1.02                                     # плоскость задней стены
YF, ZF = -0.98, 2.76                          # передний край крыши
AR, ACY, ACZ = 0.62, 0.40, 2.02               # дуга затылка (центр в плоскости YZ)
ZS_ = ACZ + AR                                # верх дуги — начало плоской крыши
SZ = 1.45                                     # сквозная янтарная полоса


def roof_z(y):
    """средняя линия крыши (плоская часть)"""
    return ZF + (y - YF) * (ZS_ - ZF) / (ACY - YF)


def profile(z0=0.0, yf=YF, off=0.0, n=12):
    """средняя линия оболочки в плоскости YZ тремя участками: стойка, дуга, плоская часть; off — наружу.
    Участки — отдельные детали: сплошная Г-образная боковина давала в атласе пустые «рогалики»"""
    arc = K2.arc_pts(ACY, ACZ, AR + off, 0, 90, n)
    return [[(YB + off, z0), (YB + off, ACZ)], arc, [(ACY, ZS_ + off), (yf, roof_z(yf) + off)]]


def yz(parts, x0, x1, t):
    """лента вдоль участков профиля (y, z) шириной по X от x0 до x1 и толщиной t"""
    return K.merge(*[IT.xf(K2.ribbon(q, -x1, -x0, t), Matrix.Rotation(math.radians(90), 4, 'Z'))
                     for q in parts if math.dist(q[0], q[-1]) > 0.02])


RW, RT_ = 0.16, 0.18                          # рама: ширина по X и толщина профиля
for x, sfx in ((XL, '_w'), (XR, '_e')):
    B.add('rib' + sfx, yz(profile(0.16, YF + 0.02), x - RW / 2, x + RW / 2, RT_), m['white'])
    B.add('rib_shoe' + sfx, K.box((0.24, 0.3, 0.2), (x, YB, 0.1), r=0.03), m['graphite'])
    out = x + (RW / 2 + 0.004) * (1 if x > 0 else -1)
    B.add('rib_strip' + sfx, yz(profile(0.34, YF + 0.04), out - 0.006, out + 0.006, 0.05), m['beacon'], 'Details')
    B.add('rib_joint' + sfx, K.merge(K.box((RW + 0.006, RT_ + 0.006, 0.018), (x, YB, ACZ)),
                                     K.box((RW + 0.006, 0.018, RT_ + 0.006), (x, ACY, ZS_))), m['graphite'], 'Details')

# крыша и затылок: три белые панели на тёмной основе (швы — основа в зазорах)
xa, xb = XL + RW / 2, XR - RW / 2
sheets = []
for k in range(3):
    w = (xb - xa) / 3
    sheets.append(yz(profile(1.98, YF + 0.03), xa + w * k + 0.012, xa + w * (k + 1) - 0.012, 0.08))
B.add('roof', K.merge(*sheets), m['white_r'])
B.add('roof_core', yz(profile(1.98, YF + 0.05, -0.012), xa - 0.01, xb + 0.01, 0.036), m['graphite'], uvw=0.35)

# стены: тёмная основа, белые панели в два яруса, между ярусами — янтарная полоса (видна внутри и снаружи)
K.HQ['bevel_seg'] = 1
pan = []
WS = -0.42                                    # передний край западной стены
for z0, z1 in ((0.22, SZ - 0.06), (SZ + 0.06, 2.0)):
    w = (xb - xa) / 3
    pan += [K.box((w - 0.03, 0.09, z1 - z0), (xa + w * (i + 0.5), YB, (z0 + z1) / 2), r=0.022) for i in range(3)]
    w = (YB - 0.07 - WS) / 2
    pan += [K.box((0.09, w - 0.03, z1 - z0), (XL, WS + w * (i + 0.5), (z0 + z1) / 2), r=0.022) for i in range(2)]
K.HQ['bevel_seg'] = 2
B.add('walls', K.merge(*pan), m['white'])
B.add('wall_core', K.merge(K.box((xb - xa, 0.05, 1.84), ((xa + xb) / 2, YB, 1.1)),
                           K.box((0.05, YB - 0.07 - WS, 1.84), (XL, (WS + YB - 0.07) / 2, 1.1)),
                           K.box((xb - xa, 0.14, 0.22), ((xa + xb) / 2, YB, 0.11)),
                           K.box((0.14, YB - 0.07 - WS, 0.22), (XL, (WS + YB - 0.07) / 2, 0.11)),
                           K.box((0.12, 0.07, 1.96), (XL, WS - 0.02, 0.98), r=0.015),           # торец западной стены
                           K.box((0.08, YB - WS, 0.05), (XL, (WS + YB) / 2, 2.02))), m['graphite'], uvw=0.35)
B.add('wall_strip', K.merge(K.box((xb - xa - 0.02, 0.105, 0.07), ((xa + xb) / 2, YB, SZ)),
                            K.box((0.105, YB - 0.1 - WS, 0.07), (XL, (WS + YB - 0.1) / 2, SZ))), m['beacon'], 'Details')

# передняя кромка крыши: белый козырёк с янтарной полосой и знак-дуга Опекуна
B.add('fascia', K.box((XR - XL + RW, 0.11, 0.22), (0, YF, ZF - 0.01), r=0.04), m['white_r'])
B.add('fascia_strip', K.box((XR - XL - 0.06, 0.012, 0.06), (0, YF - 0.058, ZF - 0.035)), m['beacon'], 'Details')
B.add('sign', K.box((0.54, 0.08, 0.34), (-0.2, YF - 0.05, ZF + 0.01), r=0.045), m['graphite'])
B.add('sign_arc', K2.ribbon(K2.arc_pts(-0.2, ZF - 0.07, 0.15, 10, 170, 18), YF - 0.102, YF - 0.088, 0.05),
      m['beacon'], 'Details')

# задняя сторона: люк обслуживания и жалюзи
B.add('back_hatch', K.merge(K.box((0.62, 0.04, 0.86), (-0.55, YB + 0.065, 0.76), r=0.015),
                            *[K.box((0.5, 0.025, 0.03), (0.45, YB + 0.058, 0.62 + 0.1 * k)) for k in range(4)],
                            K.box((0.05, 0.04, 0.18), (-0.34, YB + 0.095, 0.76))), m['graphite'], 'Details')

# ---------- солнечная панель на крыше и янтарный фонарь ----------
SPX, SPY = -0.45, 0.05
fr, gl = K2.solar_panel((SPX, SPY, roof_z(SPY) + 0.42), 1.5, 0.95, 28)
B.add('solar_frame', fr, K2.roll_mat('x'))
B.add('solar_glass', gl, m['solar'])
_s = math.sin(math.radians(28))
B.add('solar_legs', K.merge(*[K.cyl((SPX + dx, SPY + dy, roof_z(SPY + dy) + 0.02), (SPX + dx, SPY + dy, roof_z(SPY) + 0.42 + dy * _s - 0.03),
                                    0.025, 6) for dx in (-0.6, 0.6) for dy in (-0.36, 0.36)]), m['steel_d'])
BX, BY = 1.2, -0.88
B.add('beacon_post', K.cyl((BX, BY, roof_z(BY)), (BX, BY, 3.0), 0.03, 8), m['steel_d'])
B.node('beacon', (BX, BY, 3.0))
B.add('beacon_cap', K.merge(K.disc((BX, BY, 3.0), 0.09, 0.03, 'Z', 12), K.disc((BX, BY, 3.2), 0.1, 0.04, 'Z', 12)),
      m['white_p'], 'beacon')
B.add('beacon_glass', K.cyl((BX, BY, 3.015), (BX, BY, 3.18), 0.075, 12), m['beacon'], 'beacon')
CX_ = SPX + 0.6                               # кабель панели — коротко в гермоввод на крыше за ней
B.add('solar_gland', K.box((0.14, 0.1, 0.06), (CX_, 0.5, ZS_ + 0.05), r=0.015), m['graphite'], 'Details')
B.add('solar_cable', K.tube(K2.spline([(CX_, SPY + 0.3, roof_z(SPY) + 0.52), (CX_, 0.5, roof_z(SPY) + 0.34), (CX_, 0.5, ZS_ + 0.06)], 5),
                            0.016, 8, cap=False), m['rubber'], 'Details')

# ---------- стол из тёмной стали, синие тиски ----------
TZ = 0.92
TX0, TX1, TY0, TY1 = -1.24, 0.2, -0.62, 0.15
B.add('bench_top', K.box((TX1 - TX0, TY1 - TY0, 0.07), ((TX0 + TX1) / 2, (TY0 + TY1) / 2, TZ - 0.035), r=0.012),
      m['alloy'])
fr = []
for x in (TX0 + 0.06, TX1 - 0.06):
    for y in (TY0 + 0.06, TY1 - 0.06):
        fr.append(K.box((0.08, 0.08, TZ - 0.07), (x, y, (TZ - 0.07) / 2)))
    fr.append(K.box((0.06, TY1 - TY0 - 0.12, 0.06), (x, (TY0 + TY1) / 2, 0.24)))
B.add('bench_frame', K.merge(*fr), m['alloy'])
VX, VY = -0.15, TY0
B.add('vise_body', K.merge(K.box((0.26, 0.36, 0.12), (VX, VY + 0.12, TZ + 0.06), r=0.02),
                           K.box((0.34, 0.1, 0.22), (VX, VY + 0.03, TZ + 0.17), r=0.025),
                           K.box((0.34, 0.1, 0.22), (VX, VY - 0.15, TZ + 0.17), r=0.025),
                           K.box((0.15, 0.24, 0.09), (VX, VY - 0.06, TZ + 0.075), r=0.012)), m['blue'])
B.node('vise', (VX, VY - 0.22, TZ + 0.14))
B.node('vise_screw', (VX, VY - 0.22, TZ + 0.14), parent='vise')
B.add('vise_screw',K.merge(K.cyl((VX, VY - 0.2, TZ + 0.14), (VX, VY - 0.33, TZ + 0.14), 0.028, 8),
                            K.cyl((VX - 0.2, VY - 0.33, TZ + 0.14), (VX + 0.2, VY - 0.33, TZ + 0.14), 0.017, 6),
                            K.disc((VX - 0.21, VY - 0.33, TZ + 0.14), 0.032, 0.035, 'X', 8),
                            K.disc((VX + 0.21, VY - 0.33, TZ + 0.14), 0.032, 0.035, 'X', 8)), K2.roll_mat('x'), 'vise_screw')
B.node('workpiece', (VX, VY - 0.06, TZ + 0.26))
B.add('workpiece', K.box((0.5, 0.04, 0.07), (VX, VY - 0.06, TZ + 0.3)), m['rust'], 'workpiece')
# на столе — тестер в белом корпусе с экраном
B.add('tester', K.box((0.36, 0.26, 0.2), (-0.75, -0.05, TZ + 0.1), r=0.03), m['white_p'])
B.add('tester_screen', K.box((0.24, 0.02, 0.1), (-0.75, -0.185, TZ + 0.12)), K.mat('glass'),
      'Details')

# ---------- открытая полка под столом: 2 × 2 силовых модуля (рецепт: 4 модуля), янтарные полоски к камере ----------
SX0, SX1 = TX0 + 0.1, TX0 + 0.74
SY0, SY1 = TY0 + 0.05, TY1 - 0.04
shelf = [K.box((0.03, SY1 - SY0, 0.8), (x, (SY0 + SY1) / 2, 0.42)) for x in (SX0, SX1)]
shelf += [K.box((SX1 - SX0 + 0.03, SY1 - SY0, 0.025), ((SX0 + SX1) / 2, (SY0 + SY1) / 2, z)) for z in (0.05, 0.46)]
B.add('module_shelf', K.merge(*shelf), m['steel_d'])
mods, lights, cab = [], [], []
for z in (0.065, 0.475):
    for k in range(2):
        x = SX0 + 0.17 + k * 0.3
        mods.append(K.box((0.26, 0.34, 0.33), (x, SY0 + 0.19, z + 0.165), r=0.03))
        lights.append(K.box((0.16, 0.02, 0.035), (x, SY0 + 0.012, z + 0.25)))
        lights.append(K.box((0.05, 0.02, 0.035), (x - 0.08, SY0 + 0.012, z + 0.18)))
        # кабели от модулей к клетке: за полкой вниз, по полу к основанию клетки
        cab.append(K.HQ['raw_tube'](K2.spline([(x, SY0 + 0.37, z + 0.2), (x + 0.04, SY1 + 0.05, max(0.03, z - 0.1)),
                                               (x + 0.3, SY1 + 0.1, 0.016), (0.05, 0.2 + 0.03 * k, 0.016),
                                               (GX0_ - 0.08, 0.05 + 0.03 * k + 0.06 * (z > 0.2), 0.03),
                                               (GX0_ - 0.04, 0.05 + 0.03 * k + 0.06 * (z > 0.2), 0.07)], 2), 0.012, 8, cap=False))
B.add('modules', K.merge(*mods), m['white_mod'])
B.add('module_lights', K.merge(*lights), m['beacon'], 'Details')
B.add('module_cables', K.merge(*cab), m['rubber'], 'Details')

# ---------- клетка Фарадея из медной сетки ----------
GX0, GX1, GY0, GY1 = 0.35, 1.25, -0.45, 0.5
GZ0, GZ1 = 0.12, 1.12
B.add('cage_base', K.box((GX1 - GX0 + 0.1, GY1 - GY0 + 0.1, 0.12), ((GX0 + GX1) / 2, (GY0 + GY1) / 2, 0.06), r=0.015),
      m['steel_d'])
TR_ = 0.02                                   # медная трубка рамы
cub = [((x, y, GZ0), (x, y, GZ1)) for x in (GX0, GX1) for y in (GY0, GY1)]
cub += [((GX0, y, z), (GX1, y, z)) for y in (GY0, GY1) for z in (GZ0, GZ1)]
cub += [((x, GY0, z), (x, GY1, z)) for x in (GX0, GX1) for z in (GZ0, GZ1)]
B.add('cage_frame', K.merge(*[K.HQ['raw_tube']([a, b], TR_, 32) for a, b in cub]), m['cu'])
BR_, PITCH = 0.0079, 0.07                     # прутья Ø 1,6 см (правило мелкого: 16 граней), шаг 7 см


def bars(a0, a1, fn):
    n = max(2, int(round((a1 - a0) / PITCH)))
    return [fn(a0 + (a1 - a0) * i / n) for i in range(1, n)]


rods = bars(GX0, GX1, lambda x: K.HQ['raw_tube']([(x, GY1, GZ0), (x, GY1, GZ1)], BR_, 16, cap=False))
rods += bars(GY0, GY1, lambda y: K.HQ['raw_tube']([(GX0, y, GZ0), (GX0, y, GZ1)], BR_, 16, cap=False))
rods += bars(GY0, GY1, lambda y: K.HQ['raw_tube']([(GX1, y, GZ0), (GX1, y, GZ1)], BR_, 16, cap=False))
rods += bars(GX0, GX1, lambda x: K.HQ['raw_tube']([(x, GY0, GZ1), (x, GY1, GZ1)], BR_, 16, cap=False))
ZS = (GZ0 + (GZ1 - GZ0) / 3, GZ0 + 2 * (GZ1 - GZ0) / 3)
for z in ZS:                                  # плоские стяжки поперёк прутьев
    rods += [K.box((GX1 - GX0, 0.006, 0.022), ((GX0 + GX1) / 2, GY1 + 0.009, z)),
             K.box((0.006, GY1 - GY0, 0.022), (GX0 - 0.009, (GY0 + GY1) / 2, z)),
             K.box((0.006, GY1 - GY0, 0.022), (GX1 + 0.009, (GY0 + GY1) / 2, z))]
B.add('cage_mesh', K.merge(*rods), m['cu'])
# дверца (лицевая сторона), петли СПРАВА — ось Z у GX1: наружу открывается поворотом +100° вокруг вертикали и не
# достаёт до героя в use (при левых петлях свободный край проходил через него)
B.node('cage_door', (GX1 - 0.03, GY0 - 0.02, GZ0))
DY_ = GY0 - 0.02
dx0, dx1, dz0, dz1 = GX0 + 0.05, GX1 - 0.05, GZ0 + 0.05, GZ1 - 0.05
door = [K.HQ['raw_tube']([(dx0, DY_, dz0), (dx1, DY_, dz0), (dx1, DY_, dz1), (dx0, DY_, dz1), (dx0, DY_, dz0 - 0.001)], 0.016, 32, cap=False)]
door += bars(dx0, dx1, lambda x: K.HQ['raw_tube']([(x, DY_, dz0), (x, DY_, dz1)], BR_, 16, cap=False))
door += [K.box((dx1 - dx0, 0.006, 0.022), ((dx0 + dx1) / 2, DY_ - 0.009, z)) for z in ZS]
B.add('cage_door', K.merge(*door), m['cu'], 'cage_door')
B.add('cage_hinges', K.merge(*[K.box((0.06, 0.05, 0.1), (GX1 - 0.03, DY_, z), r=0.012) for z in (dz0 + 0.14, dz1 - 0.14)]),
      m['graphite'], 'cage_door')
B.add('cage_handle', K.box((0.04, 0.06, 0.18), (GX0 + 0.1, GY0 - 0.06, 0.62)), m['graphite'], 'cage_door')
# внутри: изолятор-стойка, на нём граната-«образец»; разрядник (два электрода) — дуга между ними
CX, CY = (GX0 + GX1) / 2, (GY0 + GY1) / 2
B.add('cage_stand', K.merge(K.cyl((CX, CY, GZ0), (CX, CY, 0.42), 0.05, 10), K.disc((CX, CY, 0.43), 0.14, 0.03, 'Z', 14)),
      m['white_p'])
B.add('cage_sample', K.merge(K2.sphere((CX, CY, 0.53), 0.08), K.cyl((CX, CY, 0.6), (CX, CY, 0.66), 0.03, 8)),
      K.mat('olive'))
B.add('electrodes', K.merge(K.cyl((GX0 + 0.12, CY + 0.3, GZ1), (CX - 0.12, CY + 0.12, 0.8), 0.02, 6),
                            K.cyl((GX1 - 0.12, CY + 0.3, GZ1), (CX + 0.12, CY + 0.12, 0.8), 0.02, 6),
                            K2.sphere((CX - 0.12, CY + 0.12, 0.8), 0.04, 1), K2.sphere((CX + 0.12, CY + 0.12, 0.8), 0.04, 1)),
      m['cu'])
B.node('arc_glow', (CX, CY + 0.12, 0.8))
arc = K.tube([(CX - 0.09, CY + 0.12, 0.8), (CX - 0.04, CY + 0.12, 0.85), (CX + 0.02, CY + 0.12, 0.77),
              (CX + 0.09, CY + 0.12, 0.81)], 0.016, 5)
B.add('arc', arc, m['arc'], 'arc_glow')
B.add('cage_ground', K.tube([(GX1, GY1 - 0.05, 0.2), (GX1 + 0.05, GY1 + 0.05, 0.05), (GX1 + 0.02, GY1 + 0.25, 0.02)], 0.012, 5),
      m['cu'], 'Details')

# ---------- лампа под крышей над столом ----------
QX, QY = -0.6, -0.4
B.node('lamp', (QX, QY, roof_z(QY) - 0.05))
B.add('lamp_body', K.merge(K.box((0.7, 0.14, 0.06), (QX, QY, roof_z(QY) - 0.1), r=0.02),
                           K.cyl((QX - 0.3, QY, roof_z(QY) - 0.07), (QX - 0.3, QY, roof_z(QY)), 0.01, 4),
                           K.cyl((QX + 0.3, QY, roof_z(QY) - 0.07), (QX + 0.3, QY, roof_z(QY)), 0.01, 4)),
      m['white_p'], 'lamp')
B.add('lamp_tube', K.box((0.62, 0.08, 0.02), (QX, QY, roof_z(QY) - 0.135)), m['lamp'], 'lamp')

# ---------- пустышки ----------
B.empty('use', (0.15, -1.3, 0), K.FACE_N)
B.empty('bubble', (-0.4, 0.0, 3.5))
B.empty('ready', (-0.75, -1.45, 2.1))
B.empty('out_top', (-1.0, -0.4, TZ))
B.empty('out_top_2', (-0.5, -0.42, TZ))
B.empty('fx_work', (VX, VY - 0.06, TZ + 0.34))
B.empty('fx_arc', (CX, CY, 0.62))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'workbench_5.blend'))

# Станок ур. 5 — assembly_rig_5 (Каталог 2.5, таблица уровней): эпоха «ладно». Сервисный стенд Опекуна на два
# пролёта: спереди — одна широкая белая арка со скруглёнными плечами (без средней стойки — отличие от портала ур. 4),
# по ней идёт янтарная световая полоса, в центре — знак-дуга Опекуна; стены — белые пластиковые панели с тёмными
# швами и сквозной янтарной полосой; между пролётами — белая башня, на ней стеклянный колпак, в нём на подставке
# светится ядро босса 2-го тира (рецепт виден: та же вещь, что предмет core_boss_2 — светлое янтарное тело с ярким кольцом, медная обмотка,
# два белых изолятора); к башне сходятся кабели от стойки с четырьмя силовыми модулями (рецепт: те
# же жёлтые блоки, что предмет part_power); на крыше — две солнечные панели; в каждом пролёте — кран-балка с талью в
# гладком кожухе и круглая тумба с гнездом ядра.
# Стекло колпака повёрнуто внутрь (материал односторонний): видна только дальняя от камеры половина, ядро открыто
# с любого поворота постройки.
# Площадка 6 × 5 м → 4 × 3 клетки (6 × 4,5 м), как у ур. 1–4. Фасад — юг (−Y).
# Круг качества: плитки Gemini через look (белый пластик, литой бетон, прокат с окалиной, воронёная сталь, медь),
# сетка солнечных ячеек, витки обмотки, полосы модулей и разметка мест — нодами; круглое 64 (мелочь 32/16).
# Тона: белый пластик и солнечные панели / тёмная сталь / янтарное ядро под колпаком.
# Подвижное: boss_core (ядро «дышит» — материал BossCore, янтарь; узел вращается медленно вокруг Z),
# trolley/hoist/chain/hook и *_2, core_socket / core_socket_2 (CoreGlow), bay_lamp_1 / bay_lamp_2 и полосы
# light_strip (Rig5Lamp, янтарь), core_dome (стекло колпака, слабый отсвет BossCore); пустышки slot_1, slot_2,
# fx_weld, fx_weld_2, fx_core.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/assembly_rig_5/build_assembly_rig_5.py        (→ assembly_rig_5.blend)
#   art/source/lib/brun.sh -f art/source/assembly_rig_5/assembly_rig_5.blend art/source/assembly_rig_5/export_assembly_rig_5.py
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/assembly_rig_5.glb cells=4x3 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/assembly_rig_5.glb kind=building
import bpy, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'rig_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'assembly_rig_3'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT
from lib.nodes import hx, fm, mixc, maprange, sepxyz, texco, vm
import rig_kit as RK

K.reset()
K.hq()
K2.install_hq()
K.PAL['concrete_c'] = (RK.tile('concrete_poured'), '#777B80', 0.15, 2.4, dict(under='#8C8F92', fade='#82868B'), dict(contrast=0.7, along='X'))
# белый пластик — порошковая плитка с залеченным швом: у plastic_ivory на больших панелях выходил «мрамор»
K.PAL['white_p'] = (RK.tile('powder_white'), '#EAE8E1', 0.2, 2.3, dict(under='#BDBAB0', fade='#F1ECDA'), dict(contrast=1.0, bump=0.08))
K.PAL['copper_w'] = ('tin_plate', '#C4733A', 0.0, 0.5, dict(under='#A85E2C', fade='#D48850'), dict(contrast=0.6))

B = K.Building('assembly_rig_5', cells=(4, 3))
m = K2.mats('steel_d', 'steel_l', 'graphite', 'rubber', 'canvas', 'steel', 'hz_k')
CXc, CYc = 0.0, 0.62
RZ = 3.95                                            # верх башни (низ кольца колпака)
SLOTS = ((-1.45, -0.85), (1.3, -0.85))
m['white'] = K2.mat_x('white_p', name='B_white_w', z=(0.12, 0.6), dirt=0.3, fade=0.3)
m['white_r'] = K2.mat_x('white_p', name='B_white_r', dirt=0.0, fade=0.55, spec=dict(seed=0.37))
m['floor'] = K2.mat_x('concrete_c', z=(0.0, 0.0), dirt=0.0, extra=RK.floor_frames(SLOTS, (0.95, 0.85)))
m['solar'] = K2.mat_x('solar', dirt=0.1, fade=0.0,
                      extra=K2.chain(K2.sheen('#8FB0E0', 0.35, 0.55, 1.0),
                                     RK.grid_lines('xy', (0.2, 0.2), 0.014, '#AEB9C8', 0.9, k=(1.0, 1 / math.cos(math.radians(25))))))
m['coil'] = K2.mat_x('copper_w', dirt=0.0, fade=0.0, extra=RK.grid_lines('z', (0.024,), 0.008, '#5A2E14', 0.85))


def module_stripes(nt, p, n, c):
    """чёрные вертикальные полосы в нижней части лицевой стороны модуля — как у предмета part_power"""
    x, y, z = sepxyz(nt, p)
    tot = None
    for z0 in MOD_Z:
        b = fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', z, z0 + 0.04), fm(nt, 'LESS_THAN', z, z0 + 0.15))
        tot = b if tot is None else fm(nt, 'MAXIMUM', tot, b)
    st = fm(nt, 'GREATER_THAN', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, 10.0), 0.1)), 0.66)
    front = fm(nt, 'GREATER_THAN', fm(nt, 'MULTIPLY', sepxyz(nt, nt.nodes.new('ShaderNodeNewGeometry').outputs['Normal'])[1], -1.0), 0.5)
    return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', tot, st), front), c, hx('#202226'))


DZ = 0.12
MOD_Z = (DZ + 0.44, DZ + 1.04)
m['module'] = K2.mat_x('hz_y', name='B_module', dirt=0.0, fade=0.2, extra=module_stripes)
m['glow'] = K.mat('rust', name='CoreGlow', emit=('#FFB030', 0.0))
m['lamp'] = K2.mat('white_p', name='Rig5Lamp', emit=('#FFB030', 3.0))
# стекло колпака — светлое холодное, почти без цвета (база BossCore), ядро — светлое янтарное тело
K.PAL['glass_cold'] = ('glass_frosted', '#E4ECF1', 0.1, 0.9, dict(under='#D6DFE5', fade='#EEF3F6'), dict(contrast=0.35))
K.PAL['amber_c'] = ('plastic_amber', '#F4BC64', 0.3, 0.4, dict(under='#D89A40', fade='#F8CC80'), dict(contrast=0.5))
m['boss'] = K2.mat_x('glass_cold', name='BossCore', dirt=0.0, fade=0.0, emit=('#FFA020', 3.0))
m['amber'] = K2.mat_x('amber_c', name='B_core_amber', dirt=0.0, fade=0.0, extra=K2.sheen('#FFF0D0', 0.5, 0.7, 0.98))
GZ, GR, GH = RZ + 0.32, 0.55, 0.10                   # колпак: на 28 % шире прежнего и на 0,18 м выше над крышей
CR, CH = 0.2, 0.36
CZ = GZ + 0.04
CC = (CXc, CYc, CZ + 0.2)                            # центр яркого кольца ядра
# свечение BossCore: щели ядра — ярко, стекло колпака — слабый тёплый отсвет, гуще у подставки
_nt = m['boss'].node_tree
_p = texco(_nt, None).outputs['Object']
_x, _y, _z = sepxyz(_nt, _p)
_r = fm(_nt, 'SQRT', fm(_nt, 'ADD', fm(_nt, 'POWER', fm(_nt, 'SUBTRACT', _x, CXc), 2.0), fm(_nt, 'POWER', fm(_nt, 'SUBTRACT', _y, CYc), 2.0)))
_core = fm(_nt, 'LESS_THAN', _r, 0.34)            # кольцо ядра — ярко
_d = vm(_nt, 'DISTANCE', _p, CC)                    # стекло — янтарный отсвет только у ядра, выше и дальше — без свечения
_glass = mixc(_nt, maprange(_nt, _d, 0.24, 0.46, 0.0, 1.0), hx('#5A380E'), (0.0, 0.0, 0.0, 1.0))
_nt.links.new(mixc(_nt, _core, _glass, hx('#FFA020')), _nt.nodes['TOON'].inputs['Emit'])
TEL = dict(body=m['graphite'], motor=m['hz_k'], frame=m['steel_d'], rope=m['steel'], hook=m['steel_d'],
           pendant=m['graphite'], lamp=m['lamp'])
B.node('Details')

X0, X1, Y0, Y1 = -2.78, 2.78, -1.95, 1.98
B.add('slab', K.box((X1 - X0, Y1 - Y0, DZ), (0, (Y0 + Y1) / 2, DZ / 2), r=0.03), m['floor'])

# ---------- стены: тёмная основа, белые панели в два яруса, сквозная янтарная полоса между ярусами ----------
WH = 3.6
WY, WX = Y1 - 0.05, X0 + 0.05
WS = -0.5
SZ = DZ + 1.12                                       # полоса ниже тени крыши: её видно с игровой камеры
K.HQ['bevel_seg'] = 1
pan = []
tiers = ((DZ + 0.28, SZ - 0.06), (SZ + 0.06, DZ + WH))
for a, b in tiers:
    n, w = 5, (X1 - X0) / 5
    pan += [K.box((w - 0.035, 0.1, b - a), (X0 + w * (i + 0.5), WY, (a + b) / 2), r=0.022) for i in range(n)]
    n, w = 2, (WY - 0.06 - WS) / 2
    pan += [K.box((0.1, w - 0.035, b - a), (WX, WS + w * (i + 0.5), (a + b) / 2), r=0.022) for i in range(n)]
K.HQ['bevel_seg'] = 2
B.add('walls', K.merge(*pan), m['white'])
B.add('wall_core', K.merge(K.box((X1 - X0 - 0.02, 0.05, WH), (0, WY, DZ + WH / 2)), K.box((0.05, WY - WS - 0.02, WH), (WX, (WY + WS) / 2, DZ + WH / 2)),
                           K.box((X1 - X0, 0.12, 0.26), (0, WY, DZ + 0.13)), K.box((0.12, WY - WS, 0.26), (WX, (WY + WS) / 2, DZ + 0.13))), m['graphite'])
B.node('light_strip', (0, WY, SZ))
B.add('light_strip', K.merge(K.box((X1 - X0 - 0.06, 0.085, 0.07), (0, WY, SZ)), K.box((0.085, WY - WS - 0.06, 0.07), (WX, (WY + WS) / 2 - 0.02, SZ))),
      m['lamp'], 'light_strip')

# ---------- арка спереди: скруглённые плечи, световая полоса, знак-дуга Опекуна ----------
AY, AXs, AZt, AR = -1.70, 2.62, 3.62, 0.62


def arch_path(dx=0.0, z0=DZ):
    """средняя линия арки; dx — сдвиг наружу"""
    r = AR + dx
    cx, cz = AXs - AR, AZt - AR
    L = K2.arc_pts(-cx, cz, r, 180, 90, 10)
    Rr = K2.arc_pts(cx, cz, r, 90, 0, 10)
    return [(-AXs - dx, z0)] + L + Rr + [(AXs + dx, z0)]


B.add('arch', K2.ribbon(arch_path(), AY - 0.15, AY + 0.15, 0.2), m['white'])
B.add('arch_joints', K.merge(*[K.box((0.206, 0.306, 0.018), (s * AXs, AY, 2.0)) for s in (-1, 1)],
                             *[K.box((0.018, 0.306, 0.206), (x, AY, AZt)) for x in (-1.0, 1.0)]), m['hz_k'], 'Details')
B.add('arch_shoes', K.merge(*[K.box((0.3, 0.4, 0.34), (s * AXs, AY, DZ + 0.17), r=0.03) for s in (-1, 1)]), m['graphite'])
B.add('arch_strip', K2.ribbon(arch_path(0.0, DZ + 0.42), AY - 0.158, AY - 0.148, 0.055), m['lamp'], 'light_strip')
B.add('arch_strip_side', K.merge(*[K.box((0.012, 0.055, 2.3), (s * (AXs + 0.102), AY, DZ + 0.42 + 1.15)) for s in (-1, 1)]), m['lamp'], 'light_strip')
B.add('sign', K.box((0.86, 0.1, 0.5), (0, AY - 0.16, AZt + 0.06), r=0.045), m['graphite'])
B.add('sign_arc', K2.ribbon(K2.arc_pts(0.0, AZt - 0.06, 0.2, 8, 172, 18), AY - 0.222, AY - 0.20, 0.06), m['lamp'], 'light_strip')

# ---------- башня между пролётами ----------
B.add('tower', K.box((0.74, 0.72, RZ - DZ), (CXc, CYc, DZ + (RZ - DZ) / 2), r=0.09), m['white'])
B.add('tower_joints', K.merge(*[K.box((0.75, 0.73, 0.02), (CXc, CYc, z)) for z in (DZ + 1.0, DZ + 2.42)],
                              K.box((0.8, 0.78, 0.22), (CXc, CYc, DZ + 0.11), r=0.03)), m['hz_k'])
B.add('tower_screen', K.merge(K.box((0.5, 0.04, 0.62), (CXc, CYc - 0.36, DZ + 1.55), r=0.015),
                              K.box((0.04, 0.46, 0.62), (CXc + 0.37, CYc, DZ + 1.55), r=0.015)), m['graphite'])
bars = [(-0.16, 0.14), (-0.08, 0.26), (0.0, 0.38), (0.08, 0.22), (0.16, 0.12)]
B.add('tower_bars', K.merge(*[K.box((0.045, 0.012, h), (CXc + dx, CYc - 0.384, DZ + 1.34 + h / 2)) for dx, h in bars],
                            *[K.box((0.012, 0.045, h), (CXc + 0.394, CYc + dx, DZ + 1.34 + h / 2)) for dx, h in bars]), m['lamp'], 'light_strip')
for nd, sx in (('bay_lamp_1', -1), ('bay_lamp_2', 1)):      # огонёк пролёта на боку башни, к своему пролёту
    lx, ly, lz = CXc + sx * 0.27, CYc - 0.36, DZ + 2.62
    B.node(nd, (lx, ly, lz))
    B.add(nd + '_body', K.box((0.2, 0.08, 0.2), (lx, ly - 0.02, lz), r=0.03), m['graphite'], nd)
    gl = IT.xf(RK.lathe([(0.075, 0.0), (0.06, 0.035), (0.0, 0.05)], (0, 0, 0), 32),
               Matrix.Translation((lx, ly - 0.055, lz)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
    B.add(nd + '_glass', gl, m['lamp'], nd)

# ---------- колпак с ядром босса ----------
B.add('dome_neck', RK.lathe([(0.52, 0.0), (0.52, 0.18)], (CXc, CYc, RZ - 0.02), 64), m['graphite'])
B.add('dome_ring', RK.lathe([(0.52, 0.0), (0.69, 0.03), (0.69, 0.13), (0.6, 0.17), (0.0, 0.17)], (CXc, CYc, RZ + 0.16), 64), m['white_r'])
prof = [(GR, GZ), (GR, GZ + GH)] + [(GR * math.cos(math.radians(a)), GZ + GH + GR * math.sin(math.radians(a))) for a in (18, 36, 54, 72, 90)]
B.node('core_dome', (CXc, CYc, GZ))
B.add('dome', RK.inside_out(RK.lathe([(max(r, 0.0), z) for r, z in prof], (CXc, CYc, 0), 64)), m['boss'], 'core_dome', keep_bottom=1)
ribs, glare = [], []
for k in range(4):
    a = math.radians(45 + 90 * k)
    P_ = lambda r, z: (CXc + r * math.cos(a), CYc + r * math.sin(a), z)
    ribs.append(K.HQ['raw_tube']([P_(GR, GZ), P_(GR, GZ + GH)] + [P_(GR * math.cos(math.radians(b)), GZ + GH + GR * math.sin(math.radians(b)))
                                                                for b in (20, 40, 60, 86)], 0.017, 6, cap=False))
    # блик на стекле — узкая изогнутая полоска в каждой четверти (с любого поворота видна хотя бы одна)
    bm = geo.bmesh.new() if hasattr(geo, 'bmesh') else __import__('bmesh').new()
    geo.layers(bm)
    a0 = math.radians(45 + 90 * k + 22)
    rows = []
    for zz, rr in ((GZ + 0.05, GR), (GZ + GH, GR), (GZ + GH + GR * math.sin(0.45), GR * math.cos(0.45)), (GZ + GH + GR * math.sin(0.8), GR * math.cos(0.8))):
        rows.append([bm.verts.new((CXc + (rr + 0.004) * math.cos(a0 + d), CYc + (rr + 0.004) * math.sin(a0 + d), zz)) for d in (0.0, 0.11)])
    for q0, q1 in zip(rows, rows[1:]):
        bm.faces.new((q0[0], q0[1], q1[1], q1[0]))
    glare.append(bm)
B.add('dome_ribs', K.merge(*ribs, RK.lathe([(0.07, 0.0), (0.05, 0.03), (0.0, 0.035)], (CXc, CYc, GZ + GH + GR - 0.008), 32)), m['steel_l'], 'core_dome')
B.add('dome_glare', K.merge(*glare), m['white_r'], 'Details')
# ядро (core_boss_2 под колпаком): светлое янтарное тело, крупное яркое кольцо посередине, медная обмотка снизу,
# два белых изолятора сверху
B.add('core_stand', RK.lathe([(0.3, 0.0), (0.24, 0.05), (0.0, 0.05)], (CXc, CYc, GZ - 0.01), 64), m['steel_l'])
B.node('boss_core', CC)
B.add('boss_body', RK.lathe([(CR, 0.0), (CR, CH - 0.03), (CR - 0.03, CH), (0.0, CH)], (CXc, CYc, CZ), 64), m['amber'], 'boss_core')
B.add('boss_coil', RK.lathe([(CR, 0.05), (CR + 0.026, 0.06), (CR + 0.026, 0.14), (CR, 0.15)], (CXc, CYc, CZ), 64), m['coil'], 'boss_core')
B.add('boss_ring', RK.lathe([(CR, -0.03), (CR + 0.11, -0.016), (CR + 0.11, 0.016), (CR, 0.03)], CC, 64), m['boss'], 'boss_core')
ins = [(0.064, 0.0), (0.064, 0.035), (0.036, 0.048), (0.064, 0.06), (0.06, 0.095), (0.0, 0.1)]
B.add('boss_insulators', K.merge(*[RK.lathe(ins, (CXc + s * 0.09, CYc, CZ + CH), 32) for s in (-1, 1)]), m['white_r'], 'boss_core')

# ---------- крыша: белые панели со швами, тёмная кромка, две солнечные панели ----------
RF, RB, ZF, ZB = 0.42, Y1 + 0.12, 3.92, 3.80
RT = lambda y: ZF + (ZB - ZF) * (y - RF) / (RB - RF)
sheets = []
for k in range(4):
    w = (X1 - X0 + 0.12) / 4
    x = X0 - 0.06 + w * (k + 0.5)
    sheets.append(K2.roof_slope(x - w / 2 + 0.012, x + w / 2 - 0.012, RF, RB, ZF, ZB, 0.08))
B.add('roof', K.merge(*sheets), m['white_r'])
B.add('roof_core', K2.roof_slope(X0 - 0.04, X1 + 0.04, RF + 0.02, RB - 0.02, ZF - 0.02, ZB - 0.02, 0.07), m['graphite'])
RK.mill(B, 'roof_frame', [K.box((X1 - X0, 0.1, 0.14), (0, RF + 0.1, ZF - 0.13)), K.box((0.12, 0.12, ZF - 0.2 - DZ), (X1 - 0.1, RF + 0.1, DZ + (ZF - 0.2 - DZ) / 2))])
TILT = 25
_s = math.sin(math.radians(TILT))
for sx, sfx in ((-1.62, '_l'), (1.62, '_r')):
    PW, PD, PY, PZ = 1.84, 1.24, 1.3, RZ + 0.33
    M = Matrix.Translation((sx, PY, PZ)) @ Matrix.Rotation(math.radians(TILT), 4, 'X')
    B.add('solar_frame' + sfx, IT.xf(K.box((PW, PD, 0.06), (0, 0, 0), r=0.012), M), m['steel_l'])
    B.add('solar_glass' + sfx, IT.xf(K.box((PW - 0.09, PD - 0.09, 0.012), (0, 0, 0.032)), M), m['solar'])
    B.add('solar_legs' + sfx, K.merge(*[K.box((0.05, 0.05, PZ + dy * _s - RT(PY + dy)), (sx + dx, PY + dy, (PZ + dy * _s + RT(PY + dy)) / 2 - 0.01))
                                        for dx in (-0.75, 0.75) for dy in (-0.42, 0.48)]), m['steel_d'])

# ---------- стойка силовых модулей у северной стены, кабели к башне ----------
MX, MY = 1.35, WY - 0.36             # в восточном пролёте: с игровой камеры западный закрывает башня
RK.mill(B, 'module_rack', [K.box((0.05, 0.05, 1.62), (MX + sx * 0.52, MY + dy, DZ + 0.81)) for sx in (-1, 1) for dy in (-0.19, 0.19)] +
        [K.box((1.1, 0.44, 0.04), (MX, MY, z - 0.02)) for z in MOD_Z])
cases, hands, terms, leds, cabs = [], [], [], [], []
for i, z in enumerate(MOD_Z):
    for j, dx in enumerate((-0.26, 0.26)):
        x = MX + dx
        cases.append(K.box((0.44, 0.34, 0.32), (x, MY, z + 0.16), r=0.03))
        hands += [K.box((0.03, 0.2, 0.026), (x + s * 0.15, MY, z + 0.385)) for s in (-1, 1)]
        hands += [K.box((0.028, 0.026, 0.07), (x + s * 0.15, MY + e * 0.085, z + 0.35)) for s in (-1, 1) for e in (-1, 1)]
        terms += [RK.lathe([(0.03, 0.0), (0.03, 0.05), (0.0, 0.05)], (x + s * 0.05, MY + 0.06, z + 0.32), 16) for s in (-1, 1)]
        leds.append(K.box((0.07, 0.014, 0.04), (x + 0.13, MY - 0.172, z + 0.26)))
        k = i * 2 + j
        cabs.append(K.HQ['raw_tube'](K2.spline([(x, MY + 0.06, z + 0.36), (x - 0.05, MY + 0.12, z + 0.62 + 0.1 * (1 - i)), (MX - 0.5 - 0.04 * k, MY - 0.12, DZ + 1.95 + 0.07 * k),
                                                (CXc + 0.36, CYc + 0.22 - 0.14 * k, DZ + 2.2)], 3), 0.036, 8, cap=False))
B.add('modules', K.merge(*cases), m['module'])
B.add('module_handles', K.merge(*hands, *terms), m['hz_k'], 'Details')
B.add('module_lights', K.merge(*leds), m['lamp'], 'Details')
B.add('module_cables', K.merge(*cabs, K.box((0.08, 0.62, 0.2), (CXc + 0.38, CYc + 0.01, DZ + 2.2), r=0.02)), m['hz_k'])

# ---------- кран-балки в пролётах (вдоль Y, от арки до северной стены) и тали в кожухах ----------
BZ = 3.28
for bx, sfx in ((-1.45, ''), (1.45, '_2')):
    B.add('crane_beam' + sfx, K.merge(*RK.ibeam((bx, AY + 0.15, BZ), (bx, WY - 0.05, BZ), h=0.26, w=0.18)), K.mat('steel_my'))
    B.add('crane_hanger' + sfx, K.box((0.26, 0.36, 0.14), (bx, AY, BZ + 0.2), r=0.02), m['graphite'])
    RK.telpher(B, TEL, (bx, -0.35, BZ), 'Y', sfx, 1.85, flip=1, style='shell')
    B.add('beam_stops' + sfx, K.merge(*[K.box((0.18, 0.06, 0.12), (bx, y, BZ - 0.06)) for y in (AY + 0.3, WY - 0.25)]), m['hz_k'])


# ---------- круглые тумбы с гнёздами ядра ----------
def core_stand(qx, qy, sfx):
    B.add('core_stand' + sfx, RK.lathe([(0.16, 0.1), (0.16, 0.68), (0.27, 0.86), (0.27, 0.98), (0.235, 0.98), (0.235, 0.93)], (qx, qy, DZ), 64), m['white'])
    B.add('core_foot' + sfx, RK.lathe([(0.25, 0.0), (0.25, 0.05), (0.16, 0.1)], (qx, qy, DZ), 64), m['graphite'])
    B.add('core_pad' + sfx, RK.lathe([(0.235, 0.94), (0.2, 0.965), (0.0, 0.965)], (qx, qy, DZ), 64), m['canvas'])
    B.add('core_socket' + sfx, RK.lathe([(0.095, 0.0), (0.095, 0.02), (0.0, 0.02)], (qx, qy, DZ + 0.965), 64), m['glow'])
    B.empty('core_socket' + sfx, (qx, qy, DZ + 0.99))


# с камеры тумбы не должны прятаться за ногой арки: x + y подальше от её 0,92
core_stand(-0.75, -1.55, '')
core_stand(2.02, -1.55, '_2')

# ---------- задняя сторона: люк обслуживания и вентиляция ----------
B.add('back_hatch', K.merge(K.box((0.8, 0.04, 1.3), (-1.1, WY + 0.06, DZ + 2.0), r=0.015), *[K.box((0.6, 0.03, 0.03), (-1.1, WY + 0.09, DZ + 2.2 + 0.09 * k)) for k in range(4)],
                            K.box((0.05, 0.04, 0.2), (-1.38, WY + 0.095, DZ + 1.75))), m['graphite'])

# ---------- пустышки ----------
B.empty('slot_1', (-1.55, -1.15, DZ))
B.empty('slot_2', (1.2, -1.15, DZ))
B.empty('fx_weld', (-1.3, -0.6, 1.3))
B.empty('fx_weld_2', (1.6, -0.6, 1.3))
B.empty('fx_core', CC)
B.empty('use', (2.02, -2.2, 0), K.FACE_N)
B.empty('bubble', (-1.45, -0.35, 5.05))           # выше верха колпака (4,92)
B.empty('ready', (-1.0, -1.2, 2.4))
B.empty('ready_2', (1.0, -1.2, 2.4))

KP.tris_by_node(B)
RK.report(B)
B.save(os.path.join(HERE, 'assembly_rig_5.blend'))

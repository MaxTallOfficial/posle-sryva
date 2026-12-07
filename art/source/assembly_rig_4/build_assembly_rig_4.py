# Станок ур. 4 — assembly_rig_4 (Каталог 2.5, таблица уровней): эпоха «трофейное». Двойной бокс: спереди —
# портал из горячего проката на трёх стойках (средняя делит площадку на два пролёта по 3 м — второй слот);
# между пролётами — стенка из тёмной легированной стали с гермодверью бункера ГО: толстая створка со скруглёнными
# углами, рама с жёлто-чёрной разметкой (нодами, без брусков), штурвал и клиновые затворы (рецепт виден:
# 4 гермомеханизма); в каждом пролёте — своя кран-балка вдоль Y с жёлтым тельфером, своя
# тумба с гнездом ядра и янтарный огонёк; стены (запад, север) — листы легированной стали с побежалостью на
# заклёпках; над задней половиной — кровля из дюраля листами с фальцами и рядами заклёпок.
# Площадка 6 × 5 м → 4 × 3 клетки (6 × 4,5 м), как у ур. 1–3. Фасад — юг (−Y). Высота 4,2 м.
# Круг качества 2026-12-07: плитки Gemini через look (литой бетон, легированная сталь steel_blued, дюраль на
# листовой жести, прокат с окалиной вдоль балок), разметка ГО — волной нодами, круглое 64 (мелочь 32/16, заклёпки —
# 16-гранные конусы), шарниры узлов в осях модели (rig_kit.node_w); бюджет ~10 000.
# Тона: светлый дюраль кровли и бетон / тёмные стенки и портал / жёлто-чёрная разметка, два янтарных огонька.
# Подвижное: trolley/hoist/chain/hook и trolley_2/hoist_2/chain_2/hook_2 (пролёты независимы, chain — канат),
# hatch (гермодверь, петли — ось Z) → hermo_wheel (штурвал, ось X), core_socket / core_socket_2 (CoreGlow),
# bay_lamp_1 / bay_lamp_2 (Rig4Lamp, янтарь); пустышки slot_1, slot_2, fx_weld, fx_weld_2, ready, ready_2.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/assembly_rig_4/build_assembly_rig_4.py        (→ assembly_rig_4.blend)
#   art/source/lib/brun.sh -f art/source/assembly_rig_4/assembly_rig_4.blend art/source/assembly_rig_4/export_assembly_rig_4.py
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/assembly_rig_4.glb cells=4x3 out=/private/tmp/claude-501/s/066565979106/scratchpad/bB/shots
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/assembly_rig_4.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'rig_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'assembly_rig_3'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT, shelter as SH
import rig_kit as RK

K.reset()
K.hq()
K2.install_hq()
# своя палитра: дюраль чуть светлее и с вальцовкой вдоль ската; легированная сталь стен — листы с побежалостью
K.PAL['dural_r'] = ('tin_plate', '#D0D5D8', 0.15, 3.4, dict(under='#AEB4B8', fade='#DDE1E3'), dict(contrast=0.22, along='Y', bump=0.08))
K.PAL['alloy_w'] = (RK.tile('steel_blued'), '#5E636B', 0.12, 2.6, dict(under='#70757C', fade='#6A6F77'), dict(contrast=0.45, along='Z'))
# створка и тумбы — светлая серо-зелёная краска убежища ГО: гермодверь — главная примета, на тёмной стенке она светлая
K.PAL['door_g'] = ('paint_khaki_chipped', '#A9B3A6', 0.12, 1.1, dict(under='#6E746C', fade='#B8C0B4'), dict(contrast=0.9))
for _k, _a in (('steel_m', 'X'), ('steel_my', 'Y'), ('steel_mz', 'Z')):   # окалина без синевы и пурпура: нейтральная серая
    K.PAL[_k] = ('steel_millscale', '#5E6266', 0.12, 1.2, dict(under='#6A5E52', fade='#6C7074'), dict(contrast=0.6, along=_a, bump=0.12))
K.PAL['concrete_c'] = (RK.tile('concrete_poured'), '#C8C5BD', 0.2, 2.2, dict(under='#A7A39B', fade='#D2CFC7'), dict(contrast=0.8, along='X'))
K.PAL['olive_h'] = ('paint_khaki_chipped', '#5E6A3E', 0.25, 0.6, dict(under='#4A4E40', fade='#6E7A4E',
                    peel=dict(thr=0.7, scale=1.2, col='#4C4C48')), dict(contrast=1.1))

B = K.Building('assembly_rig_4', cells=(4, 3))
X0, X1, Y0, Y1 = -2.78, 2.78, -1.95, 1.98
DZ = 0.12
WY, WX, WS0 = Y1 - 0.04, X0 + 0.04, -0.5           # линии стен, начало западной стены
PY0 = -1.36                                        # южный край перегородки
m = K2.mats('steel_d', 'steel_l', 'graphite', 'hz_y', 'hz_k', 'rubber', 'concrete_c', 'canvas', 'steel', 'alloy',
            'blue', 'olive_h')
RFs, RWs = X0 - 0.06, (X1 - X0 + 0.12) / 6
m['dural'] = K2.mat_x('dural_r', dirt=0.0, fade=0.3, extra=K2.chain(RK.per_island(0.94, 1.05), RK.seam_work(RFs, RWs, 'x', rivet=0.022, inset=0.07, vax='y', vpitch=0.28, light='#E6E9EA', dark='#7E8488')))
NP, WPn, WPw = 8, (X1 - X0) / 8, (WY - WS0) / 4
m['wall'] = K2.mat_x('alloy_w', z=(0.12, 0.5), dirt=0.35,
                     extra=K2.chain(RK.per_island(0.9, 1.1), RK.seam_work(X0, WPn, 'x', heat=0.18, rivet=0.026, only='y'),
                                    RK.seam_work(WS0, WPw, 'y', heat=0.18, rivet=0.026, only='x')))
m['part'] = K2.mat_x('alloy_w', name='B_alloy_part', z=(0.12, 0.5), dirt=0.35, extra=RK.seam_work(PY0, 0.62, 'y', heat=0.18, rivet=0.026, inset=0.0, only='x'))
m['floor'] = K2.mat_x('concrete_c', z=(0.0, 0.0), dirt=0.0, spec=dict(seed=0.3))
m['hazard'] = K2.mat_x('hz_y', name='B_hazard', dirt=0.25, z=(0.0, 0.3), extra=RK.hazard_stripes(0.24))
m['door'] = K2.mat_x('door_g', dirt=0.35, z=(0.1, 0.6))
m['orange'], m['sblue'] = K2.mat_x('orange', dirt=0.0), K2.mat_x('blue', name='B_sign_blue', dirt=0.0)
m['glow'] = K.mat('rust', name='CoreGlow', emit=('#FFB030', 0.0))
m['lamp'] = K.mat('white', name='Rig4Lamp', emit=('#FFB030', 3.0))
m['tel'] = K2.mat_x('yellow', name='B_yellow_tel', dirt=0.1, fade=0.2, spec=dict(seed=0.6))
TEL = dict(body=m['tel'], motor=m['graphite'], frame=m['steel_d'], rope=m['steel'], hook=m['steel_d'],
           pendant=m['graphite'])
rnd = random.Random(74)
B.node('Details')

B.add('slab', K.box((X1 - X0, Y1 - Y0, DZ), (0, (Y0 + Y1) / 2, DZ / 2), r=0.03), m['floor'])
# разметка ГО на полу перед пролётами (полосы нодами)
B.add('slab_stripes', K.merge(*[K.box((2.5, 0.14, 0.006), (x, Y0 + 0.14, DZ + 0.003)) for x in (-1.45, 1.45)]), m['hazard'], 'Details')

# ---------- стены: север, запад — листы легированной стали на заклёпках ----------
WH = 3.62
pan = [K.box((WPn - 0.024, 0.05, WH), (X0 + WPn * (i + 0.5), WY, DZ + WH / 2)) for i in range(NP)]
pan += [K.box((0.05, WPw - 0.024, WH), (WX, WS0 + WPw * (i + 0.5), DZ + WH / 2)) for i in range(4)]
B.add('walls', K.merge(*pan), m['wall'])
B.add('wall_back', K.merge(K.box((X1 - X0 - 0.02, 0.025, WH - 0.01), (0, WY, DZ + WH / 2)), K.box((0.025, WY - WS0 - 0.02, WH - 0.01), (WX, (WY + WS0) / 2, DZ + WH / 2))), m['graphite'])
# рёбра жёсткости снаружи и изнутри (швеллеры), верхняя и нижняя обвязка
gx, gy = (X1 - X0 - 0.1, WY - WS0 - 0.1)
RK.mill(B, 'wall_girts', [K.box((X1 - X0 + 0.02, 0.14, 0.14), (0, WY, DZ + WH - 0.05)), K.box((0.14, WY - WS0 - 0.1, 0.14), (WX, (WY + WS0) / 2 - 0.03, DZ + WH - 0.05)),
                          K.box((X1 - X0 + 0.02, 0.12, 0.12), (0, WY, DZ + 0.06)), K.box((0.12, WY - WS0 - 0.1, 0.12), (WX, (WY + WS0) / 2 - 0.03, DZ + 0.06)),
                          K.box((X1 - X0, 0.16, 0.12), (0, WY, DZ + 1.3)), K.box((0.16, WY - WS0 - 0.1, 0.12), (WX, (WY + WS0) / 2 - 0.03, DZ + 1.3)),
                          K.box((X1 - X0, 0.16, 0.12), (0, WY, DZ + 2.45)), K.box((0.16, WY - WS0 - 0.1, 0.12), (WX, (WY + WS0) / 2 - 0.03, DZ + 2.45))])

# ---------- портал спереди: три стойки и ригель (два пролёта) ----------
PY = -1.72
HZ_ = 3.55                                    # низ ригеля
por = [K.box((0.2, 0.2, HZ_ - DZ), (x, PY, DZ + (HZ_ - DZ) / 2)) for x in (X0 + 0.12, 0.0, X1 - 0.12)]
por += [K.beam((x, PY, HZ_ - 0.55), (x + s * 0.5, PY, HZ_ - 0.02), 0.09, 0.09) for x, s in ((X0 + 0.12, 1), (X1 - 0.12, -1), (0.0, 1), (0.0, -1))]
por += [K.box((0.44, 0.44, 0.03), (x, PY, DZ + 0.015)) for x in (X0 + 0.12, 0.0, X1 - 0.12)]
RK.mill(B, 'portal', por)
B.add('portal_beam', K.merge(*RK.ibeam((X0 - 0.02, PY, HZ_), (X1 + 0.02, PY, HZ_), h=0.34, w=0.22)), K.mat('steel_m'))
B.add('portal_nuts', K.merge(*[RK.hexnut((x + dx, PY + dy, DZ + 0.045), 0.026, 0.03) for x in (X0 + 0.12, 0.0, X1 - 0.12)
                               for dx in (-0.16, 0.16) for dy in (-0.16, 0.16)]), m['steel_l'], 'Details')
# разметка ГО на стойках снизу
B.add('post_stripes', K.merge(*[K.box((0.212, 0.212, 0.6), (x, PY, DZ + 0.36)) for x in (X0 + 0.12, 0.0, X1 - 0.12)]), m['hazard'])

# ---------- перегородка с гермодверью (x = 0) ----------
# дверь — в передней части перегородки: дальше её закрывают балка и тельфер восточного пролёта
DY0, DY1 = -1.06, -0.04
DZ0, DZ1 = DZ, DZ + 1.98
pw = [K.box((0.16, DY0 - 0.14 - PY0, WH), (0.0, (PY0 + DY0 - 0.14) / 2, DZ + WH / 2)),
      K.box((0.16, WY - DY1 - 0.14, WH), (0.0, (DY1 + 0.14 + WY) / 2, DZ + WH / 2)),
      K.box((0.16, DY1 - DY0 + 0.28, WH - (DZ1 - DZ) - 0.14), (0.0, (DY0 + DY1) / 2, DZ1 + 0.14 + (WH - (DZ1 - DZ) - 0.14) / 2))]
B.add('partition', K.merge(*pw), m['part'])
# рама двери: толстый обод с жёлто-чёрной разметкой (восточная сторона, к камере)
FX = 0.1
fr = [K.box((0.08, DY1 - DY0 + 0.28, 0.14), (FX, (DY0 + DY1) / 2, DZ1 + 0.07), r=0.02),
      K.box((0.08, 0.14, DZ1 - DZ0), (FX, DY0 - 0.07, (DZ0 + DZ1) / 2), r=0.02),
      K.box((0.08, 0.14, DZ1 - DZ0), (FX, DY1 + 0.07, (DZ0 + DZ1) / 2), r=0.02)]
B.add('door_frame', K.merge(*fr), m['hazard'])
B.add('door_sill', K.box((0.3, DY1 - DY0 + 0.28, 0.05), (0.04, (DY0 + DY1) / 2, DZ + 0.025), r=0.01), m['steel_d'])
# створка: петли у южного края (ось Z), открывается в восточный пролёт
B.node('hatch', (FX + 0.12, DY0 + 0.02, DZ0))
B.add('door_leaf', K.merge(K.box((0.12, DY1 - DY0 - 0.04, DZ1 - DZ0 - 0.04), (FX + 0.1, (DY0 + DY1) / 2, (DZ0 + DZ1) / 2), r=0.09),
                           K.box((0.04, DY1 - DY0 - 0.26, DZ1 - DZ0 - 0.34), (FX + 0.175, (DY0 + DY1) / 2, (DZ0 + DZ1) / 2), r=0.06)),
      m['door'], 'hatch')
dogs = []
for z in (DZ0 + 0.35, (DZ0 + DZ1) / 2, DZ1 - 0.35):
    dogs.append(K.box((0.05, 0.16, 0.05), (FX + 0.18, DY1 - 0.1, z), r=0.012))
    dogs.append(K.box((0.05, 0.16, 0.05), (FX + 0.18, DY0 + 0.12, z), r=0.012))
dogs += [K.box((0.06, 0.08, 0.2), (FX + 0.16, DY0 + 0.0, z)) for z in (DZ0 + 0.3, DZ1 - 0.3)]       # петли
B.add('door_dogs', K.merge(*dogs[:6]), m['hazard'], 'hatch')
B.add('door_hinges', K.merge(*dogs[6:]), m['steel_d'], 'hatch')
WC = Vector((FX + 0.26, (DY0 + DY1) / 2, (DZ0 + DZ1) / 2 + 0.05))
RK.node_w(B, 'hermo_wheel', tuple(WC), parent='hatch')
B.add('hermo_wheel', K2.handwheel_lo(tuple(WC), 0.31, axis='X', spokes=4, rseg=6), m['steel_l'], 'hermo_wheel')
B.add('wheel_shaft', K.HQ['raw_tube']([tuple(WC - Vector((0.07, 0, 0))), tuple(WC)], 0.03, 32), m['steel_d'], 'hatch')
# табличка ГО над дверью (рисунок — в текстуре разметки)
# знак гражданской обороны: синий треугольник на оранжевом поле
B.add('door_plate', K.box((0.03, 0.46, 0.46), (FX, (DY0 + DY1) / 2, DZ1 + 0.48), r=0.01), m['orange'])
tri = SH.bm_prism([(-0.16, -0.13), (0.16, -0.13), (0.0, 0.16)], 0.012, 0.0)
tri.transform(Matrix.Translation((FX + 0.015, (DY0 + DY1) / 2, DZ1 + 0.46)) @ Matrix.Rotation(math.radians(90), 4, 'Z'))
B.add('door_sign', tri, m['sblue'], 'Details')

# ---------- кровля из дюраля над задней половиной ----------
RF, RB, ZF, ZB = 0.45, Y1 + 0.12, 4.18, 3.86
_sh, _fo = K2.seam_roof(X0 - 0.06, X1 + 0.06, RF, RB, ZF, ZB, n=6, t=0.035)
B.add('roof', _sh, m['dural'])
B.add('roof_folds', _fo, m['dural'])
rb = [K.beam((x, WY - 0.06, DZ + WH), (x, RF + 0.06, ZF - 0.06), 0.09, 0.12) for x in (X0 + 0.1, 0.0, X1 - 0.1)]
rb += [K.box((X1 - X0, 0.1, 0.12), (0, RF + 0.08, ZF - 0.09))]
rb += [K.box((0.12, 0.12, ZF - 0.15 - DZ), (X1 - 0.1, RF + 0.08, DZ + (ZF - 0.15 - DZ) / 2))]
RK.mill(B, 'roof_frame', rb)

# ---------- кран-балки в пролётах (вдоль Y, от ригеля портала до северной стены) и тельферы ----------
BZ = 3.36
for bx, sfx in ((-1.45, ''), (1.45, '_2')):
    B.add('crane_beam' + sfx, K.merge(*RK.ibeam((bx, PY - 0.05, BZ), (bx, WY - 0.08, BZ), h=0.26, w=0.18)), K.mat('steel_my'))
    B.add('crane_hangers' + sfx, K.merge(K.box((0.2, 0.12, HZ_ - BZ - 0.26 + 0.04), (bx, PY, BZ + 0.26 + (HZ_ - BZ - 0.26) / 2)),
                                         K.box((0.24, 0.1, 0.3), (bx, WY - 0.1, BZ + 0.15))), m['steel_d'])
    RK.telpher(B, TEL, (bx, -0.35 if not sfx else 0.12, BZ), 'Y', sfx, 1.85, flip=1)
    B.add('beam_stops' + sfx, K.merge(*[K.box((0.18, 0.06, 0.14), (bx, y, BZ - 0.07)) for y in (PY + 0.12, WY - 0.2)]), m['hazard'])


# ---------- тумбы с гнёздами ядра, янтарные огоньки ----------
def core_stand(qx, qy, sfx, nd, lamp, lamp_n):
    B.add('core_stand' + sfx, K.box((0.52, 0.44, 0.88), (qx, qy, DZ + 0.44), r=0.03), m['door'])
    B.add('stand_stripe' + sfx, K.box((0.535, 0.455, 0.12), (qx, qy, DZ + 0.74)), m['hazard'])
    B.add('core_box' + sfx, K.merge(K.box((0.48, 0.4, 0.04), (qx, qy, DZ + 0.9)),
                                    K.box((0.48, 0.04, 0.14), (qx, qy - 0.18, DZ + 0.97)), K.box((0.48, 0.04, 0.14), (qx, qy + 0.18, DZ + 0.97)),
                                    K.box((0.04, 0.36, 0.14), (qx - 0.22, qy, DZ + 0.97)), K.box((0.04, 0.36, 0.14), (qx + 0.22, qy, DZ + 0.97))),
          m['steel_d'])
    B.add('core_pad' + sfx, K.box((0.4, 0.32, 0.08), (qx, qy, DZ + 0.96), r=0.03), m['canvas'])
    B.add('core_socket' + sfx, RK.lathe([(0.0, 0.014), (0.085, 0.014), (0.085, 0.0)], (qx, qy, DZ + 0.99), 64), m['glow'])
    B.empty('core_socket' + sfx, (qx, qy, DZ + 1.01))
    # янтарный маячок на ригеле портала над пролётом: виден с любого поворота
    lx, ly, lz = lamp
    B.node(lamp_n, (lx, ly, lz))
    B.add(lamp_n + '_body', K.merge(RK.lathe([(0.12, 0.0), (0.12, 0.05), (0.0, 0.05)], (lx, ly, lz), 64), RK.lathe([(0.1, 0.0), (0.085, 0.025), (0.0, 0.03)], (lx, ly, lz + 0.2), 32)), m['steel_d'], lamp_n)
    B.add(lamp_n + '_glass', RK.lathe([(0.09, 0.05), (0.09, 0.2)], (lx, ly, lz), 64), m['lamp'], lamp_n)


# с камеры (юго-восток) тумбы не должны прятаться за стойками портала: x + y подальше от −1,72 и 0,94
core_stand(-0.75, -1.58, '', 'core_socket', (-1.45, PY, HZ_ + 0.34), 'bay_lamp_1')
core_stand(2.02, -1.58, '_2', 'core_socket_2', (1.45, PY, HZ_ + 0.34), 'bay_lamp_2')

# ---------- у западной стены — стеллаж с листами дюраля и запчастями, у северной — сварочный аппарат ----------
RX = X0 + 0.32
rk = [K.box((0.42, 1.3, 0.03), (RX, 0.95, DZ + z)) for z in (0.55, 1.15, 1.75)]
rk += [K.box((0.04, 0.04, 1.9), (RX + dx, y, DZ + 0.95)) for dx in (-0.19, 0.19) for y in (0.32, 1.58)]
RK.mill(B, 'rack', rk)
B.add('rack_sheets', K.merge(*[K.box((0.34, 1.1, 0.012), (RX + 0.01 * k, 0.95, DZ + 0.575 + 0.014 * k), rot=(0, 0, 1.5 * k)) for k in range(4)]),
      m['dural'])
B.add('rack_parts', K.merge(K.box((0.32, 0.36, 0.26), (RX, 0.7, DZ + 1.3), r=0.02),
                            K.HQ['raw_tube']([(RX, 1.2, DZ + 1.17), (RX, 1.2, DZ + 1.45)], 0.12, 64),
                            K.box((0.3, 0.5, 0.18), (RX, 0.95, DZ + 1.86), r=0.02)), m['olive_h'])
B.add('welder', K.box((0.52, 0.38, 0.44), (1.55, WY - 0.3, DZ + 0.22), r=0.035), m['blue'])
B.add('welder_knobs', K.merge(*[K.HQ['raw_disc']((1.42 + k * 0.13, WY - 0.5, DZ + 0.3), 0.035, 0.03, 'Y', 16) for k in range(3)]),
      m['graphite'], 'Details')
wc1 = K2.spline([(1.55, WY - 0.5, DZ + 0.25), (1.6, 0.6, DZ + 0.03), (1.45, -0.3, DZ + 0.03), (1.7, -0.55, DZ + 0.03)], 4)
B.add('weld_cables', K.HQ['raw_tube'](wc1, 0.02, 8, cap=False),
      m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('slot_1', (-1.6, -1.15, DZ))
B.empty('slot_2', (1.2, -1.15, DZ))
B.empty('fx_weld', (-1.3, -0.6, 1.3))
B.empty('fx_weld_2', (1.6, -0.15, 1.3))
B.empty('use', (2.02, -2.2, 0), K.FACE_N)
B.empty('bubble', (-1.45, -0.35, 4.7))
B.empty('ready', (-1.0, -1.2, 2.4))
B.empty('ready_2', (1.0, -1.2, 2.4))

KP.tris_by_node(B)
RK.report(B)
B.save(os.path.join(HERE, 'assembly_rig_4.blend'))

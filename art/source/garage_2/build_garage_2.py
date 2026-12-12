# Гараж ур. 2 — garage_2 (Каталог 2.5): арочный ангар из гофрированного дюраля для вездехода, эпоха «ладно».
# Образец — сборный арочный ангар (Quonset / советский арочный склад): бетонный цоколь 1 м, над ним арка из
# гофрированного дюраля с полными плечами (суперэллипс), листы внахлёст — у каждого свой тон, потёки от конька; снаружи —
# шесть стальных арок-рёбер с окалиной; торцы — дюраль с вертикальным гофром и окантовкой арки. Запоминающаяся деталь —
# заплата на скате из белой панели корпорации с остатком янтарной полосы.
# На фасаде — рулонные ворота: оцинкованный короб вала, направляющие с жёлто-чёрной разметкой у земли, полотно из
# ламелей (геометрией). Через фасад над коробом наружу выходит жёлтая кран-балка (двутавр, акцент) с электроталью;
# её вылет держат две тяги от конька. Справа у фасада — стойка силовых модулей под козырьком (рецепт: 4 силовых
# модуля — жёлтые корпуса с чёрными полосами, две ручки, клеммы, холодный белый индикатор, Каталог 3.7): внутри
# её не видно, поэтому она снаружи. На коньке — турбодефлектор. Сзади — окно и дверь. Бетонная площадка с колеёй.
# Площадка (Предложение Каталога) 8 × 10 м → 5 × 7 клеток (7,5 × 10,5 м), как у garage_1. Фасад — юг (−Y).
# Проём ворот в свету 4,60 м в ширину и 4,50 м в высоту от пола (пол и площадка 0,10 м; Каталог 2.5: не ниже 4,35 м):
# вездеход 4,12 м по колёсам и 4,24 м по экранированию со сложенными мачтами (Каталог 3.10) проходит с запасом 0,24 м
# с боков и 0,26 м сверху; внутри (7,8 м в длину) он стоит на veh_slot целиком, до полотна и стены по 0,25 м.
# Круг качества 2026-12-07: K.hq() + K2.install_hq() + плитки PAL_P2_T (оцинковка, прокат с окалиной, литой бетон,
# бетон с масляными пятнами, белая порошковая краска); круглое 64 (мелочь 32/16); выгрузка 2048/1024.
# Тона: светлый дюраль / тёмные рёбра, полотно ворот, проём / жёлтая кран-балка и модули. Высота 6 м (дефлектор 6,6).
# Подвижное: door_roll (полотно ворот; точка у вала: открыть — масштаб по Z к 0 или сдвиг вверх в короб),
# crane (тележка с талью; «идёт работа» — ход по Y от −0,45 до +0,45 от места сборки, над площадкой) → crane_hook
# (канат, блок и крюк; ПОЗА ПО УМОЛЧАНИЮ — поднят, низ крюка 4,64 м над землёй, выезд вездехода свободен;
# «опущен» — анимация игры: сдвиг узла по −Z до 1,3 м и обратно), lamp (Garage2Lamp);
# пустышки veh_slot (центр машины на полу, перёд — к воротам, −Y), use, bubble, ready.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/garage_2/build_garage_2.py        (→ garage_2.blend)
#   art/source/lib/brun.sh art/source/garage_2/export_garage_2.py       (→ art/export/garage_2.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/garage_2.glb cells=5x7 out=<папка>
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/garage_2.glb kind=building
#   art/source/lib/brun.sh art/source/garage_1/check_vehicle.py garage_2 out=<папка>   (вездеход в проёме и на veh_slot)
# Приёмка 2026-12-12: кран-балка спрятана внутрь, дверь и окно сзади закрыты блоками, справа от ворот — тракторная шина.
# Пересборка с выгрузкой: art/source/tripo/garage_2_fix.py
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'p2c_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'garage_1'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT
from lib.nodes import hx, fm, mixc, maprange, sepxyz, combxyz, noise
import p2c_kit as C

K.reset()
K.hq()                       # круг качества: круглое 64, фаски 2 сегмента
K2.install_hq()             # + фактуры круга качества и плитки PAL_P2_T
B = K.Building('garage_2', cells=(5, 7))

# ---------- размеры ----------
A = 3.5             # полуширина арки (по обшивке)
PZ = 1.0            # верх цоколя — пята арки
HA = 5.0            # высота арки над пятой (конёк 6,0 м)
SE = 2.3            # показатель суперэллипса: плечи полнее, короб ворот не торчит за арку
YF, YB = -3.0, 4.85
N = 48              # сегментов по дуге (полуокружность — 96 на полный круг)
DX, DZ = 2.3, 4.6    # полуширина и высота проёма (от земли; от пола 4,50)


def floor_lines(xs, y0, y1, w=0.1, col='#D9A92A'):
    """жёлтые линии места стоянки на полу (краска, в текстуре)"""
    return K2.chain(*[C.paint_rect('x', 'y', x - w / 2, x + w / 2, y0, y1, col, 0.9, wear=0.7, seed=x) for x in xs])


def vanes(cx, cy, n=24, amt=0.5):
    """лопасти турбодефлектора: светлые и тёмные доли по кругу, закрученные по высоте"""
    def ex(nt, p, n_, c):
        x, y, z = sepxyz(nt, p)
        a = fm(nt, 'ARCTAN2', fm(nt, 'SUBTRACT', y, cy), fm(nt, 'SUBTRACT', x, cx))
        s = fm(nt, 'FRACT', fm(nt, 'ADD', 20.0, fm(nt, 'ADD', fm(nt, 'MULTIPLY', a, n / (2 * math.pi)), fm(nt, 'MULTIPLY', z, 2.0))))
        k = fm(nt, 'MULTIPLY', maprange(nt, s, 0.55, 0.95, 0.0, amt),
               fm(nt, 'MULTIPLY', maprange(nt, z, PZ + HA + 0.2, PZ + HA + 0.24, 0.0, 1.0), maprange(nt, z, PZ + HA + 0.5, PZ + HA + 0.54, 1.0, 0.0)))
        return mixc(nt, k, c, hx('#3A4046'))
    return ex


def logo_panel(nt, p, n, c):
    """заплата: остаток янтарной полосы корпорации вдоль листа, выгоревшей и стёртой"""
    z = sepxyz(nt, p)[2]
    k = fm(nt, 'MULTIPLY', maprange(nt, z, 4.62, 4.63, 0.0, 1.0), maprange(nt, z, 4.86, 4.87, 1.0, 0.0))
    k = fm(nt, 'MULTIPLY', k, maprange(nt, noise(nt, p, 2.6, 2.0, (4.0, 8.0, 1.0)), 0.46, 0.56, 0.85, 0.15))
    return mixc(nt, k, c, hx('#E39A2C'))


# ---------- палитра модели ----------
K.PAL['dural'] = ('tin_plate', '#C2C7CB', 0.12, 2.8, dict(under='#A2A8AC', fade='#D4D8DA'), dict(contrast=0.3))
K.PAL['steel_mr'] = ('steel_millscale', '#4E565E', 0.3, 1.4, dict(under='#5A4636', fade='#5E6870'), dict(contrast=0.7, bump=0.1))
K.PAL['steel_mz'] = ('steel_millscale', '#4A525A', 0.3, 1.2, dict(under='#5A4636', fade='#5A646C'), dict(contrast=0.7, along='Z', bump=0.1))
K.PAL['zinc_d'] = ('zinc_galvanized', '#7F878D', 0.1, 1.6, dict(under='#6A7076', fade='#8E959A'), dict(contrast=0.4, along='X', bump=0.08))
K.PAL['zinc'] = ('zinc_galvanized', '#ABB1B6', 0.1, 1.3, dict(under='#8E9498', fade='#B6BCC0'), dict(contrast=0.7, bump=0.08))
K.PAL['concrete_c'] = ('concrete_poured', '#B0ACA3', 0.2, 1.9, dict(under='#9C988F', fade='#C3C0B8'), dict(contrast=0.95, along='Z'))
K.PAL['apron_c'] = ('concrete_poured', '#A7A39A', 0.2, 2.3, dict(under='#94908A', fade='#B4B0A8'), dict(contrast=0.9, seed=0.41))
K.PAL['floor_o'] = ('concrete_oily', '#9A968F', 0.2, 2.4, dict(under='#77736D', fade='#A6A29B'), dict(contrast=0.7))
K.PAL['white_pc'] = ('powder_white', '#E9E7DF', 0.15, 2.2, dict(under='#B9B5AA', fade='#EFE9D4'), dict(contrast=0.7, bump=0.08))

m = {}
m['shell'] = K2.mat_x('dural', name='B_dural_arch', dirt=0.35, fade=0.3, z=(1.0, 1.7),
                      extra=K2.chain(C.corr('y', 0.2, 0.09), C.sheet_tint('y', 1.31, off=0.37, lo=0.9, hi=1.05, seam=0.035),
                                     C.drips(6.1, 4.2, col='#8C867C', amt=0.4, scale=3.2, thr=0.53, stretch=(0.03, 1.0, 0.03)),
                                     K2.sheen('#F2F5F7', 0.2, 0.8, 0.97)))
C.add_bump(m['shell'], C.corr_h('y', 0.2), 2.6)
m['shell_in'] = K2.mat_x('dural', name='B_dural_in', dirt=0.0, fade=0.0, extra=C.corr('y', 0.2, 0.07))
m['wall'] = K2.mat_x('dural', name='B_dural_wall', dirt=0.5, fade=0.3, z=(1.0, 1.7),
                     extra=K2.chain(C.corr('x', 0.16, 0.1), C.sheet_tint('x', 1.12, off=0.2, lo=0.9, hi=1.05, seam=0.03),
                                    C.drips(5.4, 2.6, col='#8C857A', amt=0.25, scale=1.8, thr=0.52, seed=4.0)))
C.add_bump(m['wall'], C.corr_h('x', 0.16), 2.6)
m['patch'] = K2.mat_x('white_pc', name='B_patch_white', dirt=0.0, fade=0.5, edge_thr=0.5, extra=logo_panel)
m['rib'] = K2.mat_x('steel_mr', name='B_rib_steel', dirt=0.5, z=(1.0, 1.6), extra=K2.sheen('#9AA4AE', 0.25, 0.75, 0.97))
m['steel_x'] = K2.mat_x('steel_mr', name='B_steel_x', dirt=0.4, spec=dict(along='X'))
m['steel_z'] = K2.mat_x('steel_mz', name='B_steel_z', dirt=0.5)
m['plinth'] = K2.mat_x('concrete_c', name='B_plinth', dirt=0.75, z=(0.0, 0.4), edge_thr=0.62,
                       extra=K2.chain(C.seams('y', 1.57, w=0.03, amt=0.6, off=0.1), C.drips(1.0, 0.8, col='#85807A', amt=0.45, scale=2.2, seed=2.0)))
m['plinth_x'] = K2.mat_x('concrete_c', name='B_plinth_x', dirt=0.75, z=(0.0, 0.4), edge_thr=0.62,
                         extra=K2.chain(C.seams('x', 1.79, w=0.03, amt=0.6, off=0.895), C.drips(1.0, 0.8, col='#85807A', amt=0.45, scale=2.2, seed=2.0)))
m['apron'] = K2.mat_x('apron_c', name='B_apron', dirt=0.0, fade=0.3,
                      extra=K2.chain(C.seams('x', 2.07, w=0.03, amt=0.75, col='#55524C', off=1.035), C.tracks((-1.53, 1.53), 0.8, -6.5, -5.0, amt=0.5)))
m['floor'] = K2.mat_x('floor_o', name='B_floor_oily', dirt=0.0, fade=0.0,
                      extra=K2.chain(floor_lines((-2.35, 2.35), -2.9, 4.6), C.tracks((-1.53, 1.53), 0.7, -3.2, 4.8, amt=0.35)))
m['curtain'] = K2.mat_x('zinc_d', name='B_zinc_curtain', dirt=0.55, z=(0.0, 0.6),
                        extra=K2.chain(C.drips(4.6, 2.2, col='#5E6268', amt=0.3, scale=1.6, seed=7.0), K2.sheen('#C8CED2', 0.15, 0.8, 0.97)))
m['zinc'] = K2.mat_x('zinc', name='B_zinc', dirt=0.2, extra=K2.sheen('#F0F3F5', 0.25, 0.78, 0.97))
m['vent'] = K2.mat_x('zinc', name='B_zinc_vent', dirt=0.0, extra=vanes(0.0, 3.0))
m['yellow'] = K2.mat_x('yellow', name='B_crane_yellow', dirt=0.0, fade=0.35, edge_thr=0.6)
m['mod_y'] = K2.mat_x('hz_y', name='B_module_yellow', dirt=0.3, fade=0.3)
m['hoist'] = K2.mat_x('hz_y', name='B_hoist_yellow', dirt=0.0, fade=0.2,                          # рёбра мотора тали — в текстуре
                      extra=K2.chain(*[C.paint_rect('x', 'z', x, x + 0.028, 0.0, 9.0, '#26282B', 0.95) for x in (-0.2, -0.14, -0.08, -0.02)]))
m['haz_z'] = K2.mat_x('hz_y', name='B_haz_z', dirt=0.4, extra=C.stripes_diag('x', 'z', 0.3))
m['haz_y'] = K2.mat_x('hz_y', name='B_haz_y', dirt=0.0, extra=C.stripes_diag('y', 'z', 0.3))
for k in ('hz_k', 'graphite', 'rubber', 'glass'):
    m[k] = K2.mat_x(k, dirt=0.3)
K.PAL['glass_w'] = ('glass_frosted', '#54666F', 0.3, 1.1, dict(under='#46565E', fade='#5E727C'), dict(contrast=1.3, bump=0.0))
m['win'] = K2.mat_x('glass_w', name='B_win_glass', dirt=0.0)
m['lamp'] = K2.mat('white_p', name='Garage2Lamp', emit=('#FFD9A0', 3.0))
m['mod'] = K2.mat('white_p', name='Garage2Mod', emit=('#DDF2FF', 3.0))      # холодный белый индикатор (Каталог 3.7)
B.node('Details')


def arch(t, d=0.0):
    """точка арки (x, z) по параметру t ∈ [0, 1] слева направо; d — смещение наружу"""
    a = math.pi * (1 - t)
    ca, sa = math.cos(a), math.sin(a)
    r = (abs(ca / (A + d)) ** SE + abs(sa / (HA + d)) ** SE) ** (-1.0 / SE)
    return (r * ca, PZ + r * sa)


def arch_x(z, d=0.0):
    """полуширина арки на высоте z"""
    q = (z - PZ) / (HA + d)
    return (A + d) * (1 - q ** SE) ** (1.0 / SE) if 0 <= q < 1 else 0.0


def arch_z(x):
    """высота арки над точкой x"""
    return PZ + HA * (1 - abs(x / A) ** SE) ** (1.0 / SE)


def strip(y0, y1, d=0.0, flip=False, n=N, t0=0.0, t1=1.0):
    """полоса обшивки по арке; flip — лицом внутрь"""
    bm = bmesh.new()
    geo.layers(bm)
    rows = []
    for i in range(n + 1):
        x, z = arch(t0 + (t1 - t0) * i / n, d)
        rows.append((bm.verts.new((x, y0, z)), bm.verts.new((x, y1, z))))
    for a, b in zip(rows, rows[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
    bm.normal_update()
    out_ = sum(f.normal.x * f.calc_center_median().x + f.normal.z * (f.calc_center_median().z - PZ) for f in bm.faces)
    if (out_ < 0) != flip:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


def arch_sweep(y, d0, d1, wy, n=32, t0=0.0, t1=1.0):
    """брус по арке: радиально от d0 до d1, по Y ширина wy (рёбра, окантовка торцов)"""
    bm = bmesh.new()
    geo.layers(bm)
    rings = []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        (xa, za), (xb, zb) = arch(t, d0), arch(t, d1)
        rings.append([bm.verts.new((xa, y - wy / 2, za)), bm.verts.new((xb, y - wy / 2, zb)),
                      bm.verts.new((xb, y + wy / 2, zb)), bm.verts.new((xa, y + wy / 2, za))])
    for a, b in zip(rings, rings[1:]):
        for j in range(4):
            k = (j + 1) % 4
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def end_wall(y, door=None, normal=-1):
    """торец под аркой выше цоколя столбиками от низа до арки; door = (полуширина, высота) — над проёмом столбики начинаются
    от его верха; normal — куда смотрит (±Y)"""
    bm = bmesh.new()
    geo.layers(bm)
    xs = [arch(i / N) for i in range(N + 1)]
    if door:
        xs += [(s * door[0], arch_z(door[0])) for s in (-1, 1)]
    xs.sort()
    for (xa, za), (xb, zb) in zip(xs, xs[1:]):
        if xb - xa < 1e-4:
            continue
        z0 = door[1] if door and abs(xa + xb) / 2 < door[0] else PZ
        pts = [(xa, z0), (xb, z0), (xb, zb), (xa, za)]
        pts = [q for i, q in enumerate(pts) if (Vector(q) - Vector(pts[i - 1])).length > 1e-4]
        bm.faces.new([bm.verts.new((x, y, z)) for x, z in pts])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bm.normal_update()
    for f in bm.faces:
        if (f.normal.y > 0) != (normal > 0):
            f.normal_flip()
    return bm


RIBS = [YF + 0.25 + (YB - YF - 0.5) * k / 5 for k in range(6)]
# ---------- цоколь, пол, площадка ----------
PT = 0.3
B.add('plinth', K.merge(*[K.box((PT, YB - YF + PT, PZ), (s * (A - PT / 2 + 0.08), (YF + YB) / 2, PZ / 2), r=0.02) for s in (-1, 1)]), m['plinth'])
B.add('plinth_ends', K.merge(*[K.box((A - 0.22 - (DX + 0.14), PT, PZ), (s * (A - 0.22 + DX + 0.14) / 2, YF, PZ / 2)) for s in (-1, 1)],
                             K.box((2 * A - 0.44, PT, PZ), (0, YB, PZ / 2))), m['plinth_x'])
B.add('plinth_cap', K.merge(*[K.box((0.36, YB - YF + 0.36, 0.04), (s * (A - PT / 2 + 0.08), (YF + YB) / 2, PZ + 0.015)) for s in (-1, 1)]),
      m['zinc'], 'Details')
B.add('floor', K.box((2 * A - 0.4, YB - YF, 0.1), (0, (YF + YB) / 2, 0.05)), m['floor'], uvw=0.6)
B.add('apron', K.box((7.9, 1.97, 0.1), (0.1, -5.1 + 0.985, 0.05), r=0.03), m['apron'])

# ---------- обшивка: гофрированный дюраль снаружи, изнанка внутри ----------
B.add('shell', strip(YF, YB + 0.05), m['shell'], noocc=1)
B.add('shell_inner', K.merge(strip(YF + 0.02, YB - 0.02, d=-0.05, flip=True, t0=0.0, t1=0.3, n=12),
                             strip(YF + 0.02, YB - 0.02, d=-0.05, flip=True, t0=0.7, t1=1.0, n=12)), m['shell_in'], uvw=0.3, noocc=1)
B.add('arch_ribs', K.merge(*[arch_sweep(y, 0.0, 0.11, 0.12, n=32) for y in RIBS]), m['rib'])
B.add('arch_trim', K.merge(arch_sweep(YF - 0.03, -0.07, 0.05, 0.08, n=48), arch_sweep(YB + 0.06, -0.07, 0.05, 0.08, n=48)), m['rib'])
B.add('rib_feet', K.merge(*[K.box((0.2, 0.26, 0.07), (s * (A + 0.02), y, PZ + 0.065)) for y in RIBS for s in (-1, 1)]), m['steel_x'], 'Details')
# заплата из белой панели корпорации на восточном скате, заклёпки по краю
PY0, PY1, PT0, PT1 = RIBS[2] + 0.12, RIBS[3] - 0.18, 0.655, 0.775
B.add('patch', strip(PY0, PY1, d=0.022, n=8, t0=PT0, t1=PT1), m['patch'], noocc=1)
PM, PL = (PY0 + PY1) / 2, PY1 - PY0
B.add('patch_edge', K.merge(*[arch_sweep(y, 0.0, 0.04, 0.055, n=8, t0=PT0, t1=PT1) for y in (PY0, PY1)],
                            *[arch_sweep(PM, 0.0, 0.04, PL + 0.055, n=1, t0=t - 0.004, t1=t + 0.004) for t in (PT0, PT1)]), m['rib'], 'Details')

# ---------- торцы ----------
B.add('front_wall', end_wall(YF, door=(DX + 0.12, DZ + 0.05), normal=-1), m['wall'], noocc=1)
B.add('back_wall', end_wall(YB + 0.04, normal=1), m['wall'], noocc=1)
B.add('back_wall_in', end_wall(YB - 0.03, normal=-1), m['shell_in'], uvw=0.35, noocc=1)
# сзади: блочная стенка (приёмка 2026-12-12: дверь и окно закрыты блоками — в запретах)
K.PAL['blk'] = (K.PAL['concrete_c'][0], '#B9A98E') + tuple(K.PAL['concrete_c'][2:])
m['blk'] = K2.mat_x('blk', name='B_blocks', dirt=0.55, z=(0.0, 0.5))
BKH, BKN = 0.35, 7                                # высота ряда, рядов
BKX = arch_x(BKH * BKN) - 0.04
blocks = []
for j in range(BKN):
    x = -BKX
    w = 0.84 if j % 2 == 0 else 0.42
    while x < BKX - 0.05:
        x1 = min(x + w, BKX)
        blocks.append(K.box((x1 - x - 0.022, 0.16, BKH - 0.022), ((x + x1) / 2, YB + 0.12, BKH * (j + 0.5))))
        x, w = x1, 0.84
B.add('back_blocks', K.merge(*blocks), m['blk'])
B.add('back_mortar', K.box((2 * BKX - 0.02, 0.12, BKH * BKN - 0.02), (0, YB + 0.11, BKH * BKN / 2)), m['plinth_x'])

# ---------- рулонные ворота ----------
GY = YF - 0.1
B.add('door_guides', K.merge(*[K.box((0.14, 0.2, DZ + 0.2), (s * (DX + 0.07), YF - 0.1, (DZ + 0.2) / 2), r=0.012) for s in (-1, 1)]), m['steel_z'])
B.add('guide_stripes', K.merge(*[K.box((0.145, 0.012, 1.3), (s * (DX + 0.07), YF - 0.204, 0.75)) for s in (-1, 1)],
                               *[K.box((0.012, 0.2, 1.3), (DX + 0.143 if s > 0 else -(DX + 0.143), YF - 0.1, 0.75)) for s in (-1, 1)]), m['haz_z'], 'Details')
HR = 0.24
HZ = DZ + 0.2
B.add('door_hood', K.merge(K.cyl((-(DX + 0.2), YF - 0.23, HZ), (DX + 0.2, YF - 0.23, HZ), HR),
                           K.box((2 * DX + 0.4, 0.22, 0.3), (0, YF - 0.11, HZ + 0.07))), m['zinc'])
B.add('hood_bands', K.merge(*[C.ring((x, YF - 0.23, HZ), HR + 0.008, 0.07, 0.018, 'X', 20) for x in (-1.3, 1.3)],
                            *[K.disc((s * (DX + 0.21), YF - 0.23, HZ), HR + 0.025, 0.03, 'X') for s in (-1, 1)]), m['steel_x'])
B.node('door_roll', (0, GY, DZ))
cur = bmesh.new()                                    # полотно из ламелей: профиль в плоскости YZ, вытянут по X
geo.layers(cur)
NS = 32
prof = []
hh = (DZ - 0.12) / NS
for k in range(NS):
    z0 = 0.12 + hh * k
    prof += [(GY, z0), (GY - 0.028, z0 + 0.025), (GY - 0.028, z0 + hh - 0.04), (GY - 0.008, z0 + hh - 0.012)]
prof.append((GY, DZ))
L_ = [cur.verts.new((-DX - 0.02, y, z)) for y, z in prof]
R_ = [cur.verts.new((DX + 0.02, y, z)) for y, z in prof]
for i in range(len(prof) - 1):
    cur.faces.new((L_[i], R_[i], R_[i + 1], L_[i + 1]))
cur.normal_update()
if sum(f.normal.y for f in cur.faces) > 0:
    bmesh.ops.reverse_faces(cur, faces=cur.faces[:])
B.add('door_curtain', cur, m['curtain'], 'door_roll', nocull=1)
B.add('door_bar', K.box((2 * DX + 0.04, 0.09, 0.18), (0, GY - 0.02, 0.2), r=0.01), m['haz_z'], 'door_roll')
B.add('door_handles', K.merge(*[K.box((0.4, 0.05, 0.05), (x, GY - 0.08, 0.95), r=0.012) for x in (-1.2, 1.2)],
                              *[K.box((0.04, 0.06, 0.05), (x + dx, GY - 0.04, 0.95)) for x in (-1.2, 1.2) for dx in (-0.16, 0.16)]), m['steel_x'], 'door_roll')
B.add('door_seal', K.box((2 * DX, 0.07, 0.02), (0, GY - 0.01, 0.11)), m['rubber'], 'door_roll')
# пульт ворот слева: коробка, две кнопки, кабель в короб
PX = -(DX + 0.14 + 0.35)
B.add('door_panel', K.box((0.26, 0.12, 0.38), (PX, YF - 0.06, 1.62), r=0.02), m['mod_y'])
B.add('door_panel_btn', K.merge(*[C.lathe([(0.04, 0.0), (0.04, 0.03)], (PX, YF - 0.12, 1.62 + dz), 'Y', 16) for dz in (-0.08, 0.08)]), m['hz_k'], 'Details')
B.add('door_panel_cable', C.rtube([(PX, YF - 0.03, 1.8), (PX, YF - 0.03, 4.0), (-DX - 0.12, YF - 0.1, HZ)], 0.02, 10), m['rubber'], 'Details')

# ---------- прожектор над воротами (lamp) ----------
LX, LZ = 1.35, 5.3
B.node('lamp', (LX, YF - 0.3, LZ))
B.add('lamp_body', K.merge(K.box((0.5, 0.2, 0.3), (LX, YF - 0.42, LZ), r=0.03, rot=(-25, 0, 0)),
                           *[K.box((0.46, 0.03, 0.02), (LX, YF - 0.3, LZ - 0.02 + 0.06 * k), rot=(-25, 0, 0)) for k in range(3)],
                           K.beam((LX, YF, LZ + 0.02), (LX, YF - 0.36, LZ + 0.02), 0.06, 0.06)), m['graphite'], 'lamp')
B.add('lamp_glass', IT.xf(K.box((0.42, 0.02, 0.22), (0, -0.105, 0)), Matrix.Translation((LX, YF - 0.42, LZ)) @ Matrix.Rotation(math.radians(-25), 4, 'X')),
      m['lamp'], 'lamp')

# ---------- жёлтая кран-балка: внутри вдоль ангара и наружу через фасад ----------
CZ = 5.75                      # балка поднята: крюк в покое (поза по умолчанию) — низ 4,64 м, над вездеходом 4,35
CY0, CY1 = YF + 0.35, YB - 0.35              # балка вся внутри: наружу не торчит (приёмка 2026-12-12)
B.add('crane_beam', K.merge(K.box((0.1, CY1 - CY0, 0.34), (0, (CY0 + CY1) / 2, CZ)),
                            K.box((0.3, CY1 - CY0, 0.045), (0, (CY0 + CY1) / 2, CZ - 0.19)),
                            K.box((0.3, CY1 - CY0, 0.045), (0, (CY0 + CY1) / 2, CZ + 0.19))), m['yellow'])
B.add('beam_stop', K.box((0.34, 0.1, 0.44), (0, CY0 + 0.05, CZ), r=0.015), m['haz_y'])
# тележка с электроталью (crane) и подвес с крюком (crane_hook)
CY = YF + 1.2
B.node('crane', (0, CY, CZ - 0.21))
B.add('crane_trolley', K.merge(K.box((0.44, 0.46, 0.1), (0, CY, CZ - 0.3), r=0.015),
                               *[K.box((0.05, 0.42, 0.3), (s * 0.2, CY, CZ - 0.16), r=0.012) for s in (-1, 1)]), m['graphite'], 'crane')
B.add('crane_wheels', K.merge(*[K.box((0.03, 0.12, 0.12), (s * 0.235, CY + dy, CZ - 0.13)) for s in (-1, 1) for dy in (-0.13, 0.13)]), m['steel_x'], 'crane')
B.add('crane_hoist', K.merge(C.lathe([(0.15, 0.0), (0.17, 0.03), (0.17, 0.4), (0.15, 0.43)], (-0.28, CY, CZ - 0.53), 'X'),
                             K.box((0.24, 0.3, 0.3), (0.28, CY, CZ - 0.53), r=0.03)), m['hoist'], 'crane')
HB = 5.0                        # подвес поднят: «опущен» — анимация игры (сдвиг crane_hook по −Z до 1,3 м)
B.node('crane_hook', (0, CY, CZ - 0.7), parent='crane')
B.add('crane_rope', K.merge(*[C.rtube([(dx, CY, CZ - 0.6), (dx, CY, HB)], 0.013, 10) for dx in (-0.045, 0.045)]), m['steel_z'], 'crane_hook')
B.add('crane_block', K.box((0.2, 0.12, 0.17), (0, CY, HB - 0.06), r=0.025), m['haz_y'], 'crane_hook')
hook = IT.bm_sweep([Vector((x, CY, HB - 0.36 + z)) for x, z in ((0, 0.24), (0, 0.15), (-0.045, 0.09), (-0.04, 0.03), (0.01, 0.0), (0.065, 0.02), (0.09, 0.08))],
                   [0.02, 0.022, 0.026, 0.028, 0.028, 0.022, 0.008], seg=12, up=(0, 1, 0))
B.add('crane_hook', hook, m['graphite'], 'crane_hook')

# ---------- турбодефлектор на коньке ----------
VY = 3.0
B.add('roof_vent', K2.lathe_at([(0.2, 0.0), (0.2, 0.16), (0.14, 0.18), (0.14, 0.22), (0.24, 0.28), (0.29, 0.38), (0.26, 0.5), (0.14, 0.58), (0.0, 0.6)],
                               (0, VY, PZ + HA - 0.03), 24), m['vent'], nocull=1)

# ---------- стойка силовых модулей под козырьком (восток у фасада) ----------
MX, MY = -3.2, YF - 0.62                          # слева от ворот: справа — шина
B.add('mod_canopy', K.merge(*[K.box((0.06, 0.06, 2.2), (MX + dx, MY - 0.42, 1.1)) for dx in (-0.46, 0.46)],
                            *[K.box((0.06, 0.9, 0.06), (MX + dx, MY + 0.03, 2.2)) for dx in (-0.46, 0.46)]), m['steel_z'])
B.add('mod_canopy_sheet', K.box((1.1, 1.08, 0.03), (MX, MY + 0.05, 2.29), rot=(6, 0, 0), r=0.008), m['zinc'])
B.add('mod_rack', K.merge(*[K.box((0.88, 0.56, 0.04), (MX, MY, z)) for z in (0.12, 0.84)],
                          *[K.box((0.05, 0.05, 1.45), (MX + dx, MY + dy, 0.72)) for dx in (-0.43, 0.43) for dy in (-0.27, 0.27)]), m['steel_z'])
mods, strp, hand, term, lights = [], [], [], [], []
for z in (0.14, 0.86):
    for k in range(2):
        x = MX - 0.2 + k * 0.4
        mods.append(K.box((0.35, 0.46, 0.46), (x, MY, z + 0.23), r=0.025))
        strp += [K.box((0.356, 0.466, 0.06), (x, MY, z + dz)) for dz in (0.09, 0.37)]
        for dy in (-0.12, 0.12):                     # две ручки сверху
            hand += [K.box((0.022, 0.022, 0.07), (x + dx, MY + dy, z + 0.49)) for dx in (-0.07, 0.07)]
            hand.append(K.box((0.165, 0.026, 0.026), (x, MY + dy, z + 0.53)))
        term += [K.box((0.046, 0.04, 0.046), (x + dx, MY - 0.25, z + 0.29)) for dx in (-0.1, 0.1)]
        lights.append(K.box((0.14, 0.02, 0.05), (x, MY - 0.236, z + 0.2)))
B.add('modules', K.merge(*mods), m['mod_y'])
B.add('module_stripes', K.merge(*strp), m['hz_k'], 'Details')
B.add('module_handles', K.merge(*hand), m['graphite'], 'Details')
B.add('module_terminals', K.merge(*term), m['steel_x'], 'Details')
B.add('module_lights', K.merge(*lights), m['mod'], 'Details')
B.add('mod_cable', C.rtube(K2.spline([(MX - 0.1, MY + 0.2, 1.3), (MX - 0.1, MY + 0.42, 1.7), (MX - 0.1, YF - 0.04, 1.85), (MX - 0.1, YF + 0.06, 1.8)], 4), 0.035, 10),
      m['rubber'], 'Details')

# ---------- внутри у западной стены: верстак с ящиками и запас канистр (видно при поднятых воротах) ----------
WX = -2.85
B.add('bench', K.merge(K.box((0.6, 1.8, 0.06), (WX, -1.6, 1.0)), K.box((0.52, 1.7, 0.86), (WX, -1.6, 0.54))), m['steel_x'])
B.add('cans', K.merge(*[K.box((0.2, 0.34, 0.46), (WX + 0.04, -1.2 - 0.42 * k, 1.26), r=0.03) for k in range(3)]),
      K2.mat_x('hz_y', name='B_can_ochre', dirt=0.0, extra=lambda nt, p, n, c: mixc(nt, 1.0, c, (0.62, 0.5, 0.45, 1.0), 'MULTIPLY')))

# ---------- большая тракторная шина справа от ворот: примета 2-го уровня (приёмка 2026-12-12) ----------
TR, TRI, TW = 0.95, 0.50, 0.58                    # наружный и внутренний радиус, ширина
TM = Matrix.Translation((3.05, YF - 0.55, 0.1 + TR + 0.05)) @ Matrix.Rotation(math.radians(22), 4, 'Z') @ Matrix.Rotation(math.radians(-4), 4, 'X')
h = TW / 2
prof = [(TRI, -h * 0.72), (TRI + 0.05, -h * 0.95), (TR - 0.2, -h * 1.04), (TR - 0.07, -h * 0.94), (TR, -h * 0.7),
        (TR, h * 0.7), (TR - 0.07, h * 0.94), (TR - 0.2, h * 1.04), (TRI + 0.05, h * 0.95), (TRI, h * 0.72), (TRI, -h * 0.72)]
tyre = [IT.xf(C.lathe(prof, (0, 0, 0), 'Y', 28, cap0=False, cap1=False), TM)]
for k in range(16):                               # грунтозацепы ёлочкой
    a = 2 * math.pi * k / 16
    for sd in (-1, 1):
        Mk = TM @ Matrix.Rotation(a + (0.5 * math.pi / 16 if sd > 0 else 0), 4, 'Y') @ Matrix.Translation((0, sd * h * 0.47, TR + 0.02)) @ Matrix.Rotation(math.radians(sd * 32), 4, 'Z')
        tyre.append(IT.xf(K.box((0.125, TW * 0.6, 0.09), (0, 0, 0)), Mk))
B.add('tyre', K.merge(*tyre), m['rubber'])
B.add('tyre_bead', K.merge(*[IT.xf(C.lathe([(TRI + 0.06, sd * (h * 0.97)), (TRI + 0.13, sd * (h * 1.06)), (TRI + 0.2, sd * (h * 0.99))], (0, 0, 0), 'Y', 28, cap0=False, cap1=False), TM)
                             for sd in (-1, 1)]), m['graphite'])

# ---------- пустышки ----------
B.empty('veh_slot', (0.0, 1.0, 0.1), (0, 0, 0))
B.empty('use', (2.45, -4.45, 0), K.FACE_N)          # вне полосы выезда вездехода (±2,06)
B.empty('bubble', (0.0, 1.0, 6.9))
B.empty('ready', (-2.95, YF - 0.75, 2.6))

print('DOOR_CLEAR', 2 * DX, DZ - 0.1, 'ARCH_X_AT_HOOD', round(arch_x(HZ), 3), 'HOOD', DX + 0.23)
C.finish(B, os.path.join(HERE, 'garage_2.blend'))

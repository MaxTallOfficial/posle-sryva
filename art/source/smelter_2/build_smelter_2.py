# Плавильня ур. 2 — smelter_2 (Каталог 2.3, таблица уровней): вагранка, эпоха «крепко» + «трофейное» (гермолюк).
# Толстый цилиндр печи, сложенный из светлых блоков и стянутый железными обручами, сверху — конус и труба до 4,5 м
# с искрогасителем; справа (восток) — загрузочная площадка на стальных стойках с лестницей; загрузочная дверца
# на уровне площадки — гермолюк со штурвалом и жёлто-чёрной разметкой ГО (рецепт виден: 4 гермомеханизма);
# по кругу — медное кольцо поддува с фурмами; внизу спереди — летка и жёлоб, по нему течёт рыжий металл;
# слева спереди — куча угля, справа спереди — стальная полка слитков.
# Площадка 3 × 3 м → 2 × 2 клетки (3 × 3 м), как у ур. 1. Фасад — юг (−Y).
# Круг правок 2026-12-06 (ревью P2, пакет 1): блоки — шлакоблок с копотью сверху и у летки/люка, уголь —
# конус из 35 угловатых кусков, бюджет — кольцо фурм 64 × 10, штурвал 64 × 6, ножки колпака — 8 граней.
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлые блоки / тёмные обручи, площадка / жёлто-чёрный обод гермолюка и медь.
# Подвижное: hermo_wheel (штурвал, ось X), hatch (люк на петлях, ось Z), mouth_glow (металл в летке и жёлобе —
# материал Smelter2Glow, рыжий), out_shelf → out_shelf_1…3; пустышки smoke (над трубой), fx_sparks (у летки),
# load (куда герой высыпает лом — у люка).
#
# Круг 2026-12-07 (загрузка): люк на 2,47 м — с земли не достать. Добавлен скип (skip_kit.py): бадья у земли внизу
# восточнее `use`, наклонные направляющие поднимают её к люку, лебёдка и канат у пятки, на оголовке блок; бадья
# опрокидывается на лоток feed_tray, сходящий в люк. Узлы: skip (каретка с люлькой), skip_bucket (бадья на шарнире у
# кромки); пустышки skip_low / skip_high / load. Площадка стала узким карнизом, лестница — с севера, полка слитков
# сдвинута на запад, `ready` поднят до 2,0 м, петли люка — с севера, точки поворота вложенных узлов исправлены.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/smelter_2/build_smelter_2.py        (→ smelter_2.blend)
#   python3 art/source/lib/blender_run.py art/source/smelter_2/export_smelter_2.py       (→ art/export/smelter_2.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/smelter_2.glb cells=2x2 out=/private/tmp/claude-501/s/066565979106/scratchpad/bE
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/smelter_2.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT
sys.path.insert(0, HERE)
import skip_kit as SK

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('smelter_2', cells=(2, 2))
m = K2.mats('block_l', 'steel_d', 'steel_l', 'iron_c', 'copper', 'hz_y', 'hz_k', 'alloy', 'coal', 'soot', 'plank',
           'rubber', 'stone', 'concrete')
m['glow'] = K.mat('soot', name='Smelter2Glow', emit=('#FF7A1E', 3.0))
# круг правок: блоки — шлакоблок (kit_p2.PAL_P2_R), копоть — один мягкий градиент сверху и ореолы у летки и люка,
# сколы серые и редкие (порог выше, мелкий шум — не чаще одного на 6–8 блоков)
_CX, _CY, _R = -0.2, 0.3, 0.66
# уголь: почти чёрный, без грязи снизу (куча ниже 0,45 м — грязь делала её бурой), блики на гранях
m['coal'] = K2.mat_x('coal_k', name='B_coal_k', dirt=0.0, fade=0.1, extra=K2.sheen('#9AA0AA', 0.55, 0.6, 0.95), spec=dict(hi=6.0))
rnd = random.Random(42)
B.node('Details')

# ---------- цилиндр печи из блоков, обручи ----------
CX, CY = -0.2, 0.3
R = 0.66
NZ, BH = 12, 0.2
B.add('base_ring', K.merge(K.disc((CX, CY, 0.06), R + 0.12, 0.12, 'Z', 20)), m['concrete'])
# копоть: блоки раздаются по пяти ступеням тона (основа плитки перекрашена — копоть читается и в атласе):
# мягкий градиент на верхних пяти рядах и ореолы у летки (спереди внизу) и у люка (восток, у площадки)
SOOT_L = (0.0, 0.18, 0.36, 0.54, 0.72)
_b0, _sc = K.PAL['block_l'], '#3A3631'


def _lerp_hex(h0, h1, t):
    a_, b_ = [int(h0[i:i + 2], 16) for i in (1, 3, 5)], [int(h1[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02X%02X%02X' % tuple(int(round(x + (y - x) * t)) for x, y in zip(a_, b_))


for lv, t in enumerate(SOOT_L):
    K.PAL['block_s%d' % lv] = (_b0[0], _lerp_hex(_b0[1], _sc, t), _b0[2], _b0[3],
                               dict(under=_lerp_hex(_b0[4]['under'], _sc, t), fade=_lerp_hex(_b0[4]['fade'], _sc, t)), _b0[5])
blocks = {lv: [] for lv in range(len(SOOT_L))}
for i in range(NZ):
    n = 14
    off = (math.pi / n) if i % 2 else 0.0
    for k in range(n):
        a = 2 * math.pi * k / n + off
        if i in (0, 1) and abs(math.degrees(a) - 270) < 14:          # проём летки спереди
            continue
        bl = K.box((2 * math.pi * R / n - 0.02, 0.24, BH - 0.015), (0, 0, 0), r=0.0)
        M = Matrix.Translation((CX + R * math.cos(a), CY + R * math.sin(a), 0.12 + BH / 2 + i * BH)) @ \
            Matrix.Rotation(a + math.pi / 2, 4, 'Z')
        sv = max(0.0, (i - 6.5) / 5.0) ** 1.2 * 0.8                    # градиент сверху
        da = abs((math.degrees(a) - 270 + 180) % 360 - 180)             # от летки (юг)
        sv = max(sv, (1.0 - i / 3.5) * max(0.0, 1.0 - da / 50.0) * 0.75)
        dh = abs((math.degrees(a) - 10 + 180) % 360 - 180)              # от люка (восток)
        sv = max(sv, max(0.0, 1.0 - abs(i - 11.3) / 3.0) * max(0.0, 1.0 - dh / 45.0) * 0.8)
        lv = min(range(len(SOOT_L)), key=lambda j: abs(SOOT_L[j] - sv))
        blocks[lv].append(IT.xf(bl, M))
for lv, bls in blocks.items():
    if bls:
        B.add('furnace_blocks_%d' % lv, K.merge(*bls),
              K2.mat_x('block_s%d' % lv, name='B_block_s%d' % lv, edge_thr=0.7, nscale=4.0, spec=dict(lo=0.08),
                       extra=K2.soot(2.52, 1.0, halos=(((_CX, _CY - _R, 0.38), 0.5), ((_CX + _R + 0.14, _CY + 0.12, 2.47), 0.55)),
                                     amt=0.35)))
ZT = 0.12 + NZ * BH                                  # верх кладки 2,52
B.add('furnace_core', K.HQ['raw_tube']([(CX, CY, 0.12), (CX, CY, ZT - 0.02)], R - 0.1, 16, cap=False), m['soot'])   # видна только в щелях кладки
hoops = []
for z in (0.55, 1.35, 2.15):
    t = K2.band_arc(R + 0.13, 0.11, 0.045, 0.0, 360.0, 64)      # плоская полоса-обруч, сечение прямоугольник
    geo.move(t, Vector((CX, CY, z)))
    hoops.append(t)
B.add('hoops', K.merge(*hoops), m['steel_d'])
# стяжные болты обручей
B.add('hoop_bolts', K.merge(*[K.box((0.06, 0.1, 0.08), (CX - R - 0.15, CY, z)) for z in (0.55, 1.35, 2.15)]),
      m['iron_c'], 'Details')
# верх: стальной конус и труба
top = geo.bm_lathe([(R + 0.14, ZT), (R + 0.14, ZT + 0.1), (0.24, ZT + 0.55), (0.0, ZT + 0.55)], seg=20)
geo.move(top, Vector((CX, CY, 0)))
B.add('furnace_hood', top, m['steel_d'])
B.add('stack', K.merge(K.cyl((CX, CY, ZT + 0.5), (CX, CY, 4.3), 0.2, 14),
                       K.cyl((CX, CY, 3.5), (CX, CY, 3.58), 0.24, 14)), m['steel_d'])
cap = geo.bm_lathe([(0.0, 0.22), (0.34, 0.0), (0.32, -0.02), (0.0, 0.18)], seg=14)
geo.move(cap, Vector((CX, CY, 4.3)))
B.add('stack_cap', K.merge(cap, *[K.HQ['raw_tube']([(CX + 0.15 * math.cos(a), CY + 0.15 * math.sin(a), 4.22),
                                        (CX + 0.15 * math.cos(a), CY + 0.15 * math.sin(a), 4.36)], 0.015, 8, cap=False)
                                  for a in (0.6, 2.7, 4.8)]), m['steel_d'])

# ---------- медное кольцо поддува и фурмы, воздуховод от вентилятора ----------
ring = K.HQ['raw_torus'](R + 0.32, 0.07, seg=64, rseg=10)          # бюджет: 64 × 10
geo.move(ring, Vector((CX, CY, 0.95)))
tuy = []
for k in range(6):
    a = 2 * math.pi * k / 6 + 0.3
    p0 = (CX + (R + 0.32) * math.cos(a), CY + (R + 0.32) * math.sin(a), 0.95)
    p1 = (CX + (R + 0.1) * math.cos(a), CY + (R + 0.1) * math.sin(a), 0.55)
    tuy.append(K.HQ['raw_tube']([p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, 0.85), p1], 0.04, 12, cap=False))   # концы — в кольце и в кладке
B.add('tuyere_ring', K.merge(ring, *tuy), m['copper'])
B.add('blower', K.merge(K.cyl((-1.18, 0.95, 0.12), (-1.18, 0.95, 0.62), 0.24, 14),
                        K.box((0.4, 0.4, 0.12), (-1.18, 0.95, 0.06))), m['steel_d'])
B.add('blower_duct', K.tube([(-1.18, 0.95, 0.5), (-1.0, 0.85, 0.95), (CX - R - 0.25, CY + 0.35, 0.95)], 0.08, 8),
      m['copper'])

# ---------- летка, жёлоб и рыжий металл (mouth_glow) ----------
my = CY - R
B.add('tap_frame', K.merge(K.box((0.34, 0.16, 0.08), (CX, my - 0.06, 0.6)),
                           K.box((0.08, 0.16, 0.44), (CX - 0.15, my - 0.06, 0.36)),
                           K.box((0.08, 0.16, 0.44), (CX + 0.15, my - 0.06, 0.36))), m['iron_c'])
trough = [K.box((0.22, 0.75, 0.05), (CX, my - 0.45, 0.42), rot=(-8, 0, 0)),
          K.box((0.04, 0.75, 0.12), (CX - 0.11, my - 0.45, 0.46), rot=(-8, 0, 0)),
          K.box((0.04, 0.75, 0.12), (CX + 0.11, my - 0.45, 0.46), rot=(-8, 0, 0)),
          K.box((0.06, 0.06, 0.38), (CX, my - 0.72, 0.19))]
B.add('trough', K.merge(*trough), m['steel_d'])
B.add('ladle', K2.lathe_at([(0.0, 0.0), (0.2, 0.0), (0.24, 0.3), (0.21, 0.3), (0.17, 0.04), (0.0, 0.04)], (CX, my - 0.98, 0.0)),
      m['iron_c'])
B.node('mouth_glow', (CX, my - 0.05, 0.42))
B.add('mouth_glow', K.merge(K.box((0.18, 0.06, 0.24), (CX, my + 0.01, 0.34)),
                            K.box((0.14, 0.72, 0.03), (CX, my - 0.45, 0.455), rot=(-8, 0, 0)),
                            K.disc((CX, my - 0.98, 0.25), 0.17, 0.03, 'Z', 12)), m['glow'], 'mouth_glow')

# ---------- загрузочная площадка (уже: восточная часть отдана скипу), лестница с севера, гермолюк ----------
# 2026-12-07: люк на 2,47 м недостижим с земли — бадья-скип у земли возвращает её к люку (skip_kit.py); площадка стала
# узким карнизом у люка (служебная), лестница — с севера, восточный борт и лом на площадке убраны.
PZ = 1.85
PX0, PX1, PY0, PY1 = CX + R + 0.08, 1.0, -0.15, 0.9
B.add('platform_deck', K.merge(*[K.box((PX1 - PX0, 0.2, 0.05), ((PX0 + PX1) / 2, PY0 + 0.11 + i * 0.21, PZ)) for i in range(5)]),
      m['plank'])
legs = [K.box((0.08, 0.08, PZ), (x, y, PZ / 2)) for x in (PX0 + 0.1, PX1 - 0.05) for y in (PY0 + 0.05, PY1 - 0.05)]
legs += [K.beam((PX1 - 0.05, PY0 + 0.05, 0.2), (PX1 - 0.05, PY1 - 0.05, PZ - 0.1), 0.05, 0.05),
         K.box((PX1 - PX0, 0.08, 0.1), ((PX0 + PX1) / 2, PY0 + 0.05, PZ - 0.08)),
         K.box((PX1 - PX0, 0.08, 0.1), ((PX0 + PX1) / 2, PY1 - 0.05, PZ - 0.08))]
B.add('platform_frame', K.merge(*legs), m['steel_d'])
# борт — только с юга (восток открыт для хода бадьи, север — вход с лестницы)
rail = [K.box((0.04, 0.04, 0.95), (x, PY0 + 0.03, PZ + 0.48)) for x in (PX0 + 0.04, PX0 + 0.2, PX0 + 0.36)]
rail += [K.box((0.36, 0.04, 0.04), (PX0 + 0.2, PY0 + 0.03, PZ + z)) for z in (0.5, 0.95)]
B.add('platform_rail', K.merge(*rail), m['hz_y'])
# лестница с севера на карниз
LX = (PX0 + PX1) / 2
LY0, LY1 = PY1 + 0.5, PY1 + 0.04
lad = [K.beam((LX + s * 0.18, LY0, 0.0), (LX + s * 0.18, LY1, PZ + 0.05), 0.06, 0.04) for s in (-1, 1)]
for i in range(6):
    t = (i + 0.5) / 6
    lad.append(K.box((0.36, 0.16, 0.035), (LX, LY0 + (LY1 - LY0) * t, PZ * t)))
B.add('ladder', K.merge(*lad), m['steel_d'])
# гермолюк на восточной стороне печи на уровне площадки; петли — с севера (дверь открывается наружу вдоль борта печи)
HZ = PZ + 0.62
hx_ = CX + R + 0.14
HY = CY + 0.12
HHY = HY + 0.33                                     # ось петель люка
B.add('hatch_collar', K.merge(K.disc((hx_ - 0.04, HY, HZ), 0.4, 0.14, 'X', 20)), m['alloy'])
B.node('hatch', (hx_ + 0.04, HHY, HZ), (0, 0, 0))
hy_, hk_ = K2.hazard_ring((hx_ + 0.05, HY, HZ), 0.31, 0.06, 0.08, 12, axis='X')
B.add('hatch_door', K.merge(K.disc((hx_ + 0.06, HY, HZ), 0.28, 0.08, 'X', 20)), m['alloy'], 'hatch')
B.add('hatch_ring_y', hy_, m['hz_y'], 'hatch')
B.add('hatch_ring_k', hk_, m['hz_k'], 'hatch')
B.add('hatch_hinges', K.merge(*[K.box((0.08, 0.12, 0.1), (hx_ + 0.06, HHY, HZ + dz)) for dz in (-0.15, 0.15)]),
      m['steel_d'], 'hatch')
SK.subnode(B, 'hermo_wheel', (hx_ + 0.14, HY, HZ), 'hatch')          # точка поворота — центр штурвала
B.add('hermo_wheel', K2.handwheel_lo((hx_ + 0.16, HY, HZ), 0.2, axis='X', spokes=3, rseg=6), m['steel_l'], 'hermo_wheel')   # литой штурвал: обод 64 × 6, спицы 6
# лоток от бадьи к люку: бадья в верхнем положении опрокидывается на него, лоток сходит в проём
tp0, tp1 = (hx_ + 0.0, HY, HZ - 0.30), (1.0 - 0.07, HY, HZ - 0.02)
tray = [K.beam(tp0, tp1, 0.44, 0.04)]
tray += [K.beam((tp0[0], HY + s * 0.2, tp0[2] + 0.07), (tp1[0], HY + s * 0.2, tp1[2] + 0.07), 0.04, 0.12) for s in (-1, 1)]
tray += [K.box((0.05, 0.05, 0.52), (0.88, HY + s * 0.17, PZ + 0.025 + 0.26)) for s in (-1, 1)]
B.add('feed_tray', K.merge(*tray), m['steel_d'])

# ---------- куча угля слева спереди: конус из 35 угловатых кусков 3–12 см на низком холмике ----------
KX, KY, KR, KH = -1.0, -0.8, 0.4, 0.3
mound = K.HQ['raw_lathe']([(0.0, KH), (0.1, KH * 0.85), (0.24, KH * 0.45), (KR, 0.0)], 16, cap1=False)
for v in mound.verts:
    if v.co.z > 0.01:
        v.co.x *= 1.0 + rnd.uniform(-0.12, 0.12)
        v.co.y *= 1.0 + rnd.uniform(-0.12, 0.12)
        v.co.z *= 1.0 + rnd.uniform(-0.1, 0.1)
for v in mound.verts:
    v.co.y *= 0.85
geo.move(mound, Vector((KX, KY, 0)))
co = [mound]
for k in range(35):
    rr = KR * math.sqrt(rnd.uniform(0.0, 1.0)) * 0.95
    r = rnd.uniform(0.015, 0.03) + 0.03 * (rr / KR) * rnd.uniform(0.3, 1.0)       # крупные скатились вниз
    a = rnd.uniform(0, 6.28)
    h = KH * max(0.0, 1.0 - rr / KR) ** 1.1
    b_ = K2.chunk(r, rnd, squash=0.75)
    geo.move(b_, Vector((KX + rr * math.cos(a), KY + rr * math.sin(a) * 0.85, h + r * 0.35)))
    co.append(b_)
B.add('coal_pile', K.merge(*co), m['coal'], smooth=False)
B.add('coal_shovel', K.merge(K.cyl((-0.72, -0.62, 0.05), (-0.55, -0.1, 0.95), 0.02, 6),
                             K.box((0.2, 0.04, 0.24), (-0.74, -0.68, 0.12), rot=(-20, 0, 15))), m['steel_d'], 'Details')

# ---------- стальная полка слитков справа спереди (out_shelf) ----------
SX, SY = 0.55, -0.95                # 2026-12-07: полка сдвинута на запад — на её месте стоит бадья скипа
B.add('shelf', K.merge(K.box((0.9, 0.36, 0.04), (SX, SY, 0.42)),
                       *[K.box((0.04, 0.04, 0.42), (SX + dx, SY + dy, 0.21)) for dx in (-0.42, 0.42) for dy in (-0.15, 0.15)]),
      m['steel_d'])
B.node('out_shelf', (SX, SY, 0.44))
for s in range(3):
    nd = 'out_shelf_%d' % (s + 1)
    x = SX - 0.28 + s * 0.28
    SK.subnode(B, nd, (x, SY, 0.44), 'out_shelf')          # точка поворота слитка — в его осях (раньше уезжала)
    ing = [K.box((0.22, 0.1, 0.055), (x + dx, SY + dy, 0.44 + 0.0275 + dz), r=0.012, rot=(0, 0, rz + rnd.uniform(-5, 5)))
           for dx, dy, dz, rz in ((0, -0.07, 0, 0), (0, 0.07, 0, 0), (0, 0, 0.055, 90))]
    B.add(nd, K.merge(*ing), m['steel_l'], nd)
B.add('cable', K.tube([(-1.18, 0.95, 0.3), (-1.3, 1.1, 0.2), (-1.3, 1.25, 0.02)], 0.016, 5), m['rubber'], 'Details')

# ---------- скип: бадья у земли, лебёдка, направляющие к люку (решение 2026-12-07, вариант «б») ----------
sk = SK.build(B, m, H_low=(0.93, -0.98, 0.72), H_high=(0.93, HY, 2.58), tdir=(-1, 0), rho=0.09,
              supports=((0.30, 0.0), (0.62, 0.0), (1.0, 0.0)), ties=(0.45, 0.82))
print('SKIP', sk['theta'], sk['Pf'], sk['Pt'])

# ---------- пустышки ----------
B.empty('use', (0.55, -1.3, 0), K.FACE_N)
B.empty('bubble', (-0.9, 0.3, 3.3))
B.empty('ready', (0.55, -0.95, 2.0))
B.empty('smoke', (CX, CY, 4.75))
B.empty('fx_sparks', (CX, my - 0.98, 0.35))
# load (куда герой высыпает сырьё) — центр зева бадьи внизу, ставит SK.build

KP.tris_by_node(B)
print('PARTS', sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name.split('.', 1)[-1]) for o in B.it.parts), reverse=True)[:22])
B.save(os.path.join(HERE, 'smelter_2.blend'))

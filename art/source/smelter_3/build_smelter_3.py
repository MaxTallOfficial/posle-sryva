# Плавильня ур. 3 — smelter_3 (Каталог 2.3, таблица уровней): дуговая печь, эпоха «ладно». Приземистый круглый
# котёл на люльке (наклоняется при сливе, носок к фасаду), сверху — крышка-купол, сквозь неё три графитовых
# электрода на поворотной стреле; стрела на колонне в северо-западном углу (верх 5,0 м — примета издалека);
# толстые кабели петлёй от стрелы к шкафу трансформатора; рядом — стойка силовых модулей в белых корпусах
# (рецепт виден: 4 силовых модуля, 20 проводов); над шкафом и стойкой — дюралевый навес. Под носком — ковш.
# Площадка 3 × 3 м → 2 × 2 клетки (3 × 3 м), как у ур. 1–2. Фасад — юг (−Y).
# Круг правок 2026-12-06 (ревью P2, пакет 1): светящиеся щели-кольца вокруг электродов и смотровая щель (arc_glow),
# шкаф трансформатора — белый пластик мягче с грязью по низу, кабели и изоляторы — по правилу мелкого, кольца мачты — в фактуре.
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлый дюраль и белые корпуса модулей / тёмный котёл, электроды / холодные бело-голубые вспышки дуги.
# Подвижное: tap (котёл с носком наклоняется вокруг оси X), lid (крышка поднимается с электродами),
# electrodes (опускаются по Z и подрагивают), arc_glow (щель под крышкой — материал Smelter3Arc, холодный
# голубой), mouth_glow (металл в носке и ковше — Smelter3Glow, рыжий), out_shelf → out_shelf_1…3;
# пустышки smoke (над крышкой), fx_arc (вспышки), fx_sparks (у носка).
#
# Круг 2026-12-07 (загрузка): дуговую печь грузили «сверху» — с земли недостижимо. Добавлен скип (общий skip_kit.py из
# smelter_2): бадья у земли восточнее ковша, почти вертикальные направляющие, лебёдка и канат, бадья опрокидывается на
# лоток charge_chute на плече крышки. Узлы: skip, skip_bucket; пустышки skip_low / skip_high / load. Полка слитков сдвинута
# на восток, `use` — к ней, `ready` поднят до 2,0 м, точки поворота вложенных узлов (mouth_glow, out_shelf_1…3) исправлены.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/smelter_3/build_smelter_3.py        (→ smelter_3.blend)
#   python3 art/source/lib/blender_run.py art/source/smelter_3/export_smelter_3.py       (→ art/export/smelter_3.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/smelter_3.glb cells=2x2 out=/private/tmp/claude-501/s/066565979106/scratchpad/bE
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/smelter_3.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT
sys.path.insert(0, os.path.join(HERE, '..', 'smelter_2'))
import skip_kit as SK          # скип-подъёмник общий с smelter_2 (art/source/smelter_2/skip_kit.py)

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('smelter_3', cells=(2, 2))
m = K2.mats('dural', 'alloy', 'steel_d', 'steel_l', 'iron_c', 'graphite', 'white_p', 'rubber', 'copper', 'concrete',
           'soot', 'hz_y', 'hz_k')
m['arc'] = K2.mat('white_p', name='Smelter3Arc', emit=('#A8E0FF', 3.0))
m['glow'] = K.mat('soot', name='Smelter3Glow', emit=('#FF7A1E', 3.0))
m['mod'] = K2.mat('white_p', name='Smelter3Mod', emit=('#FFB030', 3.0))
# круг правок: шкаф трансформатора — белый пластик мягче (kit_p2.PAL_P2_R), грязь по низу шкафа на 20 см, выгорание сверху;
# мачта — жёлтые кольца в фактуре (не геометрией)
m['white_tr'] = K2.mat_x('white_p', name='B_white_tr', z=(0.12, 0.32), dirt=0.5, fade=0.55, spec=dict(lo=0.2))
m['mast'] = K2.mat_x('dural', name='B_dural_mast', extra=K2.z_band([0.4, 0.7, 1.0], [0.55, 0.85, 1.15], '#E8B41E'))
rnd = random.Random(43)
B.node('Details')

# ---------- основание и люлька ----------
CX, CY = -0.3, 0.0
R = 0.72
B.add('pad', K.box((2.0, 1.9, 0.12), (CX + 0.1, CY + 0.05, 0.06), r=0.02), m['concrete'])
B.add('cradle', K.merge(*[K.box((0.24, 1.3, 0.3), (CX + s * 0.62, CY, 0.27), r=0.02) for s in (-1, 1)],
                        *[K.box((0.3, 0.3, 0.12), (CX + s * 0.62, CY + d * 0.5, 0.18)) for s in (-1, 1) for d in (-1, 1)]),
      m['alloy'])
B.add('cradle_stripes', K.merge(*[K2.hazard_band((CX + s * 0.62 - 0.12, CY - 0.651, 0.2), (CX + s * 0.62 + 0.12, CY - 0.651, 0.2),
                                                 0.1, 0.01, 4, up=(0, 1, 0))[0] for s in (-1, 1)]), m['hz_y'], 'Details')

# ---------- котёл (tap: наклоняется вокруг оси X у носка) ----------
ZB0, ZB1 = 0.42, 1.32
B.node('tap', (CX, CY - R, ZB0 + 0.1))
shell = geo.bm_lathe([(0.0, ZB0), (R - 0.15, ZB0), (R, ZB0 + 0.15), (R, ZB1), (R + 0.06, ZB1), (R + 0.06, ZB1 + 0.06),
                      (0.0, ZB1 + 0.06)], seg=24)
geo.move(shell, Vector((CX, CY, 0)))
B.add('vessel', shell, m['steel_d'], 'tap')
bands = []
for z in (ZB0 + 0.35, ZB0 + 0.7):
    t = K2.band_arc(R + 0.02, 0.09, 0.04, 0.0, 360.0, 64)           # плоский бандаж, сечение прямоугольник
    geo.move(t, Vector((CX, CY, z)))
    bands.append(t)
B.add('vessel_bands', K.merge(*bands), m['iron_c'], 'tap')
# носок к фасаду
B.add('spout', K.merge(K.box((0.3, 0.42, 0.14), (CX, CY - R - 0.12, ZB1 - 0.14), rot=(-12, 0, 0)),
                       K.box((0.05, 0.42, 0.12), (CX - 0.14, CY - R - 0.12, ZB1 - 0.06), rot=(-12, 0, 0)),
                       K.box((0.05, 0.42, 0.12), (CX + 0.14, CY - R - 0.12, ZB1 - 0.06), rot=(-12, 0, 0))), m['steel_d'], 'tap')
SK.subnode(B, 'mouth_glow', (CX, CY - R - 0.1, ZB1 - 0.06), 'tap')          # точка поворота — в осях модели
B.add('mouth_glow', K.merge(K.box((0.22, 0.4, 0.03), (CX, CY - R - 0.12, ZB1 - 0.06), rot=(-12, 0, 0))), m['glow'], 'mouth_glow')
# поворотные цапфы
B.add('trunnions', K.merge(*[K.cyl((CX + s * (R + 0.02), CY, 0.62), (CX + s * (R + 0.16), CY, 0.62), 0.1, 12) for s in (-1, 1)]),
      m['iron_c'], 'tap')

# ---------- крышка (lid), дуга под крышкой (arc_glow) ----------
B.node('lid', (CX, CY, ZB1 + 0.06))
lid = geo.bm_lathe([(R + 0.1, ZB1 + 0.1), (R + 0.1, ZB1 + 0.2), (0.45, ZB1 + 0.48), (0.3, ZB1 + 0.55), (0.0, ZB1 + 0.55)], seg=24)
geo.move(lid, Vector((CX, CY, 0)))
B.add('lid', lid, m['steel_d'], 'lid')
_lr = K2.band_arc(R + 0.1, 0.08, 0.06, 0.0, 360.0, 64)
geo.move(_lr, Vector((CX, CY, ZB1 + 0.15)))
B.add('lid_ring', _lr, m['alloy'], 'lid')
B.add('lid_lugs', K.merge(*[K.box((0.12, 0.12, 0.14), (CX + (R + 0.12) * math.cos(a), CY + (R + 0.12) * math.sin(a), ZB1 + 0.18))
                            for a in (0.5, 2.6, 4.7)]), m['iron_c'], 'lid')
B.node('arc_glow', (CX, CY, ZB1 + 0.08))
_arc = K.merge(*[geo.bm_torus(R + 0.03, 0.025, seg=24, rseg=4, arc=50, a0=a) for a in (-80, 20, 140, 230)])
geo.move(_arc, Vector((CX, CY, ZB1 + 0.09)))
_glow = [_arc]
for k in range(3):                       # щели-кольца 5 см вокруг трёх электродов на крышке: видно с игровой камеры
    a = math.radians(90 + 120 * k)
    _rf = K2.ring_flat((CX + 0.24 * math.cos(a), CY + 0.24 * math.sin(a), ZB1 + 0.553), 0.092, 0.142, 64)
    for v in _rf.verts:                  # по поверхности крышки: плоский верх до r 0,3, дальше скат к r 0,45
        rr = math.hypot(v.co.x - CX, v.co.y - CY)
        v.co.z = ZB1 + 0.554 - (0.0 if rr <= 0.3 else (rr - 0.3) / 0.15 * 0.07)
    _glow.append(_rf)
_sv = K2.band_arc(R + 0.008, 0.05, 0.012, 245.0, 295.0, 10)    # смотровая щель спереди на котле под крышкой
geo.move(_sv, Vector((CX, CY, ZB1 - 0.06)))
_glow.append(_sv)
B.add('arc_slit', K.merge(*_glow), m['arc'], 'arc_glow')

# ---------- стрела на колонне и электроды ----------
MX, MY = -1.12, 0.92
B.add('mast', K.merge(K.cyl((MX, MY, 0.12), (MX, MY, 4.75), 0.14, 16),
                      K.box((0.5, 0.5, 0.2), (MX, MY, 0.22), r=0.02),
                      K.cyl((MX, MY, 4.75), (MX, MY, 4.95), 0.18, 16)), m['mast'])     # жёлтые кольца — в фактуре мачты
AZ = 3.5
EC = Vector((CX, CY, 0))
B.add('boom', K.merge(K.beam((MX, MY, AZ), (CX + 0.1, CY - 0.05, AZ), 0.24, 0.3),
                      K.beam((MX, MY, 4.6), (CX + 0.1, CY - 0.05, AZ + 0.15), 0.06, 0.06),
                      K.box((0.7, 0.36, 0.3), (CX, CY, AZ), r=0.02)), m['dural'])
B.node('electrodes', (CX, CY, AZ - 0.15))
el, clamps = [], []
for k in range(3):
    a = math.radians(90 + 120 * k)
    x, y = CX + 0.24 * math.cos(a), CY + 0.24 * math.sin(a)
    el.append(K.cyl((x, y, ZB1 + 0.2), (x, y, AZ + 0.55), 0.09, 12))
    clamps.append(K.cyl((x, y, AZ - 0.32), (x, y, AZ - 0.18), 0.13, 12))
B.add('electrode_rods', K.merge(*el), m['graphite'], 'electrodes')
B.add('electrode_clamps', K.merge(*clamps), m['copper'], 'electrodes')
# толстые кабели петлёй от стрелы к трансформатору
TX, TY = 0.82, 0.88
cab = []
for k, dz in enumerate((0.0, 0.1, 0.2)):
    cab.append(K.HQ['raw_tube'](K2.spline([(CX + 0.32, CY + 0.05 * k, AZ - 0.05 + dz * 0.3), (0.2, 0.55 + 0.05 * k, 2.7 - dz),
                                           (TX - 0.3, TY - 0.15 + 0.05 * k, 2.1), (TX - 0.3, TY - 0.15 + 0.05 * k, 1.85)], 3),
                                0.05, 8))           # кабель — сечение 8 (правило мелкого), провис сглажен
B.add('power_cables', K.merge(*cab), m['rubber'])

# ---------- шкаф трансформатора, стойка силовых модулей, дюралевый навес ----------
B.add('transformer', K.merge(K.box((0.95, 0.6, 1.7), (TX, TY, 0.97), r=0.02),
                             *[K.box((0.06, 0.62, 1.2), (TX - 0.35 + k * 0.14, TY, 0.95)) for k in range(6)]), m['white_tr'])
B.add('transformer_sign', K.box((0.3, 0.02, 0.22), (TX + 0.2, TY - 0.31, 1.45)), m['hz_y'], 'Details')
B.add('insulators', K.merge(*[K2.lathe_raw([(0.0, 0.0), (0.07, 0.0), (0.05, 0.05), (0.07, 0.1), (0.05, 0.15), (0.07, 0.2),
                                           (0.0, 0.22)], (TX - 0.3 + k * 0.15, TY - 0.15, 1.82), 32) for k in range(3)]),
      m['white_p'], 'Details')
RX, RY = 0.92, -0.05
B.add('module_rack', K.merge(*[K.box((0.04, 0.5, 1.4), (RX + s * 0.36, RY, 0.82)) for s in (-1, 1)],
                             *[K.box((0.76, 0.5, 0.03), (RX, RY, z)) for z in (0.3, 0.8, 1.3)]), m['steel_d'])
mods, lights = [], []
for z in (0.32, 0.82):
    for k in range(2):
        x = RX - 0.17 + k * 0.34
        mods.append(K.box((0.28, 0.4, 0.42), (x, RY, z + 0.23), r=0.03))
        lights.append(K.box((0.14, 0.02, 0.04), (x, RY - 0.21, z + 0.34)))
B.add('modules', K.merge(*mods), m['white_p'])
B.add('module_lights', K.merge(*lights), m['mod'], 'Details')
B.add('module_cables', K.merge(*[K.HQ['raw_tube']([(RX - 0.17 + k * 0.34, RY + 0.2, 0.6 + 0.5 * (k % 2)), (RX, RY + 0.4, 0.9),
                                                   (TX, TY - 0.3, 0.7)], 0.025, 8) for k in range(2)]), m['rubber'], 'Details')
NX0, NX1, NY0, NY1 = 0.38, 1.38, -0.42, 1.3
NZ = 2.3
B.add('canopy_posts', K.merge(*[K.box((0.08, 0.08, NZ), (x, y, NZ / 2)) for x in (NX0 + 0.05, NX1 - 0.05)
                                for y in (NY0 + 0.05, NY1 - 0.08)]), m['alloy'])
B.add('canopy', K.merge(K.box((NX1 - NX0 + 0.06, NY1 - NY0 + 0.06, 0.04), ((NX0 + NX1) / 2, (NY0 + NY1) / 2, NZ + 0.04)),
                        K.box((NX1 - NX0 + 0.06, 0.04, 0.12), ((NX0 + NX1) / 2, NY0 - 0.02, NZ))), m['dural'])
B.add('canopy_rivets', K.merge(K2.rivets((NX0, NY0 - 0.045, NZ), (NX1, NY0 - 0.045, NZ), 8, 0.018, 'Y')), m['dural'], 'Details')

# ---------- ковш под носком, полка слитков ----------
B.add('ladle', K.merge(K2.lathe_at([(0.0, 0.0), (0.22, 0.0), (0.27, 0.36), (0.24, 0.36), (0.19, 0.04), (0.0, 0.04)],
                                   (CX, CY - R - 0.5, 0.0), 16),
                       K.box((0.08, 0.6, 0.05), (CX + 0.29, CY - R - 0.5, 0.3), rot=(0, 0, 0))), m['iron_c'])
B.add('ladle_metal', K.disc((CX, CY - R - 0.5, 0.3), 0.23, 0.03, 'Z', 16), m['glow'], 'mouth_glow')
SX, SY = 1.0, -0.98              # 2026-12-07: полка сдвинута на восток — рядом стоит бадья скипа
B.add('shelf', K.merge(K.box((0.9, 0.36, 0.04), (SX, SY, 0.42)),
                       *[K.box((0.04, 0.04, 0.42), (SX + dx, SY + dy, 0.21)) for dx in (-0.42, 0.42) for dy in (-0.15, 0.15)]),
      m['steel_d'])
B.node('out_shelf', (SX, SY, 0.44))
for s in range(3):
    nd = 'out_shelf_%d' % (s + 1)
    x = SX - 0.28 + s * 0.28
    SK.subnode(B, nd, (x, SY, 0.44), 'out_shelf')
    ing = [K.box((0.22, 0.1, 0.055), (x + dx, SY + dy, 0.44 + 0.0275 + dz), r=0.012, rot=(0, 0, rz + rnd.uniform(-5, 5)))
           for dx, dy, dz, rz in ((0, -0.07, 0, 0), (0, 0.07, 0, 0), (0, 0, 0.055, 90))]
    B.add(nd, K.merge(*ing), m['steel_l'], nd)
B.add('ground_cable', K.HQ['raw_tube']([(TX + 0.3, TY + 0.3, 0.4), (TX + 0.4, TY + 0.42, 0.02)], 0.03, 8), m['rubber'], 'Details')

# ---------- скип: бадья у земли, лебёдка, направляющие, загрузочный лоток на крышке (решение 2026-12-07, «б») ----------
# Крышку электропечи не откидывают: шихта идёт в бадью у земли, бадья едет по почти вертикальным направляющим и опрокидывается
# к печи на лоток, сходящий в загрузочное окно на плече крышки (лоток едет с крышкой — узел lid).
HL, HH = (0.26, -0.95, 0.80), (0.26, -0.72, 2.30)
sk = SK.build(B, m, H_low=HL, H_high=HH, tdir=(0, 1), rho=0.09, W=0.42, Lb=0.36, Hb=0.34, Hf=0.18,
              supports=(), ties=(0.3, 0.62, 0.92), brace_to=(NX0 + 0.05, NY0 + 0.05, 2.12), winch_dy=0.1)
print('SKIP', sk['theta'], sk['Pf'], sk['Pt'])
cp0, cp1 = (0.26, HH[1] - 0.02, HH[2] - 0.06), (0.26, -0.42, ZB1 + 0.3)
chute = [K.beam(cp0, cp1, 0.34, 0.04)]
chute += [K.beam((0.26 + s_ * 0.18, cp0[1], cp0[2] + 0.07), (0.26 + s_ * 0.18, cp1[1], cp1[2] + 0.07), 0.04, 0.14) for s_ in (-1, 1)]
chute += [K.box((0.44, 0.22, 0.16), (0.26, -0.37, ZB1 + 0.3), r=0.01)]        # загрузочное окно на плече крышки
B.add('charge_chute', K.merge(*chute), m['steel_d'], 'lid')

# ---------- пустышки ----------
B.empty('use', (0.8, -1.32, 0), K.FACE_N)
B.empty('bubble', (-1.0, -0.2, 3.0))
B.empty('ready', (0.8, -1.0, 2.0))
B.empty('smoke', (CX, CY, ZB1 + 0.8))
B.empty('fx_arc', (CX, CY, ZB1 + 0.15))
B.empty('fx_sparks', (CX, CY - R - 0.35, ZB1 - 0.1))
# load (куда герой кладёт шихту) — центр зева бадьи внизу, ставит SK.build

KP.tris_by_node(B)
print('PARTS', sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name.split('.', 1)[-1]) for o in B.it.parts), reverse=True)[:22])
B.save(os.path.join(HERE, 'smelter_3.blend'))

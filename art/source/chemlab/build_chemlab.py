# Химлаборатория — chemlab (Каталог 2.4): мастерская химика. Будка из светлых блоков с тёмной плоской крышей;
# фасад — стена-витрина в стальной раме (переплёты без стёкол: стекло в игре непрозрачно, а стол с колбами
# должен быть виден), за ней — стол с колбами из кварцевого стекла, пузырьки в них мягко светятся (рецепт: кварц);
# снаружи справа — медный перегонный куб с куполом на топке из блоков, «лебединая шея» идёт к змеевику в тёмной
# бочке с водой (рецепт: медь), из крана бочки капает в бутыль; вытяжная труба до 5 м — из неё фиолетовый пар
# (запоминающаяся деталь); бурые подтёки под кубом; спереди справа — стеллаж с готовыми бутылями (out_rack).
# Площадка (Предложение Каталога) 5 × 4 м → 3 × 3 клетки (4,5 × 4,5 м). Фасад — юг (−Y). Высота будки 3,5 м.
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлые блоки / тёмная крыша и бочка / медь куба и змеевика.
# Подвижное: flasks (колбы — материал ChemGlow, светятся фиолетовым), fire (огонь в топке — ChemFire),
# out_rack → out_rack_1…3; пустышки steam (над трубой), drip (капли из крана бочки), worker_spot (химик у куба).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/chemlab/build_chemlab.py        (→ chemlab.blend)
#   python3 art/source/lib/blender_run.py art/source/chemlab/export_chemlab.py       (→ art/export/chemlab.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/chemlab.glb cells=3x3 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/chemlab.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('chemlab', cells=(3, 3))
m = K2.mats('block_l', 'black', 'graphite', 'steel_d', 'steel_l', 'copper', 'glass_c', 'rubber', 'plank', 'plank_y',
            'concrete', 'iron_c', 'soot', 'tin', 'enamel', 'rust', 'stone')
m['flask'] = K.mat('glass_c', name='ChemGlow', emit=('#B57CFF', 3.0))
m['fire'] = K.mat('soot', name='ChemFire', emit=('#FF7A1E', 3.0))
rnd = random.Random(81)
B.node('Details')

# ---------- будка из блоков, крыша, витрина ----------
X0, X1, Y0, Y1 = -2.05, 0.55, -0.4, 2.05
NR = 14
ZT = NR * 0.2
B.add('slab', K.box((X1 - X0 + 0.2, Y1 - Y0 + 0.2, 0.1), ((X0 + X1) / 2, (Y0 + Y1) / 2, 0.05), r=0.02), m['concrete'])
walls = [KP.block_wall(X0, X1, Y1 - 0.1, 0.1, NR, bl=0.65, seed=1, r=0.0),
         KP.block_wall(Y0 + 0.2, Y1 - 0.2, X0 + 0.1, 0.1, NR, bl=0.65, seed=2, along='Y', r=0.0),
         KP.block_wall(Y0 + 0.2, Y1 - 0.2, X1 - 0.1, 0.1, NR, seed=3, along='Y', r=0.0),
         KP.block_wall(X0, X1, Y0 + 0.1, 0.1, 4, seed=4, r=0.0),                 # цоколь витрины
         KP.block_wall(X0, X1, Y0 + 0.1, 0.1 + 2.4, 2, seed=5, r=0.0)]           # перемычка над витриной
B.add('walls', K.merge(*walls), m['block_l'])
WZ0, WZ1 = 0.9, 2.5
mul = [K.box((X1 - X0 - 0.2, 0.1, 0.08), ((X0 + X1) / 2, Y0 + 0.05, WZ0 + 0.04)),
       K.box((X1 - X0 - 0.2, 0.1, 0.08), ((X0 + X1) / 2, Y0 + 0.05, WZ1 - 0.04))]
for k in range(5):
    x = X0 + 0.1 + (X1 - X0 - 0.2) * k / 4
    mul.append(K.box((0.07, 0.1, WZ1 - WZ0), (x, Y0 + 0.05, (WZ0 + WZ1) / 2)))
mul.append(K.box((X1 - X0 - 0.2, 0.06, 0.04), ((X0 + X1) / 2, Y0 + 0.05, 1.95)))
B.add('showcase_frame', K.merge(*mul), m['steel_d'])
B.add('sill', K.box((X1 - X0 - 0.1, 0.24, 0.04), ((X0 + X1) / 2, Y0 + 0.02, WZ0 - 0.0)), m['steel_l'])
B.add('roof', K.merge(K.box((X1 - X0 + 0.2, Y1 - Y0 + 0.2, 0.12), ((X0 + X1) / 2, (Y0 + Y1) / 2, ZT + 0.16)),
                      K.box((X1 - X0 + 0.24, 0.06, 0.24), ((X0 + X1) / 2, Y0 - 0.1, ZT + 0.12))), K.mat('rubber'))
# рубероид полосами внахлёст (рисунок кровли геометрией, видно с игровой камеры)
B.add('roof_felt', K2.felt_roof(X0 - 0.08, X1 + 0.08, Y0 - 0.08, Y1 + 0.08, ZT + 0.22, ZT + 0.22, n=6, t=0.02), K.mat('rubber'))
B.add('door', K.merge(K.box((0.04, 0.8, 2.0), (X1 + 0.0, 1.2, 1.1), r=0.01)), m['steel_d'])
B.add('door_handle', K.box((0.04, 0.04, 0.14), (X1 + 0.04, 0.88, 1.1)), m['steel_l'], 'Details')
# вытяжная труба на крыше до 5 м, колпак
PX, PY = -1.55, 1.5
B.add('flue', K.merge(K.cyl((PX, PY, ZT + 0.2), (PX, PY, 4.85), 0.16, 14), K.cyl((PX, PY, 3.9), (PX, PY, 3.98), 0.19, 14),
                      K.box((0.5, 0.5, 0.2), (PX, PY, ZT + 0.3), r=0.02)), m['steel_d'])
cap = geo.bm_lathe([(0.0, 0.2), (0.3, 0.0), (0.28, -0.02), (0.0, 0.16)], seg=14)
geo.move(cap, Vector((PX, PY, 4.85)))
B.add('flue_cap', K.merge(cap, *[K.cyl((PX + 0.13 * math.cos(a), PY + 0.13 * math.sin(a), 4.78), (PX + 0.13 * math.cos(a), PY + 0.13 * math.sin(a), 4.92), 0.012, 4)
                                 for a in (0.5, 2.6, 4.7)]), m['steel_d'])

# ---------- стол с колбами за витриной ----------
TZ = 0.95
TY = Y0 + 0.45
B.add('lab_table', K.merge(K.box((X1 - X0 - 0.4, 0.55, 0.05), ((X0 + X1) / 2, TY, TZ - 0.025)),
                           *[K.box((0.05, 0.05, TZ - 0.15), (x, TY + dy, 0.1 + (TZ - 0.15) / 2)) for x in (X0 + 0.3, X1 - 0.3) for dy in (-0.22, 0.22)]),
      m['steel_l'])
B.node('flasks', ((X0 + X1) / 2, TY, TZ))
fl = []
for k, (x, r, h) in enumerate(((-1.6, 0.11, 0.3), (-1.25, 0.09, 0.26), (-0.95, 0.13, 0.34), (-0.6, 0.1, 0.28), (-0.3, 0.12, 0.3), (0.05, 0.09, 0.24))):
    if k % 2 == 0:
        fl.append(K2.lathe_at([(0.0, 0.0), (r, 0.0), (r * 1.05, h * 0.3), (r * 0.4, h * 0.75), (r * 0.35, h), (0.0, h)], (x, TY - 0.05, TZ), 12))
    else:
        fl.append(K2.lathe_at([(0.0, 0.0), (r * 0.5, 0.0)] + [(r * math.sin(math.radians(a)), r - r * math.cos(math.radians(a))) for a in (40, 90, 140)] +
                              [(r * 0.35, 2 * r + 0.03), (r * 0.3, h), (0.0, h)], (x, TY - 0.05, TZ), 12))
B.add('flasks', K.merge(*fl), m['flask'], 'flasks')
B.add('flask_stands', K.merge(*[K.box((0.04, 0.04, 0.5), (x, TY + 0.15, TZ + 0.25)) for x in (-1.4, -0.45)],
                              K.box((1.1, 0.03, 0.03), (-0.92, TY + 0.15, TZ + 0.45))), m['steel_d'], 'Details')
B.add('burner', K.merge(K.cyl((-0.95, TY - 0.05, TZ), (-0.95, TY - 0.05, TZ + 0.04), 0.08, 10)), m['steel_d'], 'Details')
B.add('shelf_back', K.merge(K.box((1.8, 0.25, 0.03), (-0.75, Y1 - 0.35, 1.7)), K.box((1.8, 0.25, 0.03), (-0.75, Y1 - 0.35, 2.2))), m['plank'])
B.add('shelf_jars', K.merge(*[KP.jar((-1.5 + k * 0.3, Y1 - 0.35, 1.715), 0.08, 0.18, 10) for k in range(0, 6, 2)]), m['tin'], 'Details')

# ---------- перегонный куб снаружи справа ----------
SX, SY = 1.25, 0.95
B.add('firebox', K.merge(KP.block_wall(SX - 0.4, SX + 0.4, SY - 0.3, 0.0, 3, bl=0.4, bh=0.2, t=0.2, seed=7, r=0.0),
                         KP.block_wall(SX - 0.4, SX + 0.4, SY + 0.3, 0.0, 3, bl=0.4, bh=0.2, t=0.2, seed=8, r=0.0),
                         KP.block_wall(SY - 0.2, SY + 0.2, SX + 0.3, 0.0, 3, bl=0.4, bh=0.2, t=0.2, seed=9, along='Y', r=0.0)), m['block_l'])
B.node('fire', (SX - 0.3, SY, 0.2))
B.add('fire', K.merge(K.box((0.12, 0.36, 0.3), (SX - 0.32, SY, 0.2))), m['fire'], 'fire')
pot = geo.bm_lathe([(0.0, 0.6), (0.36, 0.6), (0.46, 0.75), (0.48, 1.0), (0.4, 1.18), (0.18, 1.28), (0.0, 1.28)], seg=20)
geo.move(pot, Vector((SX, SY, 0)))
B.add('still_pot', pot, m['copper'])
dome = geo.bm_lathe([(0.12, 1.28), (0.24, 1.36), (0.26, 1.5), (0.18, 1.62), (0.06, 1.7), (0.05, 1.82), (0.0, 1.82)], seg=16)
geo.move(dome, Vector((SX, SY, 0)))
B.add('still_dome', dome, m['copper'])
BX, BY = 1.6, -0.35
neck = K.tube([(SX, SY, 1.8), (SX + 0.05, SY - 0.2, 1.9), (BX - 0.15, BY + 0.3, 1.45), (BX - 0.05, BY + 0.05, 1.0)], 0.045, 8)
B.add('still_neck', neck, m['copper'])
_t = K2.band_arc(0.485, 0.06, 0.03, 0.0, 360.0, 64)
geo.move(_t, Vector((SX, SY, 0.98)))
B.add('still_bands', _t, m['iron_c'])
# бочка с водой и змеевик
B.add('barrel', K.merge(K2.lathe_at([(0.0, 0.0), (0.34, 0.0), (0.38, 0.45), (0.34, 0.9), (0.3, 0.9), (0.33, 0.45), (0.3, 0.06), (0.0, 0.06)],
                                    (BX, BY, 0.0), 18)), m['graphite'])
_h = [K2.band_arc(0.36, 0.05, 0.025, 0.0, 360.0, 64) for _ in range(2)]
geo.move(_h[0], Vector((BX, BY, 0.2)))
geo.move(_h[1], Vector((BX, BY, 0.7)))
B.add('barrel_hoops', K.merge(*_h), m['iron_c'])
B.add('water', K.disc((BX, BY, 0.8), 0.31, 0.02, 'Z', 16), K.mat('bucket'))
B.add('coil', IT.bm_helix(0.45, 1.05, 0.2, 0.12, 0.03, seg=5, ppt=14, cx=BX, cy=BY), m['copper'])
B.add('tap', K.merge(K.cyl((BX, BY - 0.36, 0.25), (BX, BY - 0.48, 0.25), 0.025, 6), K.cyl((BX, BY - 0.48, 0.25), (BX, BY - 0.48, 0.18), 0.02, 6)),
      m['copper'], 'Details')
B.add('drip_bottle', KP.bottle((BX, BY - 0.48, 0.0), 0.08, 0.16, 10), m['glass_c'])
B.add('stains', K.merge(K.box((0.9, 0.7, 0.012), (SX - 0.1, SY - 0.55, 0.006), r=0.004), K.box((0.5, 0.4, 0.012), (BX, BY - 0.45, 0.006), r=0.004)),
      m['rust'], 'Details')

# ---------- стеллаж готового (out_rack) спереди справа ----------
RX, RY = 0.3, -1.55
B.add('rack', K.merge(*[K.box((1.1, 0.34, 0.03), (RX, RY, z)) for z in (0.35, 0.8)],
                      *[K.box((0.04, 0.04, 0.95), (RX + dx, RY + dy, 0.475)) for dx in (-0.53, 0.53) for dy in (-0.15, 0.15)]), m['plank_y'])
B.node('out_rack', (RX, RY, 0.37))
for s in range(3):
    nd = 'out_rack_%d' % (s + 1)
    x = RX - 0.35 + s * 0.35
    B.node(nd, (x, RY, 0.37), parent='out_rack')
    B.add(nd, K.merge(*[KP.bottle((x + dx, RY + dy, 0.365), 0.05, 0.22, 8) for dx, dy in ((-0.06, 0.0), (0.06, 0.0))]),
          K.mat('green'), nd)

# ---------- пустышки ----------
B.empty('use', (1.3, -1.6, 0), K.FACE_N)
B.empty('worker_spot', (SX - 0.2, SY - 0.75, 0), (0, 0, 180))
B.empty('steam', (PX, PY, 5.15))
B.empty('drip', (BX, BY - 0.48, 0.2))
B.empty('bubble', (-0.75, 0.8, 4.0))
B.empty('ready', (0.3, -1.55, 1.6))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'chemlab.blend'))

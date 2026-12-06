# Костёр — campfire (Каталог 2.1, ТЗ 4.2 / 7.3 / 8): кострище в камнях, внутри обод колёсного диска, чайник на
# перекладине между двумя рогатинами; рядом брёвна-сиденья и поленница. Герой с костром не работает: место сбора
# и свет ночью. Площадка 2 × 2 клетки (3 × 3 м), кострище 1,4 × 1,4 м.
# Два состояния: «холодный» — узел fire скрыт (видны угли-головешки и зола), «горит» — узел fire виден
# (языки пламени и тлеющие угли — материал CampfireGlow со свечением). Точка света light, дым smoke.
# Тона: светлые камни и зола / тёмные головешки, ржавый обод, рогатины / акцент — голубой эмалированный чайник.
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq: брёвна, обод, чайник, пламя), фаски камней в 2 сегмента,
# рисунок фактур ярче; топор, воткнутый в пень, кружка на пне, растопка у поленницы, сковорода на камнях.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/campfire/build_campfire.py                                     (→ campfire.blend)
#   $T/brun.sh -f art/source/campfire/campfire.blend art/source/campfire/export_campfire.py
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/campfire.glb cells=2x2 tag=_lit
#   … hide=fire tag=_cold
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.hq()
K.PAL['flame'] = ('plastic_ivory', '#FF9A30', 0.0, 0.5, dict(under='#FF7A1E', fade='#FFC060'), {})
K.PAL['ash'] = ('plaster_limewash', '#9C978C', 0.25, 0.6, dict(under='#7E7A72', fade='#B0ABA0'), {})
B = K.Building('campfire', cells=(2, 2))
m = K.mats('stone', 'rust', 'soot', 'ash', 'old', 'dark', 'bark', 'endgrain', 'blue', 'steel', 'plank', 'enamel',
           'steel_l')
m['glow'] = K.mat('flame', name='CampfireGlow', emit=('#FF8A2A', 3.0))
rnd = random.Random(11)
B.node('Details')

FX, FY = -0.05, -0.05        # центр кострища (чуть к камере — сиденья сзади)

# ---------- камни вокруг ----------
st = []
n = 13
for i in range(n):
    a = 2 * math.pi * i / n + rnd.uniform(-0.08, 0.08)
    r = 0.56 + rnd.uniform(-0.02, 0.03)
    s = rnd.uniform(0.85, 1.15)
    st.append(K.box((0.24 * s, 0.2 * s, 0.17 * s), (FX + r * math.cos(a), FY + r * math.sin(a), 0.07 * s), r=0.05,
                    rot=(rnd.uniform(-8, 8), rnd.uniform(-8, 8), math.degrees(a) + 90)))
B.add('stones', K.merge(*st), m['stone'])

# ---------- обод колёсного диска (лежит плашмя) ----------
prof = [(0.36, 0.0), (0.36, 0.035), (0.315, 0.05), (0.31, 0.17), (0.355, 0.19), (0.355, 0.22), (0.335, 0.22),
        (0.33, 0.195), (0.29, 0.175), (0.295, 0.055), (0.34, 0.03), (0.34, 0.0), (0.36, 0.0)]
rim = geo.bm_lathe(prof, seg=20, cap0=False, cap1=False)
geo.move(rim, Vector((FX, FY, 0.0)))
B.add('rim', rim, m['steel'])
B.add('ash', K.cyl((FX, FY, 0.0), (FX, FY, 0.075), 0.3, 16), m['ash'])

# ---------- головешки шалашом ----------
logs = []
for k in range(4):
    a = math.radians(45 + 90 * k + rnd.uniform(-12, 12))
    p0 = (FX + 0.34 * math.cos(a), FY + 0.34 * math.sin(a), 0.07)
    p1 = (FX + 0.04 * math.cos(a), FY + 0.04 * math.sin(a), 0.36)
    logs.append(K.log(p0, p1, 0.045, seed=60 + k, seg=6, wobble=0.06))
B.add('brands', K.merge(*logs), [m['soot'], m['soot']])

# ---------- рогатины и перекладина, чайник ----------
SX = 0.78
sticks = []
for s in (-1, 1):
    x = FX + s * SX
    sticks.append(K.log((x, FY, -0.05), (x, FY, 0.86), 0.035, seed=70 + s, seg=6, wobble=0.03))
    sticks.append(K.log((x, FY, 0.72), (x + s * 0.12, FY, 0.95), 0.025, seed=72 + s, seg=5, wobble=0.02))
B.add('forks', K.merge(*sticks), [m['dark'], m['endgrain']])
B.add('crossbar', K.log((FX - SX - 0.1, FY, 0.86), (FX + SX + 0.12, FY, 0.86), 0.03, seed=75, seg=6, wobble=0.02),
      [m['old'], m['endgrain']])
B.node('kettle', (FX, FY, 0.86))
KZ = 0.5
body = geo.bm_lathe([(0.0, 0.0), (0.13, 0.0), (0.155, 0.04), (0.16, 0.1), (0.13, 0.17), (0.07, 0.2), (0.07, 0.22),
                     (0.0, 0.22)], seg=14)
geo.move(body, Vector((FX, FY, KZ)))
spout = K.tube([(FX + 0.13, FY, KZ + 0.07), (FX + 0.21, FY, KZ + 0.15), (FX + 0.25, FY, KZ + 0.2)], 0.025, 6)
B.add('kettle', K.merge(body, spout), m['blue'], 'kettle', smooth=True)
handle = geo.bm_torus(0.12, 0.01, seg=10, rseg=4, arc=180.0)
handle.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
geo.move(handle, Vector((FX, FY, KZ + 0.2)))
hook = K.cyl((FX, FY, KZ + 0.32), (FX, FY, 0.86), 0.01, 4)
B.add('kettle_hook', K.merge(handle, hook, K.cyl((FX, FY, KZ + 0.22), (FX, FY, KZ + 0.24), 0.05, 10)),
      m['steel'], 'kettle', smooth=True)

# ---------- брёвна-сиденья (сзади и слева) и поленница справа сзади ----------
B.add('seat_n', K.log((FX - 0.55, 1.0, 0.16), (FX + 0.6, 1.06, 0.16), 0.16, seed=80, seg=9),
      [m['bark'], m['endgrain']])
B.add('seat_w', K.log((-1.02, -0.65, 0.15), (-1.06, 0.45, 0.15), 0.15, seed=81, seg=9),
      [m['bark'], m['endgrain']])
B.add('stump', K.log((0.95, 0.85, 0.0), (0.95, 0.85, 0.42), 0.2, seed=82, seg=9, wobble=0.05),
      [m['bark'], m['endgrain']])
fw = []
for i, (dx, z) in enumerate(((-0.12, 0.06), (0.0, 0.06), (0.12, 0.06), (-0.06, 0.165), (0.06, 0.165))):
    fw.append(K.log((0.98 + dx, 0.05 + dx * 0.3, z), (1.0 + dx, -0.5 + dx * 0.2, z + 0.01), 0.06, seed=90 + i, seg=6))
B.add('firewood', K.merge(*fw), [m['bark'], m['endgrain']], smooth=True)
# топор, воткнутый в пень, и кружка на пне
AXX, AXY, AXZ = 0.95, 0.85, 0.42
B.add('axe_head', K.merge(IT.xf(IT.bm_slab([(-0.02, -0.05), (0.13, -0.08), (0.15, 0.06), (0.0, 0.04)], 0.012, 0.004,
                                           0.008, axis='Y'),
                                Matrix.Translation((AXX - 0.04, AXY, AXZ + 0.02)) @
                                Matrix.Rotation(math.radians(-60), 4, 'Y'))), m['steel_l'], smooth=True)
B.add('axe_handle', K.cyl((AXX - 0.05, AXY, AXZ + 0.05), (AXX - 0.38, AXY - 0.02, AXZ + 0.48), 0.02), m['old'],
      smooth=True)
mug = geo.bm_lathe([(0.0, 0.0), (0.045, 0.0), (0.045, 0.1), (0.04, 0.1), (0.0, 0.08)], seg=64)
geo.move(mug, Vector((AXX + 0.1, AXY - 0.06, AXZ)))
mh = K.HQ['raw_torus'](0.03, 0.008, seg=32, rseg=6, arc=200, a0=-100)
IT.xf(mh, Matrix.Rotation(math.radians(90), 4, 'X'))
geo.move(mh, Vector((AXX + 0.15, AXY - 0.06, AXZ + 0.055)))
B.add('mug', K.merge(mug, mh), m['enamel'], smooth=True)
# растопка — щепа у поленницы, сковорода на камне кострища
B.add('kindling', K.merge(*[K.box((0.04, 0.42, 0.025), (0.7 + i * 0.05, -0.25 + i * 0.03, 0.015 + 0.02 * (i % 2)),
                                  rot=(0, 0, 8 * i - 10)) for i in range(4)]), m['endgrain'])
pan = geo.bm_lathe([(0.0, 0.0), (0.12, 0.0), (0.14, 0.04), (0.13, 0.04), (0.11, 0.012), (0.0, 0.012)], seg=64)
geo.move(pan, Vector((FX - 0.55, FY - 0.45, 0.13)))
B.add('pan', K.merge(pan, K.cyl((FX - 0.55 - 0.13, FY - 0.45 - 0.05, 0.16), (FX - 0.55 - 0.36, FY - 0.45 - 0.15, 0.17),
                                0.014)), m['soot'], smooth=True)

# ---------- огонь (узел fire: виден, когда горит) ----------
B.node('fire', (FX, FY, 0.08))
fl = []
for k, (dx, dy, h, r) in enumerate(((0.0, 0.0, 0.4, 0.16), (0.11, 0.04, 0.3, 0.11), (-0.1, 0.06, 0.28, 0.11),
                                     (0.03, -0.11, 0.26, 0.1), (-0.06, -0.06, 0.22, 0.09))):
    prof = [(0.0, 0.0), (r, 0.04), (r * 0.95, h * 0.3), (r * 0.55, h * 0.6), (r * 0.18, h * 0.86), (0.0, h)]
    f = geo.bm_lathe(prof, seg=8)
    f.transform(Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z'))
    f.transform(Matrix.Rotation(math.radians(rnd.uniform(-10, 10)), 4, 'X'))
    geo.move(f, Vector((FX + dx, FY + dy, 0.1)))
    fl.append(f)
B.add('flames', K.merge(*fl), m['glow'], 'fire')
emb = []
for k in range(7):
    a = rnd.uniform(0, 6.28)
    rr = rnd.uniform(0.05, 0.22)
    emb.append(K.box((0.07, 0.06, 0.035), (FX + rr * math.cos(a), FY + rr * math.sin(a), 0.085), r=0.012,
                     rot=(0, 0, rnd.uniform(0, 90))))
B.add('embers', K.merge(*emb), m['glow'], 'fire')

# ---------- пустышки ----------
B.empty('light', (FX, FY, 0.6))
B.empty('smoke', (FX, FY, 0.75))

B.save(os.path.join(HERE, 'campfire.blend'))

# Ткацкий станок ур. 1 — loom_1 (Каталог 2.3; ТЗ): ручной деревенский ткацкий станок под тентом; привод —
# моторчик от вентилятора качает батан через кривошип. Рама из светлого бруса, натянутые нити основы — жёлтые и
# синие (акцент), ремизки (heddles) ходят вверх-вниз, батан (batan) качается, челнок (shuttle) бегает, на переднем
# валу — намотанная ткань. Слева корзина со льном (fiber_in), справа на скамье рулоны ткани (out_rolls, 3 ступени).
# Тент натянут на четыре жерди над задней половиной станка (передняя часть открыта игровой камере). 2,4 м.
# Площадка 3 × 2,5 м → 2 × 2 клетки = 3 × 3 м.
# Тона: светлая рама и тент / тёмные стойки / яркие нити основы.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/loom_1/build_loom_1.py          (→ loom_1.blend)
#   Blender -b art/source/loom_1/loom_1.blend --python art/source/loom_1/export_loom_1.py
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots.py -- art/export/loom_1.glb cells=2x2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/loom_1.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
B = K.Building('loom_1', cells=(2, 2))
K.PAL['thread_y'] = ('plastic_ivory', '#E8B42A', 0.0, 0.3, dict(under='#C8961E', fade='#F0C850'), {})
K.PAL['thread_b'] = ('plastic_ivory', '#2F6DC0', 0.0, 0.3, dict(under='#285CA0', fade='#4A88D4'), {})
K.PAL['flax'] = ('wood_bleached', '#CDB98A', 0.3, 0.3, dict(under='#B09E72', fade='#DCCCA2'), dict(along='Z'))
K.PAL['canvas'] = ('plastic_ivory', '#DCD3BE', 0.0, 3.0, dict(under='#D2C9B4', fade='#E8E1D0'), dict(bump=0.2))
m = K.mats('plank_v', 'plank', 'dark', 'old', 'thread_y', 'thread_b', 'cloth', 'flax', 'canvas', 'enamel',
           'steel', 'rubber', 'graphite')
rnd = random.Random(41)

# ---------- рама станка ----------
LX, LY0, LY1 = 0.62, -0.75, 0.55          # полуширина, перёд и зад станка
fr = []
for x in (-LX, LX):
    fr.append(K.beam((x, LY0, 0), (x, LY0, 1.0), 0.08))
    fr.append(K.beam((x, LY1, 0), (x, LY1, 1.7), 0.08))
    fr.append(K.beam((x, LY0, 0.95), (x, LY1, 0.95), 0.08))
    fr.append(K.beam((x, LY0, 0.15), (x, LY1, 0.15), 0.07))
fr.append(K.beam((-LX - 0.05, LY1, 1.66), (LX + 0.05, LY1, 1.66), 0.08))          # верхняя перекладина
B.add('frame', K.merge(*fr), m['plank_v'])
B.add('beams', K.merge(K.cyl((-LX, LY1 - 0.02, 0.98), (LX, LY1 - 0.02, 0.98), 0.07, 10),           # навой
                       K.cyl((-LX, LY0 + 0.02, 0.98), (LX, LY0 + 0.02, 0.98), 0.05, 10)), m['dark'])   # грудница
B.add('cloth_roll', K.cyl((-LX + 0.08, LY0 + 0.12, 0.62), (LX - 0.08, LY0 + 0.12, 0.62), 0.11, 12), m['cloth'],
      smooth=True)
B.add('cloth_woven', K.box((2 * LX - 0.18, 0.5, 0.008), (0, LY0 + 0.3, 0.99)), m['cloth'])
# нити основы: полосы жёлтые и синие от навоя к ткани
NY, NB = [], []
n = 14
for i in range(n):
    x = -LX + 0.12 + i * (2 * LX - 0.24) / (n - 1)
    st = K.beam((x, LY1 - 0.06, 1.04), (x, LY0 + 0.56, 0.995), 0.035, 0.006)
    (NY if (i // 2) % 2 == 0 else NB).append(st)
B.add('warp_y', K.merge(*NY), m['thread_y'])
B.add('warp_b', K.merge(*NB), m['thread_b'])

# ремизки: две рамки на шнурах с верхней перекладины
B.node('heddles', (0, 0.12, 1.15))
hd = []
for k, y in enumerate((0.07, 0.17)):
    z = 1.15 + (0.05 if k else -0.03)
    hd.append(K.box((2 * LX - 0.2, 0.025, 0.03), (0, y, z + 0.17)))
    hd.append(K.box((2 * LX - 0.2, 0.025, 0.03), (0, y, z - 0.17)))
    for x in (-LX + 0.12, LX - 0.12):
        hd.append(K.box((0.025, 0.025, 0.37), (x, y, z)))
B.add('heddles', K.merge(*hd), m['dark'], 'heddles')
B.add('heddle_cords', K.merge(*[K.cyl((x, 0.12, 1.36), (x, LY1 - 0.02, 1.62), 0.006, 4) for x in (-0.35, 0.35)]),
      m['cloth'], 'heddles')

# батан: качается вокруг оси X внизу (шарнир на нижних брусьях)
BY = -0.12
B.node('batan', (0, BY, 0.18))
B.add('batan', K.merge(K.beam((-LX + 0.06, BY, 0.18), (-LX + 0.06, BY - 0.05, 1.12), 0.05),
                       K.beam((LX - 0.06, BY, 0.18), (LX - 0.06, BY - 0.05, 1.12), 0.05),
                       K.box((2 * LX - 0.06, 0.07, 0.05), (0, BY - 0.04, 0.98)),
                       K.box((2 * LX - 0.06, 0.05, 0.05), (0, BY - 0.05, 1.14))), m['plank_v'], 'batan')
B.add('reed', K.box((2 * LX - 0.16, 0.012, 0.13), (0, BY - 0.045, 1.065)), m['steel'], 'batan')
# челнок на ткани у батана
B.node('shuttle', (-0.3, BY - 0.13, 1.02))
sh = IT.bm_sweep([Vector((-0.42, BY - 0.13, 1.02)), Vector((-0.3, BY - 0.13, 1.025)), Vector((-0.18, BY - 0.13, 1.02))],
                 0.03, 0.022, seg=6, up=(0, 0, 1))
for v in sh.verts:
    t = abs(v.co.x + 0.3) / 0.12
    c = Vector((v.co.x, BY - 0.13, 1.02))
    v.co = c + (v.co - c) * max(0.15, 1 - t ** 2)
B.add('shuttle', sh, m['dark'], 'shuttle', smooth=True)

# привод: моторчик от вентилятора на правой стойке, кривошип к батану
MX, MY, MZ = LX + 0.16, BY + 0.25, 0.6
B.add('motor', K.merge(K.cyl((MX, MY, MZ), (MX + 0.16, MY, MZ), 0.08, 12),
                       K.box((0.1, 0.12, 0.04), (MX + 0.08, MY, MZ - 0.09))), m['enamel'])
B.add('motor_mount', K.merge(K.beam((LX, MY, MZ - 0.11), (MX + 0.16, MY, MZ - 0.11), 0.04),
                             K.disc((MX - 0.02, MY, MZ), 0.06, 0.02, 'X', 10)), m['graphite'])
B.add('crank', K.beam((MX - 0.04, MY + 0.04, MZ + 0.04), (LX + 0.03, BY - 0.02, 0.85), 0.025), m['steel'])
B.add('cord', K.tube([(MX + 0.16, MY, MZ), (MX + 0.3, MY + 0.2, 0.3), (MX + 0.35, MY + 0.6, 0.02),
                      (MX + 0.3, 1.2, 0.02)], 0.01, 4), m['rubber'])

# ---------- тент над задней половиной ----------
PX, PY0, PY1, PZ0, PZ1 = 1.3, 0.0, 1.35, 2.25, 2.4
B.add('tent_poles', K.merge(*[K.cyl((x, y, 0), (x, y, z), 0.045, 7)
                              for x in (-PX, PX) for y, z in ((PY0, PZ0), (PY1, PZ1))]), m['dark'])
bm = bmesh.new(); geo.layers(bm)
nx, ny = 6, 3
grid = []
for j in range(ny + 1):
    t = j / ny
    row = []
    for i in range(nx + 1):
        u = i / nx
        x = -PX - 0.1 + (2 * PX + 0.2) * u
        y = PY0 - 0.15 + (PY1 - PY0 + 0.3) * t
        z = PZ0 + (PZ1 - PZ0) * t - 0.12 * math.sin(math.pi * u) * math.sin(math.pi * t) + 0.02
        row.append(bm.verts.new((x, y, z)))
    grid.append(row)
for j in range(ny):
    for i in range(nx):
        bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.012)
B.add('tent', bm, m['canvas'], smooth=True)
B.add('guy_ropes', K.merge(*[K.cyl((x, y, z), (x * 1.08, y + s * 0.25, 0.02), 0.006, 4)
                             for x in (-PX, PX) for y, z, s in ((PY1, PZ1, 1),)]), m['cloth'])

# ---------- корзина со льном (fiber_in) слева ----------
FX, FY = -1.05, -0.65
basket = geo.bm_lathe([(0.0, 0.0), (0.2, 0.0), (0.26, 0.36), (0.24, 0.36), (0.18, 0.03), (0.0, 0.03)], seg=12)
geo.move(basket, Vector((FX, FY, 0)))
B.add('basket', basket, m['old'], smooth=True)
flax = geo.bm_ico(0.24, 1, squash=0.55)
geo.move(flax, Vector((FX, FY, 0.36)))
B.add('flax', K.merge(flax, *[K.beam((FX + rnd.uniform(-0.1, 0.1), FY + rnd.uniform(-0.1, 0.1), 0.3),
                                     (FX + rnd.uniform(-0.3, 0.3), FY + rnd.uniform(-0.3, 0.3), 0.55 + rnd.uniform(0, 0.1)),
                                     0.02, 0.006) for _ in range(6)]), m['flax'])

# ---------- скамья с рулонами (out_rolls) справа ----------
RX, RY = 1.05, -0.75
B.add('bench', K.merge(K.box((0.62, 0.42, 0.04), (RX, RY, 0.38)),
                       *[K.beam((RX + dx, RY + dy, 0), (RX + dx, RY + dy, 0.36), 0.05) for dx in (-0.26, 0.26)
                         for dy in (-0.16, 0.16)]), m['plank'])
B.node('out_rolls', (RX, RY, 0.4))
for s in range(3):
    nd = 'out_rolls_%d' % (s + 1)
    z = 0.4 + 0.09 + s * 0.16
    B.node(nd, (RX, RY, z - 0.09), parent='out_rolls')
    rolls = []
    for k in range(2 if s < 2 else 1):
        y = RY - 0.09 + k * 0.18 if s < 2 else RY
        rolls.append(K.cyl((RX - 0.28, y, z), (RX + 0.28, y, z), 0.08, 10))
    B.add(nd, K.merge(*rolls), m['cloth'], nd, smooth=True)

# ---------- пустышки ----------
B.empty('use', (FX + 0.1, FY - 0.6, 0), K.FACE_N)
B.empty('fiber_in', (FX, FY, 0.55))
B.empty('bubble', (0.0, 0.5, 2.9))
B.empty('ready', (0.0, LY0 - 0.3, 1.9))

B.save(os.path.join(HERE, 'loom_1.blend'))

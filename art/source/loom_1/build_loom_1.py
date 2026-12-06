# Ткацкий станок ур. 1 — loom_1 (Каталог 2.3; ТЗ): ручной деревенский ткацкий станок под тентом; привод —
# моторчик от вентилятора качает батан через кривошип. Рама из светлого бруса, натянутые нити основы — жёлтые и
# синие (акцент), ремизки (heddles) ходят вверх-вниз, батан (batan) качается, челнок (shuttle) бегает, на переднем
# валу — намотанная ткань. Слева корзина со льном (fiber_in), справа на скамье рулоны ткани (out_rolls, 3 ступени).
# Тент натянут на четыре жерди над задней половиной станка (передняя часть открыта игровой камере). 2,4 м.
# Площадка 3 × 2,5 м → 2 × 2 клетки = 3 × 3 м.
# Тона: светлая рама и тент / тёмные стойки / яркие нити основы.
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq), фаски в 2 сегмента, рисунок фактур ярче; лён — фактура
# flax_fibers, тент и ткань — linen_weave; подножки (педали) на оси, скамья ткача, нитей основы вдвое больше,
# клинья-нагели на стыках рамы, у моторчика решётка вентилятора и маховик с ремнём, шпули с жёлтой и синей пряжей
# на колышках, колышки и растяжки тента; тент — три сшитых полотнища с разным сдвигом фактуры (без сетки пятен);
# бюджет 4–9 тыс.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/loom_1/build_loom_1.py                                    (→ loom_1.blend)
#   $T/brun.sh -f art/source/loom_1/loom_1.blend art/source/loom_1/export_loom_1.py  (→ art/export/loom_1.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/loom_1.glb cells=2x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/loom_1.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.hq()
B = K.Building('loom_1', cells=(2, 2))
K.PAL['thread_y'] = ('plastic_ivory', '#E8B42A', 0.0, 0.3, dict(under='#C8961E', fade='#F0C850'), {})
K.PAL['thread_b'] = ('plastic_ivory', '#2F6DC0', 0.0, 0.3, dict(under='#285CA0', fade='#4A88D4'), {})
K.PAL['flax'] = ('flax_fibers', '#CDB98A', 0.4, 0.35, dict(under='#B09E72', fade='#DCCCA2'), dict(along='Z'))
K.PAL['canvas'] = ('linen_weave', '#DCD3BE', 0.2, 1.4, dict(under='#C4BBA6', fade='#E8E1D0'), dict(bump=0.4, contrast=1.1))
for k, (sd, w) in enumerate(((0.0, 1.15), (0.43, 1.3), (0.77, 1.0))):
    K.PAL['canvas%d' % k] = ('linen_weave', '#DCD3BE', 0.2, w, dict(under='#C4BBA6', fade='#E8E1D0'),
                             dict(bump=0.4, contrast=1.1, seed=sd))
K.PAL['cloth'] = ('linen_weave', '#D8CDB4', 0.2, 0.7, dict(under='#B8AC94', fade='#E4DCC8'), dict(bump=0.4, contrast=1.1))
K.PAL['basket'] = ('wood_pallet_grey', '#A58A62', 0.5, 0.25, dict(under='#7E6848', fade='#B89E78'), dict(along='Z'))
m = K.mats('plank_v', 'plank', 'dark', 'old', 'thread_y', 'thread_b', 'cloth', 'flax', 'canvas0', 'canvas1',
           'canvas2', 'enamel',
           'steel', 'rubber', 'graphite', 'basket', 'endgrain')
rnd = random.Random(41)

# ---------- рама станка ----------
LX, LY0, LY1 = 0.62, -0.75, 0.55          # полуширина, перёд и зад станка
fr = []
for x in (-LX, LX):
    fr.append(K.beam((x, LY0, 0), (x, LY0, 1.0), 0.08, r=0.008))
    fr.append(K.beam((x, LY1, 0), (x, LY1, 1.7), 0.08, r=0.008))
    fr.append(K.beam((x, LY0 - 0.06, 0.95), (x, LY1 + 0.06, 0.95), 0.08, r=0.008))
    fr.append(K.beam((x, LY0 - 0.06, 0.15), (x, LY1 + 0.06, 0.15), 0.07, r=0.008))
    fr.append(K.beam((x, LY1 - 0.04, 1.0), (x, LY1 - 0.5, 1.55), 0.05, r=0.005))      # раскос к верхней перекладине
fr.append(K.beam((-LX - 0.08, LY1, 1.66), (LX + 0.08, LY1, 1.66), 0.08, r=0.008))   # верхняя перекладина
fr.append(K.beam((-LX - 0.06, LY1, 0.15), (LX + 0.06, LY1, 0.15), 0.07, r=0.008))   # нижняя задняя связь
B.add('frame', K.merge(*fr), m['plank_v'])
# клинья-нагели на шипах (торцы выступают из стоек — квадратные, 3 см)
B.add('pegs', K.merge(*[K.box((0.14, 0.03, 0.03), (x, y, z))
                        for x in (-LX, LX) for (y, z) in ((LY0, 0.95), (LY1, 0.95), (LY0, 0.15), (LY1, 0.15))]),
      m['endgrain'])
# подножки (педали) на оси у пола — главная примета ручного станка
B.add('treadle_bar', K.cyl((-LX, LY1 - 0.1, 0.1), (LX, LY1 - 0.1, 0.1), 0.025), m['dark'], smooth=True)
B.add('treadles', K.merge(*[K.beam((x, LY1 - 0.1, 0.1), (x, LY0 + 0.05, 0.05), 0.08, 0.025, r=0.005)
                            for x in (-0.24, -0.08, 0.08, 0.24)]), m['plank'])
B.add('treadle_cords', K.merge(*[K.box((0.012, 0.012, 1.0), (x, 0.1, 0.62)) for x in (-0.24, 0.24)]), m['cloth'])
# скамья ткача перед станком
WX, WY = 0.0, LY0 - 0.45
B.add('weaver_bench', K.merge(K.box((0.9, 0.28, 0.045), (WX, WY, 0.5), r=0.008),
                              *[K.beam((WX + sx * 0.36, WY + sy * 0.09, 0), (WX + sx * 0.38, WY + sy * 0.1, 0.48), 0.05,
                                       r=0.005) for sx in (-1, 1) for sy in (-1, 1)],
                              *[K.beam((WX + sx * 0.37, WY - 0.12, 0.18), (WX + sx * 0.37, WY + 0.12, 0.18), 0.035)
                                for sx in (-1, 1)]), m['plank'])
B.add('beams', K.merge(K.cyl((-LX - 0.05, LY1 - 0.02, 0.98), (LX + 0.05, LY1 - 0.02, 0.98), 0.07),           # навой
                       K.cyl((-LX - 0.03, LY0 + 0.02, 0.98), (LX + 0.03, LY0 + 0.02, 0.98), 0.05),   # грудница
                       K.cyl((-LX - 0.05, LY0 + 0.12, 0.62), (LX + 0.05, LY0 + 0.12, 0.62), 0.035)), m['dark'],
      smooth=True)
B.add('cloth_roll', K.cyl((-LX + 0.08, LY0 + 0.12, 0.62), (LX - 0.08, LY0 + 0.12, 0.62), 0.11), m['cloth'],
      smooth=True)
B.add('warp_roll', K.cyl((-LX + 0.08, LY1 - 0.02, 0.98), (LX - 0.08, LY1 - 0.02, 0.98), 0.1), m['thread_y'],
      smooth=True)
B.add('cloth_woven', K.box((2 * LX - 0.18, 0.5, 0.008), (0, LY0 + 0.3, 0.99)), m['cloth'])
# нити основы: полосы жёлтые и синие от навоя к ткани
NY, NB = [], []
n = 30
for i in range(n):
    x = -LX + 0.12 + i * (2 * LX - 0.24) / (n - 1)
    st = K.beam((x, LY1 - 0.06, 1.075), (x, LY0 + 0.56, 0.995), 0.016, 0.006)
    (NY if (i // 3) % 2 == 0 else NB).append(st)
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
B.add('heddle_cords', K.merge(*[K.box((0.012, 0.012, 0.36), (x, 0.12 + 0.2 * 0, 1.45)) for x in (-0.35, 0.35)]),
      m['cloth'], 'heddles')
# галева ремизок — частые вертикальные проволочки (текстурой не передать: просвет между ними)
B.add('heddle_wires', K.merge(*[K.box((0.004, 0.008, 0.31), (-LX + 0.18 + i * 0.06, y, 1.15 + (0.05 if k else -0.03)))
                                for k, y in enumerate((0.07, 0.17)) for i in range(int((2 * LX - 0.36) / 0.06) + 1)]),
      m['steel'], 'heddles')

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
                 0.03, 0.022, seg=64, up=(0, 0, 1))
for v in sh.verts:
    t = abs(v.co.x + 0.3) / 0.12
    c = Vector((v.co.x, BY - 0.13, 1.02))
    v.co = c + (v.co - c) * max(0.15, 1 - t ** 2)
B.add('shuttle', sh, m['dark'], 'shuttle', smooth=True)

# привод: моторчик от вентилятора на правой стойке, кривошип к батану
MX, MY, MZ = LX + 0.16, BY + 0.25, 0.6
mot = geo.bm_lathe([(0.0, 0.0), (0.07, 0.0), (0.085, 0.02), (0.085, 0.14), (0.07, 0.16), (0.0, 0.17)], seg=64, axis='X')
geo.move(mot, Vector((MX, MY, MZ)))
B.add('motor', K.merge(mot, K.box((0.1, 0.12, 0.04), (MX + 0.08, MY, MZ - 0.09), r=0.008)), m['enamel'], smooth=True)
# решётка вентилятора на задней стороне моторчика — узнаётся «моторчик от вентилятора»
gr = [K.HQ['raw_torus'](rr, 0.005, seg=64, rseg=4) for rr in (0.17,)]
for t in gr:
    IT.xf(t, Matrix.Rotation(math.radians(90), 4, 'Y'))
    geo.move(t, Vector((MX + 0.2, MY, MZ)))
gr += [K.box((0.006, 0.006, 0.17), (MX + 0.2, MY + 0.085 * math.sin(a), MZ + 0.085 * math.cos(a)),
             rot=(-math.degrees(a), 0, 0)) for a in [k * math.pi / 4 for k in range(8)]]
B.add('fan_grille', K.merge(*gr), m['steel'], smooth=True)
B.add('motor_mount', K.merge(K.beam((LX, MY, MZ - 0.11), (MX + 0.16, MY, MZ - 0.11), 0.04, r=0.005),
                             K.disc((MX - 0.02, MY, MZ), 0.06, 0.02, 'X')), m['graphite'], smooth=True)
# маховик-кривошип на валу и шатун к батану
B.add('flywheel', K.merge(K.disc((MX - 0.06, MY, MZ), 0.13, 0.03, 'X'), K.disc((MX - 0.08, MY, MZ), 0.04, 0.03, 'X')),
      m['dark'], smooth=True)
B.add('crank', K.merge(K.beam((MX - 0.1, MY + 0.09, MZ + 0.04), (LX + 0.03, BY - 0.02, 0.85), 0.025, r=0.005),
                       K.cyl((MX - 0.07, MY + 0.09, MZ + 0.04), (MX - 0.12, MY + 0.09, MZ + 0.04), 0.015)),
      m['steel'], smooth=True)
B.add('cord', K.tube([(MX + 0.16, MY, MZ), (MX + 0.3, MY + 0.2, 0.3), (MX + 0.35, MY + 0.6, 0.02),
                      (MX + 0.3, 1.2, 0.02)], 0.01), m['rubber'], smooth=True)

# ---------- тент над задней половиной ----------
PX, PY0, PY1, PZ0, PZ1 = 1.3, 0.0, 1.35, 2.25, 2.4
B.add('tent_poles', K.merge(*[K.cyl((x, y, 0), (x, y, z), 0.045)
                              for x in (-PX, PX) for y, z in ((PY0, PZ0), (PY1, PZ1))]), m['dark'], smooth=True)
# тент сшит из трёх полотнищ: у каждого свой сдвиг и масштаб фактуры (seed / width), поэтому пятна фактуры
# не складываются в ровную сетку — читается ткань с несколькими крупными пятнами; по швам — двойная строчка-рубец
nx, ny = 6, 6


def tent_z(u, t):
    return PZ0 + (PZ1 - PZ0) * t - 0.12 * math.sin(math.pi * u) * math.sin(math.pi * t) + 0.02


def tent_xy(u, t):
    return -PX - 0.1 + (2 * PX + 0.2) * u, PY0 - 0.15 + (PY1 - PY0 + 0.3) * t


bm = bmesh.new(); geo.layers(bm)
grid = []
for j in range(ny + 1):
    t = j / ny
    row = []
    for i in range(nx + 1):
        u = i / nx
        x, y = tent_xy(u, t)
        row.append(bm.verts.new((x, y, tent_z(u, t))))
    grid.append(row)
for j in range(ny):
    for i in range(nx):
        f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        f.material_index = i // 2                   # полотнище 0, 1, 2
bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.012)
B.add('tent', bm, [m['canvas0'], m['canvas1'], m['canvas2']], smooth=True)
seams = []
for u in (1 / 3, 2 / 3):
    pts = []
    for j in range(ny + 1):
        t = j / ny
        x, y = tent_xy(u, t)
        pts.append((x, y, tent_z(u, t) + 0.012))
    seams.append(K.tube(pts, 0.009))
B.add('tent_seams', K.merge(*seams), m['canvas1'], smooth=True)
B.add('guy_ropes', K.merge(*[K.beam((x, y, z), (x * 1.08, y + 0.12, 0.05), 0.012, 0.012)
                             for x in (-PX, PX) for y, z in ((PY1, PZ1),)]), m['cloth'])
B.add('tent_pegs', K.merge(*[K.box((0.03, 0.03, 0.14), (x * 1.08, PY1 + 0.12, 0.05), rot=(-15, 0, 0))
                             for x in (-PX, PX)]), m['endgrain'])

# ---------- корзина со льном (fiber_in) слева ----------
FX, FY = -1.05, -0.65
prof = [(0.0, 0.0), (0.2, 0.0)]                    # плетёные пояса — выпуклые валики по высоте
for k in range(3):
    z = 0.06 + k * 0.1
    rr = 0.2 + 0.06 * z / 0.36
    prof += [(rr, z), (rr + 0.012, z + 0.035)]
prof += [(0.275, 0.36), (0.25, 0.37), (0.24, 0.33), (0.0, 0.33)]
basket = geo.bm_lathe(prof, seg=64)
geo.move(basket, Vector((FX, FY, 0)))
B.add('basket', basket, m['basket'], smooth=True)
flax = geo.bm_ico(0.24, 2, squash=0.55)
geo.move(flax, Vector((FX, FY, 0.36)))
B.add('flax', K.merge(flax, *[K.beam((FX + rnd.uniform(-0.1, 0.1), FY + rnd.uniform(-0.1, 0.1), 0.3),
                                     (FX + rnd.uniform(-0.3, 0.3), FY + rnd.uniform(-0.3, 0.3), 0.55 + rnd.uniform(0, 0.1)),
                                     0.02, 0.006) for _ in range(6)]), m['flax'])

# ---------- скамья с рулонами (out_rolls) справа ----------
RX, RY = 1.05, -0.75
B.add('bench', K.merge(K.box((0.62, 0.42, 0.04), (RX, RY, 0.38), r=0.008),
                       *[K.beam((RX + dx, RY + dy, 0), (RX + dx, RY + dy, 0.36), 0.05, r=0.005) for dx in (-0.26, 0.26)
                         for dy in (-0.16, 0.16)]), m['plank'])
# шпули с пряжей на колышках у задней правой стойки — жёлтая и синяя
sp = []
spm = []
for k, (z, col) in enumerate(((1.25, 0), (1.47, 1))):
    bm = geo.bm_lathe([(0.0, -0.09), (0.035, -0.09), (0.068, -0.06), (0.068, 0.06), (0.035, 0.09), (0.0, 0.09)],
                      seg=64, axis='X', mats=[2, col, col, col, 2])
    geo.move(bm, Vector((LX + 0.14, LY1, z)))
    sp.append(bm)
    sp.append(K.box((0.1, 0.02, 0.02), (LX + 0.07, LY1, z)))
B.add('spools', K.merge(*sp), [m['thread_y'], m['thread_b'], m['dark']], smooth=True)
B.node('out_rolls', (RX, RY, 0.4))
for s in range(3):
    nd = 'out_rolls_%d' % (s + 1)
    z = 0.4 + 0.09 + s * 0.16
    B.node(nd, (RX, RY, z - 0.09), parent='out_rolls')
    rolls = []
    for k in range(2 if s < 2 else 1):
        y = RY - 0.09 + k * 0.18 if s < 2 else RY
        rolls.append(K.cyl((RX - 0.28, y, z), (RX + 0.28, y, z), 0.08))
    B.add(nd, K.merge(*rolls), m['cloth'], nd, smooth=True)

# ---------- пустышки ----------
B.empty('use', (FX + 0.1, FY - 0.6, 0), K.FACE_N)
B.empty('fiber_in', (FX, FY, 0.55))
B.empty('bubble', (0.0, 0.5, 2.9))
B.empty('ready', (0.0, LY0 - 0.3, 1.9))

B.save(os.path.join(HERE, 'loom_1.blend'))

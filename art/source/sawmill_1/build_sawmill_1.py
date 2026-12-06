# Лесопилка ур. 1 — sawmill_1 (Каталог 2.3; ТЗ убежища, таблица построек): деревенская циркулярка на сварном
# столе под навесом из светлых досок, мотор от стиральной машины на ремне; штабель брёвен слева (log_in),
# доски справа (out_stack, 3 ступени); диск в сигнально-жёлтом кожухе. Высота 2,8 м.
# Площадка по ТЗ 5 × 3 м → 3 × 2 клетки по 1,5 м = 4,5 × 3 м. Фасад — юг (−Y), к игровой камере.
# Тона: светлые доски навеса, белая эмаль мотора / тёмный стальной стол / жёлтый кожух диска. Износ «рабочее».
# Рецепт виден: камни под ножками стола (20 брёвен, 10 камня).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/sawmill_1/build_sawmill_1.py          (→ sawmill_1.blend)
#   Blender -b art/source/sawmill_1/sawmill_1.blend --python art/source/sawmill_1/export_sawmill_1.py
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots.py -- art/export/sawmill_1.glb cells=3x2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/sawmill_1.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
B = K.Building('sawmill_1', cells=(3, 2))
m = K.mats('plank', 'plank_v', 'old', 'old_h', 'dark', 'steel', 'steel_l', 'enamel', 'yellow', 'rubber', 'stone',
           'bark', 'endgrain', 'graphite')
rnd = random.Random(5)

# ---------- навес: 4 столба из старого бруса, кровля из светлых досок со скатом назад ----------
YF, YB = -0.62, 1.30            # передние и задние столбы
ZF, ZB = 2.78, 2.28             # верх столбов
XP = 2.02
posts = []
for x in (-XP, XP):
    posts.append(K.beam((x, YF, 0), (x, YF, ZF), 0.13, r=0.012))
    posts.append(K.beam((x, YB, 0), (x, YB, ZB), 0.13, r=0.012))
B.add('posts', K.merge(*posts), m['old'])
# прогоны поперёк (по X) и стропила вдоль ската
B.add('purlins', K.merge(K.beam((-XP - 0.12, YF, ZF - 0.06), (XP + 0.12, YF, ZF - 0.06), 0.12, 0.12),
                         K.beam((-XP - 0.12, YB, ZB - 0.06), (XP + 0.12, YB, ZB - 0.06), 0.12, 0.12)), m['old_h'])
# раскосы у столбов
B.add('braces', K.merge(*[K.beam((x, YF, ZF - 0.62), (x + s * 0.5, YF, ZF - 0.1), 0.07, 0.07)
                          for x, s in ((-XP, 1), (XP, -1))]), m['old'])
# доски кровли: вдоль ската, от выноса спереди до выноса сзади
slope = (ZB - ZF) / (YB - YF)
y0, y1 = YF - 0.32, YB + 0.22
z0, z1 = ZF + (y0 - YF) * slope, ZF + (y1 - YF) * slope
boards = []
n = 10
W = 2 * XP + 0.5
for i in range(n):
    w = W / n
    x = -W / 2 + w / 2 + i * w
    dy = rnd.uniform(-0.05, 0.05)
    boards.append(K.beam((x, y0 + dy, z0 + 0.02 + dy * slope), (x, y1 + dy, z1 + 0.02 + dy * slope), w - 0.012,
                         0.035, up=(0, 0, 1)))
B.add('roof', K.merge(*boards), K.mat('plank_y'))

# ---------- сварной стол ----------
TX, TY, TZ = 1.0, 0.42, 0.88           # полуразмеры и высота столешницы
TCY = -0.18
legs = []
for x in (-TX + 0.06, TX - 0.06):
    for y in (TCY - TY + 0.06, TCY + TY - 0.06):
        legs.append(K.beam((x, y, 0.12), (x, y, TZ - 0.03), 0.06))
legs.append(K.beam((-TX + 0.06, TCY - TY + 0.06, 0.32), (TX - 0.06, TCY - TY + 0.06, 0.32), 0.05))
legs.append(K.beam((-TX + 0.06, TCY + TY - 0.06, 0.32), (TX - 0.06, TCY + TY - 0.06, 0.32), 0.05))
legs.append(K.beam((-TX + 0.06, TCY - TY + 0.06, 0.32), (-TX + 0.06, TCY + TY - 0.06, 0.32), 0.05))
legs.append(K.beam((TX - 0.06, TCY - TY + 0.06, 0.32), (TX - 0.06, TCY + TY - 0.06, 0.32), 0.05))
B.add('table_legs', K.merge(*legs), m['steel'])
B.add('table_top', K.box((2 * TX, 2 * TY, 0.05), (0, TCY, TZ - 0.025), r=0.008), m['steel'])
# направляющая (упор) вдоль стола за диском
B.add('fence', K.beam((-TX, TCY + 0.2, TZ + 0.04), (TX, TCY + 0.2, TZ + 0.04), 0.05, 0.08), m['steel_l'])
# камни под ножками — рецепт виден
st = []
for x in (-TX + 0.06, TX - 0.06):
    for y in (TCY - TY + 0.06, TCY + TY - 0.06):
        st.append(K.box((0.24 + rnd.uniform(0, 0.05), 0.22, 0.12), (x, y, 0.06), r=0.03,
                        rot=(0, 0, rnd.uniform(-20, 20))))
B.add('stones', K.merge(*st), m['stone'])

# ---------- диск в жёлтом кожухе ----------
DX, DY, DZ, DR = 0.18, TCY - 0.04, TZ - 0.04, 0.32
B.node('saw_disc', (DX, DY, DZ))
teeth = []
for k in range(24):
    a = 2 * math.pi * k / 24
    teeth.append(K.box((0.05, 0.014, 0.03), (DX + (DR + 0.01) * math.cos(a), DY, DZ + (DR + 0.01) * math.sin(a)),
                       rot=(0, -math.degrees(a) - 25, 0)))
B.add('disc', K.merge(K.disc((DX, DY, DZ), DR, 0.008, 'Y', 24), K.disc((DX, DY, DZ), 0.06, 0.03, 'Y', 12), *teeth),
      m['steel_l'], 'saw_disc')


def hood(c, r_in, r_out, a0, a1, t, seg=12):
    """кожух: плоская дуга-подкова (закрытая), ось Y"""
    bm = bmesh.new()
    geo.layers(bm)
    ring = []
    for k in range(seg + 1):
        a = math.radians(a0 + (a1 - a0) * k / seg)
        ring.append((r_out * math.cos(a), r_out * math.sin(a)))
    for k in range(seg, -1, -1):
        a = math.radians(a0 + (a1 - a0) * k / seg)
        ring.append((r_in * math.cos(a), r_in * math.sin(a)))
    f = [bm.verts.new((c[0] + x, c[1] - t / 2, c[2] + z)) for x, z in ring]
    b = [bm.verts.new((c[0] + x, c[1] + t / 2, c[2] + z)) for x, z in ring]
    N = len(ring)
    bm.faces.new(list(reversed(f)))
    bm.faces.new(b)
    for i in range(N):
        j = (i + 1) % N
        bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


B.add('guard', K.merge(hood((DX, DY, DZ), 0.0, DR + 0.07, -5, 128, 0.15, 14),
                       K.beam((DX + 0.1, DY, DZ + DR + 0.02), (DX + 0.1, TCY + 0.2, TZ + 0.4), 0.05, 0.05)),
      m['yellow'])

# ---------- мотор от стиральной машины и ремень ----------
MX, MY, MZ = 0.42, TCY - 0.06, 0.48
B.add('motor', K.merge(K.cyl((MX, MY + 0.18, MZ), (MX, MY - 0.18, MZ), 0.15, 14),
                       K.box((0.36, 0.34, 0.04), (MX, MY, MZ - 0.17))), m['enamel'])
B.add('motor_caps', K.merge(K.cyl((MX, MY + 0.21, MZ), (MX, MY + 0.17, MZ), 0.11, 12),
                            K.cyl((MX, MY - 0.17, MZ), (MX, MY - 0.21, MZ), 0.11, 12),
                            K.beam((MX - 0.2, MY, MZ - 0.19), (MX - 0.2, MY, 0.32), 0.04),
                            K.beam((MX + 0.2, MY, MZ - 0.19), (MX + 0.2, MY, 0.32), 0.04)), m['graphite'])
PY = TCY - TY - 0.06               # шкивы и ремень — перед столом
B.add('pulleys', K.merge(K.cyl((MX, MY - 0.2, MZ), (MX, PY - 0.03, MZ), 0.02, 8),
                         K.disc((MX, PY, MZ), 0.06, 0.05, 'Y', 14),
                         K.cyl((DX, DY, DZ), (DX, PY - 0.03, DZ), 0.02, 8),
                         K.disc((DX, PY, DZ), 0.1, 0.05, 'Y', 16)), m['steel'])
B.node('belt', (DX, PY, DZ))
pts = []
c0, r0, c1, r1 = Vector((MX, MZ)), 0.065, Vector((DX, DZ)), 0.105
d = (c1 - c0).normalized()
nrm = Vector((-d.y, d.x))
for k in range(9):
    a = math.atan2(nrm.y, nrm.x) + math.pi * k / 8
    pts.append(c1 + Vector((math.cos(a), math.sin(a))) * r1)
for k in range(9):
    a = math.atan2(-nrm.y, -nrm.x) + math.pi * k / 8
    pts.append(c0 + Vector((math.cos(a), math.sin(a))) * r0)
pts.append(pts[0])
B.add('belt', IT.bm_sweep([(p.x, PY, p.y) for p in pts], 0.01, 0.025, seg=4, cap0=False, cap1=False,
                          up=(0, 1, 0)), m['rubber'], 'belt')
# кабель мотора к столбу
B.add('cable', K.tube([(MX + 0.1, MY + 0.1, MZ + 0.1), (MX + 0.7, MY + 0.3, 0.2), (1.4, 0.4, 0.05),
                       (XP - 0.08, YF + 0.04, 0.4), (XP - 0.08, YF + 0.04, 1.6)], 0.012, 5), m['rubber'])

# ---------- бревно на подаче ----------
B.node('log_feed', (-0.55, DY, TZ + 0.13))
B.add('log_feed', IT.merge(K.log((-0.95, DY, TZ + 0.13), (-0.12, DY, TZ + 0.13), 0.13, seed=11)),
      [m['bark'], m['endgrain']], 'log_feed')

# ---------- штабель брёвен слева (log_in) и опилки ----------
LX = -1.55
B.add('log_pile', K.merge(*[K.log((LX + dx, -0.75, 0.13 + z), (LX + dx, 0.55, 0.13 + z), 0.13, seed=20 + i)
                           for i, (dx, z) in enumerate(((-0.27, 0), (0.0, 0), (0.27, 0), (-0.135, 0.225),
                                                        (0.135, 0.225), (0.0, 0.45)))]),
      [m['bark'], m['endgrain']])
B.add('sawdust', K.merge(K.box((0.9, 0.7, 0.05), (DX - 0.1, TCY + 0.05, 0.0), r=0.02),
                         K.box((0.5, 0.4, 0.07), (DX, TCY + 0.0, 0.03), r=0.03)), m['endgrain'])

# ---------- доски справа: подкладки и 3 ступени штабеля ----------
SX = 1.45
B.add('bearers', K.merge(K.beam((SX - 0.4, -0.6, 0.04), (SX + 0.4, -0.6, 0.04), 0.08),
                         K.beam((SX - 0.4, 0.4, 0.04), (SX + 0.4, 0.4, 0.04), 0.08)), m['dark'])
B.node('out_stack', (SX, -0.1, 0.08))
for s in range(3):
    nd = 'out_stack_%d' % (s + 1)
    B.node(nd, (SX, -0.1, 0.08 + s * 0.09), parent='out_stack')
    bm = K.board_stack(2, 4, 1.25, 0.17, 0.045, (SX, -0.1, 0.08 + s * 0.09), along='Y', seed=s)
    B.add(nd, bm, m['plank_v'], nd)

# ---------- пустышки ----------
B.empty('use', (-0.75, -1.15, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.2, 3.45))
B.empty('ready', (0.1, -0.95, 2.15))
B.empty('log_in', (LX, -0.1, 0.72))
B.empty('fx_sawdust', (DX - 0.25, DY - 0.05, TZ + 0.05))

B.save(os.path.join(HERE, 'sawmill_1.blend'))

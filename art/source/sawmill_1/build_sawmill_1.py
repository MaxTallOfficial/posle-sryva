# Лесопилка ур. 1 — sawmill_1 (Каталог 2.3; ТЗ убежища, таблица построек): деревенская циркулярка на сварном
# столе под навесом из светлых досок, мотор от стиральной машины на ремне; штабель брёвен слева (log_in),
# доски справа (out_stack, 3 ступени); диск в сигнально-жёлтом кожухе. Высота 2,8 м.
# Площадка по ТЗ 5 × 3 м → 3 × 2 клетки по 1,5 м = 4,5 × 3 м. Фасад — юг (−Y), к игровой камере.
# Тона: светлые доски навеса, белая эмаль мотора / тёмный стальной стол / жёлтый кожух диска. Износ «рабочее».
# Рецепт виден: камни под ножками стола (20 брёвен, 10 камня).
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq), фаски в 2 сегмента, рисунок фактур ярче; 36 зубьев диска,
# кожух гладкий, рёбра охлаждения мотора, ремень огибает шкивы плавно, выключатель на столбе, стропила и прижимные
# рейки, заплата из профлиста на кровле, камни под стойками, запасной диск на стойке, колья у штабеля.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/sawmill_1/build_sawmill_1.py                                       (→ sawmill_1.blend)
#   $T/brun.sh -f art/source/sawmill_1/sawmill_1.blend art/source/sawmill_1/export_sawmill_1.py
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/sawmill_1.glb cells=3x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/sawmill_1.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.hq()
B = K.Building('sawmill_1', cells=(3, 2))
m = K.mats('plank', 'plank_v', 'old', 'old_h', 'dark', 'steel', 'steel_l', 'enamel', 'yellow', 'rubber', 'stone',
           'bark', 'endgrain', 'graphite', 'corr')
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
B.add('footings', K.merge(*[K.box((0.28, 0.28, 0.1), (x, y, 0.05), r=0.03, rot=(0, 0, 12 * i))
                            for i, (x, y) in enumerate(((-XP, YF), (XP, YF), (-XP, YB), (XP, YB)))]), m['stone'])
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
# стропила под досками и прижимные рейки сверху
raf = [K.beam((x, y0 + 0.08, z0 + 0.08 * slope - 0.045), (x, y1 - 0.08, z1 - 0.08 * slope - 0.045), 0.06, 0.08,
              r=0.006) for x in (-XP, -XP / 3, XP / 3, XP)]
raf += [K.beam((-W / 2, y, ZF + (y - YF) * slope + 0.065), (W / 2, y, ZF + (y - YF) * slope + 0.065), 0.06, 0.025,
               r=0.005) for y in (y0 + 0.14, y1 - 0.14)]
B.add('rafters', K.merge(*raf), m['old_h'])
# заплата из профлиста на кровле справа (рёбра — геометрия)
Mp = (Matrix.Translation((1.15, YF + 0.15, ZF + 0.15 * slope + 0.07)) @ Matrix.Rotation(math.atan(slope), 4, 'X') @
      Matrix.Rotation(math.radians(-5), 4, 'Z'))
B.add('roof_patch', K.corrugated(1.0, 1.0, Mp, period=0.13, height=0.03), m['corr'])
# запасной диск на гвозде у задней левой стойки
B.add('spare_disc', K.merge(K.disc((-XP + 0.02, YB - 0.1, 1.6), 0.26, 0.008, 'Y'),
                            K.disc((-XP + 0.02, YB - 0.1, 1.6), 0.05, 0.02, 'Y')), m['steel_l'], smooth=True)

# ---------- сварной стол ----------
TX, TY, TZ = 1.0, 0.42, 0.88           # полуразмеры и высота столешницы
TCY = -0.18
legs = []
for x in (-TX + 0.06, TX - 0.06):
    for y in (TCY - TY + 0.06, TCY + TY - 0.06):
        legs.append(K.beam((x, y, 0.12), (x, y, TZ - 0.03), 0.06, r=0.005))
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
for k in range(36):
    a = 2 * math.pi * k / 36
    teeth.append(K.box((0.045, 0.014, 0.028), (DX + (DR + 0.01) * math.cos(a), DY, DZ + (DR + 0.01) * math.sin(a)),
                       rot=(0, -math.degrees(a) - 25, 0)))
B.add('disc', K.merge(K.disc((DX, DY, DZ), DR, 0.008, 'Y'), K.disc((DX, DY, DZ), 0.06, 0.03, 'Y'), *teeth),
      m['steel_l'], 'saw_disc', smooth=True)
B.add('disc_nut', K.merge(*[K.box((0.03, 0.04, 0.03), (DX + 0.035 * math.cos(a), DY - 0.02, DZ + 0.035 * math.sin(a)))
                            for a in (0.5, 2.6, 4.7)]), m['steel'], 'saw_disc')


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


B.add('guard', K.merge(hood((DX, DY, DZ), 0.0, DR + 0.07, -5, 128, 0.15, 48),
                       K.beam((DX + 0.1, DY, DZ + DR + 0.02), (DX + 0.1, TCY + 0.2, TZ + 0.4), 0.05, 0.05)),
      m['yellow'])

# ---------- мотор от стиральной машины и ремень ----------
MX, MY, MZ = 0.42, TCY - 0.06, 0.48
B.add('motor', K.merge(K.cyl((MX, MY + 0.18, MZ), (MX, MY - 0.18, MZ), 0.15),
                       K.box((0.36, 0.34, 0.04), (MX, MY, MZ - 0.17), r=0.008),
                       K.box((0.1, 0.08, 0.08), (MX + 0.1, MY + 0.05, MZ + 0.16), r=0.012)), m['enamel'], smooth=True)
# рёбра охлаждения на корпусе мотора
B.add('motor_fins', K.merge(*[K.disc((MX, MY + y, MZ), 0.158, 0.012, 'Y') for y in (-0.12, -0.04, 0.04, 0.12)]),
      m['graphite'], smooth=True)
B.add('motor_caps', K.merge(K.cyl((MX, MY + 0.21, MZ), (MX, MY + 0.17, MZ), 0.11),
                            K.cyl((MX, MY - 0.17, MZ), (MX, MY - 0.21, MZ), 0.11),
                            K.beam((MX - 0.2, MY, MZ - 0.19), (MX - 0.2, MY, 0.32), 0.04),
                            K.beam((MX + 0.2, MY, MZ - 0.19), (MX + 0.2, MY, 0.32), 0.04)), m['graphite'], smooth=True)
PY = TCY - TY - 0.06               # шкивы и ремень — перед столом
B.add('pulleys', K.merge(K.cyl((MX, MY - 0.2, MZ), (MX, PY - 0.03, MZ), 0.02),
                         K.disc((MX, PY, MZ), 0.06, 0.05, 'Y'),
                         K.cyl((DX, DY, DZ), (DX, PY - 0.03, DZ), 0.02),
                         K.disc((DX, PY, DZ), 0.1, 0.05, 'Y')), m['steel'], smooth=True)
B.node('belt', (DX, PY, DZ))
pts = []
c0, r0, c1, r1 = Vector((MX, MZ)), 0.065, Vector((DX, DZ)), 0.105
d = (c1 - c0).normalized()
nrm = Vector((-d.y, d.x))
for k in range(33):
    a = math.atan2(nrm.y, nrm.x) + math.pi * k / 32
    pts.append(c1 + Vector((math.cos(a), math.sin(a))) * r1)
for k in range(33):
    a = math.atan2(-nrm.y, -nrm.x) + math.pi * k / 32
    pts.append(c0 + Vector((math.cos(a), math.sin(a))) * r0)
pts.append(pts[0])
B.add('belt', IT.bm_sweep([(p.x, PY, p.y) for p in pts], 0.01, 0.025, seg=4, cap0=False, cap1=False,
                          up=(0, 1, 0)), m['rubber'], 'belt')
# кабель мотора к столбу
B.add('cable', K.tube([(MX + 0.1, MY + 0.1, MZ + 0.1), (MX + 0.7, MY + 0.3, 0.2), (1.4, 0.4, 0.05),
                       (XP - 0.08, YF + 0.04, 0.4), (XP - 0.08, YF + 0.04, 1.6)], 0.012), m['rubber'], smooth=True)
# выключатель на столбе, куда приходит кабель
B.add('switch', K.merge(K.box((0.12, 0.08, 0.16), (XP - 0.08, YF - 0.06, 1.65), r=0.012)), m['graphite'])
B.add('switch_btn', K.merge(K.disc((XP - 0.08, YF - 0.105, 1.68), 0.025, 0.02, 'Y')), m['yellow'], smooth=True)

# ---------- бревно на подаче ----------
B.node('log_feed', (-0.55, DY, TZ + 0.13))
B.add('log_feed', IT.merge(K.log((-0.95, DY, TZ + 0.13), (-0.12, DY, TZ + 0.13), 0.13, seed=11)),
      [m['bark'], m['endgrain']], 'log_feed', smooth=True)

# ---------- штабель брёвен слева (log_in) и опилки ----------
LX = -1.55
B.add('log_pile', K.merge(*[K.log((LX + dx, -0.75, 0.13 + z), (LX + dx, 0.55, 0.13 + z), 0.13, seed=20 + i)
                           for i, (dx, z) in enumerate(((-0.27, 0), (0.0, 0), (0.27, 0), (-0.135, 0.225),
                                                        (0.135, 0.225), (0.0, 0.45)))]),
      [m['bark'], m['endgrain']], smooth=True)
# колья-упоры штабеля
B.add('pile_stakes', K.merge(*[K.beam((LX + sx * 0.45, y, 0), (LX + sx * 0.47, y, 0.6), 0.05, r=0.005)
                               for sx in (-1, 1) for y in (-0.6, 0.4)]), m['dark'])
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

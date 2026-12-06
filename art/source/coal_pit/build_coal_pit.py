# Угольная яма — coal_pit (Каталог 2.3): углежогная яма. Круглый борт из камня, над ним тёмный курган из земли
# с заплатами дёрна; в кургане три отдушины-патрубка (в них тлеет жар) и короткая труба с откидной заслонкой
# в центре; на краю — дощатые щиты; слева спереди поленница между кольями (сюда герой «загружает»), справа
# спереди — белые полипропиленовые мешки угля (out_sacks, 3 ступени); лопата воткнута в курган.
# Площадка по Каталогу 3 × 3 м → 2 × 2 клетки (3 × 3 м). Фасад — юг (−Y). Высота 1,2 м (курган; труба 1,3 м).
# Круг качества 2026-12-06: K.hq (круглое 64: курган, отдушины, труба, заслонка, брёвна поленницы, лопата),
# фаски 2 сегмента (камни борта — 1, их много), мешки — фактура linen, ведро с водой и ковшом у борта.
# Тона: белые мешки и светлая поленница / тёмный курган, сажа / белые струйки дыма (эффект игры из smoke_1…3).
# Подвижное («идёт работа»): chimney_flap — заслонка трубы подпрыгивает (шарнир по X), vent_glow — жар в
# отдушинах (материал CoalGlow, пульсирует, ночью ярче); дым — эффект в smoke_1…3.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/coal_pit/build_coal_pit.py                         (→ coal_pit.blend)
#   $T/brun.sh -f art/source/coal_pit/coal_pit.blend art/source/coal_pit/export_coal_pit.py   (→ art/export/coal_pit.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/coal_pit.glb cells=2x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/coal_pit.glb kind=building
import bpy, bmesh, math, os, sys, random
import mathutils
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, items_s2 as IT, geo

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
KP.install_hq()             # ткань, жесть, картон, эмаль, стекло — с читаемым рисунком (kit_p1.PAL_P1_HQ)
B = K.Building('coal_pit', cells=(2, 2))
m = K.mats('stone', 'earth', 'turf', 'soot', 'tin', 'plank_v', 'old', 'old_h', 'dark', 'bark', 'endgrain', 'sack',
           'coal', 'steel', 'rust')
m['glow'] = K.mat('soot', name='CoalGlow', emit=('#FF7A1E', 3.0))
rnd = random.Random(51)
B.node('Details')

C = Vector((0.05, 0.22, 0.0))
R = 1.0                     # радиус борта по осям камней
H = 1.12                    # верх кургана

# ---------- каменный борт: два ряда ----------
stones = []
for row, (z, h, n) in enumerate(((0.0, 0.24, 14), (0.22, 0.2, 13))):
    a0 = rnd.uniform(0, 20)
    for i in range(n):
        a = a0 + i * 360.0 / n + rnd.uniform(-4, 4)
        r_ = R + rnd.uniform(-0.03, 0.03) - row * 0.04
        w = 2 * math.pi * R / n * rnd.uniform(0.85, 0.98)
        p = (C.x + r_ * math.cos(math.radians(a)), C.y + r_ * math.sin(math.radians(a)), z + h / 2)
        from mathutils import Euler
        st_ = K.cbox((w, 0.26 + rnd.uniform(-0.04, 0.03), h * rnd.uniform(0.9, 1.05)), 0.05, 1)   # камней много: фаска в 1
        stones.append(IT.xf(st_, Matrix.Translation(p) @ Euler([math.radians(v) for v in
                                                                 (rnd.uniform(-5, 5), rnd.uniform(-5, 5), a + 90)]).to_matrix().to_4x4()))
B.add('rim_stones', K.merge(*stones), m['stone'])

# ---------- курган: земляной купол с неровностями ----------
prof = [(0.0, H), (0.3, H - 0.03), (0.58, H - 0.16), (0.8, H - 0.42), (0.93, 0.42), (0.98, 0.28), (0.98, 0.1)]
mound = geo.bm_lathe(prof, seg=24, cap0=False, cap1=False)
off = Vector((3.1, 1.7, 0.4))
for v in mound.verts:
    q = v.co.copy()
    rr = math.hypot(q.x, q.y)
    if rr > 0.05:
        d = 0.06 * mathutils.noise.noise(q * 2.2 + off)
        v.co.x += q.x / rr * d
        v.co.y += q.y / rr * d
    v.co.z += 0.04 * mathutils.noise.noise(q * 3.0 + off * 2) * min(1.0, rr * 2)
geo.move(mound, C)
B.add('mound', mound, m['earth'], smooth=True)


def on_mound(a_deg, rr):
    """точка на поверхности кургана (по профилю) и нормаль"""
    a = math.radians(a_deg)
    # линейная интерполяция профиля по радиусу
    pts = list(reversed(prof))
    pts = sorted(prof, key=lambda p: p[0])
    z = pts[-1][1]
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        if r0 <= rr <= r1 and r1 > r0:
            z = z0 + (z1 - z0) * (rr - r0) / (r1 - r0)
            break
    eps = 0.03
    z2 = z
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        if r0 <= rr + eps <= r1 and r1 > r0:
            z2 = z0 + (z1 - z0) * (rr + eps - r0) / (r1 - r0)
            break
    slope = (z2 - z) / eps
    n = Vector((-slope * math.cos(a), -slope * math.sin(a), 1.0)).normalized()
    return Vector((C.x + rr * math.cos(a), C.y + rr * math.sin(a), z)), n


def aligned_box(size, p, n, yaw=0.0):
    bm = IT.bm_cbox(size, 0.02)
    q = n.to_track_quat('Z', 'Y')
    M = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
    return IT.xf(bm, M)


def aligned_cyl(p, n, r, h0, h1, seg=10):
    return K.cyl(tuple(p + n * h0), tuple(p + n * h1), r, seg)


# заплаты дёрна
turf = []
for a, rr in ((200, 0.5), (250, 0.75), (300, 0.35), (20, 0.7), (110, 0.55), (160, 0.82), (340, 0.8)):
    p, n = on_mound(a, rr)
    turf.append(aligned_box((0.34 + rnd.uniform(0, 0.1), 0.26, 0.07), p + n * 0.01, n, yaw=rnd.uniform(0, 90)))
B.add('turf', K.merge(*turf), m['turf'])

# ---------- три отдушины (патрубки) и жар в них ----------
VENTS = [(235, 0.72), (320, 0.66), (120, 0.7)]
vp, vg = [], []
vent_tops = []
for a, rr in VENTS:
    p, n = on_mound(a, rr)
    vp.append(aligned_cyl(p, n, 0.075, -0.05, 0.13, 10))
    vg.append(aligned_cyl(p, n, 0.058, 0.12, 0.135, 10))
    vent_tops.append(p + n * 0.2)
B.add('vents', K.merge(*vp), m['rust'])
VG = vent_tops[0]
B.node('vent_glow', tuple(C + Vector((0, 0, 0.8))))
B.add('vent_glow', K.merge(*vg), m['glow'], 'vent_glow')

# ---------- труба с откидной заслонкой (chimney_flap) ----------
CH = C + Vector((-0.08, 0.05, 0.0))
B.add('chimney', K.merge(K.cyl((CH.x, CH.y, H - 0.15), (CH.x, CH.y, 1.28), 0.1, 12),
                         K.cyl((CH.x, CH.y, H - 0.04), (CH.x, CH.y, H + 0.0), 0.16, 12)), m['tin'])
B.node('chimney_flap', (CH.x, CH.y + 0.1, 1.29))
B.add('chimney_flap', K.merge(K.disc((CH.x, CH.y, 1.3), 0.125, 0.02, 'Z', 12),
                              K.box((0.03, 0.03, 0.06), (CH.x, CH.y - 0.11, 1.33))), m['steel'], 'chimney_flap')

# ---------- дощатые щиты на краю ----------
def shield(c, yaw, tilt, nb=4, L=0.95):
    parts = [K.box((L, 0.15, 0.03), (0, -0.24 + k * 0.16, 0.0)) for k in range(nb)]
    parts += [K.box((0.07, nb * 0.16, 0.035), (dx, -0.24 + (nb - 1) * 0.08, 0.03)) for dx in (-L / 2 + 0.12, L / 2 - 0.12)]
    bm = K.merge(*parts)
    M = Matrix.Translation(c) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X')
    return IT.xf(bm, M)


B.add('shields', K.merge(shield(C + Vector((-0.55, 0.62, 0.62)), 35, -28),
                         shield(C + Vector((0.72, 0.42, 0.58)), -55, -26, nb=3, L=0.85)), m['plank_v'])

# ---------- лопата, воткнутая в курган ----------
sp, sn = on_mound(15, 0.62)
B.add('shovel_handle', K.cyl(tuple(sp - Vector((0.0, 0.0, 0.05))), tuple(sp + Vector((0.18, -0.12, 0.95))), 0.022, 6),
      m['old'])
B.add('shovel_blade', K.box((0.22, 0.03, 0.26), tuple(sp + Vector((-0.01, 0.0, 0.0))), rot=(0, -10, -34)), m['steel'],
      'Details')

# ---------- поленница слева спереди (между кольями) ----------
WX, WY = -0.92, -1.0
logs = []
for row in range(4):
    nlog = 5 - (1 if row == 3 else 0)
    for k in range(nlog):
        x = WX - 0.36 + k * 0.18 + (0.09 if row % 2 else 0) + rnd.uniform(-0.01, 0.01)
        z = 0.085 + row * 0.15
        logs.append(K.log((x, WY - 0.24, z), (x, WY + 0.24, z), 0.08 + rnd.uniform(-0.01, 0.01), seed=row * 10 + k, seg=6,
                          wobble=0.05))
B.add('woodpile', K.merge(*logs), [m['bark'], m['endgrain']])
B.add('woodpile_stakes', K.merge(K.beam((WX - 0.5, WY, 0), (WX - 0.5, WY, 0.75), 0.06),
                                 K.beam((WX + 0.48, WY, 0), (WX + 0.48, WY, 0.75), 0.06)), m['dark'])

# ---------- мешки угля справа спереди (out_sacks, 3 ступени) ----------
SX, SY = 0.88, -1.0
B.add('sack_board', K.merge(*[K.box((0.9, 0.12, 0.025), (SX, SY - 0.2 + k * 0.14, 0.0125)) for k in range(4)]), m['old_h'])
B.node('out_sacks', (SX, SY, 0.025))
POS = [[(-0.22, 0.0, 0.025, 8)], [(0.2, 0.02, 0.025, -12)], [(-0.02, 0.05, 0.42, 82)]]
for s in range(3):
    nd = 'out_sacks_%d' % (s + 1)
    B.node(nd, (SX, SY, 0.025), parent='out_sacks')
    sk, cl = [], []
    for dx, dy, z, yaw in POS[s]:
        if s < 2:
            sk.append(KP.sack((SX + dx, SY + dy, z), 0.38, 0.3, 0.46, yaw=yaw, tie=False, seed=s))
            b_ = geo.bm_ico(0.14, 2, squash=0.5)
            geo.move(b_, Vector((SX + dx, SY + dy, z + 0.45)))
            cl.append(b_)
        else:   # лежачий мешок сверху
            b_ = KP.sack((0, 0, 0), 0.36, 0.28, 0.5, yaw=0, tie=True, seed=7)
            b_.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
            b_.transform(Matrix.Rotation(math.radians(yaw - 90), 4, 'Z'))
            geo.move(b_, Vector((SX + dx - 0.15, SY + dy, z + 0.15)))
            sk.append(b_)
    B.add(nd, K.merge(*sk), m['sack'], nd, smooth=True)
    if cl:
        B.add(nd + '_coal', K.merge(*cl), m['coal'], nd)

# ---------- ведро с водой и ковшом у борта — заливать прогар ----------
bk = geo.bm_lathe([(0.0, 0.0), (0.12, 0.0), (0.15, 0.27), (0.16, 0.28), (0.14, 0.28), (0.0, 0.23)], seg=64,
                  mats=[0, 0, 0, 0, 1])
geo.move(bk, Vector((C.x - 1.25, C.y + 0.45, 0)))
B.add('water_bucket', bk, [m['tin'], m['soot']], smooth=True)
B.add('dipper', K.merge(K.cyl((C.x - 1.25, C.y + 0.45, 0.24), (C.x - 1.12, C.y + 0.62, 0.55), 0.012)), m['old'], 'Details',
      smooth=True)

# ---------- пустышки ----------
B.empty('use', (-0.45, -1.25, 0), K.FACE_N)
B.empty('bubble', (C.x, C.y, 2.1))
B.empty('ready', (0.92, -0.95, 1.55))
for i, vt in enumerate(vent_tops):
    B.empty('smoke_%d' % (i + 1), tuple(vt))
B.empty('smoke_chimney', (CH.x, CH.y, 1.4))
B.empty('log_in', (WX, WY, 0.7))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'coal_pit.blend'))

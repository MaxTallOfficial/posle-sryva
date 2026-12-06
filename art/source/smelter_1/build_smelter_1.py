# Плавильня ур. 1 — smelter_1 (Каталог 2.2, ТЗ 4.2 / 7.3): печь из железной бочки, обложенная камнем по пояс;
# высокая жестяная труба с колпаком; над бочкой тренога из жердей, на цепи — тигель; поддув — шланг старого
# пылесоса-«бочонка»; изложница на камне; полка для слитков (3 ступени).
# Площадка по ТЗ 3 × 3 м → 2 × 2 клетки по 1,5 м. Высота 3,5 м (колпак трубы). Фасад — юг (−Y): устье печи.
# Тона: светлые камни и жесть трубы / закопчённая бочка, тёмная тренога / рыжий отсвет в устье (свечение).
# Отличие от кузницы: нет мехов и наковальни; приметы — высокая труба и тренога с тигелем.
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq: бочка, обручи, труба, колпак, тигель, пылесос, шланг, жерди),
# фаски в 2 сегмента, рисунок фактур ярче; звенья цепи кольцами, длинные клещи у камня, куча лома на входе, ведро
# с углём.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/smelter_1/build_smelter_1.py                                       (→ smelter_1.blend)
#   $T/brun.sh -f art/source/smelter_1/smelter_1.blend art/source/smelter_1/export_smelter_1.py
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/smelter_1.glb cells=2x2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/smelter_1.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.hq()
B = K.Building('smelter_1', cells=(2, 2))
m = K.mats('stone', 'soot', 'steel', 'steel_l', 'dark', 'rust', 'enamel', 'rubber', 'graphite', 'plank', 'old')
m['glow'] = K.mat('soot', name='SmelterGlow', emit=('#FF7A1E', 3.0))
rnd = random.Random(7)
B.node('Details')


def sbox(size, center, r, rot):
    """камень кладки: фаска в 1 сегмент (камней много, скругление читается и так)"""
    from mathutils import Euler
    bm = K.cbox(size, r, 1)
    return IT.xf(bm, Matrix.Translation(center) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4())

C = Vector((-0.22, 0.22, 0.0))     # ось бочки
BR, BH = 0.38, 1.06                # радиус и высота бочки
MOUTH_A = -90.0                    # устье — на юг
MW = 46.0                          # ширина проёма в камне, градусы

# ---------- бочка: корпус, два обруча-зига, крышка с отверстием под тигель ----------
B.add('barrel', K.merge(K.cyl((C.x, C.y, 0.02), (C.x, C.y, BH), BR, 18)), m['soot'], smooth=True)
B.add('hoops', K.merge(K.cyl((C.x, C.y, BH * 0.36), (C.x, C.y, BH * 0.36 + 0.04), BR + 0.018, 18),
                       K.cyl((C.x, C.y, BH * 0.70), (C.x, C.y, BH * 0.70 + 0.04), BR + 0.018, 18),
                       K.cyl((C.x, C.y, BH - 0.03), (C.x, C.y, BH + 0.02), BR + 0.022, 18)), m['rust'], smooth=True)
# отверстие под тигель: тёмная воронка в крышке
CRU = Vector((C.x - 0.06, C.y - 0.08))
B.add('top_hole', K.cyl((CRU.x, CRU.y, BH + 0.005), (CRU.x, CRU.y, BH + 0.03), 0.2, 14), m['graphite'], smooth=True)

# ---------- камень по пояс: три ряда вокруг бочки, проём устья спереди ----------
stones = []
R = BR + 0.13
for row, (z, h, skip) in enumerate(((0.0, 0.30, True), (0.30, 0.27, True), (0.57, 0.26, False))):
    n = 11
    a0 = rnd.uniform(0, 30) if not skip else MOUTH_A + MW / 2 + 360 / n / 2
    for i in range(n):
        a = a0 + i * 360.0 / n + rnd.uniform(-4, 4)
        da = ((a - MOUTH_A + 180) % 360) - 180
        if skip and abs(da) < MW / 2 + 6:
            continue
        r_ = R + rnd.uniform(-0.02, 0.03)
        w = 2 * math.pi * R / n * rnd.uniform(0.88, 1.0)
        p = (C.x + r_ * math.cos(math.radians(a)), C.y + r_ * math.sin(math.radians(a)), z + h / 2)
        stones.append(sbox((w, 0.26 + rnd.uniform(-0.03, 0.03), h * rnd.uniform(0.92, 1.0)), p, 0.045,
                           (rnd.uniform(-4, 4), rnd.uniform(-4, 4), a + 90)))
# широкий камень-перемычка над устьем
pm = (C.x + (R + 0.02) * math.cos(math.radians(MOUTH_A)), C.y + (R + 0.02) * math.sin(math.radians(MOUTH_A)), 0.0)
stones.append(K.box((0.62, 0.3, 0.1), (pm[0], pm[1], 0.585), r=0.03, rot=(0, 2, 0)))
B.add('stones', K.merge(*stones), m['stone'])

# ---------- устье: тёмная рамка и светящийся зев (узел mouth_glow) ----------
my = C.y - BR + 0.02
B.add('mouth_frame', K.merge(K.box((0.40, 0.08, 0.06), (pm[0], my - 0.06, 0.56)),
                             K.box((0.06, 0.08, 0.46), (pm[0] - 0.19, my - 0.06, 0.32)),
                             K.box((0.06, 0.08, 0.46), (pm[0] + 0.19, my - 0.06, 0.32)),
                             K.box((0.44, 0.12, 0.06), (pm[0], my - 0.08, 0.06))), m['steel'])
B.node('mouth_glow', (pm[0], my - 0.02, 0.32))
B.add('mouth_glow', K.merge(K.box((0.32, 0.08, 0.42), (pm[0], my, 0.33)),
                            K.box((0.28, 0.12, 0.08), (pm[0], my - 0.1, 0.12), r=0.03)),     # угли на пороге
      m['glow'], 'mouth_glow')

# ---------- труба: колено из крышки, вертикаль, колпак-«грибок» ----------
PX, PY = C.x + 0.17, C.y + 0.2
PR = 0.1
ZT = 3.3
B.add('pipe', K.merge(K.cyl((PX, PY, BH - 0.02), (PX, PY, ZT), PR, 12)), m['steel_l'], smooth=True)
B.add('pipe_bands', K.merge(*[K.cyl((PX, PY, z), (PX, PY, z + 0.05), PR + 0.015, 12) for z in (1.35, 2.15, 2.9)]),
      m['steel'], smooth=True)
cap = geo.bm_lathe([(0.0, 0.18), (0.27, 0.0), (0.25, -0.03), (0.0, 0.10)], seg=12)
geo.move(cap, Vector((PX, PY, ZT + 0.12)))
legs = [K.beam((PX + PR * math.cos(a), PY + PR * math.sin(a), ZT - 0.02),
               (PX + 0.2 * math.cos(a), PY + 0.2 * math.sin(a), ZT + 0.1), 0.02, 0.02)
        for a in (0.4, 2.5, 4.6)]
B.add('pipe_cap', K.merge(cap, *legs), m['steel'], smooth=True)
# растяжки трубы — проволока к земле (тонкие, в Details)
B.add('guy_wires', K.merge(K.cyl((PX, PY, 2.6), (0.45, 1.32, 0.02), 0.008, 4),
                           K.cyl((PX, PY, 2.6), (-1.28, 0.95, 0.02), 0.008, 4)), m['steel'], 'Details')

# ---------- тренога из жердей ----------
AP = Vector((CRU.x, CRU.y, 2.45))   # вершина
feet = []
for ang in (5.0, 125.0, 245.0):
    feet.append(Vector((C.x + 1.0 * math.cos(math.radians(ang)), C.y + 1.0 * math.sin(math.radians(ang)), 0.0)))
poles = []
for i, f in enumerate(feet):
    top = AP + (AP - f).normalized() * 0.22      # жерди перехлёстываются над вершиной
    poles.append(K.log(f, top, 0.045, seed=40 + i, seg=7, wobble=0.04))
B.add('tripod', K.merge(*poles), [m['dark'], m['old']], smooth=True)
B.add('lashing', K.merge(K.cyl((AP.x, AP.y, AP.z - 0.08), (AP.x, AP.y, AP.z + 0.08), 0.075, 8)), m['rubber'],
      'Details')

# ---------- тигель на цепи (узел crucible, шарнир — вершина треноги) ----------
B.node('crucible', tuple(AP))
links = []
zc0, zc1 = AP.z - 0.06, BH + 0.42
nl = 9
for k in range(nl):
    z = zc0 - (zc0 - zc1) * (k + 0.5) / nl
    t = K.HQ['raw_torus'](0.035, 0.009, seg=12, rseg=6)       # звено — овальное кольцо, через одно повёрнуто
    IT.xf(t, Matrix.Rotation(math.radians(90 * (k % 2)), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X') @
          Matrix.Diagonal((0.62, 1.0, 1.0, 1.0)) @ Matrix.Rotation(math.radians(90), 4, 'Z'))
    geo.move(t, Vector((AP.x, AP.y, z)))
    links.append(t)
B.add('chain', K.merge(*links), m['steel'], 'crucible')
bail = geo.bm_torus(0.17, 0.012, seg=12, rseg=4, arc=180.0)
bail.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
geo.move(bail, Vector((AP.x, AP.y, BH + 0.25)))
B.add('bail', bail, m['steel'], 'crucible', smooth=True)
cr = geo.bm_lathe([(0.0, 0.0), (0.09, 0.0), (0.15, 0.1), (0.17, 0.27), (0.185, 0.29), (0.155, 0.29),
                   (0.13, 0.12), (0.0, 0.12)], seg=14)
geo.move(cr, Vector((AP.x, AP.y, BH - 0.06)))
B.add('crucible', cr, m['graphite'], 'crucible', smooth=True)
# расплав в тигле — светится
B.add('melt', K.cyl((AP.x, AP.y, BH + 0.19), (AP.x, AP.y, BH + 0.2), 0.14, 14), m['glow'], 'crucible')

# ---------- пылесос-«бочонок» на полозьях, шланг к устью (узел blower) ----------
VX, VY = 0.72, -0.66
B.node('blower', (VX, VY, 0.0))
vac = geo.bm_lathe([(0.0, -0.31), (0.11, -0.3), (0.165, -0.24), (0.17, 0.2), (0.15, 0.27), (0.07, 0.31),
                    (0.0, 0.31)], seg=16, axis='X')
geo.move(vac, Vector((VX, VY, 0.25)))
B.add('vacuum', vac, m['enamel'], 'blower', smooth=True)
B.add('vac_runners', K.merge(K.beam((VX - 0.26, VY - 0.1, 0.04), (VX + 0.22, VY - 0.1, 0.04), 0.035, 0.05),
                             K.beam((VX - 0.26, VY + 0.1, 0.04), (VX + 0.22, VY + 0.1, 0.04), 0.035, 0.05),
                             K.cyl((VX + 0.31, VY, 0.25), (VX + 0.36, VY, 0.25), 0.07, 12)), m['graphite'], 'blower')
B.add('vac_handle', K.tube([(VX - 0.12, VY, 0.4), (VX - 0.1, VY, 0.5), (VX + 0.1, VY, 0.5), (VX + 0.12, VY, 0.4)],
                           0.016, 6), m['graphite'], 'Details', smooth=True)
# шланг: от торца пылесоса провисает по земле и входит в камень сбоку от устья
ha = math.radians(MOUTH_A + MW / 2 + 20)
hx_, hy_ = C.x + (R + 0.1) * math.cos(ha), C.y + (R + 0.1) * math.sin(ha)
B.add('hose', K.tube([(VX - 0.33, VY, 0.25), (VX - 0.45, VY, 0.18), (VX - 0.55, VY + 0.08, 0.06),
                      (hx_ + 0.14, hy_ - 0.14, 0.055), (hx_ + 0.03, hy_ - 0.03, 0.1), (hx_ - 0.06, hy_ + 0.06, 0.14)],
                     0.055, 8), m['rubber'], smooth=True)

# ---------- изложница на камне (слева спереди) ----------
IX, IY = -0.98, -0.92
B.add('mold_stone', K.box((0.46, 0.38, 0.22), (IX, IY, 0.11), r=0.05, rot=(0, 0, 12)), m['stone'])
mold = K.merge(K.box((0.36, 0.2, 0.07), (IX, IY, 0.255), rot=(0, 0, 12)))
B.add('mold', mold, m['rust'])
B.add('mold_ingot', K.box((0.26, 0.1, 0.02), (IX, IY, 0.29), rot=(0, 0, 12)), m['steel_l'], 'Details')
# длинные клещи прислонены к камню изложницы
B.add('tongs', K.merge(*[K.tube([(IX + 0.25 + d, IY + 0.05, 0.02), (IX + 0.22 + d * 0.3, IY + 0.04, 0.55),
                                 (IX + 0.2, IY + 0.03, 0.7)], 0.012) for d in (-0.03, 0.03)]), m['steel'], smooth=True)
# куча лома на входе (слева сзади): обрезки труб, уголок, лист
SCX, SCY = -1.02, 0.85
scr = [K.cyl((SCX - 0.25, SCY - 0.1, 0.06), (SCX + 0.2, SCY + 0.05, 0.08), 0.055),
       K.cyl((SCX - 0.1, SCY + 0.2, 0.05), (SCX + 0.1, SCY - 0.25, 0.14), 0.04)]
scr.append(K.box((0.45, 0.05, 0.05), (SCX, SCY + 0.02, 0.17), rot=(0, 10, 35)))
scr.append(K.box((0.36, 0.3, 0.012), (SCX + 0.05, SCY - 0.05, 0.03), rot=(4, -6, 20)))
B.add('scrap', K.merge(*scr), m['rust'], smooth=True)
# ведро с углём у пылесоса
bk = geo.bm_lathe([(0.0, 0.0), (0.12, 0.0), (0.15, 0.27), (0.16, 0.28), (0.14, 0.28), (0.0, 0.22)], seg=64,
                  mats=[0, 0, 0, 0, 1])
geo.move(bk, Vector((0.3, -1.0, 0)))
B.add('coal_bucket', bk, [m['steel'], m['graphite']], smooth=True)

# ---------- полка для слитков: доска на двух камнях справа (out_shelf, 3 ступени) ----------
SX, SY = 1.02, 0.78
B.add('shelf_stones', K.merge(K.box((0.3, 0.26, 0.3), (SX, SY - 0.3, 0.15), r=0.05, rot=(0, 0, 6)),
                              K.box((0.3, 0.26, 0.3), (SX, SY + 0.3, 0.15), r=0.05, rot=(0, 0, -5))), m['stone'])
B.add('shelf_board', K.box((0.34, 0.95, 0.05), (SX, SY, 0.325), r=0.01), m['plank'])
B.node('out_shelf', (SX, SY, 0.35))
for s in range(3):
    nd = 'out_shelf_%d' % (s + 1)
    B.node(nd, (SX, SY - 0.28 + s * 0.28, 0.35), parent='out_shelf')
    ing = []
    for j, (dx, dz, rz) in enumerate(((-0.07, 0.0, 0), (0.07, 0.0, 0), (0.0, 0.055, 90))):
        ing.append(K.box((0.1, 0.22, 0.055), (SX + dx, SY - 0.28 + s * 0.28, 0.35 + 0.0275 + dz), r=0.012,
                         rot=(0, 0, rz + rnd.uniform(-5, 5))))
    B.add(nd, K.merge(*ing), m['steel_l'], nd)

# ---------- пустышки ----------
B.empty('use', (pm[0], -1.02, 0), K.FACE_N)
B.empty('bubble', (0.2, 0.1, 3.0))
B.empty('ready', (SX - 0.1, SY - 0.2, 1.1))
B.empty('smoke', (PX, PY, ZT + 0.35))
B.empty('fx_sparks', (AP.x, AP.y, BH + 0.25))

B.save(os.path.join(HERE, 'smelter_1.blend'))

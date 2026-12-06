# Медпункт — medbay (Каталог 2.4): полевой фельдшерский пункт. Каркасная двускатная палатка из светлого
# брезента на дощатом помосте с фундаментом из светлых блоков; передний вход открыт, полог (curtain) висит сбоку
# проёма; на переднем скате — большой зелёный знак с белым крестом (красного креста нет: Стиль 6.2); внутри
# кушетка и ширма; на открытой веранде справа — белый металлический медшкаф с зелёным крестом и открытая полка
# с бинтами и аптечками (out_shelf, 3 ступени); пучки ромашки сушатся на верёвке (herbs); растяжки к колышкам.
# Рецепт виден: 40 досок (помост), 20 блоков (фундамент, ступень), 10 железа (каркас, шкаф), 10 ткани (палатка).
# Площадка (Предложение Каталога) 4 × 3 м → 3 × 2 клетки (4,5 × 3 м). Фасад — юг (−Y). Высота 3,0 м (конёк).
# Круг правок 2026-12-06 (ревью P2, пакет 1): пучки трав в бюджете 1 100 (стебли 4 грани, головки 8 сегментов,
# жёлтая серединка ромашки); кресты — без перекрытия планок (серый квадрат в центре при запекании).
# Круг качества 2026-12-06: K.hq (круглое 64: стойки, конёк, скатка, бинты), блоки — concrete_cinder,
# брезент — три полотнища с разным сдвигом рисунка + швы на скатах, печная труба буржуйки через задний скат,
# умывальник у входа (тренога, эмалированный таз, жестяной кувшин); пучки ромашки — веер зелёно-бурых стеблей
# с листьями и мелкими головками (2026-12-06, вдогонку P1).
# Тона: светлый брезент и белый шкаф / тёмный каркас и помост / зелёный знак с белым крестом.
# Подвижное (у мастерской «идёт работа» показывает медик; модель): curtain — полог колышется (шарнир сверху),
# herbs — пучки качаются (шарнир на верёвке). worker_spot — медик у входа, use — герой «осматривает» у полки.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/medbay/build_medbay.py                         (→ medbay.blend)
#   $T/brun.sh -f art/source/medbay/medbay.blend art/source/medbay/export_medbay.py   (→ art/export/medbay.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/medbay.glb cells=3x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/medbay.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, items_s2 as IT, geo, shelter as SH, kit_p2 as K2

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
KP.install_hq()             # ткань, жесть, картон, эмаль, стекло — с читаемым рисунком (kit_p1.PAL_P1_HQ)
B = K.Building('medbay', cells=(3, 2))
K.PAL['block_l'] = ('concrete_cinder', '#C2BEB2', 0.3, 0.8, dict(under='#A8A294', fade='#D0CCC2'), {})
CV = KP.panel_mats('canvas')          # брезент из трёх полотнищ: пятна плитки не встают сеткой
# медшкаф и крест: эмаль со сколами мягче (контраст 1 давал чёрные пятна «как у коровы»), сколы реже (плитка 1,6 м)
K.PAL['white'] = ('enamel_chipped', '#ECEAE2', 0.5, 1.6, dict(under='#B0AAA0', fade='#F4F2EC'), dict(contrast=0.45, seed=0.3))
# доски помоста идут вдоль Y — волокна и стыки плитки тоже вдоль Y (иначе стыки плитки поперёк досок давали «кафель»)
K.PAL['plank_y'] = K.PAL['plank'][:5] + (dict(along='Y'),)
m = K.mats('block_l', 'plank', 'old', 'old_h', 'dark', 'iron_c', 'steel', 'canvas', 'white', 'green', 'cloth',
           'chamomile', 'yellow', 'rubber', 'tin', 'graphite', 'soot', 'plank_y', *CV)
rnd = random.Random(81)
B.node('Details')

PX0, PX1, PY0, PY1, PZ = -1.98, 1.98, -1.02, 1.3, 0.36       # помост
TX0, TX1, TY0, TY1 = -1.88, 0.82, -0.42, 1.2                  # палатка
WZ = PZ + 1.45                                                # верх стен
RZ = 2.98                                                     # конёк
RY = (TY0 + TY1) / 2

# ---------- фундамент из блоков и помост ----------
fnd = [KP.block_wall(PX0 + 0.05, PX1 - 0.05, PY0 + 0.12, 0.0, 1, bh=0.26, t=0.2, seed=1),
       KP.block_wall(PX0 + 0.05, PX1 - 0.05, PY1 - 0.12, 0.0, 1, bh=0.26, t=0.2, seed=2),
       KP.block_wall(PY0 + 0.25, PY1 - 0.25, PX0 + 0.12, 0.0, 1, bh=0.26, t=0.2, seed=3, along='Y'),
       KP.block_wall(PY0 + 0.25, PY1 - 0.25, PX1 - 0.12, 0.0, 1, bh=0.26, t=0.2, seed=4, along='Y'),
       K.box((0.8, 0.36, 0.17), (-0.1, PY0 - 0.2, 0.085), r=0.012)]                 # ступень у входа
B.add('foundation', K.merge(*fnd), m['block_l'])
B.add('joists', K.merge(*[K.box((PX1 - PX0 - 0.1, 0.1, 0.06), (0, y, 0.29)) for y in (PY0 + 0.12, 0.15, PY1 - 0.12)]),
      m['dark'])
deck = []
n = 20
bw = (PX1 - PX0) / n
for i in range(n):
    x = PX0 + bw / 2 + i * bw
    deck.append(K.box((bw - 0.012, PY1 - PY0 + rnd.uniform(-0.04, 0.0), 0.045), (x, (PY0 + PY1) / 2, PZ - 0.0225)))
B.add('deck', K.merge(*deck), m['plank_y'])

# ---------- палатка: стены, скаты, фронтоны (брезент) ----------
T = 0.03
DX0, DX1 = -0.52, 0.32            # проём входа
walls = [K.box((TX1 - TX0, T, WZ - PZ), ((TX0 + TX1) / 2, TY1, (PZ + WZ) / 2)),                 # задняя
         K.box((DX0 - TX0, T, WZ - PZ), ((TX0 + DX0) / 2, TY0, (PZ + WZ) / 2)),                 # перёд слева
         K.box((TX1 - DX1, T, WZ - PZ), ((DX1 + TX1) / 2, TY0, (PZ + WZ) / 2)),                 # перёд справа
         K.box((DX1 - DX0, T, 0.28), ((DX0 + DX1) / 2, TY0, WZ - 0.14))]                        # над входом
gables = []
for x in (TX0, TX1):
    gables.append(K.box((T, TY1 - TY0, WZ - PZ), (x, RY, (PZ + WZ) / 2)))
    g = SH.bm_prism([(TY0, WZ), (TY1, WZ), (RY, RZ)], T, y0=-x)
    g.transform(Matrix.Rotation(math.radians(90), 4, 'Z'))
    gables.append(g)
# скаты с выносом
half = (TY1 - TY0) / 2 + 0.18
sl = math.atan2(RZ - WZ, (TY1 - TY0) / 2)
Ls = half / math.cos(sl)
slopes = {}
for s in (-1, 1):
    slopes[s] = K.box((TX1 - TX0 + 0.3, Ls, 0.035), ((TX0 + TX1) / 2, RY + s * Ls * math.cos(sl) / 2,
                                                     RZ - Ls * math.sin(sl) / 2 + 0.02), rot=(-s * math.degrees(sl), 0, 0))
B.add('tent', K.merge(*walls), m['canvas0'])
B.add('tent_gables', K.merge(*gables), m['canvas1'])
B.add('tent_roof_f', slopes[-1], m['canvas2'])
B.add('tent_roof_b', slopes[1], m['canvas1'])
# швы полотнищ на скатах (поперёк, шаг ~0,9 м) и обвязка по карнизу
seams = []
for s in (-1, 1):
    for x in (TX0 + 0.75, (TX0 + TX1) / 2 + 0.1, TX1 - 0.7):
        y_e = RY + s * Ls * math.cos(sl)
        z_e = RZ - Ls * math.sin(sl) + 0.02
        seams.append(K.tube([(x, RY, RZ + 0.04), (x, y_e, z_e + 0.02)], 0.01, cap=False))
B.add('tent_seams', K.merge(*seams), m['canvas0'])
# скатка полога над входом и окно-сетка
B.add('flap_roll', K.cyl((DX0 - 0.05, TY0 - 0.06, WZ - 0.32), (DX1 + 0.05, TY0 - 0.06, WZ - 0.32), 0.07, 10), m['cloth'])
B.add('ties', K.merge(*[K.box((0.03, 0.02, 0.22), (x, TY0 - 0.13, WZ - 0.3)) for x in (DX0 + 0.08, DX1 - 0.08)]),
      m['dark'], 'Details')
B.add('door_dark', K.box((DX1 - DX0, 0.01, WZ - PZ - 0.28), ((DX0 + DX1) / 2, TY1 - 0.04, (PZ + WZ - 0.28) / 2)),
      m['graphite'])

# ---------- каркас: стойки по углам, конёк, растяжки ----------
poles = []
for x in (TX0 - 0.03, TX1 + 0.03):
    for y in (TY0 - 0.03, TY1 + 0.03):
        poles.append(K.cyl((x, y, PZ), (x, y, WZ + 0.05), 0.035, 8))
    poles.append(K.cyl((x, RY, PZ), (x, RY, RZ + 0.12), 0.04, 8))
poles.append(K.cyl((TX0 - 0.1, RY, RZ + 0.04), (TX1 + 0.1, RY, RZ + 0.04), 0.035, 8))
for x in (DX0, DX1):
    poles.append(K.cyl((x, TY0 - 0.03, PZ), (x, TY0 - 0.03, WZ), 0.03, 6))
B.add('poles', K.merge(*poles), m['iron_c'])
guys = []
for x in (TX0 - 0.03, TX1 + 0.03):
    guys.append(K.cyl((x, RY, RZ + 0.08), (x + (-0.35 if x < 0 else 0.35), RY, PZ), 0.008, 4))
B.add('guys', K.merge(*guys), m['rubber'], 'Details')

# ---------- зелёный знак с белым крестом на переднем скате ----------
sx, sy = -0.6, 0.0
yy = TY0 + 0.45
zz = WZ + (yy - TY0) * math.tan(sl)
M = Matrix.Translation((sx, yy, zz + 0.06)) @ Matrix.Rotation(sl, 4, 'X')
B.add('roof_sign', IT.xf(K.box((1.0, 0.9, 0.025), (0, 0, 0)), M), m['green'])
B.add('roof_cross', IT.xf(K2.cross_flat((0, 0, 0.018), 0.66, 0.012, normal='Z'), M), m['white'], 'Details')

# ---------- внутри: кушетка и ширма ----------
B.add('cot', K.merge(K.box((1.25, 0.6, 0.06), (-1.15, 0.85, PZ + 0.45), r=0.02),
                     K.box((0.35, 0.5, 0.1), (-1.6, 0.85, PZ + 0.52), r=0.04)), m['white'])
B.add('cot_frame', K.merge(*[K.beam((-1.15 + dx, 0.85 - 0.28, PZ), (-1.15 + dx, 0.85 + 0.28, PZ + 0.42), 0.03)
                             for dx in (-0.55, 0.55)],
                           *[K.beam((-1.15 + dx, 0.85 + 0.28, PZ), (-1.15 + dx, 0.85 - 0.28, PZ + 0.42), 0.03)
                             for dx in (-0.55, 0.55)]), m['iron_c'])
scr = []
for k, (x, y, a) in enumerate(((0.2, 0.55, 70), (0.42, 0.25, 20), (0.62, 0.42, -40))):
    scr.append(K.box((0.42, 0.025, 1.15), (x, y, PZ + 0.68), rot=(0, 0, a)))
B.add('screen', K.merge(*scr), m['cloth'])

# ---------- веранда справа: белый медшкаф и полка (out_shelf) ----------
CX, CY = 1.5, 0.95
B.add('cabinet', K.merge(K.box((0.7, 0.42, 1.55), (CX, CY, PZ + 0.775), r=0.02)), m['white'])
B.add('cabinet_glass', K.merge(K.box((0.28, 0.01, 0.8), (CX - 0.16, CY - 0.215, PZ + 1.1)),
                               K.box((0.28, 0.01, 0.8), (CX + 0.16, CY - 0.215, PZ + 1.1))), m['graphite'])
B.add('cabinet_cross', K2.cross_flat((CX, CY - 0.222, PZ + 0.45), 0.24, 0.008), m['green'], 'Details')
B.add('cabinet_handle', K.box((0.02, 0.02, 0.14), (CX, CY - 0.23, PZ + 0.95)), m['steel'], 'Details')
SX, SY = 1.48, 0.05
shelf = [K.box((0.82, 0.34, 0.03), (SX, SY, PZ + z)) for z in (0.3, 0.72, 1.14)]
shelf += [K.box((0.04, 0.34, 1.3), (SX + dx, SY, PZ + 0.65)) for dx in (-0.41, 0.41)]
shelf += [K.box((0.84, 0.02, 1.3), (SX, SY + 0.17, PZ + 0.65))]
B.add('shelf', K.merge(*shelf), m['old_h'])
B.node('out_shelf', (SX, SY, PZ + 0.32))
for s, z in enumerate((0.32, 0.74, 1.16)):
    nd = 'out_shelf_%d' % (s + 1)
    B.node(nd, (SX, SY, PZ + z), parent='out_shelf')
    rolls = [K.cyl((SX - 0.3 + k * 0.13, SY - 0.06, PZ + z), (SX - 0.3 + k * 0.13, SY - 0.06, PZ + z + 0.12), 0.05, 10) for k in range(3)]
    B.add(nd + '_bandage', K.merge(*rolls), m['cloth'], nd)
    B.add(nd + '_kit', K.box((0.26, 0.2, 0.16), (SX + 0.22, SY - 0.02, PZ + z + 0.08), r=0.02), m['white'], nd)
    B.add(nd + '_kitx', K2.cross_flat((SX + 0.22, SY - 0.125, PZ + z + 0.08), 0.1, 0.006), m['green'], nd)

# ---------- полог (curtain): висит сбоку проёма ----------
B.node('curtain', (DX0 + 0.12, TY0 - 0.05, WZ - 0.28))
cur = K.box((0.24, 0.02, WZ - PZ - 0.35), (DX0 + 0.12, TY0 - 0.05, (PZ + WZ - 0.28) / 2 + 0.03), rot=(0, 2, 0))
B.add('curtain', cur, m['canvas'], 'curtain')

# ---------- ромашка на верёвке (herbs) ----------
H0 = Vector((TX1 + 0.03, TY0 - 0.03, WZ - 0.05))
H1 = Vector((1.9, -0.85, WZ - 0.05))
B.add('herb_post', K.beam((1.9, -0.85, PZ), (1.9, -0.85, WZ + 0.05), 0.06), m['old'])
B.node('herbs', tuple((H0 + H1) / 2))
# пучки сушёной ромашки: связка зелёно-бурых стеблей веером вниз, листья, мелкие белые головки на концах
# (прежние цилиндр + шар читались белыми цилиндриками)
K.PAL['herb'] = ('flax_fibers', '#6F7046', 0.6, 0.25, dict(under='#5A5A36', fade='#8A8458'), dict(contrast=1.3, along='Z'))
K.PAL['herb_leaf'] = ('flax_fibers', '#5E6A3A', 0.6, 0.2, dict(under='#4C5530', fade='#7A7E50'), dict(contrast=1.2))
hm = K.mats('herb', 'herb_leaf', 'rope')
rnd_h = random.Random(7)
# бюджет пучков до 1 100 треугольников (ревью P2, пакет 1): верёвка — 6 граней, стебли — 4 грани одним пролётом,
# головки — диски на 8 сегментов (белые лепестки и жёлтая серединка — вторым материалом), листья — плоские ромбы
line = [K.HQ['raw_tube']([tuple(H0), tuple((H0 + H1) / 2 - Vector((0, 0, 0.04))), tuple(H1)], 0.006, 6)]
stems, leaves, heads, ties = [], [], [], []
for k in range(4):
    p = H0.lerp(H1, (k + 0.6) / 4.6) - Vector((0, 0, 0.05 + 0.02 * (k % 2)))
    ties.append(K.HQ['raw_tube']([tuple(p + Vector((0, 0, 0.016))), tuple(p - Vector((0, 0, 0.016)))], 0.014, 6))
    ties.append(K.HQ['raw_tube']([tuple(p + Vector((0, 0, 0.05))), tuple(p + Vector((0, 0, 0.016)))], 0.004, 4, cap=False))
    for j in range(6):
        a_ = 2 * math.pi * j / 6 + rnd_h.uniform(-0.3, 0.3)
        L = rnd_h.uniform(0.2, 0.3)
        spread = rnd_h.uniform(0.05, 0.09)
        tip = p + Vector((spread * math.cos(a_), spread * math.sin(a_), -L))
        stems.append(K.HQ['raw_tube']([tuple(p), tuple(tip)], 0.005, 4, cap=False))
        if j != 5:
            hd = K.HQ['raw_lathe']([(0.026, 0.0), (0.009, 0.006), (0.0, 0.008)], 8, mats=[0, 1], cap0=False)
            geo.move(hd, tip - Vector((0, 0, 0.004)))
            heads.append(hd)
        if j % 3 == 0:                                  # листья — плоские ромбы на середине стебля
            lf = K.HQ['raw_lathe']([(0.0, -0.035), (0.016, -0.004), (0.0, 0.03)], 4)
            for v in lf.verts:
                v.co.y *= 0.3
            lf.transform(Matrix.Rotation(math.radians(25), 4, 'X'))
            lf.transform(Matrix.Rotation(a_, 4, 'Z'))
            geo.move(lf, p.lerp(tip, 0.55) + Vector((0.015 * math.cos(a_), 0.015 * math.sin(a_), 0)))
            leaves.append(lf)
B.add('herb_line', K.merge(*line, *ties), hm['rope'], 'herbs', smooth=True)
B.add('herb_stems', K.merge(*stems), hm['herb'], 'herbs', smooth=True)
B.add('herb_leaves', K.merge(*leaves), hm['herb_leaf'], 'herbs', smooth=True)
B.add('herb_heads', K.merge(*heads), [m['chamomile'], m['yellow']], 'herbs', smooth=True)

# ---------- печная труба буржуйки через задний скат (примета армейской палатки) ----------
PPX, PPY = -1.35, RY + 0.42
pz0 = RZ - 0.42 * math.tan(sl)
B.add('stovepipe', K.merge(K.cyl((PPX, PPY, pz0 - 0.1), (PPX, PPY, RZ + 0.55), 0.065),
                           K.cyl((PPX, PPY, pz0 - 0.02), (PPX, PPY, pz0 + 0.02), 0.16)), m['soot'], smooth=True)
cap = geo.bm_lathe([(0.0, 0.0), (0.15, 0.0), (0.0, 0.1)], seg=64)
geo.move(cap, Vector((PPX, PPY, RZ + 0.66)))
B.add('stovepipe_cap', K.merge(cap, *[K.HQ['raw_tube']([(PPX + 0.06 * math.cos(a), PPY + 0.06 * math.sin(a), RZ + 0.55),
                                                         (PPX + 0.06 * math.cos(a), PPY + 0.06 * math.sin(a), RZ + 0.66)], 0.006, 16,
                                                        cap=False)
                                      for a in (0.5, 2.6, 4.7)]), m['soot'], 'Details', smooth=True)    # ножки зонта Ø 1,2 см: 16

# ---------- умывальник у входа: тренога, эмалированный таз, кувшин ----------
WX, WY = -1.45, -0.72
legs = [K.tube([(WX + 0.2 * math.cos(a), WY + 0.2 * math.sin(a), PZ), (WX + 0.17 * math.cos(a), WY + 0.17 * math.sin(a), PZ + 0.78)], 0.012,
               cap=False) for a in (0.3, 2.4, 4.5)]
ring = K.HQ['raw_torus'](0.17, 0.01, seg=64, rseg=6)
geo.move(ring, Vector((WX, WY, PZ + 0.78)))
B.add('wash_stand', K.merge(*legs, ring), m['iron_c'], smooth=True)
basin = geo.bm_lathe([(0.0, PZ + 0.72), (0.09, PZ + 0.72), (0.17, PZ + 0.8), (0.2, PZ + 0.86), (0.19, PZ + 0.865),
                      (0.16, PZ + 0.8), (0.0, PZ + 0.76)], seg=64)
geo.move(basin, Vector((WX, WY, 0)))
B.add('wash_basin', basin, m['white'], smooth=True)
jug = geo.bm_lathe([(0.0, PZ), (0.07, PZ), (0.085, PZ + 0.12), (0.06, PZ + 0.24), (0.055, PZ + 0.3),
                    (0.065, PZ + 0.33), (0.05, PZ + 0.33), (0.0, PZ + 0.32)], seg=64)
geo.move(jug, Vector((WX + 0.3, WY - 0.05, 0)))
B.add('wash_jug', K.merge(jug, K.tube([(WX + 0.36, WY - 0.05, PZ + 0.28), (WX + 0.43, WY - 0.05, PZ + 0.22),
                                        (WX + 0.4, WY - 0.05, PZ + 0.1)], 0.01)), m['tin'], smooth=True)

# ---------- табличка на столбике у ступени ----------
B.add('sign_post', K.beam((-0.9, PY0 - 0.28, 0), (-0.9, PY0 - 0.28, 1.25), 0.06), m['old'])
B.add('sign_board', K.box((0.48, 0.03, 0.36), (-0.9, PY0 - 0.31, 1.1)), m['green'])
B.add('sign_cross', K2.cross_flat((-0.9, PY0 - 0.327, 1.1), 0.24, 0.008), m['white'], 'Details')

# ---------- пустышки ----------
B.empty('worker_spot', ((DX0 + DX1) / 2, TY0 - 0.35, PZ), (0, 0, 0))     # медик у входа, лицом на юг
B.empty('use', (SX, -0.95, 0), K.FACE_N)
B.empty('bubble', (-0.5, RY, RZ + 0.6))
B.empty('ready', (SX - 0.1, SY - 0.55, 2.15))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'medbay.blend'))

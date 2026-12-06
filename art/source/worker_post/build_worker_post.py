# Точка работника — worker_post (Каталог 2.6, Стиль 6.2): ошкуренный колышек, вбитый в землю и подпёртый
# камнями; на вершине — кованый крюк-кронштейн, на нём жестяной фонарик со стёклами (янтарь «дышит» — свой,
# Опекун); проволочная скрутка и жестяная бирка с меткой убежища; у подножия — дощатый поддончик, на который
# работник складывает добычу (out_pile; саму кучку — модели ресурсов — ставит игра).
# Размер по Каталогу 0,15 × 0,15 × 1,2 м; площадка — 1 × 1 клетка (1,5 × 1,5 м), колышек — в центре.
# Круг качества 2026-12-06: K.hq (колышек, кольца, скрутка — 64), камни гладкие ico 2; дощечка-счётчик
# с зарубками на северной стороне, тряпичная метка под крюком (видна с 20 м).
# Тона: светлый ошкуренный колышек и поддончик / тёмная жесть фонаря, камни / янтарный свет.
# Подвижное: lamp — фонарик качается на крюке (шарнир в крюке), стёкла — материал PostLamp (силу задаёт игра).
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/worker_post/build_worker_post.py                         (→ worker_post.blend)
#   $T/brun.sh -f art/source/worker_post/worker_post.blend art/source/worker_post/export_worker_post.py   (→ art/export/worker_post.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/worker_post.glb cells=1x1 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/worker_post.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, items_s2 as IT, geo

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
KP.install_hq()             # ткань, жесть, картон, эмаль, стекло — с читаемым рисунком (kit_p1.PAL_P1_HQ)
B = K.Building('worker_post', cells=(1, 1))
K.PAL['peeled'] = ('wood_bleached', '#DCC49A', 0.5, 0.4, dict(under='#C4A87C', fade='#E6D4B0'), dict(along='Z'))
m = K.mats('peeled', 'iron_c', 'tin', 'stone', 'plank', 'steel', 'endgrain', 'graphite', 'bark', 'canvas', 'rope', 'dark')
m['lamp'] = K.mat('tin', name='PostLamp', emit=('#FFB547', 3.0))
rnd = random.Random(101)
B.node('Details')

H = 1.2
# ---------- колышек (затёсан снизу, с кусками коры) ----------
stake = K.log((0, 0, -0.05), (0, 0, H), 0.07, seed=3, seg=8, wobble=0.04)
B.add('stake', stake, [m['peeled'], m['endgrain']], smooth=True)
B.add('bark_bits', K.merge(K.box((0.03, 0.08, 0.22), (0.068, 0.0, 0.42), rot=(0, 0, 0)),
                           K.box((0.08, 0.03, 0.16), (0.0, 0.068, 0.78))), m['bark'], 'Details')
st = []
for k in range(5):
    a = 2 * math.pi * k / 5 + rnd.uniform(-0.3, 0.3)
    r = rnd.uniform(0.09, 0.12)
    b_ = geo.bm_ico(r, 2, squash=0.7)
    geo.move(b_, Vector((0.17 * math.cos(a), 0.17 * math.sin(a), r * 0.5)))
    st.append(b_)
B.add('stones', K.merge(*st), m['stone'], smooth=True)

# ---------- крюк-кронштейн на вершине (вылет на юго-восток, к камере, чтобы фонарь не закрывал колышек) ----------
AX = Vector((0.24, -0.1, H - 0.02))
B.add('bracket', K.merge(K.tube([(0.0, 0.0, H - 0.18), (0.0, 0.0, H - 0.02), tuple(AX), tuple(AX - Vector((0, 0, 0.06)))],
                                0.016, 6),
                         K.cyl((0, 0, H - 0.2), (0, 0, H - 0.14), 0.078, 10)), m['iron_c'], smooth=True)

# ---------- фонарик (lamp) ----------
LP = AX - Vector((0, 0, 0.07))
B.node('lamp', tuple(LP))
c = LP - Vector((0, 0, 0.06))
W2, G = 0.085, 0.24              # полуширина, высота стёкол
z0 = c.z - G - 0.16
ring = geo.bm_torus(0.04, 0.008, seg=10, rseg=4)
ring.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
geo.move(ring, c + Vector((0, 0, 0.0)))
roof = geo.bm_lathe([(0.0, 0.0), (0.03, 0.0), (0.12, -0.08), (0.11, -0.09), (0.0, -0.09)], seg=4)
roof.transform(Matrix.Rotation(math.radians(45), 4, 'Z'))
geo.move(roof, c + Vector((0, 0, -0.01)))
frame = [ring, roof, K.box((2 * W2 + 0.03, 2 * W2 + 0.03, 0.05), (c.x, c.y, z0 + 0.025), r=0.01),
         K.box((2 * W2 + 0.02, 2 * W2 + 0.02, 0.025), (c.x, c.y, z0 + 0.05 + G + 0.0125))]
for sx in (-1, 1):
    for sy in (-1, 1):
        frame.append(K.box((0.018, 0.018, G), (c.x + sx * W2, c.y + sy * W2, z0 + 0.05 + G / 2)))
B.add('lamp_frame', K.merge(*frame), m['graphite'], 'lamp')
B.add('lamp_glass', K.box((2 * W2 - 0.01, 2 * W2 - 0.01, G), (c.x, c.y, z0 + 0.05 + G / 2)), m['lamp'], 'lamp')
# проволочные прутья поверх стёкол
B.add('lamp_guard', K.merge(*[K.box((0.008, 2 * W2 + 0.012, 0.008), (c.x, c.y, z0 + 0.05 + G * f)) for f in (0.33, 0.66)],
                            *[K.box((2 * W2 + 0.012, 0.008, 0.008), (c.x, c.y, z0 + 0.05 + G * f)) for f in (0.33, 0.66)]),
      m['iron_c'], 'Details')

# ---------- бирка с меткой убежища и скрутка проволоки ----------
B.add('tag', K.box((0.12, 0.012, 0.09), (0.0, -0.078, 0.9), rot=(4, 0, 6)), m['tin'], 'Details')
B.add('wire_wrap', K.merge(*[K.cyl((0, 0, z), (0, 0, z + 0.012), 0.076, 10) for z in (0.95, 0.975)]), m['steel'], 'Details')

# ---------- дощечка-счётчик с зарубками (работник считает ходки) и тряпичная метка под крюком ----------
TB = (0.0, 0.072, 0.62)                                                          # на северной стороне
B.add('tally_board', K.box((0.09, 0.022, 0.34), TB, r=0.006), m['plank'])
B.add('tally_nails', K.merge(*[K.cyl((0.0, TB[1] + 0.011, TB[2] + dz), (0.0, TB[1] + 0.02, TB[2] + dz), 0.007)
                               for dz in (-0.13, 0.13)]), m['steel'], 'Details', smooth=True)
B.add('tally_notches', K.merge(*[K.box((0.05, 0.008, 0.008), (-0.015 + (k % 5 == 4) * 0.015, TB[1] + 0.012,
                                                                TB[2] - 0.1 + k * 0.03), rot=(0, 25 if k % 5 == 4 else 0, 0))
                                 for k in range(8)]), m['dark'], 'Details')
rag = []
RZ_ = H - 0.36                                                                   # ниже скрутки проволоки
for k, (a, L) in enumerate(((math.pi - 0.45, 0.3), (math.pi + 0.4, 0.24))):      # на западной стороне, к камере
    p0 = Vector((0.07 * math.cos(a), 0.07 * math.sin(a), RZ_))
    rag.append(K.tube([tuple(p0), tuple(p0 + Vector((0.03 * math.cos(a), 0.03 * math.sin(a), -L * 0.5))),
                       tuple(p0 + Vector((0.05 * math.cos(a), 0.06 * math.sin(a), -L)))], 0.018))
B.add('rag', K.merge(*rag), m['canvas'], smooth=True)
knot = K.HQ['raw_torus'](0.075, 0.014, seg=64, rseg=8)
geo.move(knot, Vector((0, 0, RZ_)))
B.add('rag_knot', knot, m['canvas'], 'Details', smooth=True)

# ---------- поддончик для добычи (out_pile) ----------
PX, PY = -0.3, -0.38
B.add('pile_board', K.merge(*[K.box((0.62, 0.14, 0.03), (PX, PY - 0.17 + k * 0.17, 0.045), rot=(0, 0, rnd.uniform(-2, 2))) for k in range(3)],
                            *[K.box((0.08, 0.5, 0.03), (PX + dx, PY, 0.015)) for dx in (-0.22, 0.22)]), m['plank'])

# ---------- пустышки ----------
B.empty('out_pile', (PX, PY, 0.06))
B.empty('use', (PX + 0.1, PY - 0.55, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.0, 1.7))
B.empty('glow', tuple(c - Vector((0, 0, G / 2 + 0.03))))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'worker_post.blend'))

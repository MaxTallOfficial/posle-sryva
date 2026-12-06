# Копёр шахты ур. 3 — mine_headframe_3 (Каталог 2.6; уровень шахтёра 3): обшитый копёр — закрытая башня из
# светлых дюралевых панелей на тёмной раме (8 м), наверху — кабина машиниста с окнами (тёмная) и янтарный фонарь на
# мачте (огонёк — примета издалека); шкив в проёме наверху; у подножия — ворота клети, от них по рельсам на шпалах
# выезжает вагонетка с рудой (minecart). Устье внутри башни — тёмная вставка на уровне земли.
# Площадка 4 × 4 м → 3 × 3 клетки (4,5 × 4,5 м), как у ур. 1–2. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлая обшивка / тёмная кабина и рама / янтарный фонарь (Mine3Lamp).
# Подвижное: sheave (ось X), winch (барабан в кабине — не виден, узел для звука и анимации каната), bucket (клеть —
# ход по Z внутри башни), minecart (вагонетка — ход по рельсам вдоль Y), lamp (фонарь); пустышки use, bubble, ready,
# out_pile.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/mine_headframe_3/build_mine_headframe_3.py        (→ mine_headframe_3.blend)
#   python3 art/source/lib/blender_run.py art/source/mine_headframe_3/export_mine_headframe_3.py       (→ art/export/mine_headframe_3.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/mine_headframe_3.glb cells=3x3 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/mine_headframe_3.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('mine_headframe_3', cells=(3, 3))
m = K2.mats('dural', 'alloy', 'steel_d', 'steel_l', 'graphite', 'glass', 'concrete', 'soot', 'yellow', 'rubber', 'stone',
            'iron_c', 'dark', 'hz_y', 'hz_k')
m['lamp'] = K2.mat('white_p', name='Mine3Lamp', emit=('#FFB030', 3.0))
rnd = random.Random(93)
B.node('Details')

SX, SY = -0.35, 0.55
TW = 1.5                                  # полуширина башни внизу
TOPZ = 6.2
B.add('base_slab', K.box((3.4, 3.0, 0.15), (SX, SY, 0.075), r=0.02), m['concrete'])


def half(z):
    return TW + (0.95 - TW) * z / TOPZ


# рама: 4 угловые стойки с наклоном и пояса
fr = []
cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
for dx, dy in cs:
    fr.append(K.beam((SX + dx * TW, SY + dy * TW * 0.8, 0.15), (SX + dx * 0.95, SY + dy * 0.95 * 0.8, TOPZ), 0.16, 0.16))
for z in (2.2, 4.2, TOPZ):
    h = half(z)
    fr += [K.box((2 * h, 0.12, 0.14), (SX, SY + s * h * 0.8, z)) for s in (-1, 1)]
    fr += [K.box((0.12, 1.6 * h, 0.14), (SX + s * h, SY, z)) for s in (-1, 1)]
B.add('frame', K.merge(*fr), m['alloy'])
# обшивка: 4 грани-трапеции из дюраля (поясами), на фасаде — проём ворот клети
import bmesh
sk = bmesh.new()


def quad(p):
    vs = [sk.verts.new(v) for v in p]
    f = sk.faces.new(vs)
    return f


zs = [0.15, 2.2, 4.2, TOPZ]
for a, b in zip(zs[:-1], zs[1:]):
    ha, hb = half(a), half(b)
    for i in range(4):
        dx0, dy0 = cs[i]
        dx1, dy1 = cs[(i + 1) % 4]
        if i == 0 and a < 0.2:
            continue                      # фасад внизу — ворота клети
        quad([(SX + dx0 * ha, SY + dy0 * ha * 0.8, a), (SX + dx1 * ha, SY + dy1 * ha * 0.8, a),
              (SX + dx1 * hb, SY + dy1 * hb * 0.8, b), (SX + dx0 * hb, SY + dy0 * hb * 0.8, b)])
for f in sk.faces:
    f.normal_update()
    if f.normal.dot(f.calc_center_median() - Vector((SX, SY, f.calc_center_median().z))) < 0:
        f.normal_flip()
B.add('cladding', sk, m['dural'])
B.add('gate_frame', K.merge(K.box((0.14, 0.14, 2.0), (SX - 0.75, SY - TW * 0.8 + 0.02, 1.15)), K.box((0.14, 0.14, 2.0), (SX + 0.75, SY - TW * 0.8 + 0.02, 1.15)),
                            K.box((1.64, 0.14, 0.14), (SX, SY - TW * 0.8 + 0.02, 2.12))), m['alloy'])
gy = SY - TW * 0.8 + 0.1
B.add('gate_dark', K.box((1.36, 0.02, 1.9), (SX, gy + 0.3, 1.1)), m['soot'])
B.add('gate_stripes_y', K2.hazard_band((SX - 0.82, gy - 0.18, 2.12), (SX + 0.82, gy - 0.18, 2.12), 0.14, 0.012, 8, up=(0, 1, 0))[0], m['hz_y'])
B.add('gate_stripes_k', K2.hazard_band((SX - 0.82, gy - 0.18, 2.12), (SX + 0.82, gy - 0.18, 2.12), 0.14, 0.012, 8, up=(0, 1, 0))[1], m['hz_k'])
B.add('gate_bars', K.merge(*[K.box((0.04, 0.04, 1.9), (SX - 0.6 + i * 0.2, gy - 0.05, 1.1)) for i in range(7)]), m['steel_d'], 'Details')

# ---------- кабина наверху, шкив, фонарь ----------
CZ = TOPZ
B.add('cabin', K.merge(K.box((2.1, 1.8, 1.1), (SX, SY, CZ + 0.6), r=0.03)), m['graphite'])
B.add('cabin_windows', K.merge(K.box((1.6, 0.03, 0.45), (SX, SY - 0.91, CZ + 0.75)), K.box((0.03, 1.2, 0.45), (SX + 1.06, SY, CZ + 0.75))), m['glass'])
B.add('cabin_roof', K.merge(K.box((2.3, 2.0, 0.08), (SX, SY, CZ + 1.2))), m['alloy'])
B.node('sheave', (SX, SY - 0.2, CZ + 1.6))
B.add('sheave', KP.spoked_wheel((SX, SY - 0.2, CZ + 1.6), 0.38, 0.05, 6, axis='X'), m['yellow'], 'sheave')
B.add('sheave_mount', K.merge(*[K.box((0.08, 0.3, 0.45), (SX + s * 0.12, SY - 0.2, CZ + 1.45)) for s in (-1, 1)]), m['steel_d'])
B.node('winch', (SX, SY + 0.4, CZ + 0.5))
B.add('winch_hood', K.box((0.6, 0.5, 0.3), (SX + 0.6, SY + 0.5, CZ + 1.38), r=0.03), m['steel_d'], 'winch')
B.add('lamp_mast', K.merge(K.cyl((SX - 0.9, SY - 0.75, CZ + 1.24), (SX - 0.9, SY - 0.75, 7.75), 0.035, 8)), m['steel_d'])
B.node('lamp', (SX - 0.9, SY - 0.75, 7.85))
B.add('lamp_cap', K.merge(K.disc((SX - 0.9, SY - 0.75, 7.76), 0.1, 0.03, 'Z', 12), K.disc((SX - 0.9, SY - 0.75, 7.98), 0.12, 0.05, 'Z', 12)), m['steel_d'], 'lamp')
B.add('lamp_glass', K.cyl((SX - 0.9, SY - 0.75, 7.77), (SX - 0.9, SY - 0.75, 7.96), 0.08, 12), m['lamp'], 'lamp')
B.add('cabin_ladder', K.merge(*[K.box((0.04, 0.04, CZ), (SX + 1.12 + 0.0, SY + 0.2 + dy, CZ / 2 + 0.1)) for dy in (-0.2, 0.2)],
                              *[K.box((0.03, 0.4, 0.03), (SX + 1.12, SY + 0.2, 0.4 + i * 0.4)) for i in range(15)]), m['steel_d'], 'Details')

# ---------- клеть (bucket) — видна в проёме ворот ----------
B.node('bucket', (SX, SY, 1.2))
B.add('cage', K.merge(K.box((1.1, 1.0, 0.08), (SX, SY - 0.1, 0.25)), K.box((1.1, 1.0, 0.08), (SX, SY - 0.1, 2.0)),
                      *[K.box((0.06, 0.06, 1.75), (SX + dx * 0.52, SY - 0.1 + dy * 0.47, 1.12)) for dx in (-1, 1) for dy in (-1, 1)]), m['yellow'], 'bucket')

# ---------- рельсы и вагонетка ----------
RY0, RY1 = gy - 0.1, -2.1
B.add('sleepers', K.merge(*[K.box((1.2, 0.16, 0.08), (SX, RY0 - 0.2 - i * 0.42, 0.04)) for i in range(int((RY0 - RY1) / 0.42))]), m['dark'])
B.add('rails', K.merge(*[K.box((0.06, RY0 - RY1, 0.08), (SX + s * 0.38, (RY0 + RY1) / 2, 0.12)) for s in (-1, 1)]), m['steel_l'])
MY = -1.2
B.node('minecart', (SX, MY, 0.16))
cart = K2.lathe_at([(0.0, 0.0), (0.4, 0.0), (0.5, 0.45), (0.46, 0.45), (0.37, 0.05), (0.0, 0.05)], (0, 0, 0), 4)
for v in cart.verts:
    v.co.rotate(__import__('mathutils').Euler((0, 0, math.radians(45))))
    v.co.y *= 1.3
geo.move(cart, Vector((SX, MY, 0.3)))
B.add('minecart', K.merge(cart, *[K.disc((SX + s * 0.38, MY + d * 0.32, 0.25), 0.11, 0.06, 'X', 12) for s in (-1, 1) for d in (-1, 1)]),
      m['steel_d'], 'minecart')
B.add('minecart_ore', K.merge(*[K2.crystal_cluster((SX + dx, MY + dy, 0.6), 0.18, 3, seed=40 + j, spread=0.08)
                                for j, (dx, dy) in enumerate(((-0.12, -0.12), (0.12, 0.1)))]), m['iron_c'], 'minecart')
B.add('rail_stop', K.merge(K.box((1.0, 0.2, 0.3), (SX, RY1 + 0.1, 0.15))), m['hz_y'])
pile = []
for k in range(9):
    r = rnd.uniform(0.09, 0.15)
    b_ = geo.bm_ico(r, 1, squash=0.75)
    a = rnd.uniform(0, 6.28)
    rr = rnd.uniform(0, 0.3)
    geo.move(b_, Vector((1.45 + rr * math.cos(a), -1.5 + rr * math.sin(a) * 0.8, r * 0.6 + (0.1 if rr < 0.12 else 0))))
    pile.append(b_)
B.add('ore_pile', K.merge(*pile), m['stone'])
B.add('cable', K.tube([(SX + 1.1, SY + 0.8, 0.5), (SX + 1.3, SY + 1.0, 0.2), (SX + 1.4, SY + 1.1, 0.02)], 0.025, 5), m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('use', (0.75, -1.95, 0), K.FACE_N)
B.empty('bubble', (SX, SY, 8.6))
B.empty('ready', (1.45, -1.5, 1.4))
B.empty('out_pile', (1.45, -1.5, 0.0))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'mine_headframe_3.blend'))

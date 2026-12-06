# Гараж ур. 2 — garage_2 (Каталог 2.5): арочный ангар для вездехода, эпоха «ладно». Полукруглая (эллиптическая)
# арка из дюраля по стальным аркам-рёбрам (рёбра геометрией, обшивка — гладкие дюралевые полосы, профлистовую
# фактуру на рёбра не кладём), высота 6 м — вдвое выше бокса ур. 1; фасадная стена из дюралевых панелей с
# рулонными воротами (короб вала над проёмом, полотно из ламелей); через фасад наружу выходит жёлтая кран-балка
# (акцент) с талью — внутри она идёт вдоль всего ангара; сбоку у фасада — стойка силовых модулей в белых корпусах
# под козырьком (рецепт: 4 силовых модуля, 20 дюраля, 30 легированной стали); бетонная площадка перед воротами.
# Площадка (Предложение Каталога) 8 × 10 м → 5 × 7 клеток (7,5 × 10,5 м), как у garage_1. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлый дюраль / тёмный проём, ворота, рёбра / жёлтая кран-балка.
# Подвижное: door_roll (полотно ворот, ход вверх по Z, наматывается в короб), crane (тележка с талью, ход по Y),
# lamp (Garage2Lamp); пустышки veh_slot, use, bubble, ready.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/garage_2/build_garage_2.py        (→ garage_2.blend)
#   python3 art/source/lib/blender_run.py art/source/garage_2/export_garage_2.py       (→ art/export/garage_2.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/garage_2.glb cells=5x7 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/garage_2.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('garage_2', cells=(5, 7))
m = K2.mats('dural', 'alloy', 'steel_d', 'steel_l', 'yellow', 'concrete', 'graphite', 'white_p', 'rubber', 'soot',
            'hz_y', 'hz_k')
m['lamp'] = K2.mat('white_p', name='Garage2Lamp', emit=('#FFD9A0', 3.0))
m['mod'] = K2.mat('white_p', name='Garage2Mod', emit=('#FFB030', 3.0))
B.node('Details')

A = 3.45            # полуширина арки
H = 6.0             # высота арки
YF, YB = -2.6, 5.1
N = 32              # сегментов по дуге


def arch_pt(t, inset=0.0):
    """точка арки (эллипс) по параметру t ∈ [0, 1] слева направо"""
    a = math.pi * (1 - t)
    return ((A - inset) * math.cos(a), (H - inset) * math.sin(a))


# ---------- обшивка: полосы дюраля вдоль Y между рёбрами (гладкие, рёбра — геометрией) ----------
def shell_strip(y0, y1, inset=0.0):
    bm = bmesh.new()
    rows = []
    for i in range(N + 1):
        x, z = arch_pt(i / N, inset)
        rows.append((bm.verts.new((x, y0, z)), bm.verts.new((x, y1, z))))
    for i in range(N):
        a, b = rows[i], rows[i + 1]
        bm.faces.new((a[0], b[0], b[1], a[1]))
    return bm


B.add('apron', K.box((7.3, 2.5, 0.1), (0, -3.9, 0.05), r=0.03), m['concrete'])
B.add('floor', K.box((2 * A, YB - YF, 0.1), (0, (YF + YB) / 2, 0.05)), m['concrete'])
B.add('shell', K.merge(shell_strip(YF + 0.05, YB)), m['dural'])
# рёбра-арки и продольные прогоны
ribs = []
for y in [YF + 0.05 + (YB - YF - 0.05) * k / 5 for k in range(6)]:
    for i in range(N):
        x0, z0 = arch_pt(i / N, -0.05)
        x1, z1 = arch_pt((i + 1) / N, -0.05)
        ribs.append(K.beam((x0, y, z0), (x1, y, z1), 0.12, 0.1, up=(0, 1, 0)))
B.add('arch_ribs', K.merge(*ribs), m['steel_d'])
B.add('footings', K.merge(*[K.box((0.4, YB - YF + 0.1, 0.25), (s * A, (YF + YB) / 2, 0.125)) for s in (-1, 1)]), m['concrete'])
# задняя торцевая стена — дюралевые панели
back = bmesh.new()
cv = back.verts.new((0, YB, H / 2))
pts = [back.verts.new((arch_pt(i / N)[0], YB, arch_pt(i / N)[1])) for i in range(N + 1)]
for i in range(N):
    back.faces.new((cv, pts[i], pts[i + 1]))
B.add('back_wall', back, m['dural'])

# ---------- фасадная стена с рулонными воротами ----------
DX, DZ = 2.2, 3.6                 # полуширина и высота проёма
front = bmesh.new()
outer = [arch_pt(i / N) for i in range(N + 1)]
fv = [front.verts.new((x, YF, z)) for x, z in outer]
# фасад — веер треугольников от верха проёма; проём оставляем пустым
top_l = front.verts.new((-DX, YF, DZ))
top_r = front.verts.new((DX, YF, DZ))
bot_l = front.verts.new((-DX, YF, 0.0))
bot_r = front.verts.new((DX, YF, 0.0))
front.faces.new((fv[0], bot_l, top_l))
for i in range(N // 2):
    front.faces.new((fv[i], top_l, fv[i + 1]))
front.faces.new((fv[N // 2], top_l, top_r))
for i in range(N // 2, N):
    front.faces.new((fv[i], top_r, fv[i + 1]))
front.faces.new((fv[N], top_r, bot_r))
for f in front.faces:
    f.normal_update()
    if f.normal.y > 0:
        f.normal_flip()
B.add('front_wall', K2.IT.xf(front, __import__('mathutils').Matrix.Identity(4)), m['dural'])
B.add('front_seams', K.merge(*[K.box((0.06, 0.06, z), (x, YF - 0.03, z / 2)) for x, z in ((-2.9, 2.6), (2.9, 2.6), (-1.0 * 0, 0), )
                               if z > 0] + [K.box((0.06, 0.06, H - DZ - 0.3), (x, YF - 0.03, DZ + (H - DZ - 0.3) / 2)) for x in (-0.9, 0.9)]),
      m['steel_d'], 'Details')
B.add('door_frame', K.merge(K.box((0.18, 0.2, DZ), (-DX - 0.09, YF - 0.06, DZ / 2)), K.box((0.18, 0.2, DZ), (DX + 0.09, YF - 0.06, DZ / 2)),
                            K.box((2 * DX + 0.36, 0.5, 0.5), (0, YF - 0.2, DZ + 0.25), r=0.04)), m['alloy'])
B.add('frame_stripes', K.merge(*[K2.hazard_band((s * (DX + 0.09), YF - 0.165, 0.1), (s * (DX + 0.09), YF - 0.165, 1.3), 0.18, 0.012, 6, up=(0, 1, 0))[0]
                                 for s in (-1, 1)]), m['hz_y'])
B.add('frame_stripes_k', K.merge(*[K2.hazard_band((s * (DX + 0.09), YF - 0.165, 0.1), (s * (DX + 0.09), YF - 0.165, 1.3), 0.18, 0.012, 6, up=(0, 1, 0))[1]
                                   for s in (-1, 1)]), m['hz_k'])
B.node('door_roll', (0, YF - 0.1, DZ))
B.add('door_slats', K.merge(*[K.box((2 * DX, 0.06, 0.16), (0, YF - 0.1, 0.09 + k * 0.18), r=0.01) for k in range(20)]), m['steel_l'], 'door_roll')
B.add('door_bar', K.box((2 * DX, 0.1, 0.08), (0, YF - 0.12, 0.04)), m['graphite'], 'door_roll')
# прожектор над воротами
B.node('lamp', (0, YF - 0.5, DZ + 0.75))
B.add('lamp_body', K.merge(K.box((0.5, 0.25, 0.18), (0, YF - 0.5, DZ + 0.75), r=0.03), K.box((0.06, 0.4, 0.06), (0, YF - 0.3, DZ + 0.78))),
      m['graphite'], 'lamp')
B.add('lamp_glass', K.box((0.42, 0.02, 0.12), (0, YF - 0.63, DZ + 0.74)), m['lamp'], 'lamp')

# ---------- жёлтая кран-балка: внутри вдоль ангара и наружу через фасад ----------
CZ = 5.0
B.add('crane_beam', K.merge(K.box((0.12, YB - YF + 1.5, 0.4), (0, (YF + YB) / 2 - 0.75, CZ)),
                            K.box((0.32, YB - YF + 1.5, 0.05), (0, (YF + YB) / 2 - 0.75, CZ - 0.2)),
                            K.box((0.32, YB - YF + 1.5, 0.05), (0, (YF + YB) / 2 - 0.75, CZ + 0.2))), m['yellow'])
B.add('crane_brace', K.merge(K.beam((0, YF - 0.05, CZ - 1.3), (0, YF - 1.2, CZ - 0.22), 0.12, 0.12, up=(1, 0, 0))), m['yellow'])
B.add('beam_stripes', K.merge(*[K.box((0.34, 0.12, 0.42), (0, YF - 1.95 + k * 0.3, CZ), r=0.005) for k in range(0, 4, 2)]), m['hz_k'], 'Details')
CY = YF - 1.5
B.node('crane', (0, CY, CZ - 0.25))
B.add('crane_trolley', K.merge(K.box((0.44, 0.4, 0.2), (0, CY, CZ - 0.32), r=0.02),
                               K.cyl((-0.3, CY, CZ - 0.6), (0.3, CY, CZ - 0.6), 0.17, 16)), m['graphite'], 'crane')
B.add('crane_rope', K.merge(K.cyl((0, CY, CZ - 0.75), (0, CY, 3.2), 0.015, 4), K.box((0.14, 0.14, 0.18), (0, CY, 3.1))), m['steel_d'], 'crane')
hook = K2.IT.bm_sweep([Vector(p) for p in ((0, CY, 3.0), (0, CY, 2.85), (0.07, CY, 2.79), (0.12, CY, 2.85))], 0.025, seg=6, up=(0, 1, 0))
B.add('crane_hook', hook, m['yellow'], 'crane')

# ---------- стойка силовых модулей под козырьком у фасада (восток) ----------
MX, MY = 3.05, -3.3
B.add('mod_canopy', K.merge(K.box((1.0, 1.0, 0.05), (MX, MY, 2.3)), *[K.box((0.06, 0.06, 2.3), (MX + dx, MY + dy, 1.15))
                                                                      for dx in (-0.45, 0.45) for dy in (-0.45, 0.45)]), m['alloy'])
B.add('mod_rack', K.merge(*[K.box((0.8, 0.6, 0.04), (MX, MY, z)) for z in (0.12, 0.75, 1.38)]), m['steel_d'])
mods, lights = [], []
for z in (0.14, 0.77):
    for k in range(2):
        x = MX - 0.18 + k * 0.36
        mods.append(K.box((0.3, 0.46, 0.5), (x, MY, z + 0.27), r=0.03))
        lights.append(K.box((0.14, 0.02, 0.05), (x, MY - 0.24, z + 0.4)))
B.add('modules', K.merge(*mods), m['white_p'])
B.add('module_lights', K.merge(*lights), m['mod'], 'Details')
B.add('mod_cable', K.tube([(MX, MY + 0.35, 1.0), (MX - 0.2, MY + 0.6, 0.12), (A - 0.1, YF + 0.2, 0.12)], 0.035, 6), m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('veh_slot', (0.0, 1.3, 0.1))
B.empty('use', (2.6, -4.2, 0), K.FACE_N)
B.empty('bubble', (0.0, 1.0, 6.8))
B.empty('ready', (-1.6, -3.3, 4.6))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'garage_2.blend'))

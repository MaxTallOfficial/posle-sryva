# Ресурсы — маленькие кучки и стопки по 2–3 штуки для значков и для лута на земле (Экономика 3, ступени 0–1).
# Один контейнер art/export/items_res.glb, общий атлас; корень каждого ресурса — центр низа кучки на земле.
#   res_sticks — палки (3);   res_planks — доски (3);   res_logs — брёвна (2 + 1);   res_stone — камень (3);
#   res_blocks — блоки (2 + 1);   res_wire — моток проволоки;   res_scrap_iron / res_scrap_copper / res_scrap_lead —
#   лом (пластина, обрезок трубы, гайка / медные трубки и обмотка / свинцовые пластины аккумулятора);
#   res_iron / res_copper / res_lead — слитки (2 + 1);   res_cable — катушка провода;   res_coal — уголь;
#   res_flax — сноп льна;   res_cloth — свёрнутая ткань (2);   res_ore_iron / res_ore_copper — руда (3).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/items_res/build_items_res.py         (→ items_res.blend)
#   Blender -b art/source/items_res/items_res.blend --python art/source/items_res/export_items_res.py
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_res.glb kind=resource
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.PAL['lead'] = ('steel_dull', '#6F747B', 0.0, 0.4, dict(under='#5A5E64', fade='#82878E'), {})
K.PAL['ore_fe'] = ('stone_flint', '#8C5E46', 0.2, 0.4, dict(under='#6E4636', fade='#A0705A'), {})
K.PAL['ore_cu'] = ('stone_flint', '#7E8478', 0.2, 0.4, dict(under='#4F9A84', fade='#94988C',
                                                             peel=dict(thr=0.6, scale=4.0, col='#3FA08A')), {})
K.PAL['flax'] = ('wood_bleached', '#CDB98A', 0.3, 0.3, dict(under='#B09E72', fade='#DCCCA2'), dict(along='Z'))
K.PAL['cloth_b'] = ('plastic_ivory', '#C9BFA6', 0.0, 0.4, dict(under='#A99F88', fade='#D8D0BC'), {})
m = K.mats('bark', 'endgrain', 'plank', 'stone', 'block', 'steel', 'steel_l', 'rust', 'copper', 'lead', 'soot',
           'flax', 'cloth', 'cloth_b', 'ore_fe', 'ore_cu', 'old_h', 'dark')
rnd = random.Random(9)
NAMES = []


def item(name):
    it = IT.Item(name)
    it.node('base')
    NAMES.append(name)
    return it


def add(it, nm, bm, mats):
    mats = mats if isinstance(mats, (list, tuple)) else [mats]
    return it.part(nm, bm, list(mats), 'base', smooth=False)


def rock(r, c, squash=0.7, seed=0):
    rr = random.Random(seed)
    bm = geo.bm_ico(r, 1, squash)
    for v in bm.verts:
        v.co *= rr.uniform(0.82, 1.15)
    geo.move(bm, Vector(c))
    return bm


def ingot(c, L=0.2, w=0.08, h=0.05, rot=0.0):
    bm = IT.bm_box((L, w, h))
    for v in bm.verts:
        if v.co.z > 0:
            v.co.x *= 0.82
            v.co.y *= 0.7
    return IT.xf(bm, Matrix.Translation(c) @ Matrix.Rotation(math.radians(rot), 4, 'Z'))


# палки
it = item('res_sticks')
add(it, 'sticks', K.merge(*[IT.bm_sweep([Vector((-0.28, y, 0.02 + z)), Vector((0.0, y + d, 0.025 + z)),
                                          Vector((0.28, y + 2 * d, 0.02 + z))], 0.018, seg=5, jit=0.15, seed=i)
                            for i, (y, d, z) in enumerate(((-0.05, 0.03, 0), (0.06, -0.04, 0), (0.0, 0.0, 0.03)))]),
    m['bark'])
# доски
it = item('res_planks')
add(it, 'planks', K.merge(*[K.box((0.6, 0.12, 0.03), (0.0 + dx, dy, 0.015 + k * 0.03), rot=(0, 0, a))
                            for k, (dx, dy, a) in enumerate(((0, -0.07, 0), (0.02, 0.07, 3), (-0.03, 0.0, -9)))]),
    m['plank'])
# брёвна
it = item('res_logs')
add(it, 'logs', K.merge(K.log((-0.3, -0.09, 0.08), (0.3, -0.09, 0.08), 0.08, seed=1),
                        K.log((-0.28, 0.09, 0.08), (0.32, 0.09, 0.08), 0.08, seed=2),
                        K.log((-0.3, 0.0, 0.22), (0.28, 0.0, 0.22), 0.075, seed=3)), [m['bark'], m['endgrain']])
# камень
it = item('res_stone')
add(it, 'stones', K.merge(rock(0.11, (-0.08, -0.04, 0.06), seed=1), rock(0.09, (0.1, 0.0, 0.05), seed=2),
                          rock(0.08, (0.0, 0.1, 0.1), seed=3)), m['stone'])
# блоки
it = item('res_blocks')
add(it, 'blocks', K.merge(K.box((0.3, 0.15, 0.15), (0, -0.08, 0.075), r=0.008),
                          K.box((0.3, 0.15, 0.15), (0.02, 0.08, 0.075), r=0.008, rot=(0, 0, 4)),
                          K.box((0.3, 0.15, 0.15), (0.0, 0.0, 0.225), r=0.008, rot=(0, 0, 80))), m['block'])
# проволока
it = item('res_wire')
loops = []
for k in range(4):
    t = geo.bm_torus(0.13 + k * 0.006, 0.006, 20, 4)
    IT.xf(t, Matrix.Translation((0.01 * k, 0.008 * k, 0.012 + k * 0.006)) @ Matrix.Rotation(math.radians(4 * k), 4, 'X'))
    loops.append(t)
add(it, 'wire', K.merge(*loops), m['rust'])
# лом железа
it = item('res_scrap_iron')
plate = IT.bm_box((0.26, 0.18, 0.012), seg=1)
for v in plate.verts:
    if v.co.x > 0.05:
        v.co.z += (v.co.x - 0.05) * 0.6
IT.xf(plate, Matrix.Translation((-0.02, 0.0, 0.02)) @ Matrix.Rotation(math.radians(15), 4, 'Z'))
add(it, 'scrap', K.merge(plate, K.cyl((-0.12, -0.12, 0.05), (0.14, -0.06, 0.05), 0.035, 8),
                         K.disc((0.1, 0.08, 0.012), 0.035, 0.025, 'Z', 6)), m['rust'])
# лом меди
it = item('res_scrap_copper')
add(it, 'scrap', K.merge(K.tube([(-0.18, -0.06, 0.02), (0.0, -0.05, 0.02), (0.08, 0.02, 0.02), (0.1, 0.12, 0.02)],
                                0.018, 6),
                         K.cyl((-0.15, 0.06, 0.02), (0.12, 0.1, 0.02), 0.015, 6),
                         IT.xf(geo.bm_torus(0.07, 0.008, 14, 4), Matrix.Translation((0.02, 0.0, 0.01)))), m['copper'])
# лом свинца: пластины аккумулятора
it = item('res_scrap_lead')
add(it, 'scrap', K.merge(*[K.box((0.16, 0.12, 0.012), (dx, dy, 0.008 + k * 0.012), rot=(0, 0, a))
                           for k, (dx, dy, a) in enumerate(((0, 0, 0), (0.03, 0.02, 12), (-0.02, 0.03, -20)))],
                         K.box((0.03, 0.02, 0.04), (0.08, 0.05, 0.03))), m['lead'])
# слитки
for nm, mk in (('res_iron', 'steel_l'), ('res_copper', 'copper'), ('res_lead', 'lead')):
    it = item(nm)
    add(it, 'ingots', K.merge(ingot((0, -0.05, 0.025)), ingot((0.0, 0.05, 0.025)), ingot((0.0, 0.0, 0.075), rot=90)),
        m[mk])
# катушка провода
it = item('res_cable')
add(it, 'reel', K.merge(K.disc((0, -0.09, 0.13), 0.13, 0.02, 'Y', 14), K.disc((0, 0.09, 0.13), 0.13, 0.02, 'Y', 14)),
    m['plank'])
add(it, 'winding', K.disc((0, 0, 0.13), 0.1, 0.16, 'Y', 14), m['copper'])
# уголь
it = item('res_coal')
add(it, 'coal', K.merge(*[rock(rnd.uniform(0.05, 0.075), (rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 0.04 + (k > 4) * 0.05),
                               squash=0.8, seed=10 + k) for k in range(7)]), m['soot'])
# лён
it = item('res_flax')
stalks = [K.beam((-0.3, rnd.uniform(-0.06, 0.06), 0.04 + rnd.uniform(-0.02, 0.03)),
                 (0.3, rnd.uniform(-0.09, 0.09), 0.04 + rnd.uniform(-0.02, 0.04)), 0.014, 0.014) for _ in range(12)]
add(it, 'flax', K.merge(*stalks), m['flax'])
add(it, 'tie', K.disc((0.0, 0.0, 0.045), 0.075, 0.04, 'X', 10), m['cloth'])
# ткань: два рулона-отреза
it = item('res_cloth')
add(it, 'cloth', K.merge(K.cyl((-0.22, -0.06, 0.06), (0.22, -0.06, 0.06), 0.06, 12),
                         K.cyl((-0.2, 0.07, 0.06), (0.24, 0.07, 0.06), 0.06, 12)), m['cloth_b'])
# руда
for nm, mk in (('res_ore_iron', 'ore_fe'), ('res_ore_copper', 'ore_cu')):
    it = item(nm)
    add(it, 'ore', K.merge(rock(0.1, (-0.07, -0.04, 0.06), seed=21), rock(0.085, (0.09, 0.0, 0.05), seed=22),
                           rock(0.07, (0.0, 0.09, 0.09), seed=23)), m[mk])

bpy.context.scene['items'] = NAMES
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'items_res.blend'))
print('SAVED', len(NAMES))

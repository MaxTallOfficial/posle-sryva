# Кухня — kitchen (Каталог 2.4; ТЗ): летняя кухня — побелённая кирпичная плита с чугунной плитой, на ней котёл с
# крышкой (pot_lid подпрыгивает) и голубой эмалированный чайник; кирпичная труба до 3,5 м с жестяным колпаком;
# стол из старой двери с почтовой щелью и номером квартиры на козлах; полка с банками и голубыми кастрюлями
# (out_shelf — готовые блюда ставит игра); половник на крючке у плиты (ladle — герой берёт в правую руку);
# поленница у топки. Площадка 4 × 3 м → 3 × 2 клетки = 4,5 × 3 м.
# Тона: побелённая плита, светлый стол / чугун плиты, котёл / голубая эмаль кастрюль и чайника.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/kitchen/build_kitchen.py          (→ kitchen.blend)
#   Blender -b art/source/kitchen/kitchen.blend --python art/source/kitchen/export_kitchen.py
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots.py -- art/export/kitchen.glb cells=3x2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/kitchen.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
B = K.Building('kitchen', cells=(3, 2))
K.PAL['enamel_b'] = ('plastic_ivory', '#7FB2DA', 0.0, 0.5,
                     dict(under='#2E3236', fade='#9CC6E6', peel=dict(thr=0.66, scale=2.5, col='#2E3236')), {})
K.PAL['door'] = ('wood_pallet_grey', '#B9A98C', 0.4, 0.9,
                 dict(under='#8A7C64', fade='#CBBFA6', peel=dict(thr=0.72, scale=1.0, col='#8E7E64')), dict(along='X'))
m = K.mats('lime', 'brick', 'soot', 'steel', 'steel_l', 'enamel_b', 'door', 'plank', 'old', 'dark', 'bark',
           'endgrain', 'corr', 'enamel', 'rust', 'glass')
rnd = random.Random(21)

# ---------- плита ----------
SX, SY, SW, SD, SH = -0.75, 0.15, 1.5, 0.85, 0.82
B.add('stove', K.box((SW, SD, SH), (SX, SY, SH / 2), r=0.03), m['lime'])
B.add('stove_bricks', K.merge(K.box((SW + 0.02, SD + 0.02, 0.1), (SX, SY, 0.05), r=0.01)), m['brick'])
B.add('hob', K.merge(K.box((SW - 0.05, SD - 0.05, 0.03), (SX, SY, SH + 0.015)),
                     K.box((0.32, 0.03, 0.22), (SX - 0.3, SY - SD / 2 - 0.005, 0.4)),       # дверца топки
                     K.box((0.26, 0.03, 0.1), (SX - 0.3, SY - SD / 2 - 0.005, 0.15))), m['soot'])
# труба: кирпич, побелён до половины
CHX, CHY = SX + 0.48, SY + 0.22
B.add('chimney', K.box((0.38, 0.38, 3.3 - SH), (CHX, CHY, SH + (3.3 - SH) / 2), r=0.01), m['brick'])
B.add('chimney_lime', K.box((0.4, 0.4, 0.9), (CHX, CHY, SH + 0.45), r=0.01), m['lime'])
B.add('chimney_cap', K.merge(K.box((0.5, 0.5, 0.025), (CHX, CHY, 3.48), rot=(0, 0, 45)),
                             *[K.beam((CHX + dx, CHY + dy, 3.3), (CHX + dx, CHY + dy, 3.47), 0.025)
                               for dx in (-0.15, 0.15) for dy in (-0.15, 0.15)]), m['corr'])
# котёл и крышка
PX, PY = SX - 0.25, SY - 0.05
pot = geo.bm_lathe([(0.0, 0.0), (0.2, 0.0), (0.27, 0.08), (0.28, 0.3), (0.3, 0.33), (0.26, 0.33), (0.25, 0.1),
                    (0.0, 0.1)], seg=16)
geo.move(pot, Vector((PX, PY, SH + 0.03)))
B.add('pot', K.merge(pot, K.cyl((PX - 0.33, PY, SH + 0.28), (PX + 0.33, PY, SH + 0.28), 0.015, 5)), m['soot'],
      smooth=True)
B.node('pot_lid', (PX, PY, SH + 0.34))
lid = geo.bm_lathe([(0.0, 0.07), (0.05, 0.06), (0.05, 0.04), (0.26, 0.01), (0.27, 0.0), (0.0, 0.0)], seg=16)
geo.move(lid, Vector((PX, PY, SH + 0.34)))
B.add('pot_lid', lid, m['steel'], 'pot_lid', smooth=True)
# чайник
KX, KY = SX + 0.32, SY - 0.15
kettle = geo.bm_lathe([(0.0, 0.0), (0.13, 0.0), (0.15, 0.08), (0.13, 0.17), (0.05, 0.22), (0.03, 0.25),
                       (0.0, 0.25)], seg=12)
geo.move(kettle, Vector((KX, KY, SH + 0.03)))
B.add('kettle', K.merge(kettle, K.tube([(KX - 0.12, KY, SH + 0.12), (KX - 0.22, KY, SH + 0.2), (KX - 0.26, KY, SH + 0.24)],
                                       0.018, 5)), m['enamel_b'], smooth=True)
B.add('kettle_handle', K.tube([(KX, KY - 0.1, SH + 0.2), (KX, KY - 0.06, SH + 0.34), (KX, KY + 0.06, SH + 0.34),
                               (KX, KY + 0.1, SH + 0.2)], 0.01, 4), m['soot'])
# половник на крючке у правого торца плиты
B.add('hook', K.beam((SX + SW / 2 + 0.01, SY - 0.2, SH - 0.05), (SX + SW / 2 + 0.06, SY - 0.2, SH - 0.05), 0.02),
      m['steel'])
LX, LY, LZ = SX + SW / 2 + 0.05, SY - 0.2, SH - 0.06
B.node('ladle', (LX, LY, LZ))
bowl = geo.bm_lathe([(0.0, 0.0), (0.05, 0.01), (0.065, 0.05), (0.06, 0.06), (0.0, 0.03)], seg=10)
geo.move(bowl, Vector((LX + 0.04, LY, LZ - 0.44)))
B.add('ladle', K.merge(K.cyl((LX, LY, LZ), (LX + 0.02, LY, LZ - 0.4), 0.01, 5), bowl), m['steel_l'], 'ladle')
# поленница у топки
B.add('firewood', K.merge(*[K.log((SX - 1.25 + dx, SY - 0.45, 0.08 + z), (SX - 1.25 + dx, SY + 0.35, 0.08 + z), 0.075,
                                   seed=40 + i)
                            for i, (dx, z) in enumerate(((-0.15, 0), (0.0, 0), (0.15, 0), (-0.075, 0.13),
                                                         (0.075, 0.13), (0.0, 0.26)))]), [m['bark'], m['endgrain']])

# ---------- стол из двери ----------
TX, TY, TZ = 1.25, -0.35, 0.82
tr = []
for x in (TX - 0.75, TX + 0.75):
    tr.append(K.beam((x, TY - 0.32, 0), (x, TY, TZ - 0.04), 0.06))
    tr.append(K.beam((x, TY + 0.32, 0), (x, TY, TZ - 0.04), 0.06))
    tr.append(K.beam((x, TY, TZ - 0.05), (x, TY, TZ - 0.05), 0.07, 0.07, ext=0.25))
B.add('trestles', K.merge(*tr), m['old'])
B.add('door_top', K.box((2.0, 0.8, 0.045), (TX, TY, TZ), r=0.008), m['door'])
B.add('door_bits', K.merge(K.box((0.26, 0.05, 0.012), (TX - 0.55, TY - 0.1, TZ + 0.025)),     # почтовая щель
                           K.box((0.06, 0.06, 0.03), (TX + 0.85, TY - 0.3, TZ + 0.03))), m['steel_l'])     # ручка
B.add('door_number', K.box((0.14, 0.1, 0.008), (TX - 0.55, TY + 0.12, TZ + 0.025)), m['enamel'])
B.add('board', K.merge(K.box((0.45, 0.28, 0.03), (TX + 0.2, TY - 0.05, TZ + 0.04), rot=(0, 0, 8))), m['plank'])

# ---------- полка с банками (out_shelf) ----------
HX, HY = 1.25, 1.1
sh = [K.beam((HX + dx, HY, 0), (HX + dx, HY, 1.75), 0.06) for dx in (-0.8, 0.8)]
B.add('shelf_posts', K.merge(*sh), m['dark'])
B.add('shelf_boards', K.merge(*[K.box((1.8, 0.36, 0.035), (HX, HY - 0.02, z)) for z in (0.6, 1.15, 1.7)]), m['plank'])
jars = []
for i in range(5):
    jar = geo.bm_lathe([(0.0, 0.0), (0.06, 0.0), (0.065, 0.13), (0.045, 0.16), (0.0, 0.16)], seg=8)
    geo.move(jar, Vector((HX - 0.65 + i * 0.16, HY, 1.17)))
    jars.append(jar)
B.add('jars', K.merge(*jars), m['glass'], smooth=True)
pans = []
for i, (x, r) in enumerate(((HX + 0.35, 0.14), (HX + 0.65, 0.11))):
    p = geo.bm_lathe([(0.0, 0.0), (r, 0.0), (r, 0.15), (0.0, 0.15)], seg=12)
    geo.move(p, Vector((x, HY - 0.02, 1.17)))
    pans.append(p)
B.add('pans', K.merge(*pans), m['enamel_b'], smooth=True)
B.node('out_shelf', (HX - 0.3, HY - 0.05, 0.62))

# ---------- пустышки ----------
B.empty('worker_spot', (PX + 0.05, SY - SD / 2 - 0.45, 0), K.FACE_N)
B.empty('use', (SX + 0.25, SY - SD / 2 - 0.5, 0), K.FACE_N)
B.empty('steam', (PX, PY, SH + 0.45))
B.empty('smoke', (CHX, CHY, 3.55))
B.empty('bubble', (0.0, 0.2, 3.9))
B.empty('ready', (TX, TY - 0.2, 2.2))
for i in range(3):
    B.empty('out_shelf_%d' % (i + 1), (HX - 0.6 + i * 0.3, HY - 0.05, 0.62))

B.save(os.path.join(HERE, 'kitchen.blend'))

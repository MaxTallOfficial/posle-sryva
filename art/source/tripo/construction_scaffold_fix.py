"""construction_scaffold — приёмка 2026-12-12: вместо «табурета» из Tripo леса построены заново по записи:
4 стойки по углам клетки 1,5 × 1,5 м, высота 2 м, на каждой стороне нижняя и верхняя жердь, настил из шести досок
слева направо. Дерево и палитра — как у construction (art/source/construction/build_construction.py).
art/source/lib/brun.sh art/source/tripo/construction_scaffold_fix.py   → art/export/construction_scaffold.glb
Игра берёт секцию лесов из узла construction_scaffold внутри construction.glb — этот файл его не трогает."""
import os, sys, random, shutil, tempfile
import bpy, bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, geo

NAME = 'construction_scaffold'
K.reset()
K.hq()
K.PAL['rope'] = ('flax_fibers', '#BFA676', 0.4, 0.2, dict(under='#9A8458', fade='#CCB688'), {})      # как у construction
m = K.mats('plank', 'dark', 'old', 'rope')
rnd = random.Random(1)
B = K.Building(NAME, cells=(1, 1))
P, HT = 0.70, 2.0                  # стойки: центры ±0,70 (наружный габарит 1,5 м), высота

def pole(p0, p1, r, n=8):
    """восьмигранная жердь: круглые цилиндры круга качества (64 грани) не влезают в 2000 треугольников"""
    a, b = Vector(p0), Vector(p1)
    bm = bmesh.new()
    geo.layers(bm)
    M = Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=(b - a).length, matrix=M)
    return bm


B.add('poles', K.merge(*[pole((x, y, 0), (x, y, HT), 0.05) for x in (-P, P) for y in (-P, P)]), m['dark'], smooth=True)
rails = []
for zx, zy in ((0.36, 0.44), (1.80, 1.87)):      # пара жердей на уровне: вдоль X чуть ниже, вдоль Y — выше (вязка внахлёст)
    rails += [pole((-0.75, y, zx), (0.75, y, zx), 0.04, 6) for y in (-P, P)]
    rails += [pole((x, -0.75, zy), (x, 0.75, zy), 0.04, 6) for x in (-P, P)]
B.add('rails', K.merge(*rails), m['dark'], smooth=True)
# вязка верёвкой на стыках
B.add('lashings', K.merge(*[pole((x, y, z - 0.065), (x, y, z + 0.065), 0.075)
                            for x in (-P, P) for y in (-P, P) for z in (0.40, 1.835)]), m['rope'])
deck = []
for i in range(6):                  # настил: шесть досок слева направо, лежат на верхних жердях вдоль Y
    y = -0.54 + 0.216 * i
    w = 1.50 if 0 < i < 5 else 1.28                   # крайние — между стойками
    deck.append(K.box((w - rnd.uniform(0.0, 0.03), 0.2, 0.05), (rnd.uniform(-0.008, 0.008), y, 1.935), r=0.008))
B.add('deck', K.merge(*deck), m['plank'])
B.empty('bubble', (0, 0, 3.0))
B.empty('fx_dust', (0, -0.4, 0.3))
print('TRIS', NAME, B.tris())

tmp = tempfile.mkdtemp(prefix='maps_')
try:
    B.save(os.path.join(tmp, NAME + '.blend'))
    K.export_hq(NAME, tmp, size=1024, nsize=512)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

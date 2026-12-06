# Мостки — pier (Каталог 2.6): дощатый настил на сваях в пруд. Поперечные доски с щелями на двух прогонах,
# пары свай (низ позеленел у воды) со связями-раскосами, перила с одной (западной) стороны, швартовый столбик
# на конце; у конца — синее ведро и консервная банка с червями. Точка рыбалки fish_spot — на конце, лицом к воде.
# Ось мостков — Y: берег на севере (+Y), вода на юге (−Y) — герой у fish_spot смотрит на юг, к камере
# (поворот по 90° — игрой, если пруд с другой стороны). Вода — у игры; сваи уходят до z = −1,2 м.
# Площадка 2 × 5 м (ТЗ) → 1 × 3 клетки (1,5 × 4,5 м; обе стороны вниз на 0,5 м — модель вписана с отступом 0,1 м).
# Круг качества 2026-12-06: K.hq (сваи, столбик, ведро — 64), упор — concrete_cinder, верёвка — rope_hemp;
# старые покрышки-кранцы на восточных сваях, стальной трап в воду на конце, бухта верёвки у столбика.
# Тона: светлые доски / тёмные сваи / синее ведро. Износ «рабочее», позеленевшие сваи.
# Подвижного нет (постройка не крафтит; ready и «идёт работа» не нужны).
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/pier/build_pier.py                         (→ pier.blend)
#   $T/brun.sh -f art/source/pier/pier.blend art/source/pier/export_pier.py   (→ art/export/pier.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/pier.glb cells=1x3 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/pier.glb kind=building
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
B = K.Building('pier', cells=(1, 3))
K.PAL['block_l'] = ('concrete_cinder', '#C2BEB2', 0.3, 0.8, dict(under='#A8A294', fade='#D0CCC2'), {})
m = K.mats('plank', 'old', 'old_h', 'dark', 'moss_wood', 'bucket', 'tin', 'steel', 'earth', 'rubber', 'block_l', 'rope',
           'iron_c')
rnd = random.Random(91)
B.node('Details')

Y0, Y1 = -2.15, 2.15        # вода … берег
W = 1.26
DZ = 0.42                   # верх настила

# ---------- настил: поперечные доски с щелями ----------
planks = []
y = Y0
k = 0
while y < Y1 - 0.05:
    w = 0.14 + rnd.uniform(-0.01, 0.015)
    planks.append(K.box((W + rnd.uniform(-0.05, 0.05), w - 0.018, 0.045),
                        (rnd.uniform(-0.03, 0.03), y + w / 2, DZ - 0.0225 + rnd.uniform(-0.004, 0.004)),
                        rot=(0, rnd.uniform(-0.6, 0.6), rnd.uniform(-1.2, 1.2))))
    y += w
    k += 1
B.add('deck', K.merge(*planks), m['plank'])
B.add('stringers', K.merge(*[K.beam((x, Y0 + 0.05, DZ - 0.11), (x, Y1 - 0.05, DZ - 0.11), 0.1, 0.13) for x in (-0.45, 0.45)]),
      m['old_h'])

# ---------- сваи парами, низ зелёный ----------
PYS = [-2.02, -0.95, 0.15, 1.2, 2.02]
piles, moss, braces = [], [], []
for i, py in enumerate(PYS):
    for x in (-0.55, 0.55):
        top = DZ + (0.95 if x < 0 else 0.0) - 0.05      # западные сваи идут вверх — это и стойки перил
        z_wet = -0.1 if py < 1.0 else 0.15
        piles.append(K.log((x, py, z_wet), (x, py, top), 0.085, seed=i * 2 + (x > 0), seg=8, wobble=0.04))
        moss.append(K.cyl((x, py, -1.2), (x, py, z_wet + 0.01), 0.092, 8, cap=False))    # торцы: под водой и внутри сваи
    braces.append(K.beam((-0.52, py, DZ - 0.22), (0.52, py, DZ - 0.22), 0.08, 0.1))
    if py < 1.5:
        braces.append(K.beam((-0.5, py + 0.05, DZ - 0.2), (0.5, py + 0.05, -0.35), 0.06, 0.05))
B.add('piles', K.merge(*piles), [m['dark'], m['old']])
B.add('piles_wet', K.merge(*moss), m['moss_wood'])
B.add('braces', K.merge(*braces), m['old'])

# ---------- перила с запада ----------
RX = -0.55
B.add('rails', K.merge(K.beam((RX, PYS[0] - 0.08, DZ + 0.9), (RX, PYS[-1] + 0.08, DZ + 0.9), 0.07, 0.09),
                       K.beam((RX, PYS[0], DZ + 0.45), (RX, PYS[-1], DZ + 0.45), 0.05, 0.07)), m['old_h'])
# швартовый столбик на восточном углу конца
B.add('bollard', K.log((0.55, Y0 + 0.08, DZ - 0.05), (0.55, Y0 + 0.08, DZ + 0.45), 0.09, seed=33, seg=8), [m['dark'], m['old']])
B.add('rope', K.HQ['raw_torus'](0.11, 0.022, seg=64, rseg=8), m['rope'], 'Details', smooth=True)
bpy.data.objects['pier.rope'].data.transform(Matrix.Translation((0.55, Y0 + 0.08, DZ + 0.3)))

# ---------- береговой упор: брус на блоках ----------
B.add('abutment', K.merge(K.box((1.4, 0.3, 0.22), (0, Y1 - 0.1, 0.11), r=0.015)), m['block_l'])

# ---------- синее ведро и банка с червями ----------
BX, BY = 0.3, -1.55
bk = geo.bm_lathe([(0.0, 0.0), (0.15, 0.0), (0.19, 0.32), (0.175, 0.32), (0.135, 0.02), (0.0, 0.02)], seg=16)
geo.move(bk, Vector((BX, BY, DZ)))
B.add('bucket', bk, m['bucket'], smooth=True)
handle = geo.bm_torus(0.19, 0.01, seg=12, rseg=4, arc=180.0)
handle.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
geo.move(handle, Vector((BX, BY, DZ + 0.32)))
B.add('bucket_handle', handle, m['steel'], 'Details')
B.add('water_in_bucket', K.disc((BX, BY, DZ + 0.24), 0.165, 0.01, 'Z', 16), m['earth'])
can = KP.jar((-0.3, -1.45, DZ), 0.07, 0.13, 10)
B.add('worm_can', can, m['tin'], 'Details')
B.add('worm_soil', K.disc((-0.3, -1.45, DZ + 0.125), 0.062, 0.01, 'Z', 10), m['earth'], 'Details')

# ---------- старые покрышки-кранцы на восточных сваях (у воды) ----------
tires = []
for py in (PYS[0], PYS[1]):
    t = K.HQ['raw_torus'](0.24, 0.075, seg=64, rseg=10, flat=0.85)
    t.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    geo.move(t, Vector((0.72, py, 0.05)))
    tires.append(t)
B.add('fender_tires', K.merge(*tires), m['rubber'], smooth=True)
B.add('fender_ropes', K.merge(*[K.tube([(0.6, py, DZ - 0.02), (0.68, py, DZ - 0.08), (0.72, py, 0.29)], 0.01)
                                for py in (PYS[0], PYS[1])]), m['rope'], 'Details', smooth=True)

# ---------- стальной трап в воду на конце (перегнут через торец настила) ----------
LX = -0.25
lad = []
for dx in (-0.2, 0.2):
    lad.append(K.tube([(LX + dx, Y0 + 0.25, DZ), (LX + dx, Y0 + 0.25, DZ + 0.32), (LX + dx, Y0 + 0.05, DZ + 0.42),
                       (LX + dx, Y0 - 0.1, DZ + 0.3), (LX + dx, Y0 - 0.1, -0.9)], 0.02))
for k in range(4):
    z = DZ - 0.25 - k * 0.3
    lad.append(K.cyl((LX - 0.2, Y0 - 0.1, z), (LX + 0.2, Y0 - 0.1, z), 0.014, cap=False))
B.add('ladder', K.merge(*lad), m['iron_c'], smooth=True)

# ---------- бухта верёвки на настиле у столбика ----------
# плоская спираль в 3 витка (сечение верёвки Ø 2,8 см — 8 граней, как звенья и проволока)
cp = []
for i in range(73):
    a = 2 * math.pi * i / 24
    rr = 0.16 - 0.03 * i / 24
    cp.append((0.35 + rr * math.cos(a), Y0 + 0.62 + rr * math.sin(a), DZ + 0.014 + 0.004 * math.sin(a * 0.5)))
cp.append((cp[-1][0] - 0.12, cp[-1][1] - 0.1, DZ + 0.014))                    # хвост к столбику
B.add('rope_coil', K.HQ['raw_tube'](cp, 0.014, 8), m['rope'], 'Details', smooth=True)

# ---------- пустышки ----------
B.empty('fish_spot', (0.0, Y0 + 0.3, DZ), (0, 0, 0))     # перёд героя (−Y пустышки) — к воде
B.empty('use', (0.0, Y0 + 0.3, DZ), (0, 0, 0))
B.empty('bubble', (0.0, -1.2, 2.6))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'pier.blend'))

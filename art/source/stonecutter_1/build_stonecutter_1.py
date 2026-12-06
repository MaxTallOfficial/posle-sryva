# Камнерезка ур. 1 — stonecutter_1 (Каталог 2.3; ТЗ убежища): плиткорез с диском по камню и подачей воды —
# мостовой плиткорез на тёмной станине: головка с мотором ездит по двум рельсам над столом, под столом поддон
# с водой; синяя пластиковая бочка с водой поднята на стальную этажерку (самотёк по шлангу) — она и даёт
# высоту 2,4 м и примету издалека; слева куча камня (stone_in), справа поддон блоков (out_pallet, 3 ступени).
# Белая каменная пыль на земле под станком. Площадка по Каталогу 4 × 3 м → 3 × 2 клетки = 4,5 × 3 м.
# Тона: белая пыль, светлые блоки / тёмная станина / синяя бочка. Износ «рабочее».
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq), фаски в 2 сегмента, рисунок фактур ярче; блоки — фактура
# concrete_cinder; рукоять-рычаг подачи головки, кожух диска гладкий с патрубком воды, рёбра мотора, кран и хомуты
# шланга, обручи-рёбра бочки, ведро у станка, кувалда у кучи камня, раскосы этажерки.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/stonecutter_1/build_stonecutter_1.py                                 (→ stonecutter_1.blend)
#   $T/brun.sh -f art/source/stonecutter_1/stonecutter_1.blend art/source/stonecutter_1/export_stonecutter_1.py
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/stonecutter_1.glb cells=3x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/stonecutter_1.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.hq()
B = K.Building('stonecutter_1', cells=(3, 2))
K.PAL['block'] = ('concrete_cinder', '#B4B0A6', 0.3, 0.8, dict(under='#8A867C', fade='#C4C0B6'), {})
m = K.mats('steel', 'steel_l', 'graphite', 'blue', 'rubber', 'stone', 'block', 'old_h', 'lime', 'rust', 'yellow',
           'dark', 'enamel')
rnd = random.Random(7)

# ---------- станина плиткореза ----------
TX, TY, TZ, TCY = 0.75, 0.38, 0.82, -0.25
legs = []
for x in (-TX + 0.05, TX - 0.05):
    for y in (TCY - TY + 0.05, TCY + TY - 0.05):
        legs.append(K.beam((x, y, 0), (x, y, TZ - 0.12), 0.06, r=0.005))
    legs.append(K.beam((x, TCY - TY + 0.05, 0.25), (x, TCY + TY - 0.05, 0.25), 0.05))
legs.append(K.beam((-TX + 0.05, TCY + TY - 0.05, 0.25), (TX - 0.05, TCY + TY - 0.05, 0.25), 0.05))
B.add('frame', K.merge(*legs), m['steel'])
# поддон с водой (короб) и решётчатый стол сверху
B.add('tray', K.box((2 * TX, 2 * TY, 0.16), (0, TCY, TZ - 0.1), r=0.015), m['steel'])
B.add('table', K.merge(*[K.box((2 * TX - 0.06, 0.05, 0.03), (0, TCY - TY + 0.08 + i * 0.124, TZ + 0.0))
                         for i in range(6)]), m['steel_l'])
# рельсы моста над столом (вдоль X) на стойках по краям
RZ = TZ + 0.48
rails = [K.beam((-TX - 0.05, TCY + 0.22, RZ), (TX + 0.05, TCY + 0.22, RZ), 0.05),
         K.beam((-TX - 0.05, TCY + 0.36, RZ), (TX + 0.05, TCY + 0.36, RZ), 0.05)]
for x in (-TX + 0.02, TX - 0.02):
    rails.append(K.beam((x, TCY + 0.29, TZ - 0.02), (x, TCY + 0.29, RZ + 0.03), 0.07, 0.2))
B.add('rails', K.merge(*rails), m['steel'])

# ---------- головка: каретка, мотор, кожух, диск ----------
HX = -0.1
B.node('head', (HX, TCY + 0.29, RZ))
B.add('carriage', K.merge(K.box((0.32, 0.26, 0.08), (HX, TCY + 0.29, RZ + 0.06), r=0.01),
                          K.beam((HX, TCY + 0.2, RZ), (HX, TCY - 0.0, RZ - 0.05), 0.07, r=0.006)), m['steel'], 'head')
B.add('motor', K.merge(K.cyl((HX, TCY + 0.42, RZ + 0.2), (HX, TCY + 0.05, RZ + 0.2), 0.12),
                       K.box((0.2, 0.16, 0.12), (HX, TCY + 0.29, RZ + 0.14), r=0.01)), m['graphite'], 'head',
      smooth=True)
B.add('motor_fins', K.merge(*[K.disc((HX, TCY + y, RZ + 0.2), 0.128, 0.012, 'Y') for y in (0.12, 0.2, 0.28, 0.36)]),
      m['steel'], 'head', smooth=True)
# рукоять подачи головки — длинный рычаг вперёд, к оператору
B.add('handle', K.merge(K.cyl((HX + 0.12, TCY + 0.05, RZ + 0.1), (HX + 0.3, TCY - 0.45, RZ + 0.2), 0.016),
                        K.cyl((HX + 0.3, TCY - 0.45, RZ + 0.2), (HX + 0.3, TCY - 0.6, RZ + 0.24), 0.024)),
      m['yellow'], 'head', smooth=True)
DY, DZ, DR = TCY - 0.06, RZ - 0.12, 0.23
B.node('disc', (HX, DY, DZ), parent='head')
B.add('disc', K.merge(K.disc((HX, DY, DZ), DR, 0.008, 'Y'), K.disc((HX, DY, DZ), 0.05, 0.03, 'Y'),
                      *[K.box((0.03, 0.012, 0.01), (HX + DR * math.cos(a), DY, DZ + DR * math.sin(a)),
                              rot=(0, -math.degrees(a), 0)) for a in [k * math.pi / 8 for k in range(16)]]),
      m['steel_l'], 'disc', smooth=True)
# кожух диска: верхняя половина
bm = bmesh.new()
geo.layers(bm)
ring = [(math.cos(math.radians(a)) * (DR + 0.05), math.sin(math.radians(a)) * (DR + 0.05)) for a in range(-10, 191, 4)]
f = [bm.verts.new((HX + x, DY - 0.05, DZ + z)) for x, z in ring]
b = [bm.verts.new((HX + x, DY + 0.05, DZ + z)) for x, z in ring]
bm.faces.new(list(reversed(f)))
bm.faces.new(b)
for i in range(len(ring)):
    j = (i + 1) % len(ring)
    bm.faces.new((f[i], f[j], b[j], b[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
B.add('guard', bm, m['graphite'], 'head')
B.add('water_nozzle', K.merge(K.cyl((HX - 0.05, DY + 0.0, DZ + DR + 0.05), (HX - 0.05, DY + 0.0, DZ + DR + 0.12), 0.018)),
      m['steel_l'], 'head', smooth=True)

# ---------- бочка на этажерке, шланг ----------
BX, BY = -1.55, 0.75
SZ = 1.25
st = []
for x in (BX - 0.3, BX + 0.3):
    for y in (BY - 0.3, BY + 0.3):
        st.append(K.beam((x, y, 0), (x, y, SZ), 0.05, r=0.005))
for z in (0.45, SZ - 0.03):
    st.append(K.beam((BX - 0.33, BY - 0.3, z), (BX + 0.33, BY - 0.3, z), 0.05))
    st.append(K.beam((BX - 0.33, BY + 0.3, z), (BX + 0.33, BY + 0.3, z), 0.05))
    st.append(K.beam((BX - 0.3, BY - 0.33, z), (BX - 0.3, BY + 0.33, z), 0.05))
    st.append(K.beam((BX + 0.3, BY - 0.33, z), (BX + 0.3, BY + 0.33, z), 0.05))
st.append(K.beam((BX - 0.3, BY - 0.3, 0.45), (BX + 0.3, BY - 0.3, SZ - 0.03), 0.04))
st.append(K.beam((BX - 0.3, BY - 0.3, 0.02), (BX - 0.3, BY + 0.3, 0.43), 0.04))
st.append(K.beam((BX + 0.3, BY + 0.3, 0.02), (BX + 0.3, BY - 0.3, 0.43), 0.04))
B.add('stand', K.merge(*st), m['rust'])
B.add('stand_deck', K.box((0.66, 0.66, 0.04), (BX, BY, SZ + 0.01)), m['old_h'])
barrel = geo.bm_lathe([(0.0, 0.0), (0.27, 0.0), (0.29, 0.03), (0.29, 0.26), (0.30, 0.29), (0.29, 0.32),
                       (0.29, 0.58), (0.30, 0.61), (0.29, 0.64), (0.29, 0.88), (0.27, 0.91), (0.0, 0.91)], seg=64)
geo.move(barrel, Vector((BX, BY, SZ + 0.03)))
B.add('barrel', barrel, m['blue'], smooth=True)
B.add('barrel_cap', K.merge(K.cyl((BX + 0.14, BY - 0.1, SZ + 0.94), (BX + 0.14, BY - 0.1, SZ + 0.99), 0.04),
                            K.cyl((BX + 0.2, BY - 0.22, SZ + 0.12), (BX + 0.36, BY - 0.36, SZ + 0.12), 0.025)),
      m['graphite'], smooth=True)
B.add('tap', K.merge(K.cyl((BX + 0.3, BY - 0.31, SZ + 0.12), (BX + 0.3, BY - 0.31, SZ + 0.2), 0.012),
                     K.box((0.1, 0.02, 0.02), (BX + 0.3, BY - 0.31, SZ + 0.21), r=0.006)), m['red'] if 'red' in m else
      m['yellow'], smooth=True)
B.add('hose', K.tube([(BX + 0.36, BY - 0.36, SZ + 0.12), (BX + 0.55, BY - 0.6, 0.9), (-1.0, TCY + 0.5, 0.5),
                      (-TX - 0.1, TCY + 0.35, RZ - 0.1), (HX - 0.2, TCY + 0.3, RZ + 0.25),
                      (HX - 0.05, DY + 0.0, DZ + DR + 0.12)], 0.018), m['rubber'], smooth=True)
# ведро под сливом поддона
bk = geo.bm_lathe([(0.0, 0.0), (0.12, 0.0), (0.15, 0.27), (0.16, 0.28), (0.14, 0.28), (0.0, 0.22)], seg=64,
                  mats=[0, 0, 0, 0, 1])
geo.move(bk, Vector((TX + 0.12, TCY - TY - 0.15, 0)))
B.add('bucket', bk, [m['enamel'], m['lime']], smooth=True)
B.add('drain', K.cyl((TX - 0.05, TCY - TY + 0.05, TZ - 0.17), (TX + 0.12, TCY - TY - 0.15, 0.33), 0.016), m['rubber'],
      smooth=True)

# ---------- камень слева (stone_in), пыль ----------
SX0 = -1.35
stones = []
for i in range(9):
    r = rnd.uniform(0.13, 0.2)
    bm = geo.bm_ico(r, 2, squash=0.7)
    for v in bm.verts:
        v.co *= rnd.uniform(0.85, 1.15)
    ang = rnd.uniform(0, 6.28)
    rr = rnd.uniform(0, 0.38)
    layer = 0 if i < 6 else 1
    geo.move(bm, Vector((SX0 + math.cos(ang) * rr, -0.75 + math.sin(ang) * rr * 0.8, r * 0.55 + layer * 0.18)))
    stones.append(bm)
B.add('stone_pile', K.merge(*stones), m['stone'])
# кувалда у кучи камня
B.add('sledge_head', K.box((0.08, 0.2, 0.08), (SX0 + 0.55, -1.1, 0.04), r=0.012, rot=(0, 0, 30)), m['steel'])
B.add('sledge_handle', K.cyl((SX0 + 0.55, -1.1, 0.04), (SX0 + 0.2, -1.3, 0.2), 0.02), m['dark'], smooth=True)
B.add('dust', K.merge(K.box((1.9, 1.1, 0.02), (0.05, TCY - 0.05, 0.0), r=0.008),
                      K.box((0.9, 0.6, 0.04), (0.2, TCY - 0.15, 0.01), r=0.015)), m['lime'])

# ---------- поддон блоков справа (out_pallet, 3 ступени) ----------
PX, PY = 1.45, -0.25
pal = []
for y in (-0.42, 0.0, 0.42):
    pal.append(K.box((1.0, 0.1, 0.09), (PX, PY + y, 0.045)))
for i in range(5):
    pal.append(K.box((0.17, 1.0, 0.025), (PX - 0.42 + i * 0.21, PY, 0.1)))
B.add('pallet', K.merge(*pal), m['old_h'])
B.node('out_pallet', (PX, PY, 0.115))
BW, BD, BH = 0.39, 0.19, 0.19
for s in range(3):
    nd = 'out_pallet_%d' % (s + 1)
    z = 0.115 + s * BH
    B.node(nd, (PX, PY, z), parent='out_pallet')
    blk = []
    for i in range(2):
        for j in range(4):
            rot = s % 2
            if rot:
                blk.append(K.box((BD - 0.01, BW - 0.01, BH - 0.005), (PX - 0.38 + j * 0.25 + 0.0, PY - 0.2 + i * 0.4,
                                                                    z + BH / 2), r=0.008))
            else:
                blk.append(K.box((BW - 0.01, BD - 0.01, BH - 0.005), (PX - 0.2 + i * 0.4, PY - 0.3 + j * 0.2,
                                                                    z + BH / 2), r=0.008))
    B.add(nd, K.merge(*blk), m['block'], nd)

# ---------- пустышки ----------
B.empty('use', (-0.55, -1.15, 0), K.FACE_N)
B.empty('bubble', (0.0, 0.0, 2.9))
B.empty('ready', (0.0, -0.9, 1.9))
B.empty('stone_in', (SX0, -0.75, 0.5))
B.empty('fx_dust', (HX - 0.18, DY - 0.05, TZ + 0.05))
B.empty('fx_water', (HX - 0.05, DY, DZ + DR + 0.04))

B.save(os.path.join(HERE, 'stonecutter_1.blend'))

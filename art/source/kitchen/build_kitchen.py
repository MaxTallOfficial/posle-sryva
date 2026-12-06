# Кухня — kitchen (Каталог 2.4; ТЗ): летняя кухня — побелённая кирпичная плита с чугунной плитой (конфорки
# кольцами), на ней котёл с крышкой (pot_lid подпрыгивает) и голубой эмалированный чайник; кирпичная труба до 3,5 м
# с карнизом из кирпича и жестяным колпаком; стол из старой филёнчатой двери с почтовой щелью, номером квартиры,
# ручкой и петлями на козлах; полка с банками и голубыми кастрюлями (out_shelf — готовые блюда ставит игра);
# половник на крючке у плиты (ladle — герой берёт в правую руку); поленница у топки, ведро у плиты.
# Площадка 4 × 3 м → 3 × 2 клетки = 4,5 × 3 м.
# Тона: побелённая плита, светлый стол / чугун плиты, котёл / голубая эмаль кастрюль и чайника.
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq), фаски в 2 сегмента, рисунок фактур ярче, бюджет 4–9 тыс.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/kitchen/build_kitchen.py                                   (→ kitchen.blend)
#   $T/brun.sh -f art/source/kitchen/kitchen.blend art/source/kitchen/export_kitchen.py   (→ art/export/kitchen.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/kitchen.glb cells=3x2 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/kitchen.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.hq()
B = K.Building('kitchen', cells=(3, 2))
K.PAL['enamel_b'] = ('plastic_ivory', '#7FB2DA', 0.0, 0.5,
                     dict(under='#2E3236', fade='#9CC6E6', peel=dict(thr=0.66, scale=2.5, col='#2E3236')), {})
K.PAL['door'] = ('wood_pallet_grey', '#B9A98C', 0.5, 0.9,
                 dict(under='#8A7C64', fade='#CBBFA6', peel=dict(thr=0.70, scale=1.0, col='#8E7E64')), dict(along='X'))
# побелка облезает крупными пятнами до кирпича
K.PAL['lime'] = ('plaster_limewash', '#DAD4C6', 0.4, 1.2,
                 dict(under='#B0A898', fade='#E6E0D4', peel=dict(thr=0.64, scale=1.3, col='#9A5844')), {})
K.PAL['potato'] = ('stone_flint', '#B48A58', 0.3, 0.3, dict(under='#8E6A42', fade='#C49A68'), {})
m = K.mats('lime', 'brick', 'soot', 'steel', 'steel_l', 'enamel_b', 'door', 'plank', 'old', 'dark', 'bark',
           'endgrain', 'corr', 'enamel', 'rust', 'glass', 'cloth', 'potato', 'copper')
rnd = random.Random(21)


def lathe_at(prof, c, seg=64):
    bm = geo.bm_lathe(prof, seg=seg)
    geo.move(bm, Vector(c))
    return bm


# ---------- плита ----------
SX, SY, SW, SD, SH = -0.75, 0.15, 1.5, 0.85, 0.82
FY = SY - SD / 2                                   # передняя грань плиты
B.add('stove', K.box((SW, SD, SH - 0.1), (SX, SY, 0.1 + (SH - 0.1) / 2), r=0.03), m['lime'])
# цоколь и карниз из кирпича (кирпичи — отдельными брусками, кладка читается)
br = [K.box((SW + 0.04, SD + 0.04, 0.1), (SX, SY, 0.05), r=0.01)]
for i in range(6):                                 # карниз спереди под чугунной плитой
    br.append(K.box((0.245, 0.07, 0.065), (SX - SW / 2 + 0.125 + i * 0.25, FY - 0.02, SH - 0.03), r=0.008))
for i in range(3):                                 # и с боков
    for sx in (-1, 1):
        br.append(K.box((0.07, 0.245, 0.065), (SX + sx * (SW / 2 + 0.02), SY - SD / 2 + 0.16 + i * 0.27, SH - 0.03),
                        r=0.008))
B.add('stove_bricks', K.merge(*br), m['brick'])
# чугунная плита с конфорками-кольцами
PX, PY = SX - 0.28, SY - 0.05                      # котёл
KX, KY = SX + 0.3, SY - 0.12                       # чайник
hob = [K.box((SW - 0.02, SD - 0.02, 0.035), (SX, SY, SH + 0.0175), r=0.008)]
for (cx, cy, rr) in ((PX, PY, 0.3), (KX, KY, 0.2)):
    hob.append(K.disc((cx, cy, SH + 0.04), rr, 0.012, axis='Z'))
hob.append(K.disc((PX, PY, SH + 0.046), 0.2, 0.012, axis='Z'))
B.add('hob', K.merge(*hob), m['soot'], smooth=True)
# дверца топки и поддувала: рамка, дверца, ручка-вертушок, петли
fd = []
for (cx, cz, w, h) in ((SX - 0.3, 0.45, 0.34, 0.26), (SX - 0.3, 0.2, 0.28, 0.12)):
    fd.append(K.box((w + 0.06, 0.02, h + 0.06), (cx, FY - 0.01, cz), r=0.006))              # рамка
    fd.append(K.box((w, 0.03, h), (cx, FY - 0.03, cz), r=0.008))                            # дверца
    fd.append(K.cyl((cx + w / 2 - 0.05, FY - 0.045, cz), (cx + w / 2 - 0.05, FY - 0.08, cz), 0.012))
    fd.append(K.box((0.07, 0.015, 0.02), (cx + w / 2 - 0.05, FY - 0.085, cz)))
    for dz in (-h / 3, h / 3):
        fd.append(K.box((0.08, 0.012, 0.03), (cx - w / 2 + 0.02, FY - 0.05, cz + dz)))
for i in range(4):                                 # прорези поддувала
    fd.append(K.box((0.035, 0.01, 0.06), (SX - 0.38 + i * 0.055, FY - 0.048, 0.2)))
B.add('firedoor', K.merge(*fd), m['soot'], smooth=True)
# латунная заслонка-вьюшка сбоку трубы, полотенце на перекладине вдоль плиты
B.add('rail', K.merge(K.cyl((SX - SW / 2 + 0.1, FY - 0.09, SH - 0.12), (SX + SW / 2 - 0.1, FY - 0.09, SH - 0.12), 0.012),
                      *[K.box((0.02, 0.1, 0.02), (x, FY - 0.05, SH - 0.12))
                        for x in (SX - SW / 2 + 0.12, SX + SW / 2 - 0.12)]), m['steel_l'], smooth=True)
tw = geo.bm_roundbox((0.3, 0.02, 0.36), 0.008, 2, cuts=(3, 0, 4))
for v in tw.verts:                                 # мягкая складка
    v.co.y += 0.012 * math.sin(v.co.x * 18) - 0.01 * (0.18 - v.co.z)
geo.move(tw, Vector((SX + 0.15, FY - 0.1, SH - 0.27)))
B.add('towel', tw, m['cloth'], smooth=True)
# труба: кирпич, побелён до половины, карниз из выступающих рядов
CHX, CHY = SX + 0.48, SY + 0.22
CH_TOP = 3.3
B.add('chimney', K.box((0.38, 0.38, CH_TOP - SH), (CHX, CHY, SH + (CH_TOP - SH) / 2), r=0.01), m['brick'])
B.add('chimney_lime', K.box((0.4, 0.4, 0.9), (CHX, CHY, SH + 0.45), r=0.01), m['lime'])
crn = []
for k, (z, w) in enumerate(((CH_TOP - 0.2, 0.46), (CH_TOP - 0.12, 0.5), (CH_TOP - 0.04, 0.44))):
    crn.append(K.box((w, w, 0.075), (CHX, CHY, z), r=0.008))
B.add('chimney_crown', K.merge(*crn), m['brick'])
cone = geo.bm_lathe([(0.0, 0.2), (0.33, 0.0), (0.33, -0.015), (0.0, 0.18)], seg=64)
geo.move(cone, Vector((CHX, CHY, CH_TOP + 0.21)))
cap = [cone]
cap += [K.beam((CHX + dx, CHY + dy, CH_TOP), (CHX + dx, CHY + dy, CH_TOP + 0.21), 0.025)
        for dx in (-0.15, 0.15) for dy in (-0.15, 0.15)]
B.add('chimney_cap', K.merge(*cap), m['corr'], smooth=True)
# котёл и крышка
pot = geo.bm_lathe([(0.0, 0.0), (0.2, 0.0), (0.27, 0.07), (0.28, 0.3), (0.3, 0.335), (0.0, 0.335)], seg=64)
geo.move(pot, Vector((PX, PY, SH + 0.055)))
ears = [K.tube([(PX + sx * 0.27, PY - 0.06, SH + 0.32), (PX + sx * 0.35, PY - 0.04, SH + 0.31),
                (PX + sx * 0.35, PY + 0.04, SH + 0.31), (PX + sx * 0.27, PY + 0.06, SH + 0.32)], 0.013)
        for sx in (-1, 1)]
B.add('pot', K.merge(pot, *ears), m['soot'], smooth=True)
B.node('pot_lid', (PX, PY, SH + 0.39))
lid = geo.bm_lathe([(0.0, 0.1), (0.04, 0.1), (0.025, 0.055), (0.26, 0.015), (0.3, 0.0), (0.0, 0.0)], seg=64)
geo.move(lid, Vector((PX, PY, SH + 0.39)))
B.add('pot_lid', lid, m['steel'], 'pot_lid', smooth=True)
# чайник
kettle = geo.bm_lathe([(0.0, 0.0), (0.13, 0.0), (0.155, 0.07), (0.13, 0.17), (0.06, 0.22), (0.045, 0.25),
                       (0.0, 0.26)], seg=64)
geo.move(kettle, Vector((KX, KY, SH + 0.05)))
spout = K.tube([(KX - 0.1, KY, SH + 0.1), (KX - 0.19, KY, SH + 0.17), (KX - 0.25, KY, SH + 0.25)], 0.022)
B.add('kettle', K.merge(kettle, spout), m['enamel_b'], smooth=True)
B.add('kettle_handle', K.tube([(KX, KY - 0.1, SH + 0.24), (KX, KY - 0.07, SH + 0.36), (KX, KY + 0.07, SH + 0.36),
                               (KX, KY + 0.1, SH + 0.24)], 0.011), m['soot'], smooth=True)
# половник на крючке у правого торца плиты
B.add('hook', K.merge(K.beam((SX + SW / 2 + 0.01, SY - 0.2, SH - 0.05), (SX + SW / 2 + 0.07, SY - 0.2, SH - 0.05),
                             0.02)), m['steel'])
LX, LY, LZ = SX + SW / 2 + 0.06, SY - 0.2, SH - 0.06
B.node('ladle', (LX, LY, LZ))
bowl = geo.bm_lathe([(0.0, 0.0), (0.06, 0.02), (0.07, 0.06), (0.058, 0.04), (0.0, 0.015)], seg=64)
geo.move(bowl, Vector((LX + 0.03, LY, LZ - 0.46)))
B.add('ladle', K.merge(K.tube([(LX, LY, LZ + 0.02), (LX + 0.02, LY, LZ - 0.02), (LX + 0.03, LY, LZ - 0.4)], 0.011),
                       bowl), m['steel_l'], 'ladle', smooth=True)
# поленница у топки
logs = []
for i, (dx, z) in enumerate(((-0.15, 0), (0.0, 0), (0.15, 0), (-0.075, 0.13), (0.075, 0.13))):
    logs.append(K.log((SX - 1.2 + dx, SY - 0.42, 0.075 + z), (SX - 1.2 + dx + rnd.uniform(-0.04, 0.04), SY + 0.38,
                                                              0.075 + z), 0.072, seed=40 + i))
B.add('firewood', K.merge(*logs), [m['bark'], m['endgrain']], smooth=True)
B.add('kindling', K.merge(*[K.box((0.05, 0.62, 0.04), (SX - 1.2 + dx, SY, 0.33), rot=(0, 15 * dx, 3 * i))
                            for i, dx in enumerate((-0.06, 0.0, 0.06))]), m['endgrain'])

# ---------- стол из двери ----------
TX, TY, TZ = 1.2, -0.42, 0.82
tr = []
for x in (TX - 0.75, TX + 0.75):
    tr.append(K.beam((x, TY - 0.32, 0), (x, TY, TZ - 0.04), 0.06, r=0.006))
    tr.append(K.beam((x, TY + 0.32, 0), (x, TY, TZ - 0.04), 0.06, r=0.006))
    tr.append(K.beam((x, TY, TZ - 0.055), (x, TY, TZ - 0.055), 0.07, 0.07, ext=0.3, r=0.006))
    tr.append(K.beam((x, TY - 0.2, 0.3), (x, TY + 0.2, 0.3), 0.03, 0.08, r=0.004))     # распорка
tr.append(K.beam((TX - 0.75, TY, 0.3), (TX + 0.75, TY, 0.3), 0.04, 0.06, r=0.005))      # продольная
B.add('trestles', K.merge(*tr), m['old'])
B.add('door_top', K.box((2.0, 0.8, 0.045), (TX, TY, TZ), r=0.008), m['door'])
# филёнки двери: обвязка и две филёнки
pn = []
for (cx, w) in ((TX - 0.45, 0.8), (TX + 0.45, 0.8)):
    for (dy, ww, hh) in ((-0.27, w, 0.05), (0.27, w, 0.05)):
        pn.append(K.box((ww, hh, 0.014), (cx, TY + dy, TZ + 0.029)))
    for dx in (-w / 2 + 0.025, w / 2 - 0.025):
        pn.append(K.box((0.05, 0.49, 0.014), (cx + dx, TY, TZ + 0.029)))
B.add('door_panels', K.merge(*pn), m['door'])
B.add('door_bits', K.merge(K.box((0.26, 0.06, 0.012), (TX - 0.45, TY - 0.13, TZ + 0.03), r=0.004),   # почтовая щель
                           K.box((0.2, 0.02, 0.014), (TX - 0.45, TY - 0.13, TZ + 0.034)),
                           K.cyl((TX + 0.88, TY - 0.3, TZ + 0.02), (TX + 0.88, TY - 0.3, TZ + 0.075), 0.022),  # ручка
                           K.box((0.05, 0.14, 0.008), (TX + 0.88, TY - 0.3, TZ + 0.026), r=0.003),
                           *[K.box((0.1, 0.07, 0.008), (TX - 0.96, TY + dy, TZ + 0.026))   # петли
                             for dy in (-0.25, 0.25)]), m['steel_l'], smooth=True)
B.add('door_number', K.box((0.14, 0.1, 0.008), (TX - 0.45, TY + 0.12, TZ + 0.03), r=0.003), m['enamel'])
# на столе: доска с ножом, миска с картошкой
B.add('board', K.box((0.45, 0.28, 0.03), (TX + 0.3, TY - 0.05, TZ + 0.04), r=0.006, rot=(0, 0, 8)), m['plank'])
B.add('knife', K.merge(K.box((0.18, 0.035, 0.006), (TX + 0.33, TY - 0.08, TZ + 0.06), rot=(0, 0, 20)),
                       K.box((0.1, 0.025, 0.02), (TX + 0.19, TY - 0.13, TZ + 0.065), r=0.006, rot=(0, 0, 20))),
      [m['steel_l']])
CRX, CRY = TX - 0.2, TY + 0.1
cr = [K.box((0.42, 0.012, 0.12), (CRX, CRY + sy * 0.15, TZ + 0.085)) for sy in (-1, 1)]
cr += [K.box((0.012, 0.3, 0.12), (CRX + sx * 0.205, CRY, TZ + 0.085)) for sx in (-1, 1)]
cr += [K.box((0.42, 0.3, 0.012), (CRX, CRY, TZ + 0.03))]
B.add('crate', K.merge(*cr), m['plank'])
pt = []
for i, (dx, dy, dz) in enumerate(((0.0, 0.0, 0.08), (0.07, 0.03, 0.08), (-0.07, 0.04, 0.08), (0.02, -0.05, 0.085),
                                  (-0.06, -0.05, 0.08), (0.04, 0.05, 0.12))):
    p = geo.bm_ico(0.045, 2)
    IT.xf(p, Matrix.Diagonal((1.25, 0.95, 0.85, 1.0)) @ Matrix.Rotation(i * 1.3, 4, 'Z'))
    geo.move(p, Vector((CRX + dx * 1.6, CRY + dy * 1.4, TZ + dz)))
    pt.append(p)
B.add('potatoes', K.merge(*pt), m['potato'], smooth=True)

# ---------- полка с банками (out_shelf) ----------
HX, HY = 1.2, 1.1
sh = [K.beam((HX + dx, HY + dy, 0), (HX + dx, HY + dy, 1.8), 0.06, r=0.006) for dx in (-0.85, 0.85) for dy in (-0.13, 0.13)]
for z in (0.62, 1.17, 1.72):                       # бруски-полкодержатели
    for dx in (-0.85, 0.85):
        sh.append(K.beam((HX + dx, HY - 0.16, z - 0.04), (HX + dx, HY + 0.16, z - 0.04), 0.07, 0.04, r=0.005))
sh.append(K.beam((HX - 0.85, HY + 0.14, 0.3), (HX + 0.85, HY + 0.14, 1.5), 0.025, 0.06, r=0.004))   # раскос сзади
B.add('shelf_posts', K.merge(*sh), m['dark'])
B.add('shelf_boards', K.merge(*[K.box((1.85, 0.36, 0.035), (HX, HY, z), r=0.006) for z in (0.62, 1.17, 1.72)]),
      m['plank'])
jars = []
for i in range(3):
    h = 0.15 + 0.03 * (i % 2)
    bm = geo.bm_lathe([(0.0, 0.0), (0.065, 0.0), (0.065, h - 0.03), (0.045, h - 0.01), (0.05, h + 0.02),
                       (0.0, h + 0.02)], seg=64, mats=[0, 0, 0, 1, 1])
    geo.move(bm, Vector((HX - 0.7 + i * 0.16, HY - 0.03, 1.19)))
    jars.append(bm)
B.add('jars', K.merge(*jars), [m['glass'], m['copper']], smooth=True)
pans = []
for i, (x, r) in enumerate(((HX + 0.3, 0.15), (HX + 0.66, 0.11))):
    pans.append(lathe_at([(0.0, 0.0), (r, 0.0), (r, 0.15), (r + 0.012, 0.16), (r * 0.5, 0.17), (0.02, 0.19),
                          (0.0, 0.19)], (x, HY - 0.02, 1.19)))
pans.append(K.merge(*[K.cyl((HX + 0.3 + sx * 0.15, HY - 0.02, 1.3), (HX + 0.3 + sx * 0.2, HY - 0.02, 1.3), 0.012)
                      for sx in (-1, 1)]))
B.add('pans', K.merge(*pans), m['enamel_b'], smooth=True)
B.node('out_shelf', (HX - 0.3, HY - 0.05, 0.64))

# ---------- пустышки ----------
B.empty('worker_spot', (PX + 0.05, FY - 0.45, 0), K.FACE_N)
B.empty('use', (SX + 0.25, FY - 0.5, 0), K.FACE_N)
B.empty('steam', (PX, PY, SH + 0.5))
B.empty('smoke', (CHX, CHY, CH_TOP + 0.4))
B.empty('bubble', (0.0, 0.2, 3.9))
B.empty('ready', (TX, TY - 0.2, 2.2))
for i in range(3):
    B.empty('out_shelf_%d' % (i + 1), (HX - 0.6 + i * 0.3, HY - 0.05, 0.64))

B.save(os.path.join(HERE, 'kitchen.blend'))

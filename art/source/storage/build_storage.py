# Склад — storage (Каталог 2.1, ТЗ 4.2 / 7.3): дощатый сарай на каменных столбиках, двускатная крыша из рубероида
# с прижимными рейками, двустворчатая дверь в выцветшей сиреневой краске на фронтоне (фасад — юг, −Y).
# Запоминающаяся деталь: слева от двери прибита старая синяя табличка с номером дома «14», на правой створке мелом —
# счёт «палочками». У восточной стены — out_stack (3 ступени: ящики с добычей).
# Площадка по ТЗ 4 × 4 м → 3 × 3 клетки (4,5 × 4,5 м). Высота 3,2 м (конёк).
# Тона: выгоревшие доски / тёмные щели, столбики, рубероид / сиреневые двери (акцент).
# Внутри за дверью — неглубокая ниша с полом и мешками (видна, когда створки распахнуты), не чёрная.
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq), фаски в 2 сегмента, рисунок фактур ярче; бочка для дождевой
# воды с обручами под водостоком у западного угла, жестяной желоб и труба, фонарь-«колокол» на кронштейне над дверью,
# заколоченное окошко на западной стене, нащельники на углах, лопата у стены; бюджет 4–9 тыс.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/storage/build_storage.py                                   (→ storage.blend)
#   $T/brun.sh -f art/source/storage/storage.blend art/source/storage/export_storage.py   (→ art/export/storage.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/storage.glb cells=3x3 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/storage.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo, shelter as SH

K.reset()
K.hq()
K.PAL['lilac'] = ('paint_blue_chipped', '#9C82BE', 0.12, 0.7, dict(under='#C2AC86', fade='#B4A0CE',
                                                                     peel=dict(thr=0.63, scale=1.5, col='#B49C78')), {})
K.PAL['ruberoid'] = ('rubber_black', '#45423F', 0.35, 1.0, dict(under='#36332F', fade='#5A5752'), {})
K.PAL['chalk'] = ('plaster_limewash', '#ECEAE2', 0.1, 0.4, dict(under='#D8D6CE', fade='#F4F2EC'), {})
B = K.Building('storage', cells=(3, 3))
K.PAL['cloth'] = ('linen_weave', '#C9BC9C', 0.2, 0.4, dict(under='#A89C80', fade='#D6CCB0'), dict(bump=0.4, contrast=1.1))
m = K.mats('plank_v', 'dark', 'stone', 'ruberoid', 'old', 'old_h', 'lilac', 'steel', 'blue', 'cloth', 'chalk',
           'plank', 'enamel', 'rust', 'corr', 'glass')
rnd = random.Random(14)
B.node('Details')

XW = 1.45                  # полуширина сарая
Y0, Y1 = -1.15, 1.45       # перёд и зад стен
ZF = 0.38                  # пол
ZE = 2.3                   # карниз
ZR = 3.12                  # конёк (крыша сверху — 3,2)
DX = 0.75                  # полуширина дверного проёма
ZD = 2.3                   # верх проёма
T = 0.035                  # толщина доски
slope = (ZR - ZE) / XW


def top_at(x):
    return ZE + (XW - abs(x)) * slope


# ---------- столбики, обвязка, пол ----------
piers = []
for x in (-XW + 0.12, 0.0, XW - 0.12):
    for y in (Y0 + 0.12, (Y0 + Y1) / 2, Y1 - 0.12):
        piers.append(K.box((0.34 + rnd.uniform(-0.03, 0.03), 0.32, 0.34), (x, y, 0.15), r=0.05,
                           rot=(0, 0, rnd.uniform(-10, 10))))
B.add('piers', K.merge(*piers), m['stone'])
B.add('sill', K.merge(K.beam((-XW, Y0 + 0.06, ZF - 0.06), (XW, Y0 + 0.06, ZF - 0.06), 0.12, 0.12),
                      K.beam((-XW, Y1 - 0.06, ZF - 0.06), (XW, Y1 - 0.06, ZF - 0.06), 0.12, 0.12),
                      K.beam((-XW + 0.06, Y0, ZF - 0.06), (-XW + 0.06, Y1, ZF - 0.06), 0.12, 0.12),
                      K.beam((XW - 0.06, Y0, ZF - 0.06), (XW - 0.06, Y1, ZF - 0.06), 0.12, 0.12)), m['dark'])
B.add('floor', K.box((2 * DX + 0.1, 0.5, 0.04), (0, Y0 + 0.25, ZF + 0.0)), m['plank'])

# ---------- сердцевина (за щелями досок) и ниша за дверью ----------
NY = Y0 + 0.48             # задняя стенка ниши
core = K.merge(K.box((2 * XW - 0.1, Y1 - NY - 0.05, ZE - ZF), (0, (NY + Y1 - 0.05) / 2, (ZE + ZF) / 2)),
               K.box((XW - DX - 0.05, NY - Y0 - 0.05, ZE - ZF), (-(XW + DX) / 2 + 0.025, (Y0 + 0.05 + NY) / 2, (ZE + ZF) / 2)),
               K.box((XW - DX - 0.05, NY - Y0 - 0.05, ZE - ZF), ((XW + DX) / 2 - 0.025, (Y0 + 0.05 + NY) / 2, (ZE + ZF) / 2)),
               K.box((2 * DX + 0.1, NY - Y0 - 0.05, ZE + 0.2 - ZD), (0, (Y0 + 0.05 + NY) / 2, ZD + (ZE + 0.2 - ZD) / 2)))
B.add('core', core, m['dark'])
# мешки в нише
sacks = []
for k, (x, y, s) in enumerate(((-0.35, NY - 0.2, 1.0), (0.05, NY - 0.18, 1.1), (0.4, NY - 0.22, 0.9),
                                (-0.15, NY - 0.2, 0.85))):
    z = ZF + 0.22 * s if k < 3 else ZF + 0.62
    bm = geo.bm_ico(0.24 * s, sub=2, squash=1.0)
    bm.transform(Matrix.Diagonal((1.0, 0.75, 1.15, 1.0)))
    geo.move(bm, Vector((x, y, z)))
    sacks.append(bm)
B.add('sacks', K.merge(*sacks), m['cloth'], smooth=True)

# ---------- стены из вертикальных досок ----------
def boards(x0, x1, y, face, door=False, along='X'):
    out = []
    n = max(1, int(round((x1 - x0) / 0.2)))
    w = (x1 - x0) / n
    for i in range(n):
        c = x0 + w * (i + 0.5)
        ww = w - 0.014 + rnd.uniform(-0.006, 0.004)
        z0 = ZF - 0.1
        if along == 'X':
            if door and abs(c) < DX:
                z0 = ZD
            z1 = top_at(c) - 0.02 if face else ZE
            if z1 - z0 < 0.05:
                continue
            out.append(K.box((ww, T, z1 - z0 + rnd.uniform(-0.03, 0.0)), (c, y, (z0 + z1) / 2)))
        else:
            out.append(K.box((T, ww, ZE - z0 + rnd.uniform(-0.03, 0.0)), (y, c, (z0 + ZE) / 2)))
    return out


wf = boards(-XW, XW, Y0 + T / 2, True, door=True)
B.add('wall_front', K.merge(*wf), m['plank_v'])
B.add('wall_back', K.merge(*boards(-XW, XW, Y1 - T / 2, True)), m['plank_v'])
B.add('wall_east', K.merge(*boards(Y0 + T, Y1 - T, XW - T / 2, False, along='Y')), m['plank_v'])
B.add('wall_west', K.merge(*boards(Y0 + T, Y1 - T, -XW + T / 2, False, along='Y')), m['plank_v'])
# фронтоны — сердцевина треугольником за досками
for y, nm in ((Y0 + T + 0.02, 'gable_core_f'), (Y1 - T - 0.02, 'gable_core_b')):
    B.add(nm, SH.bm_prism([(-XW + 0.03, ZE), (XW - 0.03, ZE), (0, ZR - 0.03)], 0.04, y + 0.02), m['dark'])
# угловые стойки и дверная коробка
B.add('frame', K.merge(*[K.beam((sx * (XW + 0.005), sy, ZF - 0.12), (sx * (XW + 0.005), sy, ZE), 0.09, 0.09)
                         for sx in (-1, 1) for sy in (Y0 - 0.0, Y1)],
                       K.beam((-DX - 0.05, Y0 - 0.02, ZF), (-DX - 0.05, Y0 - 0.02, ZD + 0.08), 0.08, 0.06),
                       K.beam((DX + 0.05, Y0 - 0.02, ZF), (DX + 0.05, Y0 - 0.02, ZD + 0.08), 0.08, 0.06),
                       K.beam((-DX - 0.09, Y0 - 0.02, ZD + 0.06), (DX + 0.09, Y0 - 0.02, ZD + 0.06), 0.08, 0.06)),
      m['old'])

# ---------- крыша: два ската рубероида, ветровые доски, прижимные рейки ----------
OV, OF = 0.28, 0.3          # свес вбок и вперёд/назад
L = math.hypot(XW + OV, (XW + OV) * slope)
roof = []
for s in (-1, 1):
    a = math.atan(slope)
    xm = s * (XW + OV) / 2
    zm = ZR + 0.06 - (XW + OV) / 2 * slope
    roof.append(K.box((L + 0.02, Y1 - Y0 + 2 * OF, 0.06), (xm, (Y0 + Y1) / 2, zm), rot=(0, math.degrees(a) * s, 0)))
B.add('roof', K.merge(*roof), m['ruberoid'])
B.add('ridge', K.box((0.22, Y1 - Y0 + 2 * OF + 0.02, 0.05), (0, (Y0 + Y1) / 2, ZR + 0.1), r=0.01), m['ruberoid'])
barge = []
for y in (Y0 - OF, Y1 + OF):
    for s in (-1, 1):
        barge.append(K.beam((0, y, ZR + 0.1), (s * (XW + OV + 0.02), y, ZR + 0.1 - (XW + OV + 0.02) * slope),
                            0.04, 0.2, up=(0, 0, 1)))
B.add('barge', K.merge(*barge), m['old_h'])
laths = []
for s in (-1, 1):
    for y in [Y0 - OF + 0.12 + k * (Y1 - Y0 + 2 * OF - 0.24) / 4 for k in range(5)]:
        laths.append(K.beam((s * 0.1, y, ZR + 0.108 - 0.1 * slope), (s * (XW + OV), y, ZR + 0.108 - (XW + OV) * slope),
                            0.05, 0.025))
B.add('laths', K.merge(*laths), m['old'], 'Details')

# ---------- створки: шарниры на внешних краях проёма, открываются наружу ----------
DZ0, DZ1 = ZF + 0.02, ZD - 0.02
DY = Y0 - 0.04
for side, nd in ((-1, 'door_l'), (1, 'door_r')):
    hx_ = side * DX
    B.node(nd, (hx_, DY, DZ0))
    w = DX - 0.01
    bd = []
    for i in range(4):
        c = hx_ - side * (w / 4) * (i + 0.5)
        bd.append(K.box((w / 4 - 0.012, 0.035, DZ1 - DZ0 - rnd.uniform(0, 0.02)), (c, DY, (DZ0 + DZ1) / 2)))
    cx = hx_ - side * w / 2
    # Z-обвязка: две планки и раскос
    bd.append(K.box((w - 0.04, 0.03, 0.12), (cx, DY - 0.03, DZ0 + 0.3)))
    bd.append(K.box((w - 0.04, 0.03, 0.12), (cx, DY - 0.03, DZ1 - 0.3)))
    bd.append(K.beam((hx_ - side * 0.06, DY - 0.03, DZ0 + 0.35), (hx_ - side * (w - 0.06), DY - 0.03, DZ1 - 0.35),
                     0.1, 0.03, up=(0, -1, 0)))
    B.add(nd, K.merge(*bd), m['lilac'], nd)
    hin = []
    for z in (DZ0 + 0.3, DZ1 - 0.3):
        hin.append(K.box((0.34, 0.02, 0.05), (hx_ - side * 0.15, DY - 0.055, z)))
    B.add(nd + '_hinges', K.merge(*hin), m['steel'], nd)
# пробой с открытым замком — на левой створке, ручка-скоба на правой
B.add('hasp', K.merge(K.box((0.16, 0.02, 0.05), (-0.1, DY - 0.06, 1.25)),
                      K.box((0.06, 0.04, 0.08), (-0.05, DY - 0.08, 1.15))), m['steel'], 'door_l')
B.add('handle', K.tube([(0.1, DY - 0.03, 1.38), (0.1, DY - 0.09, 1.36), (0.1, DY - 0.09, 1.14), (0.1, DY - 0.03, 1.12)],
                       0.014), m['steel'], 'door_r', smooth=True)
# счёт палочками мелом на правой створке (плоско, 2 мм над краской)
ch = []
for k in range(4):
    ch.append(K.box((0.025, 0.004, 0.2), (0.3 + k * 0.055, DY - 0.019, 1.62)))
ch.append(K.box((0.025, 0.004, 0.27), (0.38, DY - 0.02, 1.62), rot=(0, 55, 0)))
for k in range(2):
    ch.append(K.box((0.025, 0.004, 0.2), (0.3 + k * 0.055, DY - 0.019, 1.36)))
B.add('chalk', K.merge(*ch), m['chalk'], 'door_r')

# ---------- табличка с номером дома на стене слева от двери ----------
PZ = 1.95
PXO = -1.1
B.add('plate', K.box((0.44, 0.03, 0.26), (PXO, Y0 - 0.03, PZ), r=0.01, rot=(0, -3, 0)), m['blue'], 'Details')
dg = []
SEG = {'1': [(0.04, 0, 0.004, 0.16)], '4': [(-0.035, 0.04, 0.004, 0.09), (0.03, 0, 0.004, 0.16),
                                             (0.0, -0.005, 0.09, 0.004)]}
for ch_, ox in (('1', -0.11), ('4', 0.06)):
    for (dx, dz, w, h) in SEG[ch_]:
        dg.append(K.box((max(w, 0.026), 0.008, max(h, 0.026)), (PXO + ox + dx, Y0 - 0.05, PZ + dz), rot=(0, -3, 0)))
dg.append(K.box((0.4, 0.006, 0.014), (PXO, Y0 - 0.048, PZ + 0.105), rot=(0, -3, 0)))
dg.append(K.box((0.4, 0.006, 0.014), (PXO, Y0 - 0.048, PZ - 0.105), rot=(0, -3, 0)))
B.add('plate_digits', K.merge(*dg), m['enamel'], 'Details')

# ---------- бочка для дождевой воды, желоб и водосточная труба (западный угол спереди) ----------
RBX, RBY = -XW - 0.42, Y0 + 0.4
rb = geo.bm_lathe([(0.0, 0.0), (0.28, 0.0), (0.31, 0.2), (0.32, 0.42), (0.31, 0.64), (0.28, 0.84), (0.25, 0.84),
                   (0.25, 0.78), (0.0, 0.78)], seg=64)
geo.move(rb, Vector((RBX, RBY, 0)))
B.add('rain_barrel', rb, m['plank_v'], smooth=True)
B.add('barrel_hoops', K.merge(*[K.disc((RBX, RBY, z), r, 0.035, 'Z') for z, r in ((0.16, 0.312), (0.66, 0.308))]),
      m['rust'], smooth=True)
B.add('barrel_water', K.disc((RBX, RBY, 0.77), 0.25, 0.01, 'Z'), m['glass'], smooth=True)
gy0, gy1 = Y0 - OF + 0.02, Y1 + OF - 0.02
gz = ZE - OV * slope - 0.06
B.add('gutter', K.merge(K.cyl((-XW - OV + 0.02, gy0, gz), (-XW - OV + 0.02, gy1, gz), 0.055),
                        K.tube([(-XW - OV + 0.02, Y0 - 0.15, gz), (-XW - 0.3, Y0 - 0.05, gz - 0.25),
                                (RBX + 0.06, RBY - 0.05, 1.3), (RBX + 0.06, RBY - 0.05, 0.92)], 0.045),
                        *[K.box((0.03, 0.02, 0.12), (-XW - OV + 0.07, y, gz + 0.06)) for y in (Y0, 0.15, Y1)]),
      m['corr'], smooth=True)
# фонарь-«колокол» на кронштейне над дверью
B.add('lamp_arm', K.merge(K.tube([(0.0, Y0 - 0.02, ZD + 0.35), (0.0, Y0 - 0.3, ZD + 0.42), (0.0, Y0 - 0.42, ZD + 0.36)],
                                 0.014), K.box((0.1, 0.03, 0.14), (0.0, Y0 - 0.03, ZD + 0.35), r=0.008)), m['steel'],
      smooth=True)
shade = geo.bm_lathe([(0.0, 0.1), (0.04, 0.1), (0.07, 0.05), (0.15, -0.02), (0.15, -0.03), (0.0, -0.01)], seg=64)
geo.move(shade, Vector((0.0, Y0 - 0.42, ZD + 0.24)))
B.add('lamp_shade', shade, m['enamel'], smooth=True)
# заколоченное окошко на западной стене: рама, стекло и две доски крест-накрест
WY, WZ = 0.15, 1.45
B.add('window', K.merge(K.box((0.04, 0.62, 0.52), (-XW - 0.02, WY, WZ), r=0.006)), m['old'])
B.add('window_glass', K.box((0.02, 0.5, 0.4), (-XW - 0.035, WY, WZ)), m['glass'])
B.add('window_boards', K.merge(*[K.box((0.03, 0.78, 0.11), (-XW - 0.06, WY, WZ), r=0.006, rot=(a, 0, 0))
                                 for a in (32, -32)]), m['plank'])
# лопата у западной стены
B.add('shovel', K.merge(K.cyl((-XW - 0.1, Y1 - 0.3, 0.3), (-XW - 0.06, Y1 - 0.42, 1.35), 0.018),
                        K.box((0.12, 0.03, 0.03), (-XW - 0.06, Y1 - 0.42, 1.37), r=0.008)), m['dark'], smooth=True)
B.add('shovel_blade', K.box((0.025, 0.24, 0.3), (-XW - 0.11, Y1 - 0.27, 0.17), r=0.01, rot=(-8, 0, 0)), m['steel'])

# камень-ступенька перед дверью
B.add('step', K.box((0.9, 0.42, 0.16), (0.0, Y0 - 0.32, 0.08), r=0.05, rot=(0, 0, 3)), m['stone'])

# ---------- out_stack: ящики с добычей у восточной стены ----------
OX = 1.9
B.node('out_stack', (OX, -0.3, 0.0))


def crate(c, s, rz):
    out = [K.box((s, s, s * 0.82), (c[0], c[1], c[2] + s * 0.41), rot=(0, 0, rz))]
    return K.merge(*out)


def crate_frame(c, s, rz):
    out = []
    M = Matrix.Translation(c) @ Matrix.Rotation(math.radians(rz), 4, 'Z')
    for z in (0.04, s * 0.82 - 0.04):
        for sy in (-1, 1):
            out.append(IT.xf(K.box((s + 0.02, 0.05, 0.07), (0, sy * (s / 2 - 0.02), z)), M))
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(IT.xf(K.box((0.05, 0.05, s * 0.82), (sx * (s / 2 - 0.02), sy * (s / 2 - 0.02), s * 0.41)), M))
    return K.merge(*out)


STK = (((OX, -0.62, 0.0), 0.5, 4), ((OX - 0.02, 0.0, 0.0), 0.48, -3), ((OX + 0.01, -0.6, 0.41), 0.44, 9))
for s, (c, sz, rz) in enumerate(STK):
    nd = 'out_stack_%d' % (s + 1)
    B.node(nd, c, parent='out_stack')
    B.add(nd, crate(Vector(c), sz, rz), m['plank'], nd)
    B.add(nd + '_frame', crate_frame(Vector(c), sz, rz), m['dark'], nd)

# ---------- пустышки ----------
B.empty('use', (0.0, -1.85, 0.0), K.FACE_N)
B.empty('bubble', (0.0, -0.3, 3.7))
B.empty('ready', (OX, -0.3, 1.4))

B.save(os.path.join(HERE, 'storage.blend'))

# Копёр шахты ур. 2 — mine_headframe_2 (Каталог 2.6; уровень шахтёра 2, эпоха «крепко»): стальной решётчатый копёр.
# Узнаётся по профилю настоящего копра: клёпаная башня-ферма из уголка над стволом, наверху шкив с площадкой и
# перилами, от верха на восток — два подкоса-«укосины», между ними будка электролебёдки. Канат с барабана идёт
# через крышу будки на шкив и вниз в ствол, на нём жёлтая бадья с рудой. Нижний пояс фасада и восточной стороны
# открыт (портал с подкосами) — бадью видно с игровой камеры. Будка — тёмный профлист, проём с юга: в нём крутится
# барабан; на восточной стене — знак «высокое напряжение», жалюзи. Устье — бетонный оголовок с жёлто-чёрной каймой,
# внутри стенки уходят в черноту (ям ниже нуля не делаем).
# Ферма прямоугольная: 2,6 × 1,14 м внизу, 1,24 × 0,8 м наверху (передний угол не на линии взгляда камеры на ствол).
# Размер ≈ 4,3 × 3,4 м в плане с подкосами, высота 7,0 м; площадка 3 × 3 клетки (4,5 × 4,5 м). Фасад — юг (−Y).
# Тона: светлая сталь / тёмная будка / жёлтая бадья (и шкив).
# Фактуры (плитки Gemini): ферма — tin_plate в своём кадре каждого бруса (прокат идёт вдоль бруса, mine_kit.beams,
# leg_angle), ржавчина — только в узлах и у пяток; площадка и рама будки — steel_millscale; стены будки —
# steel_millscale вдоль рёбер; крыша — tin_plate; оголовок и башмаки — concrete_poured; канат — steel_knurled
# цилиндрически; бадья и шкив — paint_khaki_chipped (перекрашена в жёлтый); руда — stone_flint / ore_iron_rock /
# ore_copper_rock / coal_facets.
# Подвижное: sheave и winch — вращение вокруг СВОЕЙ оси X (как у ур. 1; узлы повёрнуты на 90°: своя X = Y модели),
# bucket (ход по Z, точка — в дужке), rope (канат от шкива к бадье — точка вверху; игра тянет его по Z).
# Пустышки use, bubble, ready, out_pile.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/mine_headframe_2/build_mine_headframe_2.py        (→ mine_headframe_2.blend)
#   art/source/lib/brun.sh art/source/mine_headframe_2/export_mine_headframe_2.py       (→ art/export/mine_headframe_2.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/mine_headframe_2.glb cells=3x3 out=/private/tmp/claude-501/s/066565979106/scratchpad/bD/shots
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/mine_headframe_2.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'mine_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'mine_headframe_1'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo
import mine_kit as MK

K.reset()
K.hq()
K2.install_hq()
B = K.Building('mine_headframe_2', cells=(3, 3))
MK.root_space(B)

# ---------- основные размеры ----------
TX, TY = -0.77, 0.15                   # ось башни = ось ствола
TOPZ = 5.75                            # верх фермы (низ площадки)
B0, B1 = (1.3, 0.57), (0.62, 0.4)      # полуширина фермы (по X, по Y) внизу и наверху: башня шире поперёк камеры —
                                       # передний угол уходит с линии взгляда на ствол, бадья и канат видны в пролёте
SR = 0.5                               # шкив
RG = SR - 0.07 * 0.25
SX, SZ = TX + RG, 6.42                 # ось шкива: канат падает точно по оси ствола
HX, HY, HW, HD, HH = 1.42, TY, 1.15, 1.15, 1.85      # будка
WX, WZ = HX - 0.02, 0.82               # ось барабана
LV = [0.0, 1.95, 3.45, 4.7, TOPZ]      # пояса фермы

# ---------- палитра модели ----------
_ST = dict(under='#C6CACC', fade='#C4C8CB')
K.PAL['truss'] = ('tin_plate', '#B2B5B6', 0.1, 1.1, _ST, dict(along='X', contrast=0.55, bump=0.15))
K.PAL['deck'] = ('steel_millscale', '#53585C', 0.15, 1.0, dict(under='#7E8890', fade='#5C656E'), dict(along='X', contrast=0.3, bump=0.05))
K.PAL['shed'] = ('steel_millscale', '#42484D', 0.18, 1.3, dict(under='#66727C', fade='#4C5358'), dict(along='Z', contrast=0.65, bump=0.1))
K.PAL['roof_s'] = ('tin_plate', '#8E959A', 0.2, 1.3, dict(under='#A6ACB0', fade='#9CA3A8', peel=dict(thr=0.66, scale=1.6, col='#7E5C48', soft=0.04, rim=0.15)),
                   dict(along='Y', contrast=0.8, bump=0.15))
K.PAL['cable_s'] = ('steel_knurled', '#5C6166', 0.2, 0.2, dict(under='#5C6166', fade='#6A7076'), dict(map='cyl', axis='X', length=0.12, turns=1.0, contrast=0.9, bump=0.6))
K.PAL['ore_fe'] = ('ore_iron_rock', '#7A5440', 0.7, 0.35, dict(under='#5E4030', fade='#8A6450'), dict(contrast=1.0))
K.PAL['ore_cu'] = ('ore_copper_rock', '#5E7A6A', 0.7, 0.35, dict(under='#4A6052', fade='#6E8A7A'), dict(contrast=1.0))
K.PAL['stone_g'] = ('stone_flint', '#9A968C', 0.5, 0.5, dict(under='#7E7A72', fade='#AAA69C'), dict(contrast=1.0))
K.PAL['abyss'] = ('wood_dark_oily', '#0D0C0B', 0.1, 0.8, dict(under='#0D0C0B', fade='#0D0C0B'), dict(contrast=0.3, bump=0.0))

m = {}
m['truss'] = K2.mat_x('truss', name='B_truss', dirt=0.35, fade=0.4, extra=MK.rust_at([0.12] + LV[1:4], 0.2))
m['stay'] = K2.mat_x('truss', name='B_stay', dirt=0.35, fade=0.4, extra=MK.rust_at([0.15, 3.0], 0.22))
m['deck'] = MK.add_bump(K2.mat_x('deck', name='B_deck', dirt=0.0, extra=MK.diamond_extra(0.13, 0.6, '#969FA6')), MK.diamond_h(0.13), 1.6)
m['dark'] = K2.mat_x('deck', name='B_dark', extra=K2.sheen('#8E98A2', 0.3, 0.72, 0.97))
sign = MK.warn_sign()
SGN = 0.42
m['shed'] = K2.mat_x('shed', name='B_shed', dirt=0.5)
m['shed_sign'] = K2.mat_x('shed', name='B_shed_sign', dirt=0.1, extra=MK.decal_extra(sign, (HX + HW / 2, HY - 0.36, 0.98), (0, 1, 0), (0, 0, 1), SGN, SGN, (0, 1)))
m['roof'] = K2.mat_x('roof_s', name='B_roof_s', dirt=0.0)
m['conc'] = K2.mat_x('concrete_c', name='B_conc', dirt=0.6)
K.PAL['hz'] = ('paint_khaki_chipped', '#E2AE22', 0.1, 0.7, dict(under='#8E8A80', fade='#E8BC40'), dict(contrast=1.0, bump=0.3))
m['hz_x'] = K2.mat_x('hz', name='B_hz_x', dirt=0.2, fade=0.2, extra=MK.stripes_extra('XZ', 0.3, 0.5, '#232427', 0.95), spec=dict(keep=None, lo=0.05))
m['hz_y'] = K2.mat_x('hz', name='B_hz_y', dirt=0.2, fade=0.2, extra=MK.stripes_extra('YZ', 0.3, 0.5, '#232427', 0.95), spec=dict(keep=None, lo=0.05))
m['lining'] = K2.mat_x('concrete_c', name='B_lining_c', dirt=0.0, extra=MK.depth_extra(0.05, 0.5), spec=dict(keep=None, lo=0.02))
m['abyss'] = K2.mat_x('abyss', name='B_abyss', dirt=0.0, fade=0.0)
m['yellow'] = K2.mat_x('yellow', name='B_yellow', extra=K2.sheen('#FFE7A0', 0.25, 0.75, 0.97), dirt=0.3)
m['iron'] = K2.mat_x('iron_c', name='B_iron_c', extra=K2.sheen('#8A9098', 0.35, 0.72, 0.97))
m['cable'] = K2.mat_x('cable_s', name='B_cable_s', dirt=0.0)
m['rubber'] = K.mat('rubber')
m['stone'] = K2.mat_x('stone_g', name='B_stone_g', dirt=0.2)
m['ore_fe'] = K2.mat_x('ore_fe', name='B_ore_fe', dirt=0.1)
m['ore_cu'] = K2.mat_x('ore_cu', name='B_ore_cu', dirt=0.1)
m['coal'] = K2.mat_x('coal_k', name='B_coal_k', dirt=0.0, fade=0.1, extra=K2.sheen('#9AA0AA', 0.5, 0.6, 0.95), spec=dict(hi=6.0))
m['earth'] = K2.mat_x('earth', name='B_earth', dirt=0.0)


B.node('Details')

# ---------- устье: бетонный оголовок, кайма, черная глубина ----------
CI, CT, CH = 0.4, 0.12, 0.44           # полупроём, толщина стенки, высота
B.add('collar', K.merge(*[K.box((2 * (CI + CT), CT, CH), (TX, TY + s * (CI + CT / 2), CH / 2), r=0.02) for s in (-1, 1)],
                        *[K.box((CT, 2 * CI, CH), (TX + s * (CI + CT / 2), TY, CH / 2)) for s in (-1, 1)]), m['conc'])
for key, bx in (('hz_x', [K.box((2 * (CI + CT) + 0.02, 0.015, 0.12), (TX, TY + s * (CI + CT + 0.003), CH - 0.09)) for s in (-1, 1)]),
                ('hz_y', [K.box((0.015, 2 * (CI + CT) + 0.02, 0.12), (TX + s * (CI + CT + 0.003), TY, CH - 0.09)) for s in (-1, 1)])):
    B.add('collar_' + key, K.merge(*bx), m[key], 'Details')
B.add('shaft_lining', K.merge(*[K.box((2 * CI, 0.02, CH - 0.03), (TX, TY + s * (CI - 0.008), CH / 2)) for s in (-1, 1)],
                              *[K.box((0.02, 2 * CI, CH - 0.03), (TX + s * (CI - 0.008), TY, CH / 2)) for s in (-1, 1)]), m['lining'])
B.add('shaft_dark', K.box((2 * CI, 2 * CI, 0.02), (TX, TY, 0.02)), m['abyss'])

# ---------- ферма: ноги из уголка, пояса, кресты, портал внизу ----------
cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]         # ЮЗ, ЮВ, СВ, СЗ


def hw(z):
    t = z / TOPZ
    return B0[0] + (B1[0] - B0[0]) * t, B0[1] + (B1[1] - B0[1]) * t


def corner(i, z, inset=0.0):
    hx, hy = hw(z)
    return Vector((TX + cs[i][0] * (hx - inset), TY + cs[i][1] * (hy - inset), z))


for i in range(4):
    for k, (za, zb) in enumerate(((0.16, LV[2]), (LV[2], TOPZ))):         # стык двух уголков — под фасонкой
        MK.leg_angle(B, 'leg_%d%d' % (i, k), corner(i, za), corner(i, zb), (-cs[i][0], -cs[i][1]), 0.15, 0.03, m['truss'], seed=i * 2 + k)
specs = []
gus = []
FN = [Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((-1, 0, 0))]      # нормали сторон: Ю, В, С, З
for lv, (a, b) in enumerate(zip(LV[:-1], LV[1:])):
    for i in range(4):                             # сторона i: углы i, i+1
        j = (i + 1) % 4
        n = FN[i]
        o = -n * 0.03                              # решётка — за полкой уголка
        specs.append((tuple(corner(i, b) + o), tuple(corner(j, b) + o), 0.035, 0.11, (0, 0, 1)))     # пояс
        if lv == 0 and i in (0, 1):                # портал: только подкосы в верхних углах — бадью видно
            m0 = (corner(i, b) + corner(j, b)) / 2
            for c_ in (i, j):
                specs.append((tuple(corner(c_, b - 0.45) + o * 1.6), tuple(corner(c_, b).lerp(m0, 0.22) + o * 1.6), 0.03, 0.075, tuple(n)))
            continue
        specs.append((tuple(corner(i, a + (0.2 if lv == 0 else 0.04)) + o), tuple(corner(j, b - 0.04) + o), 0.075, 0.025, tuple(n)))
        specs.append((tuple(corner(j, a + (0.2 if lv == 0 else 0.04)) + o * 2.2), tuple(corner(i, b - 0.04) + o * 2.2), 0.075, 0.025, tuple(n)))
MK.beams(B, 'lattice', specs, m['truss'])
# фасонки в узлах (светлые пластины) и болты — на сторонах, по две на узел
bl = {i: [] for i in range(4)}
for z in LV[1:4]:
    for i in range(4):
        n = FN[i]
        t = (corner((i + 1) % 4, z) - corner(i, z)).normalized()
        for c_, sg in ((i, 1), ((i + 1) % 4, -1)):
            c0 = corner(c_, z) + t * sg * 0.13 + n * 0.008
            size = (0.26, 0.016, 0.26) if abs(n.y) > 0.5 else (0.016, 0.26, 0.26)
            gus.append(K.box(size, tuple(c0)))
            for du, dz in ((-0.07, 0.07), (0.07, 0.07), (-0.07, -0.07), (0.07, -0.07)):
                bl[i].append(tuple(c0 + t * du + Vector((0, 0, dz)) + n * 0.008))
B.add('gussets', K.merge(*gus), m['truss'], 'Details')
B.add('gusset_bolts', K.merge(*[MK.hexbolts(bl[i], FN[i], 0.02, 0.014) for i in (0, 1)]), m['dark'], 'Details')
# башмаки
FTS = [corner(i, 0.0) for i in range(4)]

# ---------- площадка, перила, стойки шкива ----------
DX0, DX1, DYH = TX - 0.7, SX + 0.62, 0.56
DCX = (DX0 + DX1) / 2
B.add('top_deck', K.box((DX1 - DX0, 2 * DYH, 0.05), (DCX, TY, TOPZ + 0.085)), m['deck'])
fr = [((DX0, TY + s * (DYH - 0.04), TOPZ), (DX1, TY + s * (DYH - 0.04), TOPZ), 0.08, 0.13) for s in (-1, 1)]
fr += [((x, TY - DYH + 0.08, TOPZ), (x, TY + DYH - 0.08, TOPZ), 0.08, 0.13) for x in (DX0 + 0.04, DX1 - 0.04)]
MK.beams(B, 'deck_frame', fr, m['dark'])
RZ = TOPZ + 0.11
rl = []
for s in (-1, 1):
    y = TY + s * (DYH - 0.03)
    for x in (DX0 + 0.03, DCX, DX1 - 0.03):
        rl.append(((x, y, RZ), (x, y, RZ + 0.62), 0.04, 0.04))
    rl += [((DX0 + 0.01, y, RZ + z), (DX1 - 0.01, y, RZ + z), 0.04, 0.04) for z in (0.34, 0.64)]
rl += [((DX0 + 0.03, TY - DYH + 0.05, RZ + z), (DX0 + 0.03, TY + DYH - 0.05, RZ + z), 0.04, 0.04) for z in (0.34, 0.64)]
MK.beams(B, 'railing', rl, m['dark'])
st = []
for s in (-1, 1):                                   # А-стойки шкива
    y = TY + s * 0.17
    st += [((SX + d * 0.36, y, RZ), (SX, y, SZ + 0.02), 0.07, 0.07) for d in (-1, 1)]
    st.append(((SX - 0.42, y, RZ + 0.02), (SX + 0.42, y, RZ + 0.02), 0.07, 0.06))
MK.beams(B, 'sheave_stand', st, m['dark'])
B.add('sheave_bearings', K.merge(*[K.box((0.2, 0.1, 0.17), (SX, TY + s * 0.17, SZ), r=0.02) for s in (-1, 1)]), m['dark'])
B.node('sheave', (SX, TY, SZ), (0, 0, 90))
rim, spk = MK.sheave((SX, TY, SZ), SR, 'Y', spokes=6, w=0.12, rim_t=0.07, flange=0.03, spoke_w=0.06)
B.add('sheave_rim', rim, m['yellow'], 'sheave')
B.add('sheave_spokes', spk, m['yellow'], 'sheave')
MK.rod(B, 'sheave_axle', (SX, TY - 0.27, SZ), (SX, TY + 0.27, SZ), 0.035, m['iron'], 'sheave', seg=32)

# ---------- подкосы («укосины») от верха к земле на восток ----------
S0 = [Vector((2.0, TY + s * 0.98, 0.16)) for s in (-1, 1)]
S1 = [Vector((SX + 0.4, TY + s * 0.38, TOPZ - 0.04)) for s in (-1, 1)]
stay = [(tuple(S0[k]), tuple(S1[k]), 0.13, 0.15) for k in (0, 1)]
SO = Vector((0.945, 0, 0.327)) * 0.1                # связи — снаружи подкосов: канат идёт под ними и не задевает
for t in (0.46, 0.72):
    stay.append((tuple(S0[0].lerp(S1[0], t) + SO), tuple(S0[1].lerp(S1[1], t) + SO), 0.05, 0.09))
stay.append((tuple(S0[0].lerp(S1[0], 0.46) + SO), tuple(S0[1].lerp(S1[1], 0.72) + SO), 0.05, 0.03))
stay.append((tuple(S0[1].lerp(S1[1], 0.46) + SO * 1.35), tuple(S0[0].lerp(S1[0], 0.72) + SO * 1.35), 0.05, 0.03))
MK.beams(B, 'backstay', MK.split(stay), m['stay'])
FTS += [Vector((p.x, p.y, 0)) for p in S0]
B.add('footings', K.merge(*[K.box((0.36, 0.36, 0.14), (p.x, p.y, 0.07), r=0.025) for p in FTS]), m['conc'])
B.add('base_plates', K.merge(*[K.box((0.27, 0.27, 0.03), (p.x, p.y, 0.155)) for p in FTS]), m['dark'], 'Details')
B.add('anchor_bolts', K.merge(*[MK.hexbolts([(p.x + a * 0.1, p.y + b * 0.1, 0.17) for a in (-1, 1) for b in (-1, 1)], (0, 0, 1), 0.02, 0.03) for p in FTS]),
      m['iron'], 'Details')

# ---------- лестница по западной стороне ----------
la, lb = corner(0, 0.0).lerp(corner(3, 0.0), 0.5), corner(0, TOPZ).lerp(corner(3, TOPZ), 0.5)      # на западной стороне:
la, lb = la + Vector((-0.07, 0, 0)), lb + Vector((-0.16, 0, 0.1))                                    # перед устьем не стоит
rails = [(tuple(la + Vector((0, s * 0.15, 0))), tuple(lb + Vector((0, s * 0.15, 0))), 0.05, 0.03) for s in (-1, 1)]
MK.beams(B, 'ladder_rails', MK.split(rails), m['dark'], 'Details')
B.add('ladder_rungs', K.merge(*[K.box((0.028, 0.3, 0.028), tuple(la.lerp(lb, (k + 1) / 18))) for k in range(17)]), m['dark'], 'Details')

# ---------- будка электролебёдки ----------
x0, x1, y0, y1 = HX - HW / 2, HX + HW / 2, HY - HD / 2, HY + HD / 2
ZF = 0.12
B.add('shed_slab', K.box((HW + 0.16, HD + 0.2, ZF), (HX, HY - 0.02, ZF / 2), r=0.02), m['conc'])
B.add('shed_walls', K.merge(MK.corr_wall(x0, x1, ZF, HH - 0.02, 'N', y1), MK.corr_wall(y0, y1, ZF, HH, 'W', x0),
                            MK.corr_wall(x0 + 0.05, x1 - 0.05, HH - 0.3, HH, 'S', y0)), m['shed'])
B.add('shed_wall_e', MK.corr_wall(y0, y1, ZF, HH, 'E', x1), m['shed'])
B.add('shed_sign', K.box((0.012, SGN + 0.02, SGN + 0.02), (x1 + 0.036, HY - 0.36 + SGN / 2, 0.98 + SGN / 2)), m['shed_sign'], 'Details')
B.add('shed_inner', K.merge(K.box((0.02, HD - 0.04, HH - ZF), (x1 - 0.02, HY, (HH + ZF) / 2)), K.box((0.02, HD - 0.04, HH - ZF), (x0 + 0.02, HY, (HH + ZF) / 2)),
                            K.box((HW - 0.06, 0.02, HH - ZF), (HX, y1 - 0.02, (HH + ZF) / 2))), m['shed'])
fp = [((x, y, ZF), (x, y, HH + (0.1 if y < HY else 0.0)), 0.08, 0.08) for x in (x0, x1) for y in (y0, y1)]
fp += [((x0, y0 - 0.01, HH - 0.3), (x1, y0 - 0.01, HH - 0.3), 0.07, 0.07)]     # юг открыт весь: барабан видно с камеры
MK.beams(B, 'shed_frame', fp, m['dark'])
B.add('shed_roof', K2.corr_roof(x0 - 0.13, x1 + 0.13, y0 - 0.22, y1 + 0.12, HH + 0.2, HH + 0.03, period=0.16, height=0.035), m['roof'])
# жалюзи на восточной стене
B.add('louvre', K.merge(K.box((0.03, 0.36, 0.34), (x1 + 0.035, HY + 0.32, 1.2)),
                        *[K.box((0.05, 0.32, 0.02), (x1 + 0.06, HY + 0.32, 1.08 + k * 0.06), rot=(0, 35, 0)) for k in range(5)]), m['dark'], 'Details')
# лебёдка: барабан с канатом и щеками, рама, мотор
WY0, WY1 = HY - 0.4, HY + 0.14
B.node('winch', (WX, HY, WZ), (0, 0, 90))
MK.rod(B, 'winch_coil', (WX, WY0, WZ), (WX, WY1, WZ), 0.27, m['cable'], 'winch', cap=False)
for nm_, y_ in (('a', WY0), ('b', WY1)):
    MK.rod(B, 'winch_flange_' + nm_, (WX, y_ - 0.025, WZ), (WX, y_ + 0.025, WZ), 0.4, m['yellow'], 'winch')
sp = []
for k in range(6):                                 # рёбра щеки: по ним видно, что барабан крутится
    a = math.tau * k / 6
    d = Vector((math.cos(a), 0, math.sin(a)))
    sp.append(K.beam(tuple(Vector((WX, WY0 - 0.04, WZ)) + d * 0.07), tuple(Vector((WX, WY0 - 0.04, WZ)) + d * 0.36), 0.05, 0.035, up=(0, 1, 0)))
B.add('winch_ribs', K.merge(*sp), m['iron'], 'winch')
MK.rod(B, 'winch_axle', (WX, WY0 - 0.14, WZ), (WX, WY1 + 0.16, WZ), 0.06, m['iron'], 'winch', seg=32)
wf = [((WX - 0.4, y_, ZF + 0.04), (WX + 0.4, y_, ZF + 0.04), 0.09, 0.08) for y_ in (WY0 - 0.1, WY1 + 0.1)]
wf += [((WX + d * 0.3, y_, ZF + 0.06), (WX, y_, WZ - 0.02), 0.06, 0.07) for d in (-1, 1) for y_ in (WY0 - 0.1, WY1 + 0.1)]
MK.beams(B, 'winch_frame', wf, m['dark'])

# ---------- канат: барабан → шкив → бадья ----------
def tangent(c1, r1, c2, r2, side):
    """внешняя касательная к двум окружностям в плоскости XZ; side = +1 — левее хода c1→c2"""
    d = Vector((c2[0] - c1[0], c2[1] - c1[1]))
    L = d.length
    d /= L
    k = (r1 - r2) / L
    h = math.sqrt(1 - k * k) * side
    n = Vector((d.x * k - d.y * h, d.x * h + d.y * k))
    return (c1[0] + n.x * r1, c1[1] + n.y * r1), (c2[0] + n.x * r2, c2[1] + n.y * r2)


pa, pb = max((tangent((WX, WZ), 0.28, (SX, SZ), RG, s) for s in (-1, 1)), key=lambda q: q[1][0])
MK.rod(B, 'rope_up', (pa[0], TY, pa[1]), (pb[0], TY, pb[1]), 0.024, m['cable'], seg=16, cap=False)
t = (HH + 0.14 - pa[1]) / (pb[1] - pa[1])
xr = pa[0] + (pb[0] - pa[0]) * t                   # где канат проходит крышу — короб-сальник
B.add('roof_gland', K.merge(K.box((0.3, 0.26, 0.16), (xr, TY, HH + 0.2), r=0.015), K.box((0.16, 0.1, 0.02), (xr - 0.02, TY, HH + 0.285))), m['dark'])
BZ, BR, BH = 0.92, 0.32, 0.6
HOOK = BZ + BH + 0.34
B.node('rope', (TX, TY, SZ))
MK.rod(B, 'rope_down', (TX, TY, SZ), (TX, TY, HOOK + 0.12), 0.024, m['cable'], 'rope', seg=16, cap=False)
B.node('bucket', (TX, TY, HOOK))
B.add('bucket', MK.kibble((TX, TY, BZ), BR, BH), m['yellow'], 'bucket')
B.add('bucket_bail', MK.bail((TX, TY, BZ), BR, BH, lift=0.34, axis='Y'), m['iron'], 'bucket')
B.add('bucket_hook', K.box((0.07, 0.09, 0.16), (TX, TY, HOOK + 0.08), r=0.02), m['iron'], 'bucket')
MK.heap_in(B, 'bucket_ore', (TX, TY, BZ + BH - 0.07), BR * 1.0, random.Random(5), [m['ore_fe'], m['ore_cu'], m['ore_fe'], m['stone']], m['earth'], 'bucket', 0.095)

# ---------- кучка руды, кабель ----------
OX, OY = -1.15, -1.6
MK.ore_pile(B, 'ore_pile', (OX, OY, 0.0), 0.42, 0.34, random.Random(23),
            [(m['stone'], 4), (m['ore_fe'], 5), (m['ore_cu'], 4), (m['coal'], 4)], m['earth'])
B.add('cable', K.HQ['raw_tube']([(x1 + 0.055, HY + 0.32, 1.04), (x1 + 0.055, HY + 0.32, ZF)], 0.025, 16, cap=False), m['rubber'], 'Details')   # ввод из земли в щиток

# ---------- пустышки ----------
B.empty('use', (-0.05, -1.25, 0), K.FACE_N)         # герой не закрывает ни барабан (крупный план), ни бадью (игровая камера)
B.empty('bubble', (TX, TY, 7.8))
B.empty('ready', (OX, OY, 1.35))
B.empty('out_pile', (OX, OY, 0.0))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'mine_headframe_2.blend'))

# Копёр шахты ур. 3 — mine_headframe_3 (Каталог 2.6; уровень шахтёра 3, эпоха «ладно»): обшитый башенный копёр.
# Закрытая башня из светлого профлиста на тёмной раме, над воротами — щит с горным знаком (молот и кирка), наверху — тёмная кабина машиниста шире башни, на кронштейнах, с
# лентой окон; на крыше кабины за перилами — подъёмная машина: шкив и барабан с мотором; на углу мачта с янтарным
# фонарём (огонёк — примета издалека). Внизу с фасада ворота под жёлто-чёрной балкой, в них стоит жёлтая клеть;
# от клети по рельсам на шпалах выезжает вагонетка с рудой. С востока — лестница с дугами и дверь кабины, с запада —
# вентиляционная труба ствола, с севера — дверь и щит. Ям ниже нуля нет: ствол за клетью уходит в черноту.
# Размер ≈ 2,9 × 4,1 м в плане, высота 8,0 м; площадка 3 × 3 клетки (4,5 × 4,5 м), как у ур. 1–2. Фасад — юг (−Y).
# Тона: светлая обшивка / тёмная кабина и рама / янтарный фонарь (Mine3Lamp). Жёлтое — только клеть и балка входа;
# шкив и барабан тёмные (читаются формой и вращением).
# Фактуры (плитки Gemini): обшивка — powder_white вдоль рёбер + подтёки от швов нодами; рама, кабина, лестница —
# steel_millscale вдоль каждого бруса; крыша-площадка — рифлёный лист нодами; плита — concrete_oily; шпалы —
# wood_dark_oily вдоль шпалы; рельсы — tin_plate; труба — zinc_galvanized; вагонетка — rust_iron / steel_millscale;
# клеть — paint_khaki_chipped (перекрашена в жёлтый); руда — stone_flint / ore_iron_rock / ore_copper_rock.
# Подвижное: sheave (ось X), winch (барабан на крыше, ось X), bucket (клеть — ход по Z вниз, точка — подвес наверху),
# minecart (вагонетка — ход по рельсам вдоль Y: до клети +1,0 м), lamp (фонарь). Пустышки use, bubble, ready, out_pile.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/mine_headframe_3/build_mine_headframe_3.py        (→ mine_headframe_3.blend)
#   art/source/lib/brun.sh art/source/mine_headframe_3/export_mine_headframe_3.py       (→ art/export/mine_headframe_3.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/mine_headframe_3.glb cells=3x3 out=/private/tmp/claude-501/s/066565979106/scratchpad/bD/shots
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/mine_headframe_3.glb kind=building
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
B = K.Building('mine_headframe_3', cells=(3, 3))
MK.root_space(B)

# ---------- основные размеры ----------
TX, TY = -0.15, 0.82                   # ось башни
ZS = 0.12                              # верх плиты
H0, H1, TOPZ = 1.0, 0.82, 5.1          # полуширина башни внизу и наверху, верх башни (низ кабины)
LV = [ZS, 2.35, 3.75, TOPZ]             # пояса обшивки
GW, GZ = 0.64, 2.1                     # полупроём и верх ворот
CW, CD, CH = 1.14, 1.08, 1.35          # кабина: полуширина, полуглубина, высота
RZ = TOPZ + 0.1 + CH + 0.1             # крыша-площадка
SR = 0.52
RG = SR - 0.075 * 0.25
CY = TY - 0.5                          # ось клети = канат
SY, SZ = CY + RG, RZ + 0.62
WY, WZ = SY + 0.8, RZ + 0.34

# ---------- палитра модели ----------
K.PAL['clad'] = ('powder_white', '#DDDACF', 0.15, 1.8, dict(under='#A8A59A', fade='#E8E4D8'), dict(along='Z', contrast=0.8, bump=0.1))
K.PAL['fr'] = ('steel_millscale', '#4A4F54', 0.15, 1.0, dict(under='#82898E', fade='#585E63'), dict(along='X', contrast=0.6, bump=0.12))
K.PAL['cab'] = ('steel_millscale', '#3D4247', 0.15, 1.8, dict(under='#757C82', fade='#4A5055'), dict(along='X', contrast=0.55, bump=0.1))
K.PAL['slab'] = ('concrete_oily', '#A29E95', 0.2, 2.4, dict(under='#86827A', fade='#AAA69C'), dict(contrast=0.7))
K.PAL['sleeper'] = ('wood_dark_oily', '#6A5542', 0.55, 0.8, dict(under='#564433', fade='#7C6852'), dict(along='X', contrast=1.0))
K.PAL['rail'] = ('tin_plate', '#9AA0A5', 0.12, 0.7, dict(under='#C6CBCF', fade='#B4BABF'), dict(along='X', contrast=0.8, bump=0.1))
K.PAL['duct'] = ('zinc_galvanized', '#98A0A5', 0.1, 1.1, dict(under='#7E868B', fade='#A6AEB2'), dict(contrast=0.35, bump=0.08))
K.PAL['tub'] = ('steel_millscale', '#6A6E72', 0.35, 1.0, dict(under='#A4A9AD', fade='#767B80', peel=dict(thr=0.57, scale=2.2, col='#80523A', soft=0.05, rim=0.15)),
                dict(along='Y', contrast=0.9, bump=0.15))
K.PAL['cable_s'] = ('steel_knurled', '#5C6166', 0.2, 0.2, dict(under='#5C6166', fade='#6A7076'), dict(map='cyl', axis='X', length=0.12, turns=1.0, contrast=0.9, bump=0.6))
K.PAL['hz'] = ('paint_khaki_chipped', '#E2AE22', 0.1, 0.7, dict(under='#8E8A80', fade='#E8BC40'), dict(contrast=1.0, bump=0.3))
K.PAL['ore_fe'] = ('ore_iron_rock', '#7A5440', 0.7, 0.35, dict(under='#5E4030', fade='#8A6450'), dict(contrast=1.0))
K.PAL['ore_cu'] = ('ore_copper_rock', '#5E7A6A', 0.7, 0.35, dict(under='#4A6052', fade='#6E8A7A'), dict(contrast=1.0))
K.PAL['stone_g'] = ('stone_flint', '#9A968C', 0.5, 0.5, dict(under='#7E7A72', fade='#AAA69C'), dict(contrast=1.0))
K.PAL['abyss'] = ('wood_dark_oily', '#0D0C0B', 0.1, 0.8, dict(under='#0D0C0B', fade='#0D0C0B'), dict(contrast=0.3, bump=0.0))
K.PAL['inner'] = ('steel_millscale', '#23272B', 0.3, 1.2, dict(under='#23272B', fade='#23272B'), dict(along='Z', contrast=0.6, bump=0.0))
K.PAL['pane'] = ('glass_frosted', '#33444E', 0.2, 1.4, dict(under='#33444E', fade='#42555F'), dict(contrast=0.5, bump=0.0))

m = {}
m['clad'] = K2.mat_x('clad', name='B_clad', dirt=0.55, z=(0.1, 0.9), extra=MK.streaks([LV[1] - 0.07, LV[2] - 0.07, TOPZ - 0.1], 0.9, '#9A8468', 0.5))
m['fr'] = K2.mat_x('fr', name='B_fr', dirt=0.4, extra=K2.sheen('#8E98A2', 0.25, 0.72, 0.97))
m['cab'] = K2.mat_x('cab', name='B_cab', dirt=0.0)
K.PAL['dk'] = ('steel_millscale', '#6A7075', 0.12, 1.2, dict(under='#8E959A', fade='#777D82'), dict(along='X', contrast=0.3, bump=0.05))
m['deck'] = MK.add_bump(K2.mat_x('dk', name='B_deck', dirt=0.0, extra=MK.diamond_extra(0.13, 0.6, '#A8AFB4')), MK.diamond_h(0.13), 1.6)
m['sign'] = K2.mat_x('cab', name='B_sign', dirt=0.0, extra=MK.decal_extra(MK.miner_emblem(col='#E9E4D4'), (TX - 0.42, 0, 2.63), (1, 0, 0), (0, 0, 1), 0.84, 0.84, (1, -1)),
                      spec=dict(hi=30.0, keep=None, contrast=0.4))
m['slab'] = K2.mat_x('slab', name='B_slab', dirt=0.2, z=(0.0, 0.1))
m['sleeper'] = K2.mat_x('sleeper', name='B_sleeper', dirt=0.3)
m['rail'] = K2.mat_x('rail', name='B_rail', dirt=0.0, extra=K2.sheen('#E4EAEE', 0.3, 0.72, 0.97))
m['duct'] = K2.mat_x('duct', name='B_duct', dirt=0.4)
m['tub'] = K2.mat_x('tub', name='B_tub', dirt=0.4, z=(0.1, 0.5))
m['cable'] = K2.mat_x('cable_s', name='B_cable_s', dirt=0.0)
m['hz'] = K2.mat_x('hz', name='B_hz_x', dirt=0.0, fade=0.2, extra=MK.stripes_extra('XZ', 0.34, 0.5, '#232427', 0.95), spec=dict(keep=None, lo=0.05))
m['yellow'] = K2.mat_x('yellow', name='B_yellow', extra=K2.sheen('#FFE7A0', 0.2, 0.75, 0.97), dirt=0.3)
m['iron'] = K2.mat_x('iron_c', name='B_iron_c', extra=K2.sheen('#8A9098', 0.35, 0.72, 0.97))
m['inner'] = K2.mat_x('inner', name='B_inner', dirt=0.0, fade=0.0)
m['abyss'] = K2.mat_x('abyss', name='B_abyss', dirt=0.0, fade=0.0)
m['pane'] = K2.mat_x('pane', name='B_pane', dirt=0.0, fade=0.2)
m['rubber'] = K.mat('rubber')
m['stone'] = K2.mat_x('stone_g', name='B_stone_g', dirt=0.2)
m['ore_fe'] = K2.mat_x('ore_fe', name='B_ore_fe', dirt=0.1)
m['ore_cu'] = K2.mat_x('ore_cu', name='B_ore_cu', dirt=0.1)
m['coal'] = K2.mat_x('coal_k', name='B_coal_k', dirt=0.0, fade=0.1, extra=K2.sheen('#9AA0AA', 0.5, 0.6, 0.95), spec=dict(hi=6.0))
m['earth'] = K2.mat_x('earth', name='B_earth', dirt=0.0)
m['lamp'] = K2.mat('white_p', name='Mine3Lamp', emit=('#FFB030', 4.0))
B.node('Details')


def hw(z):
    return H0 + (H1 - H0) * (z - ZS) / (TOPZ - ZS)


cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]         # ЮЗ, ЮВ, СВ, СЗ
FN = [Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((-1, 0, 0))]


def corner(i, z, out=0.0):
    h = hw(z) + out
    return Vector((TX + cs[i][0] * h, TY + cs[i][1] * h, z))


# ---------- плита, рама, обшивка ----------
B.add('base_slab', K.box((2.5, 2.4, ZS), (TX, TY - 0.02, ZS / 2), r=0.02), m['slab'])
fr = [(tuple(corner(i, ZS)), tuple(corner(i, TOPZ)), 0.15, 0.15) for i in range(4)]
for z in (LV[1], LV[2], TOPZ - 0.04):
    for i in range(4):
        fr.append((tuple(corner(i, z, 0.03)), tuple(corner((i + 1) % 4, z, 0.03)), 0.1, 0.11 if z < TOPZ - 0.1 else 0.14))
for i in (1, 2, 3):                                # нижний пояс; на фасаде — ворота
    fr.append((tuple(corner(i, ZS + 0.05, 0.02)), tuple(corner((i + 1) % 4, ZS + 0.05, 0.02)), 0.1, 0.1))
MK.beams(B, 'frame', MK.split(fr), m['fr'])
sk = []
for a, b in zip(LV[:-1], LV[1:]):
    for i in range(4):
        j = (i + 1) % 4
        A0, A1, B0_, B1_ = corner(i, a), corner(j, a), corner(i, b), corner(j, b)
        if i == 0 and a == LV[0]:                  # фасад внизу: простенки и перемычка над воротами
            for s in (-1, 1):
                e0, e1 = (A0, B0_) if s < 0 else (A1, B1_)
                g0, g1 = Vector((TX + s * GW, e0.y, a)), Vector((TX + s * GW, e1.y, b))
                q = (e0, g0, e1, g1) if s < 0 else (g0, e0, g1, e1)
                sk.append(MK.corr_quad(*q, FN[0], 2, 0.03))
            continue
        sk.append(MK.corr_quad(A0, A1, B0_, B1_, FN[i], 9, 0.035))
B.add('cladding', K.merge(*sk), m['clad'])

# щит с горным знаком над воротами — плоский, на профлисте рисунок рвался бы по волнам
ys = TY - hw(2.6) - 0.05
B.add('sign', K.box((1.0, 0.03, 0.96), (TX, ys, 3.05), r=0.01), m['sign'])
B.add('sign_bolts', MK.hexbolts([(TX + a * 0.45, ys - 0.015, 3.05 + b * 0.43) for a in (-1, 1) for b in (-1, 1)], (0, -1, 0), 0.022, 0.014), m['clad'], 'Details')

# ---------- ворота: стойки, жёлто-чёрная балка, темнота ствола ----------
fy = TY - H0
gf = [((TX + s * GW, fy - 0.01, ZS), (TX + s * GW, fy + 0.02, GZ + 0.1), 0.13, 0.16) for s in (-1, 1)]
MK.beams(B, 'gate_posts', gf, m['fr'])
B.add('gate_lintel', K.box((2 * GW + 0.3, 0.2, 0.26), (TX, fy - 0.02, GZ + 0.12), r=0.015), m['hz'])
IY0, IY1 = fy + 0.12, TY + 0.2
B.add('shaft_inner', K.merge(K.box((2 * GW + 0.2, 0.02, GZ), (TX, IY1, GZ / 2 + ZS)),
                             *[K.box((0.02, IY1 - IY0, GZ), (TX + s * (GW + 0.08), (IY0 + IY1) / 2, GZ / 2 + ZS)) for s in (-1, 1)]), m['inner'])
B.add('shaft_dark', K.merge(K.box((2 * GW + 0.1, IY1 - IY0 - 0.1, 0.01), (TX, (IY0 + IY1) / 2 + 0.05, ZS + 0.006)),
                            K.box((2 * GW + 0.14, IY1 - IY0, 0.02), (TX, (IY0 + IY1) / 2, GZ + 0.1))), m['abyss'])

# ---------- клеть (bucket) ----------
KW, KD, KH = 0.5, 0.34, 1.72
KZ = ZS + 0.03
B.node('bucket', (TX, CY, KZ + KH + 0.22))
kg = [((TX + sx * KW, CY + sy * KD, KZ), (TX + sx * KW, CY + sy * KD, KZ + KH), 0.06, 0.06) for sx in (-1, 1) for sy in (-1, 1)]
kg += [((TX - KW, CY + sy * KD, z), (TX + KW, CY + sy * KD, z), 0.06, 0.07) for sy in (-1, 1) for z in (KZ + 0.02, KZ + KH)]
kg += [((TX + sx * KW, CY - KD, z), (TX + sx * KW, CY + KD, z), 0.06, 0.07) for sx in (-1, 1) for z in (KZ + 0.02, KZ + 0.9, KZ + KH)]
kg += [((TX - KW, CY + KD, KZ + 0.9), (TX + KW, CY + KD, KZ + 0.9), 0.06, 0.07)]
kg += [((TX + sx * KW, CY, KZ + KH), (TX, CY, KZ + KH + 0.2), 0.05, 0.06) for sx in (-1, 1)]
MK.beams(B, 'cage_frame', kg, m['yellow'], 'bucket')
B.add('cage_panels', K.merge(K.box((2 * KW, 0.02, 0.86), (TX, CY + KD, KZ + 0.45)), *[K.box((0.02, 2 * KD, 0.86), (TX + s * KW, CY, KZ + 0.45)) for s in (-1, 1)],
                             K.box((2 * KW, 2 * KD, 0.03), (TX, CY, KZ + KH + 0.03))), m['yellow'], 'bucket')
B.add('cage_floor', K.box((2 * KW, 2 * KD, 0.04), (TX, CY, KZ)), m['deck'], 'bucket')

# ---------- кабина ----------
CZ0 = TOPZ + 0.1
kn = []
for i in range(4):                                 # кронштейны под свесом
    a, b = corner(i, TOPZ - 0.55, 0.04), Vector((TX + cs[i][0] * (CW - 0.06), TY + cs[i][1] * (CD - 0.06), CZ0))
    kn.append((tuple(a), tuple(b), 0.09, 0.09))
kn += [((TX - CW, TY + s * (CD - 0.05), CZ0), (TX + CW, TY + s * (CD - 0.05), CZ0), 0.12, 0.14) for s in (-1, 1)]
kn += [((TX + s * (CW - 0.05), TY - CD, CZ0), (TX + s * (CW - 0.05), TY + CD, CZ0), 0.12, 0.14) for s in (-1, 1)]
MK.beams(B, 'cabin_base', kn, m['fr'])
B.add('cabin', K.box((2 * CW, 2 * CD, CH), (TX, TY, CZ0 + CH / 2 + 0.05), r=0.03), m['cab'])
WZ0, WZ1 = CZ0 + 0.62, CZ0 + 1.2
pn, wf = [], []


def window(side, c0, c1, n):
    """лента окон на стороне side от c0 до c1: стекло, рама, n − 1 переплётов"""
    i = 'SENW'.index(side)
    nrm = FN[i]
    half = CD if side in 'SN' else CW
    t = Vector((1, 0, 0)) if side in 'SN' else Vector((0, 1, 0))
    o = Vector((TX, TY, 0)) + nrm * half

    def bx(u0, u1, z0, z1, th, d):
        c = o + t * ((u0 + u1) / 2) + nrm * d + Vector((0, 0, (z0 + z1) / 2))
        s = (abs(u1 - u0), th, z1 - z0) if side in 'SN' else (th, abs(u1 - u0), z1 - z0)
        return K.box(s, tuple(c))
    pn.append(bx(c0, c1, WZ0, WZ1, 0.02, 0.008))
    w = 0.05
    wf.extend([bx(c0 - w, c1 + w, WZ1, WZ1 + w, 0.07, 0.02), bx(c0 - w, c1 + w, WZ0 - w, WZ0, 0.1, 0.035)])
    for k in range(n + 1):
        u = c0 + (c1 - c0) * k / n
        wf.append(bx(u - w / 2, u + w / 2, WZ0, WZ1, 0.06, 0.018))


window('S', -0.94, 0.94, 4)
window('E', -0.9, 0.1, 2)
window('W', -0.9, 0.5, 3)
window('N', -0.6, 0.6, 2)
B.add('cabin_panes', K.merge(*pn), m['pane'])
B.add('cabin_frames', K.merge(*wf), m['clad'])
B.add('cabin_seam', K.merge(K.box((2 * CW + 0.02, 2 * CD + 0.02, 0.03), (TX, TY, CZ0 + 0.44))), m['fr'], 'Details')
B.add('cabin_door', K.merge(K.box((0.03, 0.56, 1.12), (TX + CW + 0.01, TY + 0.62, CZ0 + 0.68), r=0.008)), m['clad'])
B.add('cabin_door_pane', K.box((0.012, 0.34, 0.34), (TX + CW + 0.03, TY + 0.62, CZ0 + 0.96)), m['pane'])

# ---------- крыша-площадка, перила, подъёмная машина ----------
B.add('roof_deck', K.box((2 * CW + 0.16, 2 * CD + 0.16, 0.09), (TX, TY, RZ - 0.045), r=0.012), m['deck'])
B.add('roof_trim', K.merge(*[K.box((2 * CW + 0.2, 0.03, 0.13), (TX, TY + s * (CD + 0.09), RZ - 0.04)) for s in (-1, 1)],
                           *[K.box((0.03, 2 * CD + 0.2, 0.13), (TX + s * (CW + 0.09), TY, RZ - 0.04)) for s in (-1, 1)]), m['clad'])
rl = []
RX, RY = CW + 0.03, CD + 0.03
for sx in (-1, 0, 1):
    for sy in (-1, 1):
        rl.append(((TX + sx * RX, TY + sy * RY, RZ), (TX + sx * RX, TY + sy * RY, RZ + 0.5), 0.035, 0.035))
for z in (0.26, 0.5):
    rl += [((TX - RX, TY + s * RY, RZ + z), (TX + RX, TY + s * RY, RZ + z), 0.035, 0.035) for s in (-1, 1)]
    rl += [((TX + s * RX, TY - RY, RZ + z), (TX + s * RX, TY + RY, RZ + z), 0.035, 0.035) for s in (-1, 1)]
MK.beams(B, 'roof_rail', rl, m['fr'])
st = []
for s in (-1, 1):
    x = TX + s * 0.15
    st += [((x, SY + d * 0.38, RZ), (x, SY, SZ + 0.02), 0.07, 0.07) for d in (-1, 1)]
    st.append(((x, SY - 0.46, RZ + 0.03), (x, WY + 0.22, RZ + 0.03), 0.08, 0.06))
MK.beams(B, 'hoist_frame', st, m['fr'])
B.node('sheave', (TX, SY, SZ))
rim, spk = MK.sheave((TX, SY, SZ), SR, 'X', spokes=6, w=0.12, rim_t=0.075, flange=0.03, spoke_w=0.065)
B.add('sheave_rim', rim, m['iron'], 'sheave')          # тёмный: акцент ур. 3 — янтарный фонарь
B.add('sheave_spokes', spk, m['iron'], 'sheave')
MK.rod(B, 'sheave_axle', (TX - 0.23, SY, SZ), (TX + 0.23, SY, SZ), 0.032, m['iron'], 'sheave', seg=32)
B.node('winch', (TX, WY, WZ))
MK.rod(B, 'winch_coil', (TX - 0.3, WY, WZ), (TX + 0.3, WY, WZ), 0.17, m['cable'], 'winch', cap=False)
for s in (-1, 1):
    MK.rod(B, 'winch_flange%d' % s, (TX + s * 0.3, WY, WZ), (TX + s * 0.35, WY, WZ), 0.26, m['fr'], 'winch')
rb = []
for k in range(6):
    d = Vector((0, math.cos(math.tau * k / 6), math.sin(math.tau * k / 6)))
    c = Vector((TX + 0.36, WY, WZ))
    rb.append(K.beam(tuple(c + d * 0.05), tuple(c + d * 0.23), 0.04, 0.03, up=(1, 0, 0)))
B.add('winch_ribs', K.merge(*rb), m['iron'], 'winch')
MK.rod(B, 'winch_axle', (TX - 0.48, WY, WZ), (TX + 0.46, WY, WZ), 0.05, m['iron'], 'winch', seg=32)
B.add('winch_bed', K.merge(*[K.box((0.08, 0.3, WZ - RZ + 0.06), (TX + s * 0.44, WY, (WZ + RZ) / 2 + 0.02), r=0.01) for s in (-1, 1)]), m['fr'])
MK.rod(B, 'motor', (TX - 0.86, WY, WZ - 0.06), (TX - 0.48, WY, WZ - 0.06), 0.16, m['cab'])
B.add('motor_foot', K.box((0.34, 0.26, WZ - RZ - 0.14), (TX - 0.67, WY, (WZ + RZ) / 2 - 0.08)), m['fr'])
# канат: верх барабана → верх шкива; по шкиву вниз в крышу
dy, dz = SY - WY, SZ - WZ
Ld = math.hypot(dy, dz)
k_ = (0.18 - RG) / Ld
cands = []
for sg in (-1, 1):
    h_ = math.sqrt(1 - k_ * k_) * sg
    ny, nz = dy / Ld * k_ - dz / Ld * h_, dy / Ld * h_ + dz / Ld * k_
    cands.append(((WY + ny * 0.18, WZ + nz * 0.18), (SY + ny * RG, SZ + nz * RG)))
pa, pb = max(cands, key=lambda q: q[1][1])
MK.rod(B, 'rope_top', (TX, pa[0], pa[1]), (TX, pb[0], pb[1]), 0.022, m['cable'], seg=16, cap=False)
MK.rod(B, 'rope_down', (TX, CY, RZ), (TX, CY, SZ), 0.022, m['cable'], seg=16, cap=False)
B.add('roof_gland', K.box((0.2, 0.2, 0.07), (TX, CY, RZ + 0.03), r=0.01), m['iron'])

# ---------- фонарь на мачте (юго-восточный угол крыши) ----------
LX, LY = TX + RX, TY - RY
LZ = 7.62
MK.rod(B, 'lamp_mast', (LX, LY, RZ), (LX, LY, LZ), 0.04, m['fr'], seg=32)
B.node('lamp', (LX, LY, LZ))
LS = 1.4                                                    # фонарь в 1,4 раза крупнее: первое пятно на 20 м днём
B.add('lamp_body', K.merge(K2.lathe_raw([(0.23 * LS, 0.0), (0.23 * LS, 0.04 * LS), (0.0, 0.04 * LS)], (LX, LY, LZ), 64),
                           K2.lathe_raw([(0.0, 0.42 * LS), (0.25 * LS, 0.42 * LS), (0.24 * LS, 0.45 * LS), (0.0, 0.56 * LS)], (LX, LY, LZ), 64),
                           *[K.box((0.018 * LS, 0.018 * LS, 0.39 * LS), (LX + 0.215 * LS * math.cos(a), LY + 0.215 * LS * math.sin(a), LZ + 0.23 * LS)) for a in (0.3, 1.87, 3.44, 5.01)]), m['iron'], 'lamp')
B.add('lamp_glass', K2.lathe_raw([(0.195 * LS, 0.035 * LS), (0.2 * LS, 0.23 * LS), (0.195 * LS, 0.425 * LS)], (LX, LY, LZ), 64), m['lamp'], 'lamp')     # крупнее: первое пятно на 20 м

# ---------- лестница на восточной стене с дугами ----------
la = Vector((TX + hw(ZS) + 0.17, TY + 0.62, ZS))
lb = Vector((TX + CW + 0.17, TY + 0.62, CZ0 + 0.2))
rails = [(tuple(la + Vector((0, s * 0.18, 0))), tuple(lb + Vector((0, s * 0.18, 0.9))), 0.035, 0.05) for s in (-1, 1)]
MK.beams(B, 'ladder_rails', MK.split(rails), m['fr'], 'Details')
B.add('ladder_rungs', K.merge(*[K.box((0.03, 0.36, 0.03), tuple(la.lerp(lb, (k + 1) / 17))) for k in range(17)]), m['fr'], 'Details')
hoops = []
for k in range(4):
    c = la.lerp(lb, 0.46 + 0.17 * k)
    hb = K2.band_arc(0.24, 0.045, 0.014, -100, 100, 16)
    geo.move(hb, c + Vector((0.06, 0, 0)))
    hoops.append(hb)
B.add('ladder_hoops', K.merge(*hoops), m['fr'], 'Details')
bars = []
for a in (-45, 0, 45):
    o = Vector((0.06 + 0.24 * math.cos(math.radians(a)), 0.24 * math.sin(math.radians(a)), 0))
    bars.append((tuple(la.lerp(lb, 0.45) + o), tuple(la.lerp(lb, 0.98) + o), 0.03, 0.014))
MK.beams(B, 'ladder_bars', bars, m['fr'], 'Details')

# ---------- вентиляционная труба ствола (запад), дверь и щит (север) ----------
DX, DY = TX - H0 - 0.3, TY + 0.25
B.add('duct', K.HQ['raw_tube']([(DX, DY, 0.0), (DX, DY, 3.05), (DX + 0.04, DY, 3.2), (DX + 0.14, DY, 3.3), (DX + 0.5, DY, 3.36)], 0.17, 64, cap=False, up=(0, 1, 0)), m['duct'])
db = []
for z in (0.12, 1.1, 2.1, 3.0):                    # хомуты трубы: наружная полоса и верхняя грань
    r_ = K.HQ['raw_lathe']([(0.195, -0.03), (0.195, 0.03), (0.168, 0.032)], 64, 'Z', None, None, False, False)
    geo.move(r_, Vector((DX, DY, z)))
    db.append(r_)
B.add('duct_bands', K.merge(*db), m['fr'], 'Details')
B.add('duct_brackets', K.merge(*[K.box((0.26, 0.06, 0.05), (DX + 0.24, DY, z)) for z in (1.1, 2.1)]), m['fr'])
ny_ = TY + H0
B.add('back_door', K.box((0.78, 0.05, 1.7), (TX - 0.3, ny_ + 0.035, ZS + 0.87), r=0.01), m['cab'])
B.add('back_box', K.merge(K.box((0.42, 0.16, 0.6), (TX + 0.48, ny_ + 0.07, 1.25), r=0.02), K.box((0.05, 0.05, 0.9), (TX + 0.48, ny_ + 0.05, 0.55))), m['fr'])
B.add('back_handle', K.box((0.03, 0.05, 0.16), (TX - 0.02, ny_ + 0.08, 1.0)), m['clad'], 'Details')

# ---------- рельсы, шпалы, упор, вагонетка ----------
RY0, RY1 = fy + 0.14, -2.08
GA = 0.29                                          # полуколея
sl = []
rnd = random.Random(8)
n_s = 6
for k in range(n_s):
    y = fy - 0.28 - k * (fy - 0.28 - RY1 - 0.16) / (n_s - 1)
    d = rnd.uniform(-0.02, 0.02)
    sl.append(((TX - 0.5 + d, y, 0.045), (TX + 0.5 + d, y + rnd.uniform(-0.015, 0.015), 0.045), 0.17, 0.09))
for k, s_ in enumerate(sl):
    M, L = K.SH.beam_frame(s_[0], s_[1])
    MK.add_framed(B, 'sleeper_%d' % k, K.IT.xf(K.box((L, s_[2], s_[3]), (0, 0, 0), r=0.01), M), M @ Matrix.Translation((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)), m['sleeper'])
ra = []
for s in (-1, 1):
    x = TX + s * GA
    ra += [((x, RY0, 0.1), (x, RY1, 0.1), 0.09, 0.02), ((x, RY0, 0.135), (x, RY1, 0.135), 0.025, 0.06), ((x, RY0, 0.17), (x, RY1, 0.17), 0.055, 0.03)]
MK.beams(B, 'rails', ra, m['rail'])
B.add('rail_stop', K.box((0.86, 0.14, 0.2), (TX, RY1 + 0.03, 0.3), r=0.012), m['sleeper'])     # брус-упор: жёлтое — только у входа
B.add('rail_stop_legs', K.merge(*[K.box((0.1, 0.12, 0.2), (TX + s * GA, RY1 + 0.03, 0.12)) for s in (-1, 1)]), m['fr'])
MY, RT = -1.05, 0.185                              # середина вагонетки, верх рельса
WR = 0.15
TL, TW0, TW1, TH = 1.04, 0.5, 0.78, 0.5
TZ0 = RT + WR + 0.09
B.node('minecart', (TX, MY, RT))
tb = MK.cart_tub(TL, TW0, TW1, TH)
geo.move(tb, Vector((TX, MY, TZ0)))
B.add('cart_tub', tb, m['tub'], 'minecart')
z_ = TZ0 + TH - 0.02
B.add('cart_rim', K.merge(*[K.box((0.05, TL + 0.07, 0.07), (TX + s * (TW1 / 2 + 0.01), MY, z_), r=0.012) for s in (-1, 1)],
                          *[K.box((TW1 + 0.0, 0.05, 0.07), (TX, MY + s * (TL / 2 + 0.01), z_), r=0.012) for s in (-1, 1)]), m['fr'], 'minecart')
rb = []
for s in (-1, 1):                                  # накладные рёбра кузова
    for d in (-0.28, 0.28):
        rb.append(K.beam((TX + s * (TW0 / 2 + 0.008), MY + d, TZ0 + 0.01), (TX + s * (TW1 / 2 + 0.008), MY + d, TZ0 + TH - 0.05), 0.06, 0.02, up=(s, 0, 0.3)))
rb += [K.box((0.44, TL - 0.04, 0.08), (TX, MY, TZ0 - 0.04), r=0.01), K.box((0.16, 0.1, 0.09), (TX, MY - TL / 2 + 0.0, TZ0 - 0.04)), K.box((0.16, 0.1, 0.09), (TX, MY + TL / 2 + 0.0, TZ0 - 0.04))]
B.add('cart_frame', K.merge(*rb), m['fr'], 'minecart')
wh = []
for s in (-1, 1):
    for d in (-1, 1):
        w_ = K.HQ['raw_lathe']([(0.0, 0.05), (WR * 0.8, 0.012), (WR, 0.03), (WR, -0.03), (WR + 0.03, -0.045)], 64, 'Z', None, None, False, False)
        w_.transform(Matrix.Rotation(math.radians(90 * s), 4, 'Y'))
        geo.move(w_, Vector((TX + s * GA, MY + d * 0.3, RT + WR)))
        wh.append(w_)
B.add('cart_wheels', K.merge(*wh), m['iron'], 'minecart')
B.add('cart_axles', K.merge(*[K.HQ['raw_tube']([(TX - GA, MY + d * 0.3, RT + WR), (TX + GA, MY + d * 0.3, RT + WR)], 0.03, 16, cap=False) for d in (-1, 1)]), m['iron'], 'minecart')
r5 = random.Random(5)
ch = {'ore_fe': [], 'ore_cu': [], 'stone': []}
for i in range(5):
    for j in range(3):
        r = r5.uniform(0.1, 0.145)
        b_ = K2.chunk(r, r5, squash=0.85, jitter=0.2)
        u, v = (i - 2) / 2, (j - 1)
        geo.move(b_, Vector((TX + v * 0.21 + r5.uniform(-0.03, 0.03), MY + u * 0.36 + r5.uniform(-0.03, 0.03), TZ0 + TH - 0.06 + 0.13 * (1 - 0.6 * u * u - 0.4 * v * v))))
        ch[('ore_fe', 'ore_fe', 'stone', 'ore_fe', 'ore_cu')[(i * 3 + j) % 5]].append(b_)
for k, v in ch.items():
    B.add('cart_' + k, K.merge(*v), m[k], 'minecart', smooth=False)
B.add('cart_fill', K.box((TW1 - 0.1, TL - 0.1, 0.02), (TX, MY, TZ0 + TH - 0.09)), m['earth'], 'minecart')

# ---------- кучка руды ----------
OX, OY = 1.42, -0.95
MK.ore_pile(B, 'ore_pile', (OX, OY, 0.0), 0.42, 0.36, random.Random(23),
            [(m['stone'], 3), (m['ore_fe'], 5), (m['ore_cu'], 5), (m['coal'], 4)], m['earth'])

# ---------- пустышки ----------
B.empty('use', (0.85, -1.75, 0), K.FACE_N)
B.empty('bubble', (TX, TY, 8.7))
B.empty('ready', (OX, OY, 1.45))
B.empty('out_pile', (OX, OY, 0.0))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'mine_headframe_3.blend'))

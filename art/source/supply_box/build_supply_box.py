# Ящик снабжения — supply_box (Каталог 2.6): отсюда носильщик 2-го уровня берёт батареи; ставит игрок сам на
# зачищенной локации. Дощатый ларь на ножках из уголка (рецепт: 10 досок, 4 железа), крышка откинута назад на
# петлях и держится на цепочке; внутри — решётка на 6 гнёзд с медными контактами и 6 батарей, таких же, как bat_lead
# (тёмный корпус, светлая крышка, медные клеммы, ремешок): сколько осталось, видно с игровой камеры. На изнанке крышки —
# схема гнёзд мелом, на фасаде — знак «батарея» по трафарету, по бокам — ручки из каната. Справа сзади — ошкуренный шест
# с кованым крюком, на нём жестяной фонарик, как у точки работника (worker_post).
# Размер: ларь 1,06 × 0,78 м, высота 0,78 м (с откинутой крышкой 1,5 м, с шестом 1,72 м) → 1 × 1 клетка. Фасад — юг.
# Тона: светлые доски / тёмные ножки, оковка и батареи / янтарный фонарик (материал SupplyLamp).
# Фактуры (плитки Gemini): доски — wood_bleached вдоль каждой доски, шест — wood_bleached цилиндрически, решётка гнёзд —
# wood_dark_oily, ножки и оковка — steel_millscale вдоль полосы, батареи — plastic_graphite / plastic_ivory,
# клеммы и контакты — copper_brushed, ручки — rope_hemp, ремешки — rubber_black.
# Подвижное: lid — шарнир у задней кромки: поворот узла вокруг своей X 0° = закрыта, в файле стоит −100° (открыта);
# lid_chain — цепочка крышки (прятать, когда закрыта); lamp — фонарик качается на крюке; bat_1…6 — батареи в гнёздах (1–3 передний ряд слева направо, 4–6 задний; точка — низ).
# Пустышки use, bubble, ready.
#
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/supply_box/build_supply_box.py        (→ supply_box.blend)
#   art/source/lib/brun.sh art/source/supply_box/export_supply_box.py       (→ art/export/supply_box.glb)
#   art/source/lib/brun.sh art/source/lib/building_shots_full.py art/export/supply_box.glb cells=1x1 out=/private/tmp/claude-501/s/066565979106/scratchpad/bD/shots
#   art/source/lib/brun.sh art/source/lib/icon_render.py art/export/supply_box.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'mine_kit')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'mine_headframe_1'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, items_s2 as IT, geo
import mine_kit as MK

K.reset()
K.hq()
K2.install_hq()
B = K.Building('supply_box', cells=(1, 1))
MK.root_space(B)

W, D = 1.06, 0.78                      # ларь снаружи
Z0, Z1 = 0.2, 0.74                     # низ и верх стенок
T = 0.035                              # толщина доски
LID_OPEN = -100.0

# ---------- палитра модели ----------
_WL = dict(under='#A9926A', fade='#DCCCA8')
K.PAL['bd'] = ('wood_bleached', '#CDB78C', 0.5, 0.62, _WL, dict(along='X', contrast=1.15, bump=0.5))
K.PAL['pole'] = ('wood_bleached', '#D2BE96', 0.5, 0.6, _WL, dict(map='cyl', axis='X', length=0.6, turns=1.0, contrast=1.1, bump=0.5))
K.PAL['pole_e'] = ('wood_bleached', '#D6C29C', 0.3, 0.35, _WL, dict(contrast=0.5, bump=0.2))
K.PAL['grid_w'] = ('wood_dark_oily', '#7A6248', 0.5, 0.6, dict(under='#5E4A36', fade='#8A7258'), dict(along='X', contrast=0.9))
K.PAL['floor_w'] = ('wood_dark_oily', '#4A3C2E', 0.4, 0.6, dict(under='#3A2E22', fade='#54463A'), dict(along='X', contrast=0.8))
K.PAL['iron_s'] = ('steel_millscale', '#4C5257', 0.15, 0.6, dict(under='#8A949C', fade='#57616A'), dict(along='X', contrast=0.8, bump=0.12))
K.PAL['bcase'] = ('plastic_graphite', '#3C4045', 0.4, 0.35, dict(under='#5A5E62', fade='#4A4E52'), dict(contrast=1.1))
K.PAL['blid'] = ('plastic_ivory', '#DEDACE', 0.2, 0.4, dict(under='#A9A79E', fade='#E6DEC8'), dict(contrast=0.9))
K.PAL['cu'] = ('copper_brushed', '#C9784A', 0.5, 0.3, dict(under='#E2A26A', fade='#D88A5C'), dict(along='X', contrast=0.7))
K.PAL['rope_t'] = ('rope_hemp', '#B49B6A', 0.55, 0.16, dict(under='#96814F', fade='#C6B082'), dict(along='Y', contrast=1.0, bump=0.8))


def chalk():
    """схема гнёзд мелом: ящик 3 × 2, у каждого гнезда «+ −»"""
    c = IT.Canvas(384, 256)
    import numpy as np
    col = '#F2EEE2'

    def rc(u0, v0, u1, v1, w):
        c.line([(u0, v0), (u1, v0), (u1, v1), (u0, v1), (u0, v0)], w, col)
    rc(0.04, 0.08, 0.96, 0.92, 0.018)
    for i in range(3):
        for j in range(2):
            u, v = 0.2 + 0.3 * i, 0.3 + 0.4 * j
            rc(u - 0.1, v - 0.12, u + 0.1, v + 0.12, 0.014)
            c.line([(u - 0.07, v + 0.02), (u - 0.025, v + 0.02)], 0.013, col)
            c.line([(u + 0.025, v + 0.02), (u + 0.07, v + 0.02)], 0.013, col)
            c.line([(u + 0.0475, v - 0.03), (u + 0.0475, v + 0.07)], 0.013, col)
    c.a[..., 3] *= 0.85 - 0.6 * c.noise_mask(40, 7, 0.55, 0.2)
    return c.image('chalk_plan')


MLID = Matrix.Translation((0, D / 2, Z1)) @ Matrix.Rotation(math.radians(LID_OPEN), 4, 'X')     # кадр крышки
m = {}
m['bd'] = K2.mat_x('bd', name='B_bd', dirt=0.4, z=(0.1, 0.5))
m['front'] = K2.mat_x('bd', name='B_bd_front', dirt=0.4, z=(0.1, 0.5), extra=MK.stencil_battery(0.0, 0.45, 0.4, -D / 2, '#2A2C2F', 0.85),
                      spec=dict(lo=0.08, keep=None))
_o, _u, _v = MLID @ Vector((-0.27, -0.12, 0.0)), Vector((1, 0, 0)), MLID.to_3x3() @ Vector((0, -1, 0))
_n = MLID.to_3x3() @ Vector((0, 0, -1))
m['lid'] = K2.mat_x('bd', name='B_bd_lid', dirt=0.0, extra=MK.decal_extra(chalk(), tuple(_o), tuple(_u), tuple(_v), 0.54, 0.4, (1, -1)),
                    spec=dict(hi=2.2, keep=None))
m['pole'] = K2.mat_x('pole', name='B_pole', dirt=0.5)
m['pole_e'] = K2.mat_x('pole_e', name='B_pole_e', extra=MK.rings_extra(60.0, 0.3), dirt=0.0)
m['grid'] = K2.mat_x('grid_w', name='B_grid_w', dirt=0.0)
m['floor'] = K2.mat_x('floor_w', name='B_floor_w', dirt=0.0)
m['iron'] = K2.mat_x('iron_s', name='B_iron_s', dirt=0.4, z=(0.0, 0.2), extra=K2.sheen('#98A2AA', 0.3, 0.72, 0.97))
m['bcase'] = K2.mat_x('bcase', name='B_bcase', dirt=0.0)
m['blid'] = K2.mat_x('blid', name='B_blid', dirt=0.0, fade=0.3)
m['cu'] = K2.mat_x('cu', name='B_cu', dirt=0.0, extra=K2.sheen('#FFD0A8', 0.4, 0.7, 0.97))
m['strap'] = K.mat('rubber')
m['rope'] = K2.mat_x('rope_t', name='B_rope_t', dirt=0.1)
m['lamp'] = K.mat('white', name='SupplyLamp', emit=('#FFB030', 3.0))
B.node('Details')
rnd = random.Random(12)


def board(nm, p0, p1, w, t, up, mat, nd='base', seed=0):
    """доска p0→p1: w — толщина поперёк, t — ширина по up; волокно — вдоль, рисунок у каждой свой"""
    M, L = K.SH.beam_frame(p0, p1, up)
    F = M @ Matrix.Translation((rnd.uniform(-2, 2), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
    return MK.add_framed(B, nm, IT.xf(K.box((L, w, t), (0, 0, 0), r=0.006), M), F, mat, nd)


# ---------- стенки: по три доски, дно ----------
K.HQ['bevel_seg'] = 1                  # ящик небольшой: фаски досок в 1 сегмент, 2 сегмента — у оковки
nb = 3
h = (Z1 - Z0) / nb
for i in range(nb):
    z = Z0 + h * (i + 0.5)
    hh = h - 0.008
    e = rnd.uniform(-0.008, 0.008)
    board('wall_s%d' % i, (-W / 2 + e, -D / 2 + T / 2, z), (W / 2 + e, -D / 2 + T / 2, z), T, hh, (0, 0, 1), m['front'])
    board('wall_n%d' % i, (-W / 2 - e, D / 2 - T / 2, z), (W / 2 - e, D / 2 - T / 2, z), T, hh, (0, 0, 1), m['bd'])
    for s in (-1, 1):
        x = s * (W / 2 - T / 2 - 0.004)
        board('wall_%s%d' % ('we'[s > 0], i), (x, -D / 2 + T, z), (x, D / 2 - T, z), T, hh, (0, 0, 1), m['bd'])

# ---------- ножки из уголка, башмаки, оковка углов ----------
for sx in (-1, 1):
    for sy in (-1, 1):
        p = Vector((sx * (W / 2 + 0.012), sy * (D / 2 + 0.012), 0))
        MK.leg_angle(B, 'leg_%d%d' % (sx > 0, sy > 0), p + Vector((0, 0, 0.02)), p + Vector((0, 0, Z1 - 0.012)), (-sx, -sy), 0.085, 0.014, m['iron'])
B.add('feet', K.merge(*[K.box((0.14, 0.14, 0.025), (sx * (W / 2 - 0.02), sy * (D / 2 - 0.02), 0.0125)) for sx in (-1, 1) for sy in (-1, 1)]), m['iron'])
bl = {(0, -1): [], (0, 1): [], (-1, 0): [], (1, 0): []}
for i in range(nb):
    z = Z0 + h * (i + 0.5)
    for s in (-1, 1):
        for sy in (-1, 1):
            bl[(0, sy)].append((s * (W / 2 - 0.035), sy * (D / 2 + 0.011), z))
        for sy in (-1, 1):
            bl[(s, 0)].append((s * (W / 2 + 0.011), sy * (D / 2 - 0.035), z))
B.add('leg_bolts', K.merge(*[MK.hexbolts(v, (k[0], k[1], 0), 0.015, 0.011) for k, v in bl.items()]), m['iron'], 'Details')

# ---------- внутри: дно, решётка на 6 гнёзд, медные контакты ----------
ZB = Z1 - 0.265                        # дно гнёзд
B.add('tray_floor', K.box((W - 2 * T - 0.01, D - 2 * T, 0.02), (0, 0, ZB - 0.01)), m['floor'])
PX, PY = 0.32, 0.33
gz, gh = ZB + 0.075, 0.15
board('grid_x', (-W / 2 + T, 0, gz), (W / 2 - T, 0, gz), 0.024, gh, (0, 0, 1), m['grid'])
for s in (-1, 1):
    board('grid_y%d' % s, (s * PX / 2, -D / 2 + T, gz + 0.001), (s * PX / 2, D / 2 - T, gz + 0.001), 0.024, gh, (0, 0, 1), m['grid'])
SLOT = [(-PX + i * PX, (-0.5 + j) * PY) for j in range(2) for i in range(3)]
B.add('contacts', K.merge(*[K.box((0.05, 0.09, 0.012), (x + s * 0.06, y, ZB + 0.006)) for x, y in SLOT for s in (-1, 1)]), m['cu'])

# ---------- батареи (как bat_lead: 0,22 × 0,13 × 0,2 м) ----------
for k, (x, y) in enumerate(SLOT):
    nd = 'bat_%d' % (k + 1)
    z = ZB + 0.013
    B.node(nd, (x, y, z))
    B.add(nd + '_case', K.box((0.22, 0.135, 0.165), (x, y, z + 0.0825), r=0.01), m['bcase'], nd)
    B.add(nd + '_lid', K.merge(K.box((0.228, 0.143, 0.034), (x, y, z + 0.178), r=0.008), K.box((0.13, 0.04, 0.012), (x, y + 0.03, z + 0.199))), m['blid'], nd)
    B.add(nd + '_terms', K.merge(*[K.box((0.042, 0.042, 0.026), (x + s * 0.078, y - 0.036, z + 0.205), r=0.005) for s in (-1, 1)]), m['cu'], nd)
    st = K2.ribbon([(-0.121, 0.13), (-0.121, 0.185), (-0.1, 0.213), (-0.03, 0.221), (0.03, 0.221), (0.1, 0.213), (0.121, 0.185), (0.121, 0.13)], 0.018, 0.046, 0.008)
    geo.move(st, Vector((x, y, z)))
    B.add(nd + '_strap', st, m['strap'], nd)

# ---------- крышка: кадр узла — своя X по петлям, поворот 0° = закрыта ----------
B.node('lid', (0, D / 2, Z1), (LID_OPEN, 0, 0))
LW, LD = W + 0.01, D + 0.04                # крышка уже на 4 см: при повороте не задевает фонарь


def lid_part(nm, bm, mat, nd='lid', sh=(0, 0, 0)):
    return MK.add_framed(B, nm, IT.xf(bm, MLID), MLID @ Matrix.Translation(sh), mat, nd)


for i in range(3):
    w = LD / 3
    lid_part('lid_board%d' % i, K.box((LW + rnd.uniform(-0.012, 0.012), w - 0.003, 0.034), (0, -w * (i + 0.5) + 0.01, 0.022), r=0.006), m['lid'],
             sh=(rnd.uniform(-2, 2), rnd.uniform(-1, 1), 0))
CLT = MLID @ Matrix.Rotation(math.radians(90), 4, 'Z')
for s in (-1, 1):                      # планки на изнанке — между стенками, когда крышка закрыта
    MK.add_framed(B, 'lid_cleat%d' % s, IT.xf(K.box((0.07, LD - 0.24, 0.026), (s * 0.385, -LD / 2 + 0.01, -0.006), r=0.005), MLID), CLT, m['grid'], 'lid')
lid_part('lid_edge', K.merge(K.box((LW + 0.02, 0.012, 0.05), (0, -LD + 0.005, 0.022)), K.box((LW + 0.02, 0.07, 0.008), (0, -LD + 0.04, 0.043))), m['iron'])
STR = MLID @ Matrix.Rotation(math.radians(90), 4, 'Z')
MK.add_framed(B, 'lid_straps', IT.xf(K.merge(*[K.box((0.06, 0.5, 0.01), (s * 0.34, -0.24, 0.044)) for s in (-1, 1)]), MLID), STR, m['iron'], 'lid')
lid_part('lid_hasp', K.merge(K.box((0.08, 0.012, 0.12), (0, -LD - 0.006, -0.02), r=0.005)), m['iron'])
for s in (-1, 1):
    MK.rod(B, 'hinge_%d' % s, (s * 0.34 - 0.06, D / 2 + 0.012, Z1 + 0.004), (s * 0.34 + 0.06, D / 2 + 0.012, Z1 + 0.004), 0.02, m['iron'], 'Details', seg=16)
B.add('hasp_staple', K.merge(K.box((0.1, 0.012, 0.1), (0, -D / 2 - 0.006, Z1 - 0.085), r=0.004), K.box((0.018, 0.035, 0.05), (0, -D / 2 - 0.025, Z1 - 0.07), r=0.005)), m['iron'], 'Details')

# ---------- ручки из каната по бокам ----------
for s in (-1, 1):
    x = s * (W / 2 + 0.004)
    pts = [(x - s * 0.01, -0.135, 0.6)] + [(x + s * (0.02 + 0.035 * math.sin(math.pi * k / 12)), -0.13 * math.cos(math.pi * k / 12), 0.6 - 0.1 * math.sin(math.pi * k / 12) ** 0.8)
                                            for k in range(13)] + [(x - s * 0.01, 0.135, 0.6)]
    B.add('rope_handle%d' % s, K.HQ['raw_tube'](pts, 0.019, 10, cap=False), m['rope'], 'Details')
    B.add('rope_wash%d' % s, K.merge(*[K.HQ['raw_disc']((x + s * 0.004, y_, 0.6), 0.034, 0.01, 'X', 16) for y_ in (-0.13, 0.13)]), m['iron'], 'Details')

# ---------- шест с крюком, фонарик ----------
QX, QY, QH = W / 2 + 0.155, 0.26, 1.66     # шест на 8 см дальше от крышки
MK.log(B, 'pole', (QX, QY, 0.0), (QX, QY, QH), 0.042, [m['pole'], m['pole_e']], seed=3, wobble=0.05)
for z in (0.32, 0.66):                 # скобы держат шест у стенки
    B.add('pole_clamp%d' % int(z * 100), K.merge(K.HQ['raw_lathe']([(0.041, -0.022), (0.052, -0.022), (0.052, 0.022), (0.041, 0.022), (0.041, -0.022)], 32, 'Z', None, None, False, False)), m['iron'])
    bpy.context.view_layer.update()
    o = B.it.parts[-1]
    o.data.transform(Matrix.Translation((QX, QY, z)))
    B.add('pole_plate%d' % int(z * 100), K.merge(K.box((0.012, 0.2, 0.044), (W / 2 + 0.014, QY, z)), K.box((QX - W / 2 - 0.05, 0.04, 0.03), ((W / 2 + QX - 0.04) / 2, QY, z))), m['iron'], 'Details')
HKY, HKZ = QY - 0.2, QH - 0.1
hook = K2.spline([(QX, QY - 0.03, HKZ - 0.12), (QX, QY - 0.06, HKZ - 0.03), (QX, QY - 0.12, HKZ + 0.03), (QX, HKY, HKZ), (QX, HKY - 0.012, HKZ - 0.03)], 4)
B.add('hook', K.HQ['raw_tube'](hook, 0.012, 8), m['iron'])
B.add('hook_band', K.HQ['raw_tube']([(QX, QY, HKZ - 0.15), (QX, QY, HKZ - 0.09)], 0.05, 32, cap=True), m['iron'])
B.node('lamp', (QX, HKY, HKZ - 0.01))
W2, G = 0.065, 0.17
zt = HKZ - 0.075                       # верх крышки фонаря
zg = zt - 0.085 - G                    # низ стёкол
ring = K.HQ['raw_torus'](0.034, 0.007, seg=24, rseg=6)
ring.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
geo.move(ring, Vector((QX, HKY, HKZ - 0.045)))
roof = K.HQ['raw_lathe']([(0.0, 0.0), (0.03, 0.0), (0.135, -0.07), (0.135, -0.085), (0.0, -0.085)], 4)
roof.transform(Matrix.Rotation(math.radians(45), 4, 'Z'))
geo.move(roof, Vector((QX, HKY, zt)))
fr = [ring, roof, K.box((2 * W2 + 0.03, 2 * W2 + 0.03, 0.03), (QX, HKY, zg - 0.015), r=0.006)]
fr += [K.box((0.016, 0.016, G), (QX + sx * W2, HKY + sy * W2, zg + G / 2)) for sx in (-1, 1) for sy in (-1, 1)]
B.add('lamp_frame', K.merge(*fr), m['iron'], 'lamp', smooth=False)
B.add('lamp_glass', K.box((2 * W2 - 0.008, 2 * W2 - 0.008, G), (QX, HKY, zg + G / 2)), m['lamp'], 'lamp')

# цепочка крышки (слева): от стенки к боковине крышки
ch0 = Vector((-W / 2 + 0.02, 0.08, Z1 - 0.03))
ch1 = MLID @ Vector((-LW / 2 + 0.05, -0.36, 0.0))
mid = (ch0 + ch1) / 2 + Vector((0, -0.03, -0.07))
B.node('lid_chain', tuple(ch0))       # отдельный узел: когда крышка закрыта, игра его прячет
B.add('lid_chain', K.HQ['raw_tube'](K2.spline([tuple(ch0), tuple(mid), tuple(ch1)], 5), 0.009, 6), m['iron'], 'lid_chain')

# ---------- пустышки ----------
B.empty('use', (-0.22, -0.8, 0), K.FACE_N)       # чуть левее: герой не закрывает батареи от камеры
B.empty('bubble', (0.0, 0.0, 2.1))
B.empty('ready', (0.0, 0.0, 1.75))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'supply_box.blend'))

# Старый забор огорода — точка ручной добычи (Каталог 2.7, ТЗ 7.4): секция 2 × 0,15 × 1,1 м, два варианта.
#   fence_old_a — ровная секция;
#   fence_old_b — покосившаяся: секция перекошена и завалена назад, одна доска висит на верхней проволоке.
# Стадии: «стоит» → секция распадается за 0,5 с → две ямки от столбиков (декаль decal) гаснут за 30 с.
#
# Запуск (из корня репозитория):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b --factory-startup --python art/source/fence_old/build_fence_old.py --python-exit-code 1 -- [кадры]
# Выгрузка — общий контейнер ресурсов двора (валежник, старый забор, поддоны): art/export/yard_sources.glb,
#   "$B" -b --factory-startup --python art/source/yard_sources/export_yard_sources.py --python-exit-code 1
#   (команды проверки — в заголовке art/source/yard_sources/export_yard_sources.py)
# Кадры (по умолчанию все): closeup work pull day8 day20 night20 sil dirs side rear stages points
# Куда рендерить: переменная YARD_RENDERS (по умолчанию временная папка сборщика), подпапка fence_old.
#
# Образец из нашего мира — низкий деревенский забор огорода: широкие серые доски сплошняком, с щелями и ровным
# верхом, на двух прожилинах; столбики из кругляка. Доски держатся не на гвоздях, а на трёх нитях ржавой вязальной
# проволоки — вверху, посередине и внизу; концы нитей закручены на столбиках (отсюда первая проволока). Запоминающаяся
# деталь — скрутка на правом столбике с хвостом, торчащим наружу и вверх. От штакетника у ворот (высокий, редкий, узкие планки
# с острыми верхушками) отличается сразу: ниже, сплошной, ровный верх, широкие доски.
# Тона: светлые выгоревшие доски / тёмные столбики и прожилины / облезлая голубая краска на трёх досках; проволока —
# ржавая, по светлым доскам читается тремя рыжими линиями.
# Оси: лицевая сторона (столбики, прожилины, проволока) — к камере (−Y, юг), право — +X, верх — +Z.
# Корень каждого варианта — на земле в центре секции. Секции ставятся вплотную в ряд через 2 м (ТЗ 3.4):
# столбики стоят внутри секции (x = ±0,88), у стыка двух секций — пара столбиков.
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'faces', 'check_mower')]:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, geo, preview as P, shelter as SH
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, world_normal, combxyz, vm
from lib.toon import toon_mat, worn
from lib import look, look_s2
# стиль «фактуры» (направление D, 2026-12-06): доски — wood_bleached вдоль волокон, старые столбы и прожилины —
# wood_dark_oily, проволока — rust_iron (вид 'wire' из look.py); голубая краска и наши пятна остаются нашими
look_s2.install()
look.set_model({
    'Board': dict(kind='gen', tile='wood_bleached', width=0.5, along='X', sat=0.3, base='#DEDBD3', target='#D6D2C9',
                  k=1.0, lo=0.2, keep=(0.05, 0.05), cav=0.55, edge=0.25, bump=0.8),
    'OldTimber': dict(kind='gen', tile='wood_dark_oily', width=0.55, along='X', sat=0.6, base='#6E655B', k=1.0,
                      cav=0.55, edge=0.3, bump=0.8),
    'PostEnd': dict(kind='own'),
    'Wire': dict(kind='wire'),
})
GRAIN = 0.3 if look.ON else 1.0

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FRAMES = [a for a in args if '=' not in a]
MODEL = 'fence_old'
OUT = os.path.join(os.environ.get('YARD_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/props_yard'),
                   MODEL)
os.makedirs(OUT, exist_ok=True)
rad = math.radians

sc = P.setup_scene((1920, 1080), 32)
SPACE = geo.empty('pv.space', size=0.1)
toon.set_space(SPACE)

# ---------- размеры (метры) ----------
POST_X, POST_R, POST_Y, POST_H = 0.88, 0.062, -0.035, 1.17      # столбики: ось, радиус, высота над землёй
RAIL_Z = (0.30, 0.82)                                            # прожилины: центры по высоте
RAIL_Y0, RAIL_Y1, RAIL_H = -0.048, -0.002, 0.085                 # прожилины: от лица до досок, высота сечения
BOARD_Y0, BOARD_T = 0.0, 0.030                                   # доски: передняя плоскость, толщина
BOARD_Z0, BOARD_TOP = 0.05, 1.08                                 # низ досок, верх (ровный, ±2 см)
WIRE_Z = (0.95, 0.56, 0.16)                                      # нити проволоки: верх, середина, низ
WIRE_R, WIRE_Y = 0.0065, -0.007                                  # проволока толще настоящей вдвое-втрое
X0, X1 = -0.98, 0.98                                             # края досок (зазор 4 см до соседней секции)

# ---------- материалы ----------
M = toon_mat
DIRT = hx('#5E5843')
MOSS = dict(dist=0.03, amt=0.7, brk=0.48, col=hx('#66733A'), col2=hx('#8A9448'), scale=5.0)
PAINT, PAINT_FADE, PAINT_EDGE = hx('#7EADD2'), hx('#A6C8E0'), hx('#5F8CB0')
ROT_COL = hx('#857A68')


def paint_extra(nt, po, pr, c):
    """Облезлая голубая краска на досках со свойством 'paint' = 1: крупные пятна, сверху выгорела светлее,
    по краю пятна — тёмная кайма отставшей краски."""
    pa = SH.obj_attr(nt, 'paint')
    t = SH.obj_attr(nt, 'tone')
    po2 = vm(nt, 'ADD', po, vm(nt, 'MULTIPLY', combxyz(nt, t, t, t), (3.3, 7.1, 1.9)))
    n = noise(nt, po2, 4.0, 2.0, (5.0, 2.0, 1.0), stretch=(0.45, 1.0, 1.0))
    m = fm(nt, 'MULTIPLY', maprange(nt, n, 0.47, 0.485, 0.0, 1.0), pa)
    rim = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', maprange(nt, n, 0.43, 0.47, 0.0, 1.0), fm(nt, 'SUBTRACT', 1.0, m)), pa)
    c = mixc(nt, fm(nt, 'MULTIPLY', rim, 0.35), c, mixc(nt, 1.0, c, (0.70, 0.68, 0.64, 1), 'MULTIPLY'))
    zz = sepxyz(nt, pr)[2]
    pc = mixc(nt, maprange(nt, zz, 0.4, 1.05, 0.0, 0.75), PAINT, PAINT_FADE)
    pc = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, n, 0.485, 0.50, 1.0, 0.0), 0.6), pc, PAINT_EDGE)
    c = mixc(nt, m, c, pc)
    # низ досок подгнил: тёмная полоса 10–15 см от земли, край неровный (поверх краски — краска там облезла)
    rn = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po2, 9.0, 2.0, (2.0, 7.0, 3.0)), 0.5), 0.07)
    rot = maprange(nt, fm(nt, 'ADD', zz, rn), 0.17, 0.11, 0.0, 0.75)
    return mixc(nt, rot, c, ROT_COL)


M_BOARD = M('Board', build=SH.wood(hx('#DEDBD3'), hx('#ACA79C'), hx('#EAE8E2'), DIRT, 0.04, 0.26, grain=0.13 * GRAIN,
                                   gscale=2.6, seed=1.0, tone=0.35, tone_col=hx('#CBC6BC'), edge_col=hx('#E4E2DB'),
                                   edge_thr=0.5, knots=0.7, fade_amt=0.5, dirt_amt=0.8,
                                   cracks=dict(scale=4.0, width=0.022, region=0.58, col=hx('#6E675C'), amt=0.55),
                                   moss=dict(MOSS, amt=0.6), extra=paint_extra))
M_TIMBER = M('OldTimber', build=SH.wood(hx('#6E655B'), hx('#524A42'), hx('#8A8278'), DIRT, 0.0, 0.25, grain=0.14 * GRAIN,
                                        gscale=3.0, seed=2.0, tone=0.35, edge_col=hx('#8F887E'), knots=0.5,
                                        cracks=dict(scale=7.0, width=0.03, region=0.5, col=hx('#3E3832')),
                                        moss=MOSS))
M_POST_END = M('PostEnd', build=SH.end_grain(hx('#8F887C'), hx('#7A7266'), hx('#4E463C'), DIRT, 0.0, 0.25,
                                             ring_step=0.012))
M_WIRE = M('Wire', build=worn(hx('#8F4D2A'), hx('#6A3820'), hx('#A8613A'), hx('#5A3020'), -1, -1, edge_thr=0.6,
                              nscale=14.0, seed=4.0, fade_amt=0.35, dirt_amt=0.0), gloss=0.1)
# ---------- помощники ----------
def bm_chamfer_box(size, r):
    """Коробка size с фаской r на всех рёбрах: 26 граней, 44 треугольника (geo.bm_roundbox с той же фаской даёт
    сетку 108 треугольников). Грани фаски помечены 'edge' — по ним стирается краска и светлеют края."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    res = bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=1, affect='EDGES',
                          profile=0.5, clamp_overlap=True)
    for f in res['faces']:
        f[elay] = 1.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


VAR = {}


def new_variant(name, T):
    root = geo.empty('pv.' + name, size=0.3, props={'variant_root': name, 'model': MODEL})
    pv = {}
    for nd in ('Body', 'board_pull', 'wire_coil', 'Details', 'decal'):
        pv[nd] = geo.empty('pv.%s.%s' % (name, nd), root, props={'export_node': nd, 'model': MODEL, 'variant': name})
    VAR[name] = dict(root=root, pv=pv, rnd=random.Random(len(name) * 11), T=T)
    return VAR[name]


def part(v, name, bm, mats, node, uvw=1.0, M=None, smooth=True, wnormal=True, **props):
    pr = {'node': node, 'uvw': uvw, 'model': MODEL, 'variant': v['root']['variant_root'], 'tone': v['rnd'].random()}
    pr.update(props)
    ob = geo.mk_obj(name, bm, mats, v['pv'][node], smooth=smooth, wnormal=wnormal, props=pr)
    if M is not None:
        bpy.context.view_layer.update()
        ob.matrix_basis = v['pv'][node].matrix_world.inverted() @ M
    return ob


def beam(v, name, p0, p1, w, h, mats, node, r=0.006, uvw=1.0, roll=0.0, M0=None, back=False, chip=None, **props):
    """Брус / доска между p0 и p1 (волокна вдоль X); w — поперёк по горизонтали, h — толщина.
    back — грани, смотрящие на север (их не видно с игровой камеры), получат мало места в атласе.
    chip = (сторона ±1, глубина) — сколотый верх: конец +X срезан наискосок к краю этой стороны."""
    Mw, L = SH.beam_frame(p0, p1, roll=roll)
    bm = bm_chamfer_box((L, w, h), r)
    if chip:
        side, depth = chip
        for vt in bm.verts:
            if vt.co.x > L / 2 - r - 1e-4:
                s_ = side * vt.co.y / (w / 2)
                vt.co.x -= depth * max(0.0, (s_ + 0.15) / 1.15)
    if back:
        SH.mark_back(bm, axis=(Mw.inverted().to_3x3() @ Vector((0, 1, 0))).normalized())
    return part(v, name, bm, mats, node, uvw=uvw, M=Mw if M0 is None else M0 @ Mw, beam=1, **props)


WIRE_UVW = 0.45                                          # проволока ровно-ржавая: мало места в атласе


def coil(v, name, cx, cy, z, start_ang, turns, rise, tail, tail_up, node='Details'):
    """Скрутка: проволока делает turns витков вокруг столбика (ось cx, cy) от угла start_ang, поднимаясь на rise,
    и кончается хвостом из двух свитых концов длиной tail (наружу и вверх на tail_up)."""
    T = v['T']
    R = POST_R + WIRE_R * 1.1
    n = max(6, int(abs(turns) * 6))
    pts = []
    for i in range(n + 1):
        a = start_ang + 2 * math.pi * turns * i / n
        pts.append(Vector((cx + R * math.cos(a), cy + R * math.sin(a), z + rise * i / n)))
    a_end = start_ang + 2 * math.pi * turns
    out = Vector((math.cos(a_end), math.sin(a_end), 0))
    tng = Vector((-math.sin(a_end), math.cos(a_end), 0))
    if tail > 0:
        p = pts[-1]
        for k, (fo, fu, ft) in enumerate(((0.30, 0.12, 0.12), (0.20, 0.38, 0.05), (0.10, 0.50, -0.05))):
            p = p + out * tail * fo + Vector((0, 0, tail_up * fu)) + tng * tail * ft
            pts.append(p)
    bm = geo.bm_tube([T @ p for p in pts], WIRE_R, seg=4)
    return part(v, name, bm, M_WIRE, node, uvw=WIRE_UVW, smooth=True, wnormal=False, keep_bottom=1,
                tube=1, sides=4, rings=len(pts) - 1)


def strand(v, name, xa, xb, z, sag=0.012, broken=None, node='Details'):
    """Нить проволоки поперёк досок от столбика к столбику (по лицу досок), чуть провисает.
    broken = x — нить оборвана в этой точке, конец завился и свисает."""
    T = v['T']
    pts = []
    xe = xb if broken is None else broken
    n = 5
    for i in range(n + 1):
        x = xa + (xe - xa) * i / n
        t = (x - xa) / (xb - xa)
        pts.append(Vector((x, WIRE_Y, z - sag * math.sin(math.pi * t))))
    if broken is not None:
        p = pts[-1]
        for d in (Vector((0.03, -0.02, -0.03)), Vector((0.01, -0.03, -0.05)), Vector((-0.02, -0.02, -0.04))):
            p = p + d
            pts.append(p)
    bm = geo.bm_tube([T @ p for p in pts], WIRE_R * 0.9, seg=3)
    return part(v, name, bm, M_WIRE, node, uvw=WIRE_UVW, smooth=True, wnormal=False, keep_bottom=1,
                tube=1, sides=3, rings=len(pts) - 1)


def boards_layout(seed):
    rnd = random.Random(seed)
    out = []
    x = X0
    while x < X1 - 0.08:
        w = rnd.uniform(0.15, 0.21)
        w = min(w, X1 - x)
        out.append((x + w / 2, w, BOARD_TOP + rnd.uniform(-0.022, 0.018), rnd.uniform(-1.2, 1.2)))
        x += w + rnd.uniform(0.014, 0.032)
    return out


def build_section(v, seed, pull_x, paint_idx, hanging=False, chips=(), tail_deg=-70.0):
    """Столбики, прожилины, доски (одна — узел board_pull), проволока со скрутками. pull_x = None — рвут крайнюю
    доску у правого столбика (первая слева от него, её не закрывает столбик). chips — {номер доски: (сторона,
    глубина)} сколотых верхов. tail_deg — куда смотрит хвост верхней правой скрутки (угол в плане)."""
    T = v['T']
    rnd = random.Random(seed)
    info = {}
    # столбики из кругляка: торец сверху, низ уходит в землю
    for sx, tilt in ((-1, rnd.uniform(-1.5, 1.5)), (1, rnd.uniform(-1.5, 1.5))):
        p0 = T @ Vector((sx * POST_X, POST_Y, -0.06))
        p1 = T @ Vector((sx * POST_X + math.sin(rad(tilt)) * POST_H, POST_Y, POST_H))
        Mw, L = SH.beam_frame(p0, p1)
        bm = SH.bm_log(L, POST_R * 1.05, POST_R * 0.95, seg=9, rings=3, wobble=0.08, rnd=random.Random(seed + sx))
        part(v, 'Post', bm, [M_TIMBER, M_POST_END], 'Body', uvw=1.0, M=Mw, beam=1)
        if sx > 0:
            info['post_r'] = (p0, p1)
    # прожилины на лице столбиков
    for i, z in enumerate(RAIL_Z):
        yc = (RAIL_Y0 + RAIL_Y1) / 2
        beam(v, 'Rail', T @ Vector((X0 + 0.02, yc, z + 0.004 * i)), T @ Vector((X1 - 0.02, yc, z - 0.004 * i)),
             RAIL_Y1 - RAIL_Y0, RAIL_H, M_TIMBER, 'Body', r=0.008)
    # доски
    lay = boards_layout(seed)
    if pull_x is None:
        pull = max(i for i, (x, w, top, tilt) in enumerate(lay) if x + w / 2 < POST_X - POST_R * 0.6)
    else:
        pull = min(range(len(lay)), key=lambda i: abs(lay[i][0] - pull_x))
    for i, (x, w, top, tilt) in enumerate(lay):
        if hanging and i == pull:
            info['hang'] = (x, w, top)
            continue
        yb = BOARD_Y0 + BOARD_T / 2
        p0 = T @ Vector((x - math.sin(rad(tilt)) * 0.5, yb, BOARD_Z0))
        p1 = T @ Vector((x + math.sin(rad(tilt)) * 0.5, yb, top))
        node = 'board_pull' if i == pull else 'Body'
        # у board_pull изнанка не сжата: когда герой отгибает доску, северная грань смотрит в камеру
        ob = beam(v, 'Board', p0, p1, w, BOARD_T, M_BOARD, node, r=0.007, back=(node == 'Body'),
                  chip=dict(chips).get(i), paint=1 if i in paint_idx else 0)
        if i == pull:
            info['pull'] = (x, w, top, ob)
    # проволока: нити по лицу досок, скрутки на столбиках (верх и низ — справа, середина — слева)
    for k, z in enumerate(WIRE_Z):
        right_coil = k != 1
        xa, xb = -POST_X + POST_R * 0.6, POST_X - POST_R * 0.6
        if hanging and k == 2:
            strand(v, 'Wire', xa, xb, z, broken=info['hang'][0] - 0.10)    # нижняя нить оборвана у висящей доски
        else:
            strand(v, 'Wire', xa, xb, z)
        a_r = math.atan2(WIRE_Y - POST_Y, -1.0)                              # нить приходит к правому столбику слева
        a_l = math.atan2(WIRE_Y - POST_Y, 1.0)
        if right_coil:
            long_tail = k == 0
            # у верхней скрутки хвост торчит к камере и вверх; эта скрутка — свой узел wire_coil (её разматывают)
            turns = 2.0 + ((math.radians(tail_deg) - a_r) % (2 * math.pi)) / (2 * math.pi) if long_tail else 2.0
            coil(v, 'WireCoil', POST_X, POST_Y, z - 0.02, a_r, turns, 0.045, 0.19 if long_tail else 0.05,
                 0.18 if long_tail else 0.0, node='wire_coil' if long_tail else 'Details')
            if long_tail:
                info['coil_z'] = z - 0.02 + 0.045 / 2
            if not (hanging and k == 2):
                coil(v, 'WireLoop', -POST_X, POST_Y, z - 0.005, a_l, -1.0, 0.012, 0.0, 0.0)
        else:
            coil(v, 'WireCoil', -POST_X, POST_Y, z - 0.02, a_l, -2.0, 0.045, 0.05, 0.0)
            coil(v, 'WireLoop', POST_X, POST_Y, z - 0.005, a_r, 1.0, 0.012, 0.0, 0.0)
    return info


# ======================================================================================================
# ---------- вариант а: ровная секция ----------
A = new_variant('fence_old_a', Matrix.Identity(4))
INFO_A = build_section(A, 3, pull_x=None, paint_idx={1, 2, 6}, chips={0: (1, 0.05), 3: (-1, 0.04)}, tail_deg=-70.0)
xp, wp, tp, obp = INFO_A['pull']
# доска, которую рвёт герой: он упирается ногой в нижнюю прожилину и тянет верх доски на себя; прожилины стоят
# перед досками, поэтому доска переламывается через верхний задний край верхней прожилины — верх идёт к герою,
# низ уходит назад, гвозди вылезают. Там и шарнир
A['pull_pivot'] = (Vector((xp, BOARD_Y0, RAIL_Z[1] + RAIL_H / 2)), (0, 0, 0))
# use — у правого края секции, с юга и сбоку от доски (за правым столбиком), лицом на запад-северо-запад: с игровой
# камеры видно и героя в профиль, и доску, и как её верх идёт к нему
A['use'] = (Vector((1.15, -0.45, 0.0)), Vector((xp - 0.15, -0.10, 0.0)))

# ---------- вариант б: покосившаяся, доска висит на проволоке ----------
SHEAR = Matrix.Identity(4)
SHEAR[0][2] = math.tan(rad(8.0))                     # перекос: верх уехал вправо на 15 см
T_B = Matrix.Rotation(rad(-4.0), 4, 'X') @ SHEAR       # и завален назад (на север) на 4°
B = new_variant('fence_old_b', T_B)
INFO_B = build_section(B, 8, pull_x=0.42, paint_idx={0, 3, 4}, hanging=True, chips={2: (1, 0.05), 6: (-1, 0.04)},
                       tail_deg=-110.0)
hx_, hw, htop = INFO_B['hang']
H = T_B @ Vector((hx_ - 0.02, WIRE_Y, WIRE_Z[0] - 0.01))            # петля на верхней нити
HANG = rad(27.0)
hl = htop - BOARD_Z0 - 0.06
Mh = Matrix.Translation(H + Vector((0, -0.062, 0))) @ Matrix.Rotation(HANG, 4, 'Y')
B['pull_pivot'] = (H + Vector((0, -0.062, 0)), (0, HANG, 0))
# доска висит лицом к камере перед прожилинами; в осях доски волокна (X) идут вниз от петли, ширина — вдоль X мира,
# толщина — вдоль Y мира
R0 = Matrix(((0, 1, 0, 0), (0, 0, -1, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))
bmh = bm_chamfer_box((hl, hw, BOARD_T), 0.007)
geo.move(bmh, (hl / 2 - 0.07, 0, 0))
SH.mark_back(bmh, axis=((Mh @ R0).inverted().to_3x3() @ Vector((0, 1, 0))).normalized())
obh = part(B, 'Board', bmh, M_BOARD, 'board_pull', uvw=1.0, M=Mh @ R0, beam=1, paint=0)
loop_pts = [H, H + Vector((0.012, -0.03, 0.012)), H + Vector((0.0, -0.062, 0.018)),
            H + Vector((-0.012, -0.075, 0.0)), H + Vector((-0.006, -0.05, -0.016)), H + Vector((0.0, -0.01, -0.01))]
part(B, 'WireLoop', geo.bm_tube(loop_pts, WIRE_R, seg=4), M_WIRE, 'Details', smooth=True, wnormal=False,
     keep_bottom=1)
B['use'] = (Vector((0.70, -0.58, 0.0)), Vector((0.26, 0.0, 0.0)))
for v in (A, B):
    v['size'] = (2.0, 0.5)


# ---------- декаль «разобрана»: ямки от столбиков, полоса примятой жёлтой травы и щепки ----------
def vnoise(h, w, cells, rnd):
    gy, gx = cells
    g = np.array([[rnd.random() for _ in range(gx + 3)] for _ in range(gy + 3)], dtype=np.float32)
    ys = np.linspace(1, gy + 1, h, endpoint=False)
    xs = np.linspace(1, gx + 1, w, endpoint=False)
    yi, xi = ys.astype(int), xs.astype(int)
    ty, tx = ys - yi, xs - xi
    ty = ty * ty * (3 - 2 * ty)
    tx = tx * tx * (3 - 2 * tx)
    a = g[np.ix_(yi, xi)]; b = g[np.ix_(yi, xi + 1)]; c = g[np.ix_(yi + 1, xi)]; d = g[np.ix_(yi + 1, xi + 1)]
    return (a * (1 - tx) + b * tx) * (1 - ty[:, None]) + (c * (1 - tx) + d * tx) * ty[:, None]


def srgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32)


DEC_W, DEC_H, DEC_SIZE = 512, 128, (2.0, 0.5)


def make_decal(seed):
    rnd = random.Random(seed)
    h, w = DEC_H, DEC_W
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    X = (xx + 0.5) / w * DEC_SIZE[0] - DEC_SIZE[0] / 2          # метры, x вправо
    Y = DEC_SIZE[1] / 2 - (yy + 0.5) / h * DEC_SIZE[1]          # метры, y на север (строка 0 — север)
    n1 = vnoise(h, w, (3, 12), rnd)
    n2 = vnoise(h, w, (6, 24), rnd)
    col = np.zeros((h, w, 3), np.float32)
    alpha = np.zeros((h, w), np.float32)
    # полоса бледной примятой травы вдоль линии досок
    band = np.clip(1 - np.abs(Y - 0.015 + (n1 - 0.5) * 0.06) / 0.07, 0, 1) * np.clip((0.97 - np.abs(X)) / 0.05, 0, 1)
    band *= np.clip((n2 - 0.25) / 0.2, 0, 1)
    col[:] = srgb('#BFB47C')
    alpha = np.maximum(alpha, band * 0.6)
    for sx in (-1, 1):                                          # ямки от столбиков: тёмная середина, кольцо земли
        d = np.sqrt((X - sx * POST_X) ** 2 + (Y - POST_Y) ** 2) + (n2 - 0.5) * 0.04
        ring = np.clip((0.17 - d) / 0.05, 0, 1)
        hole = np.clip((0.075 - d) / 0.02, 0, 1)
        soil = srgb('#7A6649') * (1 - (n1[..., None] - 0.5) * 0.3)
        col = col * (1 - ring[..., None]) + soil * ring[..., None]
        col = col * (1 - hole[..., None]) + srgb('#3B2F24') * hole[..., None]
        alpha = np.maximum(alpha, ring * 0.92)
    for k in range(9):                                          # щепки и обрывки проволоки
        cx, cy = rnd.uniform(-0.8, 0.8), rnd.uniform(-0.12, 0.14)
        ang = rnd.uniform(0, math.pi)
        L = rnd.uniform(0.07, 0.15)
        wd = 0.007
        dx, dy = math.cos(ang), math.sin(ang)
        along = (X - cx) * dx + (Y - cy) * dy
        across = -(X - cx) * dy + (Y - cy) * dx
        m = np.clip(1 - np.abs(across) / wd, 0, 1) * (np.abs(along) < L / 2)
        c = srgb('#7E4A2C') if k % 4 == 0 else srgb('#C6BFAE')
        col = col * (1 - m[..., None]) + c * m[..., None]
        alpha = np.maximum(alpha, m * 0.85)
    return np.concatenate([col, alpha[..., None]], axis=2)


DEC_IMG = bpy.data.images.new('fence_old_decal', DEC_W, DEC_H, alpha=True)
DEC_IMG.colorspace_settings.name = 'sRGB'
DEC_IMG.pixels.foreach_set(np.ascontiguousarray(make_decal(5)[::-1]).astype(np.float32).ravel())
DEC_IMG.update()
DEC_IMG.pack()


def decal_mat():
    m = bpy.data.materials.new('DecalPreview')
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    g = nt.nodes.new('ShaderNodeGroup')
    g.node_tree = toon.get_toon()
    for k in ('Raster', 'Gloss', 'Rim', 'EmitStrength'):
        g.inputs[k].default_value = 0.0
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = DEC_IMG
    nt.links.new(t.outputs['Color'], g.inputs['Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(t.outputs['Alpha'], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(g.outputs['Shader'], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    return m


M_DECAL = decal_mat()
for nm, v in VAR.items():
    w, d = DEC_SIZE
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new((x, y, 0.004)) for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
    f = bm.faces.new(vs)
    for l in f.loops:
        l[uvl].uv = (0.0 if l.vert.co.x < 0 else 1.0, 0.0 if l.vert.co.y < 0 else 1.0)
    ob = geo.mk_obj('Decal', bm, M_DECAL, v['pv']['decal'], smooth=False, wnormal=False,
                    props={'node': 'decal', 'model': MODEL, 'variant': nm, 'decal': 1})
    ob.visible_shadow = False
    ob.hide_render = True

# ---------- узел board_pull, пустышки, расстановка превью ----------
def set_pivot(pvn, M):
    """Переставить шарнир узла, не сдвигая детали."""
    kids = [(o, o.matrix_world.copy()) for o in pvn.children]
    pvn.matrix_basis = M
    bpy.context.view_layer.update()
    for o, mw in kids:
        o.matrix_basis = pvn.matrix_world.inverted() @ mw


for nm, v in VAR.items():
    loc, rot = v['pull_pivot']
    set_pivot(v['pv']['board_pull'], Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4())
    # wire_coil: шарнир на оси правого столбика на высоте скрутки, локальная Z — вдоль оси столбика (размотать —
    # вращать вокруг неё)
    info = INFO_A if nm == 'fence_old_a' else INFO_B
    p0, p1 = info['post_r']
    ax = (p1 - p0).normalized()
    pc = p0 + ax * ((info['coil_z'] - p0.z) / ax.z)
    xx = (v['T'].to_3x3() @ Vector((1, 0, 0)))
    xx = (xx - ax * xx.dot(ax)).normalized()
    R = Matrix((xx, ax.cross(xx), ax)).transposed().to_4x4()
    set_pivot(v['pv']['wire_coil'], Matrix.Translation(pc) @ R)
    bpy.context.view_layer.update()
    tail_x = max((o.matrix_world @ Vector(c)).x for o in v['pv']['wire_coil'].children for c in o.bound_box)
    print('WIRE_COIL', nm, 'pivot', tuple(round(c, 3) for c in pc), 'tail max x %.3f' % tail_x)
    loc, look = v['use']
    d = look - loc
    geo.empty('pv.%s.use' % nm, v['root'], loc, (0, 0, math.atan2(d.x, -d.y)),
              props={'export_empty': 'use', 'model': MODEL, 'variant': nm})
    geo.empty('pv.%s.fx_dust' % nm, v['root'], v['T'] @ Vector((0.0, 0.0, 0.55)), (0, 0, 0),
              props={'export_empty': 'fx_dust', 'model': MODEL, 'variant': nm})

PLACE = {'fence_old_a': Vector((-1.3, 0.0, 0.0)), 'fence_old_b': Vector((1.3, 0.0, 0.0))}   # с зазором: затенение
# при общем запекании не переходит с секции на секцию
for nm, v in VAR.items():
    v['root'].location = PLACE[nm]
bpy.context.view_layer.update()


def desc(o):
    for c in o.children:
        yield c
        yield from desc(c)


def meshes(nm, nodes=('Body', 'board_pull', 'wire_coil', 'Details')):
    return [o for o in desc(VAR[nm]['root']) if o.type == 'MESH' and o.get('node') in nodes]


for nm in VAR:
    t = {}
    for o in meshes(nm, ('Body', 'board_pull', 'wire_coil', 'Details')):
        t[o['node']] = t.get(o['node'], 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('TRIS', nm, t, 'TOTAL', sum(t.values()))

# ---------- сцена превью ----------
SH.make_shelter_ground()
UA = VAR['fence_old_a']['root'].matrix_world
HERO_LOC = UA @ A['use'][0]
SH.make_hero_posed(HERO_LOC, UA @ A['use'][1], hands=UA @ Vector((xp + 0.04, -0.10, 1.0)), lean_deg=12)
OUTL = []
for i, nm in enumerate(VAR):
    OUTL.append((meshes(nm, ('Body', 'board_pull')), 1 + i * 2, True))
    OUTL.append((meshes(nm, ('Details', 'wire_coil')), 1 + i * 2, False))
OUTL.append((list(desc(P.ST['hero'])), 2, True))
P.setup_outline(OUTL)
for nm in VAR:
    for o in meshes(nm, ('decal',)):
        o.pass_index = 0
REST = {o.name: (o.matrix_basis.copy(), o.hide_render) for o in bpy.data.objects}
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, MODEL + '.blend'))
print('SAVED BLEND', MODEL)


# ======================================================================================================
# ---------- кадры ----------
def want(k):
    return not FRAMES or k in FRAMES


def path(n):
    return os.path.join(OUT, n + '.png')


def pose_reset(night=False, collected=False):
    for o in bpy.data.objects:
        if o.name in REST:
            o.matrix_basis = REST[o.name][0].copy()
            o.hide_render = REST[o.name][1]
    for nm in VAR:
        for o in meshes(nm, ('Body', 'board_pull', 'wire_coil', 'Details')):
            o.hide_render = collected
        for o in meshes(nm, ('decal',)):
            o.hide_render = not collected
    P.set_mode(night)
    bpy.context.view_layer.update()


def frame_dir(width, target, yaw_deg):
    cam = P.ST['cam']
    cam.data.type = 'PERSP'
    cam.data.lens = 18 / math.tan(P.FOV / 2)
    dist = width / (2 * math.tan(P.FOV / 2))
    off = Matrix.Rotation(rad(yaw_deg), 3, 'Z') @ Vector((0, -dist * math.cos(P.PITCH), dist * math.sin(P.PITCH)))
    cam.location = Vector(target) + off
    cam.rotation_euler = (math.pi / 2 - P.PITCH, 0, rad(yaw_deg))


def crop_around(src, dst, pts, pad=40, scale=3):
    px = [P.to_pixels(p) for p in pts]
    x0 = max(0, min(p[0] for p in px) - pad); x1 = min(1920, max(p[0] for p in px) + pad)
    y0 = max(0, min(p[1] for p in px) - pad); y1 = min(1080, max(p[1] for p in px) + pad)
    P.crop(src, dst, (x0, y0, x1, y1), scale)
    return (x0, y0, x1, y1)


def region(nm, pad=0.10, z=1.2):
    w, d = VAR[nm]['size']
    Mw = VAR[nm]['root'].matrix_world
    return [Mw @ Vector((sx * (w / 2 + pad), sy * (d / 2 + pad), zz)) for sx in (-1, 1) for sy in (-1, 1)
            for zz in (0.0, z)]


def render(name):
    P.render(path(name))


def _box_blur(a, r):
    k = 2 * r + 1
    for ax in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[ax] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax)
        a = (np.take(c, range(k, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - k), axis=ax)) / k
    return a


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def bw_check(src, sil, dst, box, groups):
    """Ч/б-проверка 20 м: яркость (Rec. 709 по sRGB) вещи по маске силуэта против травы рядом на солнечной стороне."""
    a = P._load(src)[:, :, :3]
    s = P._load(sil)[:, :, :3]
    Y = luma(a)
    mask_all = s.mean(axis=2) < 0.5
    for nm, gpts, reg in groups:
        px = [P.to_pixels(p) for p in reg]
        x0, x1 = min(p[0] for p in px), max(p[0] for p in px)
        y0, y1 = min(p[1] for p in px), max(p[1] for p in px)
        m = np.zeros_like(mask_all)
        m[y0:y1, x0:x1] = mask_all[y0:y1, x0:x1]
        obj = Y[m]
        gl = []
        for p_ in gpts:
            x, y = P.to_pixels(p_)
            gl.append(float(np.median(Y[y - 3:y + 4, x - 3:x + 4])))
        g = float(np.median(gl))
        print('BW_CHECK %s obj luma median %.0f p25 %.0f p75 %.0f | grass %.0f | contrast median %+.0f%% p75 %+.0f%%' % (
            nm, np.median(obj) * 255, np.percentile(obj, 25) * 255, np.percentile(obj, 75) * 255, g * 255,
            (np.median(obj) / g - 1) * 100, (np.percentile(obj, 75) / g - 1) * 100))
    x0, y0, x1, y1 = box
    gcrop = Y[y0:y1, x0:x1]
    gb = _box_blur(gcrop, 5)
    row = np.concatenate([gcrop, np.ones((gcrop.shape[0], 12)), gb], axis=1)
    row = np.repeat(np.repeat(row, 2, axis=0), 2, axis=1)
    rgba = np.ones(row.shape + (4,), dtype=np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = row
    P._save(rgba, dst)


ALL = [o for nm in VAR for o in meshes(nm)]
CENTER = (PLACE['fence_old_a'] + PLACE['fence_old_b']) / 2
REG_ALL = region('fence_old_a') + region('fence_old_b') + [HERO_LOC + Vector((0, 0, 1.8))]
GRASS = {nm: [VAR[nm]['root'].matrix_world @ Vector((x, y, 0)) for x, y in ((-0.6, -1.1), (0.0, -1.3), (0.6, -1.1))]
         for nm in VAR}

if want('closeup'):
    pose_reset()
    P.ST['hero'].location.z = -50                         # крупный план — без героя (он в кадре work)
    for k, nm in (('fence_old_a', '01a_closeup_a'), ('fence_old_b', '01b_closeup_b')):
        P.frame(2.9, PLACE[k] + Vector((0.0, 0.0, 0.55)))
        render(nm)
if want('work'):
    pose_reset()
    P.frame(2.6, HERO_LOC + Vector((-0.25, 0.25, 0.9)))
    render('02_work_hands')
if want('pull'):                                          # рывок с игровой камеры, 8 м: а — доска на 65°, б — тот же кадр
    tiles = []
    for nm in VAR:
        pose_reset()
        v = VAR[nm]
        if nm == 'fence_old_a':
            v['pv']['board_pull'].matrix_basis = v['pv']['board_pull'].matrix_basis @ Matrix.Rotation(rad(65), 4, 'X')
        else:
            Mu = v['root'].matrix_world
            loc, look = v['use']
            d = look - loc
            P.ST['hero'].location = Mu @ loc
            P.ST['hero'].rotation_euler = (0, 0, math.atan2(d.x, -d.y))
        bpy.context.view_layer.update()
        P.frame(8.0, PLACE[nm] + Vector((0.3, -0.2, 0.5)))
        render('_pull_' + nm)
        tiles.append(path('_pull_' + nm))
    P.montage(tiles, 2, path('02b_pull_8m_a65_b'))
    for f_ in tiles:
        os.remove(f_)
    pose_reset()
if want('day8'):
    pose_reset()
    P.frame(8.0, CENTER + Vector((0.0, -0.2, 0.6)))
    render('03_8m_day')
for key, night, nm in (('day20', False, '05_20m_day'), ('night20', True, '06_20m_night')):
    if want(key):
        pose_reset(night=night)
        P.frame(20.0, CENTER)
        render(nm)
        box = crop_around(path(nm), path(nm + '_crop_x3'), REG_ALL, pad=24, scale=3)
        if not night:                                     # замер — без героя: его фигура и тень не мешают
            P.ST['hero'].location.z = -50
            render('_day20')
            P.silhouette(True, keep=ALL)
            render('_sil20')
            P.silhouette(False)
            bw_check(path('_day20'), path('_sil20'), path(nm + '_bw'), box,
                     [(k, GRASS[k], region(k, 0.02)) for k in VAR])
            os.remove(path('_sil20'))
            os.remove(path('_day20'))
if want('sil'):
    pose_reset()
    P.frame(5.0, CENTER + Vector((0, 0, 0.5)))
    P.silhouette(True, keep=ALL)
    render('08_silhouette')
    P.silhouette(False)
if want('dirs'):
    tiles_day, tiles_sil = [], []
    for hd in (0, 45, 90, 135, 180, 225, 270, 315):
        pose_reset()
        for nm in VAR:
            VAR[nm]['root'].rotation_euler = (0, 0, rad(hd))
            VAR[nm]['root'].location = PLACE[nm] * 1.4          # повёрнутые секции не налезают друг на друга
        P.ST['hero'].location.z = -50
        bpy.context.view_layer.update()
        P.frame(20.0, CENTER)
        reg = [VAR[nm]['root'].location + Vector((x, y, z)) for nm in VAR for x in (-1.15, 1.15)
               for y in (-1.15, 1.15) for z in (0, 1.2)]
        render('_dir_%03d' % hd)
        crop_around(path('_dir_%03d' % hd), path('_dir_%03d_c' % hd), reg, pad=6, scale=2)
        tiles_day.append(path('_dir_%03d_c' % hd))
        P.silhouette(True, keep=ALL)
        render('_dirsil_%03d' % hd)
        P.silhouette(False)
        crop_around(path('_dirsil_%03d' % hd), path('_dirsil_%03d_c' % hd), reg, pad=6, scale=2)
        tiles_sil.append(path('_dirsil_%03d_c' % hd))
    P.montage(tiles_day, 4, path('09_dirs20_day'))
    P.montage(tiles_sil, 4, path('10_dirs20_sil'))
    pose_reset()
    for f_ in os.listdir(OUT):
        if f_.startswith('_dir'):
            os.remove(os.path.join(OUT, f_))
if want('side'):
    pose_reset()
    P.look_at(CENTER + Vector((-5.2, -3.6, 0.6)), CENTER + Vector((0.0, 0.0, 0.5)), fov_deg=36)
    render('11_side_ground')
if want('rear'):
    pose_reset()
    frame_dir(6.5, CENTER + Vector((0, 0, 0.5)), 180)
    render('13_rear')
if want('stages'):
    pose_reset(collected=True)
    P.frame(8.0, CENTER + Vector((0.0, -0.2, 0.6)))
    render('14_8m_dismantled')
    pose_reset()
    if os.path.exists(path('03_8m_day')):
        P.montage([path('03_8m_day'), path('14_8m_dismantled')], 2, path('15_stages_standing_dismantled'))
if want('points'):
    pose_reset()
    em = bpy.data.materials.new('MarkerMat')
    nt = em.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.85, 0.1, 1)
    e.inputs['Strength'].default_value = 3
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs['Surface'])
    tmat = bpy.data.materials.new('LabelMat')
    nt = tmat.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (0.02, 0.02, 0.05, 1)
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs['Surface'])
    mk = []
    for nm in VAR:
        for key in ('use', 'fx_dust', 'board_pull', 'wire_coil'):
            if key in ('board_pull', 'wire_coil'):
                ue = VAR[nm]['pv'][key]
            else:
                ue = [o for o in desc(VAR[nm]['root']) if o.get('export_empty') == key][0]
            loc = ue.matrix_world.translation
            mk.append(geo.mk_obj('Marker', geo.bm_ico(0.035, 2), em, None, loc, wnormal=False))
            if key == 'use':
                fwd = ue.matrix_world.to_3x3() @ Vector((0, -1, 0))
                mk.append(geo.mk_obj('Marker_dir', geo.bm_tube([loc + Vector((0, 0, 0.02)),
                                                                loc + fwd * 0.45 + Vector((0, 0, 0.02))], 0.015, seg=6),
                                     em, None, smooth=False, wnormal=False))
            cu = bpy.data.curves.new('Label', 'FONT')
            cu.body = nm[-1] + ': ' + key
            cu.size = 0.10
            lab = bpy.data.objects.new('Label', cu)
            sc.collection.objects.link(lab)
            lab.data.materials.append(tmat)
            lab.location = loc + Vector((0.06, -0.12, 0.05))
            lab.rotation_euler = (math.pi / 2 - P.PITCH, 0, 0)
            lab.visible_shadow = False
            mk.append(lab)
    P.ST['hero'].location.z = -50
    P.frame(5.5, CENTER + Vector((0, -0.3, 0.5)))
    render('16_points')
    for o in mk:
        bpy.data.objects.remove(o, do_unlink=True)
    pose_reset()
print('BUILD DONE')

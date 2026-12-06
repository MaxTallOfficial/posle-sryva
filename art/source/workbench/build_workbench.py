# Верстак убежища: workbench_0 (сломан, старт, износ «заброшенное») и workbench_1 (починен, ур. 1, «рабочее»).
# Одна сборка с параметром состояния: переход 0 → 1 за 2 с под облаком пыли выглядит как починка того же верстака
# (те же места досок, тисков, щита и столбов). В той же сцене — toolbox_old, ящик с инструментами прежнего хозяина
# (отдельный ассет, шаг 2 обучения).
#
# Запуск (из корня репозитория):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b --factory-startup --python art/source/workbench/build_workbench.py --python-exit-code 1 -- state=1 [кадры]
#   "$B" -b art/source/workbench/workbench_1.blend --python art/source/workbench/export_workbench.py --python-exit-code 1
#   (то же с state=0 и workbench_0.blend; ящик выгружается из workbench_0.blend)
# Кадры (по умолчанию все): closeup work day8 night8 day20 (+ ч/б-проверка и замер навеса) night20 closeup_night sil
#                           dirs side front rear points tb (ящик: закрыт, открыт, силуэты закрытого и открытого
#                           с игровой камеры 55°) pair (0 и 1 рядом, если отрендерены оба)
# Куда рендерить: переменная WB_RENDERS (по умолчанию временная папка сборщика), подпапки state0 / state1.
#
# Образец из нашего мира — деревенский столярный верстак под навесом: толстая столешница из досок на ногах из
# бруса с царгами и нижними перекладинами, слесарные тиски на углу, щит с инструментами за столом (на щите
# нарисованы силуэты инструментов — каждый висит на своём месте), навес из профлиста на двух столбах с подкосами.
# Запоминающаяся деталь — щит с нарисованными силуэтами: на сломанном верстаке инструментов нет, остались только
# тёмные силуэты и гвозди; на починенном инструменты висят на своих силуэтах, пустует только силуэт топора.
# Акцент — синяя краска тисков (примета верстака на всех уровнях).
# Оси: фасад — к камере (−Y, юг), право — +X (восток), верх — +Z. Корень — на земле в центре площадки 3 × 2,5 м.
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, geo, preview as P, shelter as SH
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, world_normal, combxyz, vm, put, S
from lib.toon import toon_mat, worn
from lib import look
import mathutils
# Круг качества 2026-12-06: круглое — 64 сегмента (столбы-брёвна, подкосы, винт и рукоять тисков, обручи, проволока
# толще 1 см), тоньше 1 см — 16; неровность сечения брёвен — плавная (иначе 64 вершины дают рябь).
from lib import build_kit as _K
_K.hq()                                   # geo.bm_lathe / bm_cyl / bm_torus → 64 сегмента (см. build_kit.hq)
_bm_log0, _bm_tube0 = SH.bm_log, geo.bm_tube


def _bm_log_hq(L, r0, r1=None, seg=9, rings=3, wobble=0.10, rnd=None, cap0=True, cap1=True, broken=None):
    return _bm_log0(L, r0, r1, seg=_K.round_seg(r0, seg), rings=rings, wobble=min(wobble, 0.025), rnd=rnd, cap0=cap0,
                    cap1=cap1, broken=broken)


def _bm_tube_hq(points, r, seg=10):
    return _bm_tube0(points, r, seg=_K.round_seg(r) if seg > 6 else seg)


SH.bm_log, geo.bm_tube = _bm_log_hq, _bm_tube_hq
DETAIL = look.ON                       # стиль «фактуры»: детальнее геометрия ящика (вмятины, заклёпки, петли, закатанный край)


def dent_bm(bm, dents, cuts=12, min_area=0.03, mat_index=0, wave=0.0005, seed=0.0):
    """Вмятины: крупные грани (материал mat_index, площадь > min_area) режутся сеткой, внутренние вершины
    продавливаются внутрь гауссовыми вмятинами dents=[(центр, радиус, глубина)] и лёгкой волной листа."""
    bm.normal_update()
    big = [f for f in bm.faces if f.material_index == mat_index and f.calc_area() > min_area]
    edges = list({e for f in big for e in f.edges})
    if not edges:
        return bm
    res = bmesh.ops.subdivide_edges(bm, edges=edges, cuts=cuts, use_grid_fill=True)
    bm.normal_update()
    inner = [g for g in res['geom_inner'] if isinstance(g, bmesh.types.BMVert)]
    off = Vector((seed, seed * 1.3, seed * 0.7))
    moves = []
    for v in inner:
        d = 0.0
        for c, r, dep in dents:
            q = (v.co - Vector(c)).length_squared
            d += dep * math.exp(-q / (r * r))
        d += wave * mathutils.noise.noise(v.co * 9.0 + off)
        moves.append((v, v.normal * (-d)))
    for v, m in moves:
        v.co += m
    bm.normal_update()
    return bm


def rivet_bm(c, n, r=0.0045, hgt=0.0024, seg=8):
    """заклёпка: низкий купол"""
    bm = bmesh.new()
    geo.layers(bm)
    n = Vector(n).normalized()
    a = n.orthogonal().normalized()
    b = n.cross(a)
    c = Vector(c)
    base = [bm.verts.new(c + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * r - n * 0.0006)
            for k in range(seg)]
    mid = [bm.verts.new(c + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * (r * 0.72) + n * (hgt * 0.72))
           for k in range(seg)]
    top = bm.verts.new(c + n * hgt)
    for k in range(seg):
        j = (k + 1) % seg
        bm.faces.new((base[k], base[j], mid[j], mid[k]))
        bm.faces.new((mid[k], mid[j], top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() - c) < 0:
            f.normal_flip()
    return bm


def rivets(points):
    out = None
    for c, n in points:
        r_ = rivet_bm(c, n)
        if out is None:
            out = r_
        else:
            geo.merge_into(out, r_)
    return out

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
STATE = 1
for a in args:
    if a.startswith('state='):
        STATE = int(a.split('=')[1])
FRAMES = [a for a in args if '=' not in a]
BROKEN = STATE == 0
NAME = 'workbench_%d' % STATE
OUT_ROOT = os.environ.get('WB_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/workbench')
OUT = os.path.join(OUT_ROOT, 'state%d' % STATE)
rad = math.radians
rnd = random.Random(7)

sc = P.setup_scene((1920, 1080), 32)
ROOT = geo.empty('pv.' + NAME, size=0.3, props={'model_root': 'wb'})
toon.set_space(ROOT)

# ---------- размеры (метры) ----------
TOP_Z, TOP_T = 0.90, 0.09               # столешница: верх на высоте рук героя в позе «работа у стола»
TX0, TX1, TY0, TY1 = -1.15, 1.05, -0.45, 0.22
LEG_X, LEG_Y, LEG_W = (-0.98, 0.88), (-0.33, 0.13), 0.11
UNDER = TOP_Z - TOP_T                   # низ столешницы
BX, BY, BZ = -0.06, 0.225, 1.30         # щит: центр лицевой плоскости
BW, BZ0, BZ1 = 2.08, 0.84, 1.75         # ширина, низ (за столешницей), верх (камера видит до 1,78 под навесом)
RP = Vector((1.36, 0.46))               # правый столб (старый, тёмный)
LS = Vector((-1.38, 0.42))              # левый: старый пень (сломан на 1 м)
NP = Vector((-1.21, 0.55))              # левый новый столб из свежего бревна (ур. 1)
RF, RB, ZF, SLOPE = -0.30, 1.10, 2.58, 0.157   # навес: перёд, зад, высота переднего края, уклон назад
RH, BEAM_Y = 0.11, 0.47                 # высота стропил, ось прогона


def roof_under(y):
    return ZF - (y - RF) * SLOPE


BEAM_Z1 = roof_under(BEAM_Y) - RH       # верх прогона
BEAM_Z0 = BEAM_Z1 - 0.13                # низ прогона = верх столбов
RAFT_X = (-1.36, 0.0, 1.36)
VX = 0.80                               # тиски: центр по X; передняя губка выступает за кромку стола
VO = Vector((VX, TY0, TOP_Z))
VS = 1.15                               # тиски — рабочая часть и акцент: крупнее настоящих
GAP = 0.10 if BROKEN else 0.022         # губки: у сломанного разведены, у рабочего зажата заготовка
HERO_LOC = Vector((1.20, -0.88, 0.0))   # точка use: правый передний угол, под 45° к верстаку
TB_LOC, TB_YAW = Vector((2.3, -0.60, 0.0)), rad(-4)   # ящик прежнего хозяина — отдельный объект мира вне площадки,
                                                      # справа от верстака: между героем у use и ящиком ≥ 0,3 м


# ---------- кадр столешницы: у сломанного она осела на левый передний угол ----------
def table_matrix():
    if not BROKEN:
        return Matrix.Identity(4)
    piv = Vector((LEG_X[1], LEG_Y[1], UNDER))
    return (Matrix.Translation(piv) @ Matrix.Rotation(rad(-5.5), 4, 'Y') @ Matrix.Rotation(rad(3.0), 4, 'X')
            @ Matrix.Translation(-piv))


TM = table_matrix()


def tm(p):
    return TM @ Vector(p)


# ---------- материалы ----------
M = toon_mat
DIRT, GRIME = hx('#5E5843'), hx('#4A4538')
# стиль «фактуры» (lib/look.py): фактура в наш основной цвет × наши крупные пятна; волокна — вдоль X детали
look.set_model({
    'Top': dict(kind='tile', tile='wood_dark_oily', base='#A49D91' if BROKEN else '#D6AC74', width=0.55),
    'OldTimber': dict(kind='tile', tile='wood_pallet_grey', base='#6F665B' if BROKEN else '#6A5141', width=0.6),
    'Board': dict(kind='tile', tile='wood_pallet_grey', base='#A39C90' if BROKEN else '#B79C78', width=0.6),
    'FreshLog': dict(kind='tile', tile='wood_bleached', base='#DDBA84', width=0.4),
    'ToolHandle': dict(kind='tile', tile='wood_bleached', base='#A2714A', width=0.3),
    'OldEnd': dict(kind='own'), 'FreshEnd': dict(kind='own'), 'Splinter': dict(kind='own'),
    'Shaving': dict(kind='own'),
    'Stone': dict(kind='tile', tile='stone_flint', base='#B3AC9F', width=0.35),
    'Roof': dict(kind='tile', tile='steel_dull', base='#CDC8BD', width=0.9),   # рёбра — геометрией (у фактуры профлиста они бы не совпали)
    'Galv': dict(kind='tile', tile='steel_dull', base='#B6C0C3', width=0.5, edge=0.4),
    'Vise': dict(kind='tile', tile='paint_blue_chipped', base='#2B60B6', width=0.35, edge=0.5),
    'Steel': dict(kind='tile', tile='steel_dull', base='#AEB5B9', width=0.25, edge=0.5),
    'JawPlate': dict(kind='tile', tile='steel_dull', base='#9EA5A9', width=0.2, edge=0.5),
    'Iron': dict(kind='iron'),
    'Rubber': dict(kind='tile', tile='rubber_black', base='#2F3236', width=0.3),
    'Wire': dict(kind='tile', tile='steel_dull', base='#7C8084', width=0.15),
})
RUST, RUST2 = hx('#8A4B2A'), hx('#6E3A22')
MOSS = dict(dist=0.035, amt=0.9, brk=0.44, col=hx('#66733A'), col2=hx('#8A9448'))

if BROKEN:   # «заброшенное»: дерево серебристо-серое, трещины, мох в щелях
    M_TOP = M('Top', build=SH.wood(hx('#A49D91'), hx('#7F786D'), hx('#B7B2A8'), DIRT, 0.55, 0.85, grain=0.16,
                                   seed=1.0, tone=0.35, edge_col=hx('#C2BDB2'), knots=0.6, fade_amt=0.5,
                                   cracks=dict(scale=7.0, width=0.03, region=0.45, col=hx('#5A544B')),
                                   moss=dict(MOSS, dist=0.03, amt=0.8)))
    M_OLD = M('OldTimber', build=SH.wood(hx('#6F665B'), hx('#544C43'), hx('#8C857B'), DIRT, 0.05, 0.35,
                                         grain=0.14, seed=2.0, tone=0.35, edge_col=hx('#8F887E'), knots=0.5,
                                         cracks=dict(scale=8.0, width=0.03, region=0.5, col=hx('#3E3832')),
                                         moss=MOSS))
    BOARD_COL = (hx('#A39C90'), hx('#857E73'), hx('#B4AFA5'))
else:        # «рабочее»: строганая светлая столешница, тёмные старые столбы и ноги
    M_TOP = M('Top', build=SH.wood(hx('#D6AC74'), hx('#B98B55'), hx('#DEBB8B'), DIRT, 0.55, 0.85, grain=0.12,
                                   seed=1.0, tone=0.30, edge_col=hx('#C09466'), edge_thr=0.55, knots=0.0, fade_amt=0.35,
                                   stains=dict(scale=3.0, thr=0.66, col=hx('#7A5C40'), amt=0.45)),
              gloss=0.15)
    M_OLD = M('OldTimber', build=SH.wood(hx('#6A5141'), hx('#4F3B2E'), hx('#857262'), DIRT, 0.05, 0.30,
                                         grain=0.14, seed=2.0, tone=0.35, edge_col=hx('#8C7563'), knots=0.5,
                                         cracks=dict(scale=8.0, width=0.016, region=0.62, col=hx('#3E3026'), amt=0.5)))
    BOARD_COL = (hx('#B79C78'), hx('#9C8262'), hx('#C4B092'))
M_OLD_END = M('OldEnd', build=SH.end_grain(hx('#8C7660') if not BROKEN else hx('#8F887C'), hx('#776250'),
                                           hx('#4E3E30'), DIRT, 0.05, 0.3))
M_FRESH = M('FreshLog', build=SH.wood(hx('#DDBA84'), hx('#C49A62'), hx('#E6CA98'), DIRT, 0.05, 0.25, grain=0.12,
                                      seed=4.0, tone=0.25, knots=0.7, fade_amt=0.3,
                                      extra=SH.bark_strips(hx('#6E4E34'), hx('#4E3626'), amt=0.38)))
M_FRESH_END = M('FreshEnd', build=SH.end_grain(hx('#EBCB90'), hx('#D2AA6C'), hx('#9C7448'), DIRT, 0.05, 0.25))
M_SPLINTER = M('Splinter', build=SH.end_grain(hx('#D8C3A0'), hx('#BFA581'), hx('#8C7660'), DIRT, 0.05, 0.25,
                                              ring_step=0.03))


def stone_extra(nt, p, n, c):
    nz = sepxyz(nt, world_normal(nt))[2]
    lich = maprange(nt, noise(nt, p, 7.0, 2.0, (3.0, 1.0, 4.0)), 0.58, 0.62, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', lich, maprange(nt, nz, 0.5, 0.9, 0.0, 1.0)), 0.8),
                c, hx('#8E9A56'))


M_STONE = M('Stone', build=worn(hx('#B3AC9F'), hx('#8F897D'), hx('#C3BEB3'), DIRT, 0.0, 0.05, edge_thr=0.55,
                                nscale=6.0, seed=3.0, fade_amt=0.5, dirt_amt=0.7, extra=stone_extra))


# щит: доски с нарисованными тёмными силуэтами инструментов (по ним видно, где что висело)
BOARD_SPACE = geo.empty('pv.BoardSpace', ROOT, size=0.1)
BOARD_SPACE.matrix_basis = TM @ Matrix.Translation((BX, BY, BZ))


def rect(cx, cy, w, h, ang=0.0):
    ca, sa = math.cos(rad(ang)), math.sin(rad(ang))
    return [(cx + ca * x - sa * y, cy + sa * x + ca * y)
            for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def rot_pts(pts, c, ang):
    ca, sa = math.cos(rad(ang)), math.sin(rad(ang))
    return [(c[0] + ca * (x - c[0]) - sa * (y - c[1]), c[1] + sa * (x - c[0]) + ca * (y - c[1])) for x, y in pts]


# инструменты на щите: (u, v) от центра щита, u — вправо, v — вверх; материалы: steel, wood, iron, rubber.
# Слева, на освещённой части щита, — силуэт ржавого топора (tool_axe_rusty, 0,72 м, плотницкий, узкое полотно):
# он пустует навсегда — топор хозяина ржавеет у ворот. Правая часть щита в тени навеса — там узкие стамески.
def _shift(parts, du):
    out = []
    for sh in parts:
        if sh[0] == 'circle':
            out.append(('circle', (sh[1][0] + du, sh[1][1]), sh[2], sh[3], sh[4]))
        else:
            out.append(('poly', [(x + du, y) for x, y in sh[1]], sh[2], sh[3]))
    return out


def tool(name, parts, nails, du=0.0, **kw):
    return dict(name=name, parts=_shift(parts, du), nails=[(u + du, v) for u, v in nails], **kw)


SAW_C = (-0.66, 0.10)
TOOLS = [
    tool('Axe', [('poly', rect(-0.90, -0.02, 0.038, 0.64), 'wood', 0.034),            # топорище
                 ('circle', (-0.90, -0.334), 0.026, 'wood', 0.034),                    # утолщение на конце
                 ('poly', rect(-0.90, 0.305, 0.062, 0.12), 'iron', 0.03),              # проух
                 # полотно: прямой верх, оттянутая вниз «борода», лезвие 17 см
                 ('poly', [(-0.87, 0.27), (-0.745, 0.192), (-0.728, 0.28), (-0.735, 0.365), (-0.87, 0.365)], 'iron', 0.03)],
         [(-0.938, 0.222), (-0.862, 0.222)], empty=True),
    tool('Saw', [('poly', rot_pts([(-0.96, 0.0), (-0.50, 0.0), (-0.50, 0.17), (-0.96, 0.08)], SAW_C, -3), 'steel', 0.008),
                 ('poly', rot_pts([(-0.515, -0.02), (-0.36, -0.02), (-0.33, 0.09), (-0.37, 0.21), (-0.515, 0.21)], SAW_C, -3), 'wood', 0.026)],
         [(-0.44, 0.145), (-0.91, 0.105)], du=0.14),
    tool('Hammer', [('poly', rect(-0.22, -0.06, 0.044, 0.38), 'wood', 0.034),
                    ('poly', [(-0.32, 0.135), (-0.12, 0.135), (-0.11, 0.165), (-0.12, 0.19), (-0.32, 0.19)], 'iron', 0.046)],
         [(-0.27, 0.105), (-0.17, 0.105)], du=0.18),
    tool('Wrench', [('poly', rect(-0.03, 0.0, 0.042, 0.33, 8), 'steel', 0.013),
                    ('circle', (-0.054, 0.170), 0.044, 'steel', 0.013),
                    ('circle', (-0.007, -0.165), 0.037, 'steel', 0.013)],
         [(-0.05, 0.125)], du=0.22),
    tool('Square', [('poly', rect(0.15, 0.03, 0.06, 0.40), 'wood', 0.03),
                    ('poly', rect(0.29, -0.145, 0.24, 0.045), 'steel', 0.009)],
         [(0.19, 0.06), (0.36, -0.11)], du=0.18),
    tool('Pliers', [('poly', rect(0.468, -0.07, 0.03, 0.24, -6), 'rubber', 0.02),
                    ('poly', rect(0.512, -0.07, 0.03, 0.24, 6), 'rubber', 0.02),
                    ('circle', (0.49, 0.075), 0.036, 'steel', 0.022),
                    ('poly', [(0.47, 0.09), (0.51, 0.09), (0.505, 0.20), (0.475, 0.20)], 'steel', 0.018)],
         [(0.49, 0.03)], du=0.18),
    tool('Chisel1', [('poly', rect(0.625, 0.11, 0.044, 0.13), 'wood', 0.036),
                     ('poly', [(0.61, 0.045), (0.64, 0.045), (0.638, -0.105), (0.612, -0.105)], 'steel', 0.010)],
         [(0.598, 0.17), (0.652, 0.17)], du=0.15),
    tool('Chisel2', [('poly', rect(0.71, 0.10, 0.044, 0.12), 'wood', 0.036),
                     ('poly', [(0.698, 0.04), (0.722, 0.04), (0.721, -0.08), (0.699, -0.08)], 'steel', 0.010)],
         [(0.683, 0.155), (0.737, 0.155)], du=0.15),
]
# гвозди на щите — в текстуре (цвет и нормали): шляпка, блик, тень вправо-вниз; у сломанного часть гвоздей загнута
NAILS = [(u, v, BROKEN and (j + len(t['name'])) % 3 == 0) for t in TOOLS for j, (u, v) in enumerate(t['nails'])]


def _ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else list(reversed(pts))


def sd_shape(nt, u, v, sh):
    if sh[0] == 'circle':
        (cx, cy), r = sh[1], sh[2]
        du, dv = fm(nt, 'SUBTRACT', u, cx), fm(nt, 'SUBTRACT', v, cy)
        return fm(nt, 'SUBTRACT', r, fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', du, du), fm(nt, 'MULTIPLY', dv, dv))))
    pts = _ccw(sh[1])
    ds = None
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        nx, ny = -dy / L, dx / L
        d = fm(nt, 'ADD', fm(nt, 'ADD', fm(nt, 'MULTIPLY', u, nx), fm(nt, 'MULTIPLY', v, ny)), -(a[0] * nx + a[1] * ny))
        ds = d if ds is None else fm(nt, 'MINIMUM', ds, d)
    return ds


def _dist(nt, u, v, cx, cy):
    du, dv = fm(nt, 'SUBTRACT', u, cx), fm(nt, 'SUBTRACT', v, cy)
    return fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', du, du), fm(nt, 'MULTIPLY', dv, dv)))


def _seg_dist(nt, u, v, a, b):
    """Расстояние до отрезка a–b (для загнутого гвоздя)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    pu, pv = fm(nt, 'SUBTRACT', u, a[0]), fm(nt, 'SUBTRACT', v, a[1])
    t = fm(nt, 'MINIMUM', fm(nt, 'MAXIMUM', fm(nt, 'DIVIDE', fm(nt, 'ADD', fm(nt, 'MULTIPLY', pu, dx),
                                                                fm(nt, 'MULTIPLY', pv, dy)), L2), 0.0), 1.0)
    qu, qv = fm(nt, 'SUBTRACT', pu, fm(nt, 'MULTIPLY', t, dx)), fm(nt, 'SUBTRACT', pv, fm(nt, 'MULTIPLY', t, dy))
    return fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', qu, qu), fm(nt, 'MULTIPLY', qv, qv)))


NAIL_R = 0.0085


def nail_layers(nt, u, v):
    """Маски нарисованных гвоздей: (шляпка, тень, блик, высота для рельефа)."""
    head = sh = hl = hgt = None
    for nu, nv, bent in NAILS:
        if bent:     # загнут вбок и вниз: шляпка смещена, стержень лежит на доске
            tip = (nu + 0.024, nv - 0.02)
            ds = _seg_dist(nt, u, v, (nu, nv), tip)
            hd = fm(nt, 'MAXIMUM', maprange(nt, ds, 0.0042, 0.003, 0.0, 1.0),
                    maprange(nt, _dist(nt, u, v, tip[0], tip[1]), NAIL_R, NAIL_R - 0.002, 0.0, 1.0))
            s_ = maprange(nt, _seg_dist(nt, u, v, (nu + 0.004, nv - 0.005), (tip[0] + 0.005, tip[1] - 0.006)),
                          0.008, 0.005, 0.0, 1.0)
            h_ = maprange(nt, ds, 0.0045, 0.0, 0.0, 1.0)
            l_ = maprange(nt, _dist(nt, u, v, tip[0] - 0.003, tip[1] + 0.003), 0.004, 0.002, 0.0, 1.0)
        else:
            d = _dist(nt, u, v, nu, nv)
            hd = maprange(nt, d, NAIL_R, NAIL_R - 0.002, 0.0, 1.0)
            s_ = maprange(nt, _dist(nt, u, v, nu + 0.006, nv - 0.007), NAIL_R + 0.004, NAIL_R, 0.0, 1.0)
            h_ = maprange(nt, d, NAIL_R + 0.001, 0.0, 0.0, 1.0)
            l_ = maprange(nt, _dist(nt, u, v, nu - 0.003, nv + 0.003), 0.0042, 0.0022, 0.0, 1.0)
        head = hd if head is None else fm(nt, 'MAXIMUM', head, hd)
        sh = s_ if sh is None else fm(nt, 'MAXIMUM', sh, s_)
        hgt = h_ if hgt is None else fm(nt, 'MAXIMUM', hgt, h_)
        hl = l_ if hl is None else fm(nt, 'MAXIMUM', hl, l_)
    return head, sh, hl, hgt


def board_bump(nt):
    u, _, v = sepxyz(nt, texco(nt, BOARD_SPACE).outputs['Object'])
    return nail_layers(nt, u, v)[3]


def board_extra(nt, po, pr, c):
    bp = texco(nt, BOARD_SPACE).outputs['Object']
    u, _, v = sepxyz(nt, bp)
    sd = None
    for t in TOOLS:
        for sh in t['parts']:
            d = sd_shape(nt, u, v, sh)
            sd = d if sd is None else fm(nt, 'MAXIMUM', sd, d)
    grow = 0.016
    sil = maprange(nt, sd, -grow - 0.002, -grow + 0.002, 0.0, 1.0)
    front = fm(nt, 'LESS_THAN', sepxyz(nt, texco(nt, None).outputs['Normal'])[2], -0.5)
    worn_off = maprange(nt, noise(nt, bp, 9.0, 2.0, (2.0, 7.0, 1.0)), 0.62 if BROKEN else 0.66, 0.68 if BROKEN else 0.70, 0.0, 1.0)
    paint = mixc(nt, 0.0, hx('#34302C'), hx('#34302C'))
    amt = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', sil, front), fm(nt, 'SUBTRACT', 1.0, fm(nt, 'MULTIPLY', worn_off, 0.7)))
    c = mixc(nt, fm(nt, 'MULTIPLY', amt, 0.85 if BROKEN else 0.92), c, paint)
    head, sh, hl, _ = nail_layers(nt, u, v)
    c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', sh, front), 0.45), c, mixc(nt, 1.0, c, (0.45, 0.42, 0.40, 1), 'MULTIPLY'))
    c = mixc(nt, fm(nt, 'MULTIPLY', head, front), c, mixc(nt, 0.55 if BROKEN else 0.25, hx('#3A3D41'), RUST))
    return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', hl, front), 0.7), c, hx('#9A9EA2'))


M_BOARD = M('Board', build=SH.wood(BOARD_COL[0], BOARD_COL[1], BOARD_COL[2], DIRT, 0.85, 0.95, grain=0.12,
                                   seed=5.0, tone=0.4, edge_col=BOARD_COL[2], knots=0.5, fade_amt=0.4,
                                   cracks=dict(scale=7.0, width=0.025, region=0.5 if BROKEN else 0.65,
                                               col=hx('#5A5046')),
                                   moss=dict(MOSS, amt=0.6) if BROKEN else None, extra=board_extra),
            bump=board_bump, bump_strength=0.8, bump_distance=0.003)


# профлист навеса: выгоревший светлый лист (насыщенность ≤ 35 %, верх светлее травы), ржавые подтёки по скату —
# малоконтрастные; листья в канавках у заднего края. У сломанного тот же лист плюс мох и грязь.
# Терракотовая крыша — только у дома; акцент верстака — синие тиски.
ROOF_BASE, ROOF_UNDER, ROOF_FADE = hx('#CDC8BD'), hx('#ABA397'), hx('#D8D4CB')
ROOF_RUST = hx('#B29C88')


def roof_extra(L, broken):
    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        valley = maprange(nt, z, 0.012, 0.004, 0.0, 1.0)
        st = noise(nt, p, 2.6, 2.0, (1.0, 2.0, 3.0), stretch=(1.0, 0.14, 1.0))
        rust = maprange(nt, st, 0.58 if broken else 0.62, 0.64 if broken else 0.68, 0.0, 1.0)
        c = mixc(nt, fm(nt, 'MULTIPLY', rust, 0.55 if broken else 0.45), c, ROOF_RUST)
        back = maprange(nt, y, L - 0.55, L - 0.08, 0.0, 1.0)
        leaf = maprange(nt, noise(nt, p, 6.0, 2.0, (4.0, 1.0, 0.0)), 0.45, 0.55, 0.0, 1.0)
        c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', valley, back), fm(nt, 'MULTIPLY', leaf, 0.6)), c, hx('#9C8C6A'))
        if broken:
            # грязь пятнами (натекло с веток) и мох в канавках задней половины
            dn = maprange(nt, noise(nt, p, 1.8, 2.0, (7.0, 2.0, 5.0)), 0.55, 0.62, 0.0, 1.0)
            c = mixc(nt, fm(nt, 'MULTIPLY', dn, 0.45), c, hx('#A39A8A'))
            mo = maprange(nt, noise(nt, p, 3.0, 2.0, (9.0, 3.0, 1.0)), 0.50, 0.55, 0.0, 1.0)
            mb = maprange(nt, y, L * 0.30, L * 0.8, 0.0, 1.0)
            c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', valley, fm(nt, 'MULTIPLY', mo, mb)), 0.8), c, hx('#8C9659'))
        return c
    return ex


ROOF_L = RB - RF
M_ROOF = M('Roof', build=worn(ROOF_BASE, ROOF_UNDER, ROOF_FADE, DIRT, -1, -1, edge_thr=0.70, nscale=3.0, seed=6.0,
                              fade_amt=0.35, dirt_amt=0.0, space=None, extra=roof_extra(ROOF_L, BROKEN)), gloss=0.15)
# заплата (ур. 1): кусок оцинкованного листа — холоднее навеса и чуть темнее его, но заметно светлее травы
# (≥ 160 в дневном кадре, иначе с 20 м читается как дыра): светлые блики на гребнях, узкая ржавая кромка по краю,
# нижний край отогнут на 1,3 см — внутренний контур обводит её как отдельный лист
PATCH_W, PATCH_L, PATCH_P = 0.558, 0.52, 0.186


def galv_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)                                     # свои координаты листа: x поперёк волн, y по скату
    fr = fm(nt, 'FRACT', fm(nt, 'MULTIPLY', fm(nt, 'ADD', x, PATCH_W / 2), 1.0 / PATCH_P))
    crest = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fr, 0.65)), 0.12, 0.07, 0.0, 1.0)   # плоский гребень
    c = mixc(nt, fm(nt, 'MULTIPLY', crest, 0.75), c, hx('#E4E9EA'))
    spots = maprange(nt, noise(nt, p, 5.0, 2.0, (2, 2, 2), stretch=(1.0, 0.15, 1.0)), 0.63, 0.67, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', spots, 0.45), c, hx('#9C8270'))
    jag = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 30.0, 2.0, (4.0, 1.0, 3.0)), 0.5), 0.012)
    dx = fm(nt, 'SUBTRACT', PATCH_W / 2, fm(nt, 'ABSOLUTE', x))
    dy = fm(nt, 'MINIMUM', y, fm(nt, 'SUBTRACT', PATCH_L, y))
    rim = maprange(nt, fm(nt, 'ADD', fm(nt, 'MINIMUM', dx, dy), jag), 0.017, 0.012, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', rim, 0.85), c, hx('#8A5E44'))


M_GALV = M('Galv', build=worn(hx('#B6C0C3'), hx('#9AA3A6'), hx('#C3CBCD'), DIRT, -1, -1, edge_thr=0.6, nscale=5.0,
                              seed=7.0, fade_amt=0.3, dirt_amt=0.0, space=None, fine_amt=0.3, extra=galv_extra),
              gloss=0.2)

# тиски: синяя краска — примета верстака; у сломанного облезла до ржавчины.
# Болты поворотного основания нарисованы (цвет и нормали): шестигранная шляпка на верхней фаске основания.
VISE_BOLTS = [Vector((VO.x + VS * sx * 0.088, VO.y + VS * 0.10, 0.0)) for sx in (-1, 1)]
VB_R = 0.0135 * VS


def _vise_bolt(nt, p):
    x, y, z = sepxyz(nt, p)
    nz = sepxyz(nt, world_normal(nt))[2]
    zone = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', maprange(nt, z, TOP_Z + 0.012, TOP_Z + 0.016, 0.0, 1.0),
                                  maprange(nt, z, TOP_Z + 0.046, TOP_Z + 0.042, 0.0, 1.0)), fm(nt, 'GREATER_THAN', nz, 0.45))
    head = hgt = None
    for b in VISE_BOLTS:
        d = _dist(nt, x, y, b.x, b.y)
        # шестигранник: расстояние по трём направлениям
        hexd = None
        for a in (0, 60, 120):
            ca, sa = math.cos(rad(a)), math.sin(rad(a))
            k = fm(nt, 'ABSOLUTE', fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', x, b.x), ca),
                                      fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', y, b.y), sa)))
            hexd = k if hexd is None else fm(nt, 'MAXIMUM', hexd, k)
        hd = maprange(nt, hexd, VB_R * 0.87, VB_R * 0.87 - 0.002, 0.0, 1.0)
        hg = maprange(nt, d, VB_R, 0.0, 0.0, 1.0)
        head = hd if head is None else fm(nt, 'MAXIMUM', head, hd)
        hgt = hg if hgt is None else fm(nt, 'MAXIMUM', hgt, hg)
    return fm(nt, 'MULTIPLY', head, zone), fm(nt, 'MULTIPLY', hgt, zone)


def vise_extra(nt, p, n, c):
    head, _ = _vise_bolt(nt, p)
    return mixc(nt, head, c, mixc(nt, 0.6 if BROKEN else 0.2, hx('#45484C'), RUST))


def vise_bump(nt):
    return _vise_bolt(nt, texco(nt, toon._space('default')).outputs['Object'])[1]


VISE_BLUE = hx('#2B60B6')
M_VISE = M('Vise', build=worn(VISE_BLUE, hx('#3B3E42'), hx('#4E7CC4'), GRIME, TOP_Z, TOP_Z + 0.05, edge_thr=0.5,
                              nscale=7.0, seed=8.0, fade_amt=0.5 if BROKEN else 0.3, dirt_amt=0.6,
                              peel=dict(thr=0.52, scale=5.0, col=RUST) if BROKEN else dict(thr=0.68, scale=7.0, col=hx('#45484C')),
                              moss=dict(MOSS, dist=0.02, amt=0.5) if BROKEN else None, extra=vise_extra),
           gloss=0.5, rim=1.0, bump=vise_bump, bump_strength=0.7, bump_distance=0.004)


def jaw_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, texco(nt, None).outputs['Object'])
    ser = fm(nt, 'LESS_THAN', fm(nt, 'FRACT', fm(nt, 'DIVIDE', z, 0.008)), 0.4)
    return mixc(nt, fm(nt, 'MULTIPLY', ser, 0.6), c, hx('#55595C'))


M_STEEL = M('Steel', build=worn(hx('#AEB5B9'), hx('#D6DBDD'), hx('#B9BFC2'), GRIME, -1, -1, edge_thr=0.4, nscale=9.0,
                                seed=9.0, fade_amt=0.2, dirt_amt=0.0,
                                peel=dict(thr=0.55 if BROKEN else 0.66, scale=8.0, col=RUST)), gloss=0.8)
M_JAW = M('JawPlate', build=worn(hx('#9EA5A9'), hx('#C9CED0'), hx('#A9AFB2'), GRIME, -1, -1, edge_thr=0.4, nscale=9.0,
                                 seed=9.5, dirt_amt=0.0, peel=dict(thr=0.5 if BROKEN else 0.68, scale=9.0, col=RUST),
                                 extra=jaw_extra), gloss=0.6)
M_IRON = M('Iron', build=worn(hx('#3E4145'), hx('#8A4B2A'), hx('#4A4D51'), GRIME, -1, -1, edge_thr=0.5, nscale=10.0,
                              seed=10.0, fade_amt=0.3, dirt_amt=0.0,
                              peel=dict(thr=0.5 if BROKEN else 0.62, scale=10.0, col=RUST)), gloss=0.4)
M_HANDLE = M('ToolHandle', build=SH.wood(hx('#A2714A'), hx('#83583A'), hx('#B08260'), DIRT, -1, -1, grain=0.12,
                                         seed=11.0, tone=0.3, edge_col=hx('#7A4824'), fade_amt=0.2, dirt_amt=0.0), gloss=0.3)
M_RUBBER = M('Rubber', build=worn(hx('#2F3236'), hx('#45494C'), hx('#43474A'), GRIME, -1, -1, edge_thr=0.6, nscale=9.0,
                                  dirt_amt=0.0))
M_SHAVING = M('Shaving', build=lambda nt, g: mixc(nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 30.0, 1.0),
                                                               0.45, 0.55, 0.0, 1.0), hx('#B57D45'), hx('#E9CA92')))
M_WIRE = M('Wire', build=worn(hx('#7C8084'), hx('#5A5D60'), hx('#8E9296'), GRIME, -1, -1, edge_thr=0.5, nscale=12.0,
                              dirt_amt=0.0), gloss=0.5)
TOOL_MAT = dict(steel=M_STEEL, wood=M_HANDLE, iron=M_IRON, rubber=M_RUBBER)


# ---------- шарниры (узлы .glb) и детали ----------
def pivot(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    return geo.empty('pv.' + name, parent or ROOT, loc, rot, props={'export_node': name, 'model': 'wb'})


def part(name, bm, mats, pv, node, uvw=1.0, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, wnormal=True, **props):
    pr = {'node': node, 'uvw': uvw, 'model': 'wb', 'tone': rnd.random()}
    pr.update(props)
    return geo.mk_obj(name, bm, mats, pv, loc, rot, smooth=smooth, wnormal=wnormal, props=pr)


def bpart(name, p0, p1, w, h, mats, pv, node, r=0.012, seg=1, up=(0, 0, 1), roll=0.0, ext=(0.0, 0.0), uvw=1.0,
          jag=None, back=False, **props):
    """Брус между двумя точками (волокна вдоль X); ext — выпуск за концы; jag = 1/−1 — расщеплённый конец."""
    Mw, L = SH.beam_frame(p0, p1, up, roll)
    bm = geo.bm_roundbox((L + ext[0] + ext[1], w, h), r, seg=seg, cuts=(2, 0, 0) if jag else (0, 0, 0))
    if ext != (0.0, 0.0):
        geo.move(bm, ((ext[1] - ext[0]) / 2, 0, 0))
    if jag:
        SH.jag_end(bm, L + ext[0] + ext[1], jag, 0.06, random.Random(len(name) + int(L * 100)))
        geo.mark_edges(bm)
    if back:
        SH.mark_back(bm, axis=(Mw.inverted().to_3x3() @ Vector((0, 1, 0))))
    ob = part(name, bm, mats, pv, node, uvw=uvw, beam=1, **props)     # beam: в атласе — одной лентой
    return SH.set_world(ob, Mw)


def logpart(name, p0, p1, r0, r1, mats, pv, node, seg=9, rings=3, broken=None, uvw=1.0, seed=0, **props):
    Mw, L = SH.beam_frame(p0, p1)
    bm = SH.bm_log(L, r0, r1, seg=seg, rings=rings, rnd=random.Random(seed or len(name)), broken=broken)
    ob = part(name, bm, mats, pv, node, uvw=uvw, beam=1, **props)
    return SH.set_world(ob, Mw)


PV = {}
PV['Body'] = pivot('Body')
PV['Details'] = pivot('Details')
HINGE = Vector((RP.x, BEAM_Y, BEAM_Z0))
PV['roof'] = pivot('roof', HINGE)
VJ = VO + VS * Vector((0, -0.042 - GAP, 0.075))           # ось винта у внутренней грани подвижной губки
PV['vise_jaw'] = pivot('vise_jaw', VJ)
SCREW_Y = -0.042 - GAP - 0.012 - 0.07 - 0.04 - 0.04  # втулка рукоятки винта
PV['vise_screw'] = pivot('vise_screw', VS * Vector((0, SCREW_Y + 0.042 + GAP, 0.0)), parent=PV['vise_jaw'])  # в осях губки
BODY, DET = PV['Body'], PV['Details']


def roof_matrix():
    if not BROKEN:
        return Matrix.Identity(4)
    # прогон слетел с левого столба и лёг на левую стойку щита: навес висит на одном правом столбе
    up_top = tm((LEG_X[0], 0.29, BZ1 + 0.05))
    ang = -math.asin(max(0.0, min(0.6, (BEAM_Z0 - up_top.z) / (HINGE.x - up_top.x))))
    return (Matrix.Translation(HINGE) @ Matrix.Translation((0, -0.08, -0.02)) @ Matrix.Rotation(ang, 4, 'Y')
            @ Matrix.Translation(-HINGE))


RM = roof_matrix()


def rm(p):
    return RM @ Vector(p)


# ---------- камни под ножками (ур. 1: рецепт — 5 камней) ----------
STONE_H = 0.0
if not BROKEN:
    STONE_H = 0.062
    for i, (x, y) in enumerate([(LEG_X[0], LEG_Y[0]), (LEG_X[1], LEG_Y[0]), (LEG_X[0], LEG_Y[1]), (LEG_X[1], LEG_Y[1]),
                                (NP.x, NP.y)]):
        bm = geo.bm_ico(0.14 if i < 4 else 0.15, 2, squash=0.42)
        for v in bm.verts:
            v.co.x *= 1.0 + 0.18 * math.cos(i * 1.7)
            v.co.y *= 1.0 + 0.15 * math.sin(i * 2.3)
            v.co.z += 0.008 * math.sin(v.co.x * 40 + i)
        geo.mark_edges(bm, 0.9)
        part('Stone', bm, M_STONE, BODY, 'Body', uvw=0.6, loc=(x + 0.01 * i, y - 0.01, 0.002),
             rot=(0, 0, rad(25 * i)), wnormal=False)

# ---------- столешница: три толстые доски ----------
PW = (TY1 - TY0 - 0.01) / 3
for i in range(3):
    y = TY0 + PW / 2 + i * (PW + 0.005)
    bpart('TopPlank', tm((TX0, y, TOP_Z - TOP_T / 2)), tm((TX1 + 0.01 * (i - 1), y, TOP_Z - TOP_T / 2)), PW, TOP_T,
          M_TOP, BODY, 'Body', r=0.014, uvw=1.3)
    # торцы досок светлее не делаем: строганый край у рабочей доски — та же древесина

# ---------- ножки ----------
LEGS = {'FL': (LEG_X[0], LEG_Y[0]), 'FR': (LEG_X[1], LEG_Y[0]), 'BL': (LEG_X[0], LEG_Y[1]), 'BR': (LEG_X[1], LEG_Y[1])}
for key, (x, y) in LEGS.items():
    top = tm((x, y, UNDER + 0.005))
    if BROKEN and key == 'FL':
        # ножка подломлена: низ стоит, верх соскользнул вниз рядом с ним
        bpart('LegFL_low', (x, y, -0.02), (x + 0.01, y, 0.43), LEG_W, LEG_W, M_OLD, BODY, 'Body', jag=1, uvw=0.8)
        bpart('LegFL_up', (x - 0.075, y - 0.035, 0.30), top, LEG_W, LEG_W, M_OLD, BODY, 'Body', jag=-1, uvw=0.8)
        continue
    if BROKEN and key == 'BL':
        foot = Vector((x - 0.07, y + 0.03, -0.02))
    else:
        foot = Vector((x, y, STONE_H - 0.01 if not BROKEN else -0.02))
    if not BROKEN and key == 'FL':
        # новая ножка из свежего бревна взамен подломленной
        logpart('LegFL_fresh', foot, top + Vector((0, 0, 0.0)), 0.066, 0.06, [M_FRESH, M_FRESH_END], BODY, 'Body',
                seg=10, rings=3, uvw=0.9, seed=12)
        continue
    bpart('Leg' + key, foot, top, LEG_W, LEG_W, M_OLD, BODY, 'Body', uvw=0.8)

# ---------- царги под столешницей и нижние перекладины ----------
for y in LEG_Y:
    bpart('Apron', tm((LEG_X[0] + 0.05, y, UNDER - 0.05)), tm((LEG_X[1] - 0.05, y, UNDER - 0.05)), 0.05, 0.09,
          M_OLD, BODY, 'Body', uvw=0.6)
for x in LEG_X:
    bpart('ApronEnd', tm((x, LEG_Y[0] + 0.05, UNDER - 0.05)), tm((x, LEG_Y[1] - 0.05, UNDER - 0.05)), 0.05, 0.09,
          M_OLD, BODY, 'Body', uvw=0.6)
SZ = 0.20
if BROKEN:
    # левая нижняя перекладина выбита: висит на задней ножке, передний конец на земле
    bpart('StretchEnd_L', (LEG_X[0] - 0.06, LEG_Y[1] - 0.02, SZ), (LEG_X[0] - 0.02, LEG_Y[0] + 0.06, 0.05), 0.06, 0.08,
          M_OLD, BODY, 'Body', uvw=0.6, jag=1)
    bpart('StretchEnd_R', (LEG_X[1], LEG_Y[0] + 0.05, SZ), (LEG_X[1], LEG_Y[1] - 0.05, SZ), 0.06, 0.08, M_OLD, BODY,
          'Body', uvw=0.6)
    bpart('StretchLong', (LEG_X[0] + 0.04, -0.10, SZ - 0.13), (LEG_X[1] - 0.04, -0.10, SZ + 0.02), 0.06, 0.08, M_OLD,
          BODY, 'Body', uvw=0.6)
else:
    for x in LEG_X:
        bpart('StretchEnd', (x, LEG_Y[0] + 0.05, SZ), (x, LEG_Y[1] - 0.05, SZ), 0.06, 0.08, M_OLD, BODY, 'Body', uvw=0.6)
    # длинная перекладина — новая, из свежего бревна (рецепт виден и снизу)
    logpart('StretchLong_fresh', (LEG_X[0] + 0.02, -0.10, SZ + 0.02), (LEG_X[1] - 0.02, -0.10, SZ + 0.02), 0.045, 0.042,
            [M_FRESH, M_FRESH_END], BODY, 'Body', seg=8, rings=2, uvw=0.6, seed=13)

# ---------- щит: стойки, планки, вертикальные доски ----------
for x in LEG_X:
    bpart('BoardPost', tm((x, 0.292, 0.32)), tm((x, 0.292, BZ1 + 0.06)), 0.09, 0.09, M_OLD, BODY, 'Body', uvw=0.6,
          back=True)
    bpart('BoardSpacer', tm((x, LEG_Y[1] + 0.05, 0.50)), tm((x, 0.25, 0.50)), 0.08, 0.08, M_OLD, BODY, 'Body', uvw=0.3)
for z in (BZ0 + 0.17, BZ1 - 0.12):
    bpart('BoardBatten', tm((BX - BW / 2 + 0.03, 0.238, z)), tm((BX + BW / 2 - 0.03, 0.238, z)), 0.022, 0.07, M_OLD,
          BODY, 'Body', uvw=0.4, back=True)
NPL = 10
pw = BW / NPL
for i in range(NPL):
    x = BX - BW / 2 + pw * (i + 0.5)
    z1 = BZ1 + rnd.uniform(-0.03, 0.015)
    if BROKEN and i == 8:
        # одна доска держится на верхнем гвозде и повисла наискось
        top = tm((x, BY + 0.004, z1 - 0.04))
        bot = top + Vector((0.20, -0.03, -(z1 - BZ0) * 0.95))
        bpart('BoardPlank_loose', bot, top + Vector((0, 0, 0.04)), pw - 0.012, 0.022, M_BOARD, BODY, 'Body',
              r=0.004, uvw=1.0, back=True)
        continue
    bpart('BoardPlank', tm((x, BY + 0.011, BZ0)), tm((x, BY + 0.011, z1)), pw - 0.009, 0.022, M_BOARD, BODY, 'Body',
          r=0.004, uvw=2.0, back=True, roll=rad(rnd.uniform(-0.6, 0.6)))

# ---------- инструменты на щите (гвозди — в текстуре щита) ----------
BSM = BOARD_SPACE.matrix_basis.copy()     # кадр щита: (u, 0, v) → мир


def tool_mesh(pts, t, y0):
    return SH.bm_prism(pts, t, y0)


for tdef in TOOLS:
    show = (not BROKEN) and not tdef.get('empty')
    if show:
        for k, sh in enumerate(tdef['parts']):
            mat = TOOL_MAT[sh[-2]]
            t = sh[-1]
            if sh[0] == 'circle':
                (cx, cy), r = sh[1], sh[2]
                pts = [(cx + r * math.cos(2 * math.pi * j / 12), cy + r * math.sin(2 * math.pi * j / 12)) for j in range(12)]
            else:
                pts = sh[1]
            bm = tool_mesh(pts, t, -0.008)
            ob = part('Tool' + tdef['name'], bm, mat, DET, 'Details', uvw=1.5, smooth=False, wnormal=False)
            SH.set_world(ob, BSM)

# ---------- столбы, прогон, стропила, подкосы ----------
POST_TOP = BEAM_Z0
lean = Matrix.Rotation(rad(-3.0), 4, 'Y') if BROKEN else Matrix.Identity(4)
rp_top = Vector((RP.x, RP.y, POST_TOP + 0.01))
if BROKEN:
    rp_top = Matrix.Translation((RP.x, RP.y, 0)) @ lean @ Matrix.Translation((-RP.x, -RP.y, 0)) @ rp_top
logpart('PostR', (RP.x, RP.y, -0.05), rp_top, 0.082, 0.072, [M_OLD, M_OLD_END], BODY, 'Body', seg=10, rings=4,
        uvw=0.6, seed=21)
# старый левый столб сломан на высоте 1 м (пень остаётся и у починенного верстака: рядом новый столб)
logpart('PostL_stump', (LS.x, LS.y, -0.05), (LS.x + 0.01, LS.y, 1.02), 0.08, 0.076, [M_OLD, M_SPLINTER], BODY, 'Body',
        seg=10, rings=3, broken=1, uvw=0.6, seed=22)
if BROKEN:
    # верхняя часть сломанного столба прислонена к левому торцу стола
    logpart('PostL_fallen', (-1.40, -0.92, 0.07), (TX0 - 0.03, -0.12, 0.82), 0.076, 0.07, [M_OLD, M_SPLINTER],
            BODY, 'Body', seg=10, rings=3, broken=0, uvw=0.6, seed=23)
else:
    logpart('PostL_fresh', (NP.x, NP.y, STONE_H - 0.01), (NP.x, NP.y, POST_TOP + 0.01), 0.085, 0.078,
            [M_FRESH, M_FRESH_END], BODY, 'Body', seg=10, rings=4, uvw=0.7, seed=24)
    # проволочные скрутки: пень привязан к новому столбу
    for zc in (0.62, 0.90):
        cx, cy = (LS.x + NP.x) / 2, (LS.y + NP.y) / 2
        dlen = (NP - LS).length
        tor = geo.bm_torus(dlen / 2 + 0.06, 0.009, seg=14, rseg=5)
        for v in tor.verts:
            v.co.y *= 0.75
        ob = part('WireWrap', tor, M_WIRE, DET, 'Details', uvw=0.3, smooth=False, wnormal=False)
        ang = math.atan2(NP.y - LS.y, NP.x - LS.x)
        ob.location = (cx, cy, zc)
        ob.rotation_euler = (0, 0, ang)

# кадр профлиста (локально: X — вдоль навеса, Y — по скату от переднего края, Z — нормаль листа)
SLOPE_M = Matrix.Translation((0, RF, ZF)) @ Matrix.Rotation(-math.atan(SLOPE), 4, 'X')
ROOF_W = 2.98
RSM = RM @ SLOPE_M
ROOF_UP = tuple(RSM.to_3x3() @ Vector((0, 0, 1)))
XB = (SLOPE_M.inverted() @ (RM.inverted() @ tm((LEG_X[0] - 0.06, 0.29, BZ1)))).x   # где лист лёг на стойку щита


def sheet_dz(x, y):
    """Провис листа у сломанного навеса в локальных координатах листа: передний левый угол ниже, между опорами
    (правый столб и стойка щита) лист и прогон прогнулись дугой. Тем же смещением сдвигаются стропила и прогон."""
    if not BROKEN:
        return 0.0
    front = max(0.0, 1.0 - y / ROOF_L)
    left = max(0.0, (0.3 - x) / (ROOF_W / 2 + 0.3))
    dz = -0.10 * front * left * left
    t = (x - XB) / (ROOF_W / 2 - XB)
    if 0.0 < t < 1.0:
        dz -= 0.17 * math.sin(math.pi * t) * (0.35 + 0.65 * front)
    return dz + 0.012 * math.sin(y * 7.0 + x * 1.3) * left


def sheet_pt(x, y, z):
    return RSM @ Vector((x, y, z + sheet_dz(x, y)))


# прогон: у сломанного — треснул посередине и прогнулся вместе с листом
BEAM_YL = (BEAM_Y - RF) / math.cos(math.atan(SLOPE))
if BROKEN:
    zc = -RH - 0.065 - 0.012
    bpart('Beam_r', sheet_pt(1.49, BEAM_YL, zc), sheet_pt(0.06, BEAM_YL, zc), 0.12, BEAM_Z1 - BEAM_Z0, M_OLD, BODY,
          'Body', r=0.014, uvw=0.5, up=ROOF_UP, jag=1)
    bpart('Beam_l', sheet_pt(0.04, BEAM_YL, zc), sheet_pt(-1.50, BEAM_YL, zc), 0.12, BEAM_Z1 - BEAM_Z0, M_OLD, BODY,
          'Body', r=0.014, uvw=0.5, up=ROOF_UP, jag=-1)
else:
    bpart('Beam', (-1.50, BEAM_Y, (BEAM_Z0 + BEAM_Z1) / 2), (1.49, BEAM_Y, (BEAM_Z0 + BEAM_Z1) / 2), 0.12,
          BEAM_Z1 - BEAM_Z0, M_OLD, BODY, 'Body', r=0.014, uvw=0.5)
# стропила: верх — под листом
for i, x in enumerate(RAFT_X):
    p0 = (x, RF + 0.02, roof_under(RF + 0.02) - RH / 2)
    p1 = (x, RB - 0.04, roof_under(RB - 0.04) - RH / 2)
    if BROKEN and i == 0:
        # левое стропило упало на стол
        bpart('Rafter_fallen', tm((-1.08, -0.38, TOP_Z + 0.04)), tm((-0.12, 0.10, TOP_Z + 0.05)), 0.07, RH, M_OLD, BODY,
              'Body', uvw=0.5, roll=rad(80))
        continue
    if not BROKEN and i == 0:
        logpart('Rafter_fresh', p0, p1, 0.055, 0.05, [M_FRESH, M_FRESH_END], BODY, 'Body', seg=8, rings=3, uvw=0.5,
                seed=31)
        continue
    if BROKEN:
        a_, b_ = sheet_pt(x, 0.02, -RH / 2 - 0.012), sheet_pt(x, ROOF_L - 0.05, -RH / 2 - 0.012)
        bpart('Rafter', a_, b_, 0.07, RH, M_OLD, BODY, 'Body', uvw=0.5, up=ROOF_UP)
        continue
    bpart('Rafter', p0, p1, 0.07, RH, M_OLD, BODY, 'Body', uvw=0.5)
# подкосы правого столба (старые) и левого нового столба (свежие брёвна)
z_raft = roof_under(-0.06) - RH
bpart('BraceR_x', (RP.x - 0.02, BEAM_Y, 1.80), rm((0.98, BEAM_Y, BEAM_Z0 + 0.02)), 0.07, 0.07, M_OLD, BODY, 'Body', uvw=0.4)
bpart('BraceR_y', (RP.x, RP.y - 0.06, 1.70), rm((RAFT_X[2], -0.06, z_raft + 0.02)), 0.07, 0.07, M_OLD, BODY, 'Body', uvw=0.4)
if not BROKEN:
    logpart('BraceL_x', (NP.x + 0.04, NP.y - 0.04, 1.80), (-0.84, BEAM_Y, BEAM_Z0 + 0.02), 0.045, 0.04,
            [M_FRESH, M_FRESH_END], BODY, 'Body', seg=8, rings=2, uvw=0.4, seed=41)
    logpart('BraceL_y', (NP.x - 0.03, NP.y - 0.07, 1.70), (RAFT_X[0], -0.06, z_raft + 0.02), 0.045, 0.04,
            [M_FRESH, M_FRESH_END], BODY, 'Body', seg=8, rings=2, uvw=0.4, seed=42)
else:
    # подкос сорвался и лежит у задней ножки
    bpart('BraceL_fallen', (LEG_X[0] - 0.35, 0.95, 0.04), (LEG_X[0] + 0.25, 0.70, 0.04), 0.07, 0.07, M_OLD, BODY,
          'Body', uvw=0.4, jag=1)

# ---------- профлист ----------
bm = SH.bm_corrugated(ROOF_W, ROOF_L, period=0.186, height=0.036, ny=6 if BROKEN else 3, lip=0.024)
if BROKEN:
    # свободный левый край за стойкой щита перегнулся и обвис; остальное провисло (sheet_dz)
    for v in bm.verts:
        dx = v.co.x - XB
        if dx < 0:
            phi = rad(-40) * min(1.0, -dx / 0.12)
            ox, oz = v.co.x, v.co.z
            v.co.x = XB + dx * math.cos(phi) + oz * math.sin(phi)
            v.co.z = -dx * math.sin(phi) + oz * math.cos(phi)
        v.co.z += sheet_dz(v.co.x, v.co.y)
roofsheet = part('RoofSheet', bm, M_ROOF, PV['roof'], 'roof', uvw=0.55, smooth=False, wnormal=False)
SH.set_world(roofsheet, RSM)
if not BROKEN:
    # заплата из оцинкованного листа над левой половиной — «собрано из того, что было»
    pb = SH.bm_corrugated(PATCH_W, PATCH_L, period=PATCH_P, height=0.036, ny=4, lip=0.0)
    for v in pb.verts:                    # нижний (по скату) край отогнут вверх на 1,3 см, верхний — на 0,5 см
        t1 = (v.co.y - (PATCH_L - 0.13)) / 0.13
        t0 = (0.065 - v.co.y) / 0.065
        if t1 > 0:
            v.co.z += 0.013 * t1 * t1
        if t0 > 0:
            v.co.z += 0.005 * t0 * t0
    geo.move(pb, (0, 0, 0.0035))
    patch = part('RoofPatch', pb, M_GALV, PV['roof'], 'roof', uvw=1.0, smooth=False, wnormal=False)
    off = -ROOF_W / 2 + 0.186 * 2
    SH.set_world(patch, SLOPE_M @ Matrix.Translation((off + 0.279, 0.16, 0.0)))

# ---------- тиски ----------
VMAT = Matrix.Translation(VO) @ Matrix.Scale(VS, 4)
vj_parts = []


def vbox(name, size, center, mat, pv, node, uvw=1.5, r=0.008, seg=1, **kw):
    bm = geo.bm_roundbox(size, r, seg=seg)
    geo.move(bm, center)
    ob = part(name, bm, mat, pv, node, uvw=uvw, **kw)
    return SH.set_world(ob, VMAT)


def vlathe(name, prof, axis, center, mat, pv, node, uvw=1.4, seg=16, rot=None):
    bm = geo.bm_lathe(prof, seg=seg, axis=axis)
    if rot is not None:
        geo.xform(bm, rot)
    geo.move(bm, center)
    ob = part(name, bm, mat, pv, node, uvw=uvw)
    return SH.set_world(ob, VMAT)


# неподвижная часть: поворотное основание, корпус, губка, наковаленка
vlathe('ViseBase', [(0.0, 0.0), (0.105, 0.0), (0.105, 0.022), (0.092, 0.036), (0.0, 0.036)], 'Z', (0, 0.10, 0), M_VISE,
       BODY, 'Body')
vbox('ViseBody', (0.15, 0.24, 0.08), (0, 0.085, 0.075), M_VISE, BODY, 'Body')
vbox('ViseFixedJaw', (0.27, 0.075, 0.115), (0, 0.0075, 0.1475), M_VISE, BODY, 'Body', r=0.012)
vbox('ViseAnvil', (0.13, 0.12, 0.06), (0, 0.105, 0.145), M_VISE, BODY, 'Body', r=0.01)
vbox('ViseJawPlateF', (0.255, 0.014, 0.055), (0, -0.036, 0.177), M_JAW, BODY, 'Body', r=0.002, uvw=1.4)
# подвижная губка (узел vise_jaw): ползун уходит в корпус
jy1 = -0.042 - GAP
vbox('ViseJawPlateM', (0.255, 0.014, 0.055), (0, jy1 - 0.006, 0.177), M_JAW, PV['vise_jaw'], 'vise_jaw', r=0.002, uvw=1.4)
vbox('ViseMovJaw', (0.27, 0.07, 0.115), (0, jy1 - 0.012 - 0.035, 0.1475), M_VISE, PV['vise_jaw'], 'vise_jaw', r=0.012)
vbox('ViseSlide', (0.095, 0.30 + GAP, 0.06), (0, jy1 - 0.08 + (0.30 + GAP) / 2, 0.072), M_VISE, PV['vise_jaw'],
     'vise_jaw', r=0.008)
by0 = jy1 - 0.012 - 0.07
vlathe('ViseBoss', [(0.0, 0.0), (0.036, 0.0), (0.036, 0.034), (0.026, 0.042), (0.0, 0.042)], 'Y', (0, by0, 0.075),
       M_VISE, PV['vise_jaw'], 'vise_jaw', rot=Matrix.Rotation(math.pi, 4, 'Z'))
# винт с рукояткой (узел vise_screw — вращается вокруг своей оси Y)
sy = SCREW_Y
vlathe('ViseScrew', [(0.0, 0.0), (0.017, 0.0), (0.017, by0 - 0.042 - sy), (0.0, by0 - 0.042 - sy)], 'Y',
       (0, sy, 0.075), M_IRON, PV['vise_screw'], 'vise_screw', seg=10)
vlathe('ViseHub', [(0.0, -0.018), (0.03, -0.018), (0.03, 0.018), (0.0, 0.018)], 'Y', (0, sy, 0.075), M_IRON,
       PV['vise_screw'], 'vise_screw', seg=12)
bar_off = 0.13 if BROKEN else -0.10
bar_rot = Matrix.Rotation(rad(-35 if BROKEN else 8), 4, 'Y')
bb = geo.bm_tube([(-0.19 + bar_off, 0, 0), (0.19 + bar_off, 0, 0)], 0.013, seg=8)
for sx in (-1, 1):
    geo.merge_into(bb, geo.move(geo.bm_ico(0.024, 1), (sx * 0.19 + bar_off, 0, 0)))
geo.xform(bb, bar_rot)
geo.move(bb, (0, sy, 0.075))
ob = part('ViseBar', bb, M_STEEL, PV['vise_screw'], 'vise_screw', uvw=1.5)
SH.set_world(ob, VMAT)
if not BROKEN:
    # заготовка (общая железная полоса): игра показывает её, пока идёт крафт
    PV['workpiece'] = pivot('workpiece', VO + VS * Vector((0.02, -0.042 - GAP / 2, 0.205)))
    bm = geo.bm_roundbox((0.055, 0.02, 0.30), 0.003, seg=1)
    geo.move(bm, (0.02, -0.042 - GAP / 2, 0.205 + 0.05))
    ob = part('Workpiece', bm, M_IRON, PV['workpiece'], 'workpiece', uvw=1.2)
    SH.set_world(ob, VMAT)

# ---------- стружка на столешнице (ур. 1) ----------
if not BROKEN:
    # три завитка в заднем левом углу столешницы, у щита: сюда ничего не кладут — out_top_2 (x −1,095…−0,145)
    # занимает здесь только тонкий конец рукояти у y ≈ −0,10, а завитки лежат за ним (y 0,09…0,18). Лежат почти
    # плашмя, не выше 4 см над столом — положенный инструмент их не протыкает
    SHAVINGS = ((-1.06, 0.135, 0.036, 30, 8), (-0.975, 0.165, 0.030, 150, 12), (-0.90, 0.120, 0.033, 260, 6))
    for k, (x, y, R, ang, tilt) in enumerate(SHAVINGS):
        tb = geo.bm_torus(R, 0.011, seg=11, rseg=4, arc=300 - 20 * k, flat=0.35)
        for v in tb.verts:
            v.co.z += (math.atan2(v.co.y, v.co.x)) * 0.003   # спираль: подъём ±1 см
        geo.xform(tb, Matrix.Rotation(rad(ang), 4, 'Z') @ Matrix.Rotation(rad(tilt), 4, 'X'))
        zmin = min(v.co.z for v in tb.verts)
        geo.move(tb, (0, 0, -zmin))
        ob = part('Shaving', tb, M_SHAVING, DET, 'Details', uvw=0.6, smooth=False, wnormal=False)
        ob.location = (x, y, TOP_Z + 0.001)
        print('SHAVING', k, 'x %.3f y %.3f' % (x, y), 'height above top %.3f m' % (max(v.co.z for v in ob.data.vertices) + 0.001))

# ---------- пустышки для игры ----------
yaw_use = math.atan2((VO.x - HERO_LOC.x), -((VO.y - 0.10) - HERO_LOC.y))
OUT_ROT = tuple((TM.to_3x3() @ Matrix.Rotation(rad(-90), 3, 'Y')).to_euler())
EMPTIES = {
    'use': (HERO_LOC, (0, 0, yaw_use)),                          # здесь стоит герой; его перёд — ось −Y пустышки
    'bubble': (Vector((0.0, -0.20, ZF + 0.42)), (0, 0, 0)),      # пузырь состояния над навесом
    'vise': (VO + VS * Vector((0, -0.042 - GAP / 2, 0.205)), (0, 0, 0)),  # зажим тисков: тут заготовка
    'fx_work': (VO + VS * Vector((0, -0.07, 0.26)), (0, 0, 0)),  # стружка и искры при работе
    # готовые предметы лежат на столешнице: поворот +90° вокруг Z glTF (в Blender −90° вокруг Y) — рукоять (+Y
    # предмета) ложится влево (−X), полотно плашмя, лезвие к камере; игра кладёт предмет центром рамки на точку
    # out_top — вещи до 1,3 м (лопата), out_top_2 — до 0,95 м; вторая вещь кладётся в out_top_2
    # x 0,19 (−0,09 по ревью инструментов) и на 5 см глубже к щиту: полотно лопаты 1,21 м (x до 0,80) целиком
    # выходит из-за задней губки тисков; зазор топора в out_top и кирки в out_top_2 ≈ 5 см
    'out_top': (tm((0.19, -0.05, TOP_Z)), OUT_ROT),
    'fx_dust': (Vector((0.0, 0.0, 1.1)), (0, 0, 0)),              # центр облака пыли при переходе 0 → 1
}
if not BROKEN:
    EMPTIES['out_top_2'] = (tm((-0.62, -0.10, TOP_Z)), OUT_ROT)   # второй готовый предмет (шаг 2: топор и кирка)
for nm, (loc, rot) in EMPTIES.items():
    geo.empty('pv.' + nm, ROOT, loc, rot, props={'export_empty': nm, 'model': 'wb'})


def desc(o):
    for c in o.children:
        yield c
        yield from desc(c)


WB_MESHES = [o for o in desc(ROOT) if o.type == 'MESH']
WB_DETAILS = [o for o in WB_MESHES if o.get('node') == 'Details']
print('WORKBENCH PARTS', len(WB_MESHES), 'TRIS', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in WB_MESHES))

# ======================================================================================================
# ---------- ящик с инструментами прежнего хозяина: toolbox_old ----------
TB = geo.empty('pv.toolbox_old', size=0.2, props={'model_root': 'tb'})
TB.location = TB_LOC
TB.rotation_euler = (0, 0, TB_YAW)
toon.set_space(TB)
TBW, TBD, TBH, SKID = 0.90, 0.45, 0.30, 0.03
# крышка «домиком»: борт 4,5 см и подъём к коньку 7,3 см; ручка-дуга вдоль конька — главная примета ящика
LID_W, LID_D, LID_E, LID_R = TBW + 0.04, TBD + 0.03, 0.045, 0.073   # крышка шире корпуса на 2 см с боков
LATCH_X = TBW / 2 - 0.12                     # две защёлки по краям передней стенки
LAB_X, LAB_Z, LAB_W, LAB_H = -0.12, SKID + 0.15, 0.17, 0.10


def tb_paint_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    nw = sepxyz(nt, world_normal(nt))
    front = fm(nt, 'LESS_THAN', nw[1], -0.6)
    # бумажная бирка хозяина: выгорела (на 15 % темнее), по ней подтёк, верхний правый угол оторван
    ax = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, LAB_X))
    az = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, LAB_Z))
    inl = fm(nt, 'MULTIPLY', maprange(nt, ax, LAB_W / 2, LAB_W / 2 - 0.004, 0.0, 1.0),
             maprange(nt, az, LAB_H / 2, LAB_H / 2 - 0.004, 0.0, 1.0))
    jag = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 90.0, 1.0, (3.0, 1.0, 0.0)), 0.5), 0.02)
    diag = fm(nt, 'ADD', fm(nt, 'ADD', fm(nt, 'SUBTRACT', x, LAB_X + LAB_W / 2), fm(nt, 'SUBTRACT', z, LAB_Z + LAB_H / 2)), jag)
    torn = maprange(nt, diag, -0.05, -0.046, 1.0, 0.0)
    lab = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', inl, torn), front)
    c = mixc(nt, fm(nt, 'MULTIPLY', lab, 0.92), c, hx('#B8AE94'))
    lines = None
    for zc, x1 in ((LAB_Z + 0.022, LAB_X + 0.04), (LAB_Z, LAB_X + 0.055), (LAB_Z - 0.022, LAB_X + 0.02)):
        l_ = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, zc)), 0.0035, 0.0022, 0.0, 1.0),
                fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', x, LAB_X - 0.065), fm(nt, 'LESS_THAN', x, x1)))
        lines = l_ if lines is None else fm(nt, 'MAXIMUM', lines, l_)
    c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', lines, lab), 0.7), c, hx('#4A5262'))
    # подтёк: ржавая вода сбежала с защёлки по бирке и ниже по краске
    wob = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 25.0, 1.0, (8.0, 0.0, 2.0)), 0.5), 0.012)
    dx = fm(nt, 'ABSOLUTE', fm(nt, 'ADD', fm(nt, 'SUBTRACT', x, LAB_X - 0.03), wob))
    zt = maprange(nt, z, LAB_Z + LAB_H / 2 - 0.02, LAB_Z - LAB_H / 2 - 0.08, 0.0, 1.0)      # 0 сверху → 1 внизу
    width = fm(nt, 'SUBTRACT', 0.013, fm(nt, 'MULTIPLY', zt, 0.009))
    drip = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', dx, width),
              fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', z, LAB_Z + LAB_H / 2 - 0.015), fm(nt, 'GREATER_THAN', zt, 0.0)))
    drip = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', drip, front), fm(nt, 'SUBTRACT', 1.0, fm(nt, 'MULTIPLY', zt, 0.6)))
    c = mixc(nt, fm(nt, 'MULTIPLY', drip, fm(nt, 'ADD', 0.25, fm(nt, 'MULTIPLY', lab, 0.25))), c, hx('#7A6648'))
    # тёмные уголки-накладки по нижним рёбрам
    corner = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', x), TBW / 2 - 0.06, TBW / 2 - 0.055, 0.0, 1.0),
                maprange(nt, z, SKID + 0.09, SKID + 0.085, 0.0, 1.0))
    return mixc(nt, fm(nt, 'MULTIPLY', corner, 0.85), c, hx('#3A3D40'))


TB_BLUE = hx('#4C78B4')


def tb_extra(nt, p, n, c):
    c = tb_paint_extra(nt, p, n, c)
    # сверху (крышка) краска выгорела и облезла до серой грунтовки — на 20 м ящик не спорит с тисками
    onz = sepxyz(nt, texco(nt, None).outputs['Normal'])[2]
    top = maprange(nt, onz, 0.35, 0.6, 0.0, 1.0)
    prim = fm(nt, 'MULTIPLY', maprange(nt, noise(nt, p, 3.0, 2.0, (21.0, 3.0, 1.0)), 0.47, 0.485, 0.0, 1.0), top)
    c = mixc(nt, prim, c, hx('#9A9E99'))
    r = maprange(nt, noise(nt, p, 9.0, 2.0, (5.0, 1.0, 2.0)), 0.68, 0.71, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', r, 0.7), c, hx('#6E4630'))


M_TB = M('TbPaint', build=worn(TB_BLUE, hx('#8C918D'), hx('#7F98BC'), DIRT, SKID, SKID + 0.12, edge_thr=0.5,
                               nscale=5.0, seed=12.0, fade_amt=0.7, dirt_amt=0.8,
                               peel=dict(thr=0.60, scale=3.5, col=hx('#9A9E99')),
                               moss=dict(MOSS, dist=0.02, amt=0.6, zmin=SKID + 0.01), extra=tb_extra),
         gloss=0.4, rim=1.0)
# внутри — обысканный и пустой: ровная серо-синяя грунтовка, 2–3 крупных пятна ржавчины почти той же яркости
# (разница ≤ 15 %), тёмное только в углах (запечённое затенение)
M_TB_IN = M('TbInside', build=worn(hx('#56606A'), hx('#4E575F'), hx('#5B656F'), hx('#4C5157'), SKID + 0.01, SKID + 0.07,
                                   edge_thr=0.8, nscale=3.0, seed=13.0, fade_amt=0.0, dirt_amt=0.35, fine_amt=0.3,
                                   peel=dict(thr=0.62, scale=2.0, col=hx('#66574B'), soft=0.04, rim=0.0)))
M_TB_TRAY = M('TbTray', build=worn(hx('#647079'), hx('#58626B'), hx('#6C7780'), hx('#50565C'), -1, -1, edge_thr=0.62,
                                   nscale=3.0, seed=16.0, fade_amt=0.2, dirt_amt=0.0, fine_amt=0.3,
                                   peel=dict(thr=0.64, scale=2.4, col=hx('#6F6156'), soft=0.04, rim=0.0)))
M_TB_IRON = M('TbIron', build=worn(hx('#3E4145'), RUST, hx('#4A4D51'), GRIME, -1, -1, edge_thr=0.45, nscale=12.0,
                                   seed=14.0, dirt_amt=0.0, peel=dict(thr=0.5, scale=12.0, col=RUST)), gloss=0.4)
M_TB_SKID = M('TbSkid', build=SH.wood(hx('#6F665B'), hx('#544C43'), hx('#8C857B'), DIRT, 0.0, 0.04, grain=0.14,
                                      seed=15.0, tone=0.3, cracks=dict(scale=8.0, width=0.03, region=0.5,
                                                                        col=hx('#3E3832'))))


def tb_pivot(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    return geo.empty('pv.tb.' + name, parent or TB, loc, rot, props={'export_node': name, 'model': 'tb'})


def tbpart(name, bm, mats, pv, node, uvw=1.0, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, wnormal=True, **props):
    pr = {'node': node, 'uvw': uvw, 'model': 'tb', 'tone': rnd.random()}
    pr.update(props)
    return geo.mk_obj(name, bm, mats, pv, loc, rot, smooth=smooth, wnormal=wnormal, props=pr)


def cbox(size, r=0.0):
    """Брусок с фаской в один сегмент (44 треугольника; без фаски — 12): для мелких деталей ящика."""
    bm = bmesh.new()
    geo.layers(bm)
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if r > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=1, profile=0.5, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    geo.mark_edges(bm)
    return bm


def open_box(size, r, wall, depth, cavity_mat=1):
    """Коробка со скруглёнными рёбрами и полостью сверху (стенки толщиной wall)."""
    bm = geo.bm_roundbox(size, r, seg=1)
    hz = size[2] / 2
    top = [f for f in bm.faces if all(v.co.z > hz - 1e-5 for v in f.verts)]
    bmesh.ops.inset_region(bm, faces=top, thickness=wall, depth=0.0)
    ext = bmesh.ops.extrude_face_region(bm, geom=top)
    nv = [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=(0, 0, -depth))
    bmesh.ops.delete(bm, geom=[f for f in top if f.is_valid], context='FACES_ONLY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        c = f.calc_center_median()
        if abs(c.x) < size[0] / 2 - wall - 0.002 and abs(c.y) < size[1] / 2 - wall - 0.002 and \
                -hz + 0.004 < c.z < hz - 0.003:
            f.material_index = cavity_mat
    geo.mark_edges(bm)
    return bm


TR_W, TR_D, TR_H = TBW - 0.048, TBD - 0.048, 0.075         # съёмный лоток в верхней трети
TR_Z = SKID + TBH - 0.018 - TR_H                           # низ лотка (верх бортика на 1,8 см ниже края ящика)
TPV = {'Body': tb_pivot('Body'), 'lid': tb_pivot('lid', (0, TBD / 2 - 0.005, SKID + TBH)),
       'tray': tb_pivot('tray', (0, 0, TR_Z))}
# корпус: коробка со скруглёнными рёбрами, сверху полость (видна при открытой крышке)
bm = open_box((TBW, TBD, TBH), 0.022, 0.014, TBH - 0.03)
geo.move(bm, (0, 0, SKID + TBH / 2))
if DETAIL:
    dent_bm(bm, [((0.25, -TBD / 2, SKID + 0.10), 0.045, 0.0035), ((-0.33, -TBD / 2, SKID + 0.22), 0.04, 0.003),
                 ((0.06, -TBD / 2, SKID + 0.25), 0.03, 0.002), ((TBW / 2, 0.06, SKID + 0.13), 0.05, 0.003),
                 ((-0.15, TBD / 2, SKID + 0.15), 0.05, 0.003)], cuts=14, min_area=0.05, seed=2.0)
tbpart('TbBody', bm, [M_TB, M_TB_IN], TPV['Body'], 'Body', uvw=1.2)
# уступы вдоль длинных стенок: на них стоит лоток
for sy in (-1, 1):
    lg = cbox((TR_W, 0.014, 0.012))
    tbpart('TbLedge', geo.move(lg, (0, sy * (TBD / 2 - 0.014 - 0.007), TR_Z - 0.006)), M_TB_IN, TPV['Body'], 'Body',
           uvw=0.4)
# полозья снизу
for y in (-TBD / 2 + 0.07, TBD / 2 - 0.07):
    b2 = cbox((TBW - 0.04, 0.05, SKID), 0.005)
    tbpart('TbSkid', geo.move(b2, (0, y, SKID / 2)), M_TB_SKID, TPV['Body'], 'Body', uvw=0.5)
# боковые ручки-скобы
for sx in (-1, 1):
    hb = geo.bm_tube([(sx * (TBW / 2), -0.075, SKID + TBH - 0.07), (sx * (TBW / 2 + 0.045), -0.06, SKID + TBH - 0.085),
                      (sx * (TBW / 2 + 0.045), 0.06, SKID + TBH - 0.085), (sx * (TBW / 2), 0.075, SKID + TBH - 0.07)],
                     0.011, seg=8)
    tbpart('TbHandle', hb, M_TB_IRON, TPV['Body'], 'Body', uvw=0.6)
    pl = cbox((0.008, 0.20, 0.05), 0.002)
    tbpart('TbHandlePlate', geo.move(pl, (sx * (TBW / 2 + 0.003), 0, SKID + TBH - 0.075)), M_TB_IRON, TPV['Body'],
           'Body', uvw=0.5)
# две защёлки по краям передней стенки (≈ 0,10 м): планка на корпусе, ось и рычаг, заходящий на борт крышки
fy = -TBD / 2
for sx in (-1, 1):
    lt = geo.move(cbox((0.056, 0.008, 0.07)), (sx * LATCH_X, fy - 0.004, SKID + TBH - 0.04))
    geo.merge_into(lt, geo.move(cbox((0.046, 0.046, 0.018), 0.004), (sx * LATCH_X, fy - 0.023, SKID + TBH - 0.068)))
    geo.merge_into(lt, geo.move(cbox((0.04, 0.010, 0.10), 0.003), (sx * LATCH_X, fy - 0.040, SKID + TBH - 0.02)))
    tbpart('TbLatch', lt, M_TB_IRON, TPV['Body'], 'Body', uvw=0.7)
# лоток (узел tray): открытая коробочка с перегородками, посередине — ручка-перемычка; пустой
tr = open_box((TR_W, TR_D, TR_H), 0.008, 0.007, TR_H - 0.008, cavity_mat=0)
geo.move(tr, (0, 0, TR_H / 2))
DIV_Y = 0.03
divs = [((TR_W - 0.016, 0.007, TR_H - 0.014), (0, DIV_Y, (TR_H - 0.014) / 2 + 0.007))]
for x in (-0.22, 0.10):                           # передние отсеки
    divs.append(((0.007, TR_D / 2 + DIV_Y - 0.012, TR_H - 0.03), (x, (-TR_D / 2 + DIV_Y) / 2 + 0.002, (TR_H - 0.03) / 2 + 0.007)))
for x in (-0.06, 0.25):                           # задние отсеки
    divs.append(((0.007, TR_D / 2 - DIV_Y - 0.012, TR_H - 0.03), (x, (TR_D / 2 + DIV_Y) / 2 - 0.002, (TR_H - 0.03) / 2 + 0.007)))
divs.append(((0.20, 0.009, 0.026), (0, DIV_Y, TR_H + 0.002)))       # ручка лотка над перемычкой (ниже края ящика)
for k, (sz, c) in enumerate(divs):
    geo.merge_into(tr, geo.move(cbox(sz, 0.003 if k == len(divs) - 1 else 0.0), c))
geo.mark_edges(tr)
tbpart('TbTray', tr, M_TB_TRAY, TPV['tray'], 'tray', uvw=0.9)
# крышка «домиком» на петле (узел lid): шарнир — задний верхний край корпуса
LP = TPV['lid']
lpts = [(-LID_D / 2, 0.0), (LID_D / 2, 0.0), (LID_D / 2, LID_E), (0.035, LID_E + LID_R), (-0.035, LID_E + LID_R),
        (-LID_D / 2, LID_E)]
lb = SH.bm_prism(lpts, LID_W, LID_W / 2)
geo.xform(lb, Matrix.Rotation(math.pi / 2, 4, 'Z'))
bmesh.ops.bevel(lb, geom=lb.edges[:], offset=0.007, segments=1, profile=0.5, affect='EDGES')
bmesh.ops.recalc_face_normals(lb, faces=lb.faces[:])
lb.normal_update()
for f in lb.faces:
    if f.normal.z < -0.5:
        f.material_index = 1              # изнутри крышка — та же грунтовка, что и внутри ящика
geo.mark_edges(lb)
LCY = -LID_D / 2 + 0.005                  # середина крышки по глубине (от шарнира)
geo.move(lb, (0, LCY, -0.004))
if DETAIL:
    dent_bm(lb, [((-0.25, LCY - 0.10, 0.085), 0.05, 0.004), ((0.18, LCY + 0.11, 0.09), 0.06, 0.003),
                 ((0.33, LCY - 0.15, 0.06), 0.035, 0.003), ((-0.06, LCY - 0.17, 0.055), 0.04, 0.0025)],
            cuts=14, min_area=0.03, seed=5.0)


# Краска крышки — в координатах самой крышки (узор не плывёт, когда она открыта). Скаты — цельный выгоревший синий
# на тон темнее корпуса; серый грунт только там, где краска стирается по-настоящему: по свесам и торцам-углам;
# конёк — светлая стёртая полоса металла, по ней «домик» читается сверху. Грунта и металла вместе ≤ 25 % крышки.
def lid_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    ay = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', y, LCY))          # от конька поперёк
    ax = fm(nt, 'ABSOLUTE', x)
    big = fm(nt, 'SUBTRACT', noise(nt, p, 7.0, 2.0, (17.0, 4.0, 1.0)), 0.5)
    fine = fm(nt, 'SUBTRACT', noise(nt, p, 24.0, 2.0, (3.0, 9.0, 2.0)), 0.5)
    ridge = maprange(nt, fm(nt, 'ADD', ay, fm(nt, 'MULTIPLY', fine, 0.02)), 0.026, 0.020, 0.0, 1.0)
    ridge = fm(nt, 'MULTIPLY', ridge, maprange(nt, z, 0.095, 0.105, 0.0, 1.0))
    eave = maprange(nt, fm(nt, 'ADD', ay, fm(nt, 'MULTIPLY', big, 0.045)), 0.214, 0.220, 0.0, 1.0)
    eave = fm(nt, 'MULTIPLY', eave, maprange(nt, z, 0.022, 0.030, 0.0, 1.0))      # низ борта остаётся синим
    gable = maprange(nt, fm(nt, 'ADD', ax, fm(nt, 'MULTIPLY', big, 0.06)), 0.432, 0.440, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MAXIMUM', eave, gable), c, hx('#9A9E99'))
    c = mixc(nt, ridge, c, hx('#B9BCB6'))
    r = maprange(nt, noise(nt, p, 9.0, 2.0, (5.0, 1.0, 2.0)), 0.70, 0.73, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', r, 0.7), c, hx('#6E4630'))


# выгорание уже в цвете (fade_amt 0): крышка печётся открытой, и выгорание по нормали в мире дало бы другой тон
# сколы по рёбрам у worn выключены (edge_thr 2): у низкополигональной крышки все вершины на рёбрах, и «сколы»
# заливали целые скаты пятнами — это и был камуфляж; стёртые места рисует lid_extra
M_TB_LID = M('TbLidPaint', build=worn(hx('#5073A4'), hx('#8C918D'), hx('#5D7EAB'), DIRT, -1, -1, edge_thr=2.0,
                                      nscale=5.0, seed=18.0, fade_amt=0.0, dirt_amt=0.0, fine_amt=0.35, space=LP,
                                      extra=lid_extra), gloss=0.4, rim=1.0)
tbpart('TbLid', lb, [M_TB_LID, M_TB_IN], LP, 'lid', uvw=1.3, keep_bottom=1)
RZ = LID_E + LID_R - 0.004                # верх конька
hd = geo.bm_tube([(-0.14, LCY, RZ + 0.004), (-0.13, LCY, RZ + 0.055), (-0.08, LCY, RZ + 0.08),
                  (0.08, LCY, RZ + 0.08), (0.13, LCY, RZ + 0.055), (0.14, LCY, RZ + 0.004)], 0.013, seg=8)
for sx in (-1, 1):                        # проушины ручки на коньке
    geo.merge_into(hd, geo.move(cbox((0.045, 0.05, 0.024), 0.005), (sx * 0.14, LCY, RZ + 0.006)))
tbpart('TbLidHandle', hd, M_TB_IRON, LP, 'lid', uvw=0.6)
for sx in (-1, 1):                        # ответные скобы защёлок на борту крышки
    kp = cbox((0.044, 0.008, 0.022))
    tbpart('TbKeeper', geo.move(kp, (sx * LATCH_X, -LID_D + 0.005 - 0.004, 0.018)), M_TB_IRON, LP, 'lid', uvw=0.4)
for sx in (-1, 1):
    hg = geo.bm_cyl(0.012, 0.11, 8, 'X')
    tbpart('TbHinge', geo.move(hg, (sx * 0.28, 0.012, 0.0)), M_TB_IRON, LP, 'lid', uvw=0.3)
if DETAIL:
    # заклёпки на корпусе: накладки ручек, планки защёлок, уголки, петли
    pts = []
    for sx in (-1, 1):
        for yy in (-0.08, 0.08):
            for dz in (-0.014, 0.014):
                pts.append(((sx * (TBW / 2 + 0.007), yy, SKID + TBH - 0.075 + dz), (sx, 0, 0)))
        for dx in (-0.024, 0.024):
            pts.append(((sx * LATCH_X + dx, -TBD / 2 - 0.008, SKID + TBH - 0.012), (0, -1, 0)))
    corner = None
    for sx in (-1, 1):
        for sy in (-1, 1):
            fp = cbox((0.045, 0.003, 0.085), 0.001)
            geo.move(fp, (sx * (TBW / 2 - 0.045), sy * (TBD / 2 + 0.0015), SKID + 0.0445))
            sp = cbox((0.003, 0.045, 0.085), 0.001)
            geo.move(sp, (sx * (TBW / 2 + 0.0015), sy * (TBD / 2 - 0.045), SKID + 0.0445))
            geo.merge_into(fp, sp)
            corner = fp if corner is None else geo.merge_into(corner, fp)
            for zz in (SKID + 0.02, SKID + 0.066):
                pts.append(((sx * (TBW / 2 - 0.045), sy * (TBD / 2 + 0.003), zz), (0, sy, 0)))
                pts.append(((sx * (TBW / 2 + 0.003), sy * (TBD / 2 - 0.045), zz), (sx, 0, 0)))
    tbpart('TbCorners', corner, M_TB_IRON, TPV['Body'], 'Body', uvw=0.6)
    leaves = None
    for sx in (-1, 1):
        lf = cbox((0.09, 0.003, 0.035), 0.001)
        geo.move(lf, (sx * 0.28, TBD / 2 + 0.0015, SKID + TBH - 0.02))
        leaves = lf if leaves is None else geo.merge_into(leaves, lf)
        for dx in (-0.03, 0.03):
            pts.append(((sx * 0.28 + dx, TBD / 2 + 0.003, SKID + TBH - 0.02), (0, 1, 0)))
    tbpart('TbHingeLeaf', leaves, M_TB_IRON, TPV['Body'], 'Body', uvw=0.5)
    # защёлки: ось рычага и выдавленное ребро на рычаге
    lx = None
    for sx in (-1, 1):
        pin = geo.bm_cyl(0.0045, 0.054, 10, 'X')
        geo.move(pin, (sx * LATCH_X, -TBD / 2 - 0.023, SKID + TBH - 0.068))
        rib = cbox((0.012, 0.003, 0.07), 0.001)
        geo.move(rib, (sx * LATCH_X, -TBD / 2 - 0.0465, SKID + TBH - 0.02))
        geo.merge_into(pin, rib)
        lx = pin if lx is None else geo.merge_into(lx, pin)
    tbpart('TbLatchPin', lx, M_TB_IRON, TPV['Body'], 'Body', uvw=0.5)
    tbpart('TbRivets', rivets(pts), M_TB_IRON, TPV['Body'], 'Body', uvw=0.4)
    # крышка: закатанный край по низу борта и заклёпки на проушинах ручки
    y0, y1, zr, xr, rc = LCY - LID_D / 2 - 0.0012, LCY + LID_D / 2 + 0.0012, -0.001, LID_W / 2 + 0.0012, 0.01
    path = []
    for (cx, cy, a0) in ((xr - rc, y1 - rc, 0), (-xr + rc, y1 - rc, 90), (-xr + rc, y0 + rc, 180), (xr - rc, y0 + rc, 270)):
        for k in range(4):
            a = math.radians(a0 + 90 * k / 3)
            path.append((cx + rc * math.cos(a), cy + rc * math.sin(a), zr))
    path.append(path[0])
    bead = geo.bm_tube(path, 0.0038, seg=8)
    tbpart('TbLidBead', bead, M_TB_LID, LP, 'lid', uvw=0.8)
    lp_ = []
    for sx in (-1, 1):
        for dy in (-0.015, 0.015):
            lp_.append(((sx * (0.14 + 0.013), LCY + dy, RZ + 0.018), (0, 0, 1)))
    tbpart('TbLidRivets', rivets(lp_), M_TB_IRON, LP, 'lid', uvw=0.4)

# герой подходит с левого переднего угла (со стороны верстака) под 45° и приседает лицом к центру ящика: камера
# видит руки на крышке, а не спину; перёд — −Y пустышки (в glTF +Z), поворот +135° вокруг вертикали
TB_EMPTIES = {'use': (Vector((-0.55, -0.55, 0)), (0, 0, rad(135))),
              'loot': (Vector((0, 0, SKID + TBH + 0.12)), (0, 0, 0))}   # откуда вылетают доски и железо
for nm, (loc, rot) in TB_EMPTIES.items():
    geo.empty('pv.tb.' + nm, TB, loc, rot, props={'export_empty': nm, 'model': 'tb'})
TB_MESHES = [o for o in desc(TB) if o.type == 'MESH']
TB_DETAILS = [o for o in TB_MESHES if o.get('node') == 'Details']
LID_OPEN = rad(-108)
print('TOOLBOX PARTS', len(TB_MESHES), 'TRIS', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in TB_MESHES))
toon.set_space(ROOT)

# ---------- сцена превью ----------
SH.make_shelter_ground(patch=(0.35, -1.25, 2.6, 1.0))
HANDS = Vector((0.86, -0.67, 1.0))           # обе руки на рукоятке винта тисков
SH.make_hero_posed(HERO_LOC, VO + Vector((0, -0.10, 0)), hands=HANDS, lean_deg=14)
P.setup_outline([([o for o in WB_MESHES if o not in WB_DETAILS], 1, True), (WB_DETAILS, 1, False),
                 (list(desc(P.ST['hero'])), 2, True),
                 ([o for o in TB_MESHES if o not in TB_DETAILS], 3, True), (TB_DETAILS, 3, False)])
if not BROKEN:
    TPV['lid'].rotation_euler = (LID_OPEN, 0, 0)      # после шага 2 ящик стоит открытым навсегда
REST = {o.name: o.matrix_basis.copy() for o in bpy.data.objects}
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, NAME + '.blend'))
print('SAVED BLEND', NAME)


# ======================================================================================================
# ---------- кадры ----------
def want(k):
    return not FRAMES or k in FRAMES


def path(n):
    return os.path.join(OUT, n + '.png')


def pose_reset(night=False, lid_open=None):
    for o in bpy.data.objects:
        if o.name in REST:
            o.matrix_basis = REST[o.name].copy()
        if o.type == 'MESH' and not o.get('marker'):
            o.hide_render = False
    if lid_open is not None:
        TPV['lid'].rotation_euler = (LID_OPEN if lid_open else 0.0, 0, 0)
    for o in bpy.data.objects:
        if o.get('marker'):
            o.hide_render = True
    P.set_mode(night)
    bpy.context.view_layer.update()


def frame_dir(width, target, yaw_deg):
    """Игровая камера (55°, 25°), повёрнутая вокруг цели на yaw_deg (180 — вид сзади)."""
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
    print('CROP', dst, 'size px', x1 - x0, y1 - y0)
    return (x0, y0, x1, y1)


def bbox_pts(extra=()):
    pts = [Vector((x, y, z)) for x in (-1.55, 1.55) for y in (-1.3, 1.15) for z in (0.0, ZF + 0.05)]
    pts += [Vector(p) for p in extra]
    return pts


def render(name, **kw):
    P.render(path(name), **kw)


CLOSE_T = Vector((0.30, -0.25, 0.95))
OVER_T = Vector((0.45, -0.05, 0.85))
TB_PTS = [TB_LOC + Vector((sx * 0.5, sy * 0.3, z)) for sx in (-1, 1) for sy in (-1, 1) for z in (0, 0.5)]
HERO_PTS = [HERO_LOC + Vector((0, 0, 1.8))]
if want('closeup'):
    pose_reset()
    P.frame(3.8, CLOSE_T)
    render('01_closeup_day')
if want('work'):
    pose_reset()
    P.frame(2.0, VO + Vector((0.12, -0.25, 0.15)))
    render('02_work_hands')
if want('day8'):
    pose_reset()
    P.frame(8.0, OVER_T)
    render('03_8m_day')
if want('night8'):
    pose_reset(night=True)
    P.frame(8.0, OVER_T)
    render('04_8m_night')
def _box_blur(a, r):
    k = 2 * r + 1
    for ax in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[ax] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax)
        a = (np.take(c, range(k, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - k), axis=ax)) / k
    return a


def bw_check(src, dst, box):
    """Ч/б-проверка 20 м: яркость (Rec. 709 по sRGB) — резкий и размытый кадр рядом; замер навеса и травы."""
    a = P._load(src)[:, :, :3]
    Y = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    mx, mn = a.max(axis=2), a.min(axis=2)
    S = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)

    def samp(pts, arr):
        out = []
        for p_ in pts:
            x, y = P.to_pixels(p_)
            if 2 <= x < arr.shape[1] - 2 and 2 <= y < arr.shape[0] - 2:
                out.append(float(np.median(arr[y - 2:y + 3, x - 2:x + 3])))
        return out
    rp = [sheet_pt(x, yy, 0.03) for x in np.linspace(-1.25, 1.25, 11) for yy in np.linspace(0.2, ROOF_L - 0.12, 6)]
    gp = [Vector((x, y, 0.0)) for x in (-3.6, -3.1, -2.6) for y in (-0.4, 0.5, 1.4)]
    r_y, g_y, r_s = samp(rp, Y), samp(gp, Y), samp(rp, S)
    print('BW_CHECK %s roof luma median %.0f p25 %.0f | grass luma %.0f | roof saturation median %.0f%% p90 %.0f%%' % (
        NAME, np.median(r_y) * 255, np.percentile(r_y, 25) * 255, np.median(g_y) * 255, np.median(r_s) * 100,
        np.percentile(r_s, 90) * 100))
    x0, y0, x1, y1 = box
    g = Y[y0:y1, x0:x1]
    gb = _box_blur(g, 5)
    pad = np.ones((g.shape[0], 12))
    row = np.concatenate([g, pad, gb], axis=1)
    row = np.repeat(np.repeat(row, 2, axis=0), 2, axis=1)
    rgba = np.ones(row.shape + (4,), dtype=np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = row
    P._save(rgba, dst)


for key, night, nm in (('day20', False, '05_20m_day'), ('night20', True, '06_20m_night')):
    if want(key):
        pose_reset(night=night)
        P.frame(20.0, (0.6, 0.3, 0))
        render(nm)
        box = crop_around(path(nm), path(nm + '_crop_x3'), bbox_pts(TB_PTS + HERO_PTS), pad=24, scale=3)
        if not night:
            bw_check(path(nm), path(nm + '_bw'), box)
if want('closeup_night'):
    pose_reset(night=True)
    P.frame(3.8, CLOSE_T)
    render('07_closeup_night')
if want('sil'):
    pose_reset()
    P.frame(6.0, Vector((0.0, 0.0, 1.0)))
    P.silhouette(True, keep=WB_MESHES)
    render('08_silhouette')
    P.silhouette(False)

if want('dirs'):
    # 8 направлений (постройку можно повернуть в режиме стройки): весь набор — верстак, ящик, герой у use
    hero = P.ST['hero']
    tiles_day, tiles_sil = [], []
    for o in (hero, TB):
        o.parent = ROOT
        o.matrix_parent_inverse = Matrix.Identity(4)
    region = [Vector((x, y, z)) for x in (-3.0, 3.0) for y in (-3.0, 3.0) for z in (0.0, 2.7)]   # ящик стоит до x ≈ 2.8
    for i, hd in enumerate((0, 45, 90, 135, 180, 225, 270, 315)):
        pose_reset()
        ROOT.rotation_euler = (0, 0, rad(hd))
        bpy.context.view_layer.update()
        P.frame(20.0, (0.0, 0.0, 0.0))
        tmp = path('_dir_%03d' % hd)
        render('_dir_%03d' % hd)
        crop_around(tmp, tmp.replace('.png', '_c.png'), region, pad=4, scale=1)
        tiles_day.append(tmp.replace('.png', '_c.png'))
        keep = WB_MESHES + TB_MESHES + [o for o in desc(hero) if o.type == 'MESH']
        P.silhouette(True, keep=keep)
        tmp2 = path('_dirsil_%03d' % hd)
        render('_dirsil_%03d' % hd)
        P.silhouette(False)
        crop_around(tmp2, tmp2.replace('.png', '_c.png'), region, pad=4, scale=1)
        tiles_sil.append(tmp2.replace('.png', '_c.png'))
    P.montage(tiles_day, 4, path('09_dirs20_day'))
    P.montage(tiles_sil, 4, path('10_dirs20_sil'))
    for o in (hero, TB):
        o.parent = None
    pose_reset()
    for f_ in os.listdir(OUT):
        if f_.startswith('_dir'):
            os.remove(os.path.join(OUT, f_))

if want('side'):
    pose_reset()
    P.look_at((-7.2, -0.35, 1.05), (0.0, -0.35, 1.25), fov_deg=38)
    render('11_side_ground')
if want('front'):
    pose_reset()
    P.look_at((0.55, -7.6, 1.0), (0.55, 0.0, 1.25), fov_deg=38)
    render('12_front_ground')
if want('rear'):
    pose_reset()
    frame_dir(8.0, (0.3, 0.2, 0.8), 180)
    render('13_rear_8m')
    frame_dir(4.6, (0.0, 0.35, 1.2), 180)
    render('13b_rear_close')

if want('points'):
    # точки для игры: цветные метки с подписями поверх крупного плана
    pose_reset()
    mk = []
    em = bpy.data.materials.new('MarkerMat')
    nt = em.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.85, 0.1, 1); e.inputs['Strength'].default_value = 3
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs['Surface'])
    tm_ = bpy.data.materials.new('LabelMat')
    nt = tm_.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (0.02, 0.02, 0.05, 1)
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs['Surface'])
    for nm, (loc, rot) in EMPTIES.items():
        s_ = geo.mk_obj('Marker_' + nm, geo.bm_ico(0.035, 2), em, None, loc, wnormal=False)
        s_.pass_index = 0
        cu = bpy.data.curves.new('Label_' + nm, 'FONT')
        cu.body = nm
        cu.size = 0.09
        lab = bpy.data.objects.new('Label_' + nm, cu)
        sc.collection.objects.link(lab)
        lab.data.materials.append(tm_)
        if nm == 'vise':                           # подпись слева, чтобы не налезала на fx_work
            cu.align_x = 'RIGHT'
            lab.location = Vector(loc) + Vector((-0.10, -0.32, 0.02))
        else:
            lab.location = Vector(loc) + Vector((0.05, -0.05, 0.05))
        lab.rotation_euler = (math.pi / 2 - P.PITCH, 0, 0)
        lab.visible_shadow = False
        mk += [s_, lab]
    # стрелка «куда смотрит герой» у use
    loc, rot = EMPTIES['use']
    fwd = Matrix.Rotation(rot[2], 3, 'Z') @ Vector((0, -1, 0))
    ar = geo.bm_tube([loc + Vector((0, 0, 0.02)), loc + fwd * 0.45 + Vector((0, 0, 0.02))], 0.015, seg=6)
    a_ = geo.mk_obj('Marker_use_dir', ar, em, None, smooth=False, wnormal=False)
    mk.append(a_)
    # use ящика: метка и стрелка в мировых осях (ящик стоит в TB_LOC с поворотом TB_YAW)
    tl, tr_ = TB_EMPTIES['use']
    tw = TB.matrix_world @ tl
    tf = Matrix.Rotation(TB_YAW + tr_[2], 3, 'Z') @ Vector((0, -1, 0))
    mk.append(geo.mk_obj('Marker_tb_use', geo.bm_ico(0.035, 2), em, None, tw, wnormal=False))
    mk.append(geo.mk_obj('Marker_tb_use_dir', geo.bm_tube([tw + Vector((0, 0, 0.02)), tw + tf * 0.4 + Vector((0, 0, 0.02))],
                                                         0.015, seg=6), em, None, smooth=False, wnormal=False))
    cu = bpy.data.curves.new('Label_tb_use', 'FONT')
    cu.body = 'toolbox use'
    cu.size = 0.09
    lab = bpy.data.objects.new('Label_tb_use', cu)
    sc.collection.objects.link(lab)
    lab.data.materials.append(tm_)
    cu.align_x = 'RIGHT'
    lab.location = tw + Vector((-0.08, -0.05, 0.05))
    lab.rotation_euler = (math.pi / 2 - P.PITCH, 0, 0)
    mk.append(lab)
    # габариты готовых вещей: предмет лежит центром рамки на точке, рукоятью (+Y предмета) влево. Топор 0,8 м —
    # в out_top, кирка 0,9 м — в out_top_2 (шаг 2); пунктир — лопата 1,3 м, она бывает только в out_top
    pm = bpy.data.materials.new('ProxyMat')
    nt = pm.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (0.95, 0.35, 0.1, 1); e.inputs['Strength'].default_value = 2
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs['Surface'])
    proxies = [('out_top', 0.80, 0.07, 0.024), ('out_top', 1.30, 0.012, 0.03)]
    if 'out_top_2' in EMPTIES:
        proxies.append(('out_top_2', 0.90, 0.07, 0.024))
    for k, (nm, ln, wd, th) in enumerate(proxies):
        loc, rot = EMPTIES[nm]
        mw = Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4()
        # в осях пустышки (Blender): длина предмета (+Y glTF предмета) — локальная Z, «вверх» над столом — локальная X
        bx = geo.bm_roundbox((th, wd, ln), 0.002, seg=1)
        geo.move(bx, (th / 2 + (0.03 if ln > 1.0 else 0.0), 0, 0))
        o = geo.mk_obj('Proxy_%d' % k, bx, pm, None, wnormal=False)
        o.matrix_world = mw
        mk.append(o)
    for o in desc(P.ST['hero']):
        o.hide_render = True
    P.frame(5.6, Vector((0.35, -0.35, 1.2)))
    render('14_points')
    for o in mk:
        bpy.data.objects.remove(o, do_unlink=True)
    pose_reset()

if want('tb'):
    TBT = TB_LOC + Vector((0.0, 0.0, 0.22))
    for nm, op in (('15_toolbox_closed', False), ('16_toolbox_open', True)):
        pose_reset(lid_open=op)
        P.frame(1.9, TBT)
        render(nm)
    for nm, op in (('17_toolbox_sil', False), ('17b_toolbox_sil_open', True)):   # игровая камера 55°
        pose_reset(lid_open=op)
        P.frame(2.4, TBT + Vector((0.0, 0.12, 0.1)))
        P.silhouette(True, keep=TB_MESHES)
        render(nm)
        P.silhouette(False)
    pose_reset(lid_open=True)
    P.look_at(TB_LOC + Vector((-0.9, -1.9, 0.75)), TBT, fov_deg=30)
    render('18_toolbox_open_low')
    pose_reset()

if want('lk'):
    # ящик крупно и с 8 м; верстак спрятан (сравниваем только ящик), болванка героя рядом для масштаба
    TBT = TB_LOC + Vector((0.0, 0.0, 0.22))
    pose_reset(lid_open=False)
    for o in WB_MESHES:
        o.hide_render = True
    P.frame(1.9, TBT)
    render('lk_toolbox_close')
    P.frame(8.0, TBT + Vector((-0.4, 0.0, 0.3)))
    render('lk_toolbox_8m')
    pts_ = [P.to_pixels(p_) for p_ in TB_PTS + [HERO_LOC + Vector((0, 0, 1.8)), HERO_LOC]]
    xs_ = [p_[0] for p_ in pts_]; ys_ = [p_[1] for p_ in pts_]
    cx_, cy_ = (min(xs_) + max(xs_)) / 2, (min(ys_) + max(ys_)) / 2
    hw = max(max(xs_) - min(xs_), (max(ys_) - min(ys_)) * 16 / 9) / 2 + 40
    hh = hw * 9 / 16
    P.crop(path('lk_toolbox_8m'), path('lk_toolbox_8m_crop_x2'),
           (int(cx_ - hw), int(cy_ - hh), int(cx_ + hw), int(cy_ + hh)), scale=2)
    pose_reset()

if want('pair'):
    o0 = os.path.join(OUT_ROOT, 'state0')
    o1 = os.path.join(OUT_ROOT, 'state1')
    for nm in ('03_8m_day', '01_closeup_day', '05_20m_day_crop_x3', '05_20m_day_bw', '08_silhouette'):
        a, b = os.path.join(o0, nm + '.png'), os.path.join(o1, nm + '.png')
        if os.path.exists(a) and os.path.exists(b):
            P.montage([a, b], 2, os.path.join(OUT_ROOT, 'pair_' + nm + '.png'))
print('BUILD DONE')

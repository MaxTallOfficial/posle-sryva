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
# Кадры (по умолчанию все): closeup work day8 night8 day20 night20 closeup_night sil dirs side front rear points
#                           tb (ящик: закрыт, открыт, силуэт) pair (0 и 1 рядом, если отрендерены оба)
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
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, geo, preview as P, shelter as SH
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, world_normal, combxyz, vm, put, S
from lib.toon import toon_mat, worn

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
TB_LOC, TB_YAW = Vector((2.0, -0.70, 0.0)), rad(-4)   # ящик прежнего хозяина: по ТЗ (41; 26,3) при верстаке (39; 27)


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


# инструменты на щите: (u, v) от центра щита, u — вправо, v — вверх; материалы: steel, wood, iron, rubber
SAW_C = (-0.66, 0.10)
TOOLS = [
    dict(name='Saw', parts=[('poly', rot_pts([(-0.96, 0.0), (-0.50, 0.0), (-0.50, 0.17), (-0.96, 0.08)], SAW_C, -3), 'steel', 0.008),
                            ('poly', rot_pts([(-0.515, -0.02), (-0.36, -0.02), (-0.33, 0.09), (-0.37, 0.21), (-0.515, 0.21)], SAW_C, -3), 'wood', 0.026)],
         nails=[(-0.44, 0.145), (-0.91, 0.105)]),
    dict(name='Hammer', parts=[('poly', rect(-0.22, -0.06, 0.044, 0.38), 'wood', 0.034),
                               ('poly', [(-0.32, 0.135), (-0.12, 0.135), (-0.11, 0.165), (-0.12, 0.19), (-0.32, 0.19)], 'iron', 0.046)],
         nails=[(-0.27, 0.105), (-0.17, 0.105)]),
    dict(name='Wrench', parts=[('poly', rect(-0.03, 0.0, 0.042, 0.33, 8), 'steel', 0.013),
                               ('circle', (-0.054, 0.170), 0.044, 'steel', 0.013),
                               ('circle', (-0.007, -0.165), 0.037, 'steel', 0.013)],
         nails=[(-0.05, 0.125)]),
    dict(name='Square', parts=[('poly', rect(0.15, 0.03, 0.06, 0.40), 'wood', 0.03),
                               ('poly', rect(0.29, -0.145, 0.24, 0.045), 'steel', 0.009)],
         nails=[(0.19, 0.06), (0.36, -0.11)]),
    dict(name='Pliers', parts=[('poly', rect(0.468, -0.07, 0.03, 0.24, -6), 'rubber', 0.02),
                               ('poly', rect(0.512, -0.07, 0.03, 0.24, 6), 'rubber', 0.02),
                               ('circle', (0.49, 0.075), 0.036, 'steel', 0.022),
                               ('poly', [(0.47, 0.09), (0.51, 0.09), (0.505, 0.20), (0.475, 0.20)], 'steel', 0.018)],
         nails=[(0.49, 0.03)]),
    dict(name='Chisel1', parts=[('poly', rect(0.625, 0.11, 0.044, 0.13), 'wood', 0.036),
                                ('poly', [(0.61, 0.045), (0.64, 0.045), (0.638, -0.105), (0.612, -0.105)], 'steel', 0.010)],
         nails=[(0.598, 0.17), (0.652, 0.17)]),
    dict(name='Chisel2', parts=[('poly', rect(0.71, 0.10, 0.044, 0.12), 'wood', 0.036),
                                ('poly', [(0.698, 0.04), (0.722, 0.04), (0.721, -0.08), (0.699, -0.08)], 'steel', 0.010)],
         nails=[(0.683, 0.155), (0.737, 0.155)]),
    # силуэт топора пустует и у починенного верстака: топор прежнего хозяина ржавеет у ворот
    dict(name='Axe', empty=True, parts=[('poly', rect(0.87, 0.02, 0.046, 0.44), 'wood', 0.034),
                                        ('poly', [(0.85, 0.15), (1.00, 0.12), (1.015, 0.30), (0.85, 0.27)], 'iron', 0.03)],
         nails=[(0.87, 0.10), (0.87, -0.13)]),
]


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
    return mixc(nt, fm(nt, 'MULTIPLY', amt, 0.85 if BROKEN else 0.92), c, paint)


M_BOARD = M('Board', build=SH.wood(BOARD_COL[0], BOARD_COL[1], BOARD_COL[2], DIRT, 0.85, 0.95, grain=0.12,
                                   seed=5.0, tone=0.4, edge_col=BOARD_COL[2], knots=0.5, fade_amt=0.4,
                                   cracks=dict(scale=7.0, width=0.025, region=0.5 if BROKEN else 0.65,
                                               col=hx('#5A5046')),
                                   moss=dict(MOSS, amt=0.6) if BROKEN else None, extra=board_extra))


# профлист навеса: терракотовая краска (палитра убежища), ржавые подтёки по скату, листья в канавках у заднего края
def roof_extra(L, broken):
    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        valley = maprange(nt, z, 0.012, 0.004, 0.0, 1.0)
        st = noise(nt, p, 2.6, 2.0, (1.0, 2.0, 3.0), stretch=(1.0, 0.14, 1.0))
        rust = maprange(nt, st, 0.60 if broken else 0.64, 0.63 if broken else 0.67, 0.0, 1.0)
        c = mixc(nt, fm(nt, 'MULTIPLY', rust, 0.85), c, mixc(nt, 0.5, RUST, RUST2))
        back = maprange(nt, y, L - 0.55, L - 0.08, 0.0, 1.0)
        leaf = maprange(nt, noise(nt, p, 6.0, 2.0, (4.0, 1.0, 0.0)), 0.45, 0.55, 0.0, 1.0)
        c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', valley, back), fm(nt, 'MULTIPLY', leaf, 0.85)), c, hx('#6B5B3C'))
        if broken:
            mo = maprange(nt, noise(nt, p, 3.0, 2.0, (9.0, 3.0, 1.0)), 0.52, 0.56, 0.0, 1.0)
            mb = maprange(nt, y, L * 0.35, L * 0.8, 0.0, 1.0)
            c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', valley, fm(nt, 'MULTIPLY', mo, mb)), 0.85), c, hx('#6F7B3E'))
        return c
    return ex


ROOF_L = RB - RF
M_ROOF = M('Roof', build=worn(hx('#B06C4A') if BROKEN else hx('#B8683F'), hx('#8C5C42') if BROKEN else hx('#8E5236'),
                              hx('#C29070') if BROKEN else hx('#C88660'), DIRT, -1, -1, edge_thr=0.66 if BROKEN else 0.70,
                              nscale=3.0, seed=6.0, fade_amt=0.55 if BROKEN else 0.4, dirt_amt=0.0, space=None,
                              peel=dict(thr=0.60, scale=1.5, col=hx('#8E5E43')) if BROKEN else None,
                              extra=roof_extra(ROOF_L, BROKEN)), gloss=0.2)
M_GALV = M('Galv', build=worn(hx('#878B87'), hx('#6C706C'), hx('#939792'), DIRT, -1, -1, edge_thr=0.6, nscale=5.0,
                              seed=7.0, fade_amt=0.4, dirt_amt=0.0, space=None,
                              extra=lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, noise(nt, p, 5.0, 2.0, (2, 2, 2), stretch=(1.0, 0.15, 1.0)), 0.63, 0.66, 0.0, 1.0), 0.7), c, RUST)),
              gloss=0.2)

# тиски: синяя краска — примета верстака; у сломанного облезла до ржавчины
VISE_BLUE = hx('#2B60B6')
M_VISE = M('Vise', build=worn(VISE_BLUE, hx('#3B3E42'), hx('#4E7CC4'), GRIME, TOP_Z, TOP_Z + 0.05, edge_thr=0.5,
                              nscale=7.0, seed=8.0, fade_amt=0.5 if BROKEN else 0.3, dirt_amt=0.6,
                              peel=dict(thr=0.52, scale=5.0, col=RUST) if BROKEN else dict(thr=0.68, scale=7.0, col=hx('#45484C')),
                              moss=dict(MOSS, dist=0.02, amt=0.5) if BROKEN else None), gloss=0.5, rim=1.0)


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
M_SHAVING = M('Shaving', build=lambda nt, g: mixc(nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 40.0, 1.0),
                                                               0.4, 0.6, 0.0, 1.0), hx('#EED3A0'), hx('#D9B57E')))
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
    ob = part(name, bm, mats, pv, node, uvw=uvw, **props)
    return SH.set_world(ob, Mw)


def logpart(name, p0, p1, r0, r1, mats, pv, node, seg=9, rings=3, broken=None, uvw=1.0, seed=0, **props):
    Mw, L = SH.beam_frame(p0, p1)
    bm = SH.bm_log(L, r0, r1, seg=seg, rings=rings, rnd=random.Random(seed or len(name)), broken=broken)
    ob = part(name, bm, mats, pv, node, uvw=uvw, **props)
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

# ---------- инструменты на щите и гвозди ----------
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
    for j, (u, v) in enumerate(tdef['nails']):
        bent = BROKEN and (j + len(tdef['name'])) % 3 == 0
        L = 0.065
        if bent:
            pts = [(u, -0.0, v), (u, -0.038, v), (u + 0.02, -0.055, v - 0.018)]
        else:
            pts = [(u, 0.0, v), (u, -L, v + 0.004)]
        bm = geo.bm_tube(pts, 0.0075, seg=6)
        geo.merge_into(bm, geo.move(geo.bm_cyl(0.015, 0.005, 8, 'Y'), (pts[-1][0], pts[-1][1] - 0.002, pts[-1][2])))
        ob = part('Nail', bm, M_IRON, DET, 'Details', uvw=0.4, smooth=False, wnormal=False)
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
    pb = SH.bm_corrugated(0.558, 0.52, period=0.186, height=0.036, ny=2, lip=0.0)
    geo.move(pb, (0, 0, 0.0035))
    patch = part('RoofPatch', pb, M_GALV, PV['roof'], 'roof', uvw=0.5, smooth=False, wnormal=False)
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
for sx in (-1, 1):       # болты основания
    bm = geo.bm_lathe([(0.0, 0.0), (0.017, 0.0), (0.017, 0.014), (0.012, 0.02), (0.0, 0.02)], seg=6)
    geo.move(bm, (sx * 0.072, 0.17, 0.036))
    ob = part('ViseBolt', bm, M_IRON, DET, 'Details', uvw=0.5, smooth=False, wnormal=False)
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
    for k in range(5):
        ang = rnd.uniform(0, 2 * math.pi)
        R = rnd.uniform(0.035, 0.05)
        tb = geo.bm_torus(R, 0.011, seg=9, rseg=4, arc=rnd.uniform(250, 330), flat=0.35)
        for v in tb.verts:
            v.co.z += (math.atan2(v.co.y, v.co.x)) * 0.009   # спираль
        x = VX - 0.36 + rnd.uniform(-0.16, 0.14)
        y = TY0 + 0.14 + rnd.uniform(-0.05, 0.14)
        ob = part('Shaving', tb, M_SHAVING, DET, 'Details', uvw=0.5, smooth=False, wnormal=False)
        ob.location = (x, y, TOP_Z + 0.016)
        ob.rotation_euler = (rad(rnd.uniform(65, 95)), 0, ang)

# ---------- пустышки для игры ----------
yaw_use = math.atan2((VO.x - HERO_LOC.x), -((VO.y - 0.10) - HERO_LOC.y))
EMPTIES = {
    'use': (HERO_LOC, (0, 0, yaw_use)),                          # здесь стоит герой; его перёд — ось −Y пустышки
    'bubble': (Vector((0.0, -0.20, ZF + 0.42)), (0, 0, 0)),      # пузырь состояния над навесом
    'vise': (VO + VS * Vector((0, -0.042 - GAP / 2, 0.205)), (0, 0, 0)),  # зажим тисков: тут заготовка
    'fx_work': (VO + VS * Vector((0, -0.07, 0.26)), (0, 0, 0)),  # стружка и искры при работе
    'out_top': (tm((0.05, -0.16, TOP_Z)), (0, 0, 0)),             # готовый предмет лежит на столешнице
    'fx_dust': (Vector((0.0, 0.0, 1.1)), (0, 0, 0)),              # центр облака пыли при переходе 0 → 1
}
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
TBW, TBD, TBH, SKID = 0.90, 0.45, 0.345, 0.03
LID_T = 0.065


def tb_paint_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    nw = sepxyz(nt, world_normal(nt))
    # бумажная бирка хозяина на передней стенке: строчки текста — только в текстуре
    front = fm(nt, 'LESS_THAN', nw[1], -0.6)
    inl = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', x, -0.26)), 0.085, 0.08, 0.0, 1.0),
             maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, SKID + 0.22)), 0.05, 0.045, 0.0, 1.0))
    lab = fm(nt, 'MULTIPLY', inl, front)
    c = mixc(nt, fm(nt, 'MULTIPLY', lab, 0.92), c, hx('#D9CDAE'))
    lines = None
    for zc, x1 in ((SKID + 0.24, -0.20), (SKID + 0.22, -0.22), (SKID + 0.20, -0.24)):
        l = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, zc)), 0.0035, 0.0022, 0.0, 1.0),
               fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', x, -0.325), fm(nt, 'LESS_THAN', x, x1)))
        lines = l if lines is None else fm(nt, 'MAXIMUM', lines, l)
    c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', lines, lab), 0.8), c, hx('#3E4A5E'))
    # тёмные уголки-накладки по рёбрам
    corner = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', x), TBW / 2 - 0.06, TBW / 2 - 0.055, 0.0, 1.0),
                maprange(nt, z, SKID + 0.09, SKID + 0.085, 0.0, 1.0))
    return mixc(nt, fm(nt, 'MULTIPLY', corner, 0.85), c, hx('#3A3D40'))


TB_BLUE = hx('#4C78B4')


def tb_extra(nt, p, n, c):
    c = tb_paint_extra(nt, p, n, c)
    r = maprange(nt, noise(nt, p, 9.0, 2.0, (5.0, 1.0, 2.0)), 0.66, 0.69, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', r, 0.75), c, hx('#6E4630'))


M_TB = M('TbPaint', build=worn(TB_BLUE, hx('#8C918D'), hx('#7F98BC'), DIRT, SKID, SKID + 0.12, edge_thr=0.5,
                               nscale=5.0, seed=12.0, fade_amt=0.7, dirt_amt=0.8,
                               peel=dict(thr=0.60, scale=3.5, col=hx('#9A9E99')),
                               moss=dict(MOSS, dist=0.02, amt=0.6, zmin=SKID + 0.01), extra=tb_extra),
         gloss=0.4, rim=1.0)
M_TB_IN = M('TbInside', build=worn(hx('#2F3438'), RUST, hx('#3A4044'), hx('#6E4A30'), SKID + 0.01, SKID + 0.10,
                                   edge_thr=0.5, nscale=7.0, seed=13.0, fade_amt=0.0, dirt_amt=0.9,
                                   peel=dict(thr=0.58, scale=6.0, col=RUST)))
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


TPV = {'Body': tb_pivot('Body'), 'Details': tb_pivot('Details'),
       'lid': tb_pivot('lid', (0, TBD / 2 - 0.005, SKID + TBH))}
# корпус: коробка со скруглёнными рёбрами, сверху — полость (видна, когда крышка открыта)
bm = geo.bm_roundbox((TBW, TBD, TBH), 0.022, seg=1)
top = [f for f in bm.faces if all(v.co.z > TBH / 2 - 1e-5 for v in f.verts)]
bmesh.ops.inset_region(bm, faces=top, thickness=0.014, depth=0.0)
ext = bmesh.ops.extrude_face_region(bm, geom=top)
nv = [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]
bmesh.ops.translate(bm, verts=nv, vec=(0, 0, -(TBH - 0.03)))
bmesh.ops.delete(bm, geom=[f for f in top if f.is_valid], context='FACES_ONLY')   # исходная крышка полости
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
for f in bm.faces:
    c = f.calc_center_median()
    if abs(c.x) < TBW / 2 - 0.016 and abs(c.y) < TBD / 2 - 0.016 and -TBH / 2 + 0.02 < c.z < TBH / 2 - 0.005:
        f.material_index = 1
geo.mark_edges(bm)
tbpart('TbBody', geo.move(bm, (0, 0, SKID + TBH / 2)), [M_TB, M_TB_IN], TPV['Body'], 'Body', uvw=1.2)
# полозья снизу
for y in (-TBD / 2 + 0.07, TBD / 2 - 0.07):
    b2 = geo.bm_roundbox((TBW - 0.04, 0.05, SKID), 0.006, seg=1)
    tbpart('TbSkid', geo.move(b2, (0, y, SKID / 2)), M_TB_SKID, TPV['Body'], 'Body', uvw=0.5)
# боковые ручки-скобы
for sx in (-1, 1):
    hb = geo.bm_tube([(sx * (TBW / 2), -0.075, SKID + TBH - 0.07), (sx * (TBW / 2 + 0.045), -0.06, SKID + TBH - 0.085),
                      (sx * (TBW / 2 + 0.045), 0.06, SKID + TBH - 0.085), (sx * (TBW / 2), 0.075, SKID + TBH - 0.07)],
                     0.011, seg=8)
    tbpart('TbHandle', hb, M_TB_IRON, TPV['Body'], 'Body', uvw=0.6)
    pl = geo.bm_roundbox((0.008, 0.20, 0.05), 0.003, seg=1)
    tbpart('TbHandlePlate', geo.move(pl, (sx * (TBW / 2 + 0.003), 0, SKID + TBH - 0.075)), M_TB_IRON, TPV['Body'],
           'Body', uvw=0.5)
# скоба замка на корпусе (мелочь)
st = geo.bm_tube([(-0.022, -TBD / 2 + 0.002, SKID + TBH - 0.07), (-0.022, -TBD / 2 - 0.02, SKID + TBH - 0.07),
                  (0.022, -TBD / 2 - 0.02, SKID + TBH - 0.07), (0.022, -TBD / 2 + 0.002, SKID + TBH - 0.07)], 0.007, seg=6)
tbpart('TbStaple', st, M_TB_IRON, TPV['Details'], 'Details', uvw=0.4, smooth=False, wnormal=False)
# внутри пусто: пара ржавых болтов на дне (всё ценное — 6 досок и 8 железа — герой забирает при открытии)
for k, (x, y) in enumerate(((-0.25, 0.05), (0.18, -0.08), (0.30, 0.10))):
    bt = geo.bm_tube([(x, y, SKID + 0.042), (x + 0.05 * math.cos(k * 2.1), y + 0.05 * math.sin(k * 2.1), SKID + 0.042)],
                     0.008, seg=6)
    tbpart('TbLooseBolt', bt, M_TB_IRON, TPV['Details'], 'Details', uvw=0.3, smooth=False, wnormal=False)
# крышка на петле (узел lid): шарнир — задний верхний край корпуса
LP = TPV['lid']
lb = geo.bm_roundbox((TBW + 0.02, TBD + 0.02, LID_T), 0.02, seg=1, cuts=(2, 1, 0))
for v in lb.verts:                                   # середина крышки приподнята, края скошены
    if v.co.z > 0:
        v.co.z += 0.022 * (1 - abs(v.co.y) / ((TBD + 0.02) / 2)) ** 0.7
geo.move(lb, (0, -(TBD + 0.02) / 2 + 0.005, LID_T / 2 - 0.004))
tbpart('TbLid', lb, M_TB, LP, 'lid', uvw=1.3, keep_bottom=1)
hd = geo.bm_tube([(-0.13, -0.235, LID_T + 0.01), (-0.12, -0.235, LID_T + 0.07), (-0.07, -0.235, LID_T + 0.10),
                  (0.07, -0.235, LID_T + 0.10), (0.12, -0.235, LID_T + 0.07), (0.13, -0.235, LID_T + 0.01)], 0.014, seg=8)
for sx in (-1, 1):                                   # проушины ручки
    geo.merge_into(hd, geo.move(geo.bm_roundbox((0.04, 0.05, 0.03), 0.006, seg=1), (sx * 0.13, -0.235, LID_T + 0.01)))
tbpart('TbLidHandle', hd, M_TB_IRON, LP, 'lid', uvw=0.5)
hp = geo.bm_roundbox((0.06, 0.012, 0.10), 0.004, seg=1)
tbpart('TbHasp', geo.move(hp, (0, -(TBD + 0.02) - 0.002, -0.025)), M_TB_IRON, LP, 'lid', uvw=0.5)
for sx in (-1, 1):
    hg = geo.bm_cyl(0.012, 0.11, 8, 'X')
    tbpart('TbHinge', geo.move(hg, (sx * 0.28, 0.012, 0.0)), M_TB_IRON, LP, 'lid', uvw=0.3)
TB_EMPTIES = {'use': (Vector((0, -0.70, 0)), (0, 0, math.pi)),          # герой приседает лицом к ящику (перёд — −Y пустышки)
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
for key, night, nm in (('day20', False, '05_20m_day'), ('night20', True, '06_20m_night')):
    if want(key):
        pose_reset(night=night)
        P.frame(20.0, (0.6, 0.3, 0))
        render(nm)
        crop_around(path(nm), path(nm + '_crop_x3'), bbox_pts(TB_PTS + HERO_PTS), pad=24, scale=3)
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
    region = [Vector((x, y, z)) for x in (-2.6, 2.6) for y in (-2.6, 2.6) for z in (0.0, 2.7)]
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
    pose_reset(lid_open=False)
    P.frame(1.9, TBT)
    P.silhouette(True, keep=TB_MESHES)
    render('17_toolbox_sil')
    P.silhouette(False)
    pose_reset(lid_open=True)
    P.look_at(TB_LOC + Vector((-0.9, -1.9, 0.75)), TBT, fov_deg=30)
    render('18_toolbox_open_low')
    pose_reset()

if want('pair'):
    o0 = os.path.join(OUT_ROOT, 'state0')
    o1 = os.path.join(OUT_ROOT, 'state1')
    for nm in ('03_8m_day', '01_closeup_day', '05_20m_day_crop_x3', '08_silhouette'):
        a, b = os.path.join(o0, nm + '.png'), os.path.join(o1, nm + '.png')
        if os.path.exists(a) and os.path.exists(b):
            P.montage([a, b], 2, os.path.join(OUT_ROOT, 'pair_' + nm + '.png'))
print('BUILD DONE')

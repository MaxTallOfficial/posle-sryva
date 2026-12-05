# Дом хозяина (убежище): house_0 (заколочен, старт, износ «заброшенное») и house_1 (обжит после шага 5, «рабочее»).
# Одна сборка с параметром состояния: переход 0 → 1 под облаком пыли выглядит как тот же дом, с которого сняли доски
# (те же стены, окна, крыльцо, мачта; доски на окнах и подпорка двери — отдельный узел boards).
#
# Запуск (из корня репозитория):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b --factory-startup --python art/source/house/build_house.py --python-exit-code 1 -- state=1 [кадры]
#   "$B" -b art/source/house/house_1.blend --python art/source/house/export_house.py --python-exit-code 1
#   (то же с state=0 и house_0.blend)
# Кадры (по умолчанию все): closeup mast day8 night8 night11 day20 night20 home sil dirs side front rear points open
#                           bw pair (0 и 1 рядом, если отрендерены оба)
# Куда рендерить: переменная HOUSE_RENDERS (по умолчанию временная папка сборщика), подпапки state0 / state1.
#
# Образец из нашего мира — старый деревенский дом из бруса на кирпичном цоколе: брус с остатками на углах, два окна с
# тёмными резными наличниками (кокошник сверху, подзор снизу) по сторонам крыльца, крыльцо из досок с двумя ступенями и
# перилами, над дверью двускатный козырёк с причелинами и «полотенцем», двускатная крыша из терракотового профлиста с
# заплатой из дорожного знака «P», кирпичная печная труба, на коньке — мачта радио с солнечной панелью корпорации и
# янтарным огоньком Опекуна. Под окном слева — наклонный люк погреба-кладовки, справа у угла — доска под электрощиток.
# Запоминающаяся деталь — заплата из синего знака «Парковка» на терракотовой крыше и янтарный огонёк над коньком;
# у заколоченного дома ещё берёзка, выросшая из трубы (у обжитого на её месте колпак и дым).
# Тона: светлое — выгоревший серо-бежевый брус; тёмное — наличники, цоколь, щели, дверь; акцент — терракота крыши и
# янтарь мачты (каталог 2.1). Красного нет.
# Оси: фасад и крыльцо — к камере (−Y, юг), право — +X (восток), верх — +Z. Корень — на земле в центре площадки 9 × 7 м
# (по ТЗ центр дома (48; 36,5)).
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix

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
LIVED = STATE == 1
NAME = 'house_%d' % STATE
ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT_ROOT = os.environ.get('HOUSE_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/house')
OUT = os.path.join(OUT_ROOT, 'state%d' % STATE)
rad = math.radians
rnd = random.Random(11)

sc = P.setup_scene((1920, 1080), 32)
ROOT = geo.empty('pv.' + NAME, size=0.5, props={'model_root': 'house'})
toon.set_space(ROOT)

# ---------- размеры (метры) ----------
Z0 = 0.55                     # верх цоколя = уровень пола и порога
H = 0.25                      # высота венца бруса (брус толще настоящего — читается с 20 м)
N = 12                        # венцов
ZT = Z0 + N * H               # 3.55 — верх стен
T = 0.20                      # толщина бруса
CH = 0.035                    # фаска: между венцами — канавка
XO = 3.80                     # наружные грани торцевых стен (запад/восток)
YS, YN = -1.85, 3.00          # наружные грани южной (фасад) и северной стен
YC = (YS + YN) / 2            # 0.575 — линия конька
D2 = (YN - YS) / 2            # 2.425
PR = 0.22                     # остатки бруса за углом
OVH = 0.30                    # свес крыши
ZW = ZT + 0.20                # лист кровли над наружной гранью стены
ZR = 5.42                     # лист у конька (конёк с коньковой планкой — 5,5)
TANA = (ZR - ZW) / D2
ALPHA = math.atan(TANA)
XR = XO + PR + OVH            # 4.32 — торец кровли
YE_S, YE_N = YS - OVH, YN + OVH
ZE = ZW - OVH * TANA          # высота карниза
DOOR = (-0.50, 0.50, Z0, Z0 + 8 * H)                  # проём двери: x0, x1, z0, z1
WIN_W = 0.95
WIN_Z = (Z0 + 3 * H, Z0 + 8 * H)                      # подоконник 1,30, верх 2,55
WINS = [('window_l', -2.2), ('window_r', 2.2)]
PORCH_X, PORCH_D = 1.15, 1.10                          # крыльцо: полуширина, глубина площадки
DECK_Z = Z0 - 0.02
STEP_W, STEP_T = 0.65, 0.28                            # ступени: полуширина, проступь
Y_DECK = YS - PORCH_D
Y_STEP2, Y_STEP1 = Y_DECK - STEP_T, Y_DECK - 2 * STEP_T
HOOD_D, HOOD_HW, HOOD_ZE, HOOD_ZR = 0.52, 0.82, 2.76, 3.22   # козырёк над дверью
CHIM = (-1.50, 0.10)          # труба
MAST = (2.20, YC)             # мачта на коньке
MAST_TOP = 7.20
PANEL_X, PANEL_Z = 3.30, 1.55                          # доска под электрощиток (ТЗ: на фасаде у правого угла)
CELLAR_X, CELLAR_W, CELLAR_D = -2.20, 0.90, 0.64       # люк погреба: центр, ширина, вылет
HERO_LOC = Vector((0.0, Y_STEP1 - 0.45, 0.0))          # use: у нижней ступени, лицом к двери


def z_roof(y):
    """Высота нижней плоскости профлиста (впадины) над точкой y."""
    return ZR - abs(y - YC) * TANA


# ---------- материалы ----------
M = toon_mat
DIRT, GRIME = hx('#5E5843'), hx('#4A4538')
RUST, RUST2 = hx('#8A4B2A'), hx('#6E3A22')
MOSS = dict(dist=0.045, amt=0.9 if not LIVED else 0.35, brk=0.42 if not LIVED else 0.5, col=hx('#66733A'),
            col2=hx('#8A9448'))


def seams(axis, period, width, col, amt=0.85, offset=0.0):
    """extra для wood(): тёмные швы между досками поперёк локальной оси axis (0 — X, 1 — Y, 2 — Z)."""
    def ex(nt, po, pr, c):
        a = fm(nt, 'ADD', sepxyz(nt, po)[axis], offset)
        f = fm(nt, 'FRACT', fm(nt, 'DIVIDE', a, period))
        d = fm(nt, 'MULTIPLY', fm(nt, 'MINIMUM', f, fm(nt, 'SUBTRACT', 1.0, f)), period)
        line = maprange(nt, d, width * 0.5, width * 0.2, 0.0, 1.0)
        return mixc(nt, fm(nt, 'MULTIPLY', line, amt), c, col)
    return ex


def seams_bump(axis, period, width, offset=0.0):
    def bump(nt):
        po = texco(nt, None).outputs['Object']
        a = fm(nt, 'ADD', sepxyz(nt, po)[axis], offset)
        f = fm(nt, 'FRACT', fm(nt, 'DIVIDE', a, period))
        d = fm(nt, 'MULTIPLY', fm(nt, 'MINIMUM', f, fm(nt, 'SUBTRACT', 1.0, f)), period)
        return maprange(nt, d, width * 0.5, 0.0, 1.0, 0.0)
    return bump


def chain(*fns):
    def ex(nt, po, pr, c):
        for f in fns:
            c = f(nt, po, pr, c)
        return c
    return ex


# брус стен: выгоревший серо-бежевый, у каждого венца свой оттенок (свойство 'tone'), трещины вдоль волокон,
# грязь по нижним венцам, мох в канавках между венцами (у заколоченного дома — много)
M_LOG = M('Log', build=SH.wood(hx('#DCD5C6'), hx('#ABA294'), hx('#E6E2D7'), DIRT, Z0 - 0.15, Z0 + 0.75,
                               grain=0.12, gscale=1.6, seed=1.0, tone=0.5, tone_col=hx('#C8BFB1'),
                               edge_col=hx('#E4DFD4'), edge_thr=0.64, knots=0.5, fade_amt=0.45,
                               dirt_amt=0.75 if not LIVED else 0.55,
                               cracks=dict(scale=4.0, width=0.03, region=0.5 if not LIVED else 0.6,
                                           col=hx('#635C51'), amt=0.65),
                               moss=MOSS))
M_LOG_END = M('LogEnd', build=SH.end_grain(hx('#C4BAA6'), hx('#A39984'), hx('#6A6152'), DIRT, Z0 - 0.15, Z0 + 0.75,
                                           ring_step=0.05))     # кольца ≥ 5 см: «пятак» читается и в атласе


# кирпич цоколя, крыльца и трубы: тёмный, крупный, с пятнами старой штукатурки; продухи в цоколе
def _brick(nt, p, bh=0.095, bw=0.28, seed=0.0):
    x, y, z = sepxyz(nt, p)
    row = fm(nt, 'FLOOR', fm(nt, 'DIVIDE', z, bh))
    u = fm(nt, 'ADD', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, y), bw), fm(nt, 'MULTIPLY', fm(nt, 'MODULO', row, 2.0), 0.5))
    fu = fm(nt, 'FRACT', u)
    fz = fm(nt, 'FRACT', fm(nt, 'DIVIDE', z, bh))
    du = fm(nt, 'MULTIPLY', fm(nt, 'MINIMUM', fu, fm(nt, 'SUBTRACT', 1.0, fu)), bw)
    dz = fm(nt, 'MULTIPLY', fm(nt, 'MINIMUM', fz, fm(nt, 'SUBTRACT', 1.0, fz)), bh)
    d = fm(nt, 'MINIMUM', du, dz)
    mort = maprange(nt, d, 0.006, 0.011, 1.0, 0.0)
    wn = nt.nodes.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '3D'
    put(nt, wn.inputs['Vector'], combxyz(nt, fm(nt, 'FLOOR', u), row, seed))
    plaster = maprange(nt, noise(nt, p, 1.3, 2.0, (seed + 3.0, 1.0, 2.0)), 0.56, 0.58, 0.0, 1.0)
    return mort, wn.outputs['Value'], plaster


def brick_build(base, base2, mortar, plaster_col, zlow, zhigh, plaster_amt=1.0, moss=None, vents=(), soot=None,
                seed=0.0):
    def build(nt, g):
        p = texco(nt, toon._space('default')).outputs['Object']
        mort, wn, pl = _brick(nt, p, seed=seed)
        c = mixc(nt, wn, base, base2)
        c = mixc(nt, mort, c, mortar)
        pn = noise(nt, p, 6.0, 2.0, (seed, 2.0, 0.0))
        pc = mixc(nt, maprange(nt, pn, 0.35, 0.65, 0.0, 1.0), plaster_col, mixc(nt, 1.0, plaster_col, (0.9, 0.9, 0.88, 1), 'MULTIPLY'))
        c = mixc(nt, fm(nt, 'MULTIPLY', pl, plaster_amt), c, pc)
        x, y, z = sepxyz(nt, p)
        nn = noise(nt, p, 2.0, 1.0, (seed + 1.0, 0, 0))
        zz = fm(nt, 'ADD', z, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', nn, 0.5), (zhigh - zlow) * 0.9))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, zz, zlow, zhigh, 1.0, 0.0), 0.75), c, DIRT)
        for (vx, vz, vw, vh) in vents:      # продухи: тёмные квадраты на кладке
            mx = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'ADD', x, y), vx)), vw / 2, vw / 2 - 0.01, 0.0, 1.0)
            mz = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, vz)), vh / 2, vh / 2 - 0.01, 0.0, 1.0)
            c = mixc(nt, fm(nt, 'MULTIPLY', mx, mz), c, hx('#1F1C1A'))
        if soot:                            # копоть у верха трубы
            zs = soot
            c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, zz, zs - 0.35, zs, 0.0, 1.0), 0.85), c, hx('#2B2826'))
        if moss:
            c = SH.crevice_moss(nt, p, c, moss, seed)
        return c
    return build


def brick_bump(seed=0.0):
    def bump(nt):
        p = texco(nt, toon._space('default')).outputs['Object']
        mort, wn, pl = _brick(nt, p, seed=seed)
        h = fm(nt, 'SUBTRACT', 1.0, fm(nt, 'MULTIPLY', mort, fm(nt, 'SUBTRACT', 1.0, pl)))
        return fm(nt, 'ADD', h, fm(nt, 'MULTIPLY', pl, 0.6))
    return bump


VENTS = [(-3.0 + YS, 0.30, 0.20, 0.14), (3.05 + YS, 0.30, 0.20, 0.14), (YC + XO, 0.30, 0.20, 0.14)]
M_BRICK = M('Brick', build=brick_build(hx('#7A5143'), hx('#674338'), hx('#958B7E'), hx('#8E8A82'), -0.05, 0.35,
                                       plaster_amt=1.0, moss=dict(MOSS, dist=0.03, amt=0.9 if not LIVED else 0.4),
                                       vents=VENTS, seed=1.0),
            bump=brick_bump(1.0), bump_strength=0.5, bump_distance=0.006)
M_CHIMNEY = M('Chimney', build=brick_build(hx('#83584A'), hx('#6E4A3E'), hx('#9C9284'), hx('#9A958C'), 4.6, 4.9,
                                           plaster_amt=0.6, soot=6.02 if LIVED else None, seed=2.0),
              bump=brick_bump(2.0), bump_strength=0.5, bump_distance=0.006)


# профлист: терракотовая краска, ржавые подтёки по скату, листья и грязь в канавках у карниза;
# у заколоченного — облезлые пятна до оцинковки и мох в канавках
def roof_extra(broken, L):
    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        t = SH.obj_attr(nt, 'tone')
        c = mixc(nt, maprange(nt, t, 0.0, 1.0, 0.0, 0.16), c, mixc(nt, 1.0, c, (0.80, 0.80, 0.80, 1), 'MULTIPLY'))
        c = mixc(nt, maprange(nt, t, 0.6, 1.0, 0.0, 0.18), c, hx('#C9906C'))
        valley = maprange(nt, z, 0.012, 0.004, 0.0, 1.0)
        st = noise(nt, p, 1.8, 2.0, (1.0, 2.0, 3.0), stretch=(1.0, 0.12, 1.0))
        rust = maprange(nt, st, 0.62 if broken else 0.665, 0.65 if broken else 0.695, 0.0, 1.0)
        low = maprange(nt, y, 0.0, L * 0.6, 1.0, 0.35)
        c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', rust, low), 0.85), c, mixc(nt, 0.5, RUST, RUST2))
        eave = maprange(nt, y, 0.9, 0.1, 0.0, 1.0)
        leaf = maprange(nt, noise(nt, p, 1.6, 2.0, (4.0, 1.0, 0.0)), 0.55, 0.62, 0.0, 1.0)
        c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', valley, eave), fm(nt, 'MULTIPLY', leaf, 0.6)), c, hx('#7A6544'))
        if broken:
            mo = maprange(nt, noise(nt, p, 0.9, 2.0, (9.0, 3.0, 1.0)), 0.60, 0.63, 0.0, 1.0)
            lowm = maprange(nt, y, L * 0.5, L * 0.1, 0.0, 1.0)
            c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', mo, lowm), 0.8), c, hx('#76803F'))
        return c
    return ex


SHEET_L = (YC - YE_S) / math.cos(ALPHA) - 0.02


def roof_mat(name, L, period_seed=6.0):
    return M(name, build=worn(hx('#A66244') if not LIVED else hx('#AE603A'), hx('#845640'),
                              hx('#B58062') if not LIVED else hx('#B97A56'), DIRT, -1, -1,
                              edge_thr=0.77 if not LIVED else 0.74, nscale=2.5, seed=period_seed,
                              fade_amt=0.6 if not LIVED else 0.45, dirt_amt=0.0, space=None,
                              peel=dict(thr=0.655, scale=1.2, col=hx('#8F8B84'), rim=0.25) if not LIVED else
                              dict(thr=0.70, scale=1.2, col=hx('#8F8B84'), rim=0.25),
                              extra=roof_extra(not LIVED, L)), gloss=0.2)


M_ROOF = roof_mat('Roof', SHEET_L)
M_RIDGE = M('Ridge', build=worn(hx('#A05C3A') if not LIVED else hx('#A65C37'), hx('#845640'), hx('#B27A5B'), DIRT, -1, -1,
                               edge_thr=0.7, nscale=1.5, seed=8.0, fade_amt=0.5, dirt_amt=0.0, space=None,
                               peel=dict(thr=0.68, scale=0.8, soft=0.02, col=hx('#8F8B84'), rim=0.2)), gloss=0.2)
M_ROOF_S = roof_mat('RoofSmall', 0.9, 7.0)

# наличники, причелины, лобовые и ветровые доски: тёмная краска, облезает до серого дерева крупными пятнами
def rhombs(period, r, col, amt=0.9):
    """extra для worn(): ряд ромбиков-«прорезей» резьбы по локальной X детали на высоте 'carve_z' (свойство объекта);
    цвет — стены за резьбой."""
    def ex(nt, p, n, c):
        po = texco(nt, None).outputs['Object']
        x, y, z = sepxyz(nt, po)
        fx = fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', x, period)), 0.5)
        zc = SH.obj_attr(nt, 'carve_z')
        d = fm(nt, 'ADD', fm(nt, 'ABSOLUTE', fm(nt, 'MULTIPLY', fx, period)), fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, zc)))
        m = maprange(nt, d, r, r - 0.006, 0.0, 1.0)
        front = fm(nt, 'LESS_THAN', sepxyz(nt, texco(nt, None).outputs['Normal'])[1], -0.5)
        return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', m, front), amt), c, col)
    return ex


def trim_mat(name, extra=None, seed=5.0):
    return M(name, build=worn(hx('#4B3E36'), hx('#7C7266'), hx('#5F5249'), DIRT, -1, -1, edge_thr=0.6, nscale=2.0,
                              seed=seed, fade_amt=0.45, dirt_amt=0.0, fine_amt=0.3,
                              peel=dict(thr=0.62 if not LIVED else 0.67, scale=1.6, soft=0.02, col=hx('#7E7468'),
                                        rim=0.15),
                              extra=extra))


M_TRIM = trim_mat('Trim')
M_CARVE = trim_mat('Carved', extra=rhombs(0.11, 0.032, hx('#B4AB9A')), seed=5.5)
M_SASH = M('Sash', build=worn(hx('#D3CDBE'), hx('#8F877A'), hx('#DED9CC'), DIRT, -1, -1, edge_thr=0.5, nscale=6.0,
                              seed=6.0, fade_amt=0.3, dirt_amt=0.0,
                              peel=dict(thr=0.58 if not LIVED else 0.66, scale=6.0, col=hx('#8F877A'), rim=0.2)))
M_GLASS = M('GlassDark', build=worn(hx('#2E393F'), hx('#4A5860'), hx('#4F5F68'), GRIME, -1, -1, nscale=3.0,
                                    fade_amt=0.5, dirt_amt=0.0, fine_amt=0.2), gloss=0.6)
M_DECK = M('Deck', build=SH.wood(hx('#9E917F'), hx('#7D7264'), hx('#B4AA9A'), DIRT, -0.05, 0.45, grain=0.13,
                                 seed=7.0, tone=0.45, edge_col=hx('#BAB1A2'), knots=0.5, fade_amt=0.5,
                                 cracks=dict(scale=6.0, width=0.03, region=0.5 if not LIVED else 0.6, col=hx('#5F584D')),
                                 moss=dict(MOSS, dist=0.03) if not LIVED else None))
M_DOOR = M('Door', build=SH.wood(hx('#5E4B3F'), hx('#4A3B31'), hx('#76665A'), DIRT, Z0 - 0.1, Z0 + 0.35, grain=0.10,
                                 seed=8.0, tone=0.2, edge_col=hx('#8C7C6E'), edge_thr=0.5, knots=0.3, fade_amt=0.35,
                                 cracks=dict(scale=5.0, width=0.025, region=0.55, col=hx('#352A23'), amt=0.6),
                                 extra=seams(1, 0.88 / 6, 0.012, hx('#2C231D'), offset=0.44)),
           bump=seams_bump(1, 0.88 / 6, 0.012, offset=0.44), bump_strength=0.6, bump_distance=0.01)
M_GABLE = M('Gable', build=SH.wood(hx('#978C7D'), hx('#786E61'), hx('#ACA395'), DIRT, -1, -1, grain=0.12, seed=9.0,
                                   tone=0.3, knots=0.4, fade_amt=0.4,
                                   cracks=dict(scale=6.0, width=0.03, region=0.55, col=hx('#5A5348')),
                                   extra=seams(2, 0.16, 0.014, hx('#3E3830'))),
            bump=seams_bump(2, 0.16, 0.014), bump_strength=0.6, bump_distance=0.01)
M_BOARD = M('OldBoard', build=SH.wood(hx('#BCB6A9'), hx('#9A9386'), hx('#CCC7BC'), DIRT, -1, -1, grain=0.14,
                                      seed=10.0, tone=0.5, tone_col=hx('#A69F92'), edge_col=hx('#D6D1C7'), knots=0.6,
                                      fade_amt=0.4, cracks=dict(scale=6.0, width=0.03, region=0.5, col=hx('#6A6358'))))
M_FRESH = M('FreshBoard', build=SH.wood(hx('#DDBA84'), hx('#C49A62'), hx('#E6CA98'), DIRT, -1, -1, grain=0.12,
                                        seed=4.0, tone=0.25, knots=0.7, fade_amt=0.3))
M_FRESH_END = M('FreshEnd', build=SH.end_grain(hx('#EBCB90'), hx('#D2AA6C'), hx('#9C7448'), DIRT, -1, -1))
M_BOARD_END = M('BoardEnd', build=SH.end_grain(hx('#C2BBAE'), hx('#A39B8E'), hx('#7A7266'), DIRT, -1, -1))
M_IRON = M('Iron', build=worn(hx('#3E4145'), hx('#8A4B2A'), hx('#4A4D51'), GRIME, -1, -1, edge_thr=0.5, nscale=10.0,
                              seed=10.0, fade_amt=0.3, dirt_amt=0.0,
                              peel=dict(thr=0.5 if not LIVED else 0.6, scale=10.0, col=RUST)), gloss=0.4)
M_GALV = M('Galv', build=worn(hx('#8E928E'), hx('#6C706C'), hx('#9A9E99'), DIRT, -1, -1, edge_thr=0.6, nscale=5.0,
                              seed=7.0, fade_amt=0.4, dirt_amt=0.0, space=None,
                              extra=lambda nt, p, n, c: mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, noise(nt, p, 5.0, 2.0, (2, 2, 2), stretch=(1.0, 0.15, 1.0)), 0.63, 0.66, 0.0, 1.0), 0.7), c, RUST)),
              gloss=0.3)
M_GRAPH = M('Graphite', build=worn(hx('#3A3E44'), hx('#5D636A'), hx('#4A4F56'), GRIME, -1, -1, edge_thr=0.55,
                                   nscale=6.0, seed=12.0, fade_amt=0.3, dirt_amt=0.0,
                                   peel=dict(thr=0.70, scale=3.0, col=hx('#6E4A36'), rim=0.1)), gloss=0.35)
M_PLASTIC = M('Plastic', build=worn(hx('#ECEDE7'), hx('#B9B7AE'), hx('#E8DFC4'), GRIME, -1, -1, edge_thr=0.6,
                                    nscale=4.0, seed=13.0, fade_amt=0.55, dirt_amt=0.0,
                                    cracks=dict(scale=5.0, width=0.01, region=0.65, col=hx('#8E8C84'))),
              gloss=0.5, rim=1.0)


def solar_build(nt, g):
    po = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, po)
    gx = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, 0.5), 0.1833))
    gy = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', y, 0.4), 0.1625))
    lx = maprange(nt, fm(nt, 'MINIMUM', gx, fm(nt, 'SUBTRACT', 1.0, gx)), 0.035, 0.02, 0.0, 1.0)
    ly = maprange(nt, fm(nt, 'MINIMUM', gy, fm(nt, 'SUBTRACT', 1.0, gy)), 0.04, 0.025, 0.0, 1.0)
    c = mixc(nt, maprange(nt, noise(nt, po, 3.0, 1.0), 0.3, 0.7, 0.0, 1.0), hx('#1A2232'), hx('#22304A'))
    c = mixc(nt, fm(nt, 'MAXIMUM', lx, ly), c, hx('#56657A'))
    dust = maprange(nt, fm(nt, 'ADD', noise(nt, po, 1.5, 2.0, (3, 1, 0)), fm(nt, 'MULTIPLY', y, -0.6)), 0.5, 0.75, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', dust, 0.35 if not LIVED else 0.2), c, hx('#7E7B72'))


M_SOLAR = M('Solar', build=solar_build, gloss=0.9)
def lines(nt, v, period, width):
    """1 на тонких полосах через period по координате v (щели между досками, швы венцов, кромки ступеней)."""
    return fm(nt, 'LESS_THAN', fm(nt, 'FRACT', fm(nt, 'DIVIDE', v, period)), width)


def interior(nt, g):
    """Сени за дверью — видны, когда дверь открыта: не чёрная дыра, а полутёмная комната — пол из досок, стены
    из бруса со швами, потолок темнее."""
    x, y, z = sepxyz(nt, texco(nt, None).outputs['Object'])
    nz = sepxyz(nt, world_normal(nt))[2]
    wall = mixc(nt, lines(nt, z, 0.25, 0.08), hx('#6A5C4E'), hx('#3E352D'))
    floor = mixc(nt, lines(nt, x, 0.16, 0.07), hx('#7A6A58'), hx('#40372F'))
    c = mixc(nt, fm(nt, 'GREATER_THAN', nz, 0.5), wall, floor)
    return mixc(nt, fm(nt, 'LESS_THAN', nz, -0.5), c, hx('#4A4038'))


M_DARK = M('Interior', build=interior)


def ceiling(nt, g):
    """Потолок сруба — виден, только когда игра делает крышу прозрачной: тёмное тёплое дерево, доски вдоль X."""
    x, y, z = sepxyz(nt, texco(nt, None).outputs['Object'])
    c = mixc(nt, lines(nt, y, 0.20, 0.06), hx('#5A4B3E'), hx('#3A3129'))
    return mixc(nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 0.8, 2.0, (3, 1, 2)), 0.4, 0.7, 0.0, 0.35),
                c, hx('#4A3E34'))


M_CEIL = M('Ceiling', build=ceiling)
# лаз погреба под крышкой: ступени вниз — светлые кромки и тёмные подступенки (не чёрная дыра)
def pit(nt, g):
    y = sepxyz(nt, texco(nt, None).outputs['Object'])[1]
    c = mixc(nt, lines(nt, y, 0.16, 0.45), hx('#7A6A5A'), hx('#3E352E'))
    return mixc(nt, maprange(nt, y, -CELLAR_D * 0.85, 0.0, 0.0, 0.8), c, hx('#1F1B17'))   # к стене (вглубь, книзу) темнее


M_PIT = M('CellarPit', build=pit)
M_WIRE = M('Wire', build=worn(hx('#2E3034'), hx('#45484C'), hx('#3A3D41'), GRIME, -1, -1, dirt_amt=0.0, nscale=12.0))
M_GUY = M('GuyWire', build=worn(hx('#7A7E80'), hx('#5E6264'), hx('#8A8E90'), GRIME, -1, -1, dirt_amt=0.0, nscale=12.0))
M_BIRCH = M('Birch', build=lambda nt, g: mixc(nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 9.0, 2.0, stretch=(1.0, 1.0, 0.25)), 0.58, 0.6, 0.0, 1.0), hx('#E6E3DA'), hx('#2E2B28')))
M_LEAF = M('Leaf', build=lambda nt, g: mixc(nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 6.0, 2.0), 0.4, 0.6, 0.0, 1.0), hx('#79A445'), hx('#9CC25C')))
M_TWIG = M('Twig', build=SH.wood(hx('#8C7254'), hx('#6A553E'), hx('#A08766'), DIRT, -1, -1, grain=0.35, gscale=6.0,
                                 seed=14.0, tone=0.2))


def rug_build(nt, g):
    po = texco(nt, None).outputs['Object']
    x = sepxyz(nt, po)[0]
    k = fm(nt, 'MODULO', fm(nt, 'FLOOR', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, 1.0), 0.075)), 4.0)
    c = hx('#D6CBB0')
    for i, col in enumerate(('#6A84A3', '#D6CBB0', '#BE9A55', '#8E9C78')):
        c = mixc(nt, fm(nt, 'COMPARE', k, float(i), c=0.1), c, hx(col))
    return mixc(nt, maprange(nt, noise(nt, po, 14.0, 2.0), 0.35, 0.65, 0.0, 0.25), c, hx('#8C8476'))


M_RUG = M('Rug', build=rug_build)


# дорожный знак 6.4 «Парковка»: синий квадрат, белая кайма, белая «P»; изнанка — оцинковка
def _ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else list(reversed(pts))


def sd_poly(nt, u, v, pts):
    """Знаковое расстояние до выпуклого многоугольника (плюс — внутри)."""
    pts = _ccw(pts)
    ds = None
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        nx, ny = -dy / L, dx / L
        d = fm(nt, 'ADD', fm(nt, 'ADD', fm(nt, 'MULTIPLY', u, nx), fm(nt, 'MULTIPLY', v, ny)), -(a[0] * nx + a[1] * ny))
        ds = d if ds is None else fm(nt, 'MINIMUM', ds, d)
    return ds


def _arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(rad(a0 + (a1 - a0) * i / n)), cy + r * math.sin(rad(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


SIGN = 0.70


def sign_build(nt, g):
    po = texco(nt, None).outputs['Object']
    u, v, w = sepxyz(nt, po)
    s = SIGN / 0.7
    stem = sd_poly(nt, u, v, [(-0.15 * s, -0.21 * s), (-0.06 * s, -0.21 * s), (-0.06 * s, 0.21 * s), (-0.15 * s, 0.21 * s)])
    outer = sd_poly(nt, u, v, [(-0.07 * s, -0.01 * s)] + _arc(0.03 * s, 0.10 * s, 0.11 * s, -90, 90, 10) + [(-0.07 * s, 0.21 * s)])
    inner = sd_poly(nt, u, v, [(-0.07 * s, 0.05 * s)] + _arc(0.03 * s, 0.10 * s, 0.05 * s, -90, 90, 8) + [(-0.07 * s, 0.15 * s)])
    glyph = fm(nt, 'MAXIMUM', stem, fm(nt, 'MINIMUM', outer, fm(nt, 'MULTIPLY', inner, -1.0)))
    gm = maprange(nt, glyph, -0.002, 0.002, 0.0, 1.0)
    h = SIGN / 2
    edge = fm(nt, 'MAXIMUM', fm(nt, 'ABSOLUTE', u), fm(nt, 'ABSOLUTE', v))
    border = fm(nt, 'MULTIPLY', maprange(nt, edge, h - 0.055, h - 0.05, 0.0, 1.0), maprange(nt, edge, h - 0.022, h - 0.018, 1.0, 0.0))
    c = mixc(nt, fm(nt, 'MAXIMUM', gm, border), hx('#2E5A98'), hx('#DCDAD0'))     # приглушён на ~15 %
    # выгорело и поцарапано пятнами, ржавчина по краю и у гвоздей
    fade = maprange(nt, noise(nt, po, 4.0, 2.0, (2, 5, 1)), 0.45, 0.75, 0.0, 0.35)
    c = mixc(nt, fade, c, hx('#9FB3C9'))
    rim = maprange(nt, edge, h - 0.03, h, 0.0, 1.0)
    rn = maprange(nt, noise(nt, po, 9.0, 2.0, (7, 1, 3)), 0.45, 0.6, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', rim, fm(nt, 'MULTIPLY', rn, 0.85)), c, RUST)
    # ржавые подтёки от гвоздей в углах (вниз по скату — к −v)
    k = h - 0.035
    for sx_, sy_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        du = fm(nt, 'SUBTRACT', u, sx_ * k)
        dv = fm(nt, 'SUBTRACT', v, sy_ * k)
        dvs = fm(nt, 'MAXIMUM', fm(nt, 'MULTIPLY', dv, 0.45), fm(nt, 'MULTIPLY', dv, -1.0))     # вытянуто вниз
        d = fm(nt, 'ADD', fm(nt, 'MULTIPLY', du, du), fm(nt, 'MULTIPLY', dvs, dvs))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, d, 0.0011, 0.0006, 0.0, 1.0), 0.8), c, RUST)
    front = maprange(nt, sepxyz(nt, texco(nt, None).outputs['Normal'])[2], 0.4, 0.6, 0.0, 1.0)
    return mixc(nt, front, hx('#8E928E'), c)


M_SIGN = M('RoadSign', build=sign_build, gloss=0.3)

# свечение: лампа мачты (янтарь Опекуна, игра заставляет её «дышать») и окна (тёплый свет, включает игра)
M_MAST_LIGHT = toon.light_mat('HouseMastLight', base='#F4BE6A', color=hx('#FFB547'), strength=1.0)   # как в игре: ≤ 1
M_MAST_LIGHT['export_as'] = 'HouseMastLight'


# ---------- картинки окон: днём — стекло с занавесками и цветком, ночью — тёплый свет; у заколоченного — грязь ----------
WT_W, WT_H = 256, 320


def _c(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], dtype=np.float32)


def window_textures(lived):
    u = (np.arange(WT_W, dtype=np.float32) + 0.5) / WT_W
    v = 1.0 - (np.arange(WT_H, dtype=np.float32) + 0.5) / WT_H            # строка 0 — верх картинки
    U, V = np.meshgrid(u, v)
    base = np.zeros((WT_H, WT_W, 3), np.float32)
    emit = np.zeros((WT_H, WT_W, 3), np.float32)
    refl = np.clip(1.0 - np.abs((U * 0.7 + V) - 1.22) / 0.16, 0, 1) ** 1.4
    refl2 = np.clip(1.0 - np.abs((U * 0.7 + V) - 0.86) / 0.05, 0, 1) ** 1.4
    if lived:
        base[:] = _c('#2F2A2B')
        vt = 0.46
        ce = np.where(V > vt, 0.11 + (0.31 - 0.11) * np.clip((V - vt) / (1 - vt), 0, 1) ** 0.75,
                      0.11 + (0.22 - 0.11) * np.clip((vt - V) / vt, 0, 1) ** 1.4)
        cur = (U < ce) | (U > 1 - ce)
        folds = 0.86 + 0.14 * np.cos(np.minimum(U, 1 - U) / np.maximum(ce, 1e-3) * math.pi * 3.0)
        cc = _c('#DCCFB0')
        base[cur] = (cc[None, None, :] * folds[..., None])[cur]
        tie = cur & (np.abs(V - vt) < 0.018)
        base[tie] = _c('#B79A62')
        val = V > (0.885 - 0.03 * np.abs(np.sin(U * math.pi * 4)))
        base[val] = _c('#CFC09C') * 0.95
        pot = (np.abs(U - 0.5) < (0.075 - (0.11 - V) * 0.12)) & (V < 0.11) & (V > 0.012)
        pl = (((U - 0.5) / 0.12) ** 2 + ((V - 0.19) / 0.085) ** 2 < 1) | \
             (((U - 0.43) / 0.05) ** 2 + ((V - 0.26) / 0.07) ** 2 < 1) | (((U - 0.57) / 0.05) ** 2 + ((V - 0.27) / 0.07) ** 2 < 1)
        base[pl] = _c('#5E8C3C')
        base[pot] = _c('#8C5E3E')
        k = (0.28 * refl + 0.18 * refl2)[..., None]
        base = base * (1 - k) + _c('#9FB4C8') * k
        r = np.sqrt(((U - 0.5) / 0.55) ** 2 + ((V - 0.32) / 0.85) ** 2)
        glow = np.clip(1.08 - 0.55 * r, 0.42, 1.0)
        emit[:] = _c('#FFC36B') * glow[..., None]
        emit[cur] = (_c('#F2A552') * 0.66 * folds[..., None])[cur]
        emit[tie] = _c('#B87A3A') * 0.4
        emit[val] = _c('#EC9A4C') * 0.55
        emit[pl | pot] = _c('#3A2410') * 0.25
    else:
        base[:] = _c('#2D3331')
        dust = np.clip((0.35 - V) / 0.35, 0, 1) * 0.55 + np.clip(1.0 - np.minimum(np.minimum(U, 1 - U), np.minimum(V, 1 - V)) / 0.12, 0, 1) * 0.35
        base = base * (1 - dust[..., None]) + _c('#77736A') * dust[..., None]
        k = (0.22 * refl + 0.12 * refl2)[..., None]
        base = base * (1 - k) + _c('#93A3AE') * k
        # битое стекло: верхний левый проём — дыра с острыми краями, лучи трещин
        ang = np.arctan2(V - 0.78, U - 0.27)
        rr = np.sqrt((U - 0.27) ** 2 + ((V - 0.78) * 0.8) ** 2)
        jag = 0.085 + 0.03 * np.sin(ang * 7.0) + 0.015 * np.sin(ang * 13.0 + 1.0)
        hole = rr < jag
        base[hole] = _c('#141312')
        for a0 in (0.3, 1.4, 2.5, 3.6, 4.6, 5.6):
            d = np.abs(((ang - a0 + math.pi) % (2 * math.pi)) - math.pi)
            crack = (d < 0.012 + 0.0015 / np.maximum(rr, 0.02)) & (rr < 0.30) & ~hole
            base[crack] = _c('#C8CCC6')
    return np.clip(base, 0, 1), np.clip(emit, 0, 1)


def np_image(name, rgb):
    h, w = rgb.shape[:2]
    a = np.ones((h, w, 4), np.float32)
    a[..., :3] = rgb
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = 'sRGB'
    img.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel())
    img.update()
    img.pack()
    return img


wb, we = window_textures(LIVED)
IMG_WIN_BASE = np_image('house_window_base', wb)
IMG_WIN_EMIT = np_image('house_window_emit', we)


def window_mat():
    def build(nt, g):
        tc = nt.nodes.new('ShaderNodeTexCoord')
        tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = IMG_WIN_BASE
        te = nt.nodes.new('ShaderNodeTexImage'); te.image = IMG_WIN_EMIT
        nt.links.new(tc.outputs['UV'], tb.inputs['Vector'])
        nt.links.new(tc.outputs['UV'], te.inputs['Vector'])
        s = nt.nodes.new('ShaderNodeValue'); s.name = 'WINSTR'
        s.outputs[0].default_value = 0.0
        nt.links.new(te.outputs['Color'], g.inputs['Emit'])
        nt.links.new(s.outputs[0], g.inputs['EmitStrength'])
        return tb.outputs['Color']
    m = M('HouseWindow', build=build, gloss=0.6)
    m['export_as'] = 'HouseWindow'
    return m


M_WINDOW = window_mat()


def set_windows(night):
    M_WINDOW.node_tree.nodes['WINSTR'].outputs[0].default_value = (1.0 if night else 0.0) if LIVED else 0.0


# ---------- шарниры (узлы .glb) и детали ----------
def pivot(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    return geo.empty('pv.' + name, parent or ROOT, loc, rot, props={'export_node': name, 'model': 'house'})


def part(name, bm, mats, pv, node, uvw=1.0, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, wnormal=True, **props):
    pr = {'node': node, 'uvw': uvw, 'model': 'house', 'tone': rnd.random()}
    pr.update(props)
    return geo.mk_obj(name, bm, mats, pv, loc, rot, smooth=smooth, wnormal=wnormal, props=pr)


def bm_box(size, c=(0, 0, 0)):
    bm = geo.bm_roundbox(size, 0.0)
    return geo.move(bm, c)


def prof_oct(t, h, c):
    """Сечение бруса/доски (y — ширина, z — толщина) с фасками c на всех четырёх рёбрах, против часовой с +X."""
    c = min(c, t * 0.45, h * 0.45)
    return [(-t, -h + c), (-t + c, -h), (t - c, -h), (t, -h + c), (t, h - c), (t - c, h), (-t + c, h), (-t, h - c)]


def bm_prism_x(prof, xs, cull=None, cull_a=False, cull_b=False):
    """Призма вдоль локальной X через станции xs; prof — сечение [(y, z)] против часовой, если смотреть с +X.
    cull(вид грани, x0, x1) → True: грань невидима (слой 'cull'); вид — outer (−Y), inner (+Y), top, bottom, ch_out,
    ch_in (фаски). Фаски помечены 'edge' — там затёрто. Торцы — материал 1."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    n = len(prof)
    kinds = []
    for i in range(n):
        (y0, z0), (y1, z1) = prof[i], prof[(i + 1) % n]
        L = math.hypot(y1 - y0, z1 - z0)
        ny, nz = (z1 - z0) / L, -(y1 - y0) / L
        k = 'outer' if ny < -0.9 else 'inner' if ny > 0.9 else 'top' if nz > 0.9 else 'bottom' if nz < -0.9 else \
            ('ch_out' if ny < 0 else 'ch_in')
        kinds.append(k)
    rings = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in xs]
    for s in range(len(xs) - 1):
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((rings[s][i], rings[s][j], rings[s + 1][j], rings[s + 1][i]))
            if kinds[i].startswith('ch'):
                f[elay] = 1.0
            if cull and cull(kinds[i], xs[s], xs[s + 1]):
                f[clay] = 1
    fa = bm.faces.new(list(reversed(rings[0])))
    fb = bm.faces.new(rings[-1])
    for f, cu in ((fa, cull_a), (fb, cull_b)):
        f.material_index = 1
        if cu:
            f[clay] = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def beam(name, p0, p1, w, t, mats, pv, node, c=0.012, up=(0, 0, 1), roll=0.0, uvw=1.0, ext=(0.0, 0.0), cull=None,
         smooth=True, **props):
    """Брус или доска между точками: волокна вдоль X, w — ширина (локальная Y), t — толщина (локальная Z ≈ up)."""
    Mw, L = SH.beam_frame(p0, p1, up, roll)
    bm = bm_prism_x(prof_oct(w / 2, t / 2, c), [-L / 2 - ext[0], L / 2 + ext[1]], cull=cull)
    if not isinstance(mats, (list, tuple)):
        mats = [mats, mats]
    ob = part(name, bm, mats, pv, node, uvw=uvw, smooth=smooth, **props)
    return SH.set_world(ob, Mw)


def boxpart(name, size, center, mats, pv, node, uvw=1.0, rot=None, **props):
    bm = bm_box(size)
    ob = part(name, bm, mats, pv, node, uvw=uvw, smooth=False, wnormal=False, **props)
    Mw = Matrix.Translation(center)
    if rot is not None:
        Mw = Mw @ rot
    return SH.set_world(ob, Mw)


def prism_part(name, pts, t, F, mats, pv, node, uvw=1.0, y0=0.0, smooth=False, **props):
    """Плашка-многоугольник (x, z) толщиной t, лицом в −Y своего кадра F."""
    bm = SH.bm_prism(pts, t, y0)
    ob = part(name, bm, mats, pv, node, uvw=uvw, smooth=smooth, wnormal=False, **props)
    return SH.set_world(ob, F)


PV = {}
PV['Body'] = pivot('Body')
PV['Details'] = pivot('Details')
PV['roof'] = pivot('roof')
BODY, DET, ROOF = PV['Body'], PV['Details'], PV['roof']
if not LIVED:
    PV['boards'] = pivot('boards', (0.0, YS - 0.1, 1.6))
HINGE_X = DOOR[0] + 0.06
PV['door'] = pivot('door', (HINGE_X, YS + 0.04, Z0 + 0.025))
CELLAR_SLOPE = math.atan2(Z0 - 0.05 - 0.26, CELLAR_D)
PV['cellar'] = pivot('cellar', (CELLAR_X, YS - 0.04, Z0 - 0.05 + 0.03), (CELLAR_SLOPE, 0, 0))
PV['cellar']['rest_x'] = CELLAR_SLOPE      # крышка в покое лежит на наклонном приямке

# ---------- кадры фасадов: (x вдоль стены, −y — наружу, z — вверх), начало на наружной грани ----------
F_S = Matrix.Translation((0, YS, 0))
F_N = Matrix.Translation((0, YN, 0)) @ Matrix.Rotation(math.pi, 4, 'Z')
F_E = Matrix.Translation((XO, YC, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')
F_W = Matrix.Translation((-XO, YC, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')


# ---------- стены: венцы бруса с остатками на углах ----------
def intervals(lo, hi, holes):
    segs = [(lo, hi)]
    for a, b in sorted(holes):
        new = []
        for s0, s1 in segs:
            if b <= s0 + 1e-6 or a >= s1 - 1e-6:
                new.append((s0, s1))
                continue
            if a > s0 + 1e-6:
                new.append((s0, a))
            if b < s1 - 1e-6:
                new.append((b, s1))
        segs = new
    return segs


def build_wall(tag, F, half_out, openings, x_wall, uvw):
    """half_out — половина длины стены по наружным граням; венцы X-стен (юг, север) стоят с низа, Y-стен (торцы) —
    со сдвигом на полвенца: на углах остатки двух стен чередуются «молнией»."""
    xin, xout, xend = half_out - T, half_out, half_out + PR
    if x_wall:
        courses = [(Z0 + (k + 0.5) * H, H / 2) for k in range(N)]
    else:
        courses = [(Z0 + H / 4, H / 4)] + [(Z0 + k * H, H / 2) for k in range(1, N)] + [(ZT - H / 4, H / 4)]

    def cull(kind, a, b):
        xm = abs((a + b) / 2)
        if kind in ('top', 'bottom'):
            return True
        if xin < xm < xout:
            return True                 # в перерубе угла: всё внутри соседней стены
        if xm <= xin:
            return kind not in ('outer', 'ch_out')
        return False                    # остаток за углом: виден со всех сторон
    for k, (zc, hh) in enumerate(courses):
        holes = [(a, b) for (a, b, z0, z1) in openings if zc - hh < z1 - 1e-6 and zc + hh > z0 + 1e-6]
        for (a, b) in intervals(-xend, xend, holes):
            xs = [a] + [c for c in (-xout, -xin, xin, xout) if a + 1e-6 < c < b - 1e-6] + [b]
            bm = bm_prism_x(prof_oct(T / 2, hh, CH), xs, cull=cull, cull_a=a > -xend + 1e-6, cull_b=b < xend - 1e-6)
            ob = part('Log_%s%02d' % (tag, k), bm, [M_LOG, M_LOG_END], BODY, 'Body', uvw=uvw)
            SH.set_world(ob, F @ Matrix.Translation((0, T / 2, zc)))


OPEN_S = [(DOOR[0], DOOR[1], DOOR[2], DOOR[3])] + [(x - WIN_W / 2, x + WIN_W / 2, WIN_Z[0], WIN_Z[1]) for _, x in WINS]
REAR_W = 0.85
OPEN_N = [(x - REAR_W / 2, x + REAR_W / 2, WIN_Z[0], WIN_Z[1]) for x in (-2.0, 2.0)]
OPEN_E = [(-REAR_W / 2, REAR_W / 2, Z0 + 2.5 * H, Z0 + 7.5 * H)]
build_wall('S', F_S, XO, OPEN_S, True, 1.35)
build_wall('N', F_N, XO, OPEN_N, True, 0.32)
build_wall('E', F_E, D2, OPEN_E, False, 0.55)
build_wall('W', F_W, D2, [], False, 0.55)

# ---------- цоколь (полосы под стенами) ----------
BW_ = T + 0.08
for nm, size, c, uvw in (('S', (2 * XO + 0.08, BW_, Z0 + 0.05), (0, YS - 0.04 + BW_ / 2, (Z0 - 0.05) / 2), 1.0),
                         ('N', (2 * XO + 0.08, BW_, Z0 + 0.05), (0, YN + 0.04 - BW_ / 2, (Z0 - 0.05) / 2), 0.3),
                         ('E', (BW_, YN - YS + 0.08 - 2 * BW_, Z0 + 0.05), (XO + 0.04 - BW_ / 2, YC, (Z0 - 0.05) / 2), 0.5),
                         ('W', (BW_, YN - YS + 0.08 - 2 * BW_, Z0 + 0.05), (-XO - 0.04 + BW_ / 2, YC, (Z0 - 0.05) / 2), 0.5)):
    bm = bm_box(size)
    _, clay = geo.layers(bm)
    bm.normal_update()
    cen = Vector((0, YC, 0)) - Vector(c)
    for f in bm.faces:
        n = f.normal
        if n.z < -0.5 or (abs(n.z) < 0.5 and n.dot(Vector((cen.x, cen.y, 0)).normalized()) > 0.7):
            f[clay] = 1                 # дно и внутренние грани
    boxpart_ob = part('Base' + nm, bm, M_BRICK, BODY, 'Body', uvw=uvw, smooth=False, wnormal=False)
    boxpart_ob.location = c


# ---------- потолок: плоскость по наружному контуру сруба на высоте верха стен ----------
# Крыша — отдельный узел, игра делает её прозрачной, когда герой за домом: тогда сверху виден потолок, а не трава
# внутри сруба и рамы окон. Плюс крышки на остатках бруса за углами (их верхние грани срезаны при выгрузке).
ZC = ZT + 0.004
bm = bmesh.new()
geo.layers(bm)
rects = [(-XO, XO, YS, YN)]
for sx in (-1, 1):
    a, b = sorted((sx * XO, sx * (XO + PR)))
    rects += [(a, b, YS, YS + T), (a, b, YN - T, YN)]                  # остатки венцов фасада и задней стены
    a, b = sorted((sx * (XO - T), sx * XO))
    rects += [(a, b, YS - PR, YS), (a, b, YN, YN + PR)]                # остатки венцов торцов
for x0_, x1_, y0_, y1_ in rects:
    bm.faces.new([bm.verts.new((x, y, ZC)) for x, y in ((x0_, y0_), (x1_, y0_), (x1_, y1_), (x0_, y1_))])
bm.normal_update()
for f in bm.faces:
    if f.normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=[f])
part('Ceiling', bm, M_CEIL, BODY, 'Body', uvw=0.12, smooth=False, wnormal=False)

# ---------- проёмы: коробки, переплёты, стекло, наличники ----------
def win_glass_mesh(w, h, flip=False):
    """Стекло w × h, UV 0–1 на проём; flip — зеркально по горизонтали (трещина правого окна — в другую сторону)."""
    bm = bmesh.new()
    geo.layers(bm)
    vs = [bm.verts.new((x, 0.0, z)) for x, z in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    f = bm.faces.new(vs)
    bm.normal_update()
    if f.normal.y > 0:
        bmesh.ops.reverse_faces(bm, faces=[f])
    uv = bm.loops.layers.uv.new('UVMap')
    for l in f.loops:
        u = l.vert.co.x / w + 0.5
        l[uv].uv = (1.0 - u if flip else u, l.vert.co.z / h + 0.5)
    return bm


def opening_box(tag, F, x0, x1, z0, z1, mats, uvw=0.8, sill=True, head=True, jt=0.05):
    for nm, a, b, za, zb in (('JambL', x0, x0 + jt, z0, z1), ('JambR', x1 - jt, x1, z0, z1)):
        boxpart(tag + nm, (b - a, T, zb - za), F @ Vector(((a + b) / 2, T / 2, (za + zb) / 2)), mats, BODY, 'Body',
                uvw=uvw, rot=F.to_3x3().to_4x4())
    if head:
        boxpart(tag + 'Head', (x1 - x0, T, jt), F @ Vector(((x0 + x1) / 2, T / 2, z1 - jt / 2)), mats, BODY, 'Body',
                uvw=uvw, rot=F.to_3x3().to_4x4())
    if sill:
        boxpart(tag + 'Sill', (x1 - x0, T, jt), F @ Vector(((x0 + x1) / 2, T / 2, z0 + jt / 2)), mats, BODY, 'Body',
                uvw=uvw, rot=F.to_3x3().to_4x4())


def fpt(F, x, y, z):
    return F @ Vector((x, y, z))


def window(tag, F, xc, z0, z1, w, glass_node=None, carved=True, uvw=1.6):
    R = F.to_3x3().to_4x4()
    x0, x1 = xc - w / 2, xc + w / 2
    opening_box(tag, F, x0, x1, z0, z1, M_TRIM, uvw=uvw * 0.5)
    # стекло
    gw, gh = w - 0.10, (z1 - z0) - 0.10
    gc = fpt(F, xc, 0.10, (z0 + z1) / 2)
    if glass_node:
        pv = PV[glass_node] = pivot(glass_node, gc, R.to_euler())
        flip = glass_node == 'window_r' and not LIVED
        part(glass_node + '_glass', win_glass_mesh(gw, gh, flip), M_WINDOW, pv, glass_node, smooth=False, wnormal=False)
    else:
        ob = part(tag + 'Glass', win_glass_mesh(gw, gh), M_GLASS, BODY, 'Body', uvw=uvw * 0.5, smooth=False,
                  wnormal=False)
        SH.set_world(ob, Matrix.Translation(gc) @ R)
    # переплёт: рама, средник во всю высоту, перекладина на 2/3 (форточки сверху)
    bt, bd, yb = 0.05, 0.045, 0.075
    zt_ = z0 + 0.05 + (z1 - z0 - 0.10) * 0.66
    bars = [((gw + 0.02, bd, bt), (xc, yb, z0 + 0.05 + bt / 2)), ((gw + 0.02, bd, bt), (xc, yb, z1 - 0.05 - bt / 2)),
            ((bt, bd, gh), (x0 + 0.05 + bt / 2, yb, (z0 + z1) / 2)), ((bt, bd, gh), (x1 - 0.05 - bt / 2, yb, (z0 + z1) / 2)),
            ((0.045, bd, gh - 0.08), (xc, yb - 0.004, (z0 + z1) / 2)), ((gw - 0.06, bd, 0.045), (xc, yb - 0.004, zt_))]
    for i, (sz, c) in enumerate(bars):
        boxpart(tag + 'Sash', sz, fpt(F, *c), M_SASH, BODY, 'Body', uvw=uvw * 0.6, rot=R)
    # наличник: стойки, верхняя доска, подоконная доска
    nw, nt_ = 0.12, 0.035
    for sx in (-1, 1):
        xm = xc + sx * (w / 2 + nw / 2)
        boxpart(tag + 'Nal', (nw, nt_, (z1 - z0) + 0.10), fpt(F, xm, -nt_ / 2, (z0 + z1) / 2 + 0.02), M_TRIM, BODY,
                'Body', uvw=uvw, rot=R)
    top_w = w + 2 * nw + 0.10
    boxpart(tag + 'NalTop', (top_w, nt_ + 0.01, 0.11), fpt(F, xc, -(nt_ + 0.01) / 2, z1 + 0.07 + 0.055), M_TRIM,
            BODY, 'Body', uvw=uvw, rot=R)
    boxpart(tag + 'NalSill', (top_w, 0.11, 0.05), fpt(F, xc, -0.055, z0 - 0.035), M_TRIM, BODY, 'Body', uvw=uvw, rot=R)
    if carved:
        # кокошник: пологий фронтон со ступеньками по краям
        cw = top_w + 0.04
        pts = [(-cw / 2, 0), (cw / 2, 0), (cw / 2, 0.05), (cw / 2 - 0.07, 0.05), (cw / 2 - 0.09, 0.08), (0.10, 0.20),
               (0.0, 0.25), (-0.10, 0.20), (-cw / 2 + 0.09, 0.08), (-cw / 2 + 0.07, 0.05), (-cw / 2, 0.05)]
        prism_part(tag + 'Crown', pts, 0.04, F @ Matrix.Translation((xc, 0.0, z1 + 0.18)), M_CARVE, BODY, 'Body',
                   uvw=uvw * 1.2, carve_z=0.10)
        # подзор: доска под подоконником с фестонами
        aw = w + 0.22
        pts = [(-aw / 2, 0.0), (aw / 2, 0.0)]
        nsc = 4
        for i in range(nsc, -1, -1):
            xa = -aw / 2 + aw * i / nsc
            pts.append((xa, -0.13 if i in (0, nsc) else -0.10))
            if i > 0:
                for k in (0.25, 0.5, 0.75):
                    xx = xa - aw / nsc * k
                    pts.append((xx, -0.10 - 0.05 * math.sin(math.pi * k)))
        pts = [pts[0], pts[1]] + pts[2:]
        prism_part(tag + 'Apron', list(reversed(pts)), 0.03, F @ Matrix.Translation((xc, 0.0, z0 - 0.06)), M_CARVE,
                   BODY, 'Body', uvw=uvw * 1.2, carve_z=-0.055)


for nm, xc in WINS:
    window('WinS' + nm[-1].upper(), F_S, xc, WIN_Z[0], WIN_Z[1], WIN_W, glass_node=nm)
for i, xc in enumerate((-2.0, 2.0)):
    window('WinN%d' % i, F_N, xc, WIN_Z[0], WIN_Z[1], REAR_W, carved=False, uvw=0.4)
window('WinE', F_E, 0.0, OPEN_E[0][2], OPEN_E[0][3], REAR_W, carved=False, uvw=0.6)

# ---------- дверь: коробка, порог, наличник, полотно на шарнире ----------
R_S = F_S.to_3x3().to_4x4()
opening_box('Door', F_S, DOOR[0], DOOR[1], DOOR[2], DOOR[3], M_TRIM, uvw=1.0, sill=False, jt=0.06)
boxpart('DoorSill', (DOOR[1] - DOOR[0], T + 0.04, 0.03), (0, YS + T / 2 - 0.02, Z0 + 0.015), M_DECK, BODY, 'Body',
        uvw=1.0)
for sx in (-1, 1):
    boxpart('DoorNal', (0.11, 0.035, DOOR[3] - Z0 + 0.06), (sx * (0.5 + 0.055), YS - 0.0175, (Z0 + DOOR[3] + 0.06) / 2),
            M_TRIM, BODY, 'Body', uvw=1.4)
boxpart('DoorNalTop', (1.32, 0.045, 0.11), (0, YS - 0.0225, DOOR[3] + 0.06 + 0.055), M_TRIM, BODY, 'Body', uvw=1.4)
# сени за дверью: тёмная коробка, видна, когда дверь открыта
bm = geo.bm_roundbox((1.30, 1.10, DOOR[3] - Z0 + 0.25), 0.0)
bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
_, clay = geo.layers(bm)
for f in bm.faces:
    f.normal_update()
    if f.normal.y > 0.5:          # грань у проёма (смотрит внутрь — в сторону фасада) не нужна
        f[clay] = 1
ob = part('Vestibule', bm, M_DARK, BODY, 'Body', uvw=0.15, smooth=False, wnormal=False, keep_bottom=1)
ob.location = (0, YS + T + 0.55, Z0 + (DOOR[3] - Z0 + 0.25) / 2 - 0.01)
# полотно: вертикальные доски (волокна вдоль локальной X полотна = вверх), полосы петель, ручка-скоба, щеколда
DW, DH = (DOOR[1] - DOOR[0]) - 0.12, (DOOR[3] - Z0) - 0.06 - 0.03
door_pv = PV['door']
DM = Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))     # X полотна → вверх, Y → вдоль фасада
bm = bm_prism_x(prof_oct(DW / 2, 0.025, 0.008), [-DH / 2, DH / 2])
ob = part('DoorLeaf', bm, [M_DOOR, M_DOOR], door_pv, 'door', uvw=2.0)
ob.matrix_basis = Matrix.Translation((DW / 2, 0.0, DH / 2)) @ DM
for zz in (0.32, DH - 0.32):
    bm = bm_box((0.55, 0.012, 0.055))
    ob = part('DoorHinge', bm, M_IRON, door_pv, 'door', uvw=0.6, smooth=False, wnormal=False)
    ob.location = (0.25, -0.031, zz)
    bm = geo.bm_cyl(0.022, 0.07, 8)
    ob = part('DoorPin', bm, M_IRON, door_pv, 'door', uvw=0.3, smooth=False, wnormal=False)
    ob.location = (-0.005, -0.02, zz)
hz = 1.02
bm = geo.bm_tube([(DW - 0.10, -0.03, hz - 0.13), (DW - 0.10, -0.085, hz - 0.10), (DW - 0.10, -0.085, hz + 0.10),
                  (DW - 0.10, -0.03, hz + 0.13)], 0.014, seg=6)
part('DoorHandle', bm, M_IRON, door_pv, 'door', uvw=0.6, smooth=False, wnormal=False)
bm = bm_box((0.18, 0.02, 0.05))
ob = part('DoorLatch', bm, M_IRON, door_pv, 'door', uvw=0.5, smooth=False, wnormal=False)
ob.location = (DW - 0.08, -0.035, hz + 0.25)

# ---------- крыльцо: кирпичное основание, настил, ступени, перила ----------
bm = bm_box((2 * PORCH_X, PORCH_D, DECK_Z - 0.05 + 0.05))
_, clay = geo.layers(bm)
bm.normal_update()
for f in bm.faces:
    if f.normal.z > 0.5 or f.normal.z < -0.5 or f.normal.y > 0.5:
        f[clay] = 1
ob = part('PorchBase', bm, M_BRICK, BODY, 'Body', uvw=1.0, smooth=False, wnormal=False)
ob.location = (0, YS - PORCH_D / 2, (DECK_Z - 0.05) / 2 - 0.025)
NPL = 5
pw = PORCH_D / NPL
for i in range(NPL):
    y = YS - pw * (i + 0.5)
    beam('DeckPlank', (-PORCH_X, y, DECK_Z - 0.025), (PORCH_X + 0.005 * (i % 2), y, DECK_Z - 0.025), pw - 0.012, 0.05,
         [M_DECK, M_DECK], BODY, 'Body', c=0.01, uvw=1.3)
beam('DeckEdge', (-PORCH_X - 0.02, Y_DECK - 0.015, DECK_Z - 0.10), (PORCH_X + 0.02, Y_DECK - 0.015, DECK_Z - 0.10),
     0.03, 0.15, [M_TRIM, M_TRIM], BODY, 'Body', c=0.005, up=(0, -1, 0), uvw=0.8)
# ступени: тетивы, подступенки, проступи; у заколоченного верхняя проступь проломлена, у обжитого — новая доска
for sx in (-1, 1):
    beam('Stringer', (sx * (STEP_W - 0.04), Y_STEP1 + 0.02, 0.0), (sx * (STEP_W - 0.04), Y_DECK + 0.02, DECK_Z - 0.06),
         0.16, 0.06, [M_TRIM, M_TRIM], BODY, 'Body', c=0.008, up=(sx, 0, 0), uvw=0.6)
for i, (y0_, ztop) in enumerate(((Y_STEP1, DECK_Z / 3), (Y_STEP2, 2 * DECK_Z / 3))):
    yc_ = y0_ + STEP_T / 2
    boxpart('Riser', (2 * STEP_W - 0.10, 0.025, ztop - 0.05), (0, y0_ + 0.03, (ztop - 0.05) / 2), M_DECK, BODY,
            'Body', uvw=0.8)
    if i == 1 and not LIVED:
        # проломленная проступь: левая половина осела, правой нет
        beam('TreadBroken', (-STEP_W, yc_, ztop - 0.04), (-0.05, yc_ - 0.02, ztop - 0.10), STEP_T + 0.02, 0.05,
             [M_DECK, M_DECK], BODY, 'Body', c=0.01, uvw=1.2, roll=rad(4))
        continue
    mats = [M_FRESH, M_FRESH_END] if (i == 1 and LIVED) else [M_DECK, M_DECK]
    beam('Tread', (-STEP_W, yc_ - 0.01, ztop - 0.025), (STEP_W, yc_ - 0.01, ztop - 0.025), STEP_T + 0.03, 0.05, mats,
         BODY, 'Body', c=0.012, uvw=1.2)
# перила: столбики на углах настила, верхний и средний брусья к стене
POST_Y = Y_DECK + 0.05
for sx in (-1, 1):
    x = sx * (PORCH_X - 0.05)
    beam('RailPost', (x, POST_Y, -0.02), (x, POST_Y, 1.50), 0.09, 0.09, [M_TRIM, M_TRIM], BODY, 'Body', c=0.012,
         up=(0, -1, 0), uvw=0.9)
    beam('RailPostCap', (x, POST_Y, 1.50), (x, POST_Y, 1.56), 0.12, 0.12, [M_TRIM, M_TRIM], BODY, 'Body', c=0.02,
         up=(0, -1, 0), uvw=0.5)
    beam('RailMid', (x, POST_Y + 0.05, 1.00), (x, YS - 0.01, 1.00), 0.05, 0.07, [M_DECK, M_DECK], BODY, 'Body',
         c=0.01, up=(sx, 0, 0), uvw=0.8)
    if sx < 0 and not LIVED:
        # верхний брус слева сорвался с гвоздя у стены и лёг концом на настил
        beam('RailTopFallen', (x, POST_Y + 0.05, 1.42), (x + 0.10, YS - 0.15, DECK_Z + 0.04), 0.06, 0.08,
             [M_DECK, M_DECK], BODY, 'Body', c=0.01, up=(sx, 0, 0), uvw=0.8)
        continue
    mats = [M_FRESH, M_FRESH_END] if (sx < 0 and LIVED) else [M_DECK, M_DECK]
    beam('RailTop', (x, POST_Y - 0.03, 1.44), (x, YS - 0.01, 1.44), 0.07, 0.08, mats, BODY, 'Body', c=0.012,
         up=(0, 0, 1), uvw=0.9)

# полка под радио на стене справа от двери (радио — ассет radio 0,5 × 0,3 × 0,3 м, ставится на шаге 10 в radio_src);
# выше перил, дальше от двери, чем её полотно при открытии (дверь открывается влево)
SHELF_X, SHELF_Z = 0.95, 1.58
boxpart('RadioShelf', (0.54, 0.32, 0.035), (SHELF_X, YS - 0.16, SHELF_Z - 0.0175), [M_DECK, M_DECK], BODY, 'Body',
        uvw=0.8)
for x in (SHELF_X - 0.17, SHELF_X + 0.09):
    beam('ShelfBrace', (x, YS - 0.01, SHELF_Z - 0.30), (x, YS - 0.25, SHELF_Z - 0.036), 0.035, 0.035, [M_TRIM, M_TRIM],
         BODY, 'Body', c=0.006, up=(1, 0, 0), uvw=0.4)
    beam('ShelfPost', (x, YS - 0.012, SHELF_Z - 0.32), (x, YS - 0.012, SHELF_Z - 0.036), 0.035, 0.025,
         [M_TRIM, M_TRIM], BODY, 'Body', c=0.005, up=(0, -1, 0), uvw=0.3)

# ---------- козырёк над дверью: кронштейны, два ската профлиста, причелины с «полотенцем» ----------
HY0, HY1 = YS, YS - HOOD_D
for sx in (-1, 1):
    x = sx * 0.66
    beam('HoodArm', (x, YS, HOOD_ZE - 0.02), (x, HY1 + 0.02, HOOD_ZE - 0.02), 0.07, 0.08, [M_TRIM, M_TRIM], BODY,
         'Body', c=0.01, up=(0, 0, 1), uvw=0.6)
    beam('HoodBrace', (x, YS, HOOD_ZE - 0.48), (x, HY1 + 0.10, HOOD_ZE - 0.05), 0.06, 0.07, [M_TRIM, M_TRIM], BODY,
         'Body', c=0.01, up=(sx, 0, 0), uvw=0.6)
beam('HoodRidge', (0, YS, HOOD_ZR - 0.07), (0, HY1 + 0.02, HOOD_ZR - 0.07), 0.06, 0.08, [M_TRIM, M_TRIM], BODY,
     'Body', c=0.01, uvw=0.5)
HB = math.atan2(HOOD_ZR - HOOD_ZE, HOOD_HW)
HL = math.hypot(HOOD_ZR - HOOD_ZE, HOOD_HW) + 0.02
for sx in (-1, 1):
    bm = SH.bm_corrugated(HOOD_D + 0.06, HL, period=0.15, height=0.03, ny=1, lip=0.02)
    X_ = Vector((0, sx, 0))
    Y_ = Vector((-sx * math.cos(HB), 0, math.sin(HB)))
    Z_ = X_.cross(Y_)
    Mh = Matrix((X_, Y_, Z_)).transposed().to_4x4()
    Mh.translation = Vector((sx * (HOOD_HW + 0.02 * math.cos(HB)), (HY0 + HY1) / 2 - 0.03, HOOD_ZE - 0.02 * math.sin(HB)))
    off = 3.1 if sx > 0 else 5.3                    # свой узор износа у каждого листа (см. листы крыши)
    bmesh.ops.translate(bm, vec=(off, 0.0, 0.0), verts=bm.verts)
    Mh = Mh @ Matrix.Translation((-off, 0.0, 0.0))
    ob = part('HoodSheet', bm, M_ROOF_S, BODY, 'Body', uvw=1.0, smooth=False, wnormal=False)
    SH.set_world(ob, Mh)
# причелины: доски по передним краям скатов с фестонами по нижнему краю
FY = HY1 - 0.035
for sx in (-1, 1):
    L = math.hypot(HOOD_HW + 0.06, HOOD_ZR - HOOD_ZE + 0.04)
    pts = [(0.0, 0.0), (L, 0.0)]
    ns = 4
    for i in range(ns, -1, -1):
        xa = L * i / ns
        pts.append((xa, -0.12))
        if i > 0:
            for k in (0.33, 0.66):
                pts.append((xa - L / ns * k, -0.12 + 0.05 * math.sin(math.pi * k)))
    ang = math.atan2(HOOD_ZR - HOOD_ZE + 0.04, HOOD_HW + 0.06)
    P_ = pts if sx > 0 else [(-x, z) for x, z in pts]
    Fb = Matrix.Translation((0, FY + 0.015, HOOD_ZR + 0.035)) @ Matrix.Rotation(sx * ang, 4, 'Y')
    prism_part('HoodBarge', P_, 0.03, Fb, M_CARVE, BODY, 'Body', uvw=1.2, carve_z=-0.06)
pts = [(-0.05, 0.0), (0.05, 0.0), (0.05, -0.20), (0.0, -0.30), (-0.05, -0.20)]
prism_part('HoodTowel', pts, 0.035, Matrix.Translation((0, FY + 0.01, HOOD_ZR - 0.03)), M_CARVE, BODY, 'Body', uvw=1.0,
           carve_z=-0.12)

# ---------- фронтоны (торцы под крышей): горизонтальная обшивка, слуховое окошко ----------
for F, side in ((F_E, 'E'), (F_W, 'W')):
    pts = [(-D2 - 0.02, ZT - 0.02), (D2 + 0.02, ZT - 0.02), (D2 + 0.02, ZW - 0.06), (0.0, ZR - 0.07), (-D2 - 0.02, ZW - 0.06)]
    pts_local = [(x, z) for x, z in pts]
    prism_part('Gable' + side, pts_local, 0.04, F @ Matrix.Translation((0, -0.0, 0)), [M_GABLE, M_GABLE], BODY,
               'Body', uvw=0.4, y0=0.0)
    zc_ = ZT + 0.62
    for sz, c in (((0.56, 0.05, 0.06), (0, -0.065, zc_ - 0.25)), ((0.56, 0.05, 0.06), (0, -0.065, zc_ + 0.25)),
                  ((0.06, 0.05, 0.44), (-0.25, -0.065, zc_)), ((0.06, 0.05, 0.44), (0.25, -0.065, zc_))):
        boxpart('GableWin' + side, sz, fpt(F, *c), M_TRIM, BODY, 'Body', uvw=0.4, rot=F.to_3x3().to_4x4())
    ob = part('GableGlass' + side, win_glass_mesh(0.44, 0.44), M_GLASS, BODY, 'Body', uvw=0.3, smooth=False,
              wnormal=False)
    SH.set_world(ob, Matrix.Translation(fpt(F, 0, -0.045, zc_)) @ F.to_3x3().to_4x4())

# ---------- карнизы: подшивка снизу, лобовые доски, ветровые доски ----------
for nm, ye, sgn in (('S', YE_S, -1), ('N', YE_N, 1)):
    ys0 = YS if sgn < 0 else YN
    bm = bm_box((2 * XR, OVH, 0.02))
    ob = part('Soffit' + nm, bm, M_TRIM, BODY, 'Body', uvw=0.15, smooth=False, wnormal=False, keep_bottom=1)
    ob.location = (0, (ye + ys0) / 2, ZE - 0.17)
    beam('Fascia' + nm, (-XR - 0.03, ye + sgn * 0.015, ZE - 0.09), (XR + 0.03, ye + sgn * 0.015, ZE - 0.09), 0.16, 0.03,
         [M_TRIM, M_TRIM], ROOF, 'roof', c=0.006, up=(0, sgn, 0), uvw=0.9 if sgn < 0 else 0.4)
for sx in (-1, 1):
    x = sx * (XR + 0.015)
    for ye, sgn in ((YE_S, -1), (YE_N, 1)):
        beam('Barge', (x, ye + sgn * 0.03, ZE - 0.08), (x, YC, ZR - 0.08 + 0.05), 0.17, 0.03, [M_TRIM, M_TRIM], ROOF,
             'roof', c=0.006, up=(sx, 0, 0), uvw=0.5)

# ---------- кровля: листы профлиста, заплата из знака, конёк ----------
CA, SA = math.cos(ALPHA), math.sin(ALPHA)
RS = Matrix(((1, 0, 0, 0), (0, CA, -SA, YE_S), (0, SA, CA, ZE), (0, 0, 0, 1)))
RN = Matrix(((-1, 0, 0, 0), (0, -CA, SA, YE_N), (0, SA, CA, ZE), (0, 0, 0, 1)))
SHW = 2 * XR / 8
for side, RM in (('S', RS), ('N', RN)):
    for i in range(8):
        x = -XR + SHW * (i + 0.5)
        bm = SH.bm_corrugated(SHW + 0.03, SHEET_L, period=SHW / 5, height=0.035, ny=4 if (side == 'S' and i == 6 and not LIVED) else 1,
                              lip=0.022)
        if side == 'S' and i == 6 and not LIVED:
            # у заколоченного дома нижний правый угол листа задрало ветром
            for v in bm.verts:
                if v.co.y < 0.9 and v.co.x > -0.1:
                    v.co.z += 0.16 * ((0.9 - v.co.y) / 0.9) ** 2 * ((v.co.x + 0.1) / (SHW / 2 + 0.1))
        # износ листа считается в его локальных координатах (y — вдоль ската, z — волна); чтобы пятна на соседних
        # листах не повторялись, геометрия каждого листа сдвинута по своей X, а объект — обратно
        off = 1.37 * (i + 1) + (0.0 if side == 'S' else 17.0)
        bmesh.ops.translate(bm, vec=(off, 0.0, 0.0), verts=bm.verts)
        ob = part('Sheet' + side, bm, M_ROOF, ROOF, 'roof', uvw=1.1 if side == 'S' else 0.35, smooth=False,
                  wnormal=False)
        SH.set_world(ob, RM @ Matrix.Translation((x - off, 0.0, 0.004 * (i % 2))))
# заплата из знака «Парковка» на южном скате
SIGN_POS = (-2.75, 1.75)
bm = bm_box((SIGN, SIGN, 0.012))
ob = part('RoadSign', bm, M_SIGN, ROOF, 'roof', uvw=2.6, smooth=False, wnormal=False)
SIGN_M = RS @ Matrix.Translation((SIGN_POS[0], SIGN_POS[1], 0.035 + 0.012)) @ Matrix.Rotation(rad(7), 4, 'Z')
SH.set_world(ob, SIGN_M)
for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    bm = geo.bm_cyl(0.018, 0.012, 6)
    ob = part('SignNail', bm, M_IRON, DET, 'Details', uvw=0.2, smooth=False, wnormal=False)
    SH.set_world(ob, SIGN_M @ Matrix.Translation((sx * (SIGN / 2 - 0.035), sy * (SIGN / 2 - 0.035), 0.01)))
# коньковая планка: перевёрнутый уголок
cap = [(-0.19, -0.13), (0.0, 0.0), (0.19, -0.13), (0.185, -0.145), (0.0, -0.016), (-0.185, -0.145)]
bm = bm_prism_x(list(reversed(cap)), [-XR - 0.03, XR + 0.03])
ob = part('RidgeCap', bm, [M_RIDGE, M_RIDGE], ROOF, 'roof', uvw=0.6, smooth=False, wnormal=False)
ob.location = (0, YC, ZR + 0.085)

# ---------- печная труба ----------
CX, CY = CHIM
CW = 0.52
zc0, zc1 = z_roof(CY - CW / 2) - 0.25, 6.02
bm = bm_box((CW, CW, zc1 - zc0))
_, clay = geo.layers(bm)
for f in bm.faces:
    f.normal_update()
    if f.normal.z < -0.5:
        f[clay] = 1
if not LIVED:
    # выбитые кирпичи сверху: верх неровный
    for v in bm.verts:
        if v.co.z > 0:
            v.co.z -= 0.09 * (0.5 + 0.5 * math.sin(v.co.x * 9.0 + v.co.y * 5.0))
ob = part('Chimney', bm, M_CHIMNEY, ROOF, 'roof', uvw=1.0, smooth=False, wnormal=False)
ob.location = (CX, CY, (zc0 + zc1) / 2)
if LIVED:
    boxpart('ChimneyCorbel', (CW + 0.08, CW + 0.08, 0.10), (CX, CY, zc1 - 0.02), M_CHIMNEY, ROOF, 'roof', uvw=0.8)
    # дымник: жестяной зонтик на четырёх ножках
    bm = geo.bm_lathe([(0.0, 0.16), (0.47, 0.0), (0.47, -0.02), (0.0, 0.14)], seg=4)
    ob = part('ChimneyCap', bm, M_GALV, ROOF, 'roof', uvw=0.7, smooth=False, wnormal=False)
    ob.location = (CX, CY, zc1 + 0.28)
    ob.rotation_euler = (0, 0, rad(45))
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        bm = geo.bm_cyl(0.015, 0.26, 5)
        ob = part('CapLeg', bm, M_IRON, DET, 'Details', uvw=0.2, smooth=False, wnormal=False)
        ob.location = (CX + sx * 0.22, CY + sy * 0.22, zc1 + 0.16)
# фартук трубы на кровле
bm = bm_box((CW + 0.12, CW + 0.12, 0.10))
ob = part('ChimneyFlash', bm, M_GALV, ROOF, 'roof', uvw=0.4, smooth=False, wnormal=False)
ob.location = (CX, CY, z_roof(CY) + 0.04)
ob.rotation_euler = (ALPHA if CY < YC else -ALPHA, 0, 0)

# ---------- мачта радио на коньке: солнечная панель корпорации, бокс со знаком Опекуна, янтарный огонёк ----------
MX, MY = MAST
boxpart('MastClamp', (0.26, 0.40, 0.08), (MX, MY, ZR + 0.12), M_GRAPH, ROOF, 'roof', uvw=0.5)
bm = geo.bm_cyl(0.045, MAST_TOP - ZR, 10)
ob = part('MastPipe', bm, M_GRAPH, ROOF, 'roof', uvw=0.8)
ob.location = (MX, MY, (ZR + MAST_TOP) / 2)
# бокс корпорации (белый пластик) — на нём янтарная дуга-восход
BOXZ = 7.02
bm = geo.bm_roundbox((0.26, 0.13, 0.26), 0.03, seg=1)
ob = part('MastBox', bm, M_PLASTIC, ROOF, 'roof', uvw=2.0)
ob.location = (MX, MY - 0.045 - 0.065, BOXZ)
# панель: белая рама, чёрное стекло, наклон к солнцу (на юг)
PZ, PT = 6.42, rad(38)
PM = Matrix.Translation((MX, MY - 0.30, PZ)) @ Matrix.Rotation(-(math.pi / 2 - PT), 4, 'X')
PM = Matrix.Translation((MX, MY - 0.30, PZ)) @ Matrix.Rotation(PT, 4, 'X')
bm = geo.bm_roundbox((1.10, 0.74, 0.05), 0.02, seg=1)
ob = part('SolarFrame', bm, M_PLASTIC, ROOF, 'roof', uvw=1.6)
SH.set_world(ob, PM)
bm = bm_box((1.0, 0.64, 0.01))
ob = part('SolarCells', bm, M_SOLAR, ROOF, 'roof', uvw=2.6, smooth=False, wnormal=False)
SH.set_world(ob, PM @ Matrix.Translation((0, 0, 0.026)))
beam('SolarArm', (MX, MY - 0.02, PZ - 0.05), (MX, MY - 0.26, PZ - 0.05), 0.06, 0.06, [M_GRAPH, M_GRAPH], ROOF, 'roof',
     c=0.008, uvw=0.4)
# лампа: тёмное основание и янтарный колпак
bm = geo.bm_lathe([(0.0, 0.0), (0.10, 0.0), (0.10, 0.05), (0.085, 0.07), (0.0, 0.07)], seg=12)
ob = part('LampBase', bm, M_GRAPH, ROOF, 'roof', uvw=0.6)
ob.location = (MX, MY, MAST_TOP)
LAMP_C = Vector((MX, MY, MAST_TOP + 0.07 + 0.09))
PV['mast_light'] = pivot('mast_light', LAMP_C)
bm = geo.bm_ico(0.12, 2)
part('LampLens', bm, M_MAST_LIGHT, PV['mast_light'], 'mast_light', uvw=0.5, smooth=True, wnormal=False)
# дуга Опекуна на боксе: светится тем же янтарём (дышит вместе с лампой)
bm = geo.bm_torus(0.07, 0.012, seg=10, rseg=4, arc=180.0)
geo.merge_into(bm, geo.bm_tube([(-0.095, 0, -0.012), (0.095, 0, -0.012)], 0.009, seg=4))
geo.xform(bm, Matrix.Rotation(math.pi / 2, 4, 'X'))
ob = part('GuardianArc', bm, M_MAST_LIGHT, PV['mast_light'], 'mast_light', uvw=0.3, smooth=False, wnormal=False)
SH.set_world(ob, Matrix.Translation((MX, MY - 0.045 - 0.13 - 0.004, BOXZ - 0.04)))
# антенна-диполь и растяжки
bm = geo.bm_tube([(MX - 0.48, MY, 6.78), (MX + 0.48, MY, 6.78)], 0.013, seg=5)
part('Dipole', bm, M_GRAPH, DET, 'Details', uvw=0.2, smooth=False, wnormal=False)
bm = geo.bm_cyl(0.03, 0.10, 6, 'X')
ob = part('DipoleIns', bm, M_PLASTIC, DET, 'Details', uvw=0.2, smooth=False, wnormal=False)
ob.location = (MX, MY, 6.78)
for a_ in ((MX - 1.7, YC, ZR + 0.04), (MX + 1.7, YC, ZR + 0.04), (MX, YC + 1.7, z_roof(YC + 1.7) + 0.06)):
    bm = geo.bm_tube([(MX, MY, 6.72), a_], 0.009, seg=4)
    part('GuyWire', bm, M_GUY, DET, 'Details', uvw=0.1, smooth=False, wnormal=False)
# кабель: от бокса вниз по мачте, по скату к карнизу, по стене к доске щитка
XB_ = XR - 0.06
cable = [(MX + 0.05, MY - 0.06, BOXZ - 0.13), (MX + 0.05, MY - 0.06, ZR + 0.13), (MX + 0.3, YC - 0.05, ZR + 0.10),
         (XB_, YC - 0.05, ZR + 0.08), (XB_, YE_S + 0.08, ZE + 0.06), (XB_, YE_S - 0.035, ZE - 0.02),
         (XB_, YE_S - 0.035, ZE - 0.12), (PANEL_X + 0.05, YE_S - 0.035, ZE - 0.12), (PANEL_X, YE_S - 0.035, ZE - 0.19),
         (PANEL_X, YS - 0.035, ZE - 0.20), (PANEL_X, YS - 0.035, PANEL_Z + 0.43)]
bm = geo.bm_tube(cable, 0.012, seg=5)
part('Cable', bm, M_WIRE, DET, 'Details', uvw=0.1, smooth=False, wnormal=False)
# доска под щиток (сам щиток — отдельный ассет wall_panel)
boxpart('PanelBoard', (0.64, 0.03, 0.88), (PANEL_X, YS - 0.015, PANEL_Z), M_BOARD, BODY, 'Body', uvw=1.0)

# ---------- погреб-кладовка: кирпичный приямок с наклонным люком ----------
prof = [(0.0, -0.05), (0.0, Z0 - 0.05), (-CELLAR_D, 0.26), (-CELLAR_D, -0.05)]
bm = bm_prism_x(list(reversed(prof)), [-CELLAR_W / 2, CELLAR_W / 2])
_, clay = geo.layers(bm)
bm.normal_update()
for f in bm.faces:
    f.material_index = 1 if f.normal.z > 0.5 else 0     # верх под крышкой — тёмный лаз со ступенями
    if f.normal.z < -0.5 or f.normal.y > 0.5:
        f[clay] = 1
ob = part('CellarWell', bm, [M_BRICK, M_PIT], BODY, 'Body', uvw=0.9, smooth=False, wnormal=False)
ob.location = (CELLAR_X, YS - 0.04, 0)
cp = PV['cellar']
LID_L = math.hypot(CELLAR_D, Z0 - 0.05 - 0.26) - 0.02
bm = bm_prism_x(prof_oct(LID_L / 2, 0.025, 0.008), [-(CELLAR_W - 0.06) / 2, (CELLAR_W - 0.06) / 2])
ob = part('CellarLid', bm, [M_DOOR, M_DOOR], cp, 'cellar', uvw=1.6, keep_bottom=1)
ob.matrix_basis = Matrix.Translation((0, -LID_L / 2, 0.025))
for yy in (-0.14, -LID_L + 0.14):
    bm = bm_prism_x(prof_oct(0.05, 0.015, 0.005), [-(CELLAR_W - 0.16) / 2, (CELLAR_W - 0.16) / 2])
    ob = part('CellarBatten', bm, [M_DOOR, M_DOOR], cp, 'cellar', uvw=0.6)
    ob.matrix_basis = Matrix.Translation((0, yy, 0.062))
bm = geo.bm_torus(0.06, 0.012, seg=10, rseg=4)
ob = part('CellarRing', bm, M_IRON, cp, 'cellar', uvw=0.3, smooth=False, wnormal=False)
ob.matrix_basis = Matrix.Translation((0, -LID_L + 0.10, 0.06)) @ Matrix.Rotation(rad(-20), 4, 'X')
for sx in (-1, 1):
    bm = bm_box((0.05, 0.22, 0.012))
    ob = part('CellarHinge', bm, M_IRON, cp, 'cellar', uvw=0.3, smooth=False, wnormal=False)
    ob.matrix_basis = Matrix.Translation((sx * 0.28, -0.10, 0.056))

# ---------- заколочен: доски крест-накрест на окнах, подпорка у двери (узел boards) ----------
def board_on(F, p0, p1, w, layer, pv, node, mat=None, nails=True):
    """Доска поверх наличника на фасаде F: p0, p1 — (x, z) концов; layer — слой (вторая доска лежит на первой)."""
    y = -0.06 - 0.035 * layer
    a, b = fpt(F, p0[0], y, p0[1]), fpt(F, p1[0], y, p1[1])
    up = tuple(F.to_3x3() @ Vector((0, -1, 0)))
    ob = beam('Board', a, b, w, 0.03, [mat or M_BOARD, M_BOARD_END], pv, node, c=0.006, up=up, uvw=1.1,
              cull=lambda k, x0, x1: k == 'bottom')
    if nails:
        d = (b - a).normalized()
        for t_ in (0.10, (a - b).length - 0.10):
            pt = a + d * t_ + Vector(F.to_3x3() @ Vector((0, -0.016, 0)))
            bm = geo.bm_cyl(0.017, 0.012, 6, 'Y')
            nob = part('BoardNail', bm, M_IRON, pv, node, uvw=0.15, smooth=False, wnormal=False)
            SH.set_world(nob, Matrix.Translation(pt) @ F.to_3x3().to_4x4())
    return ob


BOARD_SETS = []
for nm, xc in WINS:
    BOARD_SETS.append((F_S, xc, WIN_Z[0], WIN_Z[1], WIN_W))
for xc in (-2.0, 2.0):
    BOARD_SETS.append((F_N, xc, WIN_Z[0], WIN_Z[1], REAR_W))
BOARD_SETS.append((F_E, 0.0, OPEN_E[0][2], OPEN_E[0][3], REAR_W))
if not LIVED:
    bp = PV['boards']
    for k, (F, xc, z0, z1, w) in enumerate(BOARD_SETS):
        hw = w / 2 + 0.10
        board_on(F, (xc - hw, z0 + 0.02), (xc + hw, z1 + 0.10), 0.16, 0, bp, 'boards')
        board_on(F, (xc - hw + 0.02, z1 + 0.06), (xc + hw - 0.03, z0 + 0.04), 0.155, 1, bp, 'boards')
    # подпорка: доска упирается в настил и в дверь под ручкой
    beam('DoorProp', (0.22, Y_DECK + 0.22, DECK_Z + 0.01), (0.18, YS - 0.06, 1.48), 0.14, 0.04, [M_BOARD, M_BOARD_END],
         bp, 'boards', c=0.008, up=(0, -1, 0.35), uvw=1.0)
else:
    # обжит: снятые доски сложены у стены под правым окном; ведро и метла на крыльце, половик у двери
    for i in range(6):
        lay, col = divmod(i, 2)
        y = YS - 0.17 - col * 0.17
        z = 0.016 + lay * 0.032
        x0 = 1.36 + 0.04 * ((i * 7) % 3)       # правый край ≤ 2,95: у щитка (use_panel) свободно
        beam('BoardStack', (x0, y, z), (x0 + 1.50 - 0.03 * (i % 3), y + 0.02 * ((i % 2) - 0.5), z), 0.155, 0.03,
             [M_BOARD, M_BOARD_END], BODY, 'Body', c=0.006, uvw=0.9, roll=rad(2.0 * ((i % 3) - 1)))
    # ведро (оцинковка) слева от двери
    bm = geo.bm_lathe([(0.0, 0.0), (0.12, 0.0), (0.155, 0.30), (0.165, 0.305), (0.165, 0.315), (0.15, 0.31),
                       (0.112, 0.02), (0.0, 0.02)], seg=12)
    ob = part('Bucket', bm, M_GALV, DET, 'Details', uvw=0.8, smooth=True, wnormal=False)
    ob.location = (-0.90, YS - 0.30, DECK_Z)
    bm = geo.bm_torus(0.16, 0.007, seg=10, rseg=4, arc=180.0)
    geo.xform(bm, Matrix.Rotation(math.pi / 2, 4, 'X'))
    ob = part('BucketHandle', bm, M_IRON, DET, 'Details', uvw=0.2, smooth=False, wnormal=False)
    ob.location = (-0.90, YS - 0.30, DECK_Z + 0.31)
    ob.rotation_euler = (rad(-60), 0, rad(15))
    # метла из берёзовых прутьев прислонена к правым перилам (у стены справа от двери — полка под радио)
    mb = Vector((0.84, YS - 0.52, DECK_Z + 0.01))
    mt = Vector((1.11, YS - 0.60, DECK_Z + 1.36))
    bm = geo.bm_tube([mb + (mt - mb) * 0.28, mt], 0.02, seg=6)
    part('BroomStick', bm, M_TWIG, DET, 'Details', uvw=0.3, smooth=False, wnormal=False)
    Mw, L = SH.beam_frame(mb, mb + (mt - mb) * 0.36)
    bm = geo.bm_lathe([(0.0, -L / 2 - 0.02), (0.13, -L / 2), (0.09, 0.0), (0.04, L / 2), (0.0, L / 2 + 0.02)], seg=8,
                      axis='X')
    ob = part('BroomTwigs', bm, M_TWIG, DET, 'Details', uvw=0.5, smooth=True, wnormal=False)
    SH.set_world(ob, Mw)
    bm = bm_box((0.95, 0.58, 0.012))
    ob = part('Rug', bm, M_RUG, DET, 'Details', uvw=1.2, smooth=False, wnormal=False)
    ob.location = (0.0, YS - 0.40, DECK_Z + 0.006)
    ob.rotation_euler = (0, 0, rad(-3))

# ---------- заколочен: берёзка выросла из трубы ----------
if not LIVED:
    tb = [(CX + 0.02, CY + 0.05, zc1 - 0.15), (CX + 0.06, CY + 0.02, zc1 + 0.30), (CX + 0.16, CY - 0.02, zc1 + 0.78)]
    bm = geo.bm_tube(tb, 0.026, seg=6)
    part('BirchTrunk', bm, M_BIRCH, DET, 'Details', uvw=0.4, smooth=False, wnormal=False)
    for (dx, dy, dz, r) in ((0.16, -0.02, 0.86, 0.22), (0.02, 0.06, 0.62, 0.17), (0.26, -0.06, 0.58, 0.15)):
        bm = geo.bm_ico(r, 1, squash=0.8)
        ob = part('BirchLeaves', bm, M_LEAF, DET, 'Details', uvw=0.4, smooth=False, wnormal=False)
        ob.location = (CX + dx, CY + dy, zc1 + dz)

# ---------- пустышки для игры ----------
EMPTIES = {
    'use': (HERO_LOC, (0, 0, math.pi)),                          # герой у нижней ступени лицом к двери (перёд — −Y пустышки)
    'bubble': (Vector((0.0, YS - 0.55, 4.35)), (0, 0, 0)),       # пузырь над козырьком, перед скатом
    'smoke': (Vector((CX, CY, zc1 + 0.15)), (0, 0, 0)),          # дым из трубы (у обжитого)
    'radio_src': (Vector((SHELF_X, YS - 0.17, SHELF_Z)), (0, 0, 0)),   # середина дна радио на полке, перёд — к камере
    'pile': (Vector((2.0, YS - 1.30, 0.0)), (0, 0, 0)),               # куча добычи до склада: 1,2 × 0,8 м на земле
    'panel': (Vector((PANEL_X, YS - 0.03, PANEL_Z)), (0, 0, 0)),  # сюда ставится wall_panel (задней стенкой, лицом в −Y)
    'use_panel': (Vector((PANEL_X, YS - 0.75, 0.0)), (0, 0, math.pi)),
    'use_cellar': (Vector((CELLAR_X, YS - 0.04 - CELLAR_D - 0.48, 0.0)), (0, 0, math.pi)),   # присед у люка погреба
    'fx_dust': (Vector((0.0, YS - 0.45, 1.7)), (0, 0, 0)),       # центр облака пыли при переходе 0 → 1
}
for nm, (loc, rot) in EMPTIES.items():
    geo.empty('pv.' + nm, ROOT, loc, rot, props={'export_empty': nm, 'model': 'house'})


def desc(o):
    for c in o.children:
        yield c
        yield from desc(c)


HOUSE_MESHES = [o for o in desc(ROOT) if o.type == 'MESH']
HOUSE_DETAILS = [o for o in HOUSE_MESHES if o.get('node') == 'Details']
dg = bpy.context.evaluated_depsgraph_get()
tris_by = {}
for o in HOUSE_MESHES:
    tris_by[o['node']] = tris_by.get(o['node'], 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
print('HOUSE PARTS', len(HOUSE_MESHES), 'TRIS (до удаления невидимых)', tris_by, sum(tris_by.values()))


# ======================================================================================================
# ---------- сцена превью ----------
def make_ground(size=110):
    """Земля двора: тёплая трава (палитра убежища), главная тропа от ворот к крыльцу, ветки к верстаку и площадке."""
    def build(nt, g):
        p = texco(nt).outputs['Object']
        x, y, _ = sepxyz(nt, p)
        big = noise(nt, p, 0.18, 1.0)
        mid = noise(nt, p, 0.8, 1.0, (7, 3, 0))
        grass = mixc(nt, maprange(nt, big, 0.4, 0.62, 0.0, 1.0), hx('#7FA650'), hx('#8DAE58'))
        dry = noise(nt, p, 0.25, 1.0, (11, 5, 0))
        grass = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, dry, 0.60, 0.66, 0.0, 1.0), 0.6), grass, hx('#A9A866'))
        grass = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, mid, 0.55, 0.7, 0.0, 1.0), 0.35), grass, hx('#719748'))
        wob = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', mid, 0.5), 0.5)

        def strip(d, half):
            return maprange(nt, fm(nt, 'ADD', d, wob), half - 0.15, half + 0.25, 1.0, 0.0)
        # главная тропа (ширина 2 м) от крыльца на юг
        main = fm(nt, 'MULTIPLY', strip(fm(nt, 'ABSOLUTE', x), 1.0), maprange(nt, y, Y_STEP1 + 0.3, Y_STEP1 - 0.2, 0.0, 1.0))
        # пятно у крыльца
        dx = fm(nt, 'DIVIDE', x, 3.0)
        dy = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', y, Y_STEP1 - 0.6), 1.3)
        pad = maprange(nt, fm(nt, 'ADD', fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', dx, dx), fm(nt, 'MULTIPLY', dy, dy))), wob), 0.8, 1.05, 1.0, 0.0)
        # ветка на запад к верстаку (Z 26 → y −10,5) и на восток к площадке (Z 20 → y −16,5)
        west = fm(nt, 'MULTIPLY', strip(fm(nt, 'ABSOLUTE', fm(nt, 'ADD', y, 10.5)), 0.75), maprange(nt, x, 0.5, -0.5, 0.0, 1.0))
        west = fm(nt, 'MULTIPLY', west, maprange(nt, x, -9.5, -8.8, 0.0, 1.0))
        east = fm(nt, 'MULTIPLY', strip(fm(nt, 'ABSOLUTE', fm(nt, 'ADD', y, 16.5)), 0.75), maprange(nt, x, -0.5, 0.5, 0.0, 1.0))
        path = fm(nt, 'MAXIMUM', fm(nt, 'MAXIMUM', main, pad), fm(nt, 'MAXIMUM', west, east))
        path = fm(nt, 'MULTIPLY', path, 0.9 if LIVED else 0.6)
        dirt = mixc(nt, maprange(nt, big, 0.35, 0.65, 0.0, 1.0), hx('#9C8A62'), hx('#8E7A56'))
        rut = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'ABSOLUTE', x), 0.45)), 0.12, 0.05, 0.0, 0.35), main)
        dirt = mixc(nt, rut, dirt, hx('#7E6C4C'))
        return mixc(nt, path, grass, dirt)
    m = toon.toon_mat('HouseGround', build=build)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=size / 2)
    gnd = geo.mk_obj('HouseGround', bm, m, smooth=False)
    gnd.pass_index = 0
    P.ST['ground'] = gnd
    return gnd


make_ground()
SH.make_hero_posed(HERO_LOC, Vector((0.0, YS, 1.0)), hands=None)
HERO = P.ST['hero']

# болванки соседей по «домашнему кадру» (только превью, серые): руины пристройки, костёр; верстак — из art/export
PREVIEW = []
M_DUMMY = toon.toon_mat('Dummy', color=hx('#8D9196'))


def dummy(name, bm, loc, rot=0.0):
    ob = geo.mk_obj(name, bm, M_DUMMY, None, loc, (0, 0, rot), smooth=False, wnormal=False)
    ob['preview_only'] = 1
    ob.pass_index = 0
    PREVIEW.append(ob)
    return ob


# руины пристройки (ТЗ: 8 × 6, X 35–43, Z 33–39 → вплотную к западной стене дома)
RX0, RX1, RY0, RY1 = -13.0, -4.6, -3.5, 2.5
for (a, b, h) in (((RX0, RY0), (RX0, RY1), 1.6), ((RX0, RY1), (RX1, RY1), 2.3), ((RX0, RY0), (-9.5, RY0), 1.1),
                  ((-8.0, RY0), (RX1, RY0), 0.7)):
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    L = (b - a).length
    bm = bm_box((L, 0.38, h))
    dummy('RuinWall', bm, (a + b) / 2 + Vector((0, 0, h / 2)), math.atan2(b.y - a.y, b.x - a.x))
for i in range(8):     # костёр (43; 30,5) → (−5; −6): кольцо камней
    an = 2 * math.pi * i / 8
    dummy('FireStone', geo.bm_ico(0.17, 1, squash=0.6), (-5.0 + 0.6 * math.cos(an), -6.0 + 0.6 * math.sin(an), 0.06))
# заглушка щитка (сам щиток — ассет wall_panel)
dummy('WallPanelStub', bm_box((0.50, 0.15, 0.70)), (PANEL_X, YS - 0.03 - 0.075, PANEL_Z))
if LIVED:   # заглушка радио (ассет radio появляется на шаге 10) — проверить, что встаёт на полку
    dummy('RadioStub', bm_box((0.50, 0.30, 0.30)), (SHELF_X, YS - 0.17, SHELF_Z + 0.15))


def import_glb(path, idx, place):
    """Чужая готовая модель из art/export (только для домашнего кадра): тот же тун-шейдер с её запечёнными картами."""
    if not os.path.exists(path):
        print('NO GLB', path)
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for m in list({s.material for o in new if o.type == 'MESH' for s in o.material_slots if s.material}):
        nt = m.node_tree
        b = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled']
        if not b:
            continue
        b = b[0]
        out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
        g = nt.nodes.new('ShaderNodeGroup')
        g.node_tree = toon.get_toon()
        for k in ('Raster', 'Gloss', 'Rim', 'EmitStrength'):
            g.inputs[k].default_value = 0.0
        bc = b.inputs['Base Color']
        if bc.is_linked:
            nt.links.new(bc.links[0].from_socket, g.inputs['Color'])
        else:
            g.inputs['Color'].default_value = bc.default_value
        if b.inputs['Normal'].is_linked:
            nt.links.new(b.inputs['Normal'].links[0].from_socket, g.inputs['Normal'])
        nt.links.new(g.outputs['Shader'], out.inputs['Surface'])
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        for i in (1, 2, 3):
            cm = nt.nodes.new('ShaderNodeMath'); cm.operation = 'COMPARE'
            nt.links.new(oi.outputs['Object Index'], cm.inputs[0]); cm.inputs[1].default_value = i
            cm.inputs[2].default_value = 0.1
            ao_ = nt.nodes.new('ShaderNodeOutputAOV'); ao_.aov_name = 'm%d' % i
            nt.links.new(cm.outputs[0], ao_.inputs['Value'])
    for r in [o for o in new if o.parent is None]:
        r.matrix_world = place @ r.matrix_world
    for o in new:
        o['preview_only'] = 1
        if o.type == 'MESH':
            o.pass_index = idx
    PREVIEW.extend(new)
    print('IMPORTED', os.path.basename(path), len(new))
    return new


WB_PLACE = Matrix.Translation((-9.0, -9.5, 0.0))           # верстак (39; 27)
wb_objs = import_glb(os.path.join(ROOT_DIR, 'art', 'export', 'workbench_%d.glb' % STATE), 3, WB_PLACE)
tb_objs = import_glb(os.path.join(ROOT_DIR, 'art', 'export', 'toolbox_old.glb'), 3,
                     WB_PLACE @ Matrix.Translation((2.0, -0.70, 0.0)) @ Matrix.Rotation(rad(-4), 4, 'Z'))
EXT = [o for o in wb_objs + tb_objs if o.type == 'MESH']

# дым из трубы у обжитого дома — только превью (в игре это частицы из пустышки smoke)
if LIVED:
    m_smoke = toon.toon_mat('SmokeStub', color=hx('#E4E2DC'))
    for i, (dx, dz, r) in enumerate(((0.0, 0.25, 0.14), (0.12, 0.6, 0.2), (0.34, 1.0, 0.27), (0.66, 1.45, 0.33),
                                     (1.05, 1.95, 0.38))):
        ob = geo.mk_obj('SmokeStub', geo.bm_ico(r, 2, squash=0.85), m_smoke, None,
                        (CX + dx, CY + 0.05 * i, zc1 + 0.15 + dz), smooth=True, wnormal=False)
        ob['preview_only'] = 1
        ob.pass_index = 0
        PREVIEW.append(ob)

P.setup_outline([([o for o in HOUSE_MESHES if o not in HOUSE_DETAILS], 1, True), (HOUSE_DETAILS, 1, False),
                 (list(desc(HERO)), 2, True), ([o for o in EXT if not o.name.startswith('Details')], 3, True),
                 ([o for o in EXT if o.name.startswith('Details')], 3, False)])
REST = {o.name: o.matrix_basis.copy() for o in bpy.data.objects}
set_windows(False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, NAME + '.blend'))
print('SAVED BLEND', NAME)


# ======================================================================================================
# ---------- кадры ----------
def want(k):
    return not FRAMES or k in FRAMES


def path(n):
    return os.path.join(OUT, n + '.png')


DOOR_OPEN, LID_OPEN = rad(-100), rad(-110)


def pose_reset(night=False, door=0.0, lid=None):
    for o in bpy.data.objects:
        if o.name in REST:
            o.matrix_basis = REST[o.name].copy()
        if o.type == 'MESH' and not o.get('marker'):
            o.hide_render = False
    for o in bpy.data.objects:
        if o.get('marker'):
            o.hide_render = True
    PV['door'].rotation_euler = (0, 0, door)
    if lid is None:
        lid = LIVED                 # погреб открыт на шаге 3: у обжитого дома люк стоит открытым навсегда
    PV['cellar'].rotation_euler = (CELLAR_SLOPE + (LID_OPEN if lid else 0.0), 0, 0)
    P.set_mode(night)
    set_windows(night)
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
    print('CROP', dst, 'size px', x1 - x0, y1 - y0)
    return (x0, y0, x1, y1)


BBOX = [Vector((x, y, z)) for x in (-XR - 0.05, XR + 0.05) for y in (Y_STEP1 - 0.05, YE_N + 0.05) for z in (0.0, 7.5)]


def render(name, **kw):
    P.render(path(name), **kw)


def show(objs, on):
    for o in objs:
        o.hide_render = not on


def bw(src, dst):
    a = P._load(src)
    y = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    a[..., 0] = a[..., 1] = a[..., 2] = y
    P._save(a, dst)


CLOSE_T = Vector((0.35, YS - 1.0, 1.15))
T8 = Vector((0.0, YS - 0.4, 1.3))
if want('closeup'):
    pose_reset()
    P.frame(3.8, CLOSE_T)
    render('01_closeup_day')
if want('mast'):
    pose_reset()
    P.frame(2.6, Vector((MX, MY - 0.2, 6.65)))
    render('02_mast_day')
    pose_reset(night=True)
    P.frame(2.6, Vector((MX, MY - 0.2, 6.65)))
    render('02b_mast_night')
if want('day8'):
    pose_reset()
    P.frame(8.0, T8)
    render('03_8m_day')
if want('night8'):
    pose_reset(night=True)
    P.frame(8.0, T8)
    render('04_8m_night')
if want('night11'):
    pose_reset(night=True)
    P.frame(11.0, Vector((0.3, YC - 0.6, 3.6)))
    render('04b_11m_night_windows_mast')
for key, night, nm in (('day20', False, '05_20m_day'), ('night20', True, '06_20m_night')):
    if want(key):
        pose_reset(night=night)
        P.frame(20.0, (0.0, 0.3, 2.2))
        render(nm)
        crop_around(path(nm), path(nm + '_crop_x2'), BBOX, pad=20, scale=2)
        if key == 'day20' and want('bw'):
            bw(path(nm), path(nm + '_bw'))
if want('home'):
    # домашний кадр ТЗ 3.6: 20 м, центр (46; 29) → (−2; −7,5) от центра дома
    for night, nm in ((False, '07_home20_day'), (True, '08_home20_night')):
        pose_reset(night=night)
        P.frame(20.0, (-2.0, -7.5, 0.0))
        render(nm)
if want('sil'):
    pose_reset()
    P.frame(16.0, Vector((0.0, 0.0, 2.0)))
    P.silhouette(True, keep=HOUSE_MESHES)
    render('09_silhouette')
    P.silhouette(False)
if want('dirs'):
    tiles_day, tiles_sil = [], []
    HERO.parent = ROOT
    HERO.matrix_parent_inverse = Matrix.Identity(4)
    region = [Vector((x, y, z)) for x in (-5.2, 5.2) for y in (-5.2, 5.2) for z in (0.0, 7.6)]
    for hd in (0, 45, 90, 135, 180, 225, 270, 315):
        pose_reset()
        show(PREVIEW, False)
        ROOT.rotation_euler = (0, 0, rad(hd))
        bpy.context.view_layer.update()
        P.frame(20.0, (0.0, 0.0, 2.0))
        tmp = path('_dir_%03d' % hd)
        render('_dir_%03d' % hd)
        crop_around(tmp, tmp.replace('.png', '_c.png'), region, pad=4, scale=1)
        tiles_day.append(tmp.replace('.png', '_c.png'))
        keep = HOUSE_MESHES + [o for o in desc(HERO) if o.type == 'MESH']
        P.silhouette(True, keep=keep)
        tmp2 = path('_dirsil_%03d' % hd)
        render('_dirsil_%03d' % hd)
        P.silhouette(False)
        crop_around(tmp2, tmp2.replace('.png', '_c.png'), region, pad=4, scale=1)
        tiles_sil.append(tmp2.replace('.png', '_c.png'))
    P.montage(tiles_day, 4, path('10_dirs20_day'))
    P.montage(tiles_sil, 4, path('11_dirs20_sil'))
    HERO.parent = None
    pose_reset()
    for f_ in os.listdir(OUT):
        if f_.startswith('_dir'):
            os.remove(os.path.join(OUT, f_))
if want('side'):
    pose_reset()
    P.look_at((24.0, -1.2, 1.4), (0.0, 0.0, 3.9), fov_deg=36)
    render('12_side_ground')
if want('front'):
    # спереди на уровне глаз; вторая болванка стоит на крыльце у двери — видно высоту проёма
    pose_reset()
    mp = {}
    for o in [HERO] + list(desc(HERO)):
        c_ = o.copy()
        sc.collection.objects.link(c_)
        mp[o] = c_
    for o, c_ in mp.items():
        if o.parent in mp:
            c_.parent = mp[o.parent]
    mp[HERO].location = (0.15, YS - 0.42, DECK_Z)
    mp[HERO].rotation_euler = (0, 0, rad(200))
    hero2 = list(mp.values())
    bpy.context.view_layer.update()
    P.look_at((1.0, -22.0, 1.6), (0.0, 0.0, 3.4), fov_deg=36)
    render('13_front_ground')
    for o in hero2:
        bpy.data.objects.remove(o, do_unlink=True)
if want('rear'):
    pose_reset()
    show(PREVIEW, False)
    frame_dir(14.0, (0.0, 0.8, 2.4), 180)
    render('14_rear_14m')
    P.look_at((-13.0, 21.0, 1.6), (0.0, 0.5, 3.4), fov_deg=38)
    render('14b_rear_ground')
if want('open'):
    pose_reset(door=DOOR_OPEN, lid=True)
    P.frame(5.0, Vector((-0.8, YS - 0.9, 1.0)))
    render('15_open_door_cellar')
if want('points'):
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
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.97, 0.85, 1)
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs['Surface'])
    halo_ = bpy.data.materials.new('LabelHalo')       # тёмная обводка под светлой подписью — читается и на стене, и на окне
    nt = halo_.node_tree
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (0.01, 0.01, 0.02, 1)
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs['Surface'])
    VIEW = Vector((0, math.cos(P.PITCH), -math.sin(P.PITCH)))
    pts = dict(EMPTIES)
    for nm in ('window_l', 'window_r', 'mast_light', 'door', 'cellar') + (('boards',) if not LIVED else ()):
        pts[nm + ' (узел)'] = (PV[nm].matrix_world.to_translation(), (0, 0, 0))
    for nm, (loc, rot) in pts.items():
        s_ = geo.mk_obj('Marker_' + nm, geo.bm_ico(0.07, 2), em, None, loc, wnormal=False)
        s_['marker'] = 1
        s_.pass_index = 0
        cu = bpy.data.curves.new('Label_' + nm, 'FONT')
        cu.body = nm
        cu.size = 0.26
        lab = bpy.data.objects.new('Label_' + nm, cu)
        sc.collection.objects.link(lab)
        lab.data.materials.append(tm_)
        lab.location = Vector(loc) + Vector((0.10, -0.25, 0.08)) - VIEW * 0.6
        lab.rotation_euler = (math.pi / 2 - P.PITCH, 0, 0)
        lab.visible_shadow = False
        cu2 = cu.copy()
        cu2.offset = 0.022
        cu2.materials.clear()
        cu2.materials.append(halo_)
        lab2 = bpy.data.objects.new('LabelHalo_' + nm, cu2)
        sc.collection.objects.link(lab2)
        lab2.location = lab.location + VIEW * 0.02
        lab2.rotation_euler = lab.rotation_euler
        lab2.visible_shadow = False
        mk += [s_, lab, lab2]
    # площадь кучи добычи 1,2 × 0,8 м вокруг pile — рамкой на земле
    pc = EMPTIES['pile'][0]
    for (cx_, cy_, sx_, sy_) in ((0, 0.4, 1.2, 0.03), (0, -0.4, 1.2, 0.03), (0.6, 0, 0.03, 0.8), (-0.6, 0, 0.03, 0.8)):
        o_ = geo.mk_obj('Marker_pile_area', bm_box((sx_, sy_, 0.02)), em, None, pc + Vector((cx_, cy_, 0.012)),
                        wnormal=False)
        o_['marker'] = 1
        o_.pass_index = 0
        mk.append(o_)
    for o in desc(HERO):
        o.hide_render = True
    show(PREVIEW, False)
    for o in mk:
        o.hide_render = False
    P.frame(16.0, Vector((0.3, -0.6, 2.4)))
    render('16_points')
    for o in mk:
        bpy.data.objects.remove(o, do_unlink=True)
    pose_reset()
if want('pair'):
    o0 = os.path.join(OUT_ROOT, 'state0')
    o1 = os.path.join(OUT_ROOT, 'state1')
    for nm in ('03_8m_day', '05_20m_day_crop_x2', '06_20m_night_crop_x2', '09_silhouette', '07_home20_day'):
        a, b = os.path.join(o0, nm + '.png'), os.path.join(o1, nm + '.png')
        if os.path.exists(a) and os.path.exists(b):
            P.montage([a, b], 2, os.path.join(OUT_ROOT, 'pair_' + nm + '.png'))
print('BUILD DONE')

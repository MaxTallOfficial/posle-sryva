# Робот-газонокосильщик (окраина, бытовая машина корпорации Опекуна, износ «Заброшенное»).
# Строит модель и сцену превью, сохраняет mower.blend, рендерит кадры для проверки.
#
# Запуск:
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b --factory-startup --python art/source/mower/build_mower.py --python-exit-code 1 -- [кадры]
#   "$B" -b art/source/mower/mower.blend --python art/source/mower/export_mower.py --python-exit-code 1
# Кадры (по умолчанию все): closeup day8 night8 day20 night20 closeup_night sil dirs side rear squat off emp faces front
# Куда рендерить: переменная MOWER_RENDERS (по умолчанию временная папка сборщика).
#
# Приметы настоящей газонокосилки: дека с колёсами по углам (задние крупнее), мотор сверху под кожухом,
# мешок для травы сзади, ручка-рама, боковой выброс. Признаки робота: голова с экраном-рожицей,
# световая полоса по деке, светящееся кольцо регулятора, антенна. Запоминающаяся деталь — зубчатый нож,
# выступающий из-под передней кромки, с намотанной травой, и подтёки сока по кромке.
# Размеры — игровые (метры, рост героя 1,75 м): ширина 1,0 м по поперечине ручки, длина 1,6 м.
# Оси: перёд косилки — −Y, левый борт — +X, верх — +Z. Корень — на земле под центром деки.
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, geo, preview as P
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, world_normal, combxyz, vm, put, S
from lib.toon import toon_mat, worn
import faces as F

OUT = os.environ.get('MOWER_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/mower-v2')
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
random.seed(11)

sc = P.setup_scene((1920, 1080), 32)
ROOT = geo.empty('pv.Mower', size=0.3)
toon.set_space(ROOT)          # узоры износа — в координатах косилки, не детали

# ---------- размеры ----------
DW, DL = 0.70, 0.78            # дека: ширина, длина
Z0, Z1, RR, DOME = 0.075, 0.215, 0.045, 0.03
RPLAN, TAPER = 0.11, 0.08
BAND = (0.100, 0.130)          # световая полоса на борту
RW = dict(R=0.165, w=0.09, x=0.385, y=0.255)    # задние колёса
FW = dict(R=0.125, w=0.075, x=0.38, y=-0.255)   # передние колёса
NICHES = [(RW['y'], 0.20, 0.04, 1), (RW['y'], 0.20, 0.04, -1), (FW['y'], 0.16, 0.04, 1), (FW['y'], 0.16, 0.04, -1)]
DISC = dict(y=-0.22, z=0.046, R=0.30)           # нож: выступает из-под кромки на 0.13 м
HEAD_PIVOT = (0.0, -0.275)
SCREEN = dict(w=0.36, h=0.18, z=0.0, cols=F.COLS, rows=F.ROWS)
HEAD_TILT = math.radians(-30)
AXLE = Vector((0, RW['y'], RW['R']))


def M(name, **kw):
    return toon_mat(name, **kw)


# ---------- материалы ----------
WHITE, UNDER, YELLOWED, MUD = hx('#ECEDE7'), hx('#A9ADA5'), hx('#E3D6B2'), hx('#5E6146')
MOSS, MOSS2 = hx('#66733A'), hx('#8A9448')


def seams_mask(nt, p):
    x, y, z = sepxyz(nt, p)
    ax, ay = fm(nt, 'ABSOLUTE', x), fm(nt, 'ABSOLUTE', y)
    lx = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', ax, 0.235)), 0.0, 0.006, 1.0, 0.0),
            fm(nt, 'LESS_THAN', ay, 0.30))
    ly = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', ay, 0.30)), 0.0, 0.006, 1.0, 0.0),
            fm(nt, 'LESS_THAN', ax, 0.235))
    top = fm(nt, 'GREATER_THAN', z, 0.245)
    return fm(nt, 'MULTIPLY', fm(nt, 'MAXIMUM', lx, ly), top)


def deck_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    nz = sepxyz(nt, world_normal(nt))[2]
    # мох в швах панелей и в колёсных нишах
    seam = seams_mask(nt, p)
    brk = maprange(nt, noise(nt, p, 9.0, 2.0, (4.0, 1.0, 2.0)), 0.40, 0.48, 0.0, 1.0)
    mcol = mixc(nt, maprange(nt, noise(nt, p, 18.0, 1.0), 0.4, 0.6, 0.0, 1.0), MOSS, MOSS2)
    c = mixc(nt, fm(nt, 'MULTIPLY', seam, brk), c, mcol)
    ax, ay = fm(nt, 'ABSOLUTE', x), fm(nt, 'ABSOLUTE', y)
    niche = fm(nt, 'MULTIPLY', maprange(nt, ax, 0.26, 0.31, 0.0, 1.0),
               maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', ay, 0.255)), 0.13, 0.07, 0.0, 1.0))
    niche = fm(nt, 'MULTIPLY', niche, maprange(nt, z, 0.20, 0.15, 0.0, 1.0))
    brk2 = maprange(nt, noise(nt, p, 6.0, 2.0, (1.0, 7.0, 3.0)), 0.44, 0.52, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', niche, brk2), c, mcol)
    # сок по передней кромке: подтёки вниз по стенке и брызги на верхней кромке — видно сверху
    front = maprange(nt, y, -0.31, -0.375, 0.0, 1.0)
    streak = noise(nt, p, 8.0, 2.0, (3.0, 1.0, 0.0), stretch=(1.0, 1.0, 0.10))
    drip = fm(nt, 'MULTIPLY', front, maprange(nt, streak, 0.53, 0.56, 0.0, 1.0))
    topf = fm(nt, 'MULTIPLY', maprange(nt, y, -0.31, -0.345, 0.0, 1.0), fm(nt, 'GREATER_THAN', nz, 0.2))
    splat = maprange(nt, noise(nt, p, 14.0, 2.0, (8.0, 2.0, 1.0)), 0.57, 0.61, 0.0, 1.0)
    jm = fm(nt, 'MAXIMUM', drip, fm(nt, 'MULTIPLY', topf, splat))
    jm = fm(nt, 'MULTIPLY', jm, fm(nt, 'LESS_THAN', ax, 0.30))
    jcol = mixc(nt, maprange(nt, noise(nt, p, 20.0, 1.0, (2, 2, 2)), 0.4, 0.62, 0.0, 1.0), hx('#62802C'), hx('#475F24'))
    return mixc(nt, fm(nt, 'MULTIPLY', jm, 0.92), c, jcol)


M_DECK = M('Deck', build=worn(WHITE, UNDER, YELLOWED, MUD, 0.07, 0.15, edge_thr=0.5, nscale=2.0, seed=1.3,
                              fade_amt=0.6, dirt_amt=0.9, peel=dict(thr=0.60, scale=2.4, col=hx('#B8BBB1')),
                              cracks=dict(scale=4.0, width=0.012, region=0.67), moss=dict(dist=0.025, zmin=0.16),
                              extra=deck_extra),
           gloss=0.5, rim=1.0, bump=lambda nt: fm(nt, 'MULTIPLY', seams_mask(nt, texco(nt, ROOT).outputs['Object']), -1.0))
M_SKIRT = M('Skirt', build=worn(hx('#34373A'), hx('#4A4D4F'), hx('#45484A'), hx('#5E5843'), 0.03, 0.09,
                                edge_thr=0.62, nscale=3.0, seed=2.0, fade_amt=0.5, moss=dict(dist=0.02, amt=0.5, brk=0.5)))
M_LIGHT = toon.light_mat('MowerLight')
M_LIGHT['export_as'] = 'MowerLight'
M_GRAPH = M('Graphite', build=worn(hx('#3A3D41'), hx('#5A5E62'), hx('#4A4E52'), hx('#5E5843'), 0.27, 0.31,
                                   edge_thr=0.55, nscale=3.0, seed=5.0, fade_amt=0.5, moss=dict(dist=0.025, amt=0.6, brk=0.5)),
            gloss=0.3, rim=1.0)
M_BOLT = M('Bolt', build=worn(hx('#2E3034'), hx('#8A4B2A'), hx('#3E4144'), hx('#5E5843'), -1, -1,
                              edge_thr=0.45, nscale=8.0, dirt_amt=0.0), gloss=0.4)
M_RUBBER = M('Rubber', build=worn(hx('#2F3236'), hx('#45494C'), hx('#43474A'), hx('#5E5843'), 0.0, 0.1,
                                  edge_thr=0.65, nscale=3.0, seed=2.5, fade_amt=0.6, dirt_amt=0.5))


def tire_extra(nt, p, n, c):
    tc = texco(nt, None)
    on = sepxyz(nt, tc.outputs['Normal'])
    tread = maprange(nt, fm(nt, 'ABSOLUTE', on[0]), 0.45, 0.3, 0.0, 1.0)
    mud = fm(nt, 'MULTIPLY', maprange(nt, noise(nt, p, 9.0, 2.0, (2.0, 0, 1)), 0.45, 0.55, 0.0, 1.0), 0.8)
    c = mixc(nt, fm(nt, 'MULTIPLY', tread, mud), c, hx('#6A604A'))
    return mixc(nt, fm(nt, 'MULTIPLY', tread_groove(nt, p), tread), c, hx('#232528'))


def tread_groove(nt, p):
    x, y, z = sepxyz(nt, p)
    a = fm(nt, 'ARCTAN2', z, y)
    t = fm(nt, 'ADD', fm(nt, 'MULTIPLY', a, 16 / (2 * math.pi)), fm(nt, 'MULTIPLY', fm(nt, 'ABSOLUTE', x), 7.0))
    return fm(nt, 'LESS_THAN', fm(nt, 'FRACT', t), 0.3)


def tire_bump(nt):
    tc = texco(nt, None)
    on = sepxyz(nt, tc.outputs['Normal'])
    tread = maprange(nt, fm(nt, 'ABSOLUTE', on[0]), 0.45, 0.3, 0.0, 1.0)
    return fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', tread_groove(nt, tc.outputs['Object']), tread), -1.0)


M_TIRE = M('Tire', build=worn(hx('#303336'), hx('#4C4F52'), hx('#3E4144'), hx('#33363A'), -1, -1, edge_thr=0.62,
                              nscale=3.0, seed=3.3, fade_amt=0.35, dirt_amt=0.0, space=None, extra=tire_extra),
           bump=tire_bump, bump_strength=0.8)
M_HUB = M('Hub', build=worn(hx('#E6E7E1'), UNDER, hx('#D8CCA8'), MUD, -0.2, -0.05, edge_thr=0.5, nscale=6.0,
                            seed=6.0, fade_amt=0.6, dirt_amt=0.6, space=None), gloss=0.4, rim=1.0)


def cover_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    nw = sepxyz(nt, world_normal(nt))
    # логотип корпорации на лбу кожуха: кольцо и дуга-«крыша»
    front = fm(nt, 'LESS_THAN', nw[1], -0.55)
    dz = fm(nt, 'SUBTRACT', z, 0.338)
    rr = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, x), fm(nt, 'MULTIPLY', dz, dz)))
    ring = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', rr, 0.024)), 0.0045, 0.0030, 0.0, 1.0)
    roof = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', rr, 0.040)), 0.0040, 0.0026, 0.0, 1.0),
              fm(nt, 'GREATER_THAN', dz, 0.012))
    logo = fm(nt, 'MULTIPLY', fm(nt, 'MAXIMUM', ring, roof), front)
    c = mixc(nt, fm(nt, 'MULTIPLY', logo, 0.9), c, hx('#E9ECE6'))
    # маркировка на левом боку — полоски тоньше 1 см только в текстуре
    side = fm(nt, 'GREATER_THAN', nw[0], 0.6)
    lines = None
    for zc, y0, y1 in ((0.352, -0.10, 0.02), (0.338, -0.10, -0.02), (0.324, -0.10, 0.0)):
        l = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, zc)), 0.0032, 0.002, 0.0, 1.0),
               fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', y, y0), fm(nt, 'LESS_THAN', y, y1)))
        lines = l if lines is None else fm(nt, 'MAXIMUM', lines, l)
    return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', lines, side), 0.8), c, hx('#DDE3EA'))


def cover_bump(nt):
    p = texco(nt, ROOT).outputs['Object']
    x, y, z = sepxyz(nt, p)
    s = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, 0.30)), 0.0, 0.005, 1.0, 0.0)
    return fm(nt, 'MULTIPLY', s, -1.0)


M_COVER = M('Accent', build=worn(hx('#2F6FD0'), hx('#9DB6DE'), hx('#5B8FD4'), hx('#4A4A3A'), 0.27, 0.305,
                                 edge_thr=0.52, nscale=2.5, seed=8.0, fade_amt=0.6,
                                 peel=dict(thr=0.63, scale=3.2, col=hx('#C5CED8')), extra=cover_extra),
            gloss=0.6, rim=1.0, bump=cover_bump)
M_KNOB = M('Knob', build=worn(hx('#2F3236'), hx('#55595D'), hx('#3E4246'), MUD, -1, -1, edge_thr=0.5,
                              nscale=4.0, dirt_amt=0.0), gloss=0.4)
M_HEAD = M('Head', build=worn(WHITE, UNDER, hx('#DCC793'), MUD, 0.29, 0.34, edge_thr=0.5, nscale=2.6, seed=2.2,
                              fade_amt=0.95, dirt_amt=0.6, peel=dict(thr=0.63, scale=3.0, col=hx('#B8BBB1')),
                              cracks=dict(scale=5.0, width=0.012, region=0.69)),
           gloss=0.5, rim=1.0)


def handle_extra(nt, p, n, c):
    r = maprange(nt, noise(nt, p, 6.0, 2.0, (3.1, 0.2, 0)), 0.60, 0.64, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', r, 0.7), c, hx('#8A4B2A'))


M_HANDLE = M('Handle', build=worn(hx('#2F3236'), hx('#7D8286'), hx('#3E4246'), MUD, 0.15, 0.3, edge_thr=0.6,
                                  nscale=4.0, seed=9.0, fade_amt=0.5, peel=dict(thr=0.62, scale=7.0, col=hx('#7D8286')),
                                  extra=handle_extra), gloss=0.3)


def weave_bump(nt):
    p = sepxyz(nt, texco(nt, ROOT).outputs['Object'])
    step = 0.022
    gx = fm(nt, 'LESS_THAN', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', p[0], p[1]), step)), 0.25)
    gz = fm(nt, 'LESS_THAN', fm(nt, 'FRACT', fm(nt, 'DIVIDE', p[2], step)), 0.25)
    return fm(nt, 'MULTIPLY', fm(nt, 'MAXIMUM', gx, gz), -1.0)


M_FABRIC = M('BagFabric', build=worn(hx('#3A3E42'), hx('#5D6266'), hx('#4E5357'), hx('#5B5A42'), 0.27, 0.35,
                                     edge_thr=0.35, nscale=3.0, seed=6.0, fade_amt=0.6, dirt_amt=0.8),
             bump=weave_bump, bump_strength=0.5)
M_LID = M('BagLid', build=worn(hx('#CBCEC7'), hx('#9DA19A'), hx('#D3CBAE'), MUD, 0.47, 0.50, edge_thr=0.5,
                               nscale=3.0, seed=7.0, fade_amt=0.7, dirt_amt=0.5,
                               peel=dict(thr=0.65, scale=4.0, col=hx('#B3B6AE'))), gloss=0.5, rim=1.0)


def straw_build(nt, g):
    p = texco(nt, ROOT).outputs['Object']
    n1 = maprange(nt, noise(nt, p, 25.0, 1.0), 0.4, 0.6, 0.0, 1.0)
    return mixc(nt, n1, hx('#C9B67C'), hx('#A8935A'))


M_STRAW = M('DryGrass', build=straw_build)


def steel_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, x), fm(nt, 'MULTIPLY', y, y)))
    # заточенная кромка светлее, рыжие пятна ржавчины, три прорези
    c = mixc(nt, maprange(nt, r, 0.262, 0.272, 0.0, 1.0), c, hx('#DDE3E5'))
    rust = maprange(nt, noise(nt, p, 9.0, 2.0, (3.1, 0.2, 0)), 0.55, 0.6, 0.0, 1.0)
    rust = fm(nt, 'MULTIPLY', rust, maprange(nt, r, 0.25, 0.22, 0.0, 1.0))
    c = mixc(nt, fm(nt, 'MULTIPLY', rust, 0.85), c, hx('#8A4B2A'))
    a = fm(nt, 'ARCTAN2', y, x)
    slot = None
    for a0 in (0.3, 0.3 + 2 * math.pi / 3, 0.3 - 2 * math.pi / 3):
        dx = fm(nt, 'SUBTRACT', x, fm(nt, 'MULTIPLY', r, math.cos(a0)))
        ca, sa = math.cos(a0), math.sin(a0)
        perp = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'MULTIPLY', x, -sa), fm(nt, 'MULTIPLY', y, -ca)))
        along = fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, ca), fm(nt, 'MULTIPLY', y, sa))
        s = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', perp, 0.008),
               fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', along, 0.10), fm(nt, 'LESS_THAN', along, 0.19)))
        slot = s if slot is None else fm(nt, 'MAXIMUM', slot, s)
    c = mixc(nt, slot, c, hx('#24262A'))
    smear = fm(nt, 'MULTIPLY', maprange(nt, noise(nt, p, 5.0, 1.0, (7, 1, 0)), 0.56, 0.62, 0.0, 1.0),
               maprange(nt, r, 0.2, 0.26, 0.0, 1.0))
    return mixc(nt, fm(nt, 'MULTIPLY', smear, 0.8), c, hx('#5C7A2A'))


M_STEEL = M('BladeSteel', build=worn(hx('#A9B1B5'), hx('#D8DEE0'), hx('#B5BBBE'), hx('#7A5634'), -1, -1,
                                     edge_thr=0.3, nscale=5.0, dirt_amt=0.0, space=None, extra=steel_extra),
            gloss=1.0)
M_WRAP = M('WrappedGrass', build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 30.0, 1.0), 0.42, 0.6, 0.0, 1.0),
    hx('#5C7B2E'), hx('#93A24A')))
M_TUFT = M('GrassTuft', build=lambda nt, g: mixc(
    nt, maprange(nt, sepxyz(nt, texco(nt, None).outputs['Object'])[2], 0.0, 0.08, 0.0, 1.0),
    hx('#5E7A38'), hx('#B8B46A')))


def chute_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    nzo = sepxyz(nt, texco(nt, None).outputs['Normal'])[2]
    top = fm(nt, 'GREATER_THAN', nzo, 0.5)
    # жёлтый треугольник «Осторожно: нож»: вершина к выбросу
    s3 = math.sqrt(3)
    u, v = fm(nt, 'MULTIPLY', y, -1.0), fm(nt, 'ADD', x, 0.008)

    def tri(k):
        a = fm(nt, 'LESS_THAN', v, 0.026 * k)
        b = fm(nt, 'LESS_THAN', fm(nt, 'ADD', fm(nt, 'MULTIPLY', v, -0.5), fm(nt, 'MULTIPLY', u, s3 / 2)), 0.026 * k)
        d = fm(nt, 'LESS_THAN', fm(nt, 'ADD', fm(nt, 'MULTIPLY', v, -0.5), fm(nt, 'MULTIPLY', u, -s3 / 2)), 0.026 * k)
        return fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', a, b), d)
    outer, inner = tri(1.0), tri(0.72)
    c = mixc(nt, fm(nt, 'MULTIPLY', outer, top), c, hx('#24262A'))
    c = mixc(nt, fm(nt, 'MULTIPLY', inner, top), c, hx('#F2C230'))
    bar = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', fm(nt, 'ABSOLUTE', u), 0.0035),
             fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', v, -0.004), fm(nt, 'LESS_THAN', v, 0.012)))
    dot = fm(nt, 'LESS_THAN', fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', u, u),
                                                fm(nt, 'MULTIPLY', fm(nt, 'ADD', v, 0.010), fm(nt, 'ADD', v, 0.010)))), 0.004)
    return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MAXIMUM', bar, dot), fm(nt, 'MULTIPLY', inner, top)), c, hx('#24262A'))


M_CHUTE = M('Chute', build=worn(hx('#33363A'), hx('#55595C'), hx('#45494C'), hx('#5E5843'), -0.05, 0.0,
                                edge_thr=0.55, nscale=4.0, seed=4.0, fade_amt=0.4, dirt_amt=0.7, space=None,
                                extra=chute_extra), gloss=0.3, rim=1.0)


def sticker_build(nt, g):
    p = texco(nt, None).outputs['Object']
    x, y, z = sepxyz(nt, p)
    c = hx('#D8C39A')
    c = mixc(nt, fm(nt, 'GREATER_THAN', y, 0.014), c, hx('#3D5A6B'))
    lines = None
    for yc, x1 in ((0.002, 0.03), (-0.010, 0.045), (-0.022, 0.01)):
        l = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', y, yc)), 0.0028, 0.0018, 0.0, 1.0),
               fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', x, -0.05), fm(nt, 'LESS_THAN', x, x1)))
        lines = l if lines is None else fm(nt, 'MAXIMUM', lines, l)
    c = mixc(nt, fm(nt, 'MULTIPLY', lines, 0.85), c, hx('#4A4A44'))
    # облезло: бумага слезла пятнами, под ней белый пластик
    pe = maprange(nt, noise(nt, p, 30.0, 2.0, (1.0, 2.0, 0.0)), 0.56, 0.58, 0.0, 1.0)
    c = mixc(nt, pe, c, hx('#E2DED0'))
    dirt = maprange(nt, noise(nt, p, 14.0, 2.0, (5, 1, 0)), 0.5, 0.7, 0.0, 0.5)
    return mixc(nt, dirt, c, hx('#8A8466'))


M_STICKER = M('ServiceSticker', build=sticker_build)


# экран: чёрное стекло со светодиодной матрицей 12×6, рожица — картинка-матрица (1 пиксель = 1 точка)
def face_image(name, rows):
    h, w = len(rows), len(rows[0])
    img = bpy.data.images.new('face_' + name, w, h, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    px = []
    for yy in range(h):
        row = rows[h - 1 - yy]
        for xx in range(w):
            v = 1.0 if row[xx] == '#' else 0.0
            px += [v, v, v, 1.0]
    img.pixels = px
    img.update()
    img.pack()
    return img


FACE_IMG = {k: face_image(k, v) for k, v in F.FACES.items()}


def face_build(nt, g):
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uv = uvn.outputs['UV']
    u, v, _ = sepxyz(nt, uv)
    im = nt.nodes.new('ShaderNodeTexImage'); im.name = 'FACEIMG'
    im.image = FACE_IMG['idle']
    im.interpolation = 'Closest'
    im.extension = 'CLIP'
    nt.links.new(uv, im.inputs['Vector'])
    cell = combxyz(nt, fm(nt, 'FRACT', fm(nt, 'MULTIPLY', u, F.COLS)), fm(nt, 'FRACT', fm(nt, 'MULTIPLY', v, F.ROWS)))
    d = vm(nt, 'LENGTH', vm(nt, 'SUBTRACT', cell, (0.5, 0.5, 0.0)))
    dot = maprange(nt, d, 0.37, 0.33, 0.0, 1.0)
    lit = fm(nt, 'MULTIPLY', S(im, 'Color', True), dot)
    ledc = nt.nodes.new('ShaderNodeRGB'); ledc.name = 'LEDCOL'
    ledc.outputs[0].default_value = (0.55, 0.95, 1.0, 1)
    leds = nt.nodes.new('ShaderNodeValue'); leds.name = 'LEDSTR'
    leds.outputs[0].default_value = 3.0
    nt.links.new(ledc.outputs[0], g.inputs['Emit'])
    nt.links.new(fm(nt, 'MULTIPLY', lit, leds.outputs[0]), g.inputs['EmitStrength'])
    return mixc(nt, fm(nt, 'MULTIPLY', dot, 0.6), hx('#121418'), hx('#262B30'))


M_FACE = M('MowerFace', build=face_build, gloss=0.0)   # без блика: в игре его нет, а он закрывает рожицу
M_FACE['export_as'] = 'MowerFace'


# ---------- шарниры (узлы .glb) ----------
def pivot(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    return geo.empty('pv.' + name, parent or ROOT, loc, rot, props={'export_node': name})


def part(name, bm, mats, pv, node, uvw=1.0, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, wnormal=True, **props):
    pr = {'node': node, 'uvw': uvw}
    pr.update(props)
    return geo.mk_obj(name, bm, mats, pv, loc, rot, smooth=smooth, wnormal=wnormal, props=pr)


PV = {}
PV['Body'] = pivot('Body')
PV['Details'] = pivot('Details')
for nm, W_, sx in (('Wheel_FL', FW, 1), ('Wheel_FR', FW, -1), ('Wheel_RL', RW, 1), ('Wheel_RR', RW, -1)):
    PV[nm] = pivot(nm, (sx * W_['x'], W_['y'], W_['R']))
PV['Blades'] = pivot('Blades', (0, DISC['y'], DISC['z']))
PV['MotorCover'] = pivot('MotorCover', (0, 0.14, 0.27))
PV['Bag'] = pivot('Bag', (0, 0.36, 0.47))
PV['HeadPivot'] = pivot('HeadPivot', (HEAD_PIVOT[0], HEAD_PIVOT[1], 0.0))   # высоту поставим по деке
BODY, DET = PV['Body'], PV['Details']

# ---------- дека, юбка, световая полоса ----------
bm = geo.bm_shell(DW, DL, RPLAN, Z0, Z1, RR, DOME, taper=TAPER, seg=4, rround=3, rtop=4, step=0.07,
                  bands=[BAND], niches=NICHES)
geo.mark_cull_rect(bm, -0.12, 0.12, -0.015, 0.215, zmin=0.2)          # площадка под мотором не видна
deck = part('Deck', bm, [M_DECK, M_LIGHT], BODY, 'Body', uvw=1.25)


def skirt_z(x, y):
    t = max(0.0, min(1.0, (-0.17 - y) / 0.08))
    r = max(0.0, min(1.0, (y - 0.22) / 0.08))
    return 0.035 + (0.064 - 0.035) * t + 0.015 * r   # спереди приподнята — выходит нож; сзади — запас для приседания


bm = geo.bm_band(DW, DL, RPLAN, 0.035, 0.100, out=0.014, thick=0.02, taper=TAPER, seg=4, step=0.07, zb_fn=skirt_z)
geo.push_niches(bm, NICHES, 0.25, 1.0, 2.0)
part('Skirt', bm, M_SKIRT, BODY, 'Body', uvw=0.5, smooth=False)
bpy.context.view_layer.update()


def deck_z(x, y):
    return geo.surface_z(deck, x, y, Z1 + RR)[0]


HZ = deck_z(*HEAD_PIVOT) - 0.004
PV['HeadPivot'].location.z = HZ
# задний клапан выброса в мешок
part('RearFlap', geo.bm_roundbox((0.40, 0.08, 0.13), 0.025, seg=1), M_GRAPH, BODY, 'Body', uvw=0.6, loc=(0, 0.40, 0.20))

# ---------- колёса: шина + белый колпак, ось вращения — локальная X ----------
def wheel_bm(R, w, mirror):
    rr = 0.3 * w
    c45 = 1 - math.cos(math.radians(45))
    prof = [(0.0, -w / 2 + 0.004), (0.5 * R, -w / 2), (R - rr, -w / 2), (R - rr * c45, -w / 2 + rr * c45),
            (R, -w / 2 + rr), (R, w / 2 - rr), (R - rr * c45, w / 2 - rr * c45), (R - rr, w / 2),
            (0.56 * R, w / 2), (0.50 * R, w / 2 + 0.010), (0.12 * R, w / 2 + 0.016), (0.0, w / 2 + 0.012)]
    mats = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1]
    edges = [0, 0, 1, 1, 0, 1, 1, 0, 1, 0, 0]
    bm = geo.bm_lathe(prof, seg=20, axis='X', mats=mats, edges=edges, cap0=False, cap1=False)
    if mirror:
        geo.xform(bm, Matrix.Diagonal((-1, 1, 1, 1)))
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


for nm, W_, sx in (('Wheel_FL', FW, 1), ('Wheel_FR', FW, -1), ('Wheel_RL', RW, 1), ('Wheel_RR', RW, -1)):
    part(nm, wheel_bm(W_['R'], W_['w'], sx < 0), [M_TIRE, M_HUB], PV[nm], nm, uvw=0.7, keep_bottom=1)
    # ось-заглушка от борта к ступице (корпус)
    part('Axle', geo.bm_cyl(0.022, 0.07, 10, 'X'), M_GRAPH, BODY, 'Body', uvw=0.3,
         loc=(sx * (W_['x'] - 0.06), W_['y'], W_['R']))

# ---------- мотор: графитовый блок, сзади наклонная светящаяся решётка (слабое место) ----------
MOTOR_C = Vector((0, 0.10, 0.335))
bm = geo.bm_roundbox((0.28, 0.27, 0.13), 0.035, seg=1)
geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0.135, -0.01), plane_no=(0, 0.7071, 0.7071), clear_outer=True)
bnd = [e for e in bm.edges if e.is_boundary]
bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
geo.mark_edges(bm)
part('Motor', bm, M_GRAPH, BODY, 'Body', uvw=0.9, loc=MOTOR_C)
# решётка лежит на скосе (нормаль назад-вверх под 45°)
GRILLE_C = MOTOR_C + Vector((0, 0.0975, 0.0275)) + Vector((0, 0.7071, 0.7071)) * 0.003   # центр скоса y+z=0.125
GRILLE_ROT = (math.radians(-45), 0, 0)
gb = bmesh.new()
gw, gh = 0.20, 0.075
gb.faces.new([gb.verts.new(v) for v in ((-gw / 2, -gh / 2, 0), (gw / 2, -gh / 2, 0), (gw / 2, gh / 2, 0), (-gw / 2, gh / 2, 0))])
part('Grille', gb, M_LIGHT, BODY, 'Body', loc=GRILLE_C, rot=GRILLE_ROT, smooth=False)
GRM = Matrix.Translation(GRILLE_C) @ Euler(GRILLE_ROT).to_matrix().to_4x4()
for k in range(4):
    yy = -gh / 2 + gh * (k + 0.5) / 4
    bm = geo.bm_roundbox((gw + 0.02, 0.011, 0.012), 0.0)
    geo.xform(bm, GRM @ Matrix.Translation((0, yy, 0.006)))
    part('GrilleSlat', bm, M_BOLT, DET, 'Details', uvw=0.4)
# кожух мотора — акцент линейки (кобальт), отлетает на половине здоровья; шарнир — задний нижний край
bm = geo.bm_roundbox((0.34, 0.25, 0.155), 0.05, cuts=(1, 1, 0))
geo.dome(bm, 0.22, hz=0.0775)
geo.move(bm, (0, -0.125, 0.0775))
part('MotorCover', bm, M_COVER, PV['MotorCover'], 'MotorCover', uvw=1.2, shrink_down=1)
# регулятор: ручка на моторе торчит из кожуха; верх — светящееся кольцо (состояние машины видно со всех сторон)
KNOB_C = (0, 0.02)
prof = [(0.075, 0.39), (0.075, 0.462), (0.071, 0.472), (0.069, 0.474), (0.040, 0.474), (0.038, 0.473), (0.0, 0.470)]
bm = geo.bm_lathe(prof, seg=20, axis='Z', mats=[0, 0, 0, 1, 0, 0], edges=[0, 1, 1, 0, 0, 0], cap0=False)
part('Knob', bm, [M_KNOB, M_LIGHT], BODY, 'Body', uvw=0.6, loc=(KNOB_C[0], KNOB_C[1], 0))
part('KnobGrip', geo.bm_roundbox((0.022, 0.07, 0.02), 0.0), M_RUBBER, DET, 'Details', uvw=0.4,
     loc=(KNOB_C[0], KNOB_C[1], 0.482))

# ---------- голова на шее: экран-лицо — отдельная сетка ----------
HP = PV['HeadPivot']
NECK_H = 0.05
neck = geo.bm_lathe([(0.062, 0.0), (0.05, 0.015), (0.045, 0.025), (0.045, NECK_H + 0.01), (0.0, NECK_H + 0.01)],
                    seg=14, axis='Z', cap0=False)
part('Neck', neck, M_RUBBER, HP, 'Head', uvw=0.5)
SH = (0.46, 0.15, 0.245)
sw, shh, sz = SCREEN['w'], SCREEN['h'], SCREEN['z']
bm = geo.bm_roundbox(SH, 0.03, seg=2, extra=((-sw / 2, sw / 2), None, (sz - shh / 2, sz + shh / 2)))
bm.normal_update()
hole = [f for f in bm.faces if f.normal.y < -0.9 and all(abs(v.co.x) <= sw / 2 + 1e-5 and
                                                          sz - shh / 2 - 1e-5 <= v.co.z <= sz + shh / 2 + 1e-5
                                                          for v in f.verts)]
bmesh.ops.delete(bm, geom=hole, context='FACES')
HEAD_M = Matrix.Translation((0, 0, NECK_H)) @ Matrix.Rotation(HEAD_TILT, 4, 'X') @ Matrix.Translation((0, 0, SH[2] / 2))
geo.xform(bm, HEAD_M)
part('HeadShell', bm, M_HEAD, HP, 'Head', uvw=1.4)
fb = bmesh.new()
uvl = fb.loops.layers.uv.new('UVMap')
yf = -SH[1] / 2 - 0.001
vs = [fb.verts.new(HEAD_M @ Vector(p)) for p in ((-sw / 2, yf, sz - shh / 2), (sw / 2, yf, sz - shh / 2),
                                               (sw / 2, yf, sz + shh / 2), (-sw / 2, yf, sz + shh / 2))]
f = fb.faces.new(vs)
for loop, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    loop[uvl].uv = uv
fb.normal_update()
if f.normal.y > 0:
    f.normal_flip()
part('Face', fb, M_FACE, HP, 'Face', smooth=False)
# антенна: на макушке слева, своя точка поворота у основания (при ЭМИ обвисает)
ANT_LOC = HEAD_M @ Vector((0.165, 0.0, SH[2] / 2 - 0.004))
ANT_ROT = (Matrix.Rotation(HEAD_TILT, 4, 'X') @ Matrix.Rotation(math.radians(12), 4, 'Y')).to_euler()
PV['Antenna'] = pivot('Antenna', ANT_LOC, ANT_ROT, parent=HP)
abm = geo.bm_lathe([(0.026, -0.01), (0.026, 0.012), (0.016, 0.022), (0.016, 0.20), (0.0, 0.20)], seg=12,
                   axis='Z', cap0=True)
geo.merge_into(abm, geo.move(geo.bm_ico(0.032, 2), (0, 0, 0.215)))
part('Antenna', abm, M_RUBBER, PV['Antenna'], 'Antenna', uvw=0.6, shrink_down=1)

# ---------- мешок: графитовая ткань, жёсткая светлая крышка, сухая трава торчит из щели ----------
BAGP = PV['Bag']
BAG = dict(w=0.50, l=0.44, h=0.22)
bm = geo.bm_roundbox((BAG['w'], BAG['l'], BAG['h']), 0.06, seg=2, cuts=(1, 2, 1))
hz_, hl_ = BAG['h'] / 2, BAG['l'] / 2
for v in bm.verts:
    zl = v.co.z / hz_
    if zl < 0:   # дно поднимается к заднему краю
        v.co.z += (v.co.y + hl_) * 0.09 * (-zl)
    bul = max(0.0, 1 - zl * zl)
    v.co.x *= 1 + 0.05 * bul                    # ткань провисает и пучится по бокам
    v.co.y = (v.co.y + hl_) * (1 + 0.025 * bul) - hl_
geo.move(bm, (0, hl_, 0.005 - hz_))
part('BagFabric', bm, M_FABRIC, BAGP, 'Bag', uvw=0.9, shrink_down=1)
# жёсткая крышка на петле спереди; сзади приоткрыта — трава распирает
LID = dict(w=0.44, l=0.40, t=0.04, open=math.radians(8))
bm = geo.bm_roundbox((LID['w'], LID['l'], LID['t']), 0.016, seg=2)
geo.dome(bm, 0.05, hz=LID['t'] / 2)
geo.move(bm, (0, LID['l'] / 2, LID['t'] / 2))
geo.xform(bm, Matrix.Translation((0, 0.025, 0.010)) @ Matrix.Rotation(LID['open'], 4, 'X'))
part('BagLid', bm, M_LID, BAGP, 'Bag', uvw=1.0, shrink_down=1)
LIDM = Matrix.Translation((0, 0.025, 0.010)) @ Matrix.Rotation(LID['open'], 4, 'X')
bm = geo.bm_tube([(-0.10, 0.31, LID['t'] - 0.004), (-0.085, 0.31, LID['t'] + 0.026), (0.085, 0.31, LID['t'] + 0.026),
                  (0.10, 0.31, LID['t'] - 0.004)], 0.012, seg=8)
geo.xform(bm, LIDM)
part('LidHandle', bm, M_RUBBER, BAGP, 'Bag', uvw=0.4)       # ручка крышки — примета травосборника


def add_blade(bm, b, d, side, L, w, sag):
    """Травинка: полоска из 2 сегментов с острым концом, двусторонняя (при отсечении задних граней видна с обеих сторон)."""
    p1 = b + d * L * 0.5 + sag * 0.3
    p2 = b + d * L + sag
    pts = (b - side * w, b + side * w, p1 + side * w * 0.6, p1 - side * w * 0.6, p2)
    for back in (False, True):
        q = [bm.verts.new(p) for p in pts]
        for face in ((q[0], q[1], q[2], q[3]), (q[3], q[2], q[4])):
            bm.faces.new(tuple(reversed(face)) if back else face)


def blade_fan(base, direction, n, length, width, droop, spread, rnd):
    """Клок травы веером в направлении direction (торчит из щели, свисает)."""
    bm = bmesh.new()
    geo.layers(bm)
    up = Vector((0, 0, 1))
    d0 = Vector(direction).normalized()
    for i in range(n):
        ang = (i / max(1, n - 1) - 0.5) * spread + rnd.uniform(-0.2, 0.2)
        d = (Matrix.Rotation(ang, 3, up) @ d0).normalized()
        side = d.cross(up)
        side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
        side = Matrix.Rotation(rnd.uniform(-0.6, 0.6), 3, d) @ side
        b = Vector(base) + side * rnd.uniform(-0.01, 0.01)
        add_blade(bm, b, d, side, length * rnd.uniform(0.7, 1.15), width, -up * droop * rnd.uniform(0.8, 1.3))
    return bm


def tuft(n, length, width, rnd):
    """Кустик травы, растущий из шва: травинки торчат вверх и в стороны."""
    bm = bmesh.new()
    geo.layers(bm)
    for i in range(n):
        az = 2 * math.pi * i / n + rnd.uniform(-0.4, 0.4)
        lean = rnd.uniform(0.25, 0.6)
        d = Vector((math.sin(lean) * math.cos(az), math.sin(lean) * math.sin(az), math.cos(lean)))
        side = Vector((-math.sin(az), math.cos(az), 0))
        out = Vector((math.cos(az), math.sin(az), 0))
        add_blade(bm, Vector((0, 0, 0)), d, side, length * rnd.uniform(0.7, 1.2), width, out * 0.012 - Vector((0, 0, 0.006)))
    return bm


rnd = random.Random(5)
straw = bmesh.new()
# ком сухой травы распирает крышку сзади
sm = geo.bm_roundbox((0.40, 0.10, 0.055), 0.022, seg=1, cuts=(4, 1, 1))
for v in sm.verts:
    v.co += Vector((rnd.uniform(-0.008, 0.008), rnd.uniform(-0.006, 0.012), rnd.uniform(-0.006, 0.01)))
geo.move(sm, (0, 0.395, 0.032))
geo.merge_into(straw, sm)
for x in (-0.15, -0.05, 0.06, 0.16):                         # свисает по задней стенке
    geo.merge_into(straw, blade_fan((x, 0.445, 0.035), (rnd.uniform(-0.2, 0.2), 0.25, -1.0), 4, 0.11, 0.013,
                                    0.0, 0.7, rnd))
for x in (-0.12, 0.0, 0.11):                                 # торчит вверх из щели — видно сверху
    geo.merge_into(straw, blade_fan((x, 0.43, 0.05), (rnd.uniform(-0.3, 0.3), 1.0, 0.7), 3, 0.08, 0.012,
                                    0.01, 0.8, rnd))
for sx in (-1, 1):                                           # из боковой щели у заднего края
    geo.merge_into(straw, blade_fan((sx * 0.20, 0.36, 0.035), (sx * 0.4, 0.2, -1.0), 3, 0.09, 0.012, 0.0, 0.7, rnd))
part('Straw', straw, M_STRAW, BAGP, 'Bag', uvw=0.35, smooth=False, wnormal=False, keep_bottom=1)

# ---------- ручка: опущена до 37°, поперечина шире корпуса — видна при езде от камеры ----------
HB = dict(y0=0.37, z0=0.20, y1=1.02, z1=0.685)
ang = math.degrees(math.atan2(HB['z1'] - HB['z0'], HB['y1'] - HB['y0']))
print('HANDLE ANGLE', round(ang, 1))
part('HandleL', geo.bm_tube([(0.31, HB['y0'], HB['z0']), (0.322, 0.70, 0.447), (0.335, HB['y1'], HB['z1'])], 0.024),
     M_HANDLE, BODY, 'Body', uvw=0.5)
part('HandleR', geo.bm_tube([(-0.31, HB['y0'], HB['z0']), (-0.33, 0.70, 0.425), (-0.335, HB['y1'], HB['z1'])], 0.024),
     M_HANDLE, BODY, 'Body', uvw=0.5)     # правая труба погнута
part('Crossbar', geo.bm_tube([(-0.41, HB['y1'], HB['z1']), (0.41, HB['y1'], HB['z1'])], 0.024, seg=10),
     M_HANDLE, BODY, 'Body', uvw=0.5)
for sx in (-1, 1):
    part('Grip', geo.bm_lathe([(0.0, 0.0), (0.03, 0.002), (0.034, 0.012), (0.034, 0.098), (0.03, 0.108), (0.0, 0.11)],
                              seg=12, axis='X'), M_RUBBER, BODY, 'Body', uvw=0.5,
         loc=(sx * 0.39 + (0 if sx > 0 else -0.11), HB['y1'], HB['z1']))
    part('HandleJoint', geo.bm_ico(0.031, 2), M_HANDLE, BODY, 'Body', uvw=0.3, loc=(sx * 0.335, HB['y1'], HB['z1']),
         wnormal=False)
    part('HandleBracket', geo.bm_roundbox((0.03, 0.09, 0.10), 0.01, seg=1), M_GRAPH, BODY, 'Body', uvw=0.3,
         loc=(sx * 0.315, 0.36, 0.20))
part('HandleKink', geo.bm_ico(0.028, 1), M_HANDLE, BODY, 'Body', uvw=0.2, loc=(-0.33, 0.70, 0.425), wnormal=False)

# ---------- боковой выброс травы (правый борт) ----------
bm = geo.bm_roundbox((0.15, 0.18, 0.10), 0.035, seg=1)
geo.dome(bm, 0.25, hz=0.05)
part('Chute', bm, M_CHUTE, BODY, 'Body', uvw=0.9, loc=(-0.40, -0.03, 0.15), rot=(0, math.radians(-15), math.radians(-12)))

# ---------- нож: зубчатый диск, выступает из-под передней кромки, на зубьях намотана трава ----------
BL = PV['Blades']
pts = []
for i in range(16):
    a0 = i * 22.5
    for da, r in ((0, 0.258), (15, 0.296), (17, 0.300), (19.5, 0.262)):
        a = math.radians(a0 + da)
        pts.append((r * math.cos(a), r * math.sin(a)))
db = bmesh.new()
geo.layers(db)
top = [db.verts.new((x, y, 0.006)) for x, y in pts]
bot = [db.verts.new((x, y, -0.006)) for x, y in pts]
db.faces.new(top)
db.faces.new(list(reversed(bot)))
for i in range(len(pts)):
    j = (i + 1) % len(pts)
    db.faces.new((bot[i], bot[j], top[j], top[i]))
bmesh.ops.recalc_face_normals(db, faces=db.faces[:])
part('Disc', db, M_STEEL, BL, 'Blades', uvw=0.9, smooth=False)
part('DiscHub', geo.bm_lathe([(0.07, 0.0), (0.07, 0.022), (0.06, 0.03), (0.02, 0.03), (0.0, 0.026)], seg=16),
     M_KNOB, BL, 'Blades', uvw=0.4)
wrap = bmesh.new()
for a0, arc in ((-100, 46), (25, 30), (150, 38)):          # −90° — вперёд, в выступающей части
    geo.merge_into(wrap, geo.bm_torus(0.276, 0.017, seg=6, rseg=5, arc=arc, flat=0.75, a0=a0))
    am = math.radians(a0 + arc * 0.6)
    tip = Vector((0.29 * math.cos(am), 0.29 * math.sin(am), 0.0))
    geo.merge_into(wrap, blade_fan(tip, (math.cos(am) - 0.6 * math.sin(am), math.sin(am) + 0.6 * math.cos(am), -0.2),
                                   3, 0.07, 0.008, 0.02, 0.8, rnd))
part('WrappedGrass', wrap, M_WRAP, BL, 'Blades', uvw=0.5, smooth=False, wnormal=False, keep_bottom=1)

# ---------- мелочи: без внутренних линий ----------
for sx in (-1, 1):
    for y in (-0.29, 0.30):
        x = sx * 0.255
        z, nrm = geo.surface_z(deck, x, y)
        rot = Vector((0, 0, 1)).rotation_difference(nrm).to_euler()
        part('Bolt', geo.bm_lathe([(0.022, -0.004), (0.022, 0.006), (0.017, 0.011), (0.0, 0.011)], seg=12),
             M_BOLT, DET, 'Details', uvw=0.4, loc=(x, y, z), rot=rot)
    # рычаг регулировки высоты у заднего колеса
    part('Lever', geo.bm_roundbox((0.026, 0.032, 0.10), 0.0), M_RUBBER, DET, 'Details', uvw=0.4,
         loc=(sx * 0.322, 0.05, 0.255), rot=(math.radians(28), 0, 0))
# облезлая сервисная наклейка на деке слева от мотора (прилегает к куполу)
sb = bmesh.new()
uvs = sb.loops.layers.uv.new('UVMap')
geo.layers(sb)
SW_, SH_ = 0.12, 0.075
shape = [(-SW_ / 2, -SH_ / 2), (SW_ / 2 - 0.03, -SH_ / 2), (SW_ / 2, -SH_ / 2 + 0.02), (SW_ / 2 - 0.012, SH_ / 2 - 0.01),
         (SW_ / 2 - 0.03, SH_ / 2), (-SW_ / 2, SH_ / 2)]
sv = [sb.verts.new((x, y, 0)) for x, y in shape]
sb.faces.new(sv)
bmesh.ops.triangulate(sb, faces=sb.faces[:])
bmesh.ops.subdivide_edges(sb, edges=sb.edges[:], cuts=2, use_grid_fill=True)
st_c, st_a = Vector((0.24, 0.05)), math.radians(84)
for v in sb.verts:
    w = Matrix.Rotation(st_a, 3, 'Z') @ Vector((v.co.x, v.co.y, 0))
    gx, gy = st_c.x + w.x, st_c.y + w.y
    v.co.z = deck_z(gx, gy) + 0.0015
    v.co.x, v.co.y = w.x, w.y
part('Sticker', sb, M_STICKER, DET, 'Details', uvw=2.2, loc=(st_c.x, st_c.y, 0),
     smooth=False, wnormal=False)
# Наклейка рисуется в своих координатах: повернём их обратно, чтобы полосы шли вдоль наклейки
stk = bpy.data.objects['Sticker']
stk.data.transform(Matrix.Rotation(-st_a, 4, 'Z'))
stk.rotation_euler = (0, 0, st_a)
# трава в швах деки
for (x, y), n in (((0.17, 0.19), 7), ((-0.30, 0.32), 6), ((0.30, -0.33), 5)):
    z, nrm = geo.surface_z(deck, x, y)
    part('Tuft', tuft(n, 0.075, 0.007, rnd), M_TUFT, DET, 'Details', uvw=0.35, loc=(x, y, z - 0.004), smooth=False,
         wnormal=False, keep_bottom=1)

# ---------- пустышки для игры ----------
EMPTIES = {
    'RearAxle': AXLE,                                         # ось приседания перед рывком
    'Sparks': Vector((0, -0.48, 0.035)),                      # искры из-под передней кромки
    'Smoke': MOTOR_C + Vector((0, 0.10, 0.07)),               # дым из мотора
    'ChuteOut': Vector((-0.49, 0.0, 0.11)),                   # выброс травы
    'SearchPoint': Vector((0, 0.86, 0.40)),                   # обыск остова — сзади, у мешка
    'WeakSpot': GRILLE_C.copy(),                              # светящаяся решётка мотора
}
for nm, loc in EMPTIES.items():
    geo.empty('pv.' + nm, ROOT, loc, props={'export_empty': nm})

# ---------- состав модели ----------
def desc(o):
    for c in o.children:
        yield c
        yield from desc(c)


MOWER_MESHES = [o for o in desc(ROOT) if o.type == 'MESH']
DETAILS = [o for o in MOWER_MESHES if o.get('node') == 'Details']
print('MOWER PARTS', len(MOWER_MESHES), 'TRIS', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in MOWER_MESHES))

# ночной свет экрана на земле перед мордой (только превью)
gd = bpy.data.lights.new('FaceGlow', 'POINT')
gd.color = (1.0, 0.12, 0.22)
gd.energy = 0.0
gd.use_shadow = False
gl = bpy.data.objects.new('FaceGlow', gd)
sc.collection.objects.link(gl)
gl.parent = HP
gl.location = HEAD_M @ Vector((0, -0.25, -0.05))
P.add_night_light(gd, 6.0)

# ---------- сцена превью ----------
P.make_ground()
HERO_LOC = Vector((1.45, 0.95, 0))
P.make_hero(HERO_LOC, (0, 0, 0))
P.setup_outline([([o for o in MOWER_MESHES if o not in DETAILS], 1, True), (DETAILS, 1, False),
                 (list(desc(P.ST['hero'])), 2, True)])

REST = {o.name: o.matrix_basis.copy() for o in [ROOT] + list(desc(ROOT))}
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'mower.blend'))
print('SAVED BLEND')


# ---------- позы ----------
DAY_LED, NIGHT_LED = (0.55, 0.95, 1.0, 1), (1.0, 0.10, 0.22, 1)


def set_face(name):
    M_FACE.node_tree.nodes['FACEIMG'].image = FACE_IMG[name]


def set_leds(color, strength_light, strength_face=3.0):
    toon.set_light(M_LIGHT, color, strength_light)
    toon.set_light(M_FACE, color, strength_face)


def pose_reset(heading=28.0, night=False):
    for o in [ROOT] + list(desc(ROOT)):
        if o.name in REST:
            o.matrix_basis = REST[o.name].copy()
        if o.type == 'MESH':
            o.hide_render = False
    ROOT.rotation_euler = (0, 0, math.radians(heading))
    set_face('idle')
    set_leds(NIGHT_LED if night else DAY_LED, 2.5)
    P.set_mode(night)
    bpy.context.view_layer.update()


def pose_squat(deg=12.0):
    """Подготовка к рывку: приседает на задние колёса вокруг RearAxle, злая рожица, огни ярче."""
    base = ROOT.matrix_world.copy()
    ROOT.matrix_world = base @ Matrix.Translation(AXLE) @ Matrix.Rotation(math.radians(-deg), 4, 'X') @ Matrix.Translation(-AXLE)
    set_face('angry')
    set_leds(DAY_LED, 5.0, 4.5)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    low = {}
    for o in MOWER_MESHES:
        if o.hide_render:
            continue
        ev = o.evaluated_get(dg)
        mw = ev.matrix_world
        zmin = min((mw @ v.co).z for v in ev.data.vertices)
        node = o.get('node')
        low[node] = min(low.get(node, 9), zmin)
    print('SQUAT', deg, 'min z by node:', {k: round(v, 3) for k, v in sorted(low.items())})
    return low


def pose_off():
    """Остов: кожух и мешок отвалились, лицо погасло, голова поникла, антенна обвисла."""
    for o in MOWER_MESHES:
        if o.get('node') in ('MotorCover', 'Bag'):
            o.hide_render = True
    set_face('off')
    set_leds(DAY_LED, 0.0, 0.0)
    PV['HeadPivot'].rotation_euler = (math.radians(20), 0, math.radians(-14))
    PV['Antenna'].rotation_euler = (Euler(ANT_ROT).to_matrix() @ Matrix.Rotation(math.radians(75), 3, 'Y')).to_euler()
    bpy.context.view_layer.update()


def pose_emp():
    set_face('emp')
    set_leds(DAY_LED, 0.0, 3.0)
    PV['Antenna'].rotation_euler = (Euler(ANT_ROT).to_matrix() @ Matrix.Rotation(math.radians(70), 3, 'Y')).to_euler()
    bpy.context.view_layer.update()


def want(k):
    return not args or k in args


def path(n):
    return os.path.join(OUT, n + '.png')


def crop_around(src, dst, pts, pad=40, scale=3):
    px = [P.to_pixels(p) for p in pts]
    x0 = max(0, min(p[0] for p in px) - pad); x1 = min(1920, max(p[0] for p in px) + pad)
    y0 = max(0, min(p[1] for p in px) - pad); y1 = min(1080, max(p[1] for p in px) + pad)
    P.crop(src, dst, (x0, y0, x1, y1), scale)
    print('CROP', dst, 'size px', x1 - x0, y1 - y0)


def bbox_pts(m=ROOT):
    mw = m.matrix_world
    return [mw @ Vector((x, y, z)) for x in (-0.52, 0.52) for y in (-0.55, 1.1) for z in (0.0, 0.9)]


CLOSE_T = Vector((0.05, 0.25, 0.32))
if want('closeup'):
    pose_reset(28)
    P.frame(3.8, CLOSE_T)
    P.render(path('01_closeup_day'))
if want('day8'):
    pose_reset(28)
    P.frame(8.0, (0.5, 0.6, 0))
    P.render(path('02_8m_day'))
if want('night8'):
    pose_reset(28, night=True)
    P.frame(8.0, (0.5, 0.6, 0))
    P.render(path('03_8m_night'))
    pose_reset(28)
for key, night, nm in (('day20', False, '04_20m_day'), ('night20', True, '05_20m_night')):
    if want(key):
        pose_reset(28, night=night)
        P.frame(20.0, (0.6, 0.8, 0))
        P.render(path(nm))
        crop_around(path(nm), path(nm + '_crop_x3'), bbox_pts() + [HERO_LOC + Vector((0.3, 0.3, 1.8))], pad=24, scale=3)
        pose_reset(28)
if want('closeup_night'):
    pose_reset(28, night=True)
    P.frame(3.8, CLOSE_T)
    P.render(path('06_closeup_night'))
    pose_reset(28)
if want('sil'):
    pose_reset(28)
    P.frame(3.8, CLOSE_T)
    P.silhouette(True, keep=MOWER_MESHES)
    P.render(path('07_silhouette'))
    P.silhouette(False)


def clone_hierarchy(root):
    mp = {}
    for o in [root] + list(desc(root)):
        c = o.copy()
        for col in o.users_collection:
            col.objects.link(c)
        mp[o] = c
    for o, c in mp.items():
        if o.parent in mp:
            c.parent = mp[o.parent]
            c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    return mp


if want('dirs'):
    # 8 направлений движения с 20 м одной картинкой: 0° — едет на камеру, 180° — от камеры
    pose_reset(0)
    clones = []
    heads = [0, 45, 90, 135, 180, 225, 270, 315]
    for i, hd in enumerate(heads):
        r, cidx = divmod(i, 4)
        mp = clone_hierarchy(ROOT)
        c = mp[ROOT]
        c.matrix_basis = Matrix.Translation((-3.9 + cidx * 2.6, 1.9 - r * 3.4, 0)) @ Matrix.Rotation(math.radians(hd), 4, 'Z')
        clones.append(mp)
    ROOT.location = (200, 200, 0)
    hero = P.ST['hero']
    hero_rest = hero.matrix_basis.copy()
    hero.location = (5.6, 0.2, 0)
    bpy.context.view_layer.update()
    P.frame(20.0, (0.6, 0.4, 0))
    P.render(path('08_dirs20_day'))
    region = [Vector((-5.0, -2.6, 0)), Vector((6.3, -2.6, 0)), Vector((-5.0, 3.4, 0.9)), Vector((6.3, 3.4, 1.9))]
    crop_around(path('08_dirs20_day'), path('08_dirs20_day_x2'), region, pad=10, scale=2)
    keep = [o for mp in clones for o in mp.values() if o.type == 'MESH'] + [o for o in desc(hero) if o.type == 'MESH']
    P.silhouette(True, keep=keep)
    P.render(path('09_dirs20_sil'))
    P.silhouette(False)
    crop_around(path('09_dirs20_sil'), path('09_dirs20_sil_x2'), region, pad=10, scale=2)
    for mp in clones:
        for c in mp.values():
            bpy.data.objects.remove(c, do_unlink=True)
    hero.matrix_basis = hero_rest
    pose_reset(28)

SIDE_CAM = (Vector((0.25, -3.7, 0.42)), Vector((0.25, 0.0, 0.36)))
if want('side'):
    pose_reset(-90)
    P.look_at(*SIDE_CAM, fov_deg=30)
    P.render(path('10_side_ground'))
if want('rear'):
    pose_reset(205)
    P.frame(3.8, (0.0, 0.0, 0.32))
    P.render(path('11_rear'))
    pose_reset(180)
    P.frame(8.0, (0.4, 0.5, 0))
    P.render(path('11b_rear_8m'))
if want('squat'):
    pose_reset(-90)
    low = pose_squat(12.0)
    P.look_at(*SIDE_CAM, fov_deg=30)
    P.render(path('12_squat12_side'))
    pose_reset(28)
    pose_squat(12.0)
    P.frame(3.8, CLOSE_T)
    P.render(path('13_squat12_game'))
if want('off'):
    pose_reset(28)
    pose_off()
    P.frame(3.8, CLOSE_T)
    P.render(path('14_off'))
    pose_reset(205)
    pose_off()
    P.frame(3.8, (0.0, 0.0, 0.32))
    P.render(path('14b_off_rear'))
if want('emp'):
    pose_reset(28)
    pose_emp()
    P.frame(3.8, CLOSE_T)
    P.render(path('15_emp'))
if want('front'):
    pose_reset(0)
    P.look_at((0.0, -2.7, 0.75), (0.0, 0.0, 0.25), fov_deg=30)
    P.render(path('17_front_low'))
if want('faces'):
    tiles = []
    for nm in ('idle', 'notice', 'angry', 'emp', 'off'):
        pose_reset(0)
        set_face(nm)
        hw = PV['HeadPivot'].matrix_world @ HEAD_M @ Vector((0, 0, 0))
        nrm = (PV['HeadPivot'].matrix_world.to_3x3() @ HEAD_M.to_3x3() @ Vector((0, -1, 0))).normalized()
        P.look_at(hw + nrm * 1.25 + Vector((0, 0, 0.05)), hw, fov_deg=30)
        p_ = path('16_face_' + nm)
        P.render(p_, res=(960, 540))
        tiles.append(p_)
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    P.montage(tiles, 3, path('16_faces_sheet'))
    pose_reset(28)
print('BUILD DONE')

# Робот-газонокосильщик (окраина, бытовая машина корпорации Опекуна, износ «Заброшенное»)
# и его остов для убежища (mower_wreck: та же модель, износ «Руина», зарос травой и вьюном).
# Строит модель и сцену превью, сохраняет .blend, рендерит кадры для проверки.
#
# Запуск:
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b --factory-startup --python art/source/mower/build_mower.py --python-exit-code 1 -- [кадры]
#   "$B" -b art/source/mower/mower.blend --python art/source/mower/export_mower.py --python-exit-code 1
#   "$B" -b --factory-startup --python art/source/mower/check_mower.py --python-exit-code 1
# Остов: те же команды с флагом wreck (сохраняет mower_wreck.blend, выгрузка — art/export/mower_wreck.glb):
#   "$B" -b --factory-startup --python art/source/mower/build_mower.py --python-exit-code 1 -- wreck [кадры]
#   "$B" -b art/source/mower/mower_wreck.blend --python art/source/mower/export_mower.py --python-exit-code 1
# Кадры косилки (по умолчанию все): closeup day8 night8 day20 night20 closeup_night sil dirs side rear squat off
#   emp faces front yaw bw search clear
# Кадры остова: wclose w8 wnight w20 wsil wstage2 wside
# Куда рендерить: переменная MOWER_RENDERS (по умолчанию временная папка сборщика).
#
# Приметы настоящей газонокосилки: дека с колёсами по углам (задние крупнее), мотор сверху под кожухом,
# мешок для травы сзади, ручка-рама, боковой выброс. Признаки робота: голова с экраном-рожицей,
# световая полоса по плечу деки, светящееся кольцо регулятора, антенна. Запоминающаяся деталь — зубчатый нож,
# выступающий из-под передней кромки, с намотанной травой, и подтёки сока по кромке.
# Слабое место — горячая решётка мотора сзади и на боках (подходят сбоку).
# Размеры — игровые (метры, рост героя 1,75 м): ширина 1,0 м по поперечине ручки, длина 1,6 м.
# Оси: перёд косилки — −Y, левый борт — +X, верх — +Z. Корень — на земле под центром деки.
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'faces', 'check_mower')]:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, geo, preview as P
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, texco, world_normal, combxyz, vm, put, S, band
from lib.toon import toon_mat, worn
import faces as F
import check_mower as CHK

OUT = os.environ.get('MOWER_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/mower-v3')
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
WRECK = 'wreck' in args
args = [a for a in args if a != 'wreck']
random.seed(11)


def rv(normal, ruin):
    """Значение для косилки или для остова («Руина»)."""
    return ruin if WRECK else normal


sc = P.setup_scene((1920, 1080), 32)
sc['variant'] = 'wreck' if WRECK else 'mower'
ROOT = geo.empty('pv.Mower', size=0.3)
# остов стоит перекошенным (нет переднего левого колеса) — наклон даёт промежуточный узел, корень остаётся на земле
BASE = geo.empty('pv.Tilt', ROOT, size=0.2) if WRECK else ROOT
toon.set_space(BASE)          # узоры износа — в координатах корпуса (у остова — вместе с перекосом), не детали

# ---------- размеры ----------
DW, DL = 0.70, 0.78            # дека: ширина, длина
Z0, Z1, RR, DOME = 0.075, 0.215, 0.045, 0.03
RPLAN, TAPER = 0.11, 0.08
SEG, STEP = 4, 0.07
STRIP_A = (25.0, 75.0)         # световая полоса — на скруглении плеча деки (градусы от стенки к верху)
RW = dict(R=0.165, w=0.09, x=0.385, y=0.255)    # задние колёса
FW = dict(R=0.125, w=0.075, x=0.38, y=-0.255)   # передние колёса
NICHES = [(RW['y'], 0.20, 0.04, 1), (RW['y'], 0.20, 0.04, -1), (FW['y'], 0.16, 0.04, 1), (FW['y'], 0.16, 0.04, -1)]
DISC = dict(y=-0.22, z=0.046, R=0.314)          # нож: зубья выступают из-под кромки на 0.13 м
# голова: ось поворота спереди, всё, что выше её низа, — дальше радиуса заметания (≈0.25 м)
HEAD_PIVOT = (0.0, -0.285)
NECK_H = 0.075
SH = (0.42, 0.15, 0.245)       # корпус головы: ширина, толщина, высота
HEAD_SHIFT = 0.02              # голова сдвинута вперёд от оси шеи
HEAD_CUT = 0.125               # верх головы сзади срезан вертикально (меньше радиус заметания)
SCREEN = dict(w=0.36, h=0.18, z=0.0)
HEAD_TILT = math.radians(-30)
# мотор и кожух сдвинуты назад: передний край кожуха — в 0.27 м за осью головы
MOTOR_C, MOTOR = Vector((0, 0.105, 0.335)), (0.30, 0.22, 0.13)        # мотор под кожухом
RAD_C, RAD = Vector((0, 0.2725, 0.34)), (0.40, 0.125, 0.14)            # радиатор за кожухом, шире него
COVER = dict(y0=-0.015, y1=0.215, w=0.34, h=0.155, z0=0.27)
KNOB_C = (0.0, 0.095)
BAG_Y = 0.38
AXLE = Vector((0, RW['y'], RW['R']))


def M(name, **kw):
    return toon_mat(name, **kw)


# стиль «фактуры» (направление D, 2026-12-06): пластик корпуса — plastic_ivory, графит — plastic_graphite, шины и
# резина — rubber_black, нож и болты — steel_dull; фактура перекрашена в наш цвет детали, а наш износ (выгорание,
# облезлая краска, трещины, грязь, сок, мох, ржавчина) переносится отношением к базе; сок, мох и акцент — как есть
from lib import look, look_s2
look_s2.install()


def _pl(base, tile='plastic_ivory', sat=0.3, width=0.8, k=1.0, **kw):
    d = dict(kind='gen', tile=tile, width=width, sat=sat, base=base, k=k, keep=(0.06, 0.06), cav=0.45, edge=0.2,
             bump=0.5, cav_d=0.015, edge_r=0.004)
    d.update(kw)
    return d


look.set_model({
    'Deck': _pl('#ECEDE7'), 'Head': _pl('#ECEDE7', seed=0.3), 'Hub': _pl('#E6E7E1', width=0.3),
    'BagLid': _pl('#CBCEC7', seed=0.6),
    'Accent': _pl('#2F6FD0' if not WRECK else '#5A83BF', sat=0.0, width=0.5, keep=None),
    'Graphite': _pl('#3A3D41', 'plastic_graphite', sat=0.5), 'Skirt': _pl('#34373A', 'plastic_graphite', sat=0.5),
    'Handle': _pl('#2F3236', 'plastic_graphite', sat=0.5, width=0.5), 'Knob': _pl('#2F3236', 'plastic_graphite'),
    'Chute': _pl('#33363A', 'plastic_graphite', sat=0.5),
    'BagFabric': _pl('#3A3E42', 'rubber_black', sat=0.3, width=0.5),
    'Tire': _pl('#303336', 'rubber_black', sat=0.3, width=0.35), 'Rubber': _pl('#2F3236', 'rubber_black', sat=0.3),
    'BladeSteel': _pl('#5E666B' if not WRECK else '#5A5550', 'steel_dull', sat=0.4, width=0.4, edge=0.4),
    'Bolt': _pl('#2E3034', 'steel_dull', sat=0.4, width=0.2),
})


# ---------- материалы ----------
WHITE, UNDER, YELLOWED, MUD = hx('#ECEDE7'), hx('#A9ADA5'), hx('#E3D6B2'), hx('#5E6146')
if WRECK:   # пластик выгорел и пожелтел насквозь, грязь темнее
    WHITE, YELLOWED, MUD = hx('#E0D9C4'), hx('#CDB984'), hx('#4E4937')
MOSS, MOSS2 = hx('#66733A'), hx('#8A9448')
PEEL = hx('#D9D6CB')            # облезлая краска: светлее полутени и теплее — не читается тенью
SOOT, RUST = hx('#3A322A'), hx('#7E4A2A')
LED_DAY, LED_NIGHT = (0.55, 0.95, 1.0, 1), (1.0, 0.03, 0.07, 1)    # как в игре (линейные)
VENT_WARM = (1.0, 0.45, 0.12, 1)                                    # превью: горячий мотор; цвет задаёт игра


def rim_mask(hxm, hym, w):
    """Пятна облезлой краски — только у краёв и на углах (где бьётся), не посреди панели."""
    def f(nt, p):
        x, y, z = sepxyz(nt, p)
        mx = maprange(nt, fm(nt, 'ABSOLUTE', x), hxm - w, hxm, 0.0, 1.0)
        my = maprange(nt, fm(nt, 'ABSOLUTE', y), hym - w, hym, 0.0, 1.0)
        return fm(nt, 'MAXIMUM', mx, my)
    return f


def ruin(extra=None, soot=0.0, moss=0.0, rust=0.0):
    """Ступень «Руина» поверх обычного износа: копоть (мотор горел), мох пятнами сверху, ржавые подтёки."""
    def f(nt, p, n, c):
        if extra:
            c = extra(nt, p, n, c)
        if not WRECK:
            return c
        nz = sepxyz(nt, world_normal(nt))[2]
        if soot:
            d = vm(nt, 'LENGTH', vm(nt, 'SUBTRACT', p, tuple(RAD_C + Vector((-0.05, 0.0, -0.06)))))
            sn = noise(nt, p, 3.2, 2.0, (21.0, 3.0, 1.0))
            sm = maprange(nt, fm(nt, 'ADD', d, fm(nt, 'MULTIPLY', sn, -0.30)), 0.10, 0.115, 1.0, 0.0)
            c = mixc(nt, fm(nt, 'MULTIPLY', sm, soot), c, SOOT)
        if moss:
            mn = noise(nt, p, 4.0, 2.0, (5.0, 17.0, 2.0))
            mm = fm(nt, 'MULTIPLY', maprange(nt, mn, 0.555, 0.575, 0.0, 1.0), maprange(nt, nz, 0.45, 0.8, 0.0, 1.0))
            mcol = mixc(nt, maprange(nt, noise(nt, p, 15.0, 1.0, (3, 1, 0)), 0.4, 0.6, 0.0, 1.0), MOSS, MOSS2)
            c = mixc(nt, fm(nt, 'MULTIPLY', mm, moss), c, mcol)
        if rust:
            rn = noise(nt, p, 5.0, 2.0, (9.0, 2.0, 4.0), stretch=(1.0, 1.0, 0.25))
            c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, rn, 0.50, 0.53, 0.0, 1.0), rust), c, RUST)
        return c
    return f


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
    brk = maprange(nt, noise(nt, p, 9.0, 2.0, (4.0, 1.0, 2.0)), rv(0.40, 0.30), rv(0.48, 0.38), 0.0, 1.0)
    mcol = mixc(nt, maprange(nt, noise(nt, p, 18.0, 1.0), 0.4, 0.6, 0.0, 1.0), MOSS, MOSS2)
    c = mixc(nt, fm(nt, 'MULTIPLY', seam, brk), c, mcol)
    ax, ay = fm(nt, 'ABSOLUTE', x), fm(nt, 'ABSOLUTE', y)
    niche = fm(nt, 'MULTIPLY', maprange(nt, ax, 0.26, 0.31, 0.0, 1.0),
               maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', ay, 0.255)), 0.13, 0.07, 0.0, 1.0))
    niche = fm(nt, 'MULTIPLY', niche, maprange(nt, z, 0.20, 0.15, 0.0, 1.0))
    brk2 = maprange(nt, noise(nt, p, 6.0, 2.0, (1.0, 7.0, 3.0)), 0.44, 0.52, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', niche, brk2), c, mcol)
    # сок по передней стенке: потёк с верхней кромки (под полосой) — 3 подтёка разной длины, сужаются книзу,
    # на конце капля; вокруг брызги — на стенке, на плече и на верхней кромке деки
    front = maprange(nt, y, -0.355, -0.375, 0.0, 1.0)
    ZT = 0.214                                                   # верх стенки (дальше скругление плеча)
    jm = 0.0
    for i, (xi, L, w0) in enumerate(((-0.13, 0.072, 0.015), (0.035, 0.118, 0.019), (0.165, 0.048, 0.013))):
        d = fm(nt, 'SUBTRACT', ZT, z)                            # глубина от верха стенки
        t = fm(nt, 'DIVIDE', d, L)
        hw = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', 1.0, fm(nt, 'MULTIPLY', t, 0.78)), w0)
        wob = fm(nt, 'MULTIPLY', fm(nt, 'SINE', fm(nt, 'ADD', fm(nt, 'MULTIPLY', z, 95.0), i * 2.1)), 0.0025)
        dx = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'SUBTRACT', x, xi), wob))
        core = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'SUBTRACT', dx, hw), 0.0008, -0.0008, 0.0, 1.0),
                  fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', d, -0.010), fm(nt, 'LESS_THAN', t, 1.0)))
        tip = vm(nt, 'LENGTH', combxyz(nt, dx, fm(nt, 'SUBTRACT', z, ZT - L), 0.0))
        rt = w0 * 0.42
        core = fm(nt, 'MAXIMUM', core, maprange(nt, tip, rt + 0.0008, rt - 0.0008, 0.0, 1.0))
        # у истока подтёк расширяется плавной «шапкой» (как натёк с кромки)
        cw = w0 * 2.4
        q = fm(nt, 'DIVIDE', dx, cw)
        capz = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', 1.0, fm(nt, 'MULTIPLY', q, q)), 0.016)
        cap = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', d, capz), fm(nt, 'GREATER_THAN', d, -0.010))
        cap = fm(nt, 'MULTIPLY', cap, fm(nt, 'LESS_THAN', q, 1.0))
        core = fm(nt, 'MAXIMUM', core, cap)
        jm = core if i == 0 else fm(nt, 'MAXIMUM', jm, core)
    jm = fm(nt, 'MULTIPLY', jm, front)
    # брызги: капли двух размеров по ячейкам Вороного, редкие, только в передней зоне сверху
    zone = fm(nt, 'MULTIPLY', maprange(nt, y, -0.27, -0.33, 0.0, 1.0), maprange(nt, z, 0.15, 0.19, 0.0, 1.0))
    zone = fm(nt, 'MULTIPLY', zone, maprange(nt, ax, 0.27, 0.22, 0.0, 1.0))
    for sc_, keep, r0, r1, off in ((62.0, 0.70, 0.10, 0.30, (0.3, 0.1, 0.7)), (30.0, 0.86, 0.12, 0.26, (1.7, 2.3, 0.2))):
        vo = nt.nodes.new('ShaderNodeTexVoronoi')
        mp = nt.nodes.new('ShaderNodeMapping')
        put(nt, mp.inputs['Vector'], p)
        mp.inputs['Location'].default_value = off
        put(nt, vo.inputs['Vector'], mp.outputs[0])
        vo.inputs['Scale'].default_value = sc_
        rnd_ = sepxyz(nt, vo.outputs['Color'])
        rad = fm(nt, 'ADD', r0, fm(nt, 'MULTIPLY', rnd_[0], r1 - r0))
        dot = fm(nt, 'LESS_THAN', vo.outputs['Distance'], rad)
        dot = fm(nt, 'MULTIPLY', dot, fm(nt, 'GREATER_THAN', rnd_[1], keep))
        jm = fm(nt, 'MAXIMUM', jm, fm(nt, 'MULTIPLY', dot, zone))
    jm = fm(nt, 'MULTIPLY', jm, fm(nt, 'LESS_THAN', ax, 0.30))
    jcol = mixc(nt, maprange(nt, noise(nt, p, 20.0, 1.0, (2, 2, 2)), 0.4, 0.62, 0.0, 1.0),
                rv(hx('#62802C'), hx('#6A5634')), rv(hx('#475F24'), hx('#4F4129')))   # у остова сок засох: буро-оливковый, теплее мха
    return mixc(nt, fm(nt, 'MULTIPLY', jm, 0.92), c, jcol)


M_DECK = M('Deck', build=worn(WHITE, UNDER, YELLOWED, MUD, 0.07, 0.15, edge_thr=0.5, nscale=2.0, seed=1.3,
                              fade_amt=rv(0.6, 0.85), dirt_amt=0.9,
                              peel=dict(thr=rv(0.72, 0.62), scale=2.4, soft=0.004, rim=0.0, col=PEEL,
                                        mask=rim_mask(0.30, 0.35, rv(0.07, 0.16))),
                              cracks=dict(scale=4.0, width=rv(0.012, 0.016), region=rv(0.67, 0.52)),
                              moss=dict(dist=rv(0.025, 0.04), zmin=0.16, brk=rv(0.46, 0.40)),
                              extra=ruin(deck_extra, soot=0.9, moss=0.9)),
           gloss=rv(0.5, 0.2), rim=1.0,
           bump=lambda nt: fm(nt, 'MULTIPLY', seams_mask(nt, texco(nt, ROOT).outputs['Object']), -1.0))
M_SKIRT = M('Skirt', build=worn(hx('#34373A'), hx('#4A4D4F'), hx('#45484A'), hx('#5E5843'), 0.03, 0.09,
                                edge_thr=0.62, nscale=3.0, seed=2.0, fade_amt=0.5,
                                moss=dict(dist=0.02, amt=rv(0.5, 0.9), brk=rv(0.5, 0.42)), extra=ruin(moss=0.7)))
if WRECK:   # остов: свет погас насовсем — тусклый треснувший рассеиватель и закопчённая решётка, всё в атласе
    M_LIGHT = M('LightDead', build=worn(hx('#4A4F55'), hx('#6A6F74'), hx('#5A5F64'), MUD, -1, -1, edge_thr=0.5,
                                        nscale=5.0, cracks=dict(scale=9.0, width=0.02, region=0.3, col=hx('#2A2D31'))),
                gloss=0.6)
    M_VENT = M('VentDead', build=worn(hx('#3B3833'), hx('#5A544C'), hx('#45413B'), MUD, -1, -1, edge_thr=0.5,
                                      nscale=5.0, extra=ruin(soot=0.6)), gloss=0.2)
else:
    M_LIGHT = toon.light_mat('MowerLight', base='#3A3E44')
    M_LIGHT['export_as'] = 'MowerLight'
    M_VENT = toon.light_mat('MowerVent', base='#3A3E44', color=VENT_WARM, strength=2.5)
    M_VENT['export_as'] = 'MowerVent'
M_GRAPH = M('Graphite', build=worn(hx('#3A3D41'), hx('#5A5E62'), hx('#4A4E52'), hx('#5E5843'), 0.27, 0.31,
                                   edge_thr=0.55, nscale=3.0, seed=5.0, fade_amt=rv(0.5, 0.8),
                                   moss=dict(dist=0.025, amt=rv(0.6, 0.9), brk=0.5), extra=ruin(soot=0.8, rust=0.25)),
            gloss=rv(0.3, 0.1), rim=1.0)
M_BOLT = M('Bolt', build=worn(hx('#2E3034'), hx('#8A4B2A'), hx('#3E4144'), hx('#5E5843'), -1, -1,
                              edge_thr=rv(0.45, 0.3), nscale=8.0, dirt_amt=0.0, extra=ruin(rust=0.8)), gloss=0.4)
M_RUBBER = M('Rubber', build=worn(hx('#2F3236'), hx('#45494C'), hx('#43474A'), hx('#5E5843'), 0.0, 0.1,
                                  edge_thr=0.65, nscale=3.0, seed=2.5, fade_amt=rv(0.6, 0.9), dirt_amt=0.5))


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
                              nscale=3.0, seed=3.3, fade_amt=rv(0.35, 0.7), dirt_amt=0.0, space=None, extra=tire_extra),
           bump=tire_bump, bump_strength=0.8)
M_HUB = M('Hub', build=worn(hx('#E6E7E1'), UNDER, hx('#D8CCA8'), MUD, -0.2, -0.05, edge_thr=0.5, nscale=6.0,
                            seed=6.0, fade_amt=0.6, dirt_amt=0.6, space=None, extra=ruin(rust=0.6)), gloss=0.4, rim=1.0)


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
    y0c = COVER['y0'] + 0.05
    for zc, y0, y1 in ((0.352, y0c, y0c + 0.12), (0.338, y0c, y0c + 0.08), (0.324, y0c, y0c + 0.10)):
        l = fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, zc)), 0.0032, 0.002, 0.0, 1.0),
               fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', y, y0), fm(nt, 'LESS_THAN', y, y1)))
        lines = l if lines is None else fm(nt, 'MAXIMUM', lines, l)
    return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', lines, side), 0.8), c, hx('#DDE3EA'))


def cover_bump(nt):
    p = texco(nt, ROOT).outputs['Object']
    x, y, z = sepxyz(nt, p)
    s = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', z, 0.30)), 0.0, 0.005, 1.0, 0.0)
    return fm(nt, 'MULTIPLY', s, -1.0)


M_COVER = M('Accent', build=worn(rv(hx('#2F6FD0'), hx('#5A83BF')), hx('#9DB6DE'), rv(hx('#5B8FD4'), hx('#8FA9C9')),
                                 hx('#4A4A3A'), 0.27, 0.305, edge_thr=0.52, nscale=2.5, seed=8.0, fade_amt=rv(0.6, 0.85),
                                 peel=dict(thr=rv(0.63, 0.55), scale=3.2, col=hx('#C5CED8')),
                                 extra=ruin(cover_extra, soot=0.8, moss=0.6)),
            gloss=rv(0.6, 0.2), rim=1.0, bump=cover_bump)
M_KNOB = M('Knob', build=worn(hx('#2F3236'), hx('#55595D'), hx('#3E4246'), MUD, -1, -1, edge_thr=0.5,
                              nscale=4.0, dirt_amt=0.0), gloss=0.4)
# голова: макушка выгорела до жёлтого; облезлые пятна — светлые и тёплые, только по краям
M_HEAD = M('Head', build=worn(WHITE, UNDER, hx('#DCC793'), MUD, 0.29, 0.34, edge_thr=0.5, nscale=2.6, seed=2.2,
                              fade_amt=0.95, dirt_amt=0.6,
                              peel=dict(thr=rv(0.70, 0.60), scale=3.0, soft=0.004, rim=0.0, col=hx('#DED8C8'),
                                        mask=rim_mask(0.205, 9.0, 0.06)),
                              cracks=dict(scale=5.0, width=0.012, region=rv(0.69, 0.55)),
                              extra=ruin(moss=0.5)),
           gloss=rv(0.5, 0.2), rim=1.0)


def handle_extra(nt, p, n, c):
    r = maprange(nt, noise(nt, p, 6.0, 2.0, (3.1, 0.2, 0)), rv(0.60, 0.52), rv(0.64, 0.55), 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', r, rv(0.7, 0.85)), c, rv(hx('#8A4B2A'), hx('#74462B')))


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
                               peel=dict(thr=0.68, scale=4.0, soft=0.004, rim=0.0, col=hx('#DCD8CC'))),
          gloss=0.5, rim=1.0)


def straw_build(nt, g):
    p = texco(nt, ROOT).outputs['Object']
    n1 = maprange(nt, noise(nt, p, 25.0, 1.0), 0.4, 0.6, 0.0, 1.0)
    return mixc(nt, n1, hx('#C9B67C'), hx('#A8935A'))


M_STRAW = M('DryGrass', build=straw_build)


def steel_extra(nt, p, n, c):
    x, y, z = sepxyz(nt, p)
    r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, x), fm(nt, 'MULTIPLY', y, y)))
    # тёмное тело диска, светлый заточенный венец с зубьями — зубчатый край читается издалека
    c = mixc(nt, maprange(nt, r, 0.247, 0.252, 0.0, 1.0), c, rv(hx('#E6ECEE'), hx('#9C9184')))
    rust = maprange(nt, noise(nt, p, 9.0, 2.0, (3.1, 0.2, 0)), rv(0.55, 0.42), rv(0.6, 0.47), 0.0, 1.0)
    rust = fm(nt, 'MULTIPLY', rust, maprange(nt, r, rv(0.22, 0.32), rv(0.19, 0.29), 0.0, 1.0))
    c = mixc(nt, fm(nt, 'MULTIPLY', rust, 0.85), c, hx('#8A4B2A'))
    slot = None
    for a0 in (0.3, 0.3 + 2 * math.pi / 3, 0.3 - 2 * math.pi / 3):
        ca, sa = math.cos(a0), math.sin(a0)
        perp = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fm(nt, 'MULTIPLY', x, -sa), fm(nt, 'MULTIPLY', y, -ca)))
        along = fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, ca), fm(nt, 'MULTIPLY', y, sa))
        s = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', perp, 0.008),
               fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', along, 0.10), fm(nt, 'LESS_THAN', along, 0.19)))
        slot = s if slot is None else fm(nt, 'MAXIMUM', slot, s)
    c = mixc(nt, slot, c, hx('#24262A'))
    smear = fm(nt, 'MULTIPLY', maprange(nt, noise(nt, p, 5.0, 1.0, (7, 1, 0)), 0.56, 0.62, 0.0, 1.0),
               maprange(nt, r, 0.2, 0.25, 0.0, 1.0))
    return mixc(nt, fm(nt, 'MULTIPLY', smear, 0.8), c, rv(hx('#5C7A2A'), hx('#5A5232')))


M_STEEL = M('BladeSteel', build=worn(rv(hx('#5E666B'), hx('#5A5550')), hx('#8A9296'), hx('#687075'), hx('#7A5634'),
                                     -1, -1, edge_thr=0.3, nscale=5.0, dirt_amt=0.0, space=None, extra=steel_extra),
            gloss=1.0)
M_WRAP = M('WrappedGrass', build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, texco(nt, None).outputs['Object'], 30.0, 1.0), 0.42, 0.6, 0.0, 1.0),
    rv(hx('#5C7B2E'), hx('#8C7E4E')), rv(hx('#93A24A'), hx('#B5A56A'))))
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
    pe = maprange(nt, noise(nt, p, 30.0, 2.0, (1.0, 2.0, 0.0)), rv(0.56, 0.48), rv(0.58, 0.50), 0.0, 1.0)
    c = mixc(nt, pe, c, hx('#E2DED0'))
    dirt = maprange(nt, noise(nt, p, 14.0, 2.0, (5, 1, 0)), 0.5, 0.7, 0.0, 0.5)
    return mixc(nt, dirt, c, hx('#8A8466'))


M_STICKER = M('ServiceSticker', build=sticker_build)

# остов: трава насквозь и вьюнок
M_TALL = M('TallGrass', build=lambda nt, g: mixc(
    nt, maprange(nt, sepxyz(nt, texco(nt, ROOT).outputs['Object'])[2], 0.02, 0.42, 0.0, 1.0),
    hx('#58763A'), hx('#C4B670')))
M_VINE = M('Vine', color=hx('#4F6E2F'))
M_LEAF = M('Leaf', build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, texco(nt, ROOT).outputs['Object'], 9.0, 1.0), 0.4, 0.6, 0.0, 1.0),
    hx('#5D8A39'), hx('#7FA548')), rim=0.5)
M_FLOWER = M('Bindweed', build=lambda nt, g: mixc(
    nt, maprange(nt, sepxyz(nt, texco(nt, None).outputs['Object'])[2], 0.004, 0.02, 0.0, 1.0),
    hx('#E8A9BC'), hx('#F4F1E8')), rim=1.0)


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


def crack_image(cracks):
    import numpy as np
    m = F.crack_mask(384, 192, cracks, 1.6)
    arr = np.ones((192, 384, 4), dtype=np.float32)
    arr[..., 0] = arr[..., 1] = arr[..., 2] = m
    img = bpy.data.images.new('face_cracks', 384, 192, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(np.ascontiguousarray(arr[::-1]).ravel())
    img.update()
    img.pack()
    return img


FACE_IMG = {k: face_image(k, v) for k, v in F.FACES.items()}
CRACK_IMG = crack_image(F.CRACKS_WRECK if WRECK else F.CRACKS)


def face_build(nt, g):
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uv = uvn.outputs['UV']
    u, v, _ = sepxyz(nt, uv)
    im = nt.nodes.new('ShaderNodeTexImage'); im.name = 'FACEIMG'
    im.image = FACE_IMG['off' if WRECK else 'idle']
    im.interpolation = 'Closest'
    im.extension = 'CLIP'
    nt.links.new(uv, im.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeTexImage')
    cr.image = CRACK_IMG
    nt.links.new(uv, cr.inputs['Vector'])
    cell = combxyz(nt, fm(nt, 'FRACT', fm(nt, 'MULTIPLY', u, F.COLS)), fm(nt, 'FRACT', fm(nt, 'MULTIPLY', v, F.ROWS)))
    d = vm(nt, 'LENGTH', vm(nt, 'SUBTRACT', cell, (0.5, 0.5, 0.0)))
    dot = maprange(nt, d, 0.37, 0.33, 0.0, 1.0)
    lit = fm(nt, 'MULTIPLY', S(im, 'Color', True), dot)
    ledc = nt.nodes.new('ShaderNodeRGB'); ledc.name = 'LEDCOL'
    ledc.outputs[0].default_value = LED_DAY
    leds = nt.nodes.new('ShaderNodeValue'); leds.name = 'LEDSTR'
    leds.outputs[0].default_value = 0.0 if WRECK else 3.0
    nt.links.new(ledc.outputs[0], g.inputs['Emit'])
    nt.links.new(fm(nt, 'MULTIPLY', lit, leds.outputs[0]), g.inputs['EmitStrength'])
    glass = mixc(nt, fm(nt, 'MULTIPLY', dot, 0.6), hx('#121418'), hx('#262B30'))
    return mixc(nt, fm(nt, 'MULTIPLY', S(cr, 'Color', True), 0.85), glass, hx('#5A626C'))   # трещины светлее стекла


M_FACE = M('MowerFace', build=face_build, gloss=0.0)   # без блика: в игре его нет, а он закрывает рожицу
M_FACE['export_as'] = 'MowerFace'


# ---------- шарниры (узлы .glb) ----------
def pivot(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    return geo.empty('pv.' + name, parent or BASE, loc, rot, props={'export_node': name})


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
PV['MotorCover'] = pivot('MotorCover', (0, COVER['y1'], COVER['z0']))
PV['Bag'] = pivot('Bag', (0, BAG_Y, 0.47))
PV['HeadPivot'] = pivot('HeadPivot', (HEAD_PIVOT[0], HEAD_PIVOT[1], 0.0))   # высоту поставим по деке
BODY, DET = PV['Body'], PV['Details']
LIGHTS = []     # светящиеся детали: без внутренних линий


def deck_ring(d, z):
    """Обвод деки на отступе d от края — точно как кольца bm_shell (скругления плана, сужение спереди)."""
    nside = (max(1, int(round((DL - 2 * RPLAN) / STEP))), max(1, int(round((DW - 2 * RPLAN) / STEP))))
    hx_, hy_ = DW / 2 - d, DL / 2 - d
    rc = min(max(RPLAN - d, 0.35 * RPLAN), hx_ - 1e-4, hy_ - 1e-4)
    pts = []
    for x, y in geo._rrect(hx_, hy_, rc, SEG, nside):
        f = max(0.0, -y / (DL / 2))
        pts.append(Vector((x * (1 - TAPER * f * f), y, z)))
    return pts


def light_strip(a0, a1, rows=4, off=0.003, rim=6.0):
    """Световая полоса по плечу деки вокруг всей машины, на 3 мм над поверхностью.
    UV: U 0→1 по периметру (0 — середина передней кромки, дальше левый борт, 0.5 — середина задней кромки,
    правый борт, 1 — снова перёд), V 0→1 поперёк полосы снизу вверх — по ней игра гоняет сканирующую полосу.
    По краям — тёмный кант rim градусов (материал 0, в атлас): днём светлая полоса читается на белой деке."""
    angs = [a0 - rim] + [a0 + (a1 - a0) * k / (rows - 1) for k in range(rows)] + [a1 + rim]
    rings = []
    for ad in angs:
        a = math.radians(ad)
        rings.append(deck_ring(RR * (1 - math.cos(a)) - off * math.cos(a), Z1 + RR * math.sin(a) + off * math.sin(a)))
    n = len(rings[0])
    ymin = min(p.y for p in rings[0])
    front = [i for i in range(n) if abs(rings[0][i].y - ymin) < 1e-6]
    centre = [i for i in front if abs(rings[0][i].x) < 1e-6]
    ordered = []
    for r in rings:
        if centre:                          # на передней кромке уже есть точка посередине — шов там
            start, rr_ = centre[0], list(r)
            rr_[start] = Vector((0.0, rr_[start].y, rr_[start].z))
        else:                               # иначе вставить точку посередине передней кромки
            idx = next(i for i in front if r[i].x < 0 <= r[(i + 1) % n].x)
            a, b = r[idx], r[(idx + 1) % n]
            rr_ = r[:idx + 1] + [a.lerp(b, -a.x / (b.x - a.x))] + r[idx + 1:]
            start = idx + 1
        rr_ = rr_[start:] + rr_[:start]
        ordered.append(rr_ + [rr_[0].copy()])
    mid = ordered[len(ordered) // 2]
    acc = [0.0]
    for p0, p1 in zip(mid, mid[1:]):
        acc.append(acc[-1] + (p1 - p0).length)
    U = [a / acc[-1] for a in acc]
    V = [min(1.0, max(0.0, (ad - a0) / (a1 - a0))) for ad in angs]
    bm = bmesh.new()
    geo.layers(bm)
    uvl = bm.loops.layers.uv.new('UVMap')
    vv = [[bm.verts.new(p) for p in r] for r in ordered]
    for k in range(len(angs) - 1):
        for i in range(len(U) - 1):
            f = bm.faces.new((vv[k][i], vv[k][i + 1], vv[k + 1][i + 1], vv[k + 1][i]))
            f.material_index = 0 if k in (0, len(angs) - 2) else 1
            for loop, uv in zip(f.loops, ((U[i], V[k]), (U[i + 1], V[k]), (U[i + 1], V[k + 1]), (U[i], V[k + 1]))):
                loop[uvl].uv = uv
    geo.push_niches(bm, NICHES, DW / 2 - RR * 1.5, Z1 - 0.02, Z1 + RR)
    print('STRIP perimeter m', round(acc[-1], 3), 'quads', (rows - 1) * (len(U) - 1))
    return bm


def lathe_uv(profile, seg=24):
    """Тело вращения вокруг Z с развёрткой: U 0→1 по кругу, V 0→1 вдоль профиля."""
    bm = bmesh.new()
    geo.layers(bm)
    uvl = bm.loops.layers.uv.new('UVMap')
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), h))
              for i in range(seg)] for r, h in profile]
    acc = [0.0]
    for (r0, h0), (r1, h1) in zip(profile, profile[1:]):
        acc.append(acc[-1] + math.hypot(r1 - r0, h1 - h0))
    V = [a / acc[-1] for a in acc]
    for k in range(len(profile) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
            u0, u1 = i / seg, (i + 1) / seg
            for loop, uv in zip(f.loops, ((u0, V[k]), (u1, V[k]), (u1, V[k + 1]), (u0, V[k + 1]))):
                loop[uvl].uv = uv
    return bm


def quad_uv(pts, uvs=((0, 0), (1, 0), (1, 1), (0, 1))):
    bm = bmesh.new()
    geo.layers(bm)
    uvl = bm.loops.layers.uv.new('UVMap')
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    for loop, uv in zip(f.loops, uvs):
        loop[uvl].uv = uv
    return bm


# ---------- дека, юбка, световая полоса ----------
bm = geo.bm_shell(DW, DL, RPLAN, Z0, Z1, RR, DOME, taper=TAPER, seg=SEG, rround=3, rtop=4, step=STEP, niches=NICHES)
geo.mark_cull_rect(bm, -0.13, 0.13, 0.02, 0.30, zmin=0.2)          # площадка под мотором не видна
deck = part('Deck', bm, M_DECK, BODY, 'Body', uvw=1.25)
LIGHTS.append(part('LightStrip', light_strip(*STRIP_A), [M_SKIRT, M_LIGHT], BODY, 'Body', uvw=0.6, smooth=True,
                   wnormal=False, keep_uv=0 if WRECK else 1))


def skirt_z(x, y):
    t = max(0.0, min(1.0, (-0.17 - y) / 0.08))
    r = max(0.0, min(1.0, (y - 0.22) / 0.08))
    return 0.035 + (0.064 - 0.035) * t + 0.015 * r   # спереди приподнята — выходит нож; сзади — запас для приседания


bm = geo.bm_band(DW, DL, RPLAN, 0.035, 0.100, out=0.014, thick=0.02, taper=TAPER, seg=SEG, step=STEP, zb_fn=skirt_z)
geo.push_niches(bm, NICHES, 0.25, 1.0, 2.0)
part('Skirt', bm, M_SKIRT, BODY, 'Body', uvw=0.5, smooth=False)
bpy.context.view_layer.update()


def deck_z(x, y):
    return geo.surface_z(deck, x, y, Z1 + RR)[0]


HZ = deck_z(*HEAD_PIVOT) - 0.004
PV['HeadPivot'].location.z = HZ
# выброс в мешок: наклонный короб от задней стенки деки под дно мешка (ниже световой полосы)
if not WRECK:
    bm = geo.bm_roundbox((0.30, 0.12, 0.07), 0.02, seg=1)
    part('RearDuct', bm, M_GRAPH, BODY, 'Body', uvw=0.6, loc=(0, 0.43, 0.205), rot=(math.radians(32), 0, 0))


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
    part(nm, wheel_bm(W_['R'], W_['w'], sx < 0), [M_TIRE, M_HUB], PV[nm], nm, uvw=0.7, keep_bottom=1,
         uv_mirror_of=('Wheel_FL' if nm == 'Wheel_FR' else 'Wheel_RL' if nm == 'Wheel_RR' else ''))
    # ось-заглушка от борта к ступице (корпус)
    part('Axle', geo.bm_cyl(0.022, 0.07, 10, 'X'), M_GRAPH, BODY, 'Body', uvw=0.3,
         loc=(sx * (W_['x'] - 0.06), W_['y'], W_['R']))

# ---------- мотор: графитовый блок под кожухом, за ним — радиатор шире кожуха с горячей решёткой (слабое место) ----------
part('Motor', geo.bm_roundbox(MOTOR, 0.02, seg=1), M_GRAPH, BODY, 'Body', uvw=0.6, loc=MOTOR_C)
RH = [s_ / 2 for s_ in RAD]
CH = RH[2]                                  # скос радиатора: плоскость y + z = CH (от середины крыши до низа задней стенки)
bm = geo.bm_roundbox(RAD, 0.02, seg=1)
geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, CH, 0.0), plane_no=(0, 0.7071, 0.7071), clear_outer=True)
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
geo.mark_edges(bm)
part('Radiator', bm, M_GRAPH, BODY, 'Body', uvw=0.9, loc=RAD_C)
# решётка: гнутая панель — полоса на крыше за кожухом и весь скос (видно сверху и сзади) + окна на боках (видно сбоку)
VENT_OFF = 0.0025
n45 = Vector((0, 0.7071, 0.7071))
path = [Vector((0, -RH[1] + 0.012, RH[2] + VENT_OFF)), Vector((0, VENT_OFF * 0.414, RH[2] + VENT_OFF)),
        Vector((0, RH[1] - 0.006, CH - RH[1] + 0.006)) + n45 * VENT_OFF]
VW = RAD[0] - 0.045
plen = [(path[1] - path[0]).length, (path[2] - path[1]).length]
vb = bmesh.new()
geo.layers(vb)
uvl = vb.loops.layers.uv.new('UVMap')
cols = [[vb.verts.new(RAD_C + Vector((x, p.y, p.z))) for p in path] for x in (-VW / 2, VW / 2)]
vacc = [0.0, plen[0] / sum(plen), 1.0]
for k in range(2):
    f = vb.faces.new((cols[0][k], cols[1][k], cols[1][k + 1], cols[0][k + 1]))
    for loop, uv in zip(f.loops, ((0, vacc[k]), (1, vacc[k]), (1, vacc[k + 1]), (0, vacc[k + 1]))):
        loop[uvl].uv = uv
LIGHTS.append(part('VentTop', vb, M_VENT, BODY, 'Body', uvw=0.6, smooth=False, keep_uv=0 if WRECK else 1))
SIDE_VENT = dict(y0=-RH[1] + 0.022, y1=RH[1] - 0.028, z0=-RH[2] + 0.025, z1=RH[2] - 0.037)
for sx in (-1, 1):
    x = sx * (RH[0] + VENT_OFF)
    pts = [RAD_C + Vector((x, y, z)) for y, z in ((SIDE_VENT['y0'], SIDE_VENT['z0']), (SIDE_VENT['y1'], SIDE_VENT['z0']),
                                                  (SIDE_VENT['y1'], SIDE_VENT['z1']), (SIDE_VENT['y0'], SIDE_VENT['z1']))]
    if sx < 0:
        pts = pts[::-1]
    LIGHTS.append(part('VentSide', quad_uv(pts), M_VENT, BODY, 'Body', uvw=0.6, smooth=False, keep_uv=0 if WRECK else 1))
    for k in range(3):   # планки поверх окна
        zz = SIDE_VENT['z0'] + (SIDE_VENT['z1'] - SIDE_VENT['z0']) * (k + 0.5) / 3
        part('VentSlat', geo.bm_roundbox((0.012, SIDE_VENT['y1'] - SIDE_VENT['y0'] + 0.012, 0.010), 0.0), M_BOLT, DET,
             'Details', uvw=0.4, loc=RAD_C + Vector((sx * (RH[0] + 0.005), (SIDE_VENT['y0'] + SIDE_VENT['y1']) / 2, zz)))
# планки поперёк гнутой решётки
for k in range(6):
    t = (k + 0.5) / 6 * sum(plen)
    if t < plen[0]:
        p_ = path[0].lerp(path[1], t / plen[0]); ang = 0.0
    else:
        p_ = path[1].lerp(path[2], (t - plen[0]) / plen[1]); ang = math.radians(-45)
    nrm = Vector((0, 0, 1)) if ang == 0.0 else n45
    bm = geo.bm_roundbox((VW + 0.016, 0.011, 0.010), 0.0)
    geo.xform(bm, Matrix.Translation(RAD_C + p_ + nrm * 0.004) @ Matrix.Rotation(ang, 4, 'X'))
    part('VentSlat', bm, M_BOLT, DET, 'Details', uvw=0.4)
WEAK = RAD_C + path[1].lerp(path[2], 0.5)

# кожух мотора — акцент линейки (кобальт), отлетает на половине здоровья; шарнир — задний нижний край
CD = COVER['y1'] - COVER['y0']
bm = geo.bm_roundbox((COVER['w'], CD, COVER['h']), 0.05, cuts=(1, 1, 0))
geo.dome(bm, 0.22, hz=COVER['h'] / 2)
geo.move(bm, (0, -CD / 2, COVER['h'] / 2))
part('MotorCover', bm, M_COVER, PV['MotorCover'], 'MotorCover', uvw=1.2, shrink_down=1)
# регулятор на моторе торчит из кожуха; кольцо Ø0.20 сверху и по ободу — круговой сигнал состояния
KR = 0.10
prof = [(KR, 0.38), (KR, 0.452)]
bm = geo.bm_lathe(prof, seg=24, axis='Z', cap0=False, cap1=False)
geo.merge_into(bm, geo.bm_lathe([(0.055, 0.466), (0.0, 0.468)], seg=24, axis='Z', cap0=False, cap1=False))
part('Knob', bm, M_KNOB, BODY, 'Body', uvw=0.6, loc=(KNOB_C[0], KNOB_C[1], 0))
ring_prof = [(KR, 0.452), (KR, 0.466), (KR - 0.003, 0.4735), (KR - 0.010, 0.477), (0.062, 0.477), (0.057, 0.4735),
             (0.055, 0.466)]
LIGHTS.append(part('KnobRing', lathe_uv(ring_prof, 24), M_LIGHT, BODY, 'Body', uvw=0.5, loc=(KNOB_C[0], KNOB_C[1], 0),
                   keep_uv=0 if WRECK else 1))
part('KnobGrip', geo.bm_roundbox((0.026, 0.108, 0.022), 0.006, seg=1), M_RUBBER, DET, 'Details', uvw=0.4,
     loc=(KNOB_C[0], KNOB_C[1], 0.478))

# ---------- голова на шее: экран-лицо — отдельная сетка ----------
HP = PV['HeadPivot']
neck = geo.bm_lathe([(0.062, 0.0), (0.05, 0.015), (0.045, 0.025), (0.045, NECK_H + 0.01), (0.0, NECK_H + 0.01)],
                    seg=14, axis='Z', cap0=False)
part('Neck', neck, M_RUBBER, HP, 'Head', uvw=0.5)
sw, shh, sz = SCREEN['w'], SCREEN['h'], SCREEN['z']
bm = geo.bm_roundbox(SH, 0.03, seg=2, extra=((-sw / 2, sw / 2), None, (sz - shh / 2, sz + shh / 2)))
bm.normal_update()
hole = [f for f in bm.faces if f.normal.y < -0.9 and all(abs(v.co.x) <= sw / 2 + 1e-5 and
                                                          sz - shh / 2 - 1e-5 <= v.co.z <= sz + shh / 2 + 1e-5
                                                          for v in f.verts)]
bmesh.ops.delete(bm, geom=hole, context='FACES')
HEAD_M = (Matrix.Translation((0, -HEAD_SHIFT, NECK_H)) @ Matrix.Rotation(HEAD_TILT, 4, 'X')
          @ Matrix.Translation((0, 0, SH[2] / 2)))
geo.xform(bm, HEAD_M)
# срез верха сзади: голова короче в плане — при повороте не задевает кожух и кольцо
geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, HEAD_CUT, 0), plane_no=(0, 1, 0), clear_outer=True)
cut_edges = [e for e in bm.edges if e.is_boundary and all(v.co.y > HEAD_CUT - 1e-4 for v in e.verts)]
bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
part('HeadShell', bm, M_HEAD, HP, 'Head', uvw=1.4)
yf = -SH[1] / 2 - 0.001
LIGHTS.append(part('Face', quad_uv([HEAD_M @ Vector(p) for p in ((-sw / 2, yf, sz - shh / 2), (sw / 2, yf, sz - shh / 2),
                                                                 (sw / 2, yf, sz + shh / 2), (-sw / 2, yf, sz + shh / 2))]),
                   M_FACE, HP, 'Face', smooth=False))
# антенна: на макушке слева, своя точка поворота у основания (при ЭМИ обвисает)
ANT_LOC = HEAD_M @ Vector((0.165, -0.02, SH[2] / 2 - 0.004))
ANT_ROT = (Matrix.Rotation(HEAD_TILT, 4, 'X') @ Matrix.Rotation(math.radians(12), 4, 'Y')).to_euler()
PV['Antenna'] = pivot('Antenna', ANT_LOC, ANT_ROT, parent=HP)
abm = geo.bm_lathe([(0.026, -0.01), (0.026, 0.012), (0.016, 0.022), (0.016, 0.20), (0.0, 0.20)], seg=12,
                   axis='Z', cap0=True)
geo.merge_into(abm, geo.move(geo.bm_ico(0.032, 2), (0, 0, 0.215)))
part('Antenna', abm, M_RUBBER, PV['Antenna'], 'Head' if WRECK else 'Antenna', uvw=0.6, shrink_down=1)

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
LIDM = Matrix.Translation((0, 0.025, 0.010)) @ Matrix.Rotation(LID['open'], 4, 'X')
geo.xform(bm, LIDM)
part('BagLid', bm, M_LID, BAGP, 'Bag', uvw=1.0, shrink_down=1)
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


def tuft(n, length, width, rnd, lean=(0.25, 0.6)):
    """Кустик травы, растущий из шва: травинки торчат вверх и в стороны."""
    bm = bmesh.new()
    geo.layers(bm)
    for i in range(n):
        az = 2 * math.pi * i / n + rnd.uniform(-0.4, 0.4)
        le = rnd.uniform(*lean)
        d = Vector((math.sin(le) * math.cos(az), math.sin(le) * math.sin(az), math.cos(le)))
        side = Vector((-math.sin(az), math.cos(az), 0))
        out = Vector((math.cos(az), math.sin(az), 0))
        add_blade(bm, Vector((0, 0, 0)), d, side, length * rnd.uniform(0.7, 1.2), width,
                  out * length * 0.16 - Vector((0, 0, length * 0.08)))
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

# ---------- ручка: 39°, поперечина шире корпуса — видна при езде от камеры; крепится ниже световой полосы ----------
HB = dict(y0=0.37, z0=0.16, y1=1.02, z1=rv(0.685, 0.47))
ang = math.degrees(math.atan2(HB['z1'] - HB['z0'], HB['y1'] - HB['y0']))
print('HANDLE ANGLE', round(ang, 1))
KINK = (-0.33, 0.70, HB['z0'] + (0.70 - HB['y0']) * (HB['z1'] - HB['z0']) / (HB['y1'] - HB['y0']) - 0.025)
part('HandleL', geo.bm_tube([(0.31, HB['y0'], HB['z0']), (0.322, 0.70, HB['z0'] + 0.33 * (HB['z1'] - HB['z0']) / 0.65),
                             (0.335, HB['y1'], HB['z1'])], 0.024), M_HANDLE, BODY, 'Body', uvw=0.5)
if WRECK:   # правая труба переломилась у изгиба, поперечина свисла до земли
    part('HandleR', geo.bm_tube([(-0.31, HB['y0'], HB['z0']), KINK], 0.024), M_HANDLE, BODY, 'Body', uvw=0.5)
    part('Crossbar', geo.bm_tube([(0.41, HB['y1'], HB['z1']), (0.0, 1.03, HB['z1'] - 0.16), (-0.42, 1.02, 0.03)],
                                 0.024, seg=10), M_HANDLE, BODY, 'Body', uvw=0.5)
    GRIPS = (1,)
else:
    part('HandleR', geo.bm_tube([(-0.31, HB['y0'], HB['z0']), KINK, (-0.335, HB['y1'], HB['z1'])], 0.024),
         M_HANDLE, BODY, 'Body', uvw=0.5)     # правая труба погнута
    part('Crossbar', geo.bm_tube([(-0.41, HB['y1'], HB['z1']), (0.41, HB['y1'], HB['z1'])], 0.024, seg=10),
         M_HANDLE, BODY, 'Body', uvw=0.5)
    GRIPS = (-1, 1)
for sx in GRIPS:
    part('Grip', geo.bm_lathe([(0.0, 0.0), (0.03, 0.002), (0.034, 0.012), (0.034, 0.098), (0.03, 0.108), (0.0, 0.11)],
                              seg=12, axis='X'), M_RUBBER, BODY, 'Body', uvw=0.5,
         loc=(sx * 0.39 + (0 if sx > 0 else -0.11), HB['y1'], HB['z1']))
    part('HandleJoint', geo.bm_ico(0.031, 2), M_HANDLE, BODY, 'Body', uvw=0.3, loc=(sx * 0.335, HB['y1'], HB['z1']),
         wnormal=False)
for sx in (-1, 1):
    part('HandleBracket', geo.bm_roundbox((0.03, 0.09, 0.10), 0.01, seg=1), M_GRAPH, BODY, 'Body', uvw=0.3,
         loc=(sx * 0.315, 0.36, 0.15))
part('HandleKink', geo.bm_ico(0.028, 1), M_HANDLE, BODY, 'Body', uvw=0.2, loc=KINK, wnormal=False)

# ---------- боковой выброс травы (правый борт) ----------
if not WRECK:
    bm = geo.bm_roundbox((0.15, 0.18, 0.10), 0.035, seg=1)
    geo.dome(bm, 0.25, hz=0.05)
    part('Chute', bm, M_CHUTE, BODY, 'Body', uvw=0.9, loc=(-0.40, -0.03, 0.14),
         rot=(0, math.radians(-15), math.radians(-12)))

# ---------- нож: зубчатый диск, выступает из-под передней кромки, на зубьях намотана трава ----------
BL = PV['Blades']
pts = []
NT = 12
for i in range(NT):
    a0 = i * 360 / NT
    for da, r in ((0, 0.252), (19, 0.308), (22, DISC['R']), (25.5, 0.258)):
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
    geo.merge_into(wrap, geo.bm_torus(0.27, 0.017, seg=6, rseg=5, arc=arc, flat=0.75, a0=a0))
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
    # рычаг регулировки высоты у заднего колеса (на крыше деки, выше световой полосы не выходит)
    z, nrm = geo.surface_z(deck, sx * 0.272, 0.13)
    part('Lever', geo.bm_roundbox((0.026, 0.032, 0.09), 0.0), M_RUBBER, DET, 'Details', uvw=0.4,
         loc=(sx * 0.272, 0.13, z + 0.03), rot=(math.radians(28), 0, 0))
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
st_c, st_a = Vector((0.235, 0.10)), math.radians(84)
for v in sb.verts:
    w = Matrix.Rotation(st_a, 3, 'Z') @ Vector((v.co.x, v.co.y, 0))
    gx, gy = st_c.x + w.x, st_c.y + w.y
    v.co.z = deck_z(gx, gy) + 0.0015
    v.co.x, v.co.y = w.x, w.y
stk = part('Sticker', sb, M_STICKER, DET, 'Details', uvw=2.2, loc=(st_c.x, st_c.y, 0), smooth=False, wnormal=False)
# Наклейка рисуется в своих координатах: повернём их обратно, чтобы полосы шли вдоль наклейки
stk.data.transform(Matrix.Rotation(-st_a, 4, 'Z'))
stk.rotation_euler = (0, 0, st_a)
# трава в швах деки
for (x, y), n in (((0.185, 0.23), 7), ((-0.23, 0.33), 6), ((0.24, -0.06), 5)):
    z, nrm = geo.surface_z(deck, x, y)
    part('Tuft', tuft(n, 0.075, 0.007, rnd), M_TUFT, DET, 'Details', uvw=0.35, loc=(x, y, z - 0.004), smooth=False,
         wnormal=False, keep_bottom=1)


# ---------- остов: перекос, потерянные части, трава насквозь, вьюнок ----------
def desc(o):
    for c in o.children:
        yield c
        yield from desc(c)


def vine_path(pts, r=0.006, seg=5):
    return geo.bm_tube(pts, r, seg=seg)


def leaf(bm, base, d, nrm, L, rnd_):
    """Лист вьюнка — стрелка из 4 треугольников, двусторонняя."""
    d = d.normalized()
    side = nrm.cross(d).normalized()
    tip = base + d * L
    mid = base + d * L * 0.38 + nrm * L * 0.06
    ears = [base - d * L * 0.12 + side * L * 0.32, base - d * L * 0.12 - side * L * 0.32]
    wing = [mid + side * L * 0.30, mid - side * L * 0.30]
    for back in (False, True):
        q = [bm.verts.new(p) for p in (base, wing[0], tip, wing[1], ears[0], ears[1])]
        for face in ((q[0], q[1], q[2]), (q[0], q[2], q[3]), (q[0], q[4], q[1]), (q[0], q[3], q[5])):
            bm.faces.new(tuple(reversed(face)) if back else face)


def leaves_along(pts, every, L, rnd_, up_bias=0.6):
    bm = bmesh.new()
    geo.layers(bm)
    acc = 0.0
    side = 1
    for p0, p1 in zip(pts, pts[1:]):
        p0, p1 = Vector(p0), Vector(p1)
        seg_len = (p1 - p0).length
        t = 0.0
        while acc + seg_len - t >= every:
            t += every - acc
            acc = 0.0
            b = p0.lerp(p1, t / seg_len)
            tang = (p1 - p0).normalized()
            out = tang.cross(Vector((0, 0, 1)))
            out = out.normalized() if out.length > 1e-3 else Vector((1, 0, 0))
            d = (out * side + Vector((0, 0, up_bias)) + tang * 0.3).normalized()
            nrm = (Vector((0, 0, 1)) - d * d.z).normalized()
            leaf(bm, b, d, nrm, L * rnd_.uniform(0.8, 1.2), rnd_)
            side = -side
        acc += seg_len - t
    return bm


def flower(loc, d):
    """Цветок вьюнка — белая граммофонная воронка с розовым горлом."""
    bm = geo.bm_lathe([(0.004, 0.0), (0.012, 0.012), (0.026, 0.026), (0.028, 0.028), (0.0, 0.020)], seg=7, axis='Z',
                      cap0=False, cap1=False)
    geo.xform(bm, Matrix.Translation(loc) @ Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4())
    return bm


def helix(a, b, r, turns, n=36, phase=0.0):
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    u = ax.cross(Vector((0, 0, 1)))
    u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
    v = ax.cross(u)
    return [a.lerp(b, i / n) + (u * math.cos(phase + 2 * math.pi * turns * i / n) +
                                v * math.sin(phase + 2 * math.pi * turns * i / n)) * r for i in range(n + 1)]


def _bvh_world(objs):
    verts, polys = [], []
    for o in objs:
        mw, off = o.matrix_world, len(verts)
        verts += [mw @ v.co for v in o.data.vertices]
        polys += [[off + i for i in p_.vertices] for p_ in o.data.polygons]
    return BVHTree.FromPolygons(verts, polys)


def place_fallen_wheel(sink=0.006, gap=0.004):
    """Отвалившееся колесо: почти лежит (плоскость наклонена от вертикали на 60–70°), ступицей вверх-наружу —
    белая ступица видна игровой камере сверху; приподнятым краем опирается о деку у переднего левого угла,
    в скруглении угла. Перебираем наклон и место, колесо придвигаем к деке до касания (BVH) и берём самый
    «лежачий» вариант, который не выходит за пятно 1 × 1,6 м (x ≤ 0,5, не дальше зубьев ножа спереди)."""
    W = PV['Wheel_FL']
    wm = [o for o in desc(W) if o.type == 'MESH']
    obst = [o for o in desc(ROOT) if o.type == 'MESH' and o not in wm and o.get('node') in ('Body', 'Details', 'Head', 'Face', 'MotorCover')
            and not o.name.startswith(('Vine', 'Leaves', 'Flowers', 'Tuft', 'Wheel_'))]
    ob = _bvh_world(obst)

    def at(cx):
        W.location.x = cx
        bpy.context.view_layer.update()
        return _bvh_world(wm)

    best = None
    for phi in (70, 68, 66, 64, 62, 60):       # ось над горизонтом = наклон плоскости колеса от вертикали
        for cy, az in ((-0.46, -10), (-0.46, 0), (-0.44, -10), (-0.48, -10)):
            W.rotation_euler = (0, -math.radians(phi), math.radians(az))
            W.location = (0.45, cy, 0.0)
            bpy.context.view_layer.update()
            zmin = min((o.matrix_world @ v.co).z for o in wm for v in o.data.vertices)
            W.location.z = -zmin - sink
            lo, hi = 0.0, 0.9
            if at(lo).overlap(ob) == []:
                hi = lo
            for _ in range(22):
                mid = (lo + hi) / 2
                if at(mid).overlap(ob):
                    lo = mid
                else:
                    hi = mid
            at(hi + gap)
            pts = [o.matrix_world @ v.co for o in wm for v in o.data.vertices]
            xmax, ymin = max(q.x for q in pts), min(q.y for q in pts)
            cand = (phi, az, cy, hi + gap, W.location.z, xmax, ymin)
            print('WHEEL TRY phi %d az %d cy %.2f cx %.3f xmax %.3f ymin %.3f' % (phi, az, cy, hi + gap, xmax, ymin))
            if xmax <= 0.50 and ymin >= -0.585:     # не дальше переднего края самой машины (зубья ножа)
                best = cand
                break
        if best:
            break
    if best is None:
        best = cand
    phi, az, cy, cx, cz, xmax, ymin = best
    W.rotation_euler = (0, -math.radians(phi), math.radians(az))
    W.location = (cx, cy, cz)
    bpy.context.view_layer.update()
    print('WHEEL FALLEN phi', phi, 'az', az, 'loc', tuple(round(v, 3) for v in W.location), 'xmax %.3f ymin %.3f' % (xmax, ymin))


if WRECK:
    # потеряны мешок, выброс; переднее левое колесо отвалилось и прислонено к деке
    for o in [o for o in desc(ROOT) if o.type == 'MESH' and o.get('node') == 'Bag']:
        bpy.data.objects.remove(o, do_unlink=True)
    PV['Wheel_FL'].parent = ROOT          # поставим после перекоса: прислонено к переднему левому углу деки
    for nm in ('Wheel_FL', 'Wheel_FR', 'Wheel_RL', 'Wheel_RR', 'Blades'):
        for o in desc(PV[nm]):
            if o.type == 'MESH':
                o['node'] = 'Body'
    # трава насквозь: высокие пучки из земли вокруг деки и колёс — отдельный узел Loose (на земле, без перекоса;
    # игра не обводит его контуром), кустики в швах деки и вьюнок — в Details
    PV['Loose'] = pivot('Loose', parent=ROOT)
    og = []
    grow = [((0.47, -0.06), 8, 0.34), ((0.47, 0.12), 7, 0.30), ((0.46, 0.40), 8, 0.34), ((-0.47, -0.18), 7, 0.32),
            ((-0.47, 0.24), 8, 0.36), ((-0.16, -0.47), 6, 0.26), ((0.0, 0.50), 8, 0.34), ((-0.28, 0.64), 6, 0.28),
            ((0.36, 0.78), 7, 0.26), ((-0.40, 0.96), 6, 0.26)]
    for (x, y), n, L in grow:
        og.append(part('TallGrass', tuft(n, L, 0.011, rnd, lean=(0.08, 0.38)), M_TALL, PV['Loose'], 'Loose', uvw=0.3,
                       loc=(x, y, -0.01), smooth=False, wnormal=False, keep_bottom=1))
    for (x, y), n in (((0.10, -0.10), 7), ((-0.22, 0.08), 6), ((0.20, 0.30), 6)):
        z, nrm = geo.surface_z(deck, x, y)
        og.append(part('Tuft', tuft(n, 0.15, 0.009, rnd, lean=(0.15, 0.45)), M_TALL, DET, 'Details', uvw=0.3,
                       loc=(x, y, z - 0.004), smooth=False, wnormal=False, keep_bottom=1))
    # вьюнок: по левой трубе ручки и поперечине, через деку к регулятору, по шее головы
    hl0 = Vector((0.31, HB['y0'], HB['z0'])); hl1 = Vector((0.335, HB['y1'], HB['z1']))
    v1 = [Vector((0.40, 0.42, 0.0)), Vector((0.36, 0.40, 0.08))] + helix(hl0 + Vector((0, 0.02, 0.01)), hl1, 0.034, 3.5, 30)
    cb0, cb1 = Vector((0.41, HB['y1'], HB['z1'])), Vector((0.0, 1.03, HB['z1'] - 0.16))
    v1 += helix(cb0.lerp(cb1, 0.25), cb0.lerp(cb1, 0.85), 0.034, 2.0, 14)[1:]
    v2 = [Vector((0.47, -0.08, 0.0)), Vector((0.42, -0.06, 0.10)), Vector((0.37, -0.05, 0.215))]
    for x, y in ((0.30, -0.02), (0.24, 0.0), (0.19, 0.03)):
        v2.append(Vector((x, y, deck_z(x, y) + 0.008)))
    v3 = [Vector((-0.46, 0.30, 0.0)), Vector((-0.40, 0.30, 0.12)), Vector((-0.355, 0.28, 0.225))]
    for x, y in ((-0.28, 0.22), (-0.20, 0.19), (-0.14, 0.20)):
        v3.append(Vector((x, y, deck_z(x, y) + 0.008)))
    vines = [v1, v2, v3]
    for vp in vines:
        og.append(part('Vine', vine_path(vp), M_VINE, DET, 'Details', uvw=0.25, wnormal=False))
        og.append(part('Leaves', leaves_along(vp, 0.075, 0.055, rnd), M_LEAF, DET, 'Details', uvw=0.3, smooth=False,
                       wnormal=False, keep_bottom=1))
    fb = bmesh.new()
    for p_, d_ in ((v1[12], (0.5, 0.2, 1.0)), (v1[24], (-0.3, 0.4, 1.0)), (v2[5], (0.2, -0.6, 1.0)),
                   (v2[-3], (0.6, 0.1, 0.8)), (v3[4], (-0.4, -0.3, 1.0))):
        geo.merge_into(fb, flower(p_, d_))
    og.append(part('Flowers', fb, M_FLOWER, DET, 'Details', uvw=0.3, wnormal=False, keep_bottom=1))
    # голова поникла и чуть повёрнута, антенна свисла — так остов и выгружается
    PV['HeadPivot'].rotation_euler = (math.radians(24), 0, math.radians(8.6))
    PV['Antenna'].rotation_euler = (Euler(ANT_ROT).to_matrix() @ Matrix.Rotation(math.radians(72), 3, 'X')).to_euler()
    # перекос: без переднего левого колеса машина легла на этот угол (поворот вокруг диагонали RL–FR) и вросла
    a = Vector((RW['x'], RW['y'], 0.0)); b = Vector((-FW['x'], FW['y'], 0.0))
    axis = (b - a).normalized()
    BASE.matrix_basis = (Matrix.Translation((0, 0, -0.03)) @ Matrix.Translation(a) @ Matrix.Rotation(math.radians(-5.0), 4, axis)
                         @ Matrix.Translation(-a))
    bpy.context.view_layer.update()
    place_fallen_wheel()

# ---------- пустышки для игры ----------
if WRECK:
    EMPTIES = {
        'Hit': (MOTOR_C + Vector((0, -0.10, 0.10)), (0, 0, 0), BASE),       # куда бьёт кирка: искры, щепа пластика
        'Sparks': (WEAK.copy(), (0, 0, 0), BASE),                             # остов иногда потрескивает
        'SearchPoint': (Vector((0, 0.10, 0.95)), (0, 0, 0), ROOT),            # значок над остовом
        'SearchStand_L': (Vector((0.80, 0.0, 0.0)), (0, 0, math.radians(-90)), ROOT),
        'SearchStand_R': (Vector((-0.80, 0.0, 0.0)), (0, 0, math.radians(90)), ROOT),
    }
else:
    EMPTIES = {
        'RearAxle': (AXLE, (0, 0, 0), ROOT),                                  # ось приседания перед рывком
        'Sparks': (Vector((0, -0.48, 0.035)), (0, 0, 0), ROOT),               # искры из-под передней кромки
        'Smoke': (RAD_C + Vector((0, 0.02, 0.12)), (0, 0, 0), ROOT),          # дым из мотора (над решёткой)
        'ChuteOut': (Vector((-0.49, 0.0, 0.11)), (0, 0, 0), ROOT),            # выброс травы
        'WeakSpot': (WEAK.copy(), (0, 0, 0), ROOT),                           # горячая решётка мотора
        'SearchPoint': (Vector((0, 0.10, 1.05)), (0, 0, 0), ROOT),            # значок обыска над машиной
        # где встаёт герой при обыске: у бортов, лицом к машине (локальная −Y Blender = +Z glTF смотрит на корпус)
        'SearchStand_L': (Vector((0.80, 0.0, 0.0)), (0, 0, math.radians(-90)), ROOT),
        'SearchStand_R': (Vector((-0.80, 0.0, 0.0)), (0, 0, math.radians(90)), ROOT),
    }
for nm, (loc, rot, par) in EMPTIES.items():
    geo.empty('pv.' + nm, par, loc, rot, props={'export_empty': nm})

# ---------- состав модели ----------
MOWER_MESHES = [o for o in desc(ROOT) if o.type == 'MESH']
DETAILS = [o for o in MOWER_MESHES if o.get('node') == 'Details']
LOOSE = [o for o in MOWER_MESHES if o.get('node') == 'Loose']      # трава на земле у остова: без контура, как в игре
print('MOWER PARTS', len(MOWER_MESHES), 'TRIS', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in MOWER_MESHES))

# ночной свет экрана на земле перед мордой (только превью)
gd = bpy.data.lights.new('FaceGlow', 'POINT')
gd.color = (1.0, 0.03, 0.07)
gd.energy = 0.0
gd.use_shadow = False
gl = bpy.data.objects.new('FaceGlow', gd)
sc.collection.objects.link(gl)
gl.parent = HP
gl.location = HEAD_M @ Vector((0, -0.25, -0.05))
if not WRECK:
    P.add_night_light(gd, 6.0)

# ---------- сцена превью ----------
P.make_ground()
HERO_LOC = Vector((1.45, 0.95, 0))
P.make_hero(HERO_LOC, (0, 0, 0))
P.setup_outline([([o for o in MOWER_MESHES if o not in DETAILS and o not in LIGHTS and o not in LOOSE], 1, True),
                 (DETAILS + LIGHTS, 1, False), (list(desc(P.ST['hero'])), 2, True)])

REST = {o.name: o.matrix_basis.copy() for o in [ROOT] + list(desc(ROOT))}
BLEND = os.path.join(HERE, 'mower_wreck.blend' if WRECK else 'mower.blend')
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('SAVED BLEND', BLEND)


# ---------- проверка: голова не входит в корпус при поворотах (по исходным деталям) ----------
def head_check():
    O = {o.name: o for o in MOWER_MESHES}
    head = [(O['HeadShell'], None), (O['Face'], None)]
    ant = [(O['Antenna'], None)]
    obst = [o for o in MOWER_MESHES if o.get('node') not in ('Head', 'Face', 'Antenna')]
    bpy.context.view_layer.update()
    rows = CHK.clearance(head, ant, obst, PV['HeadPivot'].matrix_world.copy(), PV['Antenna'].matrix_world.copy())
    CHK.report(rows, 'исходные детали')
    return rows


# ---------- позы ----------
def set_face(name):
    M_FACE.node_tree.nodes['FACEIMG'].image = FACE_IMG[name]


def set_leds(color, strength_light, strength_face=3.0, vent=2.5):
    if WRECK:
        return
    toon.set_light(M_LIGHT, color, strength_light)
    toon.set_light(M_FACE, color, strength_face)
    toon.set_light(M_VENT, VENT_WARM, vent)


def head_pose(yaw=0.0, pitch=0.0, droop=0.0):
    """Как в игре: поворот головы вокруг вертикали, затем наклон вокруг её оси X; антенна — вокруг своей оси X."""
    PV['HeadPivot'].rotation_euler = (math.radians(pitch), 0, math.radians(yaw))
    PV['Antenna'].rotation_euler = (Euler(ANT_ROT).to_matrix() @ Matrix.Rotation(math.radians(droop), 3, 'X')).to_euler()


def pose_reset(heading=28.0, night=False):
    for o in [ROOT] + list(desc(ROOT)):
        if o.name in REST:
            o.matrix_basis = REST[o.name].copy()
        if o.type == 'MESH':
            o.hide_render = False
    ROOT.rotation_euler = (0, 0, math.radians(heading))
    set_face('off' if WRECK else 'idle')
    set_leds(LED_NIGHT if night else LED_DAY, 2.5)
    P.set_mode(night)
    bpy.context.view_layer.update()


def pose_squat(deg=12.0):
    """Подготовка к рывку: приседает на задние колёса вокруг RearAxle, злая рожица, огни ярче."""
    base = ROOT.matrix_world.copy()
    ROOT.matrix_world = base @ Matrix.Translation(AXLE) @ Matrix.Rotation(math.radians(-deg), 4, 'X') @ Matrix.Translation(-AXLE)
    set_face('angry')
    set_leds(LED_NIGHT, 5.0, 4.5)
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
    """Остов (как в игре): кожух и мешок отвалились, лицо и свет погасли, голова поникла, антенна свисла."""
    for o in MOWER_MESHES:
        if o.get('node') in ('MotorCover', 'Bag'):
            o.hide_render = True
    set_face('off')
    set_leds(LED_DAY, 0.0, 0.0, 0.0)
    head_pose(8.6, 24.0, 72.0)
    bpy.context.view_layer.update()


def pose_emp():
    """ЭМИ: на экране помехи, полоса и кольцо гаснут, горячая решётка светится (по ней и бьют), антенна свисла."""
    set_face('emp')
    set_leds(LED_DAY, 0.0, 3.0, 2.5)
    head_pose(0.0, 0.0, 72.0)
    bpy.context.view_layer.update()


def want(k):
    return not args or k in args


def path_(n):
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


def to_bw(src, dst):
    """Чёрно-белый снимок (яркость по Rec.709) — проверка, что износ не совпадает по тону с полутенью."""
    a = P._load(src)
    y = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    a[..., 0] = a[..., 1] = a[..., 2] = y
    P._save(a, dst)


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


CLOSE_T = Vector((0.05, 0.20, 0.32))
SIDE_CAM = (Vector((0.25, -3.7, 0.42)), Vector((0.25, 0.0, 0.36)))

if not WRECK:
    if want('clear'):
        head_check()
    if want('closeup'):
        pose_reset(28)
        P.frame(3.8, CLOSE_T)
        P.render(path_('01_closeup_day'))
    if want('day8'):
        pose_reset(28)
        P.frame(8.0, (0.5, 0.6, 0))
        P.render(path_('02_8m_day'))
    if want('night8'):
        pose_reset(28, night=True)
        P.frame(8.0, (0.5, 0.6, 0))
        P.render(path_('03_8m_night'))
        pose_reset(28)
    for key, night, nm in (('day20', False, '04_20m_day'), ('night20', True, '05_20m_night')):
        if want(key):
            pose_reset(28, night=night)
            P.frame(20.0, (0.6, 0.8, 0))
            P.render(path_(nm))
            crop_around(path_(nm), path_(nm + '_crop_x3'), bbox_pts() + [HERO_LOC + Vector((0.3, 0.3, 1.8))], pad=24, scale=3)
            pose_reset(28)
    if want('closeup_night'):
        pose_reset(28, night=True)
        P.frame(3.8, CLOSE_T)
        P.render(path_('06_closeup_night'))
        pose_reset(28)
    if want('sil'):
        pose_reset(28)
        P.frame(3.8, CLOSE_T)
        P.silhouette(True, keep=MOWER_MESHES)
        P.render(path_('07_silhouette'))
        P.silhouette(False)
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
        P.render(path_('08_dirs20_day'))
        region = [Vector((-5.0, -2.6, 0)), Vector((6.3, -2.6, 0)), Vector((-5.0, 3.4, 0.9)), Vector((6.3, 3.4, 1.9))]
        crop_around(path_('08_dirs20_day'), path_('08_dirs20_day_x2'), region, pad=10, scale=2)
        keep = [o for mp in clones for o in mp.values() if o.type == 'MESH'] + [o for o in desc(hero) if o.type == 'MESH']
        P.silhouette(True, keep=keep)
        P.render(path_('09_dirs20_sil'))
        P.silhouette(False)
        crop_around(path_('09_dirs20_sil'), path_('09_dirs20_sil_x2'), region, pad=10, scale=2)
        for mp in clones:
            for c in mp.values():
                bpy.data.objects.remove(c, do_unlink=True)
        hero.matrix_basis = hero_rest
        pose_reset(28)
    if want('side'):
        pose_reset(-90)
        P.look_at(*SIDE_CAM, fov_deg=30)
        P.render(path_('10_side_ground'))
    if want('rear'):
        pose_reset(205)
        P.frame(3.8, (0.0, 0.0, 0.32))
        P.render(path_('11_rear'))
        pose_reset(180)
        P.frame(8.0, (0.4, 0.5, 0))
        P.render(path_('11b_rear_8m'))
    if want('squat'):
        pose_reset(-90)
        low = pose_squat(12.0)
        P.look_at(*SIDE_CAM, fov_deg=30)
        P.render(path_('12_squat12_side'))
        pose_reset(28)
        pose_squat(12.0)
        P.frame(3.8, CLOSE_T)
        P.render(path_('13_squat12_game'))
    if want('off'):
        pose_reset(28)
        pose_off()
        P.frame(3.8, CLOSE_T)
        P.render(path_('14_off'))
        pose_reset(205)
        pose_off()
        P.frame(3.8, (0.0, 0.0, 0.32))
        P.render(path_('14b_off_rear'))
    if want('emp'):
        pose_reset(28)
        pose_emp()
        P.frame(3.8, CLOSE_T)
        P.render(path_('15_emp'))
    if want('front'):
        pose_reset(0)
        P.look_at((0.0, -2.7, 0.75), (0.0, 0.0, 0.25), fov_deg=30)
        P.render(path_('17_front_low'))
    if want('faces'):
        tiles = []
        for nm in ('idle', 'notice', 'angry', 'emp', 'off'):
            pose_reset(0)
            set_face(nm)
            hw = PV['HeadPivot'].matrix_world @ HEAD_M @ Vector((0, 0, 0))
            nrm = (PV['HeadPivot'].matrix_world.to_3x3() @ HEAD_M.to_3x3() @ Vector((0, -1, 0))).normalized()
            P.look_at(hw + nrm * 1.25 + Vector((0, 0, 0.05)), hw, fov_deg=30)
            p_ = path_('16_face_' + nm)
            P.render(p_, res=(960, 540))
            tiles.append(p_)
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
        P.montage(tiles, 3, path_('16_faces_sheet'))
        pose_reset(28)
    if want('yaw'):
        # поворот головы 0/30/60/75°: верхний ряд — сверху, нижний — с игровой камеры
        tiles = []
        for row in ('top', 'game'):
            for yaw in (0, 30, 60, 75):
                pose_reset(0 if row == 'top' else 20)
                set_face('notice')
                head_pose(yaw, 0.0, 0.0)
                bpy.context.view_layer.update()
                if row == 'top':
                    P.look_at((0.0, -0.08, 3.2), (0.0, -0.03, 0.30), fov_deg=34)
                else:
                    P.frame(2.4, (0.0, -0.05, 0.32))
                p_ = path_('18_yaw_%s_%02d' % (row, yaw))
                P.render(p_, res=(960, 540))
                tiles.append(p_)
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
        P.montage(tiles, 4, path_('18_head_yaw_sheet'))
        pose_reset(28)
    if want('bw'):
        pose_reset(28)
        P.frame(3.8, CLOSE_T)
        P.render(path_('19_closeup_for_bw'))
        to_bw(path_('19_closeup_for_bw'), path_('19_bw_closeup'))
        pose_reset(0)
        P.look_at((0.0, -2.7, 0.75), (0.0, 0.0, 0.25), fov_deg=30)
        P.render(path_('19_front_for_bw'))
        to_bw(path_('19_front_for_bw'), path_('19_bw_front'))
    if want('search'):
        # обыск остова: герой у борта на SearchStand_L, значок — в SearchPoint
        pose_reset(28)
        pose_off()
        hero = P.ST['hero']
        rest = hero.matrix_basis.copy()
        st = bpy.data.objects['pv.SearchStand_L'].matrix_world
        hero.matrix_world = Matrix.Translation(st.translation) @ st.to_quaternion().to_matrix().to_4x4()
        ico = geo.mk_obj('SearchIcon', geo.bm_ico(0.07, 2), toon_mat('Icon', color=hx('#F2B640')), None,
                         bpy.data.objects['pv.SearchPoint'].matrix_world.translation, wnormal=False)
        bpy.context.view_layer.update()
        P.frame(3.8, (0.35, 0.15, 0.4))
        P.render(path_('20_search_off'))
        bpy.data.objects.remove(ico, do_unlink=True)
        hero.matrix_basis = rest
        pose_reset(28)
else:
    WT = Vector((0.1, 0.15, 0.25))
    if want('wclose'):
        pose_reset(28)
        P.frame(3.8, WT)
        P.render(path_('W01_wreck_closeup_day'))
    if want('w8'):
        pose_reset(28)
        P.frame(8.0, (0.5, 0.6, 0))
        P.render(path_('W02_wreck_8m_day'))
    if want('wnight'):
        pose_reset(28, night=True)
        P.frame(8.0, (0.5, 0.6, 0))
        P.render(path_('W03_wreck_8m_night'))
        pose_reset(28)
    if want('w20'):
        pose_reset(28)
        P.frame(20.0, (0.6, 0.8, 0))
        P.render(path_('W04_wreck_20m_day'))
        crop_around(path_('W04_wreck_20m_day'), path_('W04_wreck_20m_day_crop_x3'),
                    bbox_pts() + [HERO_LOC + Vector((0.3, 0.3, 1.8))], pad=24, scale=3)
    if want('wsil'):
        pose_reset(28)
        P.frame(3.8, WT)
        P.silhouette(True, keep=MOWER_MESHES)
        P.render(path_('W05_wreck_silhouette'))
        P.silhouette(False)
    if want('wstage2'):
        pose_reset(28)
        for o in MOWER_MESHES:
            if o.get('node') == 'MotorCover':
                o.hide_render = True
        P.frame(3.8, WT)
        P.render(path_('W06_wreck_stage2_no_cover'))
        pose_reset(28)
    if want('wside'):
        pose_reset(-90)
        P.look_at(*SIDE_CAM, fov_deg=30)
        P.render(path_('W07_wreck_side_ground'))
        pose_reset(160)
        P.frame(3.8, WT)
        P.render(path_('W08_wreck_rear'))
print('BUILD DONE')

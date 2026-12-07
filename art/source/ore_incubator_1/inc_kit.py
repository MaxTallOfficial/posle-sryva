# Общие помощники рудного инкубатора (ore_incubator_1…3): друзы руды трёх форм, их материал, отсвет раствора.
# Подключение (в ore_incubator_2 и _3 — так же):
#   sys.path.insert(0, os.path.join(HERE, '..', 'garage_1')); sys.path.insert(0, os.path.join(HERE, '..', 'ore_incubator_1'))
#   import p2c_kit as C, inc_kit as I
# Форма друзы — своя на каждом уровне: ур. 1 — шестигранные призмы, ур. 2 — октаэдры, ур. 3 — иглы.
import math, random
import bmesh
from mathutils import Vector, Matrix
from lib import build_kit as K, kit_p2 as K2, items_s2 as IT, geo
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, combxyz, vm, world_normal, put
import p2c_kit as C


def _dir(tilt, az):
    """поворот оси Z: наклон tilt° в сторону az°"""
    return Matrix.Rotation(math.radians(az), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'Y')


def prism(r, h, tip=0.28, seg=6, skew=0.0, rnd=None):
    """призма с острой скошенной верхушкой, низ открыт (сидит в друзе): seg × 3 + … треугольников"""
    bm = bmesh.new()
    geo.layers(bm)
    a0 = rnd.uniform(0, 1.0) if rnd else 0.0
    ring = lambda rr, z, sk: [bm.verts.new((rr * math.cos(a0 + 2 * math.pi * k / seg), rr * math.sin(a0 + 2 * math.pi * k / seg),
                                            z + sk * math.cos(2 * math.pi * k / seg))) for k in range(seg)]
    a, b = ring(r * 0.82, 0.0, 0.0), ring(r, h * (1 - tip), r * 0.5 * skew)
    top = bm.verts.new((r * 0.25 * skew, 0.0, h))
    for k in range(seg):
        j = (k + 1) % seg
        bm.faces.new((a[k], a[j], b[j], b[k]))
        bm.faces.new((b[k], b[j], top))
    bm.normal_update()
    return bm


def octa(r, h, rnd):
    """октаэдр (8 граней), чуть вытянутый, вершина срезана наискось"""
    bm = bmesh.new()
    geo.layers(bm)
    a0 = rnd.uniform(0, 1.5)
    ring = [bm.verts.new((r * math.cos(a0 + math.pi / 2 * k), r * math.sin(a0 + math.pi / 2 * k), rnd.uniform(-0.06, 0.06) * h)) for k in range(4)]
    t, b = bm.verts.new((rnd.uniform(-0.1, 0.1) * r, rnd.uniform(-0.1, 0.1) * r, h * 0.56)), bm.verts.new((0, 0, -h * 0.44))
    for k in range(4):
        j = (k + 1) % 4
        bm.faces.new((ring[k], ring[j], t))
        bm.faces.new((ring[j], ring[k], b))
    bm.normal_update()
    return bm


def octas(c, h, n=9, seed=0, M=None):
    """друза октаэдров: главный h и венец помельче, вросших друг в друга, остриями наружу"""
    rnd = random.Random(seed)
    out = []
    for k in range(n):
        hh = h if k == 0 else h * rnd.uniform(0.45, 0.78)
        bm = octa(hh * rnd.uniform(0.36, 0.42), hh, rnd)
        az = 360.0 * (k + rnd.uniform(-0.2, 0.2)) / max(1, n - 1)
        geo.move(bm, Vector((0, 0, hh * 0.42)))
        bm.transform(_dir(rnd.uniform(0, 8) if k == 0 else rnd.uniform(38, 72), az))
        if k:
            geo.move(bm, Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0)) * h * rnd.uniform(0.08, 0.2))
        out.append(bm)
    bm = K.merge(*out)
    if M is not None:
        bm.transform(M)
    geo.move(bm, Vector(c))
    return bm


def druse(c, h, n=7, seed=0, spread=0.1, kind='prism', lean=42.0, M=None):
    """друза в точке c: главный кристалл h и венец помельче вокруг; растёт вверх (+Z) или по матрице M"""
    rnd = random.Random(seed)
    out = []
    for k in range(n):
        main = k == 0
        az = 360.0 * k / max(1, n - 1) + rnd.uniform(-22, 22)
        hh = h if main else h * rnd.uniform(0.42, 0.78)
        tilt = rnd.uniform(0, 7) if main else lean * rnd.uniform(0.55, 1.15)
        if kind == 'prism':
            bm = prism(hh * rnd.uniform(0.15, 0.2), hh, rnd.uniform(0.2, 0.34), 6, rnd.uniform(-0.7, 0.7), rnd)
        elif kind == 'column':                          # вытянутая четырёхгранная призма с короткой верхушкой
            bm = prism(hh * rnd.uniform(0.12, 0.16), hh, rnd.uniform(0.1, 0.18), 4, rnd.uniform(-0.5, 0.5), rnd)
        else:                                            # игла
            bm = prism(hh * rnd.uniform(0.08, 0.11), hh, rnd.uniform(0.55, 0.75), 5, 0.0, rnd)
        bm.transform(_dir(tilt, az))
        if not main:
            geo.move(bm, Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0)) * spread * rnd.uniform(0.5, 1.0))
        out.append(bm)
    bm = K.merge(*out)
    if M is not None:
        bm.transform(M)
    geo.move(bm, Vector(c))
    return bm


def facets(lo=0.62, hi=1.38, glint='#F4F8FA', seed=0.0):
    """каждая грань кристалла — своего тона (по направлению нормали), самые удачные — почти белый блеск"""
    def ex(nt, p, n, c):
        nrm = world_normal(nt)
        q = vm(nt, 'FLOOR', vm(nt, 'ADD', vm(nt, 'MULTIPLY', nrm, (2.6, 2.6, 2.6)), (seed + 0.37, 0.71, 0.13)))
        x, y, z = sepxyz(nt, q)
        w = C._white(nt, x, fm(nt, 'ADD', y, fm(nt, 'MULTIPLY', z, 7.0)), 1.0 + seed)
        c = C._mulk(nt, c, maprange(nt, w, 0.0, 1.0, lo, hi))
        return mixc(nt, maprange(nt, w, 0.8, 0.84, 0.0, 0.7), c, hx(glint))
    return ex


def spill(centers, r0, r1, col='#8FD0F2', amt=0.4):
    """холодный отсвет раствора на соседних деталях: голубее к центрам ванн"""
    def ex(nt, p, n, c):
        m_ = None
        for q in centers:
            k = maprange(nt, vm(nt, 'DISTANCE', p, tuple(q)), r0, r1, amt, 0.0)
            m_ = k if m_ is None else fm(nt, 'MAXIMUM', m_, k)
        return mixc(nt, m_, c, hx(col))
    return ex


def crystal_mat(name, base, seed=0.0, under=None, tile='ore_iron_rock', contrast=0.45, **kw):
    """материал друзы: блестящая руда на плитке руды (рисунок — прожилки), каждая грань своего тона"""
    K.PAL['ore_x'] = (tile, base, 0.12, 0.5, dict(under=under or base, fade=base), dict(contrast=contrast, bump=0.1, cav=0.35, edge=0.6, edge_col='#EEF3F6'))
    return K2.mat_x('ore_x', name=name, dirt=0.0, fade=0.0, extra=facets(seed=seed, **kw), spec=dict(hi=2.2, lo=0.3, keep=None))


def crystal_neutral(seed=0.0, emit=0.05):
    """IncCrystal — общий материал друз всех инкубаторов: светлая нейтральная картинка без цвета, грани контрастные
    (тёмные и почти белые), слабое свечение. В .glb — отдельный материал IncCrystal: игра красит его под руду
    через baseColorFactor (и при желании emissiveFactor) на узлах crystal_k."""
    K.PAL['ore_n'] = ('ore_iron_rock', '#D2D5D9', 0.1, 0.4, dict(under='#C4C8CC', fade='#D8DBDE'),
                      dict(contrast=0.25, bump=0.08, cav=0.2, edge=0.7, edge_col='#FFFFFF'))
    m = K2.mat_x('ore_n', name='IncCrystal', dirt=0.0, fade=0.0, extra=facets(lo=0.42, hi=1.3, seed=seed), spec=dict(hi=2.4, lo=0.3, keep=None))
    g = m.node_tree.nodes.get('TOON')
    if g is not None and not g.inputs['Emit'].is_linked:
        g.inputs['Emit'].default_value = (emit, emit, emit, 1.0)
    return m

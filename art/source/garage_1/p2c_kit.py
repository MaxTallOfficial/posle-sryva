# Общие помощники гаражей (garage_1, garage_2) и рудных инкубаторов (ore_incubator_1…3), круг качества 2026-12-07.
# Общий lib/ не меняем — своё лежит здесь; остальные модели партии подключают файл так же:
#   sys.path.insert(0, os.path.join(HERE, '..', 'garage_1')); import p2c_kit as C
# Что здесь:
#   рисунки нодами (extra для K2.mat_x): corr (гофр), sheet_tint (разнотон листов), seams (стыки панелей), drips
#     (потёки сверху вниз), tracks (колея), rust_low (ржавчина у низа пятнами), block_tint (разнотон кладки), stripes_diag;
#   add_bump       — свой рельеф (гофр, ламели) поверх рельефа фактуры;
#   glow_mat       — светящийся материал с рисунком свечения (раствор с пузырьками, а не белая заливка);
#   framed / rod / path_tube — деталь в своём кадре: фактура и прокат идут вдоль трубы, балки;
#   block_skin     — лицо кладки: блок — низкая усечённая пирамидка, скосы ловят свет;
#   cull_inner     — пометить невидимые грани (внутри других тел, в узких щелях): их удалит выгрузка до развёртки;
#   part_tris      — треугольники по деталям.
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from lib import build_kit as K, kit_p2 as K2, items_s2 as IT, geo, shelter as SH, toon
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, combxyz, vm, texco, put

TAU = 2 * math.pi


# ---------- рисунки нодами ----------
def _mulk(nt, c, k):
    return mixc(nt, 1.0, c, combxyz(nt, k, k, k), 'MULTIPLY')


def _white(nt, a, b, seed=3.0):
    w = nt.nodes.new('ShaderNodeTexWhiteNoise')
    w.noise_dimensions = '3D'
    nt.links.new(combxyz(nt, a, b, seed), w.inputs['Vector'])
    return w.outputs['Value']


def corr(axis, period, amt):
    """гофр: полосы света ±amt поперёк оси axis"""
    ai = 'xyz'.index(axis)

    def ex(nt, p, n, c):
        s = fm(nt, 'SINE', fm(nt, 'MULTIPLY', sepxyz(nt, p)[ai], TAU / period))
        return _mulk(nt, c, maprange(nt, s, -1.0, 1.0, 1.0 - amt, 1.0 + amt))
    return ex


def corr_h(axis, period):
    ai = 'xyz'.index(axis)

    def h(nt):
        return fm(nt, 'SINE', fm(nt, 'MULTIPLY', sepxyz(nt, texco(nt).outputs['Object'])[ai], TAU / period))
    return h


def add_bump(mat, fn, k):
    """к рельефу фактуры добавить свой: высота fn(nt) × k"""
    nt = mat.node_tree
    bn = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBump')
    src = bn.inputs['Height'].links[0].from_socket if bn.inputs['Height'].is_linked else 0.0
    nt.links.new(fm(nt, 'ADD', src, fm(nt, 'MULTIPLY', fn(nt), k)), bn.inputs['Height'])
    return mat


def sheet_tint(axis, step, off=0.0, lo=0.92, hi=1.05, seam=0.03, seam_col='#6E757B', seam_amt=0.45, cross=None):
    """листы обшивки вдоль оси axis через step м: у каждого свой тон, на стыке — тёмная линия нахлёста;
    cross = (ось, шаг, сдвиг) — второй ряд листов (стык поперёк)"""
    ai = 'xyz'.index(axis)

    def ex(nt, p, n, c):
        s = sepxyz(nt, p)
        u = fm(nt, 'DIVIDE', fm(nt, 'ADD', s[ai], off + 50 * step), step)
        row = 0.0
        if cross:
            v = fm(nt, 'DIVIDE', fm(nt, 'ADD', s['xyz'.index(cross[0])], cross[2] + 50 * cross[1]), cross[1])
            row = fm(nt, 'FLOOR', v)
        c = _mulk(nt, c, maprange(nt, _white(nt, fm(nt, 'FLOOR', u), row), 0.0, 1.0, lo, hi))
        ln = maprange(nt, fm(nt, 'FRACT', u), 0.0, seam / step, 1.0, 0.0)
        if cross:
            ln = fm(nt, 'MAXIMUM', ln, maprange(nt, fm(nt, 'FRACT', v), 0.0, seam / cross[1], 1.0, 0.0))
        return mixc(nt, fm(nt, 'MULTIPLY', ln, seam_amt), c, hx(seam_col))
    return ex


def seams(axis, step, w=0.025, amt=0.5, col='#6E6A62', off=0.0):
    """стыки бетонных плит: тёмные линии поперёк оси axis через step м"""
    ai = 'xyz'.index(axis)

    def ex(nt, p, n, c):
        f = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', sepxyz(nt, p)[ai], off + 50 * step), step))
        d = fm(nt, 'MINIMUM', f, fm(nt, 'SUBTRACT', 1.0, f))
        return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, d, w * 0.5 / step, w / step, 1.0, 0.0), amt), c, hx(col))
    return ex


def drips(z_top, length, col='#7C6A56', amt=0.35, scale=2.4, thr=0.52, seed=0.0, stretch=(1.0, 1.0, 0.04)):
    """потёки сверху вниз от высоты z_top: широкие редкие языки, слабеют к низу; stretch — вдоль чего тянутся (на арке — по дуге)"""
    def ex(nt, p, n, c):
        z = sepxyz(nt, p)[2]
        nz = noise(nt, p, scale, 2.0, (seed, 3.0, 1.0), stretch=stretch)
        k = fm(nt, 'MULTIPLY', maprange(nt, nz, thr, thr + 0.12, 0.0, 1.0),
               fm(nt, 'MULTIPLY', maprange(nt, z, z_top - length, z_top, 0.0, 1.0), maprange(nt, z, z_top, z_top + 0.03, 1.0, 0.0)))
        return mixc(nt, fm(nt, 'MULTIPLY', k, amt), c, hx(col))
    return ex


def tracks(xs, w, y0, y1, col='#5E5A52', amt=0.45):
    """колея: тёмные размытые полосы вдоль Y у x из xs, рваные шумом"""
    def ex(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        m_ = None
        nz = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, p, 2.2, 2.0, (3.0, 1.0, 5.0)), 0.5), w * 0.55)
        for x0 in xs:
            d = fm(nt, 'ABSOLUTE', fm(nt, 'ADD', fm(nt, 'SUBTRACT', x, x0), nz))
            k = maprange(nt, d, w * 0.25, w * 0.5, 1.0, 0.0)
            m_ = k if m_ is None else fm(nt, 'MAXIMUM', m_, k)
        m_ = fm(nt, 'MULTIPLY', m_, maprange(nt, y, y0, y1, 0.0, 1.0))
        br = maprange(nt, noise(nt, p, 3.0, 2.0, (7.0, 2.0, 1.0)), 0.35, 0.6, 0.4, 1.0)
        return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', m_, br), amt), c, hx(col))
    return ex


def rust_low(z1=0.45, col='#7A4E34', amt=0.85, z0=0.0):
    """ржавчина у низа крупными пятнами (краска облезла от луж и снега)"""
    def ex(nt, p, n, c):
        z = fm(nt, 'SUBTRACT', sepxyz(nt, p)[2], z0)
        nz = noise(nt, p, 1.7, 2.0, (2.0, 5.0, 1.0))
        k = maprange(nt, fm(nt, 'ADD', z, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', nz, 0.5), z1 * 2.2)), z1 * 0.45, z1 * 0.6, 1.0, 0.0)
        return mixc(nt, fm(nt, 'MULTIPLY', k, amt), c, hx(col))
    return ex


def block_tint(u0, z0, bl=0.4, bh=0.2, axis='x', lo=0.84, hi=1.08):
    """разнотон кладки: у каждого блока своя яркость (тот же шаг и перевязка, что у block_skin)"""
    def ex(nt, p, n, c):
        xyz = dict(zip('xyz', sepxyz(nt, p)))
        row = fm(nt, 'FLOOR', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', xyz['z'], z0 - 20 * bh), bh))
        u = fm(nt, 'ADD', fm(nt, 'SUBTRACT', xyz[axis], u0 - 20 * bl), fm(nt, 'MULTIPLY', fm(nt, 'MODULO', row, 2.0), bl / 2))
        k = maprange(nt, _white(nt, fm(nt, 'FLOOR', fm(nt, 'DIVIDE', u, bl)), row), 0.0, 1.0, lo, hi)
        return _mulk(nt, c, k)
    return ex


def paint_rect(a, b, a0, a1, b0, b1, col, amt=0.9, wear=0.0, seed=1.0):
    """прямоугольник краски на плоскости осей a, b (полоса, цифра, табличка) — в текстуре"""
    def ex(nt, p, n, c):
        xyz = dict(zip('xyz', sepxyz(nt, p)))
        k = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', maprange(nt, xyz[a], a0 - 0.004, a0 + 0.004, 0.0, 1.0),
                                  maprange(nt, xyz[a], a1 - 0.004, a1 + 0.004, 1.0, 0.0)),
               fm(nt, 'MULTIPLY', maprange(nt, xyz[b], b0 - 0.004, b0 + 0.004, 0.0, 1.0),
                  maprange(nt, xyz[b], b1 - 0.004, b1 + 0.004, 1.0, 0.0)))
        if wear:
            k = fm(nt, 'MULTIPLY', k, maprange(nt, noise(nt, p, 5.0, 2.0, (seed, 9.0, 2.0)), 0.5 - 0.16 * wear, 0.62, 1.0, 1.0 - wear))
        return mixc(nt, fm(nt, 'MULTIPLY', k, amt), c, hx(col))
    return ex


def stripes_diag(a, b, pitch=0.2, col_a='#E8B41E', col_b='#222327'):
    """жёлто-чёрные полосы под 45° по всей детали"""
    def ex(nt, p, n, c):
        xyz = dict(zip('xyz', sepxyz(nt, p)))
        s = fm(nt, 'FRACT', fm(nt, 'ADD', 50.0, fm(nt, 'DIVIDE', fm(nt, 'ADD', xyz[a], xyz[b]), pitch)))
        return mixc(nt, maprange(nt, s, 0.48, 0.52, 0.0, 1.0), hx(col_a), hx(col_b))
    return ex


# ---------- свечение с рисунком ----------
def glow_mat(name, fn, base='#E8F2F6', strength=3.0):
    """светящийся материал: fn(nt, p) → линейный цвет свечения до умножения на силу 3 (0…0,4). Рисунок уходит в
    карту <модель>_emit; материал .glb — name. Общую яркость и цвет состояния задаёт игра."""
    def build(nt, g):
        p = texco(nt).outputs['Object']
        put(nt, g.inputs['Emit'], fn(nt, p))
        g.inputs['EmitStrength'].default_value = strength
        return hx(base)
    m = toon.toon_mat(name, build=build)
    m.node_tree.nodes['TOON'].inputs['EmitStrength'].default_value = strength        # toon_mat сбрасывает несвязанную силу
    return m


def gravel(scale=11.0, gap='#2E2C29', lo=0.7, hi=1.35):
    """щебень: камешки разного тона, тёмные щели между ними"""
    def ex(nt, p, n, c):
        v = nt.nodes.new('ShaderNodeTexVoronoi')
        v.inputs['Scale'].default_value = scale
        put(nt, v.inputs['Vector'], p)
        x, y, z = sepxyz(nt, v.outputs['Color'])
        c = _mulk(nt, c, maprange(nt, x, 0.0, 1.0, lo, hi))
        e = nt.nodes.new('ShaderNodeTexVoronoi')
        e.feature = 'DISTANCE_TO_EDGE'
        e.inputs['Scale'].default_value = scale
        put(nt, e.inputs['Vector'], p)
        return mixc(nt, maprange(nt, e.outputs['Distance'], 0.02, 0.16, 0.85, 0.0), c, hx(gap))
    return ex


def liquid(deep, mid, foam, scale=5.0, seed=0.0, bub=0.13):
    """раствор: тёмная глубина → светлые разводы, пузырьки россыпью кружков с тёмной каймой"""
    def fn(nt, p):
        a = noise(nt, p, scale * 0.5, 2.0, (seed, 1.0, 4.0))
        c = mixc(nt, maprange(nt, a, 0.35, 0.66, 0.0, 1.0), deep, mid)
        v = nt.nodes.new('ShaderNodeTexVoronoi')
        v.feature = 'F1'
        v.voronoi_dimensions = '2D'
        v.inputs['Scale'].default_value = scale * 1.7
        put(nt, v.inputs['Vector'], vm(nt, 'ADD', p, (seed, seed * 0.7, 0.0)))
        d = v.outputs['Distance']
        big = maprange(nt, noise(nt, p, scale * 0.45, 1.0, (9.0, seed, 2.0)), 0.42, 0.58, 0.35, 1.0)
        r = fm(nt, 'MULTIPLY', big, bub * 2.0)
        rim = fm(nt, 'MULTIPLY', fm(nt, 'LESS_THAN', d, r), fm(nt, 'GREATER_THAN', d, fm(nt, 'MULTIPLY', r, 0.62)))
        core = fm(nt, 'LESS_THAN', d, fm(nt, 'MULTIPLY', r, 0.62))
        c = mixc(nt, fm(nt, 'MULTIPLY', core, 0.35), c, foam)
        return mixc(nt, fm(nt, 'MULTIPLY', rim, 0.9), c, foam)
    return fn


# ---------- детали в своём кадре ----------
def framed(B, nm, bm, F, mats, nd='base', **kw):
    """bm — в осях модели; F — кадр детали: фактура и её along / axis считаются в осях F"""
    bm.transform(F.inverted())
    ob = B.add(nm, bm, mats, nd, **kw)
    bpy.context.view_layer.update()
    ob.matrix_world = B.it.root.matrix_world @ F
    return ob


def axis_frame(axis, c=(0, 0, 0)):
    """кадр, у которого локальная X смотрит вдоль оси модели axis"""
    R = {'X': Matrix.Identity(4), 'Y': Matrix.Rotation(math.radians(90), 4, 'Z'), 'Z': Matrix.Rotation(math.radians(-90), 4, 'Y')}[axis]
    return Matrix.Translation(c) @ R


def rtube(pts, r, seg=12, cap=False):
    """труба без подъёма сегментов (seg — как сказано)"""
    return K.HQ['raw_tube']([tuple(p) for p in pts], r, seg, cap)


def ring(c, R, w, t, axis='Z', segs=64):
    """плоский обруч-полоса: радиально t, вдоль оси w"""
    bm = K2.band_arc(R, w, t, 0.0, 360.0, segs)
    if axis == 'Y':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    elif axis == 'X':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    geo.move(bm, Vector(c))
    return bm


def lathe(prof, c=(0, 0, 0), axis='Z', seg=64, cap0=True, cap1=True):
    """тело вращения [(r, h)] вокруг axis от точки c; 'Y' — высота h идёт в −Y (к фасаду)"""
    bm = K.HQ['raw_lathe'](prof, seg, cap0=cap0, cap1=cap1)
    if axis == 'Y':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    elif axis == 'X':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    geo.move(bm, Vector(c))
    return bm


def wheel(c, R_, axis='Y', tube=0.012, seg=32, rseg=5, spokes=3):
    """маленький штурвал вентиля (меньше 20 см): обод seg × rseg, спицы-бруски, ступица 12"""
    parts = [K.HQ['raw_torus'](R_, tube, seg=seg, rseg=rseg), K.HQ['raw_lathe']([(R_ * 0.24, -tube * 1.4), (R_ * 0.24, tube * 1.4), (0.0, tube * 1.8)], 12, cap0=False)]
    for k in range(spokes):
        a = TAU * k / spokes
        parts.append(K.HQ['raw_tube']([(0, 0, 0), (R_ * math.cos(a), R_ * math.sin(a), 0)], tube * 0.8, 4, cap=False))
    bm = IT.merge(*parts)
    if axis == 'X':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'Y'))
    elif axis == 'Y':
        bm.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
    geo.move(bm, Vector(c))
    return bm


# ---------- кладка ----------
def block_skin(u0, u1, z0, rows, plane, side, axis='X', bl=0.4, bh=0.2, d=0.016, gap=0.006, holes=(), shift=0):
    """лицевая сторона кладки с перевязкой поверх сердечника стены: блок — низкая усечённая пирамидка (10 треугольников).
    axis 'X' — стена вдоль X, лицо на y = plane, наружу side (±1 по Y); 'Y' — вдоль Y, лицо на x = plane;
    holes — проёмы (a0, a1, z_lo, z_hi); shift — с какого ряда начинается перевязка"""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    for i in range(rows):
        zl, zh = z0 + i * bh, z0 + (i + 1) * bh
        free = [(u0, u1)]
        for a0, a1, hl, hh in holes:
            if hl < zh - 0.02 and hh > zl + 0.02:
                nf = []
                for s, e in free:
                    if a1 <= s or a0 >= e:
                        nf.append((s, e))
                        continue
                    if a0 > s:
                        nf.append((s, a0))
                    if a1 < e:
                        nf.append((a1, e))
                free = nf
        for s, e in free:
            x = u0 - (0.0 if (i + shift) % 2 == 0 else bl / 2)
            while x < e - 1e-4:
                a, b = max(x, s), min(x + bl, e)
                x += bl
                if b - a < 0.05:
                    continue
                k = d * 0.85
                o = [(a + gap, zl + gap), (b - gap, zl + gap), (b - gap, zh - gap), (a + gap, zh - gap)]
                q = [(a + gap + k, zl + gap + k), (b - gap - k, zl + gap + k), (b - gap - k, zh - gap - k), (a + gap + k, zh - gap - k)]

                def V(uv, dd):
                    return bm.verts.new((uv[0], plane + side * dd, uv[1]) if axis == 'X' else (plane + side * dd, uv[0], uv[1]))
                lo, hi = [V(p, 0.0) for p in o], [V(p, d) for p in q]
                fs = [bm.faces.new(hi)]
                for j in range(4):
                    f = bm.faces.new((lo[j], lo[(j + 1) % 4], hi[(j + 1) % 4], hi[j]))
                    f[elay] = 1.0
                    fs.append(f)
                fs[0].normal_update()
                if side * (fs[0].normal.y if axis == 'X' else fs[0].normal.x) < 0:
                    for f in fs:
                        f.normal_flip()
    bm.normal_update()
    return bm


# ---------- невидимые грани ----------
def cull_inner(B, far=0.22, step=0.22, rays=22):
    """Пометить 'cull' грани, которых не видно: ни из одной точки грани луч вверх-вбок не уходит дальше far (упирается в
    соседнюю деталь или идёт внутри чужого тела). Подвижные узлы друг друга и базу не закрывают.
    Свойства детали: noocc — не закрывает других (плёнка, лист без толщины); nocull — не трогать."""
    bpy.context.view_layer.update()
    groups = {}
    for o in B.it.parts:
        nd = o.get('node')
        groups.setdefault('base' if nd in ('base', 'Details') else nd, []).append(o)
    dirs = []
    for k in range(rays * 2):                                # спираль Фибоначчи по сфере
        z = 1 - (2 * k + 1) / (rays * 2)
        a = k * 2.399963
        s = math.sqrt(1 - z * z)
        dirs.append(Vector((s * math.cos(a), s * math.sin(a), z)))
    dirs = [d for d in dirs if d.z > -0.15]
    total = culled = 0
    for g, obs in groups.items():
        V, F = [], []
        for o in obs:
            if o.get('noocc'):
                continue
            off = len(V)
            V += [o.matrix_world @ v.co for v in o.data.vertices]
            F += [tuple(off + i for i in p.vertices) for p in o.data.polygons]
        if not F:
            continue
        bvh = BVHTree.FromPolygons(V, F)
        rnd = random.Random(5)
        for o in obs:
            me = o.data
            at = me.attributes.get('cull') or me.attributes.new('cull', 'INT', 'FACE')
            vals = [0] * len(me.polygons)
            at.data.foreach_get('value', vals)
            M, N = o.matrix_world, o.matrix_world.to_3x3()
            for p in me.polygons:
                t = len(p.vertices) - 2
                total += t
                if vals[p.index] or o.get('nocull'):
                    continue
                n = (N @ p.normal).normalized()
                vs = [M @ me.vertices[i].co for i in p.vertices]
                c = sum(vs, Vector()) / len(vs)
                pts = [c] + [v.lerp(c, 0.06) for v in vs[:16]]
                for _ in range(min(60, int(p.area / (step * step)) * 2)):
                    i = rnd.randrange(len(vs))
                    a, b = rnd.random(), rnd.random()
                    if a + b > 1:
                        a, b = 1 - a, 1 - b
                    pts.append(c + (vs[i] - c) * a * 0.98 + (vs[(i + 1) % len(vs)] - c) * b * 0.98)
                seen = False
                for q in pts:
                    q = q + n * 0.002
                    for d in dirs:
                        if d.dot(n) < 0.08:
                            continue
                        h = bvh.ray_cast(q, d, 40.0)
                        if h[0] is None or (h[1].dot(d) < 0 and h[3] > far):
                            seen = True
                            break
                    if seen:
                        break
                if not seen:
                    vals[p.index] = 1
                    culled += t
            at.data.foreach_set('value', vals)
            me.update()
    print('CULL_INNER %s %d из %d' % (B.name, culled, total))


def part_tris(B, top=25):
    """треугольники после отсева днищ и невидимых граней — как в .glb"""
    rows = []
    for o in B.it.parts:
        me = o.data
        at = me.attributes.get('cull')
        N = o.matrix_world.to_3x3()
        n = sum(len(p.vertices) - 2 for p in me.polygons
                if not (at is not None and at.data[p.index].value) and (N @ p.normal).normalized().z >= -0.6)
        rows.append((n, o.name, o.get('node')))
    rows.sort(reverse=True)
    for t, nm, nd in rows[:top]:
        print('PART %6d %-40s %s' % (t, nm, nd))
    nodes = {}
    for t, nm, nd in rows:
        nodes[nd] = nodes.get(nd, 0) + t
    print('PARTS_TOTAL', B.name, sum(r[0] for r in rows), sorted(nodes.items(), key=lambda kv: -kv[1]))


def bounds(B):
    """габариты и запас до края площадки"""
    bpy.context.view_layer.update()
    P = [o.matrix_world @ v.co for o in B.it.parts for v in o.data.vertices]
    lo = [min(p[i] for p in P) for i in range(3)]
    hi = [max(p[i] for p in P) for i in range(3)]
    W, D = B.size
    print('BOUNDS %s x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f | до края площадки: запад %.2f восток %.2f юг %.2f север %.2f' % (
        B.name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], lo[0] + W / 2, W / 2 - hi[0], lo[1] + D / 2, D / 2 - hi[1]))


def finish(B, path):
    cull_inner(B)
    part_tris(B)
    bounds(B)
    B.save(path)

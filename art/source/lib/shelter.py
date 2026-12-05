# Постройки убежища («самострой»): дерево (строганое, старое, свежие брёвна), профлист, балки и брёвна между
# двумя точками, выпуклые плашки с толщиной; для превью — земля двора убежища и болванка героя с руками в позе
# «работа у стола».
# Новый файл общего набора: существующие модули lib не меняет, только пользуется ими.
#
# Договорённость: у каждой деревянной детали волокна идут вдоль её локальной оси X (балки, доски и брёвна
# строятся вдоль X и поворачиваются объектом). Грязь снизу и выгорание сверху считаются в координатах модели.
# Свойство объекта 'tone' (0..1) — свой оттенок детали, чтобы доски не были одинаковыми; копии при запекании
# получают те же свойства, поэтому запечённое совпадает с превью.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from .nodes import hx, S, put, fm, mixc, vm, maprange, noise, sepxyz, combxyz, texco, world_normal
from . import toon, geo, preview as P


# ---------- узлы ----------
def obj_attr(nt, name):
    a = nt.nodes.new('ShaderNodeAttribute')
    a.attribute_type = 'OBJECT'
    a.attribute_name = name
    return a.outputs['Fac']


def geo_attr(nt, name):
    a = nt.nodes.new('ShaderNodeAttribute')
    a.attribute_type = 'GEOMETRY'
    a.attribute_name = name
    return a.outputs['Fac']


def crevice_moss(nt, p, c, moss, seed=0.0):
    """Мох в щелях (затенение на малом радиусе), пятнами — как в toon.worn()."""
    aon = nt.nodes.new('ShaderNodeAmbientOcclusion')
    aon.samples = 8
    aon.only_local = False
    aon.inputs['Distance'].default_value = moss.get('dist', 0.03)
    crev = maprange(nt, aon.outputs['AO'], moss.get('hi', 0.8), moss.get('lo', 0.5), 0.0, 1.0)
    mn = noise(nt, p, moss.get('scale', 6.0), 2.0, (seed + 2.0, 9.0, 3.0))
    brk = maprange(nt, mn, moss.get('brk', 0.46), moss.get('brk', 0.46) + 0.08, 0.0, 1.0)
    mcol = mixc(nt, maprange(nt, noise(nt, p, 16.0, 1.0, (1.0, seed, 0)), 0.4, 0.6, 0.0, 1.0),
                moss.get('col', hx('#66733A')), moss.get('col2', hx('#8A9448')))
    return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', crev, brk), moss.get('amt', 1.0), clamp=True), c, mcol)


# ---------- дерево ----------
def wood(base, dark, fade, dirt, zlow, zhigh, grain=0.10, gscale=2.5, seed=0.0, tone=0.25, tone_col=None,
         edge_col=None, edge_thr=0.45, fade_amt=0.6, dirt_amt=0.8, knots=0.0, cracks=None, moss=None,
         stains=None, extra=None, space='default'):
    """Дерево крупными пятнами (шкала износа §2.3): волокна вдоль локальной X детали, свой тон детали ('tone'),
    выгоревший верх (fade), грязь снизу (по z модели от zlow к zhigh), края (edge_col по слою 'edge'),
    сучки, трещины вдоль волокон cracks=dict(scale, width, region, col), мох в щелях moss=dict(...),
    пятна на верхних гранях stains=dict(scale, thr, col, amt). extra(nt, po, pr, c) → c."""
    def build(nt, g):
        po = texco(nt, None).outputs['Object']
        pr = texco(nt, toon._space(space)).outputs['Object']
        t = obj_attr(nt, 'tone')
        po2 = vm(nt, 'ADD', po, vm(nt, 'MULTIPLY', combxyz(nt, t, t, t), (7.3, 3.1, 5.7)))
        nz = sepxyz(nt, world_normal(nt))[2]
        n = noise(nt, pr, 2.2, 1.0, (seed, seed * 1.7, 0))
        c = mixc(nt, fm(nt, 'MULTIPLY', t, tone), base, tone_col or dark)
        # волокна: крупные полосы и тонкие прожилки, вытянуты вдоль X детали
        g1 = noise(nt, po2, gscale, 3.0, (seed, 0.3, 0.0), stretch=(0.07, 1.0, 1.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, g1, 0.36, 0.64, 0.0, 1.0), grain), c, dark)
        g2 = noise(nt, po2, gscale * 5.0, 2.0, (seed + 3.0, 1.1, 0.0), stretch=(0.05, 1.0, 1.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, g2, 0.56, 0.64, 0.0, 1.0), grain * 0.9), c, dark)
        if knots:
            kn = noise(nt, po2, 7.0, 1.0, (seed + 7.0, 2.0, 0.5), stretch=(0.8, 1.0, 1.0))
            c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, kn, 0.74, 0.76, 0.0, 1.0), knots), c,
                     mixc(nt, 1.0, dark, (0.7, 0.68, 0.66, 1), 'MULTIPLY'))
        # выгорело сверху
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, nz, 0.45, 1.0, 0.0, 1.0), fade_amt), c, fade)
        # затёртые края
        if edge_col is not None:
            em = fm(nt, 'MULTIPLY', geo_attr(nt, 'edge'), fm(nt, 'GREATER_THAN', n, edge_thr))
            c = mixc(nt, fm(nt, 'MULTIPLY', em, 0.85), c, edge_col)
        # трещины вдоль волокон: тонкие длинные линии (изолинии шума, вытянутого вдоль X), участками
        if cracks:
            cn = noise(nt, po2, cracks.get('scale', 6.0), 2.0, (seed + 5.0, 2.0, 7.0), stretch=(0.035, 1.0, 1.0))
            w = cracks.get('width', 0.02) * 0.5
            line = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', cn, 0.5)), w, w * 0.4, 0.0, 1.0)
            rg = cracks.get('region', 0.55)
            reg = maprange(nt, noise(nt, po2, 1.4, 1.0, (seed + 5.0, 2.0, 7.0)), rg, rg + 0.05, 0.0, 1.0)
            c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', line, reg), cracks.get('amt', 0.8)), c,
                     cracks.get('col', dark))
        # пятна (масло, копоть) на верхних гранях
        if stains:
            top = maprange(nt, nz, 0.7, 0.9, 0.0, 1.0)
            sn = noise(nt, pr, stains.get('scale', 2.5), 2.0, (seed + 9.0, 4.0, 2.0))
            thr = stains.get('thr', 0.64)
            sm = fm(nt, 'MULTIPLY', maprange(nt, sn, thr, thr + 0.02, 0.0, 1.0), top)
            c = mixc(nt, fm(nt, 'MULTIPLY', sm, stains.get('amt', 0.6)), c, stains.get('col', dark))
        # грязь снизу
        z = sepxyz(nt, pr)[2]
        zz = fm(nt, 'ADD', z, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', n, 0.5), (zhigh - zlow) * 0.9))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, zz, zlow, zhigh, 1.0, 0.0), dirt_amt), c, dirt)
        if moss:
            c = crevice_moss(nt, pr, c, moss, seed)
        if extra:
            c = extra(nt, po, pr, c)
        return c
    return build


def bark_strips(bark, bark_dark, amt=0.4, scale=14.0, seed=0.0):
    """extra для wood(): полосы коры на ошкуренном бревне (свежие брёвна узнаются по светлому дереву
    и остаткам коры)."""
    def ex(nt, po, pr, c):
        t = obj_attr(nt, 'tone')
        po2 = vm(nt, 'ADD', po, vm(nt, 'MULTIPLY', combxyz(nt, t, t, t), (4.1, 9.3, 2.2)))
        b = noise(nt, po2, scale, 2.0, (seed + 2.0, 5.0, 1.0), stretch=(0.04, 1.0, 1.0))
        thr = 0.5 + (0.5 - amt) * 0.4
        m = maprange(nt, b, thr, thr + 0.015, 0.0, 1.0)
        fis = noise(nt, po2, 16.0, 2.0, (seed, 3.0, 0.0), stretch=(0.08, 1.0, 1.0))
        bc = mixc(nt, maprange(nt, fis, 0.45, 0.62, 0.0, 1.0), bark, bark_dark)
        return mixc(nt, m, c, bc)
    return ex


def end_grain(base, ring, dark, dirt, zlow, zhigh, ring_step=0.022, space='default'):
    """Торец бревна или бруса: годовые кольца вокруг локальной оси X, тёмная сердцевина."""
    def build(nt, g):
        po = texco(nt, None).outputs['Object']
        pr = texco(nt, toon._space(space)).outputs['Object']
        x, y, z = sepxyz(nt, po)
        r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', y, y), fm(nt, 'MULTIPLY', z, z)))
        wob = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, po, 9.0, 1.0), 0.5), ring_step * 0.8)
        rr = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', r, wob), ring_step))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, rr, 0.75, 0.9, 0.0, 1.0), 0.6), base, ring)
        c = mixc(nt, maprange(nt, r, 0.014, 0.008, 0.0, 1.0), c, dark)
        n = noise(nt, pr, 2.2, 1.0)
        zz = fm(nt, 'ADD', sepxyz(nt, pr)[2], fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', n, 0.5), (zhigh - zlow) * 0.9))
        return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, zz, zlow, zhigh, 1.0, 0.0), 0.8), c, dirt)
    return build


# ---------- геометрия ----------
def beam_frame(p0, p1, up=(0, 0, 1), roll=0.0):
    """Кадр балки: локальная X — от p0 к p1, Z — ближе всего к up; начало — середина отрезка."""
    p0, p1 = Vector(p0), Vector(p1)
    x = (p1 - p0).normalized()
    upv = Vector(up)
    if abs(x.dot(upv.normalized())) > 0.98:
        upv = Vector((0, 1, 0)) if abs(x.y) < 0.9 else Vector((1, 0, 0))
    y = upv.cross(x).normalized()
    z = x.cross(y).normalized()
    M = Matrix((x, y, z)).transposed().to_4x4()
    if roll:
        M = M @ Matrix.Rotation(roll, 4, 'X')
    M.translation = (p0 + p1) / 2
    return M, (p1 - p0).length


def set_world(ob, M):
    if ob.parent:
        bpy.context.view_layer.update()
        ob.matrix_basis = ob.parent.matrix_world.inverted() @ M
    else:
        ob.matrix_basis = M
    return ob


def jag_end(bm, L, side=1, amount=0.06, rnd=None, pull=0.4):
    """Расщеплённый конец: вершины у торца (x ≈ side·L/2) смещаются вдоль X на случайную величину, торец
    сужается — как сломанный брус или столб."""
    rnd = rnd or random.Random(3)
    h = L / 2
    for v in bm.verts:
        if v.co.x * side > h - 1e-4:
            v.co.x += side * rnd.uniform(-amount * 0.6, amount)
            v.co.y *= 1 - pull * rnd.random()
            v.co.z *= 1 - pull * rnd.random()
    return bm


def bm_log(L, r0, r1=None, seg=9, rings=3, wobble=0.10, rnd=None, cap0=True, cap1=True, broken=None):
    """Бревно вдоль X длиной L: радиус от r0 к r1, неровное сечение (wobble — доля радиуса), торцы — материал 1.
    broken = 0 или 1 — какой конец расщеплён (зубцы, материал торца)."""
    rnd = rnd or random.Random(1)
    r1 = r0 if r1 is None else r1
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    phase = [rnd.uniform(0, 1) for _ in range(seg)]
    ringsv = []
    for i in range(rings + 1):
        t = i / rings
        x = -L / 2 + L * t
        r = r0 + (r1 - r0) * t
        ring = []
        for k in range(seg):
            a = 2 * math.pi * (k + 0.25 * phase[k]) / seg
            rr = r * (1 + wobble * (rnd.random() - 0.5))
            ring.append(bm.verts.new((x, rr * math.cos(a), rr * math.sin(a))))
        ringsv.append(ring)
    for a_, b_ in zip(ringsv, ringsv[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a_[k], a_[j], b_[j], b_[k]))
    for end, ring, cap in ((0, ringsv[0], cap0), (1, ringsv[-1], cap1)):
        if not cap:
            continue
        sgn = -1 if end == 0 else 1
        if broken == end:
            # зубцы: кольцо смещается неровно, к центру — пологий конус со щепой
            for v in ring:
                v.co.x += sgn * rnd.uniform(0.0, 0.07)
            cx = sum(v.co.x for v in ring) / seg + sgn * 0.05
            c = bm.verts.new((cx, rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01)))
            for k in range(seg):
                j = (k + 1) % seg
                f = bm.faces.new((ring[k], ring[j], c) if end == 1 else (ring[j], ring[k], c))
                f.material_index = 1
        else:
            f = bm.faces.new(ring if end == 1 else list(reversed(ring)))
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_corrugated(W, L, period=0.19, height=0.035, ny=4, lip=0.022, nx_extra=0):
    """Профлист в плоскости XY: волны поперёк X (рёбра вдоль Y — по скату), трапеция; спереди (y = 0) отогнутая
    вниз кромка lip. Лист от y = 0 до y = L, по X — по центру. Гребни помечены 'edge' (там краска стирается)."""
    n = max(1, int(round(W / period)))
    P_ = W / n
    xs, zs = [], []
    for i in range(n):
        x0 = -W / 2 + i * P_
        for f, z in ((0.0, 0.0), (0.30, 0.0), (0.50, height), (0.80, height)):
            xs.append(x0 + f * P_)
            zs.append(z)
    xs.append(W / 2)
    zs.append(0.0)
    ys = [L * j / ny for j in range(ny + 1)]
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    grid = [[bm.verts.new((x, y, z)) for x, z in zip(xs, zs)] for y in ys]
    for j in range(ny):
        for i in range(len(xs) - 1):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            if zs[i] > 0 and zs[i + 1] > 0:
                f[elay] = 1.0
    if lip > 0:
        low = [bm.verts.new((x, -0.004, z - lip)) for x, z in zip(xs, zs)]
        for i in range(len(xs) - 1):
            bm.faces.new((low[i], low[i + 1], grid[0][i + 1], grid[0][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:              # лицо листа — вверх
        f.normal_update()
    up = sum(f.normal.z for f in bm.faces)
    if up < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm


def bm_prism(pts, t, y0=0.0):
    """Плашка-многоугольник в плоскости XZ (x, z из pts), толщина t вдоль −Y от y0 (лицо смотрит в −Y)."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    back = [bm.verts.new((x, y0, z)) for x, z in pts]
    front = [bm.verts.new((x, y0 - t, z)) for x, z in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((back[i], back[j], front[j], front[i]))
        f[elay] = 1.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def mark_back(bm, axis=(0, 1, 0), thr=0.8):
    """Грани, смотрящие в axis (обычно назад, +Y), — в слой 'down': в атласе им достанется меньше места
    (bake.unwrap_atlas сжимает такие грани), но они не удаляются: постройку можно повернуть."""
    lay = bm.faces.layers.int.get('down') or bm.faces.layers.int.new('down')
    ax = Vector(axis)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(ax) > thr:
            f[lay] = 1
    return bm


# ---------- земля двора убежища (только превью) ----------
def make_shelter_ground(size=60, patch=None):
    """Земля убежища: тёплая трава #7FA650 крупными мягкими пятнами (палитра §3.3), без тропы.
    patch = (cx, cy, rx, ry) — вытоптанная площадка перед постройкой."""
    def build(nt, g):
        p = texco(nt).outputs['Object']
        x, y, _ = sepxyz(nt, p)
        big = noise(nt, p, 0.18, 1.0)
        mid = noise(nt, p, 0.8, 1.0, (7, 3, 0))
        grass = mixc(nt, maprange(nt, big, 0.4, 0.62, 0.0, 1.0), hx('#7FA650'), hx('#8DAE58'))
        dry = noise(nt, p, 0.25, 1.0, (11, 5, 0))
        grass = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, dry, 0.60, 0.66, 0.0, 1.0), 0.6), grass, hx('#A9A866'))
        grass = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, mid, 0.55, 0.7, 0.0, 1.0), 0.35), grass, hx('#719748'))
        if patch:
            cx, cy, rx, ry = patch
            dx = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', x, cx), rx)
            dy = fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', y, cy), ry)
            d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', dx, dx), fm(nt, 'MULTIPLY', dy, dy)))
            d = fm(nt, 'ADD', d, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', mid, 0.5), 0.5))
            trod = maprange(nt, d, 0.75, 1.0, 1.0, 0.0)
            dirt = mixc(nt, maprange(nt, big, 0.35, 0.65, 0.0, 1.0), hx('#9C8A62'), hx('#8E7A56'))
            grass = mixc(nt, fm(nt, 'MULTIPLY', trod, 0.75), grass, dirt)
        return grass
    m = toon.toon_mat('ShelterGround', build=build)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=2, y_segments=2, size=size / 2)
    gnd = geo.mk_obj('ShelterGround', bm, m, smooth=False)
    gnd.pass_index = 0
    P.ST['ground'] = gnd
    return gnd


# ---------- болванка героя с руками ----------
def _ik(S_, H, L1, L2, pole):
    d = (H - S_).length
    d = min(d, L1 + L2 - 1e-3)
    u = (H - S_).normalized()
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
    h = math.sqrt(max(L1 * L1 - a * a, 0.0))
    v = pole - u * pole.dot(u)
    v = v.normalized() if v.length > 1e-6 else Vector((0, 0, -1))
    return S_ + u * a + v * h, S_ + u * d


def make_hero_posed(loc, face_pt, hands=None, lean_deg=12.0, height=1.75):
    """Болванка героя 1,75 м с руками. Перёд — её −Y, смотрит на face_pt. hands — точка в мире, куда тянутся
    обе кисти (поза «работа у стола»: руки на уровне пояса, корпус чуть наклонён). Фонарь и круг света — как в
    preview.make_hero (ночью)."""
    loc = Vector(loc)
    k = height / 1.75
    m = bpy.data.materials.get('HeroDummy') or toon.toon_mat('HeroDummy', color=hx('#8D9196'), rim=1.0)
    root = geo.empty('HeroDummy', loc=loc)
    d = Vector(face_pt) - loc
    d.z = 0
    d.normalize()
    yaw = math.atan2(d.x, -d.y)
    root.rotation_euler = (0, 0, yaw)
    RW = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
    parts = []
    for sx in (-1, 1):
        parts.append(geo.mk_obj('HeroLeg', geo.bm_roundbox((0.155 * k, 0.21 * k, 0.86 * k), 0.06 * k), m, root,
                                (sx * 0.088 * k, 0, 0.43 * k)))
    hip = geo.empty('HeroHip', root, (0, 0, 0.86 * k), (math.radians(lean_deg), 0, 0))
    HIPM = Matrix.Translation((0, 0, 0.86 * k)) @ Matrix.Rotation(math.radians(lean_deg), 4, 'X')
    parts.append(geo.mk_obj('HeroPelvis', geo.bm_roundbox((0.36 * k, 0.23 * k, 0.16 * k), 0.07 * k), m, hip,
                            (0, 0, 0.02 * k)))
    parts.append(geo.mk_obj('HeroTorso', geo.bm_roundbox((0.44 * k, 0.26 * k, 0.56 * k), 0.10 * k), m, hip,
                            (0, 0, 0.31 * k)))
    parts.append(geo.mk_obj('HeroHead', geo.bm_ico(0.125 * k, 3), m, hip, (0, -0.02 * k, 0.77 * k), wnormal=False))
    parts.append(geo.mk_obj('HeroPack', geo.bm_roundbox((0.32 * k, 0.16 * k, 0.40 * k), 0.05 * k), m, hip,
                            (0, 0.2 * k, 0.28 * k)))
    if hands is not None:
        Hl = (RW.inverted() @ Vector(hands))
        for sx in (-1, 1):
            Sh = HIPM @ Vector((sx * 0.25 * k, 0.0, 0.50 * k))
            Ht = Hl + Vector((sx * 0.085 * k, 0, 0))
            E, Hh = _ik(Sh, Ht, 0.30 * k, 0.30 * k, Vector((sx * 0.8, 0.5, -1.0)))
            for a_, b_, w in ((Sh, E, 0.105), (E, Hh, 0.09)):
                M, L = beam_frame(a_, b_)
                bm = geo.bm_roundbox((L + w * 0.6, w * k, w * k), 0.04 * k)
                ob = geo.mk_obj('HeroArm', bm, m, root)
                ob.matrix_basis = M
                parts.append(ob)
            hb = geo.bm_roundbox((0.07 * k, 0.11 * k, 0.05 * k), 0.022 * k)
            ob = geo.mk_obj('HeroHand', hb, m, root)
            M, _ = beam_frame(E, Hh)
            M.translation = Hh + (Hh - E).normalized() * 0.03
            ob.matrix_basis = M @ Matrix.Rotation(math.pi / 2, 4, 'Z')
            parts.append(ob)
    for p_ in parts:
        p_.pass_index = 2
    lamp_d = bpy.data.lights.new('Lantern', 'SPOT')
    lamp_d.spot_size = math.radians(62)
    lamp_d.spot_blend = 0.45
    lamp_d.color = (1.0, 0.7, 0.4)
    lamp_d.energy = 0.0
    lamp = bpy.data.objects.new('Lantern', lamp_d)
    bpy.context.scene.collection.objects.link(lamp)
    lp = loc + Vector((0, 0, 1.25 * k)) + d * 0.25
    lamp.location = lp
    lamp.rotation_euler = ((loc + d * 4.0) - lp).to_track_quat('-Z', 'Y').to_euler()
    aura_d = bpy.data.lights.new('Aura', 'POINT')
    aura_d.color = (1.0, 0.75, 0.48)
    aura_d.energy = 0.0
    aura_d.use_shadow = False
    aura = bpy.data.objects.new('Aura', aura_d)
    bpy.context.scene.collection.objects.link(aura)
    aura.location = loc + Vector((0, 0, 1.4 * k))
    P.add_night_light(lamp_d, 450.0)
    P.add_night_light(aura_d, 55.0)
    P.ST['hero'] = root
    P.ST['hero_lights'] = (lamp, aura)
    return root

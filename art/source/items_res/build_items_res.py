# Ресурсы (Экономика 3, ступени 0–1) — 18 штук в одном контейнере art/export/items_res.glb, общий атлас 2048
# (нормали 1024). Круг 2 (пользователь забраковал первый: «не запоминаются, мало полигонов, нет текстур»).
# Договор не меняется: корень res_* — пустышка в центре низа кучки на земле, внутри один узел res_*.base,
# материал items_res. Каждый ресурс — 600–3000 треугольников (верх ×1,5 из-за круглого), круглое — 64 сегмента
# (мельче 1 см — 16),
# гладкое затенение + weighted normal, острые рёбра (> 38°) — жёсткие.
#
#   res_sticks       — охапка кривых сучьев с развилками, кора + светлые срезы
#   res_planks       — две доски рядом и третья поперёк, у одной расщеплён конец; торцы с дугами колец, гвоздь
#   res_logs         — пирамидка 2 + 1 из чурбаков: кора, торцы с годичными кольцами и трещинами, сучки
#   res_stone        — три разных камня: колотая плита, окатанный булыжник, клин; сколы, выветренные рёбра
#   res_blocks       — шлакоблоки с двумя пустотами: один лежит, второй на боку на нём
#   res_wire         — бухта стальной проволоки: витки, два бандажа, отогнутый конец
#   res_scrap_iron   — уголок, гнутая арматура с рифлением, гайка
#   res_scrap_copper — медная труба с отводом (полая), обмотка мотора, сплющенный обрезок
#   res_scrap_lead   — две пластины аккумулятора (решётка с пастой) и два грузила с ушком
#   res_iron         — слитки-трапеции 2 + 1 крест-накрест, тёмная сталь, клеймо — круг с крестом
#   res_copper       — три медных слитка-«каравая» веером, клеймо — треугольник
#   res_lead         — свинцовая чушка с поперечными насечками + отломанная секция, клеймо — квадрат
#   res_cable        — деревянная кабельная катушка с намотанным кабелем в оплётке, конец с медной жилой
#   res_coal         — горка антрацита: острые блестящие сколы
#   res_flax         — сноп льна с коробочками, перевязан жгутом
#   res_cloth        — рулон льняного полотна (спираль на торце, отвёрнутый край), синие полосы, завязки
#   res_ore_iron     — бурые угловатые глыбы с тёмными металлическими прожилками
#   res_ore_copper   — серая порода с зелёно-бирюзовыми натёками малахита
#
# Фактуры: lib/tiles (wood_bleached, bark_deadwood, stone_flint, rust_iron, steel_dull, rubber_black) и новые
# (Gemini, круг 2): linen_weave, flax_fibers, coal_facets, concrete_cinder, copper_patina, ore_copper_rock,
# ore_iron_rock, metal_cast_grey.
#
# Запуск (из корня репозитория):
#   Blender -b --factory-startup --python art/source/items_res/build_items_res.py      (→ items_res.blend)
#   Blender -b art/source/items_res/items_res.blend --python art/source/items_res/export_items_res.py
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_res.glb kind=resource
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, Euler, noise as mnoise

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo, toon, look
from lib.nodes import hx, fm, mixc, maprange, noise, sepxyz, combxyz, texco, vm, put, S

rad = math.radians
K.reset()
NAMES = []
SHARP = 38.0


# ======================================================================================================
# ---------- сетки ----------
def T(x=0.0, y=0.0, z=0.0, rz=0.0, ry=0.0, rx=0.0):
    return Matrix.Translation((x, y, z)) @ Euler((rad(rx), rad(ry), rad(rz)), 'XYZ').to_matrix().to_4x4()


def new_bm():
    bm = bmesh.new()
    geo.layers(bm)
    return bm


def mark_sharp(bm, ang=SHARP):
    t = rad(ang)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if e.is_manifold and e.calc_face_angle(0.0) > t:
            e.smooth = False


def decimate(bm, target):
    me = bpy.data.meshes.new('_dec')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new('_dec', me)
    bpy.context.scene.collection.objects.link(ob)
    n = sum(len(p.vertices) - 2 for p in me.polygons)
    md = ob.modifiers.new('d', 'DECIMATE')
    md.ratio = min(1.0, target / max(n, 1))
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    out = bmesh.new()
    out.from_mesh(ev.to_mesh())
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    geo.layers(out)
    return out


def arc_pts(c, r, a0, a1, n):
    return [(c[0] + r * math.cos(a0 + (a1 - a0) * i / n), c[1] + r * math.sin(a0 + (a1 - a0) * i / n))
            for i in range(n + 1)]


def lathe(profile, seg, axis='X', mats=None, cap0=False, cap1=False):
    return geo.bm_lathe(profile, seg, axis, mats=mats, cap0=cap0, cap1=cap1)


def rcyl_profile(r, L, b, n=2, r0=0.0):
    """профиль цилиндра вдоль оси со скруглёнными кромками (b — радиус, n — сегментов фаски); r0 — дырка"""
    pr = [(r0, -L / 2)]
    for (u, v) in arc_pts((r - b, -L / 2 + b), b, -math.pi / 2, 0.0, n):
        pr.append((u, v))
    for (u, v) in arc_pts((r - b, L / 2 - b), b, 0.0, math.pi / 2, n):
        pr.append((u, v))
    pr.append((r0, L / 2))
    return pr


def sweep(pts, r, seg=24, k=1, cap0=True, cap1=True, mats=None, cap_mat=0, up=(0, 0, 1), taper=None, jit=0.0,
          seed=0):
    """трубка по ломаной; на вершинах атрибуты ax (длина вдоль оси, м), ck / sk (cos / sin k·угла) — для
    винтовых узоров (оплётка, рифление, витки жгута) без шва"""
    rnd = random.Random(seed)
    bm = new_bm()
    lax = bm.verts.layers.float.new('ax')
    lck = bm.verts.layers.float.new('ck')
    lsk = bm.verts.layers.float.new('sk')
    pts = [Vector(p) for p in pts]
    n = len(pts)
    acc = [0.0]
    for i in range(1, n):
        acc.append(acc[-1] + (pts[i] - pts[i - 1]).length)
    rings = []
    upv = Vector(up)
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = ((pts[i] - pts[i - 1]).normalized() + (pts[i + 1] - pts[i]).normalized()).normalized()
        u = upv - t * upv.dot(t)
        if u.length < 1e-5:
            u = Vector((1, 0, 0)) - t * t.x
        u.normalize()
        v = t.cross(u).normalized()
        rr = r * (taper[i] if taper else 1.0)
        ring = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            s = rr * (1.0 + (rnd.uniform(-jit, jit) if jit else 0.0))
            vv = bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * s)
            vv[lax] = acc[i]
            vv[lck] = math.cos(k * a)
            vv[lsk] = math.sin(k * a)
            ring.append(vv)
        rings.append(ring)
    for i in range(n - 1):
        a, b = rings[i], rings[i + 1]
        for j in range(seg):
            jj = (j + 1) % seg
            f = bm.faces.new((a[j], a[jj], b[jj], b[j]))
            if mats:
                f.material_index = mats[i]
    if cap0:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = cap_mat
    if cap1:
        f = bm.faces.new(rings[-1])
        f.material_index = cap_mat
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def rbox(size, r, seg=2, cuts=(0, 0, 0), extra=(None, None, None)):
    bm = geo.bm_roundbox(size, r, seg, cuts, extra)
    geo.layers(bm)
    return bm


def rock(size, seed, cuts=5, depth=(0.12, 0.3), disp=0.14, freq=1.3, smooth=1, sfac=0.5, sub=4, target=520,
         flat=0.22, ridge=0.0, zbias=0.4, chips=0, chip_d=(0.03, 0.08), strata=0, strata_amt=0.0, tilt=0.0):
    """Скульптурный камень: эллипсоид с шумом → сколы (части срезаны плоскостями) → выветривание (сглаживание
    рёбер) → плоское основание → упрощение до target треугольников."""
    rr = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    off = Vector((rr.uniform(-50, 50), rr.uniform(-50, 50), rr.uniform(-50, 50)))
    for v in bm.verts:
        n = v.co.normalized()
        d = mnoise.fractal(n * freq + off, 0.9, 2.0, 4) * disp
        if ridge:
            d += (0.5 - abs(mnoise.noise(n * freq * 2.2 + off * 0.5))) * ridge
        v.co = n * (1.0 + d)
        v.co.x *= size[0] / 2
        v.co.y *= size[1] / 2
        v.co.z *= size[2] / 2
    for _ in range(cuts):
        z = rr.uniform(-0.15, 1.0) * zbias + rr.uniform(-0.3, 0.3) * (1 - zbias)
        a = rr.uniform(0, 2 * math.pi)
        nv = Vector((math.cos(a), math.sin(a), z)).normalized()
        ext = max(v.co.dot(nv) for v in bm.verts)
        mn = min(v.co.dot(nv) for v in bm.verts)
        d = ext - (ext - mn) * rr.uniform(*depth)
        for v in bm.verts:
            t = v.co.dot(nv) - d
            if t > 0:
                v.co -= nv * t
    for _ in range(chips):   # мелкие сколы: неглубокие срезы по кромкам — грани раковистого излома
        a = rr.uniform(0, 2 * math.pi)
        nv = Vector((math.cos(a), math.sin(a), rr.uniform(-0.2, 1.2))).normalized()
        ext = max(v.co.dot(nv) for v in bm.verts)
        mn = min(v.co.dot(nv) for v in bm.verts)
        d = ext - (ext - mn) * rr.uniform(*chip_d)
        for v in bm.verts:
            t = v.co.dot(nv) - d
            if t > 0:
                v.co -= nv * t * 0.92
    if strata:               # слоистая порода: уступы по пластам на боках (пласты чуть наклонены)
        zmn = min(v.co.z for v in bm.verts)
        zmx = max(v.co.z for v in bm.verts)
        stp = (zmx - zmn) / strata
        for v in bm.verts:
            zz = v.co.z + v.co.x * tilt
            f = (zz - zmn) / stp
            fr = f - math.floor(f)
            hrz = math.hypot(v.co.x / size[0], v.co.y / size[1]) * 2
            k = strata_amt * min(1.0, max(0.0, (hrz - 0.55) / 0.35))
            v.co.x *= 1.0 - k * (1.0 - fr) * 0.12
            v.co.y *= 1.0 - k * (1.0 - fr) * 0.12
    if smooth:
        for _ in range(smooth):
            bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=sfac, use_axis_x=True, use_axis_y=True,
                                  use_axis_z=True)
    zmin = min(v.co.z for v in bm.verts)
    zmax = max(v.co.z for v in bm.verts)
    zc = zmin + (zmax - zmin) * flat
    for v in bm.verts:
        if v.co.z < zc:
            v.co.z = zc - (zc - v.co.z) * 0.08
    zmin = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin
    return decimate(bm, target)


def on_ground(bm, M):
    """сдвиг M так, чтобы самая низкая точка сетки была на z = 0"""
    zmin = min((M @ v.co).z for v in bm.verts)
    return Matrix.Translation((0, 0, -zmin)) @ M


# ======================================================================================================
# ---------- учёт ----------
def item(name):
    it = IT.Item(name)
    it.node('base')
    NAMES.append(name)
    return it


def part(it, nm, bm, mats, M=None, uvw=1.0, ang=SHARP):
    """сетка в своих осях (узоры фактур считаются в них), уложена в оси ресурса матрицей M (без масштаба)"""
    mark_sharp(bm, ang)
    mats = mats if isinstance(mats, (list, tuple)) else [mats]
    pv = it.nodes['base']
    ob = geo.mk_obj('%s.%s' % (it.name, nm), bm, list(mats), None, smooth=True, wnormal=True,
                    props={'item': it.name, 'node': 'base', 'uvw': uvw})
    md = ob.modifiers.get('WN')
    if md:
        md.weight = 50
    ob.parent = it.root
    bpy.context.view_layer.update()
    Mw = it.root.matrix_world.copy()
    ob.parent = pv
    ob.matrix_parent_inverse = pv.matrix_world.inverted() @ Mw
    ob.matrix_basis = M or Matrix.Identity(4)
    it.parts.append(ob)
    return ob


# ======================================================================================================
# ---------- материалы: фактура (трёхплоскостная / цилиндрическая, в осях детали) × наши узоры ----------
MEAN = {}


def _img(tile):
    im = look._img(tile)
    return im, look._MEAN[tile]


def _P(nt):
    return texco(nt).outputs['Object']


def _rand(nt, k=7.31):
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    return fm(nt, 'MULTIPLY', oi.outputs['Random'], k)


def _tex(nt, img, vec):
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    t.interpolation = 'Cubic'
    t.extension = 'REPEAT'
    put(nt, t.inputs['Vector'], vec)
    return t.outputs['Color']


def tri(nt, tile, width, along='X', sharp=6.0):
    img, _ = _img(tile)
    tc = texco(nt)
    x, y, z = sepxyz(nt, tc.outputs['Object'])
    nx, ny, nz = sepxyz(nt, tc.outputs['Normal'])
    ws = [fm(nt, 'POWER', fm(nt, 'ABSOLUTE', n_), sharp) for n_ in (nx, ny, nz)]
    tot = fm(nt, 'ADD', fm(nt, 'ADD', ws[0], ws[1]), fm(nt, 'ADD', ws[2], 1e-4))
    planes = {'X': ((y, z), (x, z), (x, y)), 'Y': ((y, z), (x, z), (y, x)), 'Z': ((z, y), (z, x), (x, y))}[along]
    ro = _rand(nt)
    out = None
    for (a, b), w, off in zip(planes, ws, (0.13, 0.47, 0.71)):
        vec = combxyz(nt, fm(nt, 'ADD', fm(nt, 'DIVIDE', a, width), fm(nt, 'ADD', ro, off)),
                      fm(nt, 'ADD', fm(nt, 'DIVIDE', b, width), fm(nt, 'ADD', ro, off * 1.7)))
        col = look._mul(nt, _tex(nt, img, vec), combxyz(nt, *(3 * [fm(nt, 'DIVIDE', w, tot)])))
        out = col if out is None else mixc(nt, 1.0, out, col, 'ADD')
    return out


def cylmap(nt, tile, length, turns=1.0, axis='X', src=None, swap=False):
    """цилиндрическое наложение вокруг оси детали; src='ax' — вдоль атрибута ax (гнутые трубки)"""
    img, _ = _img(tile)
    x, y, z = sepxyz(nt, _P(nt))
    a, b, ax = (y, z, x) if axis == 'X' else ((x, y, z) if axis == 'Z' else (z, x, y))
    if src:
        ax = attr(nt, 'ax')
        ang = fm(nt, 'ARCTAN2', attr(nt, 'sk'), attr(nt, 'ck'))
    else:
        ang = fm(nt, 'ARCTAN2', b, a)
    u = fm(nt, 'ADD', fm(nt, 'DIVIDE', ax, length), _rand(nt))
    v = fm(nt, 'MULTIPLY', ang, turns / (2 * math.pi))
    vec = combxyz(nt, v, u) if swap else combxyz(nt, u, v)   # swap: вертикаль картинки — вдоль оси (трещины коры)
    return _tex(nt, img, vec)


def attr(nt, name):
    a = nt.nodes.new('ShaderNodeAttribute')
    a.attribute_type = 'GEOMETRY'
    a.attribute_name = name
    return a.outputs['Fac']


def fit(nt, c, tile, target, sat):
    """фактура → обесцветить на sat → средний цвет в target"""
    _, m = _img(tile)
    if sat < 0.999:
        g = look._gray(nt, c)
        c = mixc(nt, 1.0 - sat, c, combxyz(nt, g, g, g))
        gm = 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]
        m = tuple(sat * x + (1 - sat) * gm for x in m)
    t = hx(target)
    return look._mul(nt, c, (t[0] / max(m[0], 1e-3), t[1] / max(m[1], 1e-3), t[2] / max(m[2], 1e-3), 1.0))


def contrast(nt, c, k, target):
    """контраст рисунка фактуры вокруг target: target · (c / target)^k"""
    t = hx(target)
    r = mixc(nt, 1.0, c, (t[0], t[1], t[2], 1.0), 'DIVIDE')
    sx, sy, sz = sepxyz(nt, r)
    p = combxyz(nt, *[fm(nt, 'POWER', fm(nt, 'MAXIMUM', s_, 0.05), k) for s_ in (sx, sy, sz)])
    return look._mul(nt, p, (t[0], t[1], t[2], 1.0))


def blotch(nt, c, col, amt=0.3, scale=3.0, lo=0.45, hi=0.7, seed=0.0):
    """крупные пятна (грязь, выгорание) — без ряби"""
    m = maprange(nt, noise(nt, _P(nt), scale, 2.0, (seed, seed * 1.3, 0.0)), lo, hi, 0.0, amt)
    return mixc(nt, m, c, hx(col) if isinstance(col, str) else col)


def finish(nt, c, cav=0.55, edge=0.3, cav_col='#2A2520', cav_d=0.008, edge_r=0.0025, edge_col=None, emul=1.32):
    cv = look._cavity(nt, cav_d)
    ed = look._edge(nt, edge_r)
    cx = look._convex(nt, ed, cv)
    c = mixc(nt, fm(nt, 'MULTIPLY', cv, cav), c, hx(cav_col))
    if edge > 0:
        ec = hx(edge_col) if edge_col else look._mul(nt, c, emul)
        c = mixc(nt, fm(nt, 'MULTIPLY', cx, edge, clamp=True), c, ec)
    return c


def stripes(nt, v, period, width=0.5, soft=0.08):
    """1 на полосе: v / period — каждая полоса ширины width (доля периода)"""
    f = fm(nt, 'FRACT', fm(nt, 'DIVIDE', v, period))
    d = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', f, 0.5))
    return maprange(nt, d, width / 2 + soft, width / 2 - soft, 0.0, 1.0)


def helix(nt, period, sign=1.0):
    """винтовая волна по атрибутам трубки: sin(2π·ax/period ± kθ) ∈ [−1, 1]"""
    a = fm(nt, 'MULTIPLY', attr(nt, 'ax'), 2 * math.pi / period)
    s = fm(nt, 'MULTIPLY', fm(nt, 'SINE', a), attr(nt, 'ck'))
    c = fm(nt, 'MULTIPLY', fm(nt, 'COSINE', a), attr(nt, 'sk'))
    return fm(nt, 'ADD', s, fm(nt, 'MULTIPLY', c, sign))


def mat(name, col_fn, h_fn=None, bs=0.5, bd=0.002):
    m = toon.toon_mat(name, build=lambda nt, g: col_fn(nt), bump=(lambda nt: h_fn(nt)) if h_fn else None,
                      bump_strength=bs, bump_distance=bd)
    return m


def tile_mat(name, tile, width, target, sat=0.6, k=1.0, along='X', mapping='tri', length=0.4, turns=1.0, axis='X',
             src=None, swap=False, extra=None, hextra=None, cav=0.55, edge=0.3, cav_col='#2A2520', edge_col=None, bump=0.8,
             bs=0.5, bd=0.002, blot=None, emul=1.32, cav_d=0.008, edge_r=0.0025):
    def sample(nt):
        if mapping == 'cyl':
            return cylmap(nt, tile, length, turns, axis, src, swap)
        return tri(nt, tile, width, along)

    def col(nt):
        c = fit(nt, sample(nt), tile, target, sat)
        if k != 1.0:
            c = contrast(nt, c, k, target)
        if blot:
            for b in blot:
                c = blotch(nt, c, *b)
        if extra:
            c = extra(nt, c)
        return finish(nt, c, cav, edge, cav_col, cav_d, edge_r, edge_col, emul)

    def h(nt):
        hh = fm(nt, 'MULTIPLY', look._gray(nt, sample(nt)), bump)
        if hextra:
            hh = fm(nt, 'ADD', hh, hextra(nt))
        return hh
    return mat(name, col, h if (bump > 0 or hextra) else None, bs, bd)


# ---------- процедурные узоры ----------
def rings_fn(cx=0.0, cz=0.0, spacing=0.0055, heart=0.03, light='#E2C99A', dark='#B08A5A', crack=True,
             plane='YZ', r_out=None):
    """годичные кольца на торце: центр (cx, cz) в плоскости торца, кольца через spacing м, тёмная сердцевина,
    радиальные трещины"""
    def fn(nt, c):
        x, y, z = sepxyz(nt, _P(nt))
        a, b = (y, z) if plane == 'YZ' else (x, y)
        da, db = fm(nt, 'SUBTRACT', a, cx), fm(nt, 'SUBTRACT', b, cz)
        r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', da, da), fm(nt, 'MULTIPLY', db, db)))
        wob = fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', noise(nt, _P(nt), 18.0, 2.0), 0.5), spacing * 1.2)
        rw = fm(nt, 'ADD', r, wob)
        ring = stripes(nt, rw, spacing, 0.28, 0.14)
        base = mixc(nt, maprange(nt, r, heart, heart * 0.6, 0.0, 0.7), hx(light), hx(dark))
        out = mixc(nt, fm(nt, 'MULTIPLY', ring, 0.75), base, look._mul(nt, hx(dark), 0.82))
        if crack:
            ang = fm(nt, 'ARCTAN2', db, da)
            cr = noise(nt, combxyz(nt, fm(nt, 'MULTIPLY', ang, 2.2), 0.0, 0.0), 3.0, 0.0)
            ck = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', cr, 0.5)), 0.012, 0.004, 0.0, 1.0)
            ck = fm(nt, 'MULTIPLY', ck, maprange(nt, r, heart * 0.3, heart * 1.4, 0.0, 1.0))
            out = mixc(nt, ck, out, hx('#3A2C20'))
        # фактура дерева поверх (волокна поперёк торца не видны — берём только её яркость)
        g = look._gray(nt, c)
        return look._mul(nt, out, combxyz(nt, *(3 * [fm(nt, 'MINIMUM', fm(nt, 'DIVIDE', g, 0.42), 1.25)])))
    return fn


def rings_h(cx=0.0, cz=0.0, spacing=0.0055, plane='YZ'):
    def fn(nt):
        x, y, z = sepxyz(nt, _P(nt))
        a, b = (y, z) if plane == 'YZ' else (x, y)
        da, db = fm(nt, 'SUBTRACT', a, cx), fm(nt, 'SUBTRACT', b, cz)
        r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', da, da), fm(nt, 'MULTIPLY', db, db)))
        return fm(nt, 'MULTIPLY', stripes(nt, r, spacing, 0.3, 0.15), -0.4)
    return fn


# ---------- палитра ресурсов ----------
m = {}
# дерево
m['bark'] = tile_mat('R_bark', 'bark_deadwood', 0, '#6A5644', sat=0.7, k=1.35, mapping='cyl', length=0.3, turns=2.0,
                     swap=True,
                     cav=0.6, edge=0.25, bump=1.0, bd=0.003, blot=[('#4E4234', 0.35, 4.0)])
m['bark_t'] = tile_mat('R_bark_thin', 'bark_deadwood', 0, '#8A7C6A', sat=0.45, k=1.3, mapping='cyl', length=0.18,
                       turns=1.0, swap=True, cav=0.5, edge=0.25, bump=0.8, bd=0.0015, blot=[('#5A4C3C', 0.3, 6.0)])
m['end'] = tile_mat('R_endgrain', 'wood_bleached', 0.3, '#D8BE8E', sat=0.3, extra=rings_fn(), hextra=rings_h(),
                    cav=0.4, edge=0.35, bump=0.2, edge_col='#EED8AE')
m['end_t'] = tile_mat('R_endgrain_thin', 'wood_bleached', 0.3, '#DCC496', sat=0.3,
                      extra=rings_fn(spacing=0.0035, heart=0.006, crack=False), cav=0.3, edge=0.3, bump=0.2,
                      edge_col='#F0DCB4')
m['plank'] = tile_mat('R_plank', 'wood_bleached', 0.42, '#CFAE78', sat=0.85, k=1.6, along='X', cav=0.6, edge=0.4,
                      bump=1.0, bd=0.002, edge_col='#E8D0A2', blot=[('#A88A5C', 0.3, 3.0)])
m['plank_end'] = tile_mat('R_plank_end', 'wood_bleached', 0.3, '#D2B07C', sat=0.3,
                          extra=rings_fn(0.0, -0.09, 0.006, 0.0, '#DDBF8C', '#A07A4C', crack=False),
                          hextra=rings_h(0.0, -0.09, 0.006), cav=0.4, edge=0.35, bump=0.2, edge_col='#EED8AE')
# камень
m['stone'] = tile_mat('R_stone', 'stone_flint', 0.22, '#A9A49A', sat=0.35, k=1.5, cav=0.7, edge=0.45, bump=1.0,
                      bd=0.003, cav_d=0.012, edge_r=0.004, edge_col='#D4D0C6',
                      blot=[('#8E8A80', 0.4, 3.0), ('#7E8462', 0.25, 5.0, 0.62, 0.75, 3.0)])
m['stone_w'] = tile_mat('R_stone_warm', 'stone_flint', 0.18, '#B4A68E', sat=0.45, k=1.4, cav=0.7, edge=0.45,
                        bump=1.0, bd=0.003, cav_d=0.012, edge_r=0.004, edge_col='#DCCFB8',
                        blot=[('#968A74', 0.4, 3.0)])
m['stone_d'] = tile_mat('R_stone_dark', 'stone_flint', 0.2, '#8A8C88', sat=0.3, k=1.5, cav=0.7, edge=0.45,
                        bump=1.0, bd=0.003, cav_d=0.012, edge_r=0.004, edge_col='#BCBEB8',
                        blot=[('#72746E', 0.4, 3.5)])
m['block'] = tile_mat('R_cinder', 'concrete_cinder', 0.32, '#A6A49C', sat=0.2, k=1.6, cav=0.75, edge=0.35,
                      bump=1.2, bd=0.003, cav_d=0.02, edge_r=0.004, edge_col='#C8C6BE',
                      blot=[('#86847A', 0.35, 2.5), ('#7A705E', 0.25, 4.0, 0.6, 0.75, 5.0)])


# металл
def coil_fn(R, N=46, dark='#3E4246', light='#B2B6B8'):
    """витки бухты: полосы вокруг сечения тора (радиус оси R), каждая полоса — проволока со светлой спинкой"""
    def phi(nt):
        x, y, z = sepxyz(nt, _P(nt))
        rho = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, x), fm(nt, 'MULTIPLY', y, y)))
        return fm(nt, 'ARCTAN2', z, fm(nt, 'SUBTRACT', rho, R))

    def col(nt, c):
        w = fm(nt, 'SINE', fm(nt, 'MULTIPLY', phi(nt), N))
        g = maprange(nt, w, -0.7, 0.9, 0.0, 1.0)
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, w, -0.6, -0.95, 0.0, 1.0), 0.8), c, hx(dark))
        return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, w, 0.6, 0.98, 0.0, 1.0), 0.45), c, hx(light))

    def h(nt):
        return fm(nt, 'MULTIPLY', fm(nt, 'SINE', fm(nt, 'MULTIPLY', phi(nt), N)), 0.6)
    return col, h


cc, ch = coil_fn(0.115, N=9)
m['wire'] = tile_mat('R_wire', 'steel_dull', 0.12, '#8E9396', sat=0.2, k=1.4, extra=cc, hextra=ch, cav=0.6,
                     edge=0.3, bump=0.3, bd=0.002, blot=[('#8A5A38', 0.55, 6.0, 0.6, 0.72, 2.0)])
m['wire_l'] = tile_mat('R_wire_loop', 'steel_dull', 0.1, '#9A9EA0', sat=0.2, k=1.3, cav=0.5, edge=0.4,
                       edge_col='#D0D4D6', bump=0.3, blot=[('#8A5A38', 0.5, 9.0, 0.62, 0.72, 1.0)])
m['rust'] = tile_mat('R_rust', 'rust_iron', 0.14, '#7E4A2C', sat=0.9, k=1.3, cav=0.6, edge=0.3, bump=1.0,
                     edge_col='#A86A42')


def rebar_col(nt, c):
    r = helix(nt, 0.016, 1.0)
    rib = maprange(nt, r, 0.55, 0.9, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', rib, 0.6), c, hx('#B07548'))
    return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, r, -0.4, -0.9, 0.0, 1.0), 0.6), c, hx('#3A2216'))


m['rebar'] = tile_mat('R_rebar', 'rust_iron', 0.1, '#7A4428', sat=0.9, k=1.2, extra=rebar_col,
                      hextra=lambda nt: fm(nt, 'MULTIPLY', helix(nt, 0.016, 1.0), 0.9), cav=0.5, edge=0.3,
                      bump=0.4, bs=0.8, bd=0.0025)
m['angle'] = tile_mat('R_angle', 'steel_dull', 0.2, '#5C6266', sat=0.2, k=1.4, cav=0.6, edge=0.45,
                      edge_col='#A4AAAE', bump=0.6, cav_d=0.01, edge_r=0.003,
                      blot=[('#7E4A2C', 0.85, 4.0, 0.48, 0.62, 1.0), ('#5E3420', 0.6, 9.0, 0.55, 0.65, 4.0)])
m['nut'] = tile_mat('R_nut', 'steel_dull', 0.1, '#4E5458', sat=0.2, k=1.3, cav=0.6, edge=0.55, edge_col='#B8BEC2',
                    bump=0.4, blot=[('#7E4A2C', 0.6, 8.0, 0.55, 0.68, 2.0)])
m['copper'] = tile_mat('R_copper', 'copper_patina', 0.16, '#B8693A', sat=1.0, k=1.15, cav=0.55, edge=0.5,
                       edge_col='#F0A878', bump=0.5, cav_col='#3A2418')


def winding_col(nt, c):
    x, y, z = sepxyz(nt, _P(nt))
    ph = fm(nt, 'ARCTAN2', y, x)        # витки обмотки идут поперёк кольца (тороидальная катушка)
    w = fm(nt, 'SINE', fm(nt, 'MULTIPLY', ph, 56))
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, w, -0.5, -0.95, 0.0, 1.0), 0.8), c, hx('#4A2414'))
    return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, w, 0.6, 0.98, 0.0, 1.0), 0.6), c, hx('#F4B080'))


def winding_h(nt):
    x, y, z = sepxyz(nt, _P(nt))
    return fm(nt, 'MULTIPLY', fm(nt, 'SINE', fm(nt, 'MULTIPLY', fm(nt, 'ARCTAN2', y, x), 56)), 0.9)


m['winding'] = tile_mat('R_winding', 'copper_patina', 0.1, '#C0703C', sat=0.5, k=1.1, extra=winding_col,
                        hextra=winding_h, cav=0.5, edge=0.3, bump=0.2, bd=0.0015, cav_col='#3A2418')


def oxide(nt, c):
    return blotch(nt, c, '#C9CCCB', 0.7, 7.0, 0.58, 0.7, 2.0)


m['lead'] = tile_mat('R_lead', 'metal_cast_grey', 0.12, '#7C838C', sat=0.0, k=1.5, extra=oxide, cav=0.6, edge=0.45,
                     edge_col='#B6BDC6', bump=0.9, bd=0.002)


def plate_fn(paste):
    def grid(nt):
        x, y, z = sepxyz(nt, _P(nt))
        gx = stripes(nt, fm(nt, 'ADD', x, 0.0035), 0.0135, 0.26, 0.06)
        gy = stripes(nt, fm(nt, 'ADD', y, 0.003), 0.0165, 0.22, 0.06)
        fr = fm(nt, 'MAXIMUM', maprange(nt, fm(nt, 'ABSOLUTE', x), 0.062, 0.066, 0.0, 1.0),
                maprange(nt, fm(nt, 'ABSOLUTE', y), 0.047, 0.051, 0.0, 1.0))
        return fm(nt, 'MAXIMUM', fm(nt, 'MAXIMUM', gx, gy), fr)

    def col(nt, c):
        g = grid(nt)
        p = blotch(nt, hx(paste), look._mul(nt, hx(paste), 0.7), 0.6, 30.0, 0.4, 0.7)
        return mixc(nt, g, p, c)

    def h(nt):
        return fm(nt, 'MULTIPLY', grid(nt), 1.0)
    return col, h


pc, ph = plate_fn('#5A3A2C')
m['plate_pos'] = tile_mat('R_plate_pos', 'metal_cast_grey', 0.1, '#858C94', sat=0.0, k=1.4, extra=pc, hextra=ph,
                          cav=0.5, edge=0.4, edge_col='#BCC2CA', bump=0.2, bs=0.7)
pc2, ph2 = plate_fn('#5E636A')
m['plate_neg'] = tile_mat('R_plate_neg', 'metal_cast_grey', 0.1, '#8C939C', sat=0.0, k=1.4, extra=pc2, hextra=ph2,
                          cav=0.5, edge=0.4, edge_col='#C4CAD2', bump=0.2, bs=0.7)


def stamp_fn(shape, depth_col):
    """клеймо на верхней грани слитка: shape — circle (круг с крестом), tri (треугольник с точкой), square
    (квадрат с чертой); координаты — в плоскости XY детали, центр (0, 0)"""
    def mask(nt):
        x, y, z = sepxyz(nt, _P(nt))
        top = maprange(nt, sepxyz(nt, texco(nt).outputs['Normal'])[2], 0.75, 0.9, 0.0, 1.0)
        ax_, ay = fm(nt, 'ABSOLUTE', x), fm(nt, 'ABSOLUTE', y)
        if shape == 'circle':
            r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, x), fm(nt, 'MULTIPLY', y, y)))
            ring = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', r, 0.017)), 0.0042, 0.0028, 0.0, 1.0)
            cr = fm(nt, 'MAXIMUM', maprange(nt, ax_, 0.0022, 0.0012, 0.0, 1.0),
                    maprange(nt, ay, 0.0022, 0.0012, 0.0, 1.0))
            cr = fm(nt, 'MULTIPLY', cr, maprange(nt, r, 0.013, 0.011, 0.0, 1.0))
            mk = fm(nt, 'MAXIMUM', ring, cr)
        elif shape == 'tri':
            # равносторонний треугольник: max(−y, 0.866|x| + 0.5y) < s
            d = fm(nt, 'MAXIMUM', fm(nt, 'MULTIPLY', y, -1.0),
                   fm(nt, 'ADD', fm(nt, 'MULTIPLY', ax_, 0.866), fm(nt, 'MULTIPLY', y, 0.5)))
            d = fm(nt, 'ADD', d, 0.004)
            out = maprange(nt, d, 0.0135, 0.0115, 0.0, 1.0)
            inn = maprange(nt, d, 0.0085, 0.0105, 0.0, 1.0)
            dot = maprange(nt, fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, x),
                                                 fm(nt, 'MULTIPLY', fm(nt, 'ADD', y, -0.0), fm(nt, 'ADD', y, -0.0)))),
                           0.0035, 0.0025, 0.0, 1.0)
            mk = fm(nt, 'MAXIMUM', fm(nt, 'MULTIPLY', out, inn), dot)
        else:
            d = fm(nt, 'MAXIMUM', ax_, ay)
            out = maprange(nt, d, 0.0165, 0.015, 0.0, 1.0)
            inn = maprange(nt, d, 0.0105, 0.012, 0.0, 1.0)
            bar = fm(nt, 'MULTIPLY', maprange(nt, ay, 0.0022, 0.0012, 0.0, 1.0), maprange(nt, ax_, 0.01, 0.008, 0, 1))
            mk = fm(nt, 'MAXIMUM', fm(nt, 'MULTIPLY', out, inn), bar)
        return fm(nt, 'MULTIPLY', mk, top)

    def col(nt, c):
        return mixc(nt, fm(nt, 'MULTIPLY', mask(nt), 0.85), c, hx(depth_col))

    def h(nt):
        return fm(nt, 'MULTIPLY', mask(nt), -1.6)
    return col, h


def cast_flow(nt, c, col_hi):
    """литьё: светлее верхняя грань (зачищена), волны натёков на боках"""
    nz = sepxyz(nt, texco(nt).outputs['Normal'])[2]
    top = maprange(nt, nz, 0.75, 0.9, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', top, 0.35), c, hx(col_hi))


sc_, sh_ = stamp_fn('circle', '#24282C')
m['ingot_fe'] = tile_mat('R_ingot_iron', 'steel_dull', 0.16, '#4A5056', sat=0.0, k=1.8,
                         extra=lambda nt, c: sc_(nt, blotch(nt, blotch(nt, cast_flow(nt, c, '#7C848C'), '#7A4426',
                                                                       0.8, 5.0, 0.56, 0.68, 4.0),
                                                            '#5A3220', 0.6, 11.0, 0.6, 0.7, 9.0)),
                         hextra=sh_, cav=0.65, edge=0.55, edge_col='#C2C8CE', bump=1.0, bs=0.6, bd=0.0025,
                         edge_r=0.003)
sc2, sh2 = stamp_fn('tri', '#4A2414')
m['ingot_cu'] = tile_mat('R_ingot_copper', 'copper_patina', 0.2, '#C06E3A', sat=0.85, k=1.1,
                         extra=lambda nt, c: sc2(nt, cast_flow(nt, c, '#E09060')), hextra=sh2, cav=0.6, edge=0.55,
                         edge_col='#FFC090', bump=0.6, bs=0.6, bd=0.0025, cav_col='#3A2418', edge_r=0.003)
sc3, sh3 = stamp_fn('square', '#3C4248')
m['ingot_pb'] = tile_mat('R_ingot_lead', 'metal_cast_grey', 0.12, '#858D98', sat=0.0, k=1.6,
                         extra=lambda nt, c: sc3(nt, oxide(nt, cast_flow(nt, c, '#A4ACB6'))), hextra=sh3, cav=0.65,
                         edge=0.5, edge_col='#C8CED8', bump=1.0, bs=0.6, bd=0.0025, edge_r=0.003)


# катушка и кабель
def flange_col(nt, c):
    x, y, z = sepxyz(nt, _P(nt))
    seam = stripes(nt, fm(nt, 'ADD', z, 0.035), 0.07, 0.07, 0.03)
    brd = noise(nt, combxyz(nt, fm(nt, 'FLOOR', fm(nt, 'DIVIDE', fm(nt, 'ADD', z, 0.035), 0.07)), 0.0, 0.0), 1.7, 0.0)
    c = look._mul(nt, c, combxyz(nt, *(3 * [maprange(nt, brd, 0.3, 0.7, 0.85, 1.1)])))
    c = mixc(nt, fm(nt, 'MULTIPLY', seam, 0.85), c, hx('#3A2E22'))
    # болты: четыре тёмные шляпки на радиусе 0.075
    r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', y, y), fm(nt, 'MULTIPLY', z, z)))
    ang = fm(nt, 'ARCTAN2', z, y)
    a4 = fm(nt, 'SUBTRACT', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', ang, 0.4), math.pi / 2)), 0.5)
    dd = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', r, 0.075), fm(nt, 'SUBTRACT', r, 0.075)),
                         fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', a4, 0.118), fm(nt, 'MULTIPLY', a4, 0.118))))
    bolt = maprange(nt, dd, 0.0085, 0.0065, 0.0, 1.0)
    side = maprange(nt, fm(nt, 'ABSOLUTE', sepxyz(nt, texco(nt).outputs['Normal'])[0]), 0.8, 0.9, 0.0, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', bolt, side), c, hx('#4A4C4E'))
    hub = maprange(nt, r, 0.034, 0.03, 0.0, 1.0)
    return mixc(nt, fm(nt, 'MULTIPLY', hub, side), c, hx('#4A3A2C'))


m['flange'] = tile_mat('R_reel', 'wood_bleached', 0.4, '#C4A374', sat=0.7, k=1.5, along='Y', extra=flange_col,
                       cav=0.6, edge=0.45, edge_col='#E2C89C', bump=0.9, bd=0.002)


def braid_drum(nt, c):
    """кабель на барабане: ряды витков вдоль оси X (шаг = толщина кабеля) + оплётка ёлочкой"""
    x, y, z = sepxyz(nt, _P(nt))
    ang = fm(nt, 'ARCTAN2', z, y)
    u = fm(nt, 'ADD', fm(nt, 'DIVIDE', x, 0.024), fm(nt, 'DIVIDE', ang, 2 * math.pi))
    row = fm(nt, 'SINE', fm(nt, 'MULTIPLY', u, 2 * math.pi))
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, row, -0.3, -0.95, 0.0, 1.0), 0.9), c, hx('#0E0F10'))
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, row, 0.5, 0.95, 0.0, 1.0), 0.5), c, hx('#6A7076'))
    br = fm(nt, 'MULTIPLY', fm(nt, 'SINE', fm(nt, 'MULTIPLY', fm(nt, 'ADD', fm(nt, 'MULTIPLY', ang, 0.105), x), 520.0)),
            fm(nt, 'SINE', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', fm(nt, 'MULTIPLY', ang, 0.105), x), 520.0)))
    return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, br, 0.2, 0.8, 0.0, 1.0), 0.3), c, hx('#54595E'))


def braid_drum_h(nt):
    x, y, z = sepxyz(nt, _P(nt))
    ang = fm(nt, 'ARCTAN2', z, y)
    u = fm(nt, 'ADD', fm(nt, 'DIVIDE', x, 0.024), fm(nt, 'DIVIDE', ang, 2 * math.pi))
    return fm(nt, 'MULTIPLY', fm(nt, 'SINE', fm(nt, 'MULTIPLY', u, 2 * math.pi)), 2.0)


m['cable_drum'] = tile_mat('R_cable_drum', 'rubber_black', 0.1, '#2E3236', sat=0.0, k=1.3, extra=braid_drum,
                           hextra=braid_drum_h, cav=0.4, edge=0.2, bump=0.2, bs=0.9, bd=0.004)


def braid_tube(nt, c):
    br = fm(nt, 'MULTIPLY', helix(nt, 0.02, 1.0), helix(nt, 0.02, -1.0))
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, br, 0.1, 0.7, 0.0, 1.0), 0.4), c, hx('#5A6066'))
    return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, br, -0.1, -0.7, 0.0, 1.0), 0.4), c, hx('#141516'))


m['cable'] = tile_mat('R_cable', 'rubber_black', 0.1, '#30353A', sat=0.0, k=1.3, extra=braid_tube,
                      hextra=lambda nt: fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', helix(nt, 0.02, 1.0),
                                                                helix(nt, 0.02, -1.0)), 0.5),
                      cav=0.4, edge=0.4, edge_col='#70767C', bump=0.2, bs=0.7)
m['cu_core'] = tile_mat('R_cu_core', 'copper_patina', 0.08, '#D07A40', sat=0.5, k=1.0, cav=0.4, edge=0.6,
                        edge_col='#FFC898', bump=0.3, cav_col='#4A2414')
# уголь
m['coal'] = tile_mat('R_coal', 'coal_facets', 0.12, '#2C2F36', sat=0.6, k=1.5, cav=0.6, edge=0.85,
                     edge_col='#9AA2B0', cav_col='#0C0D10', bump=1.0, bd=0.002, edge_r=0.0025)


# лён и ткань
def flax_end(nt, c):
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'DISTANCE_TO_EDGE'
    put(nt, vor.inputs['Vector'], _P(nt))
    vor.inputs['Scale'].default_value = 180.0
    e = maprange(nt, vor.outputs['Distance'], 0.04, 0.12, 0.0, 1.0)
    return mixc(nt, e, hx('#6A5A3C'), hx('#D8C48E'))


m['flax'] = tile_mat('R_flax', 'flax_fibers', 0, '#CDB884', sat=0.9, k=1.35, mapping='cyl', length=0.3, turns=2.0,
                     cav=0.6, edge=0.25, bump=1.0, bs=0.7, bd=0.002, blot=[('#B09A68', 0.3, 4.0)])
m['flax_s'] = tile_mat('R_flax_stalk', 'flax_fibers', 0, '#C4AE78', sat=0.9, k=1.2, mapping='cyl', src='ax',
                       length=0.3, turns=0.5, cav=0.3, edge=0.3, bump=0.3)
m['flax_end'] = tile_mat('R_flax_end', 'flax_fibers', 0.2, '#BCA676', sat=0.5, extra=lambda nt, c: look._mul(
    nt, flax_end(nt, c), 1.0), cav=0.5, edge=0.2, bump=0.2)
m['boll'] = tile_mat('R_flax_boll', 'flax_fibers', 0.05, '#A88048', sat=0.6, k=1.2, cav=0.5, edge=0.5,
                     edge_col='#D8B070', bump=0.4)


def twine_col(nt, c):
    w = helix(nt, 0.012, 1.0)
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, w, -0.3, -0.9, 0.0, 1.0), 0.7), c, hx('#4A3A24'))
    return mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, w, 0.5, 0.95, 0.0, 1.0), 0.4), c, hx('#D8C08C'))


m['twine'] = tile_mat('R_twine', 'flax_fibers', 0.05, '#9A7E52', sat=0.6, k=1.1, extra=twine_col,
                      hextra=lambda nt: fm(nt, 'MULTIPLY', helix(nt, 0.012, 1.0), 0.8), cav=0.4, edge=0.2, bump=0.2,
                      bs=0.8, bd=0.0015)


def cloth_stripes(nt, c):
    x, y, z = sepxyz(nt, _P(nt))
    ax_ = fm(nt, 'ABSOLUTE', x)
    s1 = fm(nt, 'MULTIPLY', maprange(nt, ax_, 0.155, 0.16, 0.0, 1.0), maprange(nt, ax_, 0.185, 0.19, 1.0, 0.0))
    s2 = fm(nt, 'MULTIPLY', maprange(nt, ax_, 0.197, 0.2, 0.0, 1.0), maprange(nt, ax_, 0.207, 0.21, 1.0, 0.0))
    s = fm(nt, 'MAXIMUM', s1, s2)
    g = look._gray(nt, c)
    blue = look._mul(nt, hx('#3A5E96'), combxyz(nt, *(3 * [fm(nt, 'DIVIDE', g, 0.45)])))
    return mixc(nt, s, c, blue)


m['cloth'] = tile_mat('R_cloth', 'linen_weave', 0.07, '#D6C8A6', sat=0.5, k=1.5, extra=cloth_stripes, cav=0.6,
                      edge=0.3, edge_col='#EEE4CC', bump=1.0, bs=0.6, bd=0.0015, blot=[('#B8A888', 0.3, 3.0)])
# руда
m['ore_fe'] = tile_mat('R_ore_iron', 'ore_iron_rock', 0.2, '#6A4438', sat=0.7, k=1.35, cav=0.7, edge=0.45,
                       edge_col='#B88A6E', bump=1.0, bd=0.003, cav_d=0.012, edge_r=0.004, cav_col='#22160F')
m['ore_cu'] = tile_mat('R_ore_copper', 'ore_copper_rock', 0.22, '#6E7462', sat=1.0, k=1.1, cav=0.7, edge=0.45,
                       edge_col='#B4B8A8', bump=1.0, bd=0.003, cav_d=0.012, edge_r=0.004, cav_col='#1E2420')


def mala_col(nt, c):
    b = noise(nt, _P(nt), 60.0, 2.0)
    band = stripes(nt, b, 0.12, 0.4, 0.1)
    return mixc(nt, fm(nt, 'MULTIPLY', band, 0.5), c, hx('#1E7A5A'))


m['mala'] = tile_mat('R_malachite', 'ore_copper_rock', 0.08, '#3AA88A', sat=1.0, k=1.0, extra=mala_col, cav=0.6,
                     edge=0.6, edge_col='#9AE8D0', bump=0.6, cav_col='#0E3A2C')

# ======================================================================================================
# ---------- 1. палки ----------
it = item('res_sticks')
rs = random.Random(11)


def stick(L, r, seed, bend=0.02, nseg=4):
    rr = random.Random(seed)
    pts = []
    for i in range(nseg):
        t = i / (nseg - 1)
        pts.append((-L / 2 + L * t, rr.uniform(-bend, bend) * math.sin(math.pi * t) + rr.uniform(-0.004, 0.004),
                    rr.uniform(-bend, bend) * 0.5 * math.sin(math.pi * t)))
    tp = [1.0 - 0.25 * (i / (nseg - 1)) for i in range(nseg)]
    return pts, sweep(pts, r, 64, cap_mat=1, taper=tp, jit=0.03, seed=seed)


sticks = [  # длина, радиус, x, y, z, поворот
    (0.58, 0.021, 0.0, -0.06, 0.0, 6), (0.52, 0.018, 0.02, 0.05, 0.0, -9), (0.55, 0.019, -0.02, 0.0, 0.0, 2),
    (0.5, 0.017, 0.03, -0.01, 0.034, 28), (0.46, 0.016, -0.04, 0.02, 0.034, -24)]
for i, (L, r, x, y, z, a) in enumerate(sticks):
    pts, bm = stick(L, r, 100 + i)
    Mst = on_ground(bm, T(x, y, 0.0, a)) if z == 0 else T(x, y, z + r, a)
    part(it, 'stick%d' % i, bm, [m['bark_t'], m['end_t']], Mst)
    if i == 0:        # развилка: боковой сучок
        p0 = Vector(pts[1 if i == 0 else 2])
        d = Vector((0.6, 0.8 if i == 0 else -0.8, 0.12)).normalized()
        tw = sweep([p0, p0 + d * 0.06, p0 + d * 0.12 + Vector((0.02, 0, 0.01))], r * 0.55, 64, cap0=False, cap_mat=1,
                   taper=[1.0, 0.8, 0.6], seed=200 + i)
        part(it, 'twig%d' % i, tw, [m['bark_t'], m['end_t']], Mst)

# ---------- 2. доски ----------
it = item('res_planks')


def board(L, W, H, seed, broken=False):
    xs = [(-L / 2) + L * i / 4 for i in range(1, 4)]
    bm = rbox((L, W, H), 0.004, 2, extra=(xs, [0.0], None))
    rr = random.Random(seed)
    for v in bm.verts:   # лёгкий изгиб доски и неровность
        t = v.co.x / L
        v.co.z += 0.006 * (1 - 4 * t * t) * (1 if seed % 2 else -1)
        if broken and v.co.x > L / 2 - 0.006:
            jag = (0.05 * abs(math.sin(v.co.y * 90 + 1.3)) + 0.03 * abs(math.sin(v.co.y * 230))) * \
                  (1 if v.co.z > -H / 2 + 0.001 else 0.6)
            v.co.x -= jag
    # торцы — материал 1
    for f in bm.faces:
        if abs(f.normal.x) > 0.85:
            f.material_index = 1
    return bm


B = [((0.62, 0.115, 0.026), T(0.0, -0.065, 0.013, 0.0)), ((0.6, 0.11, 0.026), T(0.015, 0.06, 0.013, 1.5)),
     ((0.58, 0.12, 0.026), T(-0.01, 0.0, 0.039 + 0.006, 32.0))]
for i, (sz, M) in enumerate(B):
    part(it, 'board%d' % i, board(*sz, seed=i, broken=(i == 1)), [m['plank'], m['plank_end']], M)
nail = sweep([(0, 0, 0), (0, 0, 0.03), (0.012, 0, 0.042)], 0.0028, 16, seed=5)
part(it, 'nail', nail, m['rust'], T(-0.17, 0.05, 0.052, 40, 0, 8))

# ---------- 3. брёвна ----------
it = item('res_logs')


def log(L, r, seed, nstub=1):
    rr = random.Random(seed)
    b = 0.012
    prof = [(0.0, -L / 2), (r * 0.88, -L / 2), (r * 0.95, -L / 2 + 0.004), (r, -L / 2 + b)]
    prof.append((r * (1 + rr.uniform(-0.04, 0.04)), 0.0))
    prof += [(r, L / 2 - b), (r * 0.95, L / 2 - 0.004), (r * 0.88, L / 2), (0.0, L / 2)]
    mats = [1, 1] + [0] * (len(prof) - 5) + [1, 1]
    bm = lathe(prof, 64, 'X', mats=mats)
    off = Vector((rr.uniform(0, 50), rr.uniform(0, 50), 0))
    for v in bm.verts:
        rho = math.hypot(v.co.y, v.co.z)
        if rho > r * 0.9:
            a = math.atan2(v.co.z, v.co.y)
            d = mnoise.noise(Vector((v.co.x * 6, math.cos(a) * 1.5, math.sin(a) * 1.5)) + off) * 0.06
            v.co.y *= 1 + d
            v.co.z *= 1 + d
    return bm


def stub(r):
    prof = [(r, 0.0), (r * 0.85, 0.022), (0.0, 0.024)]
    return lathe(prof, 64, 'Z', mats=[0, 1])


L1 = [(0.62, 0.085, T(0.0, -0.088, 0.0, 0.0)), (0.6, 0.082, T(0.02, 0.088, 0.0, -2.0)),
      (0.56, 0.078, T(-0.01, 0.0, 0.0, 3.0))]
for i, (L, r, M) in enumerate(L1):
    bm = log(L, r, 30 + i)
    if i < 2:
        M = Matrix.Translation((0, 0, r)) @ M
    else:
        M = Matrix.Translation((0, 0, 0.085 * 2 * 0.86 + r * 0.92)) @ M
    part(it, 'log%d' % i, bm, [m['bark'], m['end']], M)
    if i == 2:
        sb = stub(0.016)
        # сучок: на боку бревна (в осях бревна), смотрит наружу
        a = rad(-60 if i == 0 else 70)
        Ms = Matrix.Translation((0.1 if i == 0 else -0.12, r * 0.92 * math.cos(a), r * 0.92 * math.sin(a))) @ \
            Euler((a - math.pi / 2, 0, 0)).to_matrix().to_4x4()
        part(it, 'stub%d' % i, sb, [m['bark'], m['end_t']], M @ Ms)

# ---------- 4. камень ----------
it = item('res_stone')
# три породы, три силуэта: слоистая плита (уступы пластов, плоский верх), окатанный булыжник-яйцо с одним
# свежим сколом, острый кремнёвый клин с раковистыми гранями
for k, (sz, sd, M, tg) in enumerate((((0.31, 0.23, 0.06), 41, T(-0.06, -0.04, 0, 18), 560),
                                     ((0.24, 0.17, 0.055), 44, T(-0.075, -0.035, 0.05, 31, 3, -2), 520))):
    # слоистая плита: два пласта сланца, верхний меньше и сдвинут — видна ступень между слоями
    S1 = rock(sz, sd, cuts=6, depth=(0.08, 0.2), disp=0.05, smooth=1, sfac=0.2, target=tg, flat=0.35,
              zbias=0.0, chips=5, chip_d=(0.03, 0.07))
    for v in S1.verts:   # плоские верх и низ пласта
        v.co.z = sz[2] * (0.5 + 0.5 * math.tanh((v.co.z / sz[2] - 0.5) * 3.2) / math.tanh(1.6))
    part(it, 'slab' if k == 0 else 'slab_top', S1, m['stone'], on_ground(S1, M) if k == 0 else M)
S2 = rock((0.16, 0.13, 0.115), 42, cuts=1, depth=(0.22, 0.26), disp=0.05, freq=0.9, smooth=3, sfac=0.6,
          target=700, flat=0.15, zbias=0.0)
part(it, 'cobble', S2, m['stone_w'], on_ground(S2, T(0.13, 0.05, 0, -30)))
S3 = rock((0.22, 0.1, 0.14), 43, cuts=7, depth=(0.18, 0.36), disp=0.05, smooth=1, sfac=0.12, target=700,
          flat=0.1, zbias=0.1, chips=10, chip_d=(0.04, 0.1))
part(it, 'wedge', S3, m['stone_d'], on_ground(S3, T(0.05, 0.14, 0.0, 70, 4)))

# ---------- 5. шлакоблоки ----------
it = item('res_blocks')


def cinder(L=0.3, W=0.15, H=0.15, hole=(0.105, 0.085), web=0.03):
    xs = [-L / 2, -L / 2 + (L - 2 * hole[0] - web) / 2, -web / 2, web / 2, L / 2 - (L - 2 * hole[0] - web) / 2, L / 2]
    ys = [-W / 2, -hole[1] / 2, hole[1] / 2, W / 2]
    bm = new_bm()
    V = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            V[(i, j, 0)] = bm.verts.new((x, y, -H / 2))
            V[(i, j, 1)] = bm.verts.new((x, y, H / 2))
    holes = {(1, 1), (3, 1)}
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if (i, j) in holes:
                continue
            for k in (0, 1):
                q = [V[(i, j, k)], V[(i + 1, j, k)], V[(i + 1, j + 1, k)], V[(i, j + 1, k)]]
                bm.faces.new(q if k else list(reversed(q)))
    bm.edges.ensure_lookup_table()
    # боковые стенки: по краю каждой ячейки, где сосед — дыра или внешняя сторона
    def solid(i, j):
        return 0 <= i < len(xs) - 1 and 0 <= j < len(ys) - 1 and (i, j) not in holes
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if not solid(i, j):
                continue
            for (di, dj, a, b) in ((-1, 0, (i, j + 1), (i, j)), (1, 0, (i + 1, j), (i + 1, j + 1)),
                                   (0, -1, (i, j), (i + 1, j)), (0, 1, (i + 1, j + 1), (i, j + 1))):
                if not solid(i + di, j + dj):
                    bm.faces.new((V[a + (0,)], V[b + (0,)], V[b + (1,)], V[a + (1,)]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > rad(60)]
    bmesh.ops.bevel(bm, geom=sharp, offset=0.006, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    # грубая неровность: вмятины по рёбрам
    rr = random.Random(int(L * 1000))
    for v in bm.verts:
        n = mnoise.noise(v.co * 25 + Vector((3.1, 1.7, 0.4)))
        v.co += v.normal * n * 0.002
    return bm


C1 = cinder()
part(it, 'block0', C1, m['block'], T(-0.05, 0.1, 0.075, 6))                 # лежит: пустоты вверх
C2 = cinder()
part(it, 'block1', C2, m['block'], T(0.05, -0.1, 0.075, -10, 0, 90))        # на боку: пустоты смотрят на камеру
C3 = rock((0.09, 0.07, 0.06), 51, cuts=5, depth=(0.15, 0.3), disp=0.05, smooth=0, target=140, flat=0.2)
part(it, 'chunk', C3, m['block'], on_ground(C3, T(-0.17, -0.08, 0, 20)))

# ---------- 6. проволока ----------
it = item('res_wire')
R0, RC, FLAT, NW = 0.115, 0.03, 0.72, 9


def ridged_coil(R, r, flat, nw, seg=64, amp=0.3):
    """бухта: тор с эллиптическим сечением, по сечению nw рёбер — отдельные проволоки, идущие по кругу бухты.
    Точки сечения — на вершинах и во впадинах рёбер по углу phi = atan2(z, rho − R) (тот же угол, что в узоре
    coil_fn: светлая спинка витка в рисунке совпадает с ребром в геометрии)"""
    bm = new_bm()
    a_, b_ = r, r * flat
    prof = []
    for j in range(2 * nw):
        ph = (math.pi / 2 + j * math.pi) / nw
        rho = a_ * b_ / math.sqrt((b_ * math.cos(ph)) ** 2 + (a_ * math.sin(ph)) ** 2)
        rho *= 1.0 - amp * (0.5 - 0.5 * math.sin(nw * ph))
        prof.append((rho * math.cos(ph), rho * math.sin(ph)))
    rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        wob = 0.004 * math.sin(3 * a + 0.5)          # бухта неровная: витки разошлись
        rings.append([bm.verts.new(((R + u) * math.cos(a), (R + u) * math.sin(a), w + wob)) for (u, w) in prof])
    n = len(prof)
    for i in range(seg):
        A, B = rings[i], rings[(i + 1) % seg]
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((A[j], B[j], B[k], A[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


tor = ridged_coil(R0, RC, FLAT, NW)
part(it, 'coil', tor, m['wire'], T(0, 0, RC * FLAT * 0.95), ang=80)
for k, a in enumerate((0.6, 3.6)):   # бандажи: скрутки поперёк бухты
    pts = []
    for i in range(13):
        b = 2 * math.pi * i / 12
        pts.append((R0 + 0.033 * math.cos(b), 0.0, 0.025 * math.sin(b)))
    bd = sweep(pts, 0.003, 8, cap0=False, cap1=False, seed=10 + k)
    part(it, 'band%d' % k, bd, m['wire_l'], T(0, 0, RC * FLAT * 0.95, math.degrees(a)))
endp = [(R0 * math.cos(-0.9), R0 * math.sin(-0.9), 0.02)]
for i in range(1, 7):
    t = i / 6
    endp.append((R0 * math.cos(-0.9) + 0.13 * t, R0 * math.sin(-0.9) - 0.05 * t + 0.03 * math.sin(t * 3),
                 0.02 + 0.03 * math.sin(t * math.pi) * (1 - t) + 0.004))
part(it, 'end', sweep(endp, 0.0042, 16, seed=20), m['wire_l'], T(0, 0, 0.0))

# ---------- 7. лом железа ----------
it = item('res_scrap_iron')


def angle_iron(L=0.34, a=0.05, t=0.006, cut=0.03, nx=9):
    """уголок: сечение L со скруглениями, торец скошен, конец чуть отогнут"""
    pr = [(0, 0), (a, 0)]
    pr += arc_pts((a - t / 2, t / 2), t / 2, -math.pi / 2, math.pi / 2, 3)[1:]
    pr += arc_pts((t + 0.005, t + 0.005), 0.005, -math.pi / 2, -math.pi, 4)
    pr += arc_pts((t / 2, a - t / 2), t / 2, 0, math.pi, 3)
    bm = new_bm()
    rings = []
    for i in range(nx):
        f = i / (nx - 1)
        ring = []
        for (py, pz) in pr:
            x = -L / 2 + L * f - (cut * (py / a) if i == nx - 1 else 0.0)
            ring.append(bm.verts.new((x, py, pz + 0.025 * max(0.0, (x / (L / 2))) ** 2)))
        rings.append(ring)
    n = len(pr)
    for i in range(nx - 1):
        for j in range(n):
            jj = (j + 1) % n
            bm.faces.new((rings[i][j], rings[i][jj], rings[i + 1][jj], rings[i + 1][j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return bm


ai = angle_iron()
part(it, 'angle', ai, m['angle'], T(-0.02, -0.05, 0.0, 24, 0, 0), ang=50)
rb = []
for i in range(9):    # арматура, согнутая крючком
    t = i / 8
    if t < 0.55:
        p = (-0.2 + 0.36 * t / 0.55, 0.0, 0.0)
    else:
        a = (t - 0.55) / 0.45 * math.pi * 0.95
        p = (0.16 + 0.06 * math.sin(a), 0.06 - 0.06 * math.cos(a), 0.0)
    rb.append(p)
bar = sweep(rb, 0.0095, 64, k=2, cap_mat=0)
part(it, 'rebar', bar, m['rebar'], T(0.0, 0.03, 0.0095 + 0.05 * 0.0, -12, -4, 0))
nut = lathe([(0.012, -0.009), (0.0225, -0.009), (0.025, -0.0075), (0.025, 0.0075), (0.0225, 0.009),
             (0.012, 0.009), (0.012, -0.009)], 64, 'Z')
bmesh.ops.remove_doubles(nut, verts=nut.verts[:], dist=1e-6)
for v in nut.verts:   # грани шестигранника: внешний круг → шестиугольник, фаска остаётся круглой
    rho = math.hypot(v.co.x, v.co.y)
    if rho > 0.02:
        a = math.atan2(v.co.y, v.co.x)
        rh = 0.025 * math.cos(math.pi / 6) / math.cos(((a % (math.pi / 3)) - math.pi / 6))
        k = min(rh, rho) / rho if abs(v.co.z) < 0.0074 else min(rh, rho) / rho
        v.co.x *= k
        v.co.y *= k
for v in nut.verts:
    v.co *= 1.25
part(it, 'nut', nut, m['nut'], T(0.15, -0.11, 0.011, 15), ang=50)


def gear(R=0.06, teeth=10, t=0.012, hole=0.016, depth=0.011, seg=64):
    """шестерня: зубья-трапеции, ступица с круглым отверстием (64), фаска по кромке не нужна — литьё"""
    bm = new_bm()
    out = []
    for k in range(teeth):
        a0 = 2 * math.pi * k / teeth
        st = 2 * math.pi / teeth
        for (fa, rr_) in ((0.0, R - depth), (0.18, R - depth), (0.3, R), (0.52, R), (0.64, R - depth),
                          (0.82, R - depth)):
            a = a0 + st * fa
            out.append(bm.verts.new((rr_ * math.cos(a), rr_ * math.sin(a), 0.0)))
    inn = [bm.verts.new((hole * math.cos(2 * math.pi * i / seg), hole * math.sin(2 * math.pi * i / seg), 0.0))
           for i in range(seg)]
    eds = [bm.edges.new((out[i], out[(i + 1) % len(out)])) for i in range(len(out))]
    eds += [bm.edges.new((inn[i], inn[(i + 1) % seg])) for i in range(seg)]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=eds)
    bm.faces.ensure_lookup_table()
    holef = [f for f in bm.faces if f.calc_center_median().length < hole]
    bmesh.ops.delete(bm, geom=holef, context='FACES_ONLY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    ex = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    vs = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=vs, vec=(0, 0, t))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


gr = gear()
part(it, 'gear', gr, m['angle'], T(0.1, 0.12, 0.0, 8), ang=50)
strip = rbox((0.22, 0.07, 0.004), 0.0015, 1, extra=([-0.07, -0.04, -0.01, 0.02, 0.05, 0.08], [0.0], None))
for v in strip.verts:   # полоса жести, загнута вверх на конце, край рваный
    if v.co.x > 0.02:
        a = (v.co.x - 0.02) / 0.09 * rad(55)
        r_ = 0.09 / rad(55)
        z0 = v.co.z
        v.co.x, v.co.z = 0.02 + (r_ - z0) * math.sin(a), r_ - (r_ - z0) * math.cos(a)
    if v.co.x < -0.1:
        v.co.x += 0.012 * math.sin(v.co.y * 160)
part(it, 'strip', strip, m['rust'], T(-0.06, 0.09, 0.002, -30), ang=50)

# ---------- 8. лом меди ----------
it = item('res_scrap_copper')


def pipe(pts, ro, ri, seg=64, depth=0.014):
    """полая труба: наружная стенка по всей длине, на торцах — кольцо и короткая внутренняя стенка глубиной depth
    с тёмным дном (дальше внутрь трубы не заглянуть — лишние грани не нужны)"""
    pts = [Vector(p) for p in pts]
    o = sweep(pts, ro, seg, cap0=False, cap1=False)
    d0 = (pts[1] - pts[0]).normalized()
    d1 = (pts[-1] - pts[-2]).normalized()
    sl = [sweep([pts[0], pts[0] + d0 * depth], ri, seg, cap0=False, cap1=True),
          sweep([pts[-1] - d1 * depth, pts[-1]], ri, seg, cap0=True, cap1=False)]
    n0 = len(o.verts)
    for b_ in sl:
        me = bpy.data.meshes.new('_t')
        b_.to_mesh(me)
        o.from_mesh(me)
        bpy.data.meshes.remove(me)
        b_.free()
    o.verts.ensure_lookup_table()
    n = len(pts)
    ov = o.verts[:n * seg]
    s0 = o.verts[n0:n0 + 2 * seg]
    s1 = o.verts[n0 + 2 * seg:n0 + 4 * seg]
    for (oa, ia) in ((ov[:seg], s0[:seg]), (ov[(n - 1) * seg:], s1[seg:])):
        for j in range(seg):
            jj = (j + 1) % seg
            o.faces.new((oa[j], oa[jj], ia[jj], ia[j]))
    bmesh.ops.recalc_face_normals(o, faces=o.faces[:])
    return o


pp = [(-0.2, 0, 0), (-0.02, 0, 0)]
for i in range(1, 5):
    a = math.pi / 2 * i / 4
    pp.append((-0.02 + 0.035 * math.sin(a), 0.035 - 0.035 * math.cos(a), 0))
pp.append((0.015, 0.13, 0))
pipe1 = pipe(pp, 0.015, 0.0115)
part(it, 'pipe', pipe1, m['copper'], T(0.0, -0.06, 0.015, 8))
wd = geo.bm_torus(0.062, 0.024, 64, 8, flat=0.85)
geo.layers(wd)
part(it, 'winding', wd, m['winding'], T(0.1, 0.03, 0.0204, 0))
flat_p = pipe([(-0.06, 0, 0), (-0.02, 0, 0), (0.02, 0, 0), (0.06, 0, 0)], 0.014, 0.011, seg=32)
for v in flat_p.verts:
    v.co.z *= 0.35 + 0.65 * max(0.0, -v.co.x / 0.06)
    v.co.y *= 1.0 + 0.4 * max(0.0, v.co.x / 0.06)
part(it, 'flat', flat_p, m['copper'], T(-0.1, 0.08, 0.008, -35))

# ---------- 9. лом свинца ----------
it = item('res_scrap_lead')


def plate(W=0.13, H=0.1, t=0.006, warp=0.01):
    bm = rbox((W, H, t), 0.0015, 1, extra=([-W / 4, 0, W / 4], [-H / 4, 0, H / 4], None))
    for v in bm.verts:
        v.co.z += warp * (v.co.x / W) ** 2 * 4 - warp * 0.5 * (v.co.y / H)
    lug = rbox((0.022, 0.02, t * 1.2), 0.0015, 1)
    geo.move(lug, Vector((-W / 2 + 0.025, H / 2 + 0.009, 0.0)))
    me = bpy.data.meshes.new('_t')
    lug.to_mesh(me)
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    lug.free()
    return bm


p1 = plate()
part(it, 'plate0', p1, m['plate_pos'], T(-0.04, -0.03, 0.006, 12))
p2 = plate(warp=-0.012)
part(it, 'plate1', p2, m['plate_neg'], T(0.0, 0.035, 0.018, -22, 6, -4))


def sinker():
    prof = [(0.0, 0.0), (0.012, 0.002), (0.019, 0.012), (0.017, 0.028), (0.01, 0.042), (0.004, 0.05), (0.0, 0.052)]
    bm = lathe(prof, 64, 'Z')
    eye = geo.bm_torus(0.006, 0.0018, 16, 6)
    geo.layers(eye)
    bmesh.ops.rotate(eye, verts=eye.verts[:], cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    geo.move(eye, Vector((0, 0, 0.055)))
    me = bpy.data.meshes.new('_t')
    eye.to_mesh(me)
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    eye.free()
    return bm


for k, (x, y, a) in enumerate(((0.1, -0.06, 70), (0.12, 0.04, 140))):
    sk = sinker()
    # грузило лежит на боку
    part(it, 'sinker%d' % k, sk, m['lead'], T(x, y, 0.017, a, 90, 0))

# ---------- 10–12. слитки ----------


def ingot(L, W, H, tx=0.84, ty=0.72, r=0.006, seg=2, notches=(), ndepth=0.0, extra_x=None):
    ex = list(extra_x or [])
    for nx in notches:
        ex += [nx - 0.006, nx, nx + 0.006]
    bm = rbox((L, W, H), r, seg, extra=(ex or None, None, None))
    for v in bm.verts:
        t = (v.co.z + H / 2) / H
        v.co.x *= 1 - (1 - tx) * t
        v.co.y *= 1 - (1 - ty) * t
        for nx in notches:   # насечки поперёк верха (чушка свинца)
            d = abs(v.co.x - nx * (1 - (1 - tx) * t))
            if d < 0.0065 and v.co.z > H / 2 - r * 1.5:
                v.co.z -= ndepth * (1 - d / 0.0065)
    for v in bm.verts:
        v.co.z += H / 2
    return bm


it = item('res_iron')
for k, M in enumerate((T(0.0, -0.046, 0.0, 0), T(0.006, 0.046, 0.0, 2), T(0.0, 0.0, 0.05, 88))):
    bm = ingot(0.24, 0.085, 0.05)
    part(it, 'ingot%d' % k, bm, m['ingot_fe'], M)

it = item('res_copper')
for k, M in enumerate((T(-0.094, 0.012, 0.0, -6), T(0.0, -0.022, 0.0, 0), T(0.094, 0.012, 0.0, 6))):
    bm = ingot(0.2, 0.08, 0.055, tx=0.8, ty=0.62, r=0.012, seg=2)
    part(it, 'ingot%d' % k, bm, m['ingot_cu'], M @ T(0, 0, 0, 90))

it = item('res_lead')
bm = ingot(0.3, 0.11, 0.055, tx=0.9, ty=0.78, r=0.007, notches=(-0.1, -0.035, 0.035, 0.1), ndepth=0.012)
part(it, 'pig', bm, m['ingot_pb'], T(0.0, -0.02, 0.0, 10))
bm = ingot(0.072, 0.11, 0.055, tx=0.86, ty=0.78, r=0.007)
for v in bm.verts:   # отломанная секция: один торец неровный
    if v.co.x > 0.03:
        v.co.x += 0.006 * math.sin(v.co.z * 300 + v.co.y * 140)
part(it, 'piece', bm, m['ingot_pb'], T(0.17, 0.08, 0.0, -35))

# ---------- 13. катушка кабеля ----------
it = item('res_cable')
RF, TF, GAP, RW, RH = 0.145, 0.024, 0.15, 0.1, 0.03
b = 0.006


def flange():
    pr = [(RH, -TF / 2)]
    pr += arc_pts((RF - b, -TF / 2 + b), b, -math.pi / 2, 0, 2)
    pr += arc_pts((RF - b, TF / 2 - b), b, 0, math.pi / 2, 2)
    pr += [(RH, TF / 2)]            # отверстие закрывает ступица — внутренней стенки нет
    bm = lathe(pr, 64, 'X')
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


MR = T(0, 0.03, 0, 35)
for k, sx in enumerate((-1, 1)):
    part(it, 'flange%d' % k, flange(), m['flange'], MR @ T(sx * (GAP / 2 + TF / 2), 0, RF))
drum = lathe([(RW, -GAP / 2), (RW, GAP / 2)], 64, 'X', cap0=False, cap1=False)
part(it, 'drum', drum, m['cable_drum'], MR @ T(0, 0, RF))
hub = lathe([(RH, -GAP / 2 - TF), (RH, GAP / 2 + TF)], 64, 'X', cap0=False, cap1=False)
bmesh.ops.reverse_faces(hub, faces=hub.faces[:])
part(it, 'hub', hub, m['flange'], MR @ T(0, 0, RF))
# свободный конец кабеля: с верха барабана вперёд и вниз, лежит на земле петлёй
cp = [(0.04, -(RW + 0.012) * math.sin(math.pi / 2 * i / 4), RF + (RW + 0.012) * math.cos(math.pi / 2 * i / 4))
      for i in range(5)]
cp += [(0.06, -(RW + 0.025), 0.06), (0.09, -0.16, 0.012), (0.04, -0.21, 0.012), (-0.03, -0.2, 0.012)]
cab = sweep(cp, 0.012, 64, k=3, cap0=True, cap1=True, up=(1, 0, 0))
part(it, 'cable', cab, m['cable'], MR)
core = sweep([(-0.03, -0.2, 0.012), (-0.06, -0.195, 0.012), (-0.072, -0.19, 0.016)], 0.0055, 16, seed=3)
part(it, 'core', core, m['cu_core'], MR)

# ---------- 14. уголь ----------
it = item('res_coal')
rc = random.Random(77)
lumps = []
for k in range(6):
    a = 2 * math.pi * k / 6 + 0.3
    lumps.append((0.075 * math.cos(a), 0.065 * math.sin(a), 0.0, rc.uniform(0.08, 0.1)))
for k in range(3):
    a = 2 * math.pi * k / 3 + 1.0
    lumps.append((0.03 * math.cos(a), 0.03 * math.sin(a), 0.035, rc.uniform(0.085, 0.1)))
lumps.append((0.0, 0.0, 0.075, 0.08))
for k, (x, y, z, s) in enumerate(lumps):
    bm = rock((s, s * rc.uniform(0.7, 0.95), s * rc.uniform(0.6, 0.85)), 300 + k, cuts=8, depth=(0.12, 0.32),
              disp=0.06, smooth=0, sub=3, target=150, flat=0.1, zbias=0.3)
    M = T(x, y, 0, rc.uniform(0, 360), rc.uniform(-15, 15), rc.uniform(-10, 10))
    M = on_ground(bm, M)
    M = Matrix.Translation((0, 0, z)) @ M
    part(it, 'lump%d' % k, bm, m['coal'], M, ang=30)

# ---------- 15. лён ----------
it = item('res_flax')
FL = 0.56
prof = [(0.0, -FL / 2), (0.034, -FL / 2), (0.036, -FL / 2 + 0.01), (0.034, -0.12), (0.028, -0.06), (0.029, -0.02),
        (0.036, 0.06), (0.044, 0.16), (0.048, FL / 2 - 0.01), (0.04, FL / 2), (0.0, FL / 2 + 0.006)]
mats = [1] + [0] * (len(prof) - 3) + [2]
bm = lathe(prof, 64, 'X', mats=mats)
rf = random.Random(5)
for v in bm.verts:
    rho = math.hypot(v.co.y, v.co.z)
    if rho > 0.01:
        a = math.atan2(v.co.z, v.co.y)
        k = 1 + 0.07 * math.sin(5 * a + v.co.x * 9) + 0.04 * math.sin(11 * a)
        v.co.y *= k
        v.co.z *= k * 0.82
part(it, 'sheaf', bm, [m['flax'], m['flax_end'], m['boll']], T(0, 0, 0.046))
tie = sweep([(0.0, 0.036 * math.cos(2 * math.pi * i / 64), 0.036 * 0.82 * math.sin(2 * math.pi * i / 64))
             for i in range(65)], 0.006, 6, k=2, cap0=False, cap1=False)
part(it, 'tie', tie, m['twine'], T(-0.04, 0, 0.046))
# коробочки на верхушках: на стебельках, торчащих из головы снопа
for k in range(9):
    a = 2 * math.pi * k / 9 + rf.uniform(-0.2, 0.2)
    rr_ = rf.uniform(0.025, 0.055)
    p0 = Vector((FL / 2 - 0.03, rr_ * math.cos(a), rr_ * math.sin(a) * 0.82))
    p1 = p0 + Vector((rf.uniform(0.04, 0.08), math.cos(a) * 0.03, math.sin(a) * 0.025))
    st = sweep([p0, (p0 + p1) / 2 + Vector((0, 0, 0.004)), p1], 0.0022, 6, seed=k)
    part(it, 'stalk%d' % k, st, m['flax_s'], T(0, 0, 0.046))
    bl = lathe([(0.0, -0.009), (0.008, -0.005), (0.0095, 0.001), (0.005, 0.007), (0.0, 0.01)], 16, 'X')
    part(it, 'boll%d' % k, bl, m['boll'], T(0, 0, 0.046) @ Matrix.Translation(p1 + Vector((0.006, 0, 0))))

# ---------- 16. ткань ----------
it = item('res_cloth')
CL, th, R1 = 0.44, 0.0045, 0.06
turns = 2 + 150.0 / 360.0        # спираль кончается на 150° — дальше полотно сходит вперёд-вниз на землю
N = int(turns * 64)
path = []
for i in range(N + 1):
    t = i / N
    a = turns * 2 * math.pi * t
    r = 0.03 + (R1 - th / 2 - 0.03) * t
    path.append(Vector((r * math.cos(a), r * math.sin(a))))
d = Vector((-0.5, -0.866))
p = path[-1]
tg = (-R1 + th / 2 - p.y) / d.y
for f in (0.33, 0.66, 1.0):
    path.append(p + d * tg * f)
gnd = path[-1]
for f in (0.4, 0.8):
    path.append(Vector((gnd.x - 0.09 * f, gnd.y)))
prof = []
for i in range(len(path)):
    if i == 0:
        dd = path[1] - path[0]
    elif i == len(path) - 1:
        dd = path[i] - path[i - 1]
    else:
        dd = path[i + 1] - path[i - 1]
    nrm = Vector((dd.y, -dd.x)).normalized()
    prof.append((path[i] + nrm * th / 2, path[i] - nrm * th / 2))
bm = new_bm()
outer = [bm.verts.new((-CL / 2, a_.x, a_.y)) for a_, _ in prof]
inner = [bm.verts.new((-CL / 2, b_.x, b_.y)) for _, b_ in prof]
outer1 = [bm.verts.new((CL / 2, a_.x, a_.y)) for a_, _ in prof]
inner1 = [bm.verts.new((CL / 2, b_.x, b_.y)) for _, b_ in prof]
n = len(prof)
for i in range(n - 1):
    bm.faces.new((outer[i], outer[i + 1], outer1[i + 1], outer1[i]))
    bm.faces.new((inner[i + 1], inner[i], inner1[i], inner1[i + 1]))
    bm.faces.new((outer[i + 1], outer[i], inner[i], inner[i + 1]))
    bm.faces.new((outer1[i], outer1[i + 1], inner1[i + 1], inner1[i]))
for (a0_, b0, a1_, b1) in ((outer[0], inner[0], outer1[0], inner1[0]), (outer[-1], inner[-1], outer1[-1], inner1[-1])):
    bm.faces.new((a0_, a1_, b1, b0))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
for v in bm.verts:
    v.co.y += 0.002 * math.sin(v.co.x * 40)
part(it, 'roll', bm, m['cloth'], T(0, 0, R1), ang=60)
for k, x in enumerate((-0.13, 0.13)):
    tp = [(x, (0.064) * math.cos(2 * math.pi * i / 64), 0.064 * math.sin(2 * math.pi * i / 64)) for i in range(65)]
    part(it, 'tie%d' % k, sweep(tp, 0.0035, 6, k=2, cap0=False, cap1=False), m['twine'], T(0, 0, 0.06))

# ---------- 17. руда железа ----------
it = item('res_ore_iron')
O1 = rock((0.2, 0.15, 0.13), 61, cuts=8, depth=(0.12, 0.3), disp=0.08, smooth=1, sfac=0.25, target=640, flat=0.2,
          zbias=0.3)
part(it, 'chunk0', O1, m['ore_fe'], on_ground(O1, T(-0.05, -0.02, 0, 25)))
O2 = rock((0.15, 0.11, 0.1), 62, cuts=7, depth=(0.15, 0.32), disp=0.08, smooth=1, sfac=0.25, target=520, flat=0.2,
          zbias=0.3)
part(it, 'chunk1', O2, m['ore_fe'], on_ground(O2, T(0.11, 0.05, 0, -40)))
O3 = rock((0.09, 0.08, 0.07), 63, cuts=6, depth=(0.15, 0.3), disp=0.06, smooth=1, sfac=0.25, target=300, flat=0.2)
part(it, 'chunk2', O3, m['ore_fe'], on_ground(O3, T(0.05, -0.1, 0, 10)))

# ---------- 18. руда меди ----------
it = item('res_ore_copper')
Q1 = rock((0.24, 0.17, 0.15), 71, cuts=5, depth=(0.1, 0.25), disp=0.12, smooth=2, sfac=0.4, target=700, flat=0.22,
          zbias=0.5)
M1 = on_ground(Q1, T(-0.03, 0.0, 0, -15))
part(it, 'chunk0', Q1, m['ore_cu'], M1)
Q2 = rock((0.11, 0.09, 0.08), 72, cuts=5, depth=(0.12, 0.3), disp=0.1, smooth=1, sfac=0.4, target=320, flat=0.2)
part(it, 'chunk1', Q2, m['ore_cu'], on_ground(Q2, T(0.14, -0.06, 0, 30)))
# натёки малахита: полушария на верхней стороне большой глыбы
me_tmp = bpy.data.meshes.new('_q')
Qc = bmesh.new()
Qc.from_mesh(bpy.data.objects['res_ore_copper.chunk0'].data)
Qc.verts.ensure_lookup_table()
Qc.normal_update()
top = sorted(Qc.verts, key=lambda v: -(v.co.z + 0.3 * v.co.x))
rq = random.Random(8)
picked = []
for v in top:
    if all((v.co - p.co).length > 0.035 for p in picked) and v.normal.z > 0.2:
        picked.append(v)
    if len(picked) >= 5:
        break
for k, v in enumerate(picked):
    s = rq.uniform(0.016, 0.026)
    kn = geo.bm_ico(s, 2, 0.6)
    q = v.normal.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    part(it, 'mala%d' % k, kn, m['mala'], M1 @ Matrix.Translation(v.co - v.normal * s * 0.15) @ q, ang=60)
Qc.free()
bpy.data.meshes.remove(me_tmp)

# ======================================================================================================
tot = {}
for nm in NAMES:
    n = 0
    for o in IT.Item.ALL[nm].parts:
        dg = bpy.context.evaluated_depsgraph_get()
        n += sum(len(p.vertices) - 2 for p in o.data.polygons)
    tot[nm] = n
    print('TRIS', nm, n)
print('TRIS ALL', sum(tot.values()))
bpy.context.scene['items'] = NAMES
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'items_res.blend'))
print('SAVED', len(NAMES))

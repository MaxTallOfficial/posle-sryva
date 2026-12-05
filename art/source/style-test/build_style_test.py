# Тест стиля «Пластик и растр»: газонокосильщик, кусок земли, берёза, ящик.
# Запуск: Blender -b --factory-startup --python build_style_test.py
# Всё строится с нуля: геометрия и материалы создаются кодом, без внешних файлов.
import bpy, bmesh, math, random, os
from mathutils import Vector, Euler

OUT = os.path.dirname(os.path.abspath(__file__))
random.seed(7)


# ---------- утилиты ----------
def s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hx(h):
    h = h.lstrip('#')
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (s2l(r), s2l(g), s2l(b), 1.0)


def S(node, key, out=False):
    socks = node.outputs if out else node.inputs
    if isinstance(key, int):
        return socks[key]
    for s in socks:
        if (s.identifier == key or s.name == key) and s.enabled:
            return s
    for s in socks:
        if s.identifier == key or s.name == key:
            return s
    raise KeyError(key)


def put(nt, sock, v):
    if isinstance(v, bpy.types.NodeSocket):
        nt.links.new(v, sock)
    else:
        sock.default_value = v


def fm(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    put(nt, n.inputs[0], a)
    if b is not None:
        put(nt, n.inputs[1], b)
    return n.outputs[0]


def mixc(nt, fac, a, b, blend='MIX'):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = blend
    put(nt, n.inputs[0], fac)
    put(nt, S(n, 'A_Color'), a)
    put(nt, S(n, 'B_Color'), b)
    return S(n, 'Result_Color', True)


def vm(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeVectorMath')
    n.operation = op
    put(nt, n.inputs[0], a)
    if b is not None:
        put(nt, n.inputs[1], b)
    return n.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else n.outputs['Vector']


def maprange(nt, v, a, b, c, d):
    n = nt.nodes.new('ShaderNodeMapRange')
    n.clamp = True
    put(nt, S(n, 'Value'), v)
    S(n, 'From Min').default_value = a
    S(n, 'From Max').default_value = b
    S(n, 'To Min').default_value = c
    S(n, 'To Max').default_value = d
    return S(n, 'Result', True)


def noise(nt, vec, scale, detail=1.0, offset=(0, 0, 0), stretch=None):
    if stretch or any(offset):
        mp = nt.nodes.new('ShaderNodeMapping')
        put(nt, mp.inputs['Vector'], vec)
        mp.inputs['Location'].default_value = offset
        if stretch:
            mp.inputs['Scale'].default_value = stretch
        vec = mp.outputs[0]
    n = nt.nodes.new('ShaderNodeTexNoise')
    put(nt, n.inputs['Vector'], vec)
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    return n.outputs['Fac']


def sepxyz(nt, vec):
    n = nt.nodes.new('ShaderNodeSeparateXYZ')
    put(nt, n.inputs[0], vec)
    return n.outputs


# ---------- сцена ----------
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x = 1600
sc.render.resolution_y = 900
sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = 32
sc.eevee.use_shadows = True
try:
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
except Exception as e:
    print('view transform', e)

VL = bpy.context.view_layer
for _n in ('m1', 'm2', 'm3'):
    _a = VL.aovs.add()
    _a.name = _n
    _a.type = 'VALUE'

# ---------- тун-шейдер: мягкие ступени света, цветные тени, свет фонарей ----------
def make_toon():
    ng = bpy.data.node_groups.new('Toon', 'ShaderNodeTree')
    it = ng.interface
    it.new_socket('Color', in_out='INPUT', socket_type='NodeSocketColor')
    for nm in ('Raster', 'Gloss', 'Rim', 'EmitStrength'):
        it.new_socket(nm, in_out='INPUT', socket_type='NodeSocketFloat')
    it.new_socket('Emit', in_out='INPUT', socket_type='NodeSocketColor')
    it.new_socket('Normal', in_out='INPUT', socket_type='NodeSocketVector')
    it.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    gi = ng.nodes.new('NodeGroupInput')
    go = ng.nodes.new('NodeGroupOutput')
    geo = ng.nodes.new('ShaderNodeNewGeometry')
    nmix = ng.nodes.new('ShaderNodeMix')
    nmix.data_type = 'VECTOR'
    ng.links.new(fm(ng, 'GREATER_THAN', vm(ng, 'LENGTH', gi.outputs['Normal']), 0.5), nmix.inputs[0])
    ng.links.new(geo.outputs['Normal'], S(nmix, 'A_Vector'))
    ng.links.new(gi.outputs['Normal'], S(nmix, 'B_Vector'))
    NRM = S(nmix, 'Result_Vector', True)

    def val(name, v):
        n = ng.nodes.new('ShaderNodeValue'); n.name = n.label = name
        n.outputs[0].default_value = v
        return n.outputs[0]

    def rgb(name, c):
        n = ng.nodes.new('ShaderNodeRGB'); n.name = n.label = name
        n.outputs[0].default_value = c
        return n.outputs[0]

    lscale = val('P_lscale', 1.0)
    r_on = val('P_raster', 0.0)
    r_scale = val('P_rscale', 1.0)
    cells = val('P_cells', 128.0)
    aspect = val('P_aspect', 16 / 9)
    s0, s1, s2 = val('P_s0', 0.62), val('P_s1', 0.84), val('P_s2', 1.0)
    t1, t2, w = val('P_t1', 0.40), val('P_t2', 0.68), val('P_w', 0.03)
    w2 = val('P_w2', 0.03)
    huek, desat, vig = val('P_hue', 0.0), val('P_desat', 0.0), val('P_vig', 0.0)
    aok, litg = val('P_ao', 0.5), val('P_litgrade', 0.0)
    grade = rgb('P_grade', (1, 1, 1, 1))
    stint = rgb('P_stint', (0.74, 0.80, 1.0, 1))
    dotc = rgb('P_dot', (0.66, 0.68, 0.78, 1))

    dif = ng.nodes.new('ShaderNodeBsdfDiffuse')
    dif.inputs['Color'].default_value = (1, 1, 1, 1)
    ng.links.new(NRM, dif.inputs['Normal'])
    s2r = ng.nodes.new('ShaderNodeShaderToRGB')
    ng.links.new(dif.outputs[0], s2r.inputs[0])
    Lc = s2r.outputs['Color']
    bw = ng.nodes.new('ShaderNodeRGBToBW')
    ng.links.new(Lc, bw.inputs[0])
    L = bw.outputs[0]
    Ln = fm(ng, 'DIVIDE', L, lscale)

    def step(t, ww):
        lo = fm(ng, 'SUBTRACT', t, ww)
        return fm(ng, 'DIVIDE', fm(ng, 'SUBTRACT', Ln, lo), fm(ng, 'MULTIPLY', ww, 2.0), clamp=True)

    b1, b2 = step(t1, w), step(t2, w2)
    band = fm(ng, 'ADD', s0, fm(ng, 'ADD', fm(ng, 'MULTIPLY', fm(ng, 'SUBTRACT', s1, s0), b1),
                                fm(ng, 'MULTIPLY', fm(ng, 'SUBTRACT', s2, s1), b2)))
    base = gi.outputs['Color']
    shaded = mixc(ng, 1.0, base, band, 'MULTIPLY')
    smask = fm(ng, 'SUBTRACT', 1.0, b1)
    col = mixc(ng, smask, shaded, mixc(ng, 1.0, shaded, stint, 'MULTIPLY'))
    # цвет света (фонарь, красное свечение машины)
    hue = mixc(ng, 1.0, Lc, fm(ng, 'ADD', L, 0.002), 'DIVIDE')
    col = mixc(ng, huek, col, mixc(ng, 1.0, col, hue, 'MULTIPLY'))

    # экранный растр (выключен по умолчанию, оставлен для сравнения)
    tc = ng.nodes.new('ShaderNodeTexCoord')
    comb = ng.nodes.new('ShaderNodeCombineXYZ')
    ng.links.new(fm(ng, 'MULTIPLY', aspect, cells), comb.inputs[0])
    ng.links.new(cells, comb.inputs[1])
    comb.inputs[2].default_value = 0.0
    uv = vm(ng, 'MULTIPLY', tc.outputs['Window'], comb.outputs[0])
    d = vm(ng, 'LENGTH', vm(ng, 'SUBTRACT', vm(ng, 'FRACTION', uv), (0.5, 0.5, 0.0)))
    rad = fm(ng, 'MULTIPLY', maprange(ng, Ln, 0.10, 0.70, 0.46, 0.0), r_scale)
    dotf = fm(ng, 'MULTIPLY', fm(ng, 'MULTIPLY', fm(ng, 'LESS_THAN', d, rad), gi.outputs['Raster']), r_on)
    col = mixc(ng, dotf, col, mixc(ng, 1.0, col, dotc, 'MULTIPLY'))

    # мягкое контактное затенение в щелях и под предметами
    ao = ng.nodes.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = 0.3
    ng.links.new(NRM, ao.inputs['Normal'])
    aom = fm(ng, 'ADD', fm(ng, 'MULTIPLY', fm(ng, 'SUBTRACT', ao.outputs['AO'], 1.0), aok), 1.0)
    col = mixc(ng, 1.0, col, aom, 'MULTIPLY')

    # блик
    gl = ng.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.22
    ng.links.new(NRM, gl.inputs['Normal'])
    s2r2 = ng.nodes.new('ShaderNodeShaderToRGB')
    ng.links.new(gl.outputs[0], s2r2.inputs[0])
    bw2 = ng.nodes.new('ShaderNodeRGBToBW')
    ng.links.new(s2r2.outputs['Color'], bw2.inputs[0])
    hi = fm(ng, 'GREATER_THAN', fm(ng, 'DIVIDE', bw2.outputs[0], lscale), 0.85)
    col = mixc(ng, fm(ng, 'MULTIPLY', fm(ng, 'MULTIPLY', hi, gi.outputs['Gloss']), 0.35), col, (1, 1, 1, 1), 'ADD')

    # тёплый контровой свет
    lw = ng.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    rim = fm(ng, 'GREATER_THAN', S(lw, 'Facing', True), 0.74)
    rim = fm(ng, 'MULTIPLY', rim, b1)
    rim = fm(ng, 'MULTIPLY', fm(ng, 'MULTIPLY', rim, gi.outputs['Rim']), 0.16)
    col = mixc(ng, rim, col, (1.0, 0.78, 0.5, 1), 'ADD')

    # ночь: обесцвечивание и синий тон везде, кроме света фонаря
    gcol = ng.nodes.new('ShaderNodeRGBToBW')
    ng.links.new(col, gcol.inputs[0])
    nolit = fm(ng, 'SUBTRACT', 1.0, b2)
    col = mixc(ng, fm(ng, 'MULTIPLY', desat, nolit), col, gcol.outputs[0])
    geff = mixc(ng, fm(ng, 'MULTIPLY', b2, litg), grade, (1, 1, 1, 1))
    col = mixc(ng, 1.0, col, geff, 'MULTIPLY')
    # виньетка: ночью края кадра уходят в темноту
    wx = sepxyz(ng, tc.outputs['Window'])
    dx = fm(ng, 'MULTIPLY', fm(ng, 'SUBTRACT', wx[0], 0.5), aspect)
    dy = fm(ng, 'SUBTRACT', wx[1], 0.5)
    rr = fm(ng, 'SQRT', fm(ng, 'ADD', fm(ng, 'MULTIPLY', dx, dx), fm(ng, 'MULTIPLY', dy, dy)))
    vv = fm(ng, 'MULTIPLY', maprange(ng, rr, 0.30, 0.95, 0.0, 1.0), vig)
    col = mixc(ng, 1.0, col, fm(ng, 'SUBTRACT', 1.0, vv), 'MULTIPLY')

    e1 = ng.nodes.new('ShaderNodeEmission')
    ng.links.new(col, e1.inputs['Color'])
    e1.inputs['Strength'].default_value = 1.0
    e2 = ng.nodes.new('ShaderNodeEmission')
    ng.links.new(gi.outputs['Emit'], e2.inputs['Color'])
    ng.links.new(gi.outputs['EmitStrength'], e2.inputs['Strength'])
    add = ng.nodes.new('ShaderNodeAddShader')
    ng.links.new(e1.outputs[0], add.inputs[0])
    ng.links.new(e2.outputs[0], add.inputs[1])
    ng.links.new(add.outputs[0], go.inputs['Shader'])
    return ng


TOON = make_toon()


def toon_mat(name, color=None, build=None, raster=1.0, gloss=0.0, rim=0.0, bump=None, bump_strength=0.6):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    g = nt.nodes.new('ShaderNodeGroup')
    g.node_tree = TOON
    g.name = 'TOON'
    nt.links.new(g.outputs['Shader'], out.inputs['Surface'])
    if build:
        put(nt, g.inputs['Color'], build(nt, g))
    else:
        g.inputs['Color'].default_value = color
    g.inputs['Raster'].default_value = raster
    g.inputs['Gloss'].default_value = gloss
    g.inputs['Rim'].default_value = rim
    g.inputs['Emit'].default_value = (0, 0, 0, 1)
    g.inputs['EmitStrength'].default_value = 0.0
    if bump:
        bn = nt.nodes.new('ShaderNodeBump')
        bn.inputs['Strength'].default_value = bump_strength
        try:
            bn.inputs['Distance'].default_value = 0.004
        except Exception:
            pass
        nt.links.new(bump(nt), bn.inputs['Height'])
        nt.links.new(bn.outputs['Normal'], g.inputs['Normal'])
    # маски групп для внешнего контура (AOV)
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    for i in (1, 2, 3):
        cm = nt.nodes.new('ShaderNodeMath')
        cm.operation = 'COMPARE'
        nt.links.new(oi.outputs['Object Index'], cm.inputs[0])
        cm.inputs[1].default_value = i
        cm.inputs[2].default_value = 0.1
        ao_ = nt.nodes.new('ShaderNodeOutputAOV')
        try:
            ao_.aov_name = 'm%d' % i
        except Exception:
            ao_.name = 'm%d' % i
        nt.links.new(cm.outputs[0], ao_.inputs['Value'])
    return m


# износ: выгорание сверху, потёртые рёбра крупными пятнами, грязь снизу
def worn(base, under, fade, dirt, zlow, zhigh, edge_thr=0.56, nscale=2.2, seed=0.0,
         fade_amt=0.8, dirt_amt=0.8, extra=None):
    def build(nt, g):
        tc = nt.nodes.new('ShaderNodeTexCoord')
        p = tc.outputs['Object']
        nz = sepxyz(nt, tc.outputs['Normal'])[2]
        n = noise(nt, p, nscale, 1.0, (seed, seed * 1.7, 0))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, nz, 0.45, 1.0, 0.0, 1.0), fade_amt), base, fade)
        fine = noise(nt, p, 11.0, 2.0, (seed * 3.1, 0.7, 0))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, fine, 0.4, 0.7, 0.0, 1.0), 0.5), c,
                 mixc(nt, 1.0, c, (0.9, 0.9, 0.88, 1), 'MULTIPLY'))
        at = nt.nodes.new('ShaderNodeAttribute')
        at.attribute_type = 'GEOMETRY'
        at.attribute_name = 'edge'
        em = fm(nt, 'MULTIPLY', at.outputs['Fac'], fm(nt, 'GREATER_THAN', n, edge_thr))
        c = mixc(nt, em, c, under)
        z = sepxyz(nt, p)[2]
        zz = fm(nt, 'ADD', z, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', n, 0.5), (zhigh - zlow) * 0.9))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, zz, zlow, zhigh, 1.0, 0.0), dirt_amt), c, dirt)
        if extra:
            c = extra(nt, p, n, c)
        return c
    return build


# ---------- геометрия ----------
COLL = sc.collection
OUTLINE = toon_mat('Outline', color=hx('#1E1A17'), raster=0)
OUTLINE.use_backface_culling = True


def mk_obj(name, bm, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, wnormal=True):
    me = bpy.data.meshes.new(name)
    if smooth:
        for f in bm.faces:
            f.smooth = True
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    COLL.objects.link(ob)
    if mat:
        me.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    if wnormal and smooth:
        md = ob.modifiers.new('WN', 'WEIGHTED_NORMAL')
        md.keep_sharp = True
    return ob


def outline(ob, t=0.011):
    return None  # контур теперь делает единая система (маски + Freestyle)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * t
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(ob.name + '_ol')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(OUTLINE)
    ol = bpy.data.objects.new(ob.name + '_ol', me)
    COLL.objects.link(ol)
    ol.parent = ob
    ol.visible_shadow = False
    return ol


def bm_rbox(size, bevel, seg=4, dome=0.0, edge=True, wedge=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    lay = bm.faces.layers.float.new('edge') if edge else None
    if bevel > 0:
        res = bmesh.ops.bevel(bm, geom=bm.verts[:] + bm.edges[:], offset=bevel, segments=seg,
                              profile=0.5, affect='EDGES', clamp_overlap=True)
        if lay:
            for f in res['faces']:
                f[lay] = 1.0
    if dome:
        hz = size[2] / 2
        for v in bm.verts:
            t = max(0.0, v.co.z / hz)
            k = 1 - dome * t * t
            v.co.x *= k
            v.co.y *= k
    if wedge:
        hy, hz = size[1] / 2, size[2] / 2
        for v in bm.verts:
            if v.co.z > 0:
                v.co.z += wedge * (v.co.y / hy) * (v.co.z / hz)
    return bm


def taper_bm(bm, hy, taper):
    for v in bm.verts:
        f = max(0.0, -v.co.y / hy)
        v.co.x *= 1 - taper * f * f
    return bm


def bm_rrect_prism(w, l, r, h, seg=6):
    bm = bmesh.new()
    pts = []
    for cx, cy, a0 in ((w / 2 - r, l / 2 - r, 0), (-w / 2 + r, l / 2 - r, 90),
                       (-w / 2 + r, -l / 2 + r, 180), (w / 2 - r, -l / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    bot = [bm.verts.new((x, y, -h / 2)) for x, y in pts]
    top = [bm.verts.new((x, y, h / 2)) for x, y in pts]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    lay = bm.faces.layers.float.new('edge')
    return bm


def bm_cyl(r, h, seg=24, knobs=0, knob_depth=0.08):
    bm = bmesh.new()
    pts = []
    n = seg if not knobs else knobs * 2
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r * (1 - knob_depth) if (knobs and i % 2) else r
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    bot = [bm.verts.new((x, y, -h / 2)) for x, y in pts]
    top = [bm.verts.new((x, y, h / 2)) for x, y in pts]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.faces.layers.float.new('edge')
    return bm


def bm_torus(R, r, seg=24, rseg=8, arc=360.0, flat=1.0):
    bm = bmesh.new()
    rings = []
    closed = arc >= 360
    n = seg if closed else seg + 1
    for i in range(n):
        a = math.radians(arc * i / seg)
        ring = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b) * flat
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for i in range(n if closed else n - 1):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(rseg):
            k = (j + 1) % rseg
            bm.faces.new((a[j], b[j], b[k], a[k]))
    bm.faces.layers.float.new('edge')
    return bm


def bm_ico(r, sub=2, squash=1.0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        v.co.z *= squash
    bm.faces.layers.float.new('edge')
    return bm


# ---------- материалы ----------
WHITE = '#E9ECE6'
def body_extra(nt, p, n, c):
    xyz = sepxyz(nt, p)
    front = maprange(nt, xyz[1], -0.28, -0.46, 0.0, 1.0)
    low = maprange(nt, xyz[2], 0.02, -0.08, 0.0, 1.0)
    m = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', front, low), fm(nt, 'GREATER_THAN', n, 0.38))
    return mixc(nt, fm(nt, 'MULTIPLY', m, 0.85), c, hx('#6F8A3A'))


M_body = toon_mat('MowerShell', build=worn(hx(WHITE), hx('#A3A79F'), hx('#E6DCC0'), hx('#66684A'),
                                           -0.12, 0.03, edge_thr=0.53, nscale=1.8, seed=1.3, fade_amt=0.6,
                                           dirt_amt=0.9, extra=body_extra), rim=1.0)
M_shard = toon_mat('Shard', build=worn(hx(WHITE), hx('#9EA39E'), hx('#E6DCC0'), hx('#5F6A45'),
                                       -0.02, 0.0, edge_thr=0.5, nscale=4.0), raster=0.0)
M_sage = toon_mat('MowerSage', build=worn(hx('#8FAE8B'), hx('#6F826C'), hx('#AEBD98'), hx('#6B654A'),
                                          -0.03, -0.03, edge_thr=0.62, nscale=2.5, seed=4.1, fade_amt=0.35), rim=1.0)
M_rubber = toon_mat('Rubber', build=worn(hx('#34373A'), hx('#4A4D4F'), hx('#45484A'), hx('#5E5843'),
                                         -0.05, 0.0, edge_thr=0.7, nscale=3.0, seed=2.0, fade_amt=0.6), raster=0.0)
M_graph = toon_mat('Graphite', color=hx('#2F3236'), raster=0.0)


def rust_extra(nt, p, n, c):
    n2 = noise(nt, p, 7.0, 2.0, (3.1, 0.2, 0))
    return mixc(nt, fm(nt, 'GREATER_THAN', n2, 0.52), c, hx('#8A4B2A'))


M_metal = toon_mat('BladeMetal', build=worn(hx('#A8B0B4'), hx('#D8DEE0'), hx('#B5BBBE'), hx('#7A5634'),
                                            -0.02, 0.0, edge_thr=0.3, nscale=5.0, extra=rust_extra), raster=0.0, gloss=1.0)
M_grass_stuck = toon_mat('StuckGrass', color=hx('#6E8F3A'), raster=0.0)
M_sticker = toon_mat('Sticker', build=worn(hx('#D8C39A'), hx('#B8A27A'), hx('#E6D8B8'), hx('#6B654A'),
                                           -0.2, -0.2, nscale=4.0), raster=0.0)
M_stripe = toon_mat('StickerStripe', color=hx('#3D5A6B'), raster=0.0)
M_crack = toon_mat('GlassCrack', color=hx('#8E979C'), raster=0.0)

# лицо: чёрное стекло со светодиодной матрицей
FACE_DAY = [
    "....................",
    "...###.......###....",
    "..#####.....##.##...",
    "..#####.....#...+...",
    "...###.......#.#....",
    "....................",
    "....#..........#....",
    ".....##......##.....",
    ".......######.......",
    "....................",
]
FACE_NIGHT = [
    "....................",
    "..##............##..",
    "...####......####...",
    "....####....####....",
    ".....###....###.....",
    "....................",
    ".....##########.....",
    "....#..........#....",
    "....................",
    "....................",
]


def face_img(name, rows):
    h, w = len(rows), len(rows[0])
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    px = []
    for y in range(h):
        row = rows[h - 1 - y]
        for x in range(w):
            v = {'#': 1.0, '+': 0.3}.get(row[x], 0.0)
            px += [v, v, v, 1.0]
    img.pixels = px
    img.update()
    img.pack()
    return img


IMG_DAY = face_img('FaceDay', FACE_DAY)
IMG_NIGHT = face_img('FaceNight', FACE_NIGHT)
PW, PH, COLS, ROWS = 0.26, 0.13, 20, 10


def face_build(nt, g):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    p = sepxyz(nt, tc.outputs['Object'])
    u = fm(nt, 'ADD', fm(nt, 'DIVIDE', p[0], PW), 0.5)
    v = fm(nt, 'ADD', fm(nt, 'DIVIDE', p[2], PH), 0.5)
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(u, comb.inputs[0]); nt.links.new(v, comb.inputs[1])
    im = nt.nodes.new('ShaderNodeTexImage'); im.name = 'FACEIMG'
    im.image = IMG_DAY
    im.interpolation = 'Closest'
    im.extension = 'CLIP'
    nt.links.new(comb.outputs[0], im.inputs['Vector'])
    comb2 = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(fm(nt, 'FRACT', fm(nt, 'MULTIPLY', u, COLS)), comb2.inputs[0])
    nt.links.new(fm(nt, 'FRACT', fm(nt, 'MULTIPLY', v, ROWS)), comb2.inputs[1])
    d = vm(nt, 'LENGTH', vm(nt, 'SUBTRACT', comb2.outputs[0], (0.5, 0.5, 0.0)))
    dot = fm(nt, 'LESS_THAN', d, 0.36)
    inside = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', u, 0.0), fm(nt, 'LESS_THAN', u, 1.0)),
                fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', v, 0.0), fm(nt, 'LESS_THAN', v, 1.0)))
    lit = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', S(im, 'Color', True), dot), inside)
    ledc = nt.nodes.new('ShaderNodeRGB'); ledc.name = 'LEDCOL'
    ledc.outputs[0].default_value = (0.55, 0.95, 1.0, 1)
    leds = nt.nodes.new('ShaderNodeValue'); leds.name = 'LEDSTR'
    leds.outputs[0].default_value = 3.0
    nt.links.new(ledc.outputs[0], g.inputs['Emit'])
    nt.links.new(fm(nt, 'MULTIPLY', lit, leds.outputs[0]), g.inputs['EmitStrength'])
    return mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', dot, inside), 0.6), hx('#15171A'), hx('#262A2E'))


M_face = toon_mat('FaceGlass', build=face_build, raster=0.0, gloss=1.0)


def strip_build(nt, g):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    p = tc.outputs['Object']
    alive = fm(nt, 'GREATER_THAN', noise(nt, p, 3.0, 0.0, (5.0, 1.0, 0)), 0.36)
    ledc = nt.nodes.new('ShaderNodeRGB'); ledc.name = 'LEDCOL'
    ledc.outputs[0].default_value = (0.55, 0.95, 1.0, 1)
    leds = nt.nodes.new('ShaderNodeValue'); leds.name = 'LEDSTR'
    leds.outputs[0].default_value = 2.2
    nt.links.new(ledc.outputs[0], g.inputs['Emit'])
    nt.links.new(fm(nt, 'MULTIPLY', alive, leds.outputs[0]), g.inputs['EmitStrength'])
    return hx('#3A3F44')


M_strip = toon_mat('LightStrip', build=strip_build, raster=0.0)

# ---------- газонокосильщик ----------
# Дизайн-система: светлая главная масса (дека, голова), тёмные опоры (колёса, юбка, ручка, мешок),
# один насыщенный акцент линейки (кожух мотора). Приметы настоящей газонокосилки + признаки робота.
# Масштаб ×1.45 к реальному: машины в игре крупнее, чтобы читаться с одного сантиметра.
MOWER_SCALE = 1.45
ACCENT = '#2F6FD0'


def seam_bump(hw, hl, inset=0.03, width=0.007, zmin=0.0):
    def b(nt):
        p = sepxyz(nt, nt.nodes.new('ShaderNodeTexCoord').outputs['Object'])
        dx = fm(nt, 'SUBTRACT', fm(nt, 'ABSOLUTE', p[0]), hw - inset)
        dy = fm(nt, 'SUBTRACT', fm(nt, 'ABSOLUTE', p[1]), hl - inset)
        g = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'MAXIMUM', dx, dy)), 0.0, width, 1.0, 0.0)
        return fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', g, fm(nt, 'GREATER_THAN', p[2], zmin)), -1.0)
    return b


def grid_bump(step=0.04, width=0.22):
    def b(nt):
        p = sepxyz(nt, nt.nodes.new('ShaderNodeTexCoord').outputs['Object'])
        gx = fm(nt, 'LESS_THAN', fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', p[0], p[1]), step)), width)
        gz = fm(nt, 'LESS_THAN', fm(nt, 'FRACT', fm(nt, 'DIVIDE', p[2], step)), width)
        return fm(nt, 'MULTIPLY', fm(nt, 'MAXIMUM', gx, gz), -1.0)
    return b


def deck_extra(nt, p, n, c):
    xyz = sepxyz(nt, p)
    front = maprange(nt, xyz[1], -0.18, -0.34, 0.0, 1.0)
    low = maprange(nt, xyz[2], 0.0, -0.06, 0.0, 1.0)
    m = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', front, low), fm(nt, 'GREATER_THAN', n, 0.38))
    return mixc(nt, fm(nt, 'MULTIPLY', m, 0.85), c, hx('#6F8A3A'))


M_deck = toon_mat('Deck', build=worn(hx('#ECEDE7'), hx('#B6B9B1'), hx('#E9E0C8'), hx('#5E6146'),
                                     -0.065, 0.0, edge_thr=0.55, nscale=2.0, seed=1.3, fade_amt=0.5,
                                     dirt_amt=0.85, extra=deck_extra),
                  gloss=0.5, rim=1.0, bump=seam_bump(0.204, 0.228, 0.03, 0.007, 0.05))
M_white = toon_mat('White', build=worn(hx('#ECEDE7'), hx('#B6B9B1'), hx('#E9E0C8'), hx('#5E6146'),
                                       -0.2, -0.12, edge_thr=0.58, nscale=2.5, seed=2.2, fade_amt=0.5),
                   gloss=0.5, rim=1.0)
M_accent = toon_mat('Accent', build=worn(hx(ACCENT), hx('#7FA3E0'), hx('#4F86D2'), hx('#4A4A3A'),
                                         -0.08, -0.04, edge_thr=0.6, nscale=2.5, seed=8.0, fade_amt=0.45),
                    gloss=0.6, rim=1.0, bump=seam_bump(0.13, 0.12, 0.025, 0.006, 0.02))
M_bagfab = toon_mat('BagFabric', build=worn(hx('#3D433F'), hx('#555C57'), hx('#4E5550'), hx('#5B5A42'),
                                            -0.12, -0.05, edge_thr=0.6, nscale=3.0, seed=6.0),
                    bump=grid_bump(), bump_strength=0.5)
M_clip = toon_mat('Clippings', build=lambda nt, g: mixc(
    nt, maprange(nt, noise(nt, nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], 14.0, 2.0), 0.4, 0.6, 0.0, 1.0),
    hx('#7FA048'), hx('#A8BD5E')), raster=0.0)
M_warn = toon_mat('WarnYellow', color=hx('#F2C230'), raster=0.0)
M_tire = toon_mat('Tire', build=worn(hx('#33363A'), hx('#4C4F52'), hx('#3E4144'), hx('#33363A'),
                                     -1.0, -1.0, edge_thr=0.62, nscale=3.0, seed=3.3, fade_amt=0.3, dirt_amt=0.0), raster=0.0)
M_leaf_y = toon_mat('DryLeafY', color=hx('#C9B24A'), raster=0.0)
M_leaf_g = toon_mat('DryLeafG', color=hx('#A3A955'), raster=0.0)

mower = bpy.data.objects.new('Mower', None)
COLL.objects.link(mower)
mower.location = (-0.45, -0.75, 0)
mower.rotation_euler = (0, 0, math.radians(28))


def dent(bm, center, radius, depth):
    bm.normal_update()
    c = Vector(center)
    for v in bm.verts:
        dd = (v.co - c).length
        if dd < radius:
            v.co -= v.normal * depth * (1 - dd / radius) ** 2


def tube(name, p0, p1, r, mat, parent, seg=12):
    p0, p1 = Vector(p0), Vector(p1)
    dv = p1 - p0
    return mk_obj(name, bm_cyl(r, dv.length, seg), mat, parent, (p0 + p1) / 2, dv.to_track_quat('Z', 'Y').to_euler())


def leaf(parent, loc, mat):
    lb = bmesh.new()
    a, b = 0.03, 0.017
    lb.faces.new([lb.verts.new(q) for q in ((-a, 0, 0), (0, -b, 0.002), (a, 0, 0), (0, b, 0.002))])
    mk_obj('DryLeaf', lb, mat, parent, loc, (0, 0, random.uniform(0, 3.14)), smooth=False)


def tri_bm(side, z=0.0):
    bm = bmesh.new()
    h = side * math.sqrt(3) / 2
    bm.faces.new([bm.verts.new(q) for q in ((-side / 2, -h / 3, z), (side / 2, -h / 3, z), (0, 2 * h / 3, z))])
    return bm


def bar(name, size, mat, parent, loc, rot=(0, 0, 0)):
    return mk_obj(name, bm_rbox(size, min(size) * 0.3, 1), mat, parent, loc, rot)


DW, DL, DH = 0.62, 0.68, 0.13
DZ = 0.14
DTOP = DZ + DH / 2
TAPER = 0.1
bmd = taper_bm(bm_rbox((DW, DL, DH), 0.055, 5, dome=0.2), DL / 2, TAPER)
dent(bmd, (-0.27, -0.27, 0.03), 0.10, 0.018)
mk_obj('Deck', bmd, M_deck, mower, (0, 0, DZ))
mk_obj('Skirt', taper_bm(bm_rrect_prism(DW + 0.035, DL + 0.035, 0.07, 0.05), DL / 2, TAPER),
       M_rubber, mower, (0, 0, 0.088), smooth=False)
mk_obj('Strip', taper_bm(bm_rrect_prism(DW + 0.014, DL + 0.014, 0.06, 0.014), DL / 2, TAPER),
       M_strip, mower, (0, 0, 0.118), smooth=False)
# решётки и болты-«пятаки» на деке
for x in (-0.11, 0.0, 0.11):
    bar('Vent', (0.085, 0.022, 0.02), M_graph, mower, (x, 0.2, DTOP - 0.004))
for sx in (-1, 1):
    for sy in (-1, 1):
        mk_obj('Bolt', bm_cyl(0.016, 0.012, 12), M_graph, mower, (sx * 0.18, sy * 0.2, DTOP + 0.002))
# колёса с белыми колпаками
for sx in (-1, 1):
    for nm, r, w, x, y in (('Rear', 0.13, 0.08, 0.375, 0.22), ('Front', 0.095, 0.065, 0.345, -0.24)):
        mk_obj('Tire' + nm, bm_cyl(r, w, knobs=16, knob_depth=0.1), M_tire, mower,
               (sx * x, y, r), (0, math.radians(90), 0), smooth=False)
        mk_obj('Cap' + nm, bm_cyl(r * 0.5, 0.012, 20), M_white, mower,
               (sx * (x + w / 2 + 0.004), y, r), (0, math.radians(90), 0))
        mk_obj('CapBolt' + nm, bm_cyl(0.016, 0.02, 10), M_graph, mower,
               (sx * (x + w / 2 + 0.01), y, r), (0, math.radians(90), 0))
    bar('Lever', (0.03, 0.09, 0.03), M_rubber, mower, (sx * 0.3, 0.27, DTOP + 0.02), (math.radians(30), 0, 0))
# кожух мотора — акцент линейки, регулятор со световым кольцом
mk_obj('MotorCover', bm_rbox((0.30, 0.28, 0.14), 0.06, 5, dome=0.35), M_accent, mower, (0, 0.04, DTOP + 0.05))
knob = mk_obj('Knob', bm_cyl(0.06, 0.04, 32), M_graph, mower, (0, 0.04, DTOP + 0.135))
bar('KnobGrip', (0.016, 0.095, 0.02), M_rubber, knob, (0, 0, 0.026))
mk_obj('KnobRing', bm_torus(0.071, 0.006, 40, 6, flat=0.6), M_strip, mower, (0, 0.04, DTOP + 0.127))
mk_obj('LogoRing', bm_torus(0.028, 0.0045, 32, 6, flat=0.45), M_white, mower, (0, -0.101, DTOP + 0.055), (math.radians(90), 0, 0))
mk_obj('LogoArc', bm_torus(0.015, 0.004, 16, 6, arc=180, flat=0.45), M_white, mower, (0, -0.101, DTOP + 0.05), (math.radians(90), 0, 0))
for i, (ln, dz) in enumerate(((0.12, 0.03), (0.08, 0.012), (0.1, -0.006))):
    bar('Label', (0.003, ln, 0.008), M_white, mower, (0.151, 0.04 + (0.12 - ln) / 2 - 0.02, DTOP + 0.05 + dz))
# голова с лицом-экраном на короткой шее
head = bpy.data.objects.new('HeadPivot', None)
COLL.objects.link(head)
head.parent = mower
head.location = (0, -0.2, DTOP)
mk_obj('Neck', bm_cyl(0.035, 0.08, 14), M_rubber, head, (0, 0, 0.04))
hshell = mk_obj('HeadShell', bm_rbox((0.34, 0.13, 0.18), 0.05, 4), M_white, head, (0, 0, 0.14),
                (math.radians(-22), 0, 0))
face = mk_obj('Face', bm_rbox((PW + 0.02, 0.02, PH + 0.02), 0.01, 2), M_face, hshell, (0, -0.058, 0.0))
crack = bmesh.new()
pts = [(-0.13, 0.05), (-0.07, 0.02), (-0.04, 0.035), (0.01, -0.005), (0.045, -0.05)]
for (x1, z1), (x2, z2) in zip(pts, pts[1:]):
    dx, dz = x2 - x1, z2 - z1
    ln = math.hypot(dx, dz)
    b2 = bmesh.new()
    bmesh.ops.create_cube(b2, size=1.0)
    ang = math.atan2(dz, dx)
    for vv in b2.verts:
        x, y, z = vv.co.x * ln, vv.co.y * 0.003, vv.co.z * 0.003
        vv.co = Vector((x * math.cos(ang) - z * math.sin(ang) + (x1 + x2) / 2, y - 0.0115,
                        x * math.sin(ang) + z * math.cos(ang) + (z1 + z2) / 2))
    me_tmp = bpy.data.meshes.new('tmp'); b2.to_mesh(me_tmp); b2.free()
    crack.from_mesh(me_tmp); bpy.data.meshes.remove(me_tmp)
mk_obj('Crack', crack, M_crack, face, smooth=False)
mk_obj('Antenna', bm_cyl(0.008, 0.12, 8), M_rubber, hshell, (0.13, 0.0, 0.14), (0, math.radians(14), 0))
mk_obj('AntTip', bm_ico(0.02, 2), M_rubber, hshell, (0.145, 0.0, 0.2))
# мешок для травы: тёмная ткань, белая рамка, полон скошенной травы
bag = bpy.data.objects.new('Bag', None)
COLL.objects.link(bag)
bag.parent = mower
bag.location = (0, 0.52, 0)
mk_obj('BagTray', bm_rbox((0.48, 0.35, 0.05), 0.02, 3), M_white, bag, (0, 0, 0.08))
mk_obj('BagMesh', bm_rbox((0.46, 0.33, 0.24), 0.045, 3), M_bagfab, bag, (0, 0, 0.215))
mk_obj('BagRim', bm_rrect_prism(0.49, 0.36, 0.05, 0.032), M_white, bag, (0, 0, 0.34), smooth=False)
cb = bm_ico(0.21, 3, squash=0.42)
for vv in cb.verts:
    vv.co.x *= 1.05
    vv.co.y *= 0.72
clip = mk_obj('Clippings', cb, M_clip, bag, (0, 0, 0.355), wnormal=False)
ctex = bpy.data.textures.new('ClipNoise', 'CLOUDS')
ctex.noise_scale = 0.06
md = clip.modifiers.new('D', 'DISPLACE')
md.texture = ctex
md.strength = 0.035
st = bmesh.new()
poly = [(-0.1, 0.0), (0.1, 0.0), (0.09, 0.015), (0.105, 0.03), (0.085, 0.045), (0.095, 0.06), (-0.1, 0.06)]
st.faces.new([st.verts.new((0, y, z)) for y, z in poly])
stk = mk_obj('Sticker', st, M_sticker, bag, (-0.236, 0.0, 0.18), (0, 0, math.pi), smooth=False)
sb = bmesh.new(); bmesh.ops.create_cube(sb, size=1.0)
for vv in sb.verts:
    vv.co = Vector((vv.co.x * 0.001, vv.co.y * 0.16 - 0.015, vv.co.z * 0.008 + 0.03))
mk_obj('StickerStripe', sb, M_stripe, stk, (0.002, 0, 0), smooth=False)
# ручка-рама над мешком, правая труба погнута
for sx, kink in ((-1, 0.0), (1, 1.0)):
    p0 = Vector((sx * 0.27, 0.26, DTOP + 0.01))
    p1 = Vector((sx * 0.24, 0.8, 0.86 - 0.07 * kink))
    pm = p0.lerp(p1, 0.55) + Vector((0.02 * kink * sx, 0, -0.035 * kink))
    tube('HandleA', p0, pm, 0.026, M_graph, mower)
    tube('HandleB', pm, p1, 0.026, M_graph, mower)
    mk_obj('HandleJoint', bm_ico(0.03, 2), M_graph, mower, pm)
tube('Crossbar', (-0.24, 0.8, 0.86), (0.24, 0.8, 0.79), 0.026, M_graph, mower)
tube('Grip', (-0.15, 0.8, 0.848), (0.15, 0.8, 0.803), 0.036, M_tire, mower)
# боковой выброс травы и трава на земле
chute = mk_obj('Chute', bm_rbox((0.17, 0.16, 0.075), 0.025, 3, dome=0.2), M_graph, mower, (0.34, -0.04, 0.13),
                (0, math.radians(-12), math.radians(-18)))
for i in range(16):
    mk_obj('ClipPile', bm_ico(random.uniform(0.018, 0.04), 2, squash=0.3), M_clip, mower,
           (random.uniform(0.46, 0.8), random.uniform(-0.18, 0.14), 0.006), (0, 0, random.uniform(0, 3)), wnormal=False)
for xk in (-0.08, 0.1):
    bt = bmesh.new(); bmesh.ops.create_cube(bt, size=1.0)
    for vv in bt.verts:
        vv.co = Vector((vv.co.x * 0.11, vv.co.y * 0.035, vv.co.z * 0.006))
    mk_obj('BladeTip', bt, M_metal, mower, (xk, -0.37, 0.05), (0, 0, math.radians(25 if xk > 0 else -15)), smooth=False)
# наклейка «Опасно: ножи» — жёлтый треугольник
warn = bpy.data.objects.new('WarnPivot', None)
COLL.objects.link(warn)
warn.parent = chute
warn.location = (0.0, 0.0, 0.039)
warn.rotation_euler = (0, 0, math.radians(90))
mk_obj('WarnFill', tri_bm(0.095, 0.0), M_warn, warn, smooth=False)
bar('WarnGlyph', (0.03, 0.007, 0.002), M_graph, warn, (0, -0.004, 0.002), (0, 0, math.radians(35)))
bar('WarnGlyph', (0.03, 0.007, 0.002), M_graph, warn, (0, -0.004, 0.002), (0, 0, math.radians(-35)))
for i in range(5):
    leaf(mower, (random.uniform(-0.18, -0.08), random.uniform(-0.12, 0.12), DTOP + 0.006), M_leaf_y if i % 2 else M_leaf_g)
for i in range(3):
    leaf(bag, (random.uniform(-0.12, 0.12), random.uniform(-0.06, 0.06), 0.45), M_leaf_y)
mower.scale = (MOWER_SCALE,) * 3

# ---------- земля ----------
def ground_build(nt, g):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    p = tc.outputs['Object']
    xyz = sepxyz(nt, p)
    x, y = xyz[0], xyz[1]
    big = noise(nt, p, 0.16, 1.0)
    mid = noise(nt, p, 0.7, 1.0, (7, 3, 0))
    grass = mixc(nt, maprange(nt, big, 0.4, 0.62, 0.0, 1.0), hx('#8A9A5B'), hx('#9AA864'))
    dry = noise(nt, p, 0.22, 1.0, (11, 5, 0))
    grass = mixc(nt, maprange(nt, dry, 0.58, 0.64, 0.0, 1.0), grass, hx('#BFAE7E'))
    grass = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, mid, 0.55, 0.7, 0.0, 1.0), 0.4), grass, hx('#A9A86E'))
    # скошенный участок полосами — след газонокосилки
    ex = fm(nt, 'DIVIDE', fm(nt, 'ADD', x, 0.9), 2.4)
    ey = fm(nt, 'DIVIDE', fm(nt, 'ADD', y, 1.45), 1.0)
    er = fm(nt, 'ADD', fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', ex, ex), fm(nt, 'MULTIPLY', ey, ey))),
            fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', mid, 0.5), 0.25))
    mown = maprange(nt, er, 0.95, 1.0, 1.0, 0.0)
    ca, sa = math.cos(math.radians(28)), math.sin(math.radians(28))
    sc_ = fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, ca), fm(nt, 'MULTIPLY', y, sa))
    stripes = fm(nt, 'GREATER_THAN', fm(nt, 'SINE', fm(nt, 'MULTIPLY', sc_, 2 * math.pi / 0.62)), 0.0)
    mcol = mixc(nt, stripes, hx('#8FA35A'), hx('#A9B86C'))
    grass = mixc(nt, mown, grass, mcol)
    cy = fm(nt, 'ADD', 0.15, fm(nt, 'MULTIPLY', 0.45, fm(nt, 'SINE', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, 0.33), 0.4))))
    dist = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', y, cy))
    dist = fm(nt, 'ADD', dist, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', mid, 0.5), 0.35))
    path = maprange(nt, dist, 0.36, 0.48, 1.0, 0.0)
    trod = maprange(nt, dist, 0.45, 0.75, 1.0, 0.0)
    grass = mixc(nt, fm(nt, 'MULTIPLY', trod, 0.5), grass, hx('#A39A6C'))
    dirt = mixc(nt, maprange(nt, big, 0.35, 0.65, 0.0, 1.0), hx('#9A8466'), hx('#8B7458'))
    sd = fm(nt, 'SUBTRACT', y, cy)
    r1 = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', sd, 0.17)), 0.0, 0.06, 1.0, 0.0)
    r2 = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'ADD', sd, 0.17)), 0.0, 0.06, 1.0, 0.0)
    dirt = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MAXIMUM', r1, r2), 0.55), dirt, hx('#76624C'))
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 7.0
    put(nt, vor.inputs['Vector'], p)
    peb = fm(nt, 'LESS_THAN', S(vor, 'Distance', True), 0.13)
    dirt = mixc(nt, fm(nt, 'MULTIPLY', peb, 0.45), dirt, hx('#B3A389'))
    return mixc(nt, path, grass, dirt)


M_ground = toon_mat('Ground', build=ground_build, raster=1.0)
gb = bmesh.new()
bmesh.ops.create_grid(gb, x_segments=2, y_segments=2, size=14)
gnd = mk_obj('Ground', gb, M_ground, smooth=False)


def path_y(x):
    return 0.15 + 0.45 * math.sin(0.33 * x + 0.4)


# трава кустиками: гуще у дерева, ящика и краёв, на тропе пусто
M_blade = toon_mat('GrassBlade', build=lambda nt, g: mixc(
    nt, maprange(nt, sepxyz(nt, nt.nodes.new('ShaderNodeTexCoord').outputs['Object'])[2], 0.0, 0.2, 0.0, 1.0),
    hx('#5E7A38'), hx('#B5B86A')), raster=0.0)
TREE = Vector((-2.7, 0.75, 0))
CRATE = Vector((1.75, 1.45, 0))
MOWER = Vector((-0.45, -0.75, 0))
gbm = bmesh.new()
placed = 0
tries = 0
while placed < 260 and tries < 20000:
    tries += 1
    x = random.uniform(-5.0, 5.0)
    y = random.uniform(-3.0, 4.0)
    p = Vector((x, y, 0))
    if abs(y - path_y(x)) < 0.62:
        continue
    if (p - MOWER).length < 1.3 or (p - CRATE).length < 0.62:
        continue
    er_ = math.hypot((x + 0.9) / 2.4, (y + 1.45) / 1.0)
    if er_ < 1.04:
        continue
    near_mown = er_ < 1.35
    near_tree = 0.3 < (p - TREE).length < 1.3
    near_crate = (p - CRATE).length < 1.1
    edge = abs(x) > 3.4 or y > 2.9 or y < -2.2
    w = 0.9 if (near_tree or near_crate) else (0.55 if (edge or near_mown) else 0.06)
    if random.random() > w:
        continue
    placed += 1
    for b in range(random.randint(5, 9)):
        a = random.uniform(0, 2 * math.pi)
        r0 = random.uniform(0, 0.07)
        bx, by = x + r0 * math.cos(a), y + r0 * math.sin(a)
        h = random.uniform(0.12, 0.24)
        lean = random.uniform(0.02, 0.08)
        la = random.uniform(0, 2 * math.pi)
        wdt = 0.022
        px_, py_ = -math.sin(la), math.cos(la)
        dx_, dy_ = math.cos(la), math.sin(la)
        v1 = gbm.verts.new((bx - wdt * px_, by - wdt * py_, 0))
        v2 = gbm.verts.new((bx + wdt * px_, by + wdt * py_, 0))
        mx, my = bx + lean * 0.35 * dx_, by + lean * 0.35 * dy_
        v3 = gbm.verts.new((mx + wdt * 0.6 * px_, my + wdt * 0.6 * py_, h * 0.55))
        v4 = gbm.verts.new((mx - wdt * 0.6 * px_, my - wdt * 0.6 * py_, h * 0.55))
        v5 = gbm.verts.new((bx + lean * dx_, by + lean * dy_, h))
        gbm.faces.new((v1, v2, v3, v4))
        gbm.faces.new((v4, v3, v5))
mk_obj('GrassClumps', gbm, M_blade, smooth=False)

# камни у края тропы — две маленькие кучки
M_stone = toon_mat('Stone', build=worn(hx('#9C9890'), hx('#B4B0A8'), hx('#ABA79E'), hx('#6E7A5E'),
                                       -0.05, 0.0, nscale=6.0), raster=0.0)
for cx, cy, n in ((0.6, path_y(0.6) - 0.62, 3), (-3.0, path_y(-3.0) + 0.6, 2)):
    for i in range(n):
        sb_ = bm_ico(random.uniform(0.05, 0.09), 2, squash=0.55)
        for vv in sb_.verts:
            vv.co *= random.uniform(0.9, 1.08)
        st = mk_obj('Stone', sb_, M_stone, None,
                    (cx + random.uniform(-0.15, 0.15), cy + random.uniform(-0.1, 0.1), 0.02),
                    (0, 0, random.uniform(0, 3)), wnormal=False)

# ---------- берёза ----------
def bark_build(nt, g):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    p = tc.outputs['Object']
    z = sepxyz(nt, p)[2]
    marks = noise(nt, p, 4.0, 2.0, stretch=(3.0, 3.0, 0.5))
    c = mixc(nt, fm(nt, 'GREATER_THAN', marks, 0.6), hx('#E4E0D2'), hx('#2E2C2A'))
    c = mixc(nt, maprange(nt, fm(nt, 'ADD', z, fm(nt, 'MULTIPLY', marks, 0.3)), 0.2, 0.6, 1.0, 0.0), c, hx('#4A4238'))
    return c


M_bark = toon_mat('Bark', build=bark_build, raster=0.0)
tree = bpy.data.objects.new('Birch', None)
COLL.objects.link(tree)
tree.location = TREE
tree.scale = (0.88, 0.88, 0.88)
tb = bmesh.new()
rings = []
for i in range(9):
    t = i / 8
    z = t * 2.9
    r = 0.13 * (1 - t) + 0.045 * t
    off = Vector((0.12 * math.sin(t * 2.2), 0.06 * math.sin(t * 3.1), 0))
    ring = []
    for j in range(10):
        a = 2 * math.pi * j / 10
        ring.append(tb.verts.new((off.x + r * math.cos(a), off.y + r * math.sin(a), z)))
    rings.append(ring)
for a_, b_ in zip(rings, rings[1:]):
    for j in range(10):
        k = (j + 1) % 10
        tb.faces.new((a_[j], a_[k], b_[k], b_[j]))
tb.faces.new(list(reversed(rings[0])))
trunk = mk_obj('Trunk', tb, M_bark, tree)
for (rx, ry, ln, z0) in ((-50, 20, 0.8, 1.7), (45, -30, 0.7, 2.1), (-30, 160, 0.6, 2.4)):
    br = mk_obj('Branch', bm_cyl(0.025, ln, 8), M_bark, tree,
                (0.1 + 0.25 * math.sin(math.radians(ry)), 0.25 * math.cos(math.radians(ry)), z0 + 0.25),
                (math.radians(rx), 0, math.radians(ry)))
M_leaves = []
for i, c in enumerate(('#7E9E4E', '#8FAA56', '#6F8E47')):
    M_leaves.append(toon_mat('Leaves%d' % i, color=hx(c), raster=1.0))
tex = bpy.data.textures.new('LeafClumps', 'CLOUDS')
tex.noise_scale = 0.55
for i, (x, y, z, r) in enumerate(((0.2, 0.0, 2.95, 0.75), (-0.35, 0.25, 2.55, 0.6), (0.55, -0.25, 2.45, 0.55),
                                   (0.15, 0.45, 3.25, 0.5), (-0.1, -0.4, 3.0, 0.55), (0.6, 0.35, 2.85, 0.45),
                                   (-0.5, -0.15, 3.05, 0.42))):
    lf = mk_obj('Leaves', bm_ico(r, 4, squash=0.8), M_leaves[i % 3], tree, (x, y, z), wnormal=False)
    md = lf.modifiers.new('D', 'DISPLACE')
    md.texture = tex
    md.strength = 0.2
    md.mid_level = 0.5

old_tire = mk_obj('OldTire', bm_torus(0.27, 0.095, 32, 10, flat=0.75), M_rubber, None, (-3.35, 1.35, 0.05),
                  (math.radians(6), math.radians(-4), 0))

# ---------- ящик из досок разного происхождения ----------
WOODS = ['#A27B55', '#8C6A4A', '#9C8A70', '#B08A5E']


def wood_build(tone, painted=False, seed=0.0):
    def extra(nt, p, n, c):
        grain = noise(nt, p, 3.0, 2.0, (seed, 0, 0), stretch=(0.25, 4.0, 4.0))
        c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'GREATER_THAN', grain, 0.6), 0.25), c, hx('#5A4330'))
        if painted:
            c = mixc(nt, fm(nt, 'LESS_THAN', noise(nt, p, 5.0, 2.0, (seed, 2, 0)), 0.6), c, hx('#6E8A78'))
        return c
    return worn(hx(tone), hx('#C9A87E'), hx('#B7A893'), hx('#5C5040'), -0.3, -0.18,
                edge_thr=0.45, nscale=4.0, seed=seed, fade_amt=0.5, extra=extra)


crate = bpy.data.objects.new('Crate', None)
COLL.objects.link(crate)
crate.location = CRATE
crate.rotation_euler = (0, 0, math.radians(-14))
CW, CD, CH = 0.86, 0.6, 0.52
plank_h = (CH - 0.02) / 3
M_planks = [toon_mat('Plank%d' % i, build=wood_build(WOODS[i % 4], painted=(i == 2), seed=i * 1.9), rim=1.0)
            for i in range(6)]
M_iron = toon_mat('CrateIron', build=worn(hx('#4B4F54'), hx('#7A7E80'), hx('#555A5E'), hx('#7A4A2E'),
                                          -0.3, -0.2, edge_thr=0.4, nscale=6.0, extra=rust_extra), raster=0.0, gloss=0.5)
pi = 0
for side in range(4):
    for row in range(3):
        z = 0.01 + plank_h * (row + 0.5)
        long_side = side in (0, 2)
        ln = CW if long_side else CD - 0.05
        size = (ln, 0.028, plank_h - 0.012) if long_side else (0.028, ln, plank_h - 0.012)
        if side == 0:
            loc = (0, -CD / 2, z)
        elif side == 2:
            loc = (0, CD / 2, z)
        elif side == 1:
            loc = (CW / 2 - 0.014, 0, z)
        else:
            loc = (-CW / 2 + 0.014, 0, z)
        pl = mk_obj('Plank', bm_rbox(size, 0.006, 2), M_planks[pi % 6], crate,
                    loc, (0, random.uniform(-0.02, 0.02), random.uniform(-0.01, 0.01)))
        outline(pl, 0.007)
        pi += 1
lid = bpy.data.objects.new('Lid', None)
COLL.objects.link(lid)
lid.parent = crate
lid.location = (0, CD / 2, CH)
lid.rotation_euler = (math.radians(9), 0, math.radians(2))
for k in range(3):
    pl = mk_obj('LidPlank', bm_rbox((CW + 0.02, CD / 3 - 0.012, 0.028), 0.006, 2), M_planks[(k + 3) % 6], lid,
                (0, -CD / 6 - k * CD / 3, 0.014))
    outline(pl, 0.007)
for sx in (-1, 1):
    mk_obj('Cleat', bm_rbox((0.06, CD - 0.04, 0.025), 0.005, 2), M_planks[4], lid, (sx * (CW / 2 - 0.08), -CD / 2, 0.04))
for sx in (-1, 1):
    for sy in (-1, 1):
        for ax in (0, 1):
            size = (0.09, 0.006, CH * 0.92) if ax == 0 else (0.006, 0.09, CH * 0.92)
            loc = (sx * (CW / 2 - 0.045), sy * (CD / 2 + 0.004), CH / 2) if ax == 0 else \
                  (sx * (CW / 2 + 0.004), sy * (CD / 2 - 0.045), CH / 2)
            mk_obj('Bracket', bm_rbox(size, 0.002, 1), M_iron, crate, loc)
M_rope = toon_mat('Rope', color=hx('#B59B6A'), raster=0.0)
for sx in (-1, 1):
    mk_obj('Rope', bm_torus(0.07, 0.012, 14, 6, arc=180), M_rope, crate,
           (sx * (CW / 2 + 0.035), 0, CH * 0.62), (math.radians(180), math.radians(90), 0))

# ---------- мусор кучкой у ящика ----------
M_brick = toon_mat('Brick', build=worn(hx('#B8683F'), hx('#D08A62'), hx('#C27A52'), hx('#5C5040'),
                                       -0.04, 0.0, edge_thr=0.4, nscale=6.0), raster=0.0)
mk_obj('Brick', bm_rbox((0.24, 0.11, 0.07), 0.01, 2), M_brick, None, (2.42, 1.0, 0.035), (0, 0, math.radians(25)))
mk_obj('Brick', bm_rbox((0.24, 0.11, 0.07), 0.01, 2), M_brick, None, (2.48, 1.12, 0.1), (0, 0.06, math.radians(-10)))
mk_obj('Can', bm_cyl(0.035, 0.11, 14), M_iron, None, (2.25, 0.86, 0.035), (math.radians(90), 0, math.radians(60)))
mk_obj('PlasticShard', bm_rbox((0.2, 0.14, 0.03), 0.02, 2, dome=0.3), M_shard, None, (2.62, 0.82, 0.03),
       (math.radians(12), math.radians(-8), math.radians(40)))

# ---------- болванка героя с фонарём (для масштаба и ночи) ----------
M_dummy = toon_mat('HeroDummy', color=hx('#8D9196'), raster=0.0, rim=1.0)
HERO = Vector((1.15, 0.3, 0))
hero = bpy.data.objects.new('HeroDummy', None)
COLL.objects.link(hero)
hero.location = HERO
hdir = (Vector((-0.45, -0.75, 0)) - HERO).normalized()
hero.rotation_euler = (0, 0, math.atan2(hdir.x, -hdir.y))
hb = mk_obj('HeroBody', bm_rbox((0.36, 0.24, 1.0), 0.1, 4), M_dummy, hero, (0, 0, 0.62))
outline(hb, 0.01)
hh = mk_obj('HeroHead', bm_ico(0.12, 3), M_dummy, hero, (0, 0, 1.26), wnormal=False)
outline(hh, 0.008)
mk_obj('HeroPack', bm_rbox((0.28, 0.15, 0.34), 0.05, 3), M_dummy, hero, (0, 0.17, 0.78))
lamp_d = bpy.data.lights.new('Lantern', 'SPOT')
lamp_d.spot_size = math.radians(62)
lamp_d.spot_blend = 0.45
lamp_d.color = (1.0, 0.7, 0.4)
lamp_d.energy = 0.0
lamp_d.use_shadow = True
lamp = bpy.data.objects.new('Lantern', lamp_d)
COLL.objects.link(lamp)
lp = HERO + Vector((0, 0, 1.15)) + hdir * 0.2
lamp.location = lp
lamp.rotation_euler = ((HERO + hdir * 4.0) - lp).to_track_quat('-Z', 'Y').to_euler()
aura_d = bpy.data.lights.new('Aura', 'POINT')
aura_d.color = (1.0, 0.75, 0.48)
aura_d.energy = 0.0
aura_d.use_shadow = False
aura = bpy.data.objects.new('Aura', aura_d)
COLL.objects.link(aura)
aura.location = HERO + Vector((0, 0, 1.3))
glow_d = bpy.data.lights.new('FaceGlow', 'POINT')
glow_d.color = (1.0, 0.12, 0.22)
glow_d.energy = 0.0
glow_d.use_shadow = False
glow_d.shadow_soft_size = 0.05
glow = bpy.data.objects.new('FaceGlow', glow_d)
COLL.objects.link(glow)
glow.parent = hshell
glow.location = (0, -0.16, -0.02)

# ---------- свет и камера ----------
sun_d = bpy.data.lights.new('Sun', 'SUN')
sun_d.energy = 2.85
sun_d.angle = math.radians(1.2)
sun_d.use_shadow = True
sun = bpy.data.objects.new('Sun', sun_d)
COLL.objects.link(sun)
d = Vector((0.55, 0.38, -0.75)).normalized()
sun.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

world = bpy.data.worlds.new('World')
sc.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bg = world.node_tree.nodes.get('Background') or world.node_tree.nodes.new('ShaderNodeBackground')
bg.inputs['Color'].default_value = hx('#9DB6CF')
bg.inputs['Strength'].default_value = 0.55
wout = [n for n in world.node_tree.nodes if n.type == 'OUTPUT_WORLD']
if not wout:
    wout = [world.node_tree.nodes.new('ShaderNodeOutputWorld')]
world.node_tree.links.new(bg.outputs[0], wout[0].inputs['Surface'])

cam_d = bpy.data.cameras.new('Cam')
FOV = math.radians(25)
cam_d.sensor_width = 36
cam_d.lens = 18 / math.tan(FOV / 2)
cam_d.clip_end = 500
cam = bpy.data.objects.new('Cam', cam_d)
COLL.objects.link(cam)
sc.camera = cam


def frame(width, target=None):
    target = target or Vector((0.0, 0.4, 0.0))
    dist = width / (2 * math.tan(FOV / 2))
    pitch = math.radians(55)
    cam.location = target + Vector((0, -dist * math.cos(pitch), dist * math.sin(pitch)))
    cam.rotation_euler = (math.radians(90 - 55), 0, 0)


# ---------- композитинг: свечение светодиодов ----------
try:
    ct = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
    sc.compositing_node_group = ct
    ct.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ct.nodes.new('CompositorNodeRLayers')
    gl = ct.nodes.new('CompositorNodeGlare')
    for v in ('Bloom', 'BLOOM'):
        try:
            gl.inputs['Type'].default_value = v
            break
        except Exception:
            pass
    S(gl, 'Highlights Threshold').default_value = 1.0
    S(gl, 'Strength').default_value = 0.7
    try:
        S(gl, 'Size').default_value = 0.5
    except Exception:
        pass
    go = ct.nodes.new('NodeGroupOutput')
    ct.links.new(rl.outputs['Image'], gl.inputs['Image'])
    ct.links.new(gl.outputs[0], go.inputs[0])
except Exception as e:
    print('COMPOSITOR SKIPPED', e)


# ---------- контур: единая система ----------
# Внешний контур всей вещи — 3 px по маске группы; внутренние линии на стыках крупных деталей — 1.4 px (Freestyle);
# мелкие детали и окружение без линий. Толщина в пикселях экрана, не зависит от расстояния.
def descendants(o):
    for c in o.children:
        yield c
        yield from descendants(c)


bpy.context.view_layer.update()
OUTL = bpy.data.collections.new('Outlined')
sc.collection.children.link(OUTL)
SKIP = ('DryLeaf', 'Crack', 'Sticker', 'ClipPile', 'Logo', 'Label', 'Warn', 'BladeTip', 'KnobGrip', 'Bolt',
        'AntTip', 'Clippings', 'Cap', 'Vent', 'Rope', 'Bracket', 'Antenna')
for root, idx in ((mower, 1), (crate, 2), (hero, 3)):
    for o in descendants(root):
        if o.type != 'MESH':
            continue
        o.pass_index = 0 if o.name.startswith('ClipPile') else idx
        if not o.name.startswith(SKIP):
            OUTL.objects.link(o)
try:
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    VL.use_freestyle = True
    fs = VL.freestyle_settings
    fs.crease_angle = math.radians(128)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('Inner')
    ls.select_by_visibility = True
    ls.visibility = 'VISIBLE'
    ls.select_by_edge_types = True
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_contour = True
    ls.select_external_contour = False
    ls.select_by_collection = True
    ls.collection = OUTL
    ls.linestyle.color = (0.10, 0.085, 0.075)
    ls.linestyle.thickness = 1.4
    print('FREESTYLE ON')
except Exception as e:
    print('FREESTYLE FAILED', e)


def add_outer_outline(ct, src, go):
    rl = [n for n in ct.nodes if n.bl_idname == 'CompositorNodeRLayers'][0]
    print('RL OUTPUTS', [o.name for o in rl.outputs])
    total = None
    for i in (1, 2, 3):
        out = rl.outputs.get('m%d' % i)
        if out is None:
            raise RuntimeError('no AOV output m%d' % i)
        dil = ct.nodes.new('CompositorNodeDilateErode')
        dil.inputs['Size'].default_value = 3
        ct.links.new(out, dil.inputs['Mask'])
        ring = ct.nodes.new('ShaderNodeMath')
        ring.operation = 'SUBTRACT'
        ring.use_clamp = True
        ct.links.new(dil.outputs[0], ring.inputs[0])
        ct.links.new(out, ring.inputs[1])
        if total is None:
            total = ring.outputs[0]
        else:
            mx = ct.nodes.new('ShaderNodeMath')
            mx.operation = 'MAXIMUM'
            ct.links.new(total, mx.inputs[0])
            ct.links.new(ring.outputs[0], mx.inputs[1])
            total = mx.outputs[0]
    mix = ct.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    ct.links.new(total, mix.inputs[0])
    ct.links.new(src, S(mix, 'A_Color'))
    S(mix, 'B_Color').default_value = (0.07, 0.06, 0.05, 1)
    ct.links.new(S(mix, 'Result_Color', True), go.inputs[0])


try:
    ct = sc.compositing_node_group
    go = [n for n in ct.nodes if n.bl_idname == 'NodeGroupOutput'][0]
    gl = [n for n in ct.nodes if n.bl_idname == 'CompositorNodeGlare'][0]
    add_outer_outline(ct, gl.outputs[0], go)
    print('OUTER OUTLINE ON')
except Exception as e:
    print('OUTER OUTLINE FAILED', e)


# ---------- режимы ----------
DAY = dict(P_lscale=1.0, P_s0=0.55, P_s1=0.78, P_s2=1.0, P_t1=0.35, P_t2=0.62, P_w=0.03, P_w2=0.03, P_hue=0.0,
           P_desat=0.0, P_vig=0.0, P_ao=0.5, P_litgrade=0.0, P_raster=0.0)
NIGHT = dict(P_lscale=0.3, P_s0=0.30, P_s1=0.55, P_s2=0.88, P_t1=0.35, P_t2=1.25, P_w=0.05, P_w2=0.45, P_hue=0.9,
             P_desat=0.45, P_vig=0.6, P_ao=0.6, P_litgrade=0.8, P_raster=0.0)


def set_mode(night):
    P = TOON.nodes
    for k, v in (NIGHT if night else DAY).items():
        P[k].outputs[0].default_value = v
    if night:
        P['P_grade'].outputs[0].default_value = (0.42, 0.52, 0.86, 1)
        P['P_stint'].outputs[0].default_value = (0.70, 0.78, 1.0, 1)
        sun_d.energy = 0.6
        sun_d.color = (0.85, 0.9, 1.0)
        bg.inputs['Strength'].default_value = 0.09
        lamp_d.energy, aura_d.energy, glow_d.energy = 450.0, 55.0, 8.0
        led, img, s_face, s_strip = (1.0, 0.10, 0.22, 1), IMG_NIGHT, 4.0, 3.0
    else:
        P['P_grade'].outputs[0].default_value = (1.0, 0.98, 0.94, 1)
        P['P_stint'].outputs[0].default_value = (0.74, 0.80, 1.0, 1)
        sun_d.energy = 2.85
        sun_d.color = (1, 1, 1)
        bg.inputs['Strength'].default_value = 0.55
        lamp_d.energy, aura_d.energy, glow_d.energy = 0.0, 0.0, 0.0
        led, img, s_face, s_strip = (0.55, 0.95, 1.0, 1), IMG_DAY, 3.0, 2.2
    bg.inputs['Color'].default_value = hx('#9DB6CF')
    for m, s_ in ((M_face, s_face), (M_strip, s_strip)):
        m.node_tree.nodes['LEDCOL'].outputs[0].default_value = led
        m.node_tree.nodes['LEDSTR'].outputs[0].default_value = s_
    M_face.node_tree.nodes['FACEIMG'].image = img


def render(name):
    sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED', name)


def descendants(o):
    for c in o.children:
        yield c
        yield from descendants(c)


BLACK = bpy.data.materials.new('SilhouetteBlack')
BLACK.use_nodes = True
BLACK.node_tree.nodes.clear()
_e = BLACK.node_tree.nodes.new('ShaderNodeEmission')
_e.inputs['Color'].default_value = (0, 0, 0, 1)
_o = BLACK.node_tree.nodes.new('ShaderNodeOutputMaterial')
BLACK.node_tree.links.new(_e.outputs[0], _o.inputs['Surface'])


def silhouette(name, target):
    keep = set(descendants(mower))
    hidden = [o for o in bpy.data.objects if o.type == 'MESH' and o not in keep and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    vl = bpy.context.view_layer
    vl.material_override = BLACK
    bg.inputs['Color'].default_value = (1, 1, 1, 1)
    bg.inputs['Strength'].default_value = 0.9
    frame(3.8, target)
    render(name)
    vl.material_override = None
    for o in hidden:
        o.hide_render = False


bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'style-test.blend'))

import sys
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
CLOSE = Vector((-0.2, -0.3, 0.5))
SHOTS = [
    ('00-closeup-day', 3.8, False),
    ('01-day', 8.0, False),
    ('02-night', 8.0, True),
    ('03-game-scale-day', 20.0, False),
    ('04-game-scale-night', 20.0, True),
    ('05-closeup-night', 3.8, True),
]
for name, width, night in SHOTS:
    if only and name not in only:
        continue
    frame(width, CLOSE if 'closeup' in name else None)
    set_mode(night)
    render(name)
if not only or '06-silhouette' in only:
    set_mode(False)
    silhouette('06-silhouette', CLOSE)

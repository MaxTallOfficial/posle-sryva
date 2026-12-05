# Тун-шейдер «Пластик и свет» и материалы с износом.
# Шейдер «Toon» перенесён из теста стиля (art/source/style-test/build_style_test.py) без изменений:
# мягкие ступени света, цветные тени, контактное затенение, блик, контровой свет, ночь.
# Числа DAY/NIGHT совпадают с game/src/look.ts — меняешь здесь, меняй и там.
import bpy
from .nodes import (hx, S, put, fm, mixc, vm, maprange, noise, sepxyz, texco, world_normal)

SPACE = None  # объект, в координатах которого материалы считают узоры (корень модели); см. set_space()


def set_space(obj):
    global SPACE
    SPACE = obj


def _space(space):
    return SPACE if space == 'default' else space


# ---------- тун-шейдер ----------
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
    band_ = fm(ng, 'ADD', s0, fm(ng, 'ADD', fm(ng, 'MULTIPLY', fm(ng, 'SUBTRACT', s1, s0), b1),
                                 fm(ng, 'MULTIPLY', fm(ng, 'SUBTRACT', s2, s1), b2)))
    base = gi.outputs['Color']
    shaded = mixc(ng, 1.0, base, band_, 'MULTIPLY')
    smask = fm(ng, 'SUBTRACT', 1.0, b1)
    col = mixc(ng, smask, shaded, mixc(ng, 1.0, shaded, stint, 'MULTIPLY'))
    hue = mixc(ng, 1.0, Lc, fm(ng, 'ADD', L, 0.002), 'DIVIDE')
    col = mixc(ng, huek, col, mixc(ng, 1.0, col, hue, 'MULTIPLY'))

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

    ao = ng.nodes.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = 0.3
    ng.links.new(NRM, ao.inputs['Normal'])
    aom = fm(ng, 'ADD', fm(ng, 'MULTIPLY', fm(ng, 'SUBTRACT', ao.outputs['AO'], 1.0), aok), 1.0)
    col = mixc(ng, 1.0, col, aom, 'MULTIPLY')

    gl = ng.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.22
    ng.links.new(NRM, gl.inputs['Normal'])
    s2r2 = ng.nodes.new('ShaderNodeShaderToRGB')
    ng.links.new(gl.outputs[0], s2r2.inputs[0])
    bw2 = ng.nodes.new('ShaderNodeRGBToBW')
    ng.links.new(s2r2.outputs['Color'], bw2.inputs[0])
    hi = fm(ng, 'GREATER_THAN', fm(ng, 'DIVIDE', bw2.outputs[0], lscale), 0.85)
    col = mixc(ng, fm(ng, 'MULTIPLY', fm(ng, 'MULTIPLY', hi, gi.outputs['Gloss']), 0.35), col, (1, 1, 1, 1), 'ADD')

    lw = ng.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    rim = fm(ng, 'GREATER_THAN', S(lw, 'Facing', True), 0.74)
    rim = fm(ng, 'MULTIPLY', rim, b1)
    rim = fm(ng, 'MULTIPLY', fm(ng, 'MULTIPLY', rim, gi.outputs['Rim']), 0.16)
    col = mixc(ng, rim, col, (1.0, 0.78, 0.5, 1), 'ADD')

    gcol = ng.nodes.new('ShaderNodeRGBToBW')
    ng.links.new(col, gcol.inputs[0])
    nolit = fm(ng, 'SUBTRACT', 1.0, b2)
    col = mixc(ng, fm(ng, 'MULTIPLY', desat, nolit), col, gcol.outputs[0])
    geff = mixc(ng, fm(ng, 'MULTIPLY', b2, litg), grade, (1, 1, 1, 1))
    col = mixc(ng, 1.0, col, geff, 'MULTIPLY')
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


def get_toon():
    return bpy.data.node_groups.get('Toon') or make_toon()


def toon_mat(name, color=None, build=None, raster=0.0, gloss=0.0, rim=0.0, bump=None, bump_strength=0.6,
             bump_distance=0.004):
    """Материал на тун-шейдере. build(nt, g) → сокет цвета (процедурный износ), bump(nt) → высота для рельефа.
    Внутри — маски групп контура m1..m3 по pass_index объекта (AOV)."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    g = nt.nodes.new('ShaderNodeGroup')
    g.node_tree = get_toon()
    g.name = 'TOON'
    nt.links.new(g.outputs['Shader'], out.inputs['Surface'])
    from . import look
    if build:
        col = build(nt, g)
        if look.active(name):
            col = look.post(nt, col, name)
        put(nt, g.inputs['Color'], col)
    else:
        g.inputs['Color'].default_value = color
    g.inputs['Raster'].default_value = raster
    g.inputs['Gloss'].default_value = gloss
    g.inputs['Rim'].default_value = rim
    if not g.inputs['Emit'].is_linked:
        g.inputs['Emit'].default_value = (0, 0, 0, 1)
    if not g.inputs['EmitStrength'].is_linked:
        g.inputs['EmitStrength'].default_value = 0.0
    lb = look.bump(nt, name) if look.active(name) else None
    if lb is not None:
        # стиль «фактуры»: рельеф из фактуры вместо нашего (наш — крупные полосы коры — остаётся слабее)
        h, bump_strength, bump_distance = lb
        if bump:
            h = fm(nt, 'ADD', h, fm(nt, 'MULTIPLY', bump(nt), 0.4))
        bn = nt.nodes.new('ShaderNodeBump')
        bn.inputs['Strength'].default_value = bump_strength
        bn.inputs['Distance'].default_value = bump_distance
        nt.links.new(h, bn.inputs['Height'])
        nt.links.new(bn.outputs['Normal'], g.inputs['Normal'])
    elif bump:
        bn = nt.nodes.new('ShaderNodeBump')
        bn.inputs['Strength'].default_value = bump_strength
        bn.inputs['Distance'].default_value = bump_distance
        nt.links.new(bump(nt), bn.inputs['Height'])
        nt.links.new(bn.outputs['Normal'], g.inputs['Normal'])
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    for i in (1, 2, 3):
        cm = nt.nodes.new('ShaderNodeMath')
        cm.operation = 'COMPARE'
        nt.links.new(oi.outputs['Object Index'], cm.inputs[0])
        cm.inputs[1].default_value = i
        cm.inputs[2].default_value = 0.1
        ao_ = nt.nodes.new('ShaderNodeOutputAOV')
        ao_.aov_name = 'm%d' % i
        nt.links.new(cm.outputs[0], ao_.inputs['Value'])
    return m


def light_mat(name, base='#E8ECEF', color=(0.55, 0.95, 1.0, 1), strength=2.5):
    """Светящаяся деталь (полоса, кольцо, решётка): основа — матовый белый рассеиватель, свечение цветом состояния.
    Цвет и силу меняет set_light(); в игре цвет задаёт игра."""
    def build(nt, g):
        c = nt.nodes.new('ShaderNodeRGB'); c.name = 'LEDCOL'
        c.outputs[0].default_value = color
        s = nt.nodes.new('ShaderNodeValue'); s.name = 'LEDSTR'
        s.outputs[0].default_value = strength
        nt.links.new(c.outputs[0], g.inputs['Emit'])
        nt.links.new(s.outputs[0], g.inputs['EmitStrength'])
        return hx(base)
    return toon_mat(name, build=build)


def set_light(mat, color=None, strength=None):
    nt = mat.node_tree
    if color is not None:
        nt.nodes['LEDCOL'].outputs[0].default_value = color
    if strength is not None:
        nt.nodes['LEDSTR'].outputs[0].default_value = strength


# ---------- износ ----------
def worn(base, under, fade, dirt, zlow, zhigh, edge_thr=0.56, nscale=2.2, seed=0.0, fade_amt=0.8,
         dirt_amt=0.8, extra=None, space='default', peel=None, cracks=None, moss=None, fine_amt=0.5):
    """Износ крупными пятнами (шкала §2.3).
    base — цвет; under — слой под краской (сколы, облезлое); fade — выгоревший верх; dirt — грязь снизу
    (по высоте z в координатах space от zlow к zhigh);
    peel  = dict(thr, scale, col)       — облезлые пятна краски («Заброшенное»);
            необязательно: soft (ширина края, 0.01), rim (тёмная кайма вокруг пятна, 0.35; 0 — без каймы),
            mask(nt, p) → 0..1 (где пятна бывают: рёбра и углы), seed (сдвиг узора);
    cracks = dict(scale, width, region, col) — трещины пластика в паре мест;
    moss  = dict(dist, col, col2, amt)   — мох и трава в швах (по затенению щелей);
    extra(nt, p, n, c) → c — свои пятна (сок, наклейки, знаки)."""
    def build(nt, g):
        tc = texco(nt, _space(space))
        p = tc.outputs['Object']
        nz = sepxyz(nt, world_normal(nt))[2]
        n = noise(nt, p, nscale, 1.0, (seed, seed * 1.7, 0))
        # выгорело сверху
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, nz, 0.45, 1.0, 0.0, 1.0), fade_amt), base, fade)
        # лёгкая неровность цвета ~5%
        fine = noise(nt, p, 11.0, 2.0, (seed * 3.1, 0.7, 0))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, fine, 0.4, 0.7, 0.0, 1.0), fine_amt), c,
                 mixc(nt, 1.0, c, (0.9, 0.9, 0.88, 1), 'MULTIPLY'))
        # облезлая краска крупными пятнами
        if peel:
            ps = peel.get('seed', 0.0)
            pn = noise(nt, p, peel.get('scale', 3.0), 2.0, (seed + 11.0 + ps, 4.0 + ps * 1.3, 1.0))
            thr = peel.get('thr', 0.62)
            pm = maprange(nt, pn, thr, thr + peel.get('soft', 0.01), 0.0, 1.0)
            pmask = peel['mask'](nt, p) if peel.get('mask') else None
            if pmask is not None:
                pm = fm(nt, 'MULTIPLY', pm, pmask)
            rim = peel.get('rim', 0.35)
            if rim > 0:
                rimm = fm(nt, 'MULTIPLY', maprange(nt, pn, thr - 0.03, thr, 0.0, 1.0), fm(nt, 'SUBTRACT', 1.0, pm))
                if pmask is not None:
                    rimm = fm(nt, 'MULTIPLY', rimm, pmask)
                c = mixc(nt, fm(nt, 'MULTIPLY', rimm, rim), c, mixc(nt, 1.0, c, (0.78, 0.76, 0.72, 1), 'MULTIPLY'))
            c = mixc(nt, pm, c, peel.get('col', under))
        # сколы по рёбрам
        at = nt.nodes.new('ShaderNodeAttribute')
        at.attribute_type = 'GEOMETRY'
        at.attribute_name = 'edge'
        em = fm(nt, 'MULTIPLY', at.outputs['Fac'], fm(nt, 'GREATER_THAN', n, edge_thr))
        c = mixc(nt, em, c, under)
        # трещины
        if cracks:
            vor = nt.nodes.new('ShaderNodeTexVoronoi')
            vor.feature = 'DISTANCE_TO_EDGE'
            vor.inputs['Scale'].default_value = cracks.get('scale', 5.0)
            put(nt, vor.inputs['Vector'], p)
            line = fm(nt, 'LESS_THAN', S(vor, 'Distance', True), cracks.get('width', 0.012))
            reg = fm(nt, 'GREATER_THAN', noise(nt, p, 1.6, 1.0, (seed + 5.0, 2.0, 7.0)), cracks.get('region', 0.6))
            c = mixc(nt, fm(nt, 'MULTIPLY', line, reg), c, cracks.get('col', hx('#5E5F58')))
        # грязь снизу
        z = sepxyz(nt, p)[2]
        zz = fm(nt, 'ADD', z, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', n, 0.5), (zhigh - zlow) * 0.9))
        c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, zz, zlow, zhigh, 1.0, 0.0), dirt_amt), c, dirt)
        # мох и трава в швах: где щель (затенение на малом радиусе), пятнами
        if moss:
            aon = nt.nodes.new('ShaderNodeAmbientOcclusion')
            aon.samples = 8
            aon.only_local = False
            aon.inputs['Distance'].default_value = moss.get('dist', 0.025)
            crev = maprange(nt, aon.outputs['AO'], moss.get('hi', 0.8), moss.get('lo', 0.5), 0.0, 1.0)
            if 'zmin' in moss:   # не ниже zmin (у земли — грязь, а не мох)
                zm = moss['zmin']
                crev = fm(nt, 'MULTIPLY', crev, maprange(nt, sepxyz(nt, p)[2], zm, zm + 0.02, 0.0, 1.0))
            mn = noise(nt, p, 7.0, 2.0, (seed + 2.0, 9.0, 3.0))
            brk = maprange(nt, mn, moss.get('brk', 0.46), moss.get('brk', 0.46) + 0.08, 0.0, 1.0)
            mcol = mixc(nt, maprange(nt, noise(nt, p, 16.0, 1.0, (1.0, seed, 0)), 0.4, 0.6, 0.0, 1.0),
                        moss.get('col', hx('#66733A')), moss.get('col2', hx('#8A9448')))
            c = mixc(nt, fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', crev, brk), moss.get('amt', 1.0), clamp=True), c, mcol)
        if extra:
            c = extra(nt, p, n, c)
        return c
    return build


# ---------- режимы день / ночь (числа из теста стиля и game/src/look.ts) ----------
DAY = dict(P_lscale=1.0, P_s0=0.55, P_s1=0.78, P_s2=1.0, P_t1=0.35, P_t2=0.62, P_w=0.03, P_w2=0.03, P_hue=0.0,
           P_desat=0.0, P_vig=0.0, P_ao=0.5, P_litgrade=0.0, P_raster=0.0)
NIGHT = dict(P_lscale=0.3, P_s0=0.30, P_s1=0.55, P_s2=0.88, P_t1=0.35, P_t2=1.25, P_w=0.05, P_w2=0.45, P_hue=0.9,
             P_desat=0.45, P_vig=0.6, P_ao=0.6, P_litgrade=0.8, P_raster=0.0)


def set_toon_mode(night):
    from . import look
    P = get_toon().nodes
    d = dict(NIGHT if night else DAY)
    if not night:
        d.update(look.TOON_DAY.get(look.LOOK, {}))
    for k, v in d.items():
        P[k].outputs[0].default_value = v
    P['P_grade'].outputs[0].default_value = (0.42, 0.52, 0.86, 1) if night else (1.0, 0.98, 0.94, 1)
    P['P_stint'].outputs[0].default_value = (0.70, 0.78, 1.0, 1) if night else \
        look.STINT.get(look.LOOK, (0.74, 0.80, 1.0, 1))

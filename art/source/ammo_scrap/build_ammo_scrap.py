"""Самодельные патроны (ammo_scrap): мятая чеканная жестяная банка, в ней плотно, веером, девять медных
гильз с плечиком и круглоносыми свинцовыми пулями — по картинке art/concept/tripo/ammo_scrap/concept.png.
Строится в Blender без Tripo: игровая сетка ≈ 2000 треугольников, одна карта цвета 1024.
Чеканка, рёбра, залом, налёт, свет и блики металла запекаются в цвет с подробной копии (selected → active, COMBINED).
Наружу и внутрь банки печётся двумя проходами: глубокие рёбра наружной стенки не попадают в лучи внутренней.
art/source/lib/brun.sh art/source/ammo_scrap/build_ammo_scrap.py      → art/concept/tripo/ammo_scrap/ammo_scrap.glb"""
import bpy, bmesh, math, os, random
from mathutils import Matrix, Vector, noise

ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../..')
OUT = f'{ROOT}/art/concept/tripo/ammo_scrap'
TEX = 1024
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- размеры (м) ----------
R, RB, RI, H = 0.0380, 0.0396, 0.0366, 0.086   # стенка, буртики, внутренняя стенка, высота банки
FLOOR = 0.066                                     # дно внутри — над срезом гильз игровой сетки
Z0 = 0.020                                        # донца гильз (подробная копия)
TH0 = math.radians(-60)                           # залом края — спереди


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def can_field(co):
    """Общая деформация банки: мятый силуэт крупными вмятинами и V-залом края."""
    th = math.atan2(co.y, co.x)
    d = (th - TH0 + math.pi) % (2 * math.pi) - math.pi
    dent = max(0.0, 1 - abs(d) / 0.30) ** 1.5 * smooth(0.070, H, co.z)          # V-образный залом
    body = smooth(0.010, 0.020, co.z) * (1 - smooth(0.082, 0.088, co.z))         # буртики остаются круглыми
    blob = noise.noise(Vector((math.cos(th) * 1.6, math.sin(th) * 1.6, co.z * 28)) + Vector((3.1, 0.7, 5.2)))
    dr = -0.0026 * dent - 0.0011 * max(0.0, blob + 0.15) * body
    rr = math.hypot(co.x, co.y)
    if rr > 1e-6: co.x += co.x / rr * dr; co.y += co.y / rr * dr
    co.z -= 0.0045 * dent


def lathe(bm, prof, n, cap_top=None, mat=Matrix(), field=None, rough=0.0, seed=0):
    """Тело вращения по профилю [(r, z)]; cap_top — высота вершины-конуса (float), 'fan' — плоская крышка."""
    rings = []
    for r, z in prof:
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            co = Vector((r * math.cos(a), r * math.sin(a), z))
            if rough: co += Vector((math.cos(a), math.sin(a), 0)) * rough * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, z * 300 + seed)))
            co = mat @ co
            if field: field(co)
            ring.append(bm.verts.new(co))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_top is not None:
        zc = cap_top if isinstance(cap_top, float) else prof[-1][1]
        c = mat @ Vector((0, 0, zc))
        if field: field(c)
        cv = bm.verts.new(c); ring = rings[-1]
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((ring[i], ring[j], cv))
    return rings


# ---------- профили банки: наружная часть (до верха закатки) и внутренняя (стенка и дно) ----------
def can_outer(hi):
    if not hi:
        return [(RB, 0.0), (RB, 0.0050), (R, 0.0075), (R, H - 0.0050), (RB, H - 0.0020), (RI + 0.0006, H)]
    p = [(RB - 0.0006, 0.0), (RB, 0.0025), (RB - 0.0004, 0.0065), (R, 0.0095)]
    for k in range(121):                   # семь глубоких вдавленных рёбер
        z = 0.010 + (H - 0.0065 - 0.010) * k / 120
        band = smooth(0.017, 0.021, z) * (1 - smooth(0.073, 0.077, z))
        w = 0.5 - 0.5 * math.cos(2 * math.pi * (z - 0.019) / 0.0080)
        p.append((R - 0.0028 * band * w ** 1.4, z))
    return p + [(R, H - 0.0050), (RB, H - 0.0030), (RB - 0.0003, H - 0.0012), (RB - 0.0014, H), (RI + 0.0010, H)]


def can_inner(hi):
    return [(RI + 0.0006, H), (RI, H - 0.002), (RI, FLOOR)] if hi else [(RI + 0.0006, H), (RI, FLOOR)]


# ---------- девять патронов, плотно, чуть веером ----------
random.seed(5)
CART = []
ring = [(0.0230, math.radians(a)) for a in range(0, 360, 60)]
mid = [(0.0100, math.radians(a)) for a in (30, 150, 270)]
for k, (rp, a) in enumerate(ring + mid):
    outer = k < 6
    r = random.choice([0.0072, 0.0075]) if outer else 0.0072
    top = random.uniform(0.128, 0.137) if outer else random.uniform(0.138, 0.143)
    B = random.uniform(2.6, 2.9) * r * 0.80                              # длина пули
    lean = math.radians(random.uniform(4.0, 5.0) if outer else random.uniform(1.0, 2.0))
    ldir = a + random.uniform(-0.25, 0.25)
    tone = random.uniform(-1, 1)
    CART.append(dict(x=rp * math.cos(a), y=rp * math.sin(a), r=r, L=top - Z0 - B * 0.88, B=B, lean=lean, ldir=ldir, tone=tone))


def tilt(ang, d):
    return Matrix.Rotation(ang, 4, Vector((-math.sin(d), math.cos(d), 0)))


def case_profile(c, hi):
    """Бутылочная гильза: корпус, плечико, дульце."""
    r, L = c['r'], c['L']; rn = r * 0.80
    if hi:
        return [(r * 0.97, 0.0), (r, 0.003), (r, L * 0.855), (r * 0.985, L * 0.865), (rn * 1.01, L * 0.895), (rn, L * 0.905),
                (rn, L - 0.0006), (rn * 1.015, L)]
    zc = FLOOR - 0.002 - Z0
    return [(r, zc), (r, L * 0.86), (rn, L * 0.90), (rn, L)]


def bullet_profile(c, hi):
    """Пуля с круглым носом: цилиндр и тупое оживало."""
    rb, B = c['r'] * 0.80 * 0.99, c['B']
    if hi:
        p = [(rb * 0.85, -0.004), (rb, -0.0003), (rb, B * 0.38)]
        for k in range(1, 14):
            t = k / 14; p.append((rb * (1 - t ** 2.2) ** 0.55, B * 0.38 + B * 0.62 * t))
        return p, B
    return [(rb, -0.003), (rb, B * 0.40), (rb * 0.82, B * 0.75), (rb * 0.45, B * 0.94)], B


def build(hi):
    """Объекты частей: банка снаружи, банка внутри, гильзы, пули."""
    parts = {}
    for name in ('can', 'inner', 'case', 'lead'):
        me = bpy.data.meshes.new(f'{name}_{"hi" if hi else "lo"}'); parts[name] = (me, bmesh.new())
    nc = 180 if hi else 64; nr = 48 if hi else 10
    bm = parts['can'][1]
    lathe(bm, can_outer(hi), nc, field=can_field)
    if hi:  # дно снаружи (для теней)
        lathe(bm, [(RB - 0.0006, 0.0)], nc, cap_top='fan')
        # чеканка: вогнутые грани-ячейки, рёбра по их границам; только внутрь
        for v in bm.verts:
            rr = math.hypot(v.co.x, v.co.y)
            if rr > 0.02 and 0.011 < v.co.z < 0.083:
                pos = Vector((math.atan2(v.co.y, v.co.x) * R, v.co.z, 0)) * 75
                dd, _ = noise.voronoi(pos, distance_metric='DISTANCE', exponent=2.5)
                n = -0.0020 * (1 - min(1, (dd[1] - dd[0]) * 1.6)) ** 1.2 * smooth(0.011, 0.017, v.co.z) * (1 - smooth(0.071, 0.077, v.co.z))
                v.co.x += v.co.x / rr * n; v.co.y += v.co.y / rr * n
    bi = parts['inner'][1]
    lathe(bi, can_inner(hi), nc, field=can_field)
    lathe(bi, [(RI - 0.0004, FLOOR)], 64 if hi else 10, cap_top='fan')
    for k, c in enumerate(CART):
        M = Matrix.Translation((c['x'], c['y'], Z0)) @ tilt(c['lean'], c['ldir'])
        lathe(parts['case'][1], case_profile(c, hi), nr, mat=M)
        bp, B = bullet_profile(c, hi)
        Mb = M @ Matrix.Translation((0, 0, c['L']))
        lathe(parts['lead'][1], bp, nr, cap_top=B, mat=Mb, rough=0.00010 if hi else 0.0, seed=k * 7)
    objs = {}
    for name, (me, bm) in parts.items():
        bm.to_mesh(me); bm.free()   # нормали задаёт порядок вершин в lathe
        o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); objs[name] = o
        for p in me.polygons: p.use_smooth = True
    return objs


def lin(h):
    return [((int(h[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)] + [1]


def metal(name, base, alt, scale, metallic, rough, case_tone=False, rust=None):
    """Металл для запекания со светом: цвет с крупными пятнами налёта, блеск по шероховатости."""
    m = bpy.data.materials.new(name); nt = m.node_tree; N, L = nt.nodes, nt.links
    bs = next(nd for nd in N if nd.bl_idname == 'ShaderNodeBsdfPrincipled')
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 4; nz.inputs['Roughness'].default_value = 0.6
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = lin(base); ramp.color_ramp.elements[1].color = lin(alt)
    ramp.color_ramp.elements[0].position = 0.38; ramp.color_ramp.elements[1].position = 0.66
    L.new(nz.outputs['Fac'], ramp.inputs['Fac']); col = ramp.outputs['Color']
    if rust:   # бурый налёт пятнами и у буртиков
        n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 55; n2.inputs['Detail'].default_value = 6
        L.new(tc.outputs['Object'], n2.inputs['Vector'])
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
        lo_ = N.new('ShaderNodeMapRange'); lo_.inputs['From Min'].default_value = 0.012; lo_.inputs['From Max'].default_value = 0.0
        hi_ = N.new('ShaderNodeMapRange'); hi_.inputs['From Min'].default_value = 0.083; hi_.inputs['From Max'].default_value = 0.094
        L.new(sp.outputs['Z'], lo_.inputs['Value']); L.new(sp.outputs['Z'], hi_.inputs['Value'])
        mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(lo_.outputs[0], mx.inputs[0]); L.new(hi_.outputs[0], mx.inputs[1])
        r2 = N.new('ShaderNodeValToRGB'); r2.color_ramp.elements[0].position = 0.60; r2.color_ramp.elements[1].position = 0.70
        L.new(n2.outputs['Fac'], r2.inputs['Fac'])
        ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.use_clamp = True
        L.new(mx.outputs[0], ad.inputs[0]); L.new(r2.outputs['Color'], ad.inputs[1])
        am = N.new('ShaderNodeMath'); am.operation = 'MULTIPLY'; am.inputs[1].default_value = 0.45; L.new(ad.outputs[0], am.inputs[0])
        mr = N.new('ShaderNodeMix'); mr.data_type = 'RGBA'; mr.inputs['B'].default_value = lin(rust)
        L.new(am.outputs[0], mr.inputs['Factor']); L.new(col, mr.inputs['A']); col = mr.outputs['Result']
        rr_ = N.new('ShaderNodeMapRange'); rr_.inputs['To Min'].default_value = rough; rr_.inputs['To Max'].default_value = 0.8
        L.new(am.outputs[0], rr_.inputs['Value']); L.new(rr_.outputs[0], bs.inputs['Roughness'])
        mm = N.new('ShaderNodeMapRange'); mm.inputs['To Min'].default_value = metallic; mm.inputs['To Max'].default_value = 0.1
        L.new(am.outputs[0], mm.inputs['Value']); L.new(mm.outputs[0], bs.inputs['Metallic'])
    else:
        bs.inputs['Metallic'].default_value = metallic; bs.inputs['Roughness'].default_value = rough
    if case_tone:
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tone'
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
        L.new(col, mix.inputs['A']); L.new(at.outputs['Color'], mix.inputs['B']); col = mix.outputs['Result']
    L.new(col, bs.inputs['Base Color'])
    return m


def pano_mat():
    """Стенка банки: цвет с развёртки картинки (can_panorama.py) по углу и высоте; свет уже нарисован на картинке."""
    m = bpy.data.materials.new('tin_pano'); nt = m.node_tree; N, L = nt.nodes, nt.links
    for nd in list(N):
        if nd.bl_idname != 'ShaderNodeOutputMaterial': N.remove(nd)
    out = next(nd for nd in N if nd.bl_idname == 'ShaderNodeOutputMaterial')
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    at = N.new('ShaderNodeMath'); at.operation = 'ARCTAN2'; L.new(sp.outputs['Y'], at.inputs[0]); L.new(sp.outputs['X'], at.inputs[1])
    u = N.new('ShaderNodeMath'); u.operation = 'MULTIPLY_ADD'; u.inputs[1].default_value = 1 / (2 * math.pi); u.inputs[2].default_value = 1.0
    L.new(at.outputs[0], u.inputs[0])
    uf = N.new('ShaderNodeMath'); uf.operation = 'FRACT'; L.new(u.outputs[0], uf.inputs[0])
    v = N.new('ShaderNodeMath'); v.operation = 'DIVIDE'; v.inputs[1].default_value = H; L.new(sp.outputs['Z'], v.inputs[0])
    cb = N.new('ShaderNodeCombineXYZ'); L.new(uf.outputs[0], cb.inputs['X']); L.new(v.outputs[0], cb.inputs['Y'])
    tx = N.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(f'{ROOT}/art/source/ammo_scrap/can_panorama.png'); tx.extension = 'EXTEND'
    L.new(cb.outputs[0], tx.inputs['Vector'])
    em = N.new('ShaderNodeEmission'); L.new(tx.outputs['Color'], em.inputs['Color']); L.new(em.outputs[0], out.inputs['Surface'])
    return m


# ---------- подробная копия с материалами ----------
hi = build(True)
hi['can'].data.materials.append(pano_mat())
hi['inner'].data.materials.append(metal('tin_in', '3e3934', '2e2a26', 14, 0.3, 0.6))
hi['case'].data.materials.append(metal('copper', 'd98552', 'b86a3c', 60, 0.92, 0.30, case_tone=True))
hi['lead'].data.materials.append(metal('lead', '6f6e6c', '5a5958', 90, 0.5, 0.38))
me = hi['case'].data; at = me.color_attributes.new('tone', 'FLOAT_COLOR', 'POINT'); per = len(me.vertices) // len(CART)
for i, v in enumerate(me.vertices):
    t = CART[min(i // per, len(CART) - 1)]['tone']; at.data[i].color = (1 + 0.08 * t, 1 + 0.05 * t, 1 + 0.02 * t, 1)

# ---------- игровая сетка: общая развёртка, потом две части для двух проходов ----------
lo = build(False)
img = bpy.data.images.new('ammo_scrap_color', TEX, TEX); img.colorspace_settings.name = 'sRGB'
mat = bpy.data.materials.new('ammo_scrap'); nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; nt.links.new(it.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.6; bsdf.inputs['Metallic'].default_value = 0.0
nt.nodes.active = it; mat.use_backface_culling = True
for name, o in lo.items():
    o.data.materials.append(mat)
    o.data.attributes.new('part', 'INT', 'FACE').data.foreach_set('value', [{'can': 0, 'inner': 1}.get(name, 2)] * len(o.data.polygons))
bpy.ops.object.select_all(action='DESELECT')
for o in lo.values(): o.select_set(True)
bpy.context.view_layer.objects.active = lo['can']; bpy.ops.object.join(); low = bpy.context.view_layer.objects.active
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004)
bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=0.004)
ebm = bmesh.from_edit_mesh(low.data); lay = ebm.faces.layers.int['part']
for v in ebm.verts: v.select = False
for e in ebm.edges: e.select = False
ebm.select_mode = {'FACE'}
for part in (1, 2):
    for f in ebm.faces: f.select = f[lay] == part
    ebm.select_flush_mode(); bmesh.update_edit_mesh(low.data)
    bpy.ops.mesh.separate(type='SELECTED')
    ebm = bmesh.from_edit_mesh(low.data); lay = ebm.faces.layers.int['part']
bpy.ops.object.mode_set(mode='OBJECT')
lows = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('can_lo')]
byp = {o.data.attributes['part'].data[0].value: o for o in lows}
low_out, low_in, low_ct = byp[0], byp[1], byp[2]
for o in lows:
    for a in ('visible_diffuse', 'visible_glossy', 'visible_shadow', 'visible_transmission', 'visible_volume_scatter'): setattr(o, a, False)

sc.render.engine = 'CYCLES'; sc.cycles.samples = 160; sc.cycles.device = 'CPU'
# свет как на картинке: светлое небо сверху, мягкий тёмный низ, солнце сверху-слева-спереди
wd = bpy.data.worlds.new('w'); sc.world = wd; wn = wd.node_tree; bg = next(n for n in wn.nodes if n.bl_idname == 'ShaderNodeBackground')
tcw = wn.nodes.new('ShaderNodeTexCoord'); sz = wn.nodes.new('ShaderNodeSeparateXYZ'); wn.links.new(tcw.outputs['Generated'], sz.inputs[0])
rw = wn.nodes.new('ShaderNodeValToRGB'); wn.links.new(sz.outputs['Z'], rw.inputs['Fac'])
rw.color_ramp.elements[0].position = 0.25; rw.color_ramp.elements[0].color = (0.32, 0.30, 0.28, 1)
rw.color_ramp.elements[1].position = 0.65; rw.color_ramp.elements[1].color = (1.0, 1.0, 1.02, 1)
wn.links.new(rw.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.8; sun.angle = math.radians(10)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(40), 0, math.radians(-35))

b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = 0.0010; b.max_ray_distance = 0.0080; b.margin = 3
b.use_pass_direct = b.use_pass_indirect = True
for k, (target, srcs) in enumerate(((low_out, ('can',)), (low_ct, ('case', 'lead')), (low_in, ('inner', 'case', 'lead')))):
    b.use_clear = k == 0
    b.cage_extrusion, b.max_ray_distance = (0.0030, 0.0110) if k == 0 else (0.0010, 0.0080)   # у банки вмятины подробной копии выходят за усреднённую игровую стенку
    bpy.ops.object.select_all(action='DESELECT')
    for s in srcs: hi[s].select_set(True)
    target.select_set(True); bpy.context.view_layer.objects.active = target
    bpy.ops.object.bake(type='EMIT' if k == 0 else 'COMBINED')
    print('BAKED', target.name)
img.filepath_raw = '/private/tmp/claude-501/s/444159876098/scratchpad/ammo_color.png'; img.file_format = 'PNG'; img.save()

# ---------- сборка и выгрузка ----------
for o in hi.values(): bpy.data.objects.remove(o)
bpy.data.objects.remove(so)
bpy.ops.object.select_all(action='DESELECT')
for o in lows: o.select_set(True)
bpy.context.view_layer.objects.active = low_out; bpy.ops.object.join(); low = low_out; low.name = 'Body'
bm = bmesh.new(); bm.from_mesh(low.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(low.data); bm.free()
low.data.attributes.remove(low.data.attributes['part'])
low.data.polygons.foreach_set('use_smooth', [True] * len(low.data.polygons))
for a in ('visible_diffuse', 'visible_glossy', 'visible_shadow'): setattr(low, a, True)
root = bpy.data.objects.new('ammo_scrap', None); sc.collection.objects.link(root); low.parent = root
low.data.calc_loop_triangles(); print('TRIS', len(low.data.loop_triangles))
bpy.ops.object.select_all(action='DESELECT'); low.select_set(True); root.select_set(True)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/ammo_scrap.glb', export_format='GLB', use_selection=True, export_yup=True,
                          export_materials='EXPORT', export_image_format='AUTO')
print('EXPORTED', f'{OUT}/ammo_scrap.glb')

"""Самодельные патроны (ammo_scrap): жестяная банка, в ней десять разных медных гильз с кривыми свинцовыми пулями.
Строится в Blender без Tripo (просьба пользователя 2026-12-09): игровая сетка ≈ 2000 треугольников, одна карта цвета 1024.
Рёбра банки, вмятины, фаски и затенение запекаются в цвет с подробной копии (selected → active).
art/source/lib/brun.sh art/source/ammo_scrap/build_ammo_scrap.py      → art/concept/tripo/ammo_scrap/ammo_scrap.glb"""
import bpy, bmesh, math, os, random
from mathutils import Matrix, Vector, noise

ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../..')
OUT = f'{ROOT}/art/concept/tripo/ammo_scrap'
TEX = 1024
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- размеры (м), размер записи 0,12 × 0,12 × 0,14 ----------
R, RB, RI, H = 0.0400, 0.0414, 0.0370, 0.090   # RI ниже самого глубокого ребра с вмятиной подробной копии (2,5 мм)      # стенка, нижний буртик и закатка, внутренняя стенка, высота банки
Z0 = 0.018                                          # донца гильз — внутри банки, не видны
TH0 = 0.7                                           # угол вмятины у края


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def can_field(co):
    """Общая для обеих копий деформация банки: волна по краю и вмятина у закатки."""
    th = math.atan2(co.y, co.x); k = smooth(0.05, H, co.z)
    d = (th - TH0 + math.pi) % (2 * math.pi) - math.pi
    dent = math.exp(-(d / 0.45) ** 2)
    dz = -(0.0018 * (0.5 + 0.5 * math.sin(3 * th + 1.0)) + 0.0060 * dent) * k
    dr = -0.0040 * dent * k + 0.0005 * math.sin(5 * th + 2) * k
    rr = math.hypot(co.x, co.y)
    if rr > 1e-6: co.x += co.x / rr * dr; co.y += co.y / rr * dr
    co.z += dz


def lathe(bm, prof, n, cap_top=None, cap_bottom=None, mat=Matrix(), field=None, rough=0.0, seed=0):
    """Тело вращения по профилю [(r, z)]; cap_* — 'fan' (точка в центре на высоте профиля) или None."""
    rings = []
    for r, z in prof:
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            co = Vector((r * math.cos(a), r * math.sin(a), z))
            if rough: co += co.normalized() * 0 + Vector((math.cos(a), math.sin(a), 0)) * rough * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, z * 300 + seed)))
            co = mat @ co
            if field: field(co)
            ring.append(bm.verts.new(co))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    for cap, ring, z, flip in ((cap_bottom, rings[0], prof[0][1], True), (cap_top, rings[-1], prof[-1][1], False)):
        if cap is None: continue
        zc = cap if isinstance(cap, float) else z
        c = mat @ Vector((0, 0, zc))
        if field: field(c)
        cv = bm.verts.new(c)
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((ring[j], ring[i], cv) if flip else (ring[i], ring[j], cv))
    return rings


# ---------- профили банки ----------
def can_profile(hi):
    if hi:
        p = [(RB - 0.0004, 0.0), (RB, 0.0025), (RB - 0.0004, 0.0065), (R, 0.0095)]
        # восемь выдавленных рёбер между 0,018 и 0,078
        for k in range(97):
            z = 0.012 + (0.080 - 0.012) * k / 96
            band = smooth(0.016, 0.022, z) * (1 - smooth(0.074, 0.080, z))
            p.append((R - 0.0018 * band * (0.5 - 0.5 * math.cos(2 * math.pi * (z - 0.018) / 0.0075)), z))
        p += [(R, 0.086), (RB - 0.0002, 0.0885), (RB, 0.0905), (RB - 0.0010, H), (RI + 0.0008, H), (RI, H - 0.002), (RI, 0.040)]
    else:
        p = [(RB, 0.0), (RB, 0.0065), (R, 0.0095), (R, 0.084), (RB, 0.0875), (RI + 0.0006, H), (RI, 0.040)]
    return p


# ---------- десять патронов: место, калибр, длина гильзы, наклон, пуля ----------
random.seed(11)
CART = []
ring = [(0.022, math.radians(a)) for a in (8, 60, 108, 160, 212, 262, 312)]
mid = [(0.0085, math.radians(a)) for a in (30, 150, 270)]
for k, (rp, a) in enumerate(ring + mid):
    outer = k < 7
    r = random.choice([0.0054, 0.0058, 0.0062, 0.0066, 0.0070]) if outer else random.choice([0.0058, 0.0064, 0.0068])
    top = random.uniform(0.116, 0.130) if outer else random.uniform(0.132, 0.140)
    B = random.uniform(2.4, 2.9) * r                                     # длина пули
    lean = math.radians(random.uniform(3, 6) if outer else random.uniform(1, 3))
    ldir = a + random.uniform(-0.4, 0.4)
    bt = math.radians(random.uniform(6, 13)); bdir = random.uniform(0, 2 * math.pi)
    tone = random.uniform(-1, 1)
    CART.append(dict(x=rp * math.cos(a), y=rp * math.sin(a), r=r, L=top - Z0 - B * 0.92, B=B, lean=lean, ldir=ldir, bt=bt, bdir=bdir, tone=tone))


def tilt(ang, d):
    return Matrix.Rotation(ang, 4, Vector((-math.sin(d), math.cos(d), 0)))


def case_profile(c, hi):
    r, L = c['r'], c['L']; rn = r * 0.80
    if hi:
        return [(r * 0.97, 0.0), (r, 0.003), (r, L * 0.84), (r * 0.985, L * 0.86), (r * 0.90, L * 0.88), (rn * 1.01, L * 0.91),
                (rn, L * 0.93), (rn, L - 0.0008), (rn * 1.02, L)]
    zc = H - 0.016 - Z0                       # низ гильзы в игровой сетке — чуть ниже края банки, глубже не видно
    return [(r, zc), (r, L * 0.85), (rn, L * 0.91), (rn, L)]


def bullet_profile(c, hi):
    rb, B = c['r'] * 0.80 * 0.99, c['B']
    if hi:
        p = [(rb * 0.80, -0.004), (rb * 0.97, -0.0005), (rb, B * 0.30)]
        for k in range(1, 12):
            t = k / 12; p.append((rb * math.sqrt(max(0, 1 - t ** 2.2)), B * 0.30 + (B * 0.68) * t))
        return p, B
    return [(rb, -0.003), (rb * 0.95, B * 0.50), (rb * 0.60, B * 0.86)], B


def build(hi):
    """Возвращает объекты частей: банка, гильзы, пули (у подробной копии — по объекту на материал)."""
    parts = {}
    for name in ('can', 'case', 'lead'):
        me = bpy.data.meshes.new(f'{name}_{"hi" if hi else "lo"}'); parts[name] = (me, bmesh.new())
    nc = 160 if hi else 64; nr = 48 if hi else 12; nb = 48 if hi else 10
    bm = parts['can'][1]
    lathe(bm, can_profile(hi), nc, cap_bottom='fan' if hi else None, field=can_field)   # дно снизу не видно
    # дно внутри — диск ниже края, его видно в щелях между гильзами
    disc = [(RI - 0.0015, 0.040)]   # меньше стенки: край не должен выходить сквозь рёбра подробной копии
    lathe(bm, disc, 48 if hi else 12, cap_top='fan')
    if hi:  # молотковые вмятины по стенке — только в подробной копии, уходят в затенение
        for v in bm.verts:
            rr = math.hypot(v.co.x, v.co.y)
            if rr > RI + 0.001 and 0.012 < v.co.z < 0.086:
                n = -abs(noise.noise(v.co * 85) * 0.0005 + noise.noise(v.co * 190) * 0.0002)   # только внутрь: наружу луч запекания начнётся за стенкой
                v.co.x += v.co.x / rr * n; v.co.y += v.co.y / rr * n
    for k, c in enumerate(CART):
        M = Matrix.Translation((c['x'], c['y'], Z0)) @ tilt(c['lean'], c['ldir'])
        lathe(parts['case'][1], case_profile(c, hi), nr, mat=M)
        bp, B = bullet_profile(c, hi)
        Mb = M @ Matrix.Translation((0, 0, c['L'])) @ tilt(c['bt'], c['bdir'])
        if hi:
            lathe(parts['lead'][1], bp, nr, cap_top=B, mat=Mb, rough=0.00035, seed=k * 7)
        else:
            lathe(parts['lead'][1], bp, nb, cap_top=B, mat=Mb)
    objs = {}
    for name, (me, bm) in parts.items():
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); objs[name] = o
        for p in me.polygons: p.use_smooth = True
    return objs


def lin(h):
    return [((int(h[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)] + [1]


def bake_mat(name, base, alt, scale, case_tone=False):
    """Цвет со светом сверху и затенением: эмиссия = база × (0,78 + 0,32·n.z) × (0,45 + 0,55·AO)."""
    m = bpy.data.materials.new(name); nt = m.node_tree; N, L = nt.nodes, nt.links
    for nd in list(N):
        if nd.bl_idname != 'ShaderNodeOutputMaterial': N.remove(nd)
    out = next(nd for nd in N if nd.bl_idname == 'ShaderNodeOutputMaterial')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 3
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = lin(base); ramp.color_ramp.elements[1].color = lin(alt)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.70
    L.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    col = ramp.outputs['Color']
    if case_tone:  # у каждой гильзы свой оттенок меди — по атрибуту
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tone'
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
        L.new(col, mix.inputs['A']); L.new(at.outputs['Color'], mix.inputs['B']); col = mix.outputs['Result']
    geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sep.inputs['Vector'])
    f0 = N.new('ShaderNodeMath'); f0.operation = 'MULTIPLY_ADD'; f0.inputs[1].default_value = 0.24; f0.inputs[2].default_value = 0.70
    L.new(sep.outputs['Z'], f0.inputs[0])
    dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; dt.inputs[1].default_value = Vector((-0.55, -0.75, 0.37)).normalized()
    L.new(geo.outputs['Normal'], dt.inputs[0])
    f1 = N.new('ShaderNodeMath'); f1.operation = 'MAXIMUM'; f1.inputs[1].default_value = 0; L.new(dt.outputs['Value'], f1.inputs[0])
    f = N.new('ShaderNodeMath'); f.operation = 'MULTIPLY_ADD'; f.inputs[1].default_value = 0.34; L.new(f1.outputs[0], f.inputs[0]); L.new(f0.outputs[0], f.inputs[2])
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 32; ao.inputs['Distance'].default_value = 0.025
    a2 = N.new('ShaderNodeMath'); a2.operation = 'MULTIPLY_ADD'; a2.inputs[1].default_value = 0.55; a2.inputs[2].default_value = 0.45
    L.new(ao.outputs['AO'], a2.inputs[0])
    k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L.new(f.outputs[0], k.inputs[0]); L.new(a2.outputs[0], k.inputs[1])
    m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs['Factor'].default_value = 1
    L.new(col, m2.inputs['A']); L.new(k.outputs[0], m2.inputs['B'])
    em = N.new('ShaderNodeEmission'); L.new(m2.outputs['Result'], em.inputs['Color']); L.new(em.outputs[0], out.inputs['Surface'])
    return m


# ---------- подробная копия с материалами ----------
hi = build(True)
hi['can'].data.materials.append(bake_mat('tin', 'c2bbb0', 'a39c91', 45))
hi['case'].data.materials.append(bake_mat('copper', 'cf7a42', 'a85d30', 90, case_tone=True))
hi['lead'].data.materials.append(bake_mat('lead', '72757b', '585b61', 140))
# оттенок меди по гильзе: вершины каждой гильзы идут подряд
me = hi['case'].data; at = me.color_attributes.new('tone', 'FLOAT_COLOR', 'POINT'); per = len(me.vertices) // len(CART)
for i, v in enumerate(me.vertices):
    t = CART[min(i // per, len(CART) - 1)]['tone']; at.data[i].color = (1 + 0.10 * t, 1 + 0.06 * t, 1 + 0.02 * t, 1)

# ---------- игровая сетка ----------
lo = build(False)
for o in lo.values(): o.select_set(True)
bpy.context.view_layer.objects.active = lo['can']; bpy.ops.object.join(); low = bpy.context.view_layer.objects.active; low.name = 'Body'
bm = bmesh.new(); bm.from_mesh(low.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(low.data); bm.free()
low.data.polygons.foreach_set('use_smooth', [True] * len(low.data.polygons))
bpy.ops.object.select_all(action='DESELECT'); low.select_set(True); bpy.context.view_layer.objects.active = low
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004)
bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=0.004)
bpy.ops.object.mode_set(mode='OBJECT')
img = bpy.data.images.new('ammo_scrap_color', TEX, TEX); img.colorspace_settings.name = 'sRGB'
mat = bpy.data.materials.new('ammo_scrap'); nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; nt.links.new(it.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.75; bsdf.inputs['Metallic'].default_value = 0.0
nt.nodes.active = it; mat.use_backface_culling = True
low.data.materials.clear(); low.data.materials.append(mat)
# игровая сетка не должна затенять подробную при запекании
for a in ('visible_diffuse', 'visible_glossy', 'visible_shadow', 'visible_transmission', 'visible_volume_scatter'): setattr(low, a, False)

sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'
wd = bpy.data.worlds.new('w'); sc.world = wd
b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = 0.0010; b.max_ray_distance = 0.0075; b.margin = 8
bpy.ops.object.select_all(action='DESELECT')
for o in hi.values(): o.select_set(True)
low.select_set(True); bpy.context.view_layer.objects.active = low
bpy.ops.object.bake(type='EMIT')
img.filepath_raw = f'{OUT}/ammo_scrap_color.png'; img.file_format = 'PNG'; img.save()
print('BAKED')

# ---------- выгрузка ----------
for o in hi.values(): bpy.data.objects.remove(o)
root = bpy.data.objects.new('ammo_scrap', None); sc.collection.objects.link(root); low.parent = root
low.data.calc_loop_triangles(); print('TRIS', len(low.data.loop_triangles))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=f'{OUT}/ammo_scrap.glb', export_format='GLB', use_selection=True, export_yup=True,
                          export_materials='EXPORT', export_image_format='AUTO')
print('EXPORTED', f'{OUT}/ammo_scrap.glb')

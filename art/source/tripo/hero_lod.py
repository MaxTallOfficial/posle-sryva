"""Герой со скелетом: облегчить сетку до лимита (заявка пользователя 2026-12-09 «Много полигонов. Облегчи в блендере модельку»).
art/source/lib/brun.sh art/source/tripo/hero_lod.py ВХОД(rigged.glb) ВЫХОД ТРЕУГОЛЬНИКОВ
Копия сетки сваривается и упрощается (веса костей при схлопывании интерполируются), получает новую развёртку;
нормали и цвет запекаются со старой сетки в позе покоя (Cycles, «выбранное в активное»): цвет и нормали 2048, поле вокруг островов 16 точек (иначе на лице виден шов)."""
import bpy, bmesh, sys
a = sys.argv[sys.argv.index('--') + 1:]; target = int(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE'); arm.data.pose_position = 'REST'
hi = next(o for o in sc.objects if o.type == 'MESH' and o.vertex_groups)
lo = hi.copy(); lo.data = hi.data.copy(); lo.name = hi.name; hi.name = 'hi'; sc.collection.objects.link(lo)
for m in list(lo.modifiers): lo.modifiers.remove(m)
bm = bmesh.new(); bm.from_mesh(lo.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005); bm.to_mesh(lo.data); bm.free()
while lo.data.uv_layers: lo.data.uv_layers.remove(lo.data.uv_layers[0])
lo.data.materials.clear()
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
n0 = tri(lo)
m = lo.modifiers.new('dec', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = target / n0; m.use_collapse_triangulate = True
INV = (a[3] == 'inv') if len(a) > 3 else True
hv = next((g.name for g in lo.vertex_groups if g.name.endswith('Head')), None)
if hv: m.vertex_group = hv; m.invert_vertex_group = INV; m.vertex_group_factor = 10.0   # голову беречь: на лице упрощение давало складку на лбу
bpy.context.view_layer.objects.active = lo
for o in sc.objects: o.select_set(False)
lo.select_set(True); bpy.ops.object.modifier_apply(modifier='dec')
for p in lo.data.polygons: p.use_smooth = True
am = lo.modifiers.new('Armature', 'ARMATURE'); am.object = arm
lo.data.uv_layers.new(name='UVMap')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.004); bpy.ops.object.mode_set(mode='OBJECT')
col = bpy.data.images.new(lo.name + '_color', 2048, 2048); nrm = bpy.data.images.new(lo.name + '_normal', 2048, 2048); nrm.colorspace_settings.name = 'Non-Color'
mat = bpy.data.materials.new(lo.name); mat.use_nodes = True; lo.data.materials.append(mat); nt = mat.node_tree
tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = col; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = nrm
nm = nt.nodes.new('ShaderNodeNormalMap'); bsdf = nt.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.75
sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
d = max(lo.dimensions) * max(lo.matrix_world.to_scale())
def bake(kind, img):
    nt.nodes.active = tc if img is col else tn
    for o in sc.objects: o.select_set(False)
    hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
    bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=d * 0.006, max_ray_distance=d * 0.02, margin=16)
bake('NORMAL', nrm)
for ms in hi.data.materials:  # цвет — через «излучение», без света
    t = ms.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); src = b.inputs['Base Color']
    out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); em = t.nodes.new('ShaderNodeEmission')
    if src.links: t.links.new(src.links[0].from_socket, em.inputs['Color'])
    else: em.inputs['Color'].default_value = src.default_value
    t.links.new(em.outputs['Emission'], out.inputs['Surface'])
bake('EMIT', col)
nt.links.new(tc.outputs['Color'], bsdf.inputs['Base Color']); nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
col.pack(); nrm.pack(); bpy.data.objects.remove(hi); arm.data.pose_position = 'POSE'
print('HERO', n0, '->', tri(lo), 'groups', len(lo.vertex_groups))
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

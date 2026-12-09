"""Упростить модель до заданного числа треугольников без порчи текстуры (заявки «много полигонов», 2026-12-09).
art/source/lib/brun.sh art/source/tripo/decimate.py ВХОД ВЫХОД ТРЕУГОЛЬНИКОВ [ТЕКСТУРА=1024]
Простое схлопывание рёбер рвёт текстуру по швам развёртки (трещины), поэтому: копия сетки сваривается,
упрощается до лимита, получает новую развёртку, цвет запекается со старой подробной модели (Cycles, «выбранное в активное»)."""
import bpy, bmesh, sys
a = sys.argv[sys.argv.index('--') + 1:]; target = int(a[2]); TS = int(a[3]) if len(a) > 3 else 1024
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
hi = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in bpy.context.scene.objects: o.select_set(False)
for o in hi: o.select_set(True)
bpy.context.view_layer.objects.active = hi[0]
if len(hi) > 1: bpy.ops.object.join()
hi = bpy.context.view_layer.objects.active
lo = hi.copy(); lo.data = hi.data.copy(); lo.name = 'lo'; bpy.context.scene.collection.objects.link(lo)
bm = bmesh.new(); bm.from_mesh(lo.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0015); bm.to_mesh(lo.data); bm.free()
while lo.data.uv_layers: lo.data.uv_layers.remove(lo.data.uv_layers[0])
lo.data.materials.clear()
n0 = sum(len(p.vertices) - 2 for p in lo.data.polygons)
m = lo.modifiers.new('dec', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = target / n0; m.use_collapse_triangulate = True
bpy.context.view_layer.objects.active = lo; bpy.ops.object.modifier_apply(modifier='dec')
for p in lo.data.polygons: p.use_smooth = True
n1 = sum(len(p.vertices) - 2 for p in lo.data.polygons)
lo.data.uv_layers.new(name='UVMap')
for o in bpy.context.scene.objects: o.select_set(False)
lo.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.01); bpy.ops.object.mode_set(mode='OBJECT')
img = bpy.data.images.new('baked', TS, TS); mat = bpy.data.materials.new('baked'); mat.use_nodes = True; lo.data.materials.append(mat)
nt = mat.node_tree; tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; nt.nodes.active = tex
bsdf = nt.nodes['Principled BSDF']; nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.8
for ms in hi.data.materials:  # у подробной модели цвет идёт в «излучение», чтобы запечь его без света
    t = ms.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); src = b.inputs['Base Color']
    out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); em = t.nodes.new('ShaderNodeEmission')
    if src.links: t.links.new(src.links[0].from_socket, em.inputs['Color'])
    else: em.inputs['Color'].default_value = src.default_value
    t.links.new(em.outputs['Emission'], out.inputs['Surface'])
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
for o in sc.objects: o.select_set(False)
hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
d = max(lo.dimensions); bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=d * 0.02, max_ray_distance=d * 0.05, margin=8)
img.pack(); bpy.data.objects.remove(hi)
print('DECIMATE', n0, '->', n1, 'texture', TS)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

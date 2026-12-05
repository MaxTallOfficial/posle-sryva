# Тестовая земля из сцены теста стиля: запекание цвета в текстуру и выгрузка в glTF.
# Нужна только для каркаса игры, чтобы косилка стояла на той же траве, что и в рендерах.
# Настоящая земля игры будет устроена иначе (плитки и смешивание текстур).
#
#   Blender -b art/source/style-test/style-test.blend --python art/source/style-test/export_ground.py
import bpy
import os
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_GLB = os.path.abspath(os.path.join(HERE, '..', '..', 'export', 'ground-test.glb'))
SIZE = 2048

sc = bpy.context.scene
vl = bpy.context.view_layer
src = bpy.data.objects['Ground']
for o in bpy.data.objects:
    o.hide_render = True

dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(src.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
g = bpy.data.objects.new('GroundTest', me)
sc.collection.objects.link(g)
g.matrix_world = src.matrix_world.copy()
g.hide_render = False
while me.uv_layers:
    me.uv_layers.remove(me.uv_layers[0])
uv = me.uv_layers.new(name='UVMap')
xs = [v.co.x for v in me.vertices]
ys = [v.co.y for v in me.vertices]
x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
for loop in me.loops:
    co = me.vertices[loop.vertex_index].co
    uv.data[loop.index].uv = ((co.x - x0) / (x1 - x0), (co.y - y0) / (y1 - y0))

img = bpy.data.images.new('ground_test', SIZE, SIZE, alpha=False)
img.colorspace_settings.name = 'sRGB'
m = me.materials[0]
nt = m.node_tree
out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
toon = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeGroup'][0]
em = nt.nodes.new('ShaderNodeEmission')
nt.links.new(toon.inputs['Color'].links[0].from_socket, em.inputs['Color'])
nt.links.new(em.outputs[0], out.inputs['Surface'])
tex = nt.nodes.new('ShaderNodeTexImage')
tex.image = img
nt.nodes.active = tex

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 1
sc.render.bake.margin = 4
bpy.ops.object.select_all(action='DESELECT')
g.select_set(True)
vl.objects.active = g
bpy.ops.object.bake(type='EMIT')
img.pack()

M = bpy.data.materials.new('GroundTest')
mt = M.node_tree
mt.nodes.clear()
o2 = mt.nodes.new('ShaderNodeOutputMaterial')
b = mt.nodes.new('ShaderNodeBsdfPrincipled')
t = mt.nodes.new('ShaderNodeTexImage')
t.image = img
mt.links.new(t.outputs['Color'], b.inputs['Base Color'])
mt.links.new(b.outputs[0], o2.inputs['Surface'])
b.inputs['Roughness'].default_value = 1.0
M.use_backface_culling = True
me.materials.clear()
me.materials.append(M)

me.transform(g.matrix_world)
g.matrix_world = Matrix.Identity(4)
bpy.ops.object.select_all(action='DESELECT')
g.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True, export_yup=True,
                          export_materials='EXPORT', export_image_format='JPEG')
print('EXPORTED', OUT_GLB, os.path.getsize(OUT_GLB))

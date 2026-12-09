"""Тени в щелях для готовой модели Tripo: фактура × затенение (AO) запекается в новую текстуру.
art/source/lib/brun.sh art/source/tripo/ao_bake.py ID [СИЛА=0.35] [ДАЛЬНОСТЬ_М=0.15]
Берёт art/concept/tripo/<id>/<id>.glb и перезаписывает его. СИЛА — насколько тёмной становится самая глубокая щель
(0.35 = 35 % исходной яркости), ДАЛЬНОСТЬ — на каком расстоянии соседняя геометрия ещё даёт тень.
Цвет читается по исходной развёртке Tripo, а запекается в новую (smart project): в развёртках Tripo бывают
наложенные друг на друга грани, и запекание в них портит цвет (так было у кучи угля, 2026-12-09)."""
import bpy, math, os, sys
a = sys.argv[sys.argv.index('--') + 1:]; ident = a[0]
strength = float(a[1]) if len(a) > 1 else .35; dist = float(a[2]) if len(a) > 2 else .15
F = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + f'/../../concept/tripo/{ident}/{ident}.glb')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=F); sc = bpy.context.scene
for ob in [o for o in sc.objects if o.type == 'MESH']:
    me = ob.data; old_uv = me.uv_layers.active.name
    new_uv = me.uv_layers.new(name='bake'); me.uv_layers.active = new_uv
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(40), island_margin=.003); bpy.ops.object.mode_set(mode='OBJECT')
    for mat in me.materials:
        nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']; src = bsdf.inputs['Base Color'].links[0].from_node
        W, H = src.image.size; img = bpy.data.images.new(f'{ident}_color', W, H)
        N = nt.nodes.new; L = nt.links.new
        uvn = N('ShaderNodeUVMap'); uvn.uv_map = old_uv; L(uvn.outputs['UV'], src.inputs['Vector'])
        ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = dist; ao.samples = 32
        rp = N('ShaderNodeValToRGB'); e0, e1 = rp.color_ramp.elements; e0.position, e0.color = .15, (strength,) * 3 + (1,); e1.position = .9
        L(ao.outputs['AO'], rp.inputs['Fac'])
        mul = N('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
        L(src.outputs['Color'], mul.inputs['A']); L(rp.outputs['Color'], mul.inputs['B'])
        em = N('ShaderNodeEmission'); L(mul.outputs['Result'], em.inputs['Color'])
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); keep = out.inputs['Surface'].links[0].from_socket
        L(em.outputs['Emission'], out.inputs['Surface'])
        tn = N('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
        sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'
        bpy.ops.object.bake(type='EMIT', margin=8)
        for n in (uvn, ao, rp, mul, em, tn): nt.nodes.remove(n)
        L(keep, out.inputs['Surface']); src.image = img; img.pack()
    me.uv_layers.remove(me.uv_layers[old_uv]); me.uv_layers['bake'].name = 'UVMap'
bpy.ops.export_scene.gltf(filepath=F, export_format='GLB', export_yup=True, export_image_format='AUTO')
print('BAKED', ident, strength, dist)

"""Кухня: снимки печи без света (только Body): фасад спереди и плита сверху, 1 px = 1 мм. Вход для kitchen_stove_tex.py.
art/source/lib/brun.sh art/source/tripo/kitchen_snap_stove.py kitchen.glb ПРЕФИКС  → ПРЕФИКС_front.png, ПРЕФИКС_top.png"""
import bpy,sys
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
for o in list(bpy.data.objects):
  if o.type=='MESH' and o.name!='Body': bpy.data.objects.remove(o)
for m in bpy.data.materials:
  nt=m.node_tree; tex=[n for n in nt.nodes if n.bl_idname=='ShaderNodeTexImage']
  out=[n for n in nt.nodes if n.bl_idname=='ShaderNodeOutputMaterial'][0]; em=nt.nodes.new('ShaderNodeEmission')
  if tex: nt.links.new(tex[0].outputs['Color'],em.inputs['Color'])
  nt.links.new(em.outputs[0],out.inputs['Surface'])
sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE'; sc.view_settings.view_transform='Standard'
cam=bpy.data.objects.new('C',bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'
# фасад: x -2.0..0.5, z 0..1.6 ; 1 px = 1 мм
sc.render.resolution_x=2500; sc.render.resolution_y=1600; cam.data.ortho_scale=2.5
cam.location=(-0.75,-5,0.8); cam.rotation_euler=(1.5707963,0,0); sc.render.filepath=a[1]+'_front.png'; bpy.ops.render.render(write_still=True)
# плита сверху: x -2.0..0.5, y -0.8..0.8
sc.render.resolution_x=2500; sc.render.resolution_y=1600; cam.location=(-0.75,0,5); cam.rotation_euler=(0,0,0); sc.render.filepath=a[1]+'_top.png'; bpy.ops.render.render(write_still=True)

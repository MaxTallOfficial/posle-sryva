"""Кухня: снимок столешницы сверху без света (эмиссия текстуры), кастрюли и загиб над 1,235 м сняты. Вход для kitchen_door_tex.py.
art/source/lib/brun.sh art/source/tripo/kitchen_snap_door.py kitchen.glb(после kitchen_firebox.py) door_raw.png
Кадр: x = 0,45 + px/1000, y = 0,6 − py/1000 (1600 × 1800)."""
import bpy,bmesh,sys
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob=[o for o in bpy.data.objects if o.name=='Body'][0]; M=ob.matrix_world
cs=[M@f.center for f in ob.data.polygons]
P=[c for c in cs if 0.85<c.x<1.7 and -0.6<c.y<0.6 and c.z>1.27 and c.z<1.75]
print('POTS',len(P),[round(min(c[i] for c in P),2) for i in range(3)],[round(max(c[i] for c in P),2) for i in range(3)])
import collections; g=collections.defaultdict(list)
for c in P: g[round(c.y*10)/10].append(c)
for k in sorted(g): v=g[k]; print('PY',k,len(v),round(min(c.x for c in v),2),round(max(c.x for c in v),2),round(max(c.z for c in v),2))
bm=bmesh.new(); bm.from_mesh(ob.data)
kill=[f for f in bm.faces if (lambda c: 0.4<c.x<2.1 and -1.3<c.y<0.75 and c.z>1.235)(M@f.calc_center_median())]
bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(ob.data)
for o in bpy.data.objects:
  if o.type=='MESH' and o is not ob: o.hide_render=True
for m in bpy.data.materials:
  nt=m.node_tree; tex=[n for n in nt.nodes if n.bl_idname=='ShaderNodeTexImage']
  out=[n for n in nt.nodes if n.bl_idname=='ShaderNodeOutputMaterial'][0]
  em=nt.nodes.new('ShaderNodeEmission')
  if tex: nt.links.new(tex[0].outputs['Color'],em.inputs['Color'])
  nt.links.new(em.outputs[0],out.inputs['Surface'])
sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE'; sc.view_settings.view_transform='Standard'
sc.render.resolution_x=1600; sc.render.resolution_y=1800
cam=bpy.data.objects.new('C',bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=1.8; cam.location=(1.25,-0.3,5); cam.rotation_euler=(0,0,0)
sc.render.filepath=a[1]; bpy.ops.render.render(write_still=True)

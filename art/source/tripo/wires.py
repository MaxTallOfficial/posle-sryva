"""Удаление островов-проволок: острова сетки длиннее 0,25 м при средней ширине (площадь / длина) меньше 3 см — обрывки контуров Tripo, видны тонкими линиями. brun.sh wires.py IN.glb [OUT.glb] (без OUT — только список)."""
import bpy,bmesh,sys
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o=bpy.data.objects['Body']; M=o.matrix_world
bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(M)
seen=set(); kill=[]
for f in bm.faces:
  if f in seen: continue
  st=[f]; seen.add(f); comp=[]
  while st:
    x=st.pop(); comp.append(x)
    for e in x.edges:
      for g in e.link_faces:
        if g not in seen: seen.add(g); st.append(g)
  P=[v.co for g in comp for v in g.verts]
  lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)]); d=sorted(hi-lo)
  area=sum(g.calc_area() for g in comp)
  if d[2]>0.25 and area/d[2] < 0.03:
    kill+=comp; print('WIRE',len(comp),[round(t,2) for t in lo],[round(t,2) for t in hi],'w',round(area/d[2],3))
if len(a)>1:
  bmesh.ops.delete(bm,geom=kill,context='FACES'); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
  bm.transform(M.inverted()); bm.to_mesh(o.data)
  for m in bpy.data.materials: m.use_backface_culling=False
  for x in bpy.data.objects: x.select_set(True)
  bpy.ops.export_scene.gltf(filepath=a[1],export_format='GLB',export_yup=True,export_image_format='AUTO')
print('KILL',len(kill))

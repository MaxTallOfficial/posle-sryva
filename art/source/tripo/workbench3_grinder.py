"""Верстак 3: точило на 0,15 м вправо — левый круг упирался в передний столб и боковую стенку.

Замеры (workbench_3.glb): сетка — россыпь кусков (19 711 островов). Точило: подножие x −1,15…−0,78, круги x −1,22…−0,52,
z 0,84–1,33, y −0,86…−0,37; левая стенка с передним столбом x −1,50…−1,33; ножка верстака x −0,60…−0,52 ниже 0,85.
Сдвигаются куски, целиком лежащие в объёме точила: x −1,27…−0,49 выше 0,83 м (круги над краем столешницы),
x −1,27…−0,62 ниже (не задеть ножку), y −0,95…−0,30. После сдвига подножие — в 3 см от ножки, круг — над столешницей.
brun.sh workbench3_grinder.py IN.glb OUT.glb
"""
import bpy, bmesh, sys
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = bpy.data.objects['Body']; M = ob.matrix_world; Mi = M.inverted()
DX = 0.15
inb = lambda c: -1.27 < c.x < (-0.49 if c.z > 0.83 else -0.62) and -0.95 < c.y < -0.30 and -0.01 < c.z < 1.42

bm0 = bmesh.new(); bm0.from_mesh(ob.data); bm0.faces.ensure_lookup_table()
seen = set(); sel = []
for f0 in bm0.faces:
    if f0.index in seen: continue
    comp = []; st = [f0]; seen.add(f0.index)
    while st:
        f = st.pop(); comp.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); st.append(g)
    if all(inb(M @ v.co) for f in comp for v in f.verts): sel += comp
vs = {v for f in sel for v in f.verts}
d = Mi.to_3x3() @ Vector((DX, 0, 0))
for v in vs: v.co += d
print('grinder faces', len(sel))
bm0.to_mesh(ob.data); bm0.free()
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

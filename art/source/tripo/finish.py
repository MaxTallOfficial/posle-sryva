"""Сырая модель Tripo → игровая: поворот, масштаб по ширине, опорная точка снизу по центру, точки, GLB.
art/source/lib/brun.sh art/source/tripo/finish.py ID СЫРАЯ.glb ВЫХОД.glb ШИРИНА_М ПОВОРОТ_ГРАДУСЫ ['{"точка": [x, y, z], …}' в метрах, перед смотрит в −Y]"""
import bpy, json, math, sys
from mathutils import Matrix, Vector
ident, src, out, w, rot, *pts = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); bpy.context.view_layer.update()
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]
W = {o: o.matrix_world.copy() for o in ms}; R = Matrix.Rotation(math.radians(float(rot)), 4, 'Z')
for o in ms: o.parent = None; o.matrix_world = Matrix(); o.data.transform(R @ W[o])
P = [v.co for o in ms for v in o.data.vertices]; lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
k = float(w) / (hi.x - lo.x); c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
for o in ms: o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-c))
for o in list(bpy.context.scene.objects):
    if o not in ms: bpy.data.objects.remove(o)
root = bpy.data.objects.new(ident, None); bpy.context.scene.collection.objects.link(root)
for i, o in enumerate(ms): o.name = 'Body' if len(ms) == 1 else f'Body_{i}'; o.parent = root
for n, p in (json.loads(pts[0]) if pts else {}).items():
    e = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = p
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_image_format='AUTO')
print('FINISHED', ident, [round(v * k, 3) for v in hi - lo])

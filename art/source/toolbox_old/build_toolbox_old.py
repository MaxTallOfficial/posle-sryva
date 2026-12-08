"""Ящик прежнего хозяина: из разбитой Tripo модели (raw.glb) — корпус и крышка отдельно, крышка открывается.
art/source/lib/brun.sh art/source/toolbox_old/build_toolbox_old.py
Части Tripo (разбиение «простое»): 0 — корпус, 1 — крышка, 2 и 4 — петли, 3 — застёжка, 5 — обрезок у края крышки.
Корпус с петлями → Body; крышка, застёжка и обрезок → Lid, начало Lid — на оси петель (вдоль X), открывать поворотом Lid вокруг X.
Стенки тонкие, материалы двусторонние: изнутри видна та же жесть. Поворот -90 (перед Tripo на +X → -Y), длина 0,9 м, низ на земле."""
import bpy, math, os
from mathutils import Matrix, Vector
T = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo/toolbox_old')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=T + '/raw.glb'); bpy.context.view_layer.update()
ms = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
R = Matrix.Rotation(math.radians(-90), 4, 'Z')
for o in ms.values():
    W = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix(); o.data.transform(R @ W)
P = [v.co for o in ms.values() for v in o.data.vertices]
lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
k = 0.9 / (hi.x - lo.x); S = Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
for o in ms.values(): o.data.transform(S)
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o)
for m in bpy.data.materials: m.use_backface_culling = False  # glTF doubleSided
def join(names, new):
    obs = [ms[n] for n in names if n in ms]; bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); obs[0].name = new; obs[0].data.name = new; return obs[0]
# ось петель: центр петель (части 2 и 4) по глубине и высоте, вдоль X
H = [v.co.copy() for n in ('tripo_part_2', 'tripo_part_4') for v in ms[n].data.vertices]
pivot = Vector((0, (min(p.y for p in H) + max(p.y for p in H)) / 2, (min(p.z for p in H) + max(p.z for p in H)) / 2))
body = join(['tripo_part_0', 'tripo_part_2', 'tripo_part_4'], 'Body')
lid = join(['tripo_part_1', 'tripo_part_3', 'tripo_part_5'], 'Lid')
lid.data.transform(Matrix.Translation(-pivot)); lid.location = pivot
root = bpy.data.objects.new('toolbox_old', None); bpy.context.scene.collection.objects.link(root)
for o in (body, lid): o.parent = root
bpy.context.view_layer.update()
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
P = [o.matrix_world @ v.co for o in (body, lid) for v in o.data.vertices]
lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
bpy.ops.export_scene.gltf(filepath=T + '/toolbox_old.glb', export_format='GLB', export_yup=True, export_image_format='AUTO')
print('BUILT', [round(v, 3) for v in hi - lo], 'pivot', [round(v, 3) for v in pivot], 'tris body', tri(body), 'lid', tri(lid))

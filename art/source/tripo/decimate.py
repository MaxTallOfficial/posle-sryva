"""Упрощение модели до бюджета треугольников: Decimate (collapse) по всем сеткам, UV и узлы сохраняются.

Сетки меньше 400 треугольников не трогаются (мелкие детали и узлы, которые я строил сам). Материалы двусторонние.
brun.sh decimate.py IN.glb OUT.glb TARGET_TRIS
"""
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
src, out, target = a[0], a[1], int(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
total = sum(tri(o) for o in ms); small = sum(tri(o) for o in ms if tri(o) < 400)
big = [o for o in ms if tri(o) >= 400]
ratio = max(0.05, (target - small) / max(1, total - small))
for o in big:
    if ratio >= 1: break
    md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = ratio; md.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(object=o, active_object=o):
        bpy.ops.object.modifier_apply(modifier='dec')
for m in bpy.data.materials: m.use_backface_culling = False
print('DECIMATE', total, '->', sum(tri(o) for o in ms), 'ratio', round(ratio, 3))
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_image_format='AUTO')

"""Удаление граней-игл: длинные и почти нулевой ширины треугольники (растянутые сдвигом вершин осколки Tripo).

Грань — игла, если её самое длинное ребро больше MINLEN, а ширина (2·площадь / длинное ребро) меньше MAXW.
На рендере такие грани видны тонкими «проволоками» вокруг модели.
brun.sh slivers.py IN.glb OUT.glb [MINLEN=0.25] [MAXW=0.012]
"""
import bpy, bmesh, sys
a = sys.argv[sys.argv.index('--') + 1:]
src, out = a[0], a[1]; MINLEN = float(a[2]) if len(a) > 2 else 0.25; MAXW = float(a[3]) if len(a) > 3 else 0.012
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
tot = 0
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
    bad = []
    for f in bm.faces:
        P = [M @ v.co for v in f.verts]
        L = max((P[i] - P[(i + 1) % len(P)]).length for i in range(len(P)))
        A = sum(((P[0] - P[i]).cross(P[0] - P[i + 1])).length / 2 for i in range(1, len(P) - 1))
        if L > MINLEN and 2 * A / L < MAXW: bad.append(f)
    if bad:
        bmesh.ops.delete(bm, geom=bad, context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(o.data); tot += len(bad); print('SLIVERS', o.name, len(bad))
    bm.free()
for m in bpy.data.materials: m.use_backface_culling = False
print('SLIVERS total', tot)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_image_format='AUTO')

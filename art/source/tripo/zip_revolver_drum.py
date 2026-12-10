"""Самопал: барабан откидывается вбок — новый барабан отдельным узлом drum на оси вдоль ствола.

Замеры (gun_zip_revolver.glb, ствол к −y, верх +z): окно рамки y −0,110…−0,035, z 0,063…0,130; барабан Tripo
слит с рамкой — круг z 0,05…0,13 (ось z 0,09), x ±0,043, длина y −0,104…−0,042; рамка посередине x ±0,025.
Старый барабан снят по объёму окна (y −0,106…−0,037, z 0,062…0,131). Новый: r 0,038, ось (0; 0,094), шесть камор
с тёмными гнёздами спереди, ось-шомпол вперёд. Откидной рычаг — пластина от оси барабана к оси качания
(x 0,014; z 0,056), под барабаном пруток оси вдоль ствола. Узел drum стоит на оси качания: поворот вокруг местной оси
вдоль ствола до 90° выводит барабан влево по ходу ствола (+x).
brun.sh zip_revolver_drum.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = bpy.data.objects['Body']; root = ob.parent; M = ob.matrix_world

bm0 = bmesh.new(); bm0.from_mesh(ob.data)
old = [f for f in bm0.faces if (lambda c: -0.106 < c.y < -0.037 and 0.062 < c.z < 0.131)(M @ f.calc_center_median())]
print('old drum faces', len(old))
bmesh.ops.delete(bm0, geom=old, context='FACES'); bm0.to_mesh(ob.data); bm0.free()

def mat(name, rgb, metal, rough):
    m = bpy.data.materials.new(name); b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    return m

PIV = Vector((0.014, -0.075, 0.056))   # ось качания
AX = Vector((0.0, 0.0, 0.094)); R = 0.038; Y0, Y1 = -0.103, -0.044
bm = bmesh.new()

def cyl(cx, cz, r, y0, y1, n, mi):
    rings = []
    for y in (y0, y1):
        rings.append([bm.verts.new((cx + r * math.cos(2 * math.pi * k / n), y, cz + r * math.sin(2 * math.pi * k / n))) for k in range(n)])
    for k in range(n):
        j = (k + 1) % n; f = bm.faces.new((rings[0][k], rings[0][j], rings[1][j], rings[1][k])); f.material_index = mi; f.smooth = True
    bm.faces.new(list(reversed(rings[1]))).material_index = mi; bm.faces.new(rings[0]).material_index = mi

cyl(AX.x, AX.z, R, Y0, Y1, 32, 0)
for k in range(6):   # каморы: тёмные гнёзда на переднем торце и выпуклые ребра между ними сзади
    t = 2 * math.pi * k / 6 + math.pi / 6
    cyl(AX.x + 0.022 * math.cos(t), AX.z + 0.022 * math.sin(t), 0.0075, Y0 - 0.0012, Y0 + 0.004, 10, 1)
cyl(AX.x, AX.z, 0.006, Y0 - 0.016, Y1 + 0.004, 10, 0)            # ось-шомпол
cyl(AX.x, AX.z, 0.009, Y0 - 0.019, Y0 - 0.013, 12, 0)           # головка шомпола
# рычаг: пластина от оси барабана к оси качания у переднего торца, пруток оси вдоль ствола
d = Vector((PIV.x - AX.x, 0, PIV.z - AX.z)); L = d.length; d.normalize(); n = Vector((-d.z, 0, d.x))
yy = (Y0 - 0.010, Y0 - 0.003)
pts = [AX + n * 0.007, PIV + n * 0.006, PIV - n * 0.006, AX - n * 0.007]
vs = [[bm.verts.new((p.x, y, p.z)) for p in pts] for y in yy]
for i in range(4):
    j = (i + 1) % 4; bm.faces.new((vs[0][i], vs[0][j], vs[1][j], vs[1][i])).material_index = 0
bm.faces.new(list(reversed(vs[0]))).material_index = 0; bm.faces.new(vs[1]).material_index = 0
cyl(PIV.x, PIV.z, 0.004, Y0 - 0.012, Y1 + 0.006, 10, 0)

for v in bm.verts: v.co -= PIV
me = bpy.data.meshes.new('drum'); bm.to_mesh(me); bm.free()
me.materials.append(mat('drum_steel', (0.38, 0.32, 0.28), 0.75, 0.45)); me.materials.append(mat('chamber_dark', (0.03, 0.03, 0.03), 0.2, 0.8))
o = bpy.data.objects.new('drum', me); bpy.context.scene.collection.objects.link(o); o.parent = root
o.location = root.matrix_world.inverted() @ PIV
print('ZIP drum tris', sum(len(p.vertices) - 2 for p in me.polygons))
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

"""Плавильня 2: провод лебёдки в землю. Створку люка проверил — шкив не задевает, шкив не трогаю.

Замеры (smelter_2.glb): люк на боку печи, грань x 0,62–0,87, y 0,3–1,0, низ диска 2,15 м, петли у y ≈ 0,2.
Шкив скипа x 0,82–1,05, y −0,1…0,3, верх 2,08 м. Створка ходит вокруг вертикальной оси петель, высота её низа
не меняется: у шкива низ створки 2,16–2,28 м, зазор не меньше 8 см.
Площадка лебёдки: столешница z 1,6–1,8, x 1,0–1,77, y 0,05–2,22; барабан x 1,04–1,37, y 0,95–1,87, z 1,85–2,2.
Провод — с торца барабана по столешнице к заднему краю и вниз в землю, у земли гильза.
brun.sh smelter2_cable.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = bpy.data.objects['Body']; root = ob.parent

def mat(name, rgb, metal, rough):
    m = bpy.data.materials.new(name); b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    return m
bm = bmesh.new()

def catmull(pts, n):
    P = [Vector(p) for p in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out

def tube(path, r, sides, mi, caps=True):
    rings = []; up = Vector((0, 0, 1))
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        a1 = d.cross(up if abs(d.dot(up)) < 0.9 else Vector((1, 0, 0))).normalized(); a2 = d.cross(a1)
        rings.append([bm.verts.new(p + (a1 * math.cos(2 * math.pi * k / sides) + a2 * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
    for i in range(len(rings) - 1):
        for k in range(sides):
            j = (k + 1) % sides; bm.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k])).material_index = mi
    if caps:
        bm.faces.new(list(reversed(rings[0]))).material_index = mi; bm.faces.new(rings[-1]).material_index = mi

def box(lo, hi, mi):
    lo, hi = Vector(lo), Vector(hi); r = bmesh.ops.create_cube(bm, size=1); vv = r['verts']
    bmesh.ops.scale(bm, vec=hi - lo, verts=vv); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=vv)
    for f in {f for v in vv for f in v.link_faces}: f.material_index = mi

MATS = [mat('cable_black', (0.03, 0.03, 0.03), 0.0, 0.6), mat('ground_collar', (0.25, 0.25, 0.26), 0.6, 0.5)]
path = catmull([(1.20, 1.88, 2.02), (1.24, 1.98, 1.85), (1.28, 2.14, 1.83), (1.30, 2.27, 1.76), (1.31, 2.29, 1.45),
                (1.33, 2.31, 0.40), (1.36, 2.36, 0.06), (1.36, 2.36, -0.06)], 8)
tube([Vector(p) for p in path], 0.014, 8, 0)
tube([Vector((1.36, 2.36, -0.01)), Vector((1.36, 2.36, 0.025))], 0.04, 12, 1)
me = bpy.data.meshes.new('power_cable'); bm.to_mesh(me); bm.free()
for m in MATS: me.materials.append(m)
c = bpy.data.objects.new('power_cable', me); bpy.context.scene.collection.objects.link(c); c.parent = root
print('SM2 cable tris', sum(len(p.vertices) - 2 for p in me.polygons))
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

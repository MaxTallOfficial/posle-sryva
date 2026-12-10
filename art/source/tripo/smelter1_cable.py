"""Плавильня 1: провод пылесоса по земле к краю площадки.

Замеры (smelter_1.glb, площадка ±1,35 × ±1,13): пылесос лежит слева сзади, x −1,3…−0,7, y 0,0…1,0, торец у y ≈ 1,0.
Провод — из заднего торца вниз на землю, по земле к левому заднему углу площадки, там колодка-розетка.
brun.sh smelter1_cable.py IN.glb OUT.glb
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

MATS = [mat('cable_black', (0.03, 0.03, 0.03), 0.0, 0.6), mat('socket_box', (0.30, 0.30, 0.28), 0.4, 0.6)]
r = 0.013
path = catmull([(-0.95, 0.97, 0.16), (-0.97, 1.03, 0.08), (-1.00, 1.07, r), (-1.12, 1.06, r), (-1.24, 1.09, r),
                (-1.28, 1.10, r)], 8)
tube([Vector(p) for p in path], r, 8, 0)
box((-1.34, 1.04, 0.0), (-1.27, 1.13, 0.07), 1)
me = bpy.data.meshes.new('power_cable'); bm.to_mesh(me); bm.free()
for m in MATS: me.materials.append(m)
c = bpy.data.objects.new('power_cable', me); bpy.context.scene.collection.objects.link(c); c.parent = root
print('SM1 cable tris', sum(len(p.vertices) - 2 for p in me.polygons))
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

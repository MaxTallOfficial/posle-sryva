"""Самодельная лопата: вторая обмотка проволоки — черенок к доске у нижнего края доски.

Замеры (tool_shovel_wood.glb): доска x ±0,16, y −0,098…−0,04, z 0,42–1,14; черенок за доской x ±0,03,
y −0,03…0,04, его верх 0,84; первая обмотка z 0,70–0,78. Вторая — три витка на z 0,505–0,535 вокруг доски и черенка.
brun.sh shovel_wood_wrap.py IN.glb OUT.glb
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

r = 0.0068
LOOP = [(-0.156, -0.101), (-0.08, -0.102), (0.0, -0.103), (0.08, -0.102), (0.156, -0.101), (0.158, -0.070),
        (0.156, -0.037), (0.06, -0.036), (0.036, -0.004), (0.036, 0.046), (0.0, 0.049), (-0.036, 0.046),
        (-0.036, -0.004), (-0.06, -0.036), (-0.156, -0.037), (-0.158, -0.070)]
for z, dz in ((0.503, 0.004), (0.52, -0.003), (0.537, 0.003)):
    pts = [(x, y, z + dz * x / 0.16 + 0.003 * math.sin(x * 38 + z * 90)) for x, y in LOOP]
    path = catmull(pts + pts[:3], 4)[4:4 + 4 * len(LOOP) + 1]
    tube([Vector(p) for p in path], r, 8, 0, caps=False)
me = bpy.data.meshes.new('wire_wrap_2'); bm.to_mesh(me); bm.free()
me.materials.append(mat('wire_rust', (0.20, 0.10, 0.06), 0.35, 0.6))
o = bpy.data.objects.new('wire_wrap_2', me); bpy.context.scene.collection.objects.link(o); o.parent = root
print('SHOVEL wrap tris', sum(len(p.vertices) - 2 for p in me.polygons))
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

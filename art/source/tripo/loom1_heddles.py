"""Ткацкий станок 1: ремизки во всю ширину одна за другой, провод от мотора в землю.

Замеры (loom_1.glb после loom1_fix.py): старые ремизки — две половинки рядом, x −0,67…0,50, y −0,04…0,07,
z 1,10–1,41; основа (полотно) x −0,67…0,49; верхний брус рамы z 1,55–1,65 около y −0,10.
Мотор справа x 0,86–1,13, y −0,07…0,31, низ ~0,82.
Новые ремизки — узлы heddle_front (y −0,015) и heddle_back (y 0,045): рамка из брусков и проволочные галева с глазками,
подвешены шнурами к верхнему брусу; в игре ходят вверх-вниз попеременно.
brun.sh loom1_heddles.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = bpy.data.objects['Body']; root = ob.parent
M = ob.matrix_world

bm0 = bmesh.new(); bm0.from_mesh(ob.data)
old = [f for f in bm0.faces if (lambda c: -0.71 < c.x < 0.54 and -0.05 < c.y < 0.08 and 1.08 < c.z < 1.46)(M @ f.calc_center_median())]
print('old heddle faces', len(old))
bmesh.ops.delete(bm0, geom=old, context='FACES'); bm0.to_mesh(ob.data); bm0.free()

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

MATS = [mat('heddle_wood', (0.36, 0.19, 0.07), 0.0, 0.7), mat('heddle_wire', (0.55, 0.56, 0.58), 0.9, 0.35),
        mat('heddle_cord', (0.75, 0.68, 0.52), 0.0, 0.9), mat('cable_black', (0.03, 0.03, 0.03), 0.0, 0.6),
        mat('ground_collar', (0.25, 0.25, 0.26), 0.6, 0.5)]
X0, X1, ZB, ZT = -0.70, 0.53, 1.10, 1.42

def shaft(name, y):
    global bm
    bm = bmesh.new()
    box((X0, y - 0.016, ZT - 0.04), (X1, y + 0.016, ZT), 0)
    box((X0, y - 0.016, ZB), (X1, y + 0.016, ZB + 0.04), 0)
    box((X0, y - 0.014, ZB), (X0 + 0.03, y + 0.014, ZT), 0); box((X1 - 0.03, y - 0.014, ZB), (X1, y + 0.014, ZT), 0)
    x = X0 + 0.05
    while x < X1 - 0.04:
        box((x - 0.0025, y - 0.002, ZB + 0.04), (x + 0.0025, y + 0.002, ZT - 0.04), 1)
        box((x - 0.006, y - 0.003, 1.245), (x + 0.006, y + 0.003, 1.275), 1)
        x += 0.024
    for cx in (-0.42, 0.28):
        tube([Vector((cx, y, ZT)), Vector((cx, -0.10, 1.555))], 0.006, 5, 2)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in MATS[:3]: me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = root
    return sum(len(p.vertices) - 2 for p in me.polygons)

t1 = shaft('heddle_front', -0.015); t2 = shaft('heddle_back', 0.045)

bm = bmesh.new()
path = catmull([(1.00, 0.16, 0.86), (1.01, 0.26, 0.62), (1.04, 0.36, 0.28), (1.06, 0.40, 0.06), (1.06, 0.40, -0.06)], 8)
tube([Vector(p) for p in path], 0.014, 8, 0)
tube([Vector((1.06, 0.40, -0.01)), Vector((1.06, 0.40, 0.025))], 0.04, 12, 1)
me = bpy.data.meshes.new('power_cable'); bm.to_mesh(me); bm.free()
me.materials.append(MATS[3]); me.materials.append(MATS[4])
c = bpy.data.objects.new('power_cable', me); bpy.context.scene.collection.objects.link(c); c.parent = root
print('LOOM1 tris', t1, t2, sum(len(p.vertices) - 2 for p in me.polygons))
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

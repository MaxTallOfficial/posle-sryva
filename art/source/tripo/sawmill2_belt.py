"""Лесопилка 2: ремень от мотора к шкиву ленты и кабель к едущему порталу.

Замеры (in.glb после Smart Mesh, длина 4,2 м): портал x 0,8–1,35; моторы на верхней площадке, оси вдоль x,
центры (y 0,12 и 0,43; z 1,66), торец x 1,10. Шкивы ленты в кожухах x 1,22–1,30: правый центр (y 0,80; z 0,89),
левый (y −0,20; z 0,90). Нижняя ветвь ленты z 0,74–0,80, верх зажимов бревна z 0,58 — зажимы уже ниже ленты,
не трогаю. Стойки навеса (x 1,95; y ±0,94).
Ремень — в плоскости x 1,36 снаружи кожуха: шкивок на валу мотора r 0,055, шкив на оси ленты r 0,11.
Кабель — со стойки навеса (коробка на внутренней грани) петлёй с провисом до 1,08 м к заднему мотору,
запас на ход портала вдоль рельсов.
brun.sh sawmill2_belt.py IN.glb OUT.glb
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

def disk(cx, y, z, r, x0, x1, mi, n=24):
    tube([Vector((x0, y, z)), Vector((x1, y, z))], r, n, mi)

def hull(pts):
    pts = sorted(set(pts)); 
    def cr(o, a_, b): return (a_[0]-o[0])*(b[1]-o[1]) - (a_[1]-o[1])*(b[0]-o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]

XB = 1.36
M1, R1 = (0.43, 1.66), 0.055     # вал мотора
P1, R2 = (0.80, 0.89), 0.11      # ось правого шкива ленты
MATS = [mat('belt_rubber', (0.05, 0.05, 0.05), 0.0, 0.8), mat('steel_sheave', (0.45, 0.45, 0.47), 0.85, 0.35),
        mat('cable_black', (0.03, 0.03, 0.03), 0.0, 0.6), mat('junction_box', (0.28, 0.33, 0.27), 0.3, 0.6)]

# вал мотора наружу, шкивок; шкив на оси ленты с ребордами
tube([Vector((1.08, *M1)), Vector((XB + 0.035, *M1))], 0.022, 12, 1)
disk(0, *M1, R1, XB - 0.03, XB + 0.03, 1)
tube([Vector((1.29, *P1)), Vector((XB + 0.04, *P1))], 0.035, 12, 1)
disk(0, *P1, R2, XB - 0.03, XB + 0.03, 1)
disk(0, *P1, R2 + 0.018, XB - 0.034, XB - 0.022, 1); disk(0, *P1, R2 + 0.018, XB + 0.022, XB + 0.034, 1)
rb = 0.014
pts = []
for (cy, cz), r in ((M1, R1 + rb), (P1, R2 + rb)):
    for k in range(48):
        t = 2 * math.pi * k / 48; pts.append((round(cy + r * math.cos(t), 5), round(cz + r * math.sin(t), 5)))
loop = [Vector((XB, y, z)) for y, z in hull(pts)]
# равномерно по длине
seg = []
for i in range(len(loop)):
    p, q = loop[i], loop[(i + 1) % len(loop)]; n = max(1, int((q - p).length / 0.03))
    seg += [p.lerp(q, j / n) for j in range(n)]
seg.append(seg[0])
tube(seg, rb, 6, 0, caps=False)

me = bpy.data.meshes.new('drive_belt'); bm.to_mesh(me); bm.free()
for m in MATS[:2]: me.materials.append(m)
o = bpy.data.objects.new('drive_belt', me); bpy.context.scene.collection.objects.link(o); o.parent = root

# кабель: коробка на стойке навеса, петля с провисом, ввод в задний мотор
bm = bmesh.new()
box((1.82, -0.92, 1.38), (1.89, -0.80, 1.54), 1)
path = catmull([(1.82, -0.86, 1.42), (1.74, -0.80, 1.26), (1.58, -0.62, 1.08), (1.42, -0.42, 1.20),
                (1.27, -0.16, 1.52), (1.14, 0.02, 1.66), (1.10, 0.10, 1.68)], 8)
tube([Vector(p) for p in path], 0.016, 8, 0)
me = bpy.data.meshes.new('power_cable'); bm.to_mesh(me); bm.free()
me.materials.append(MATS[2]); me.materials.append(MATS[3])
c = bpy.data.objects.new('power_cable', me); bpy.context.scene.collection.objects.link(c); c.parent = root
print('SAW2 tris', sum(len(p.vertices) - 2 for p in o.data.polygons), sum(len(p.vertices) - 2 for p in c.data.polygons))
for ob_ in bpy.data.objects: ob_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

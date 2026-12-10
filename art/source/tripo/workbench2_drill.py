"""Верстак 2: сверлилку на 0,12 м влево (штурвал упирался в правый столб), провод от сверлилки над хомутом столба, по наружной грани столба и торцу верстака в землю.

Замеры (workbench_2.glb): сетка — россыпь кусков (1255 островов). Сверлилка: плита x 0,62–1,05, y 0,21–0,56,
z 1,17–1,37; колонна x 0,76–0,90, y 0,36–0,52; голова y −0,06…0,44, z 1,80–2,36; штурвал — диск на x 1,09,
внутренняя грань правого столба x 1,08 (столб y 0,23–0,56, железные хомуты x ≥ 1,05 на z 2,19–2,37).
Сдвигаются куски сетки целиком (с подошвой плиты, утопленной в столешницу до 1,115), если они в рамке x 0,59–1,14, y −0,08…0,58, z 1,11–2,40, кроме столба (x > 1,04 и y > 0,22).
brun.sh workbench2_drill.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = bpy.data.objects['Body']; root = ob.parent; M = ob.matrix_world; Mi = M.inverted()
DX = -0.12

def drill(c):
    if c.x > 1.04 and c.y > 0.22: return False
    return 0.59 < c.x < 1.095 and -0.08 < c.y < 0.58 and 1.11 < c.z < 2.40

def inbox(c):   # кусок целиком в объёме сверлилки со штурвалом (x до 1,14); столб (до 1,15) и стена сюда не влезают
    return 0.59 < c.x < 1.14 and -0.08 < c.y < 0.58 and 1.11 < c.z < 2.40

bm0 = bmesh.new(); bm0.from_mesh(ob.data); bm0.faces.ensure_lookup_table()
# сетка — россыпь кусков: сдвигаем кусок целиком, если он задевает рамку сверлилки и весь лежит в её объёме
seen = set(); sel = []
for f0 in bm0.faces:
    if f0.index in seen: continue
    comp = []; st = [f0]; seen.add(f0.index)
    while st:
        f = st.pop(); comp.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); st.append(g)
    W = [M @ v.co for f in comp for v in f.verts]
    if any(drill(M @ f.calc_center_median()) for f in comp) and all(inbox(c) for c in W): sel += comp
vs = {v for f in sel for v in f.verts}
d = Mi.to_3x3() @ Vector((DX, 0, 0))
for v in vs: v.co += d
print('drill faces', len(sel), 'verts', len(vs))
bm0.to_mesh(ob.data); bm0.free()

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
# провод: с головы сверлилки над хомутом столба, вниз по наружной грани, по столешнице к торцу и в землю
path = catmull([(0.80, 0.42, 2.30), (0.98, 0.45, 2.43), (1.24, 0.45, 2.45), (1.40, 0.45, 2.36), (1.40, 0.45, 1.40),
                (1.41, 0.45, 1.195), (1.49, 0.45, 1.19), (1.525, 0.45, 1.12), (1.53, 0.45, 0.40), (1.56, 0.48, 0.06),
                (1.56, 0.48, -0.06)], 8)
tube([Vector(p) for p in path], 0.013, 8, 0)
tube([Vector((1.56, 0.48, -0.01)), Vector((1.56, 0.48, 0.025))], 0.04, 12, 1)
me = bpy.data.meshes.new('power_cable'); bm.to_mesh(me); bm.free()
for m in MATS: me.materials.append(m)
c = bpy.data.objects.new('power_cable', me); bpy.context.scene.collection.objects.link(c); c.parent = root
print('WB2 cable tris', sum(len(p.vertices) - 2 for p in me.polygons))
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

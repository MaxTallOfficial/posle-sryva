"""res_pile_logs — приёмка 2026-12-14: стопка сгенерированных брёвен (дыры, брёвна вдвое длиннее) заменена семью
копиями принятого чурбака pickup_log_birch (0,65 x 0,5 м): 4 снизу, 3 сверху в ложбинах, торцы вперёд-назад,
у каждой свой поворот вокруг оси. Чурбак пересобран лёгким (280 треугольников,
ровная развёртка), цвет запечён с принятой модели, атлас 1024.
art/source/lib/brun.sh art/source/tripo/res_pile_logs_fix.py"""
import bpy, bmesh, sys, os, math
from mathutils import Matrix
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N

KEY, SRC = 'res_pile_logs', 'pickup_log_birch'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=N.local(f'{N.ROOT}/export/{SRC}.glb'))
bpy.context.view_layer.update()
log = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
log.data.transform(log.matrix_world); log.parent = None; log.matrix_world = Matrix()
for o in [o for o in bpy.context.scene.objects if o != log]:
    bpy.data.objects.remove(o)

# чурбак по габариту — в начало координат, ось по X
co = [v.co for v in log.data.vertices]
mid = [(max(c[i] for c in co) + min(c[i] for c in co)) / 2 for i in range(3)]
log.data.transform(Matrix.Translation([-v for v in mid]))

# лёгкий чурбак с ровной развёрткой: кора — полоса сверху, два торца — круги снизу; цвет запекается с принятого
S, L = 20, 0.325
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
ring = lambda x, r: [bm.verts.new((x, r * math.cos(k * math.tau / S), r * math.sin(k * math.tau / S))) for k in range(S)]
XS = [-0.305, -0.15, 0.0, 0.15, 0.305]
bark = [ring(x, 0.247) for x in XS]
ends = [[bm.verts.new((sg * L, 0, 0)), ring(sg * L, 0.214), bark[0 if sg < 0 else -1]] for sg in (-1, 1)]


def face(vs, us):
    f = bm.faces.new(vs); f.smooth = True
    for l, u in zip(f.loops, us):
        l[uv].uv = u


for i in range(len(XS) - 1):
    for k in range(S):
        j = (k + 1) % S
        u = lambda ii, kk: (0.005 + 0.99 * kk / S, 0.42 + 0.575 * ii / (len(XS) - 1))
        face((bark[i][k], bark[i][j], bark[i + 1][j], bark[i + 1][k]), (u(i, k), u(i, k + 1), u(i + 1, k + 1), u(i + 1, k)))
for n, (c, inner, outer) in enumerate(ends):
    U = lambda k, r: (0.2 + 0.4 * n + r * math.cos(k * math.tau / S) * (1 if n else -1), 0.205 + r * math.sin(k * math.tau / S))
    for k in range(S):
        j = (k + 1) % S
        face((c, inner[k], inner[j]), (U(0, 0), U(k, 0.165), U(k + 1, 0.165)))
        face((inner[k], outer[k], outer[j], inner[j]), (U(k, 0.165), U(k, 0.195), U(k + 1, 0.195), U(k + 1, 0.165)))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
me = bpy.data.meshes.new('low'); bm.to_mesh(me); bm.free()
low = bpy.data.objects.new('low', me); bpy.context.scene.collection.objects.link(low)

img = bpy.data.images.new(f'{KEY}_basecolor', 1024, 1024)
hm = log.data.materials[0]; nt = hm.node_tree
tex = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeTexImage')
em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(tex.outputs['Color'], em.inputs['Color'])
nt.links.new(em.outputs[0], next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial').inputs['Surface'])
mat = bpy.data.materials.new(KEY); mat.use_nodes = True; mat.use_backface_culling = True
nt = mat.node_tree
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
bsdf = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
bsdf.inputs['Roughness'].default_value = 0.8
nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
me.materials.append(mat)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
bpy.ops.object.select_all(action='DESELECT')
log.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=0.05, max_ray_distance=0.12, margin=6)
img.pack()
bpy.data.objects.remove(log)
log = low

R, DZ = 0.25, 0.25 * math.sqrt(3)
PLACE = [(x, R, roll, flip) for x, roll, flip in ((-0.75, 0, 0), (-0.25, 40, 1), (0.25, -35, 0), (0.75, 20, 1))] + \
        [(x, R + DZ, roll, flip) for x, roll, flip in ((-0.5, -20, 0), (0.0, 30, 1), (0.5, -45, 1))]
logs = []
for x, z, roll, flip in PLACE:
    me = log.data.copy()
    me.transform(Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.radians(90 + 180 * flip), 4, 'Z')
                 @ Matrix.Rotation(math.radians(roll), 4, 'X'))
    o = bpy.data.objects.new('log', me); bpy.context.scene.collection.objects.link(o); logs.append(o)
bpy.data.objects.remove(log)
bpy.ops.object.select_all(action='DESELECT')
for o in logs:
    o.select_set(True)
bpy.context.view_layer.objects.active = logs[0]
bpy.ops.object.join()
body = logs[0]; body.name = body.data.name = 'Body'
low = min(v.co.z for v in body.data.vertices)
body.data.transform(Matrix.Translation((0, 0, -low)))
root = bpy.data.objects.new(KEY, None); bpy.context.scene.collection.objects.link(root)
body.parent = root
N.save(KEY)

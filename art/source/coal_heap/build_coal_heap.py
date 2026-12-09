"""Куча угля у вагранки — собрана в Blender по картинке art/concept/tripo/coal_heap/concept.png
(замечание пользователя 2026-12-09: у модели Tripo «между углем какие-то обтекаемые текстуры и много дырок»;
затем «Доделывай уголь, чтобы был как на картинке»). Модель Tripo (raw.glb) слепила куски в ком, а в её развёртке грани
лежали друг на друге — видимый кусок брал тёмный цвет щели, это и были «дыры».
art/source/lib/brun.sh art/source/coal_heap/build_coal_heap.py
Куски — бруски с фасками (как на картинке: «кирпичики» со срезанными углами), в три яруса; фактура запекается в Cycles:
тёмный сланцевый уголь, фаски светлее и холоднее, лёгкое зерно, щели в тени. Длина 0,9 м, как у прежней модели; масштаб равномерный."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler
T = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo/coal_heap')
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bm = bmesh.new(); chamfer = bm.faces.layers.int.new('chamfer')

def lump(c, yaw, tilt, lean=Matrix()):
    l, w, h = random.uniform(.15, .185), random.uniform(.12, .14), random.uniform(.11, .13)
    t = bmesh.new(); bmesh.ops.create_cube(t, size=1)
    for v in t.verts: v.co = Vector((v.co.x * l, v.co.y * w, v.co.z * h))
    big = set(t.faces)
    bmesh.ops.bevel(t, geom=list(t.edges) + list(t.verts), offset=random.uniform(.022, .03), segments=1, affect='EDGES')
    for v in t.verts: v.co += Vector([random.uniform(-.006, .006) for _ in range(3)])
    m = Matrix.Translation(c) @ lean @ Euler((tilt[0], tilt[1], yaw)).to_matrix().to_4x4()
    for v in t.verts: v.co = m @ v.co
    n0 = len(bm.faces); vmap = {}
    for v in t.verts: vmap[v] = bm.verts.new(v.co)
    for f in t.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts]); nf[chamfer] = 0 if f in big else 1
    t.free()

def ring(n, r, z, lean, jitter=.02):
    """Кольцо кусков; lean — наклон наружу (на склоне кучи куски смотрят верхом от центра, как на картинке)."""
    for i in range(n):
        a = 2 * math.pi * i / n + random.uniform(-.12, .12)
        rad = Vector((math.cos(a), math.sin(a), 0))
        c = Vector((rad.x * r * 1.2, rad.y * r * .95, z)) + Vector((random.uniform(-jitter, jitter), random.uniform(-jitter, jitter), random.uniform(-.01, .01)))
        yaw = a + math.pi / 2 + random.uniform(-.6, .6)
        lump(c, yaw, (random.uniform(-.12, .12), random.uniform(-.12, .12)), Matrix.Rotation(lean + random.uniform(-.15, .15), 4, Vector((-rad.y, rad.x, 0))))

# ярусы: низ — внешнее кольцо и середина, выше — кольца уже и круче, на макушке два куска
ring(14, .34, .06, .35); ring(6, .19, .08, .2)  # середина низа закрыта верхними ярусами — там кусков не нужно
ring(11, .27, .19, .45); ring(5, .12, .21, .25)
ring(7, .16, .32, .45); ring(3, .05, .35, .15)
lump(Vector((.02, -.01, .44)), 1.1, (.12, .05))
me = bpy.data.meshes.new('Body'); bm.normal_update(); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = False
ob = bpy.data.objects.new('Body', me); sc.collection.objects.link(ob)
# размер и посадка на землю
bpy.context.view_layer.update()
P = [v.co for v in me.vertices]; lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
k = .9 / (hi.x - lo.x)  # равномерно: куски не сплющиваются
me.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
# развёртка
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(30), island_margin=0.006); bpy.ops.object.mode_set(mode='OBJECT')
# материал и запекание
img = bpy.data.images.new('coal_heap_color', 1024, 1024)
mat = bpy.data.materials.new('coal'); mat.use_nodes = True; nt = mat.node_tree; me.materials.append(mat)
bsdf = nt.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = .7
N = nt.nodes.new; L = nt.links.new
at = N('ShaderNodeAttribute'); at.attribute_name = 'chamfer'; at.attribute_type = 'GEOMETRY'
geo = N('ShaderNodeNewGeometry'); sep = N('ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sep.inputs['Vector'])
up = N('ShaderNodeMapRange'); up.inputs['From Min'].default_value = -.3; L(sep.outputs['Z'], up.inputs['Value'])
base = N('ShaderNodeMix'); base.data_type = 'RGBA'; base.inputs['A'].default_value = (.022, .022, .027, 1); base.inputs['B'].default_value = (.05, .051, .062, 1)
L(up.outputs['Result'], base.inputs['Factor'])
fac = N('ShaderNodeMix'); fac.data_type = 'RGBA'; fac.inputs['B'].default_value = (.12, .125, .15, 1)
L(at.outputs['Fac'], fac.inputs['Factor']); L(base.outputs['Result'], fac.inputs['A'])
nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 35; nz.inputs['Detail'].default_value = 6
gr = N('ShaderNodeMix'); gr.data_type = 'RGBA'; gr.blend_type = 'OVERLAY'; gr.inputs['Factor'].default_value = .45
L(fac.outputs['Result'], gr.inputs['A']); L(nz.outputs['Color'], gr.inputs['B'])
ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .08; ao.samples = 32
rp = N('ShaderNodeValToRGB'); e0, e1 = rp.color_ramp.elements; e0.position, e0.color = .3, (.25, .25, .27, 1); e1.position = .9
L(ao.outputs['AO'], rp.inputs['Fac'])
mul = N('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
L(gr.outputs['Result'], mul.inputs['A']); L(rp.outputs['Color'], mul.inputs['B'])
em = N('ShaderNodeEmission'); L(mul.outputs['Result'], em.inputs['Color'])
out = nt.nodes['Material Output']; L(em.outputs['Emission'], out.inputs['Surface'])
tn = N('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.device = 'CPU'
bpy.ops.object.bake(type='EMIT', margin=6)
for n in (at, geo, sep, up, base, fac, nz, gr, ao, rp, mul, em): nt.nodes.remove(n)
L(tn.outputs['Color'], bsdf.inputs['Base Color']); L(bsdf.outputs['BSDF'], out.inputs['Surface']); img.pack()
me.attributes.remove(me.attributes['chamfer'])
root = bpy.data.objects.new('coal_heap', None); sc.collection.objects.link(root); ob.parent = root
bpy.ops.export_scene.gltf(filepath=T + '/coal_heap.glb', export_format='GLB', export_yup=True, export_image_format='AUTO')
me.calc_loop_triangles(); P = [v.co for v in me.vertices]; print('BUILT lumps', len(me.polygons) // 26, 'tris', len(me.loop_triangles), 'size', [round(max(p[i] for p in P) - min(p[i] for p in P), 3) for i in range(3)])

"""Ткацкий станок 2: правки по fix_ru записи loom_2 (механика согласована с пользователем 2026-12-09).
art/source/lib/brun.sh art/source/tripo/loom2_fix.py ВХОД(raw.glb) ВЫХОД(loom_2.glb)

1. Поворот −90° (перед станка в −Y), глубина 3,0 м: площадка 3 × 3 м, высота ~2,4 м.
2. Ремизки: на картинке обе рамы (передняя и задняя) разрезаны пополам с зазором 8 см посередине.
   Внутренние стойки половинок сняты, зазор закрыт копией соседнего куска рам с нитями — две рамы во всю ширину.
3. Средний вал опущен на 0,25 м: ось на уровне масла, вал наполовину в масле.
4. Провод мотора — тёмный кабель от мотора вниз в помост (Каталог 1.2, правило 6).
5. Подвижные узлы отдельными мешами: `heddles` (ремизки), `rollers` (3 вала ванны). Батан на модели не выделен.
"""
import bpy, bmesh, sys, math
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
ob.data.transform(ob.matrix_world); ob.parent = None; ob.matrix_world = Matrix()
P = [v.co for v in ob.data.vertices]
lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
k = 3.0 / (hi.x - lo.x)
ob.data.transform(Matrix.Rotation(math.radians(-90), 4, 'Z') @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
for o in list(bpy.context.scene.objects):
    if o is not ob: bpy.data.objects.remove(o)

bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active
NL = bm.faces.layers.int.new('node')  # метка узла; слой заводится до всех списков граней, иначе ссылки на грани слетают
def inbox(f, x, y, z):
    c = f.calc_center_median()
    return x[0] < c.x < x[1] and y[0] < c.y < y[1] and z[0] < c.z < z[1]
HY, HZ = (-0.68, -0.49), (0.76, 1.27)          # обе ремизки по глубине и высоте

# 2. ремизки во всю ширину
gap = [f for f in bm.faces if inbox(f, (-0.305, -0.195), HY, HZ)]
bmesh.ops.delete(bm, geom=gap, context='FACES')
src = [f for f in bm.faces if inbox(f, (-0.52, -0.405), HY, HZ)]
d = Vector((0.215, 0, 0)); vmap = {}
for f in src:
    for v in f.verts:
        if v not in vmap: vmap[v] = bm.verts.new(v.co + d)
for f in src:
    g = bm.faces.new([vmap[v] for v in f.verts]); g.material_index = f.material_index; g.smooth = f.smooth
    for lo_, ln in zip(f.loops, g.loops): ln[uvl].uv = lo_[uvl].uv
print('HEDDLES gap removed', len(gap), 'patched', len(src))

# 3. валы: тела без торцов в боковых щеках (|x| < 0.86), выше масла (масло ~0.87)
def roller(yc):
    return [f for f in bm.faces if inbox(f, (-0.86, 0.86), (yc - 0.1, yc + 0.1), (0.90, 1.32))]
R = {yc: roller(yc) for yc in (1.01, 0.74, 0.48)}
mid = R[0.74]
res = bmesh.ops.split(bm, geom=mid)
mid = R[0.74] = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
mv = {v for f in mid for v in f.verts}
for v in mv: v.co.z -= 0.25
print('ROLLER mid moved', len(mid), 'faces, z now', round(min(v.co.z for v in mv), 3), round(max(v.co.z for v in mv), 3))

# 5. узлы: метка граней в атрибуте node (1 — ремизки, 2 — валы), потом отделение
for f in bm.faces:
    if inbox(f, (-0.82, 0.27), HY, HZ): f[NL] = 1
for fs in R.values():
    for f in fs:
        if f.is_valid: f[NL] = 2
bm.to_mesh(ob.data); ob.data.update(); bm.free()
def split_off(val, name):
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    at = ob.data.attributes['node'].data
    for v in ob.data.vertices: v.select = False
    for e in ob.data.edges: e.select = False
    for p in ob.data.polygons:
        p.select = at[p.index].value == val
        if p.select:
            for i in p.vertices: ob.data.vertices[i].select = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
    bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    new = [o for o in bpy.context.selected_objects if o is not ob][0]; new.name = name; new.data.name = name
    new.select_set(False)
    return new
nh = split_off(1, 'heddles'); nr = split_off(2, 'rollers')
for o in (ob, nh, nr): o.data.attributes.remove(o.data.attributes['node'])
for o in (nh, nr):   # точка поворота — центр узла
    c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
    o.data.transform(Matrix.Translation(-c)); o.location = c
print('NODES heddles', len(nh.data.polygons), 'rollers', len(nr.data.polygons))

# 4. провод мотора в помост
cu = bpy.data.curves.new('cable', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.013; cu.bevel_resolution = 2
sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
for bp, (co, hl, hr) in zip(sp.bezier_points, (
        ((1.00, -0.30, 0.74), (1.00, -0.40, 0.80), (1.02, -0.22, 0.66)),
        ((1.10, -0.12, 0.42), (1.09, -0.16, 0.54), (1.11, -0.08, 0.30)),
        ((1.12, -0.06, 0.09), (1.12, -0.07, 0.16), (1.12, -0.05, 0.02)))):
    bp.co, bp.handle_left, bp.handle_right = co, hl, hr
cab = bpy.data.objects.new('cable', cu); bpy.context.scene.collection.objects.link(cab)
mat = bpy.data.materials.new('cable_rubber'); bs = mat.node_tree.nodes.get('Principled BSDF') or [n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
bs.inputs['Base Color'].default_value = (0.035, 0.033, 0.03, 1); bs.inputs['Roughness'].default_value = 0.7
bpy.ops.object.select_all(action='DESELECT'); cab.select_set(True); bpy.context.view_layer.objects.active = cab
bpy.ops.object.convert(target='MESH'); cab.data.materials.append(mat)

root = bpy.data.objects.new('loom_2', None); bpy.context.scene.collection.objects.link(root)
ob.name = 'Body'
for o in (ob, nh, nr, cab): o.parent = root
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
V = [o.matrix_world @ v.co for o in (ob, nh, nr, cab) for v in o.data.vertices]
print('EXPORTED', a[1], 'size', [round(max(p[i] for p in V) - min(p[i] for p in V), 2) for i in range(3)],
      'tris', sum(len(p.vertices) - 2 for o in (ob, nh, nr, cab) for p in o.data.polygons))

"""Верстак 5: медная клетка Фарадея в правом переднем углу (Каталог 2.2, строка 5; запись workbench_5 — NEW cage, IMPROVED table).
art/source/lib/brun.sh art/source/tripo/workbench5_cage.py ВХОД ВЫХОД
ВХОД — результат workbench5_side.py (верстак без клетки, стол во всю ширину). Перед −y, x от −1,5 до 1,5.

1. Правая треть стола снята: стол кончается после второго ящика (x 0,31). Будка, стойка, щит и правый столб не тронуты.
2. Правый торец стола с ножкой (x 0,92–1,27) перенесён к новому краю (сдвиг −0,63), стол — две трети ширины.
3. Тиски сдвинуты вместе с углом (−0,63) и стали отдельным узлом `vise` (точка поворота — центр тисков).
4. На освободившейся земле — клетка Фарадея: толстая медная рама, сетка из медной проволоки на четырёх боках и крыше,
   дверца на переднем боку с петлями слева и ручкой справа. Куб ~0,8 м — сколько помещается на площадке 3 × 2,5 м.
5. Точки: `fx_arc` — центр клетки (голубая дуга при крафте ЭМИ), `cage_door` — петля дверцы.
"""
import bpy, bmesh, sys
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
root = [o for o in bpy.context.scene.objects if o.type == 'EMPTY' and o.parent is None][0]
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
ob.data.transform(ob.matrix_world); ob.parent = None; ob.matrix_world = Matrix()
for o in list(bpy.context.scene.objects):
    if o is not ob: bpy.data.objects.remove(o)
DX = -0.63
X_CUT, END = 0.31, (0.92, 1.27)
def post(c): return c.x > 1.25 and c.y > -0.35            # правый передний столб будки
def table(c): return c.y < -0.12 and c.z < 0.80 and not post(c)
def vise(c): return c.y < -0.25 and 0.78 <= c.z < 1.25 and c.x > 0.55   # выше — край крыши

bm = bmesh.new(); bm.from_mesh(ob.data)
VL = bm.faces.layers.int.new('vise')  # слой — до всех списков граней, иначе ссылки слетают
cen = {f: f.calc_center_median() for f in bm.faces}
end_f = [f for f in bm.faces if table(cen[f]) and END[0] < cen[f].x < END[1]]
vise_f = [f for f in bm.faces if vise(cen[f])]
cut_f = [f for f in bm.faces if table(cen[f]) and cen[f].x > X_CUT]
# торец: копия со сдвигом
r = bmesh.ops.duplicate(bm, geom=end_f)
bmesh.ops.translate(bm, verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(DX, 0, 0))
# тиски: копия со сдвигом, потом отдельным мешем
r = bmesh.ops.duplicate(bm, geom=vise_f)
vise_new = [e for e in r['geom'] if isinstance(e, bmesh.types.BMFace)]
bmesh.ops.translate(bm, verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(DX, 0, 0))
bmesh.ops.delete(bm, geom=list(set(cut_f) | set(vise_f)), context='FACES')
for f in vise_new: f[VL] = 1
bm.to_mesh(ob.data); bm.free()

# тиски — отдельный объект
bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='OBJECT')
attr = ob.data.attributes['vise'].data
for p in ob.data.polygons: p.select = attr[p.index].value == 1
for v in ob.data.vertices: v.select = False
for p in ob.data.polygons:
    if p.select:
        for i in p.vertices: ob.data.vertices[i].select = True
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
vs, ob = sorted([o for o in bpy.context.scene.objects if o.type == 'MESH'], key=lambda o: len(o.data.polygons))  # тиски — меньший кусок
P = [v.co for v in vs.data.vertices]; c = sum(P, Vector()) / len(P)
vs.data.transform(Matrix.Translation(-c)); vs.location = c; vs.name = vs.data.name = 'vise'
for o in (ob, vs):
    if 'vise' in o.data.attributes: o.data.attributes.remove(o.data.attributes['vise'])

# клетка Фарадея
X0, X1, Y0, Y1, Z1 = 0.66, 1.46, -1.20, -0.40, 0.80
def mat(name, rgb, metal, rough):
    m = bpy.data.materials.new(name); b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    return m
M_FRAME = mat('copper_frame', (0.36, 0.12, 0.04), 0.6, 0.35)
M_WIRE = mat('copper_mesh', (0.80, 0.36, 0.13), 0.6, 0.3)
cb = bmesh.new()
def bar(p, q, w, mi):
    """брусок квадратного сечения w от p до q (по одной оси)"""
    p, q = Vector(p), Vector(q); lo = Vector([min(p[i], q[i]) - w / 2 for i in range(3)]); hi = Vector([max(p[i], q[i]) + w / 2 for i in range(3)])
    r = bmesh.ops.create_cube(cb, size=1)
    vv = r['verts']; bmesh.ops.scale(cb, vec=hi - lo, verts=vv); bmesh.ops.translate(cb, vec=(lo + hi) / 2, verts=vv)
    for f in {f for v in vv for f in v.link_faces}: f.material_index = mi
W, T = 0.055, 0.012                           # рама, проволока
# рама: 12 рёбер
for y in (Y0, Y1):
    for z in (W / 2, Z1 - W / 2): bar((X0, y, z), (X1, y, z), W, 0)
    for x in (X0, X1): bar((x, y, W / 2), (x, y, Z1 - W / 2), W, 0)
for x in (X0, X1):
    for z in (W / 2, Z1 - W / 2): bar((x, Y0, z), (x, Y1, z), W, 0)
# сетка: шаг ~0,1, проволока чуть внутри рамы
def grid(axis, val, a0, a1, b0, b1, ai, bi, step=0.1):
    n = max(2, round((a1 - a0) / step)); m = max(2, round((b1 - b0) / step))
    for i in range(1, n):
        p = [0, 0, 0]; q = [0, 0, 0]; p[axis] = q[axis] = val; p[ai] = q[ai] = a0 + (a1 - a0) * i / n; p[bi] = b0; q[bi] = b1; bar(p, q, T, 1)
    for j in range(1, m):
        p = [0, 0, 0]; q = [0, 0, 0]; p[axis] = q[axis] = val; p[bi] = q[bi] = b0 + (b1 - b0) * j / m; p[ai] = a0; q[ai] = a1; bar(p, q, T, 1)
grid(0, X1, Y0, Y1, 0, Z1, 1, 2); grid(0, X0, Y0, Y1, 0, Z1, 1, 2)            # бока
grid(1, Y1, X0, X1, 0, Z1, 0, 2)                                              # зад
grid(2, Z1 - 0.01, X0, X1, Y0, Y1, 0, 1)                                      # крыша
# перед: сетка по краям, посередине дверца в своей раме
DX0, DX1, DZ0, DZ1 = X0 + 0.12, X1 - 0.12, 0.10, Z1 - 0.10
yd = Y0 - 0.005
grid(1, Y0, X0, DX0 - 0.03, 0, Z1, 0, 2); grid(1, Y0, DX1 + 0.03, X1, 0, Z1, 0, 2)
grid(1, Y0, DX0, DX1, 0, DZ0 - 0.03, 0, 2, 0.06); grid(1, Y0, DX0, DX1, DZ1 + 0.03, Z1, 0, 2, 0.06)
for z in (DZ0, DZ1): bar((DX0, yd, z), (DX1, yd, z), 0.035, 0)
for x in (DX0, DX1): bar((x, yd, DZ0), (x, yd, DZ1), 0.035, 0)
grid(1, yd, DX0, DX1, DZ0, DZ1, 0, 2)
for z in (DZ0 + 0.1, DZ1 - 0.1): bar((DX0 - 0.03, yd - 0.01, z - 0.04), (DX0 - 0.03, yd - 0.01, z + 0.04), 0.04, 0)   # петли
bar((DX1 - 0.04, yd - 0.05, (DZ0 + DZ1) / 2 - 0.08), (DX1 - 0.04, yd - 0.05, (DZ0 + DZ1) / 2 + 0.08), 0.025, 0)       # ручка
for dz in (-0.08, 0.08): bar((DX1 - 0.04, yd - 0.05, (DZ0 + DZ1) / 2 + dz), (DX1 - 0.04, yd, (DZ0 + DZ1) / 2 + dz), 0.02, 0)
cm = bpy.data.meshes.new('cage'); cb.to_mesh(cm); cb.free()
cage = bpy.data.objects.new('cage', cm); bpy.context.scene.collection.objects.link(cage)
cm.materials.append(M_FRAME); cm.materials.append(M_WIRE)
for p in cm.polygons: p.use_smooth = False

root = bpy.data.objects.new('workbench_5', None); bpy.context.scene.collection.objects.link(root)
for o in (ob, vs, cage): o.parent = root
ob.name = ob.data.name = 'Body'
for name, loc in (('fx_arc', ((X0 + X1) / 2, (Y0 + Y1) / 2, Z1 / 2)), ('cage_door', (DX0 - 0.03, yd - 0.01, (DZ0 + DZ1) / 2))):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = loc
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
print('WB5CAGE tris body', tri(ob), 'vise', tri(vs), 'cage', tri(cage), 'total', tri(ob) + tri(vs) + tri(cage), 'vise at', [round(v, 2) for v in vs.location])

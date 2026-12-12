"""Тиски новых верстаков 0 и 1 — узлы, которые двигает game/src/workbench.ts (зовёт export_stations.py).

vise_jaw — передняя губка (едет по −Y Blender = +Z glTF), vise_screw (дочерний) — маховик с рукоятью, ось вдоль Y
через начало координат узла; workpiece (только ур. 1) — заготовка в губках. Губка и винт отрезаны от слитой сетки
Tripo плоскостями; срезы закрыты тёмной сталью, под губкой — направляющая, чтобы при разведении не было щели."""
import bpy, bmesh
from mathutils import Matrix, Vector

# screw_y / jaw_y — плоскости реза; low — низ губки (выше столешницы); axis — ось винта (x, z);
# close — на сколько свести губку, чтобы при сдвиге 0 она держала заготовку 23 мм; jaw — начало узла губки
CFG = {
    'workbench_0': dict(screw_y=-0.922, jaw_y=-0.714, low=1.072, top=1.37, axis=(1.14, 1.197), close=0.0,
                        jaw=(1.14, -0.723, 1.054)),
    'workbench_1': dict(screw_y=-1.088, jaw_y=-0.874, low=1.040, top=1.31, axis=(1.14, 1.141), close=0.037,
                        jaw=(1.14, -0.848, 0.985), piece=(1.163, -0.8365, 1.27)),
}
X0, X1 = 0.95, 1.40


def steel(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[c ** 2.2 for c in color], 1)
    b.inputs['Roughness'].default_value = 0.7
    return m


def cut(o, y, low, high):
    """Разрез плоскостью Y=y только в окне тисков; возвращает отрезки сечения."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    faces = [f for f in bm.faces
             if all(X0 - 0.03 < v.co.x < X1 + 0.03 and v.co.y < -0.45 and low - 0.03 < v.co.z < high + 0.05 for v in f.verts)]
    geom = list({v for f in faces for v in f.verts} | {e for f in faces for e in f.edges}) + faces
    res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, y, 0), plane_no=(0, 1, 0))
    segs = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in res['geom_cut']
            if isinstance(e, bmesh.types.BMEdge) and all(low < v.co.z < high for v in e.verts)]
    bm.to_mesh(o.data)
    bm.free()
    return segs


def cap(name, segs, material, toward):
    """Заглушка по контуру сечения, лицом в сторону toward по Y."""
    bm = bmesh.new()
    for a, b in segs:
        bm.edges.new((bm.verts.new(a), bm.verts.new(b)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bmesh.ops.triangle_fill(bm, edges=bm.edges[:], use_beauty=True, use_dissolve=False)
    bm.normal_update()
    flip = [f for f in bm.faces if f.normal.y * toward < 0]
    if flip:
        bmesh.ops.reverse_faces(bm, faces=flip)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def keep(o, pick, name):
    """Копия o только с гранями pick(центр)."""
    new = o.copy()
    new.data = o.data.copy()
    new.name = name
    bpy.context.scene.collection.objects.link(new)
    drop(new, lambda c: not pick(c))
    return new


def drop(o, pick):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if pick(f.calc_center_median())], context='FACES')
    bm.to_mesh(o.data)
    bm.free()


def block(name, lo, hi, material, bevel=0.004):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=[h - l for l, h in zip(lo, hi)], verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type='OFFSET', segments=1, profile=0.5,
                        affect='EDGES')
    bmesh.ops.translate(bm, vec=[(l + h) / 2 for l, h in zip(lo, hi)], verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def merge(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    objs[0].data.name = name
    return objs[0]


def origin(o, at):
    o.data.transform(Matrix.Translation(-Vector(at)))
    o.matrix_world = Matrix.Translation(Vector(at))


def split(key, objs):
    """Добавляет в objs узлы vise_jaw, vise_screw и workpiece; тиски вырезаются из Body."""
    c = CFG.get(key)
    if not c:
        return
    body = next(o for o in objs if o.name == 'Body')
    body.data.transform(body.matrix_world)
    body.matrix_world = Matrix()
    sy, jy, low, top = c['screw_y'], c['jaw_y'], c['low'], c['top']
    ax, az = c['axis']
    neck = cut(body, sy, low, top)
    mouth = cut(body, jy, low, top)

    def is_screw(p):
        if not (X0 < p.x < X1 and p.y < sy and p.z < top):
            return False
        return p.z > low or (abs(p.x - ax) < 0.075 and p.z > 0.65 and p.y < sy - 0.012)   # рукоять ниже столешницы

    def is_jaw(p):
        return X0 < p.x < X1 and sy <= p.y < jy and low < p.z < top

    screw = keep(body, is_screw, 'vise_screw')
    jaw = keep(body, is_jaw, 'vise_jaw')
    drop(body, lambda p: is_screw(p) or is_jaw(p))

    dark = steel(f'{key}_vise_cut', (0.24, 0.22, 0.21))
    caps = [cap('cap_neck_s', neck, dark, 1), cap('cap_neck_j', neck, dark, -1),
            cap('cap_mouth_j', mouth, dark, 1), cap('cap_mouth_b', mouth, dark, -1)]
    zmid = low + 0.05
    rail = block('rail', (ax - 0.045, jy - 0.05, zmid - 0.02), (ax + 0.045, jy + 0.09, zmid + 0.02), dark)
    screw = merge([screw, caps[0]], 'vise_screw')
    jaw = merge([jaw, caps[1], caps[2], rail], 'vise_jaw')
    body = merge([body, caps[3]], 'Body')

    move = Matrix.Translation((0, c['close'], 0))
    jaw.data.transform(move)
    screw.data.transform(move)
    origin(jaw, c['jaw'])
    origin(screw, (ax, sy + c['close'], az))
    objs += [jaw, screw]

    if 'piece' in c:
        x, y, z = c['piece']
        rust = steel(f'{key}_workpiece', (0.42, 0.21, 0.11))
        bar = block('workpiece', (x - 0.032, y - 0.0115, z - 0.114), (x + 0.032, y + 0.0115, z + 0.23), rust, 0.005)
        origin(bar, c['piece'])
        objs.append(bar)
    bpy.context.view_layer.update()
    print('VISE', key, {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == 'MESH'})

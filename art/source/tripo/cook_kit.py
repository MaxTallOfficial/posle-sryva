"""Общее для поваров (worker_cook_1_fix.py, worker_cook_2_fix.py, приёмка 2026-12-14): белая эмаль на спине,
гнездо батареи по центру спины (вырезано булевой операцией, с рамкой), сборка узлов (отражение по X — половник
в правой руке робота, масштаб до 1,5 м, шарниры)."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from split_kit import node, empty, take, cap, open_loops
from station_parts import steel
from concrete_tone import _mask


def load(key):
    o = N.load(key)
    body = next(x for x in o.values() if x.type == 'MESH')
    body.data.transform(body.matrix_world); body.matrix_world = Matrix()
    return o[key], body


def paint_white(body, pick):
    """pick(центр, нормаль) — грани спины и боков: их тексели — в белую эмаль переда с прежней мелкой фактурой"""
    me = body.data
    img = next(n for n in me.materials[0].node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage').image
    W, H = img.size
    px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
    faces = [p.index for p in me.polygons if pick(p.center, p.normal)]
    core = _mask(me, faces, W, H, 0)
    rest = sorted(set(range(len(me.polygons))) - set(faces))
    area = _mask(me, faces, W, H, 4) & ~(_mask(me, rest, W, H, 0) & ~core)
    rgb = px[..., :3][area]
    lum = rgb @ np.array((0.3, 0.59, 0.11), np.float32)
    k = np.clip(1 + (lum - np.median(lum)) * 0.35, 0.86, 1.07)
    px[..., :3][area] = np.clip(np.array((214, 202, 182), np.float32) / 255 * k[:, None], 0, 1)
    img.pixels.foreach_set(px.ravel()); img.update(); img.pack()
    print('PAINT faces', len(faces))


def slot(bm, mat, cx, z, w=0.20, h=0.13, depth=0.075):
    """ниша в спине (+Y) с тёмным нутром и рамкой; возвращает (bm, материалы, точка BatterySlot)"""
    tree = BVHTree.FromBMesh(bm)
    y = max(tree.ray_cast(Vector((cx + dx, 2, z + dz)), Vector((0, -1, 0)))[0].y
            for dx in (-w / 2, 0, w / 2) for dz in (-h / 2, 0, h / 2))
    dark, rim = steel('slot_dark', (0.035, 0.032, 0.03)), steel('slot_rim', (0.42, 0.40, 0.37))
    dark.diffuse_color, rim.diffuse_color = (0.012, 0.011, 0.01, 1), (0.15, 0.13, 0.11, 1)
    me = bpy.data.meshes.new('_b'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('_b', me); bpy.context.scene.collection.objects.link(ob)
    if not me.materials:
        me.materials.append(mat)
    me.materials.append(dark); me.materials.append(rim)
    cm = bpy.data.meshes.new('_c'); c = bmesh.new()
    c.loops.layers.uv.new(me.uv_layers.active.name)
    bmesh.ops.create_cube(c, size=1, matrix=Matrix.Translation((cx, y + 0.02, z)) @ Matrix.Diagonal((w, 2 * depth, h, 1)))
    c.to_mesh(cm); c.free(); cm.materials.append(dark)
    cut = bpy.data.objects.new('_c', cm); bpy.context.scene.collection.objects.link(cut)
    mod = ob.modifiers.new('s', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cut; mod.solver = 'EXACT'
    mod.material_mode = 'TRANSFER'
    res = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = bmesh.new(); out.from_mesh(res)
    mats = [m for m in res.materials]
    di = mats.index(dark)
    for f in out.faces:
        if f.material_index == di:
            f.smooth = False
    ri = mats.index(rim) if rim in mats else len(mats)
    if ri == len(mats):
        mats.append(rim)
    t = 0.022
    for lo, hi in (((-w / 2 - t, h / 2), (w / 2 + t, h / 2 + t)), ((-w / 2 - t, -h / 2 - t), (w / 2 + t, -h / 2)),
                   ((-w / 2 - t, -h / 2), (-w / 2, h / 2)), ((w / 2, -h / 2), (w / 2 + t, h / 2))):
        g = bmesh.ops.create_cube(out, size=1, matrix=Matrix.Translation((cx + (lo[0] + hi[0]) / 2, y - 0.008, z + (lo[1] + hi[1]) / 2))
                                  @ Matrix.Diagonal((hi[0] - lo[0], 0.03, hi[1] - lo[1], 1)))
        for f in {f for v in g['verts'] for f in v.link_faces}:
            f.material_index = ri; f.smooth = False
    for o in (ob, cut):
        bpy.data.objects.remove(o)
    print('SLOT y', round(y, 3), 'mats', [m.name for m in mats])
    return out, mats, Vector((cx, y - depth * 0.6, z))


def drop(bm, pred, uv_point=None, name=''):
    """убрать грани pred(центр) и заделать дыры плоскими заплатами"""
    from split_kit import UVSource
    src = UVSource(bm) if uv_point is not None else None
    d = take(bm, lambda c, f: pred(c))
    print('DROP', name, len(d.faces)); d.free()
    cap(bm, src, uv_point, name=name)


def assemble(root, mats, key, parts, pivots, points, height=1.5, dec=('Body',), sharp=None):
    """parts: body, Arm_1, Arm_2, Hand, HeadPivot, Wheel_* (координаты до отражения); pivots — шарниры, points —
    {имя: (родитель, точка)}. Отражение по X, колёса L/R меняются местами, посадка на землю, высота height."""
    for b in parts.values():
        b.transform(Matrix.Diagonal((-1, 1, 1, 1))); bmesh.ops.reverse_faces(b, faces=b.faces[:])
    mir = lambda p: Vector((-p[0], p[1], p[2]))
    swap = {'Wheel_FL': 'Wheel_FR', 'Wheel_FR': 'Wheel_FL', 'Wheel_RL': 'Wheel_RR', 'Wheel_RR': 'Wheel_RL'}
    parts = {swap.get(n, n): b for n, b in parts.items()}
    pivots = {swap.get(n, n): mir(p) for n, p in pivots.items()}
    points = {n: (par, mir(p)) for n, (par, p) in points.items()}
    V = [v.co for b in parts.values() for v in b.verts]
    lo = Vector([min(v[i] for v in V) for i in range(3)]); hi = Vector([max(v[i] for v in V) for i in range(3)])
    k = height / (hi.z - lo.z)
    T = Matrix.Scale(k, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    for b in parts.values():
        b.transform(T)
    print('SCALE', round(k, 3), 'size', [round((hi - lo)[i] * k, 3) for i in range(3)])
    root.name = key
    body = bpy.data.objects['Body']
    body.data.materials.clear()
    for m in mats:
        body.data.materials.append(m)
    parts['body'].to_mesh(body.data); parts['body'].free()
    objs = {'body': body}
    order = ['Arm_1', 'Arm_2', 'Hand', 'HeadPivot', 'Wheel_FL', 'Wheel_FR', 'Wheel_RL', 'Wheel_RR']
    parent = {'Arm_2': 'Arm_1', 'Hand': 'Arm_2'}
    for n in order:
        objs[n] = node(parts[n], n, mats, objs[parent[n]] if n in parent else root, T @ pivots[n])
    for n, (par, p) in points.items():
        empty(n, objs[par] if par else root, T @ p)
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        used = sorted({p.material_index for p in o.data.polygons})
        keep = [o.data.materials[i] for i in used]
        idx = [used.index(p.material_index) for p in o.data.polygons]
        o.data.materials.clear()
        for m in keep:
            o.data.materials.append(m)
        o.data.polygons.foreach_set('material_index', idx)
    if sharp:                          # после резов и заплат нормали из Tripo врут: острые рёбра по углу
        for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
            a = o.data.attributes.get('custom_normal')
            if a:
                o.data.attributes.remove(a)
            b = bmesh.new(); b.from_mesh(o.data)
            for f in b.faces:
                f.smooth = True
            for e in b.edges:
                e.smooth = len(e.link_faces) != 2 or e.calc_face_angle(0) < math.radians(sharp)
            b.to_mesh(o.data); b.free()
    total = sum(N.tris(o) for o in bpy.context.scene.objects if o.type == 'MESH')
    if total > 9990:
        objs_ = [bpy.data.objects[n] for n in dec]
        ratio = 1 - (total - 9990) / sum(N.tris(o) for o in objs_)
        for o in objs_:
            o.data = o.data.copy()
            m = o.modifiers.new('d', 'DECIMATE')
            m.ratio = ratio
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=m.name)
        print('DECIMATE', total, 'ratio', round(ratio, 3), dec)
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            print('TRIS', o.name, N.tris(o))
    N.save(key)

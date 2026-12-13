"""Узлы поломки кирок и кости удилища (nodes_check 2026-12-13). Идёт после tool_pick_1_fix.py, tool_pick_stone_fix.py
и tool_rod_1_fix.py: берёт готовую модель из art/export и пишет туда же. Уже разрезанную пропускает.

- tool_pick_1: head (железо, втулка и хомут), haft_a и haft_b (топорище пополам);
- tool_pick_stone: head (острый камень), head_b (противовес), haft_a (рукоять с обмоткой), haft_b (низ рукояти);
- tool_rod_1: Body — только комель с рукоятью, дальше отрезки rod_1…rod_4 цепочкой (каждый — ребёнок прежнего,
  начало на месте бывшей пустышки), tip едет на rod_4.

art/source/lib/brun.sh art/source/tripo/tools_nodes_fix.py"""
import bpy, bmesh, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from split_kit import cut, take, cap, node, set_body, tris, check_open

EXPORT = os.path.abspath(H + '/../../export')


def load(ident):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'{EXPORT}/{ident}.glb')
    bpy.context.view_layer.update()
    return bpy.data.objects[ident], bpy.data.objects.get('Body')


def weld(o, target=0):
    """to_bm, а при target — ещё и упростить сваренную сетку до реза (рез и заплаты добавляют треугольники)"""
    bm = to_bm(o)
    if target and tris(o) > target:
        me = o.data.copy(); bm.to_mesh(me); bm.free()
        tmp = bpy.data.objects.new('tmp', me); bpy.context.scene.collection.objects.link(tmp)
        md = tmp.modifiers.new('dec', 'DECIMATE'); md.ratio = target / tris(tmp); md.use_collapse_triangulate = True
        with bpy.context.temp_override(object=tmp, active_object=tmp):
            bpy.ops.object.modifier_apply(modifier='dec')
        bm = bmesh.new(); bm.from_mesh(tmp.data); bpy.data.objects.remove(tmp)
    bm.faces.layers.int.new('cap')                     # слой заводится до реза, иначе ссылки на грани протухают
    return bm


def to_bm(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    # швы UV у кирки разошлись до полумиллиметра: сваривается только открытый край, остальная сетка не трогается
    edge = list({v for e in bm.edges if len(e.link_faces) == 1 for v in e.verts})
    bmesh.ops.remove_doubles(bm, verts=edge, dist=8e-4)
    return bm


def split(bm, co, no, sel=lambda c: True):
    cut(bm, co, no, lambda c: sel(c) and abs((c - Vector(co)).dot(Vector(no))) < 0.08)


def close(bm, name):
    """заплаты на срезах; их края острые, иначе торец заваливает нормали боков и на рукояти видно пятно"""
    new = set(cap(bm, name=name))
    lay = bm.faces.layers.int['cap']
    for f in new: f[lay] = 1
    for e in {e for f in new for e in f.edges}:
        if any(f not in new for f in e.link_faces): e.smooth = False
    check_open(name, bm)


def normals_of(o):
    """нормали исходной сетки: после реза свои у новых углов получаются случайными (пятно на рукояти)"""
    me = o.data; me.calc_loop_triangles(); M = o.matrix_world
    verts = [M @ v.co for v in me.vertices]
    tri = [tuple(t.vertices) for t in me.loop_triangles]
    nrm = [[Vector(me.corner_normals[i].vector) for i in t.loops] for t in me.loop_triangles]
    return BVHTree.FromPolygons(verts, tri), verts, tri, nrm


def renormal(o, src):
    """углы поверхности берут нормаль исходной сетки в той же точке, заплаты (острые края) — свою"""
    tree, verts, tri, nrm = src
    bpy.context.view_layer.update()
    me, M, out = o.data, o.matrix_world, []
    cap_faces = [d.value for d in me.attributes['cap'].data]
    for p in me.polygons:
        mid = M @ p.center
        for i in p.loop_indices:
            if cap_faces[p.index]: out.append(p.normal.copy()); continue
            at = (M @ me.vertices[me.loops[i].vertex_index].co).lerp(mid, 0.02)
            loc, _, k, _ = tree.find_nearest(at)
            n = barycentric_transform(loc, *[verts[v] for v in tri[k]], *nrm[k])
            out.append(n.normalized())
    me.attributes.remove(me.attributes['cap'])
    me.normals_split_custom_set(out)


def save(ident):
    bpy.context.view_layer.update()
    print('TRIS', ident, {o.name: tris(o) for o in bpy.data.objects if o.type == 'MESH'})
    for o in bpy.data.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{EXPORT}/{ident}.glb', export_format='GLB', export_yup=True,
                              export_image_format='AUTO')


def parts_out(root, body, parts):
    """parts: {имя: (bmesh, шарнир)}; Body больше нет"""
    mats, src = list(body.data.materials), normals_of(body)
    bpy.data.objects.remove(body)
    for name, (bm, pivot) in parts.items():
        close(bm, name)
        renormal(node(bm, name, mats, root, pivot), src)


def pick_1():
    root, body = load('tool_pick_1')
    if not body: return print('SKIP tool_pick_1')
    bm = weld(body, 3600)
    band = next(i for i, m in enumerate(body.data.materials) if m.name.startswith('pick_band'))
    hb = min(v.co.z for f in bm.faces if f.material_index == band for v in f.verts) - 0.042   # ниже поддырявленного стыка под хомутом
    zb = (min(v.co.z for v in bm.verts) + hb) / 2
    split(bm, (0, 0, hb), (0, 0, 1)); split(bm, (0, 0, zb), (0, 0, 1))
    head = take(bm, lambda c, f: c.z > hb)
    haft_a = take(bm, lambda c, f: c.z > zb)
    print('CUT pick_1 head', round(hb, 3), 'haft', round(zb, 3))
    parts_out(root, body, {'head': (head, (0, 0, hb)), 'haft_a': (haft_a, (0, 0, zb)), 'haft_b': (bm, (0, 0, zb))})
    save('tool_pick_1')


def pick_stone():
    root, body = load('tool_pick_stone')
    if not body: return print('SKIP tool_pick_stone')
    bm = weld(body, 2900)
    hb, yl, zc = 0.215, 0.062, 0.31                    # низ обмотки, её полуширина по Y, середина камней
    zb = (min(v.co.z for v in bm.verts) + hb) / 2
    split(bm, (0, 0, hb), (0, 0, 1))
    for s in (-1, 1): split(bm, (0, s * yl, zc), (0, 1, 0), lambda c: c.z > hb)
    split(bm, (0, 0, zb), (0, 0, 1))
    head = take(bm, lambda c, f: c.z > hb and c.y < -yl)
    head_b = take(bm, lambda c, f: c.z > hb and c.y > yl)
    haft_a = take(bm, lambda c, f: c.z > zb)
    parts_out(root, body, {'head': (head, (0, -yl, zc)), 'head_b': (head_b, (0, yl, zc)),
                           'haft_a': (haft_a, (0, 0, zb)), 'haft_b': (bm, (0, 0, zb))})
    save('tool_pick_stone')


def rod_1():
    root, body = load('tool_rod_1')
    if bpy.data.objects['rod_1'].type == 'MESH': return print('SKIP tool_rod_1')
    names = [f'rod_{k}' for k in range(1, 5)]
    joints = [bpy.data.objects[n].matrix_world.translation.copy() for n in names]
    for n in names: bpy.data.objects.remove(bpy.data.objects[n])
    bm = weld(body)
    for j in joints: split(bm, j, (0, 0, 1), lambda c: Vector((c.x - j.x, c.y - j.y)).length < 0.03)
    seg = [take(bm, lambda c, f, z=j.z: c.z > z) for j in reversed(joints)][::-1]
    mats, src = list(body.data.materials), normals_of(body)
    close(bm, 'Body'); set_body(body, bm); renormal(body, src)
    parent = root
    for name, b, j in zip(names, seg, joints):
        close(b, name)
        parent = node(b, name, mats, parent, j); renormal(parent, src)
    bpy.context.view_layer.update()
    tip = bpy.data.objects['tip']; world = tip.matrix_world.copy()
    tip.parent = parent; bpy.context.view_layer.update(); tip.matrix_world = world
    save('tool_rod_1')


pick_1(); pick_stone(); rod_1()

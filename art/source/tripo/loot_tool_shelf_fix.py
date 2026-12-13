"""Стеллаж: построен заново без косынок (их запрещает forbid), 1,2 × 0,5 × 1,8 м, фактура с concept.png; коробки box_1 (полка 0,65) и box_2 (полка 1,2) — верхняя коробка из loot_boxes.glb, отдельные узлы, прячутся после обыска.
art/source/lib/brun.sh art/source/tripo/loot_tool_shelf_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

import subprocess
root, body, mat = prep('loot_tool_shelf')
atlas = Atlas('loot_tool_shelf', {
    'post': crop('loot_tool_shelf', [(397, 140), (409, 143), (409, 500), (397, 497)], gain=0.95),
    'plate': crop('loot_tool_shelf', [(186, 190), (330, 215), (300, 232), (170, 207)]),
    'rim': np.rot90(crop('loot_tool_shelf', [(397, 140), (409, 143), (409, 500), (397, 497)], gain=1.12)),
    'rust': (0.50, 0.27, 0.12), 'rivet': (0.47, 0.42, 0.36)}, roughness=0.65)
bm = bmesh.new()
bm.loops.layers.uv.new('UVMap')
TOPS = (0.2, 0.65, 1.2, 1.74)
px, py = 0.565, 0.215
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx * px, sy * py
        add_box(bm, atlas, 'post', (x - 0.035, y - 0.035, 0.11), (x + 0.035, y + 0.035, 1.8), mi=0, bevel=0.009)
        add_box(bm, atlas, 'rust', (x - 0.035, y - 0.035, 0.0), (x + 0.035, y + 0.035, 0.115), mi=0, bevel=0.009)
        for t in TOPS:
            a, b = sorted((y + sy * 0.033, y + sy * 0.048))
            add_box(bm, atlas, 'rivet', (x - 0.017, a, t - 0.017), (x + 0.017, b, t + 0.017), mi=0, bevel=0.007)
            a, b = sorted((x + sx * 0.033, x + sx * 0.048))
            add_box(bm, atlas, 'rivet', (a, y - 0.017, t - 0.017), (b, y + 0.017, t + 0.017), mi=0, bevel=0.007)
for t in TOPS:
    add_box(bm, atlas, 'plate', (-px + 0.02, -py + 0.01, t - 0.022), (px - 0.02, py - 0.01, t), mi=0)
    for sy in (-1, 1):
        a, b = sorted((sy * (py - 0.016), sy * (py + 0.022)))
        add_box(bm, atlas, 'rim', (-px + 0.03, a, t - 0.036), (px - 0.03, b, t + 0.028), mi=0, bevel=0.007)
    for sx in (-1, 1):
        a, b = sorted((sx * (px - 0.016), sx * (px + 0.022)))
        add_box(bm, atlas, 'rim', (a, -py + 0.03, t - 0.036), (b, py - 0.03, t + 0.028), mi=0, bevel=0.007)
body.data.materials.clear()
body.data.materials.append(atlas.mat)
bm.to_mesh(body.data)
bm.free()
if 'custom_normal' in body.data.attributes:
    body.data.attributes.remove(body.data.attributes['custom_normal'])
# коробки: всё выше стыка и клапаны из loot_boxes
src = f'{ART}/export/loot_boxes.glb'
data = open(src, 'rb').read()
if data.startswith(b'version https://git-lfs'):
    data = subprocess.run(['git', '-C', os.path.dirname(src), 'lfs', 'smudge'], input=data, capture_output=True, check=True).stdout
    src = os.path.join(tempfile.mkdtemp(), 'loot_boxes.glb')
    open(src, 'wb').write(data)
old = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=src)
bpy.context.view_layer.update()
new = [o for o in bpy.data.objects if o not in old]
box = bmesh.new()
box.loops.layers.uv.new('UVMap')
mats = []
for o in [o for o in new if o.type == 'MESH']:
    tmp = bmesh.new()
    tmp.from_mesh(o.data)
    tmp.transform(o.matrix_world)
    if o.name.startswith('Body'):
        bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if f.calc_center_median().z < 0.444], context='FACES')
    base = []
    for m in o.data.materials:
        if m not in mats:
            mats.append(m)
        base.append(mats.index(m))
    for f in tmp.faces:
        f.material_index = base[f.material_index]
    add_bm(box, tmp)
    tmp.free()
for o in new:
    bpy.data.objects.remove(o)
bmesh.ops.delete(box, geom=[v for v in box.verts if not v.link_faces], context='VERTS')
lo = Vector([min(v.co[i] for v in box.verts) for i in range(3)])
hi = Vector([max(v.co[i] for v in box.verts) for i in range(3)])
box.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
# верхняя коробка из loot_boxes тяжеловата для полки: упрощаем вдвое
me = bpy.data.meshes.new('box_tmp'); box.to_mesh(me); tmp_o = bpy.data.objects.new('box_tmp', me); bpy.context.scene.collection.objects.link(tmp_o)
m = tmp_o.modifiers.new('slim', 'DECIMATE'); m.ratio = 0.4
box.free(); box = bmesh.new(); box.from_object(tmp_o, bpy.context.evaluated_depsgraph_get()); bpy.data.objects.remove(tmp_o)
size = hi - lo
for name, shelf, x, yaw, k in (('box_1', 0.65, -0.2, 7, 1.0), ('box_2', 1.2, 0.22, -9, 0.9)):
    b = box.copy()
    f = 0.36 / size.y * k
    b.transform(Matrix.Translation((x, 0, shelf)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Scale(f, 4))
    print('BOX', name, [round(v * f, 3) for v in size])
    add_part(root, mats, b, name, (x, 0, shelf))
points(root, use=(0, -0.25 - 0.6, 0), loot=(0, -0.05, 1.2))
done('loot_tool_shelf')

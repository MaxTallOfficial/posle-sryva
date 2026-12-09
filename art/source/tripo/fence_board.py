"""Забор b: две наклонные доски проросли одна в другую (замечание пользователя 2026-12-09: «две наклонённые доски друг за другом»,
«надо было ту что за первой»). Обе удаляются, на месте передней строится ровная доска — плоскость и габарит берутся
с передней грани старой, текстура — вид спереди с картинки (просьба пользователя: «Возьми с картинки просто текстуру»).
art/source/lib/brun.sh art/source/tripo/fence_board.py ВХОД ВЫХОД"""
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); sc = bpy.context.scene
ob = [o for o in sc.objects if o.type == 'MESH'][0]; M = ob.matrix_world; Mi = M.inverted(); N3 = M.to_3x3()
mat = ob.data.materials[0]; nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']; tex = bsdf.inputs['Base Color'].links[0].from_node
src = ob.copy(); src.data = ob.data.copy(); sc.collection.objects.link(src)
rail = lambda c: (0.12 < c.z < 0.28 or 0.6 < c.z < 0.81) and c.y > -0.066
bm = bmesh.new(); bm.from_mesh(ob.data); cen = lambda f: M @ f.calc_center_median()
# передняя грань передней доски: смотрит вперёд (−y), стоит впереди
front = [f for f in bm.faces if -0.18 < cen(f).x < 0.06 and 0.15 < cen(f).z < 0.82 and (N3 @ f.normal).normalized().y < -0.8
         and cen(f).y < -0.07 - 0.0 * cen(f).z and not rail(cen(f))]
pts = [M @ v.co for f in front for v in f.verts]
c = sum(pts, Vector()) / len(pts)
import numpy as np
P = np.array([p - c for p in pts]); _, _, vt = np.linalg.svd(P, full_matrices=False)
u, w, n = Vector(vt[0]), Vector(vt[1]), Vector(vt[2])
if u.z < 0: u = -u
if n.y > 0: n = -n
w = n.cross(u)
us = [(p - c).dot(u) for p in pts]; ws = [(p - c).dot(w) for p in pts]
L0, L1, W0, W1 = min(us), max(us), min(ws), max(ws)
print('FRONT faces', len(front), 'len %.3f width %.3f' % (L1 - L0, W1 - W0), 'normal', [round(x, 2) for x in n], 'up', [round(x, 2) for x in u])
old = [f for f in bm.faces if -0.185 < cen(f).x < 0.068 and cen(f).y < -0.028 and 0.02 < cen(f).z < 0.86 and not rail(cen(f))]
bmesh.ops.delete(bm, geom=old, context='FACES'); bm.to_mesh(ob.data); ob.data.update()
# новая доска
T = 0.045; bb = bmesh.new()
r = bmesh.ops.create_cube(bb, size=1)
for v in r['verts']:
    x, y, z = v.co
    v.co = c + u * ((L0 + L1) / 2 + z * (L1 - L0)) + w * ((W0 + W1) / 2 + x * (W1 - W0)) + n * (-(y + 0.5) * T)
bmesh.ops.bevel(bb, geom=list(bb.edges), offset=0.006, segments=1, affect='EDGES')
me = bpy.data.meshes.new('board'); bb.to_mesh(me); brd = bpy.data.objects.new('board', me); sc.collection.objects.link(brd)
for o in sc.objects: o.select_set(False)
bpy.context.view_layer.objects.active = brd; brd.select_set(True)
# текстура — вид спереди с картинки пользователя (front_view.png из cut_views): забор x −0,75…0,75 → 115…1931 px, z 0…0,894 → 1588…458 px
import os
img = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(a[0])), 'front_view.png')); IW, IH = img.size
uvl = me.uv_layers.new(name='UVMap').data
for poly in me.polygons:
    for li in poly.loop_indices:
        p = me.vertices[me.loops[li].vertex_index].co
        px = 115 + (p.x + 0.75) / 1.5 * (1931 - 115); py = 1588 - p.z / 0.894 * (1588 - 458)
        uvl[li].uv = (px / IW, 1 - py / IH)
# края доски на картинке — фон и заострённый верх: проекцию сжать к середине доски (по ширине 0,78, по длине 0,86)
cu = sum(d.uv.x for d in uvl) / len(uvl); cv = sum(d.uv.y for d in uvl) / len(uvl)
for d in uvl: d.uv = (cu + (d.uv.x - cu) * 0.78, cv + (d.uv.y - cv) * 0.86 - 0.006)
m2 = bpy.data.materials.new('board'); m2.use_nodes = True; me.materials.append(m2); t2 = m2.node_tree.nodes.new('ShaderNodeTexImage'); t2.image = img
b2 = m2.node_tree.nodes['Principled BSDF']; m2.node_tree.links.new(t2.outputs['Color'], b2.inputs['Base Color'])
b2.inputs['Roughness'].default_value = bsdf.inputs['Roughness'].default_value; img.pack()
bpy.data.objects.remove(src); ob.hide_render = False
for o in sc.objects: o.select_set(False)
brd.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.join()
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True); print('BOARD rebuilt, removed', len(old))

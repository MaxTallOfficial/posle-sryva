"""Забор b: две наклонные доски проросли одна в другую (замечание пользователя 2026-12-09: «две наклонённые доски друг за другом»,
«надо было ту что за первой»). Обе удаляются, на месте передней строится ровная доска — плоскость и габарит берутся
с передней грани старой, текстура — вид спереди с картинки (просьба пользователя: «Возьми с картинки просто текстуру»).
art/source/lib/brun.sh art/source/tripo/fence_board.py ИСХОДНАЯ_МОДЕЛЬ ВЫХОД — исходная из Tripo (коммит 080e7d7), рядом front_view.png"""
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
BANDS = ((0.125, 0.275), (0.605, 0.805))
PXo = tex.image.pixels[:]; TW, TH = tex.image.size; uv0 = bm.loops.layers.uv.active
def orange(f):  # проволочная петля — рыжая, её не трогать
    uu = sum(l[uv0].uv.x for l in f.loops) / len(f.loops); vv = sum(l[uv0].uv.y for l in f.loops) / len(f.loops)
    i = (int(vv * TH) % TH * TW + int(uu * TW) % TW) * 4; r, g, b = PXo[i:i + 3]; return r > g * 1.35 and r > 0.12
def shard(f):  # обрывок старой доски у жерди: центр в полосе жерди, а вершины вылезают за неё
    z = cen(f).z; bd = next((b for b in BANDS if b[0] < z < b[1]), None)
    return bd is not None and any(not (bd[0] - 0.01 < (M @ v.co).z < bd[1] + 0.01) for v in f.verts)
old = [f for f in bm.faces if -0.185 < cen(f).x < 0.068 and cen(f).y < 0.0 and 0.02 < cen(f).z < 0.86 and not orange(f)
       and ((cen(f).y < -0.028 and not rail(cen(f))) or abs((N3 @ f.normal).normalized().x) > 0.6 or shard(f)
            or not any(b[0] < cen(f).z < b[1] for b in BANDS))]  # между жердями и под ними — только доски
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
def proj(q):
    px = 115 + (q.x + 0.75) / 1.5 * (1931 - 115); py = 1588 - q.z / 0.894 * (1588 - 458)
    return Vector((px / IW, 1 - py / IH))
# бока и торцы не проецируются ребром (вышли бы полосы): каждой их точке соответствует точка на лицевой стороне
# в полоске 2 см от края — чем глубже по толщине, тем дальше внутрь
for poly in me.polygons:
    nn = poly.normal; side = abs(nn.dot(n)) < 0.6
    for li in poly.loop_indices:
        q = me.vertices[me.loops[li].vertex_index].co.copy()
        if side:
            d = min(1, max(0, (q - c).dot(-n) / T)); la, lb = (q - c).dot(u), (q - c).dot(w)
            if abs(nn.dot(w)) >= abs(nn.dot(u)): lb -= math.copysign(d * 0.02, lb - (W0 + W1) / 2)
            else: la -= math.copysign(d * 0.02, la - (L0 + L1) / 2)
            q = c + u * la + w * lb
        if nn.dot(n) < 0.95:  # всё, кроме лицевой стороны, берёт текстуру не ближе 1,5 см от края нарисованной доски
            la, lb = (q - c).dot(u), (q - c).dot(w)
            q = c + u * min(L1 - 0.015, max(L0 + 0.015, la)) + w * min(W1 - 0.015, max(W0 + 0.015, lb))
        uvl[li].uv = proj(q)
# края доски на картинке — фон и заострённый верх: проекцию сжать к середине доски (по ширине 0,78, по длине 0,86)
cu = sum(d.uv.x for d in uvl) / len(uvl); cv = sum(d.uv.y for d in uvl) / len(uvl)
for d in uvl: d.uv = (cu + (d.uv.x - cu) * 0.78, cv + (d.uv.y - cv) * 0.86 - 0.006)
# точка попала на фон картинки — сдвигать к середине доски, пока не попадёт на дерево
PX = img.pixels[:]; bgc = PX[0:3]
def isbg(x, y):
    i = (min(IH - 1, max(0, int(y * IH))) * IW + min(IW - 1, max(0, int(x * IW)))) * 4
    return sum(abs(PX[i + k] - bgc[k]) for k in range(3)) < 0.12 or sum(PX[i:i + 3]) > 1.8
moved = 0
for d in uvl:
    x, y = d.uv
    for _ in range(25):
        if not isbg(x, y): break
        x, y = cu + (x - cu) * 0.93, cv + (y - cv) * 0.93; moved += 1
    d.uv = (x, y)
print('UV moved off background', moved)
m2 = bpy.data.materials.new('board'); m2.use_nodes = True; me.materials.append(m2); t2 = m2.node_tree.nodes.new('ShaderNodeTexImage'); t2.image = img
b2 = m2.node_tree.nodes['Principled BSDF']; m2.node_tree.links.new(t2.outputs['Color'], b2.inputs['Base Color'])
b2.inputs['Roughness'].default_value = bsdf.inputs['Roughness'].default_value; img.pack()
bpy.data.objects.remove(src); ob.hide_render = False
for o in sc.objects: o.select_set(False)
brd.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.join()
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True); print('BOARD rebuilt, removed', len(old))

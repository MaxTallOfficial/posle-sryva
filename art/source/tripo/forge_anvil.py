"""Кузница: наковальня Tripo кривая — бугры, рог загнут, вглубь 0,7 м: виды не сошлись
(замечание пользователя 2026-12-09: «наковальню, сейчас её форма не соответствует»).
Старая удаляется, новая строится по силуэту с картинки (anvil_view.png — вырезка из concept.png, 1400 × 860),
текстура — проекция той же вырезки. art/source/lib/brun.sh art/source/tripo/forge_anvil.py ВХОД ВЫХОД
Силуэт — в точках вырезки 700 × 430: рог 80…235, шейка 230…268, тело 265…495, пятка 495…625, ноги 255…525; верх 165, низ 415."""
import bpy, bmesh, math, os, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); sc = bpy.context.scene
ob = [o for o in sc.objects if o.type == 'MESH'][0]; M = ob.matrix_world; Mi = M.inverted()
TOP = 0.742; X0 = -0.35; Y0 = -0.80; S = 1.33 / (625 - 80)          # пень: верх, где начинается рог, середина; метров в точке
X = lambda px: X0 + (px - 80) * S; Z = lambda py: TOP + (415 - py) * S
bm = bmesh.new(); bm.from_mesh(ob.data)
N3 = M.to_3x3()
def is_old(f):  # старая наковальня: выше пня и ниже 1,45 м (выше — крыша); у самого пня — только стенки её ног, верх пня оставить
    c = M @ f.calc_center_median(); nz = abs((N3 @ f.normal).normalized().z)
    if not (-0.42 < c.x < 1.02 and -1.32 < c.y < -0.33 and c.z < 1.45): return False
    return c.z > TOP + 0.03 or (c.z > TOP + 0.004 and nz < 0.7)
old = [f for f in bm.faces if is_old(f)]
bmesh.ops.delete(bm, geom=old, context='FACES'); bm.to_mesh(ob.data); ob.data.update()
nb = bmesh.new()
def prism(poly, half):  # профиль в точках вырезки (x, y сверху вниз), выдавить по глубине ±half
    vs = [nb.verts.new((X(px), Y0 - half, Z(py))) for px, py in poly] + [nb.verts.new((X(px), Y0 + half, Z(py))) for px, py in poly]
    n = len(poly); nb.faces.new(vs[:n][::-1]); nb.faces.new(vs[n:])
    for i in range(n): j = (i + 1) % n; nb.faces.new((vs[i], vs[j], vs[n + j], vs[n + i]))
prism([(265, 165), (495, 165), (495, 300), (265, 300)], 0.15)                       # тело с рабочей поверхностью
prism([(230, 175), (268, 172), (268, 295), (230, 290)], 0.13)                       # шейка
prism([(495, 168), (625, 170), (625, 225), (495, 300)], 0.13)                       # пятка
prism([(300, 300), (480, 300), (455, 340), (325, 340)], 0.11)                       # перехват
prism([(285, 340), (495, 340), (525, 400), (525, 415), (412, 415), (402, 382), (352, 382), (342, 415), (255, 415), (255, 400)], 0.17)  # ноги с аркой
# рог: конус от шейки к острию, ось чуть вверх
SEG = 14; base = Vector((X(232), Y0, Z(228))); tip = Vector((X(82), Y0, Z(212))); r0 = 58 * S
ring = [nb.verts.new(base + Vector((0, math.cos(t) * r0, math.sin(t) * r0 * 0.95))) for t in (2 * math.pi * k / SEG for k in range(SEG))]
tv = nb.verts.new(tip); nb.faces.new(ring)
for k in range(SEG): nb.faces.new((ring[(k + 1) % SEG], ring[k], tv))
# крышка пня: под старой наковальней в пне дыра; круг на верху пня, текстура — торец пня на вырезке (точки 225…555, 420…428 — ниже ног)
CX, CY, CR = 0.405, -0.805, 0.425; disk = [nb.verts.new((CX + math.cos(t) * CR, CY + math.sin(t) * CR, TOP + 0.003)) for t in (2 * math.pi * k / 32 for k in range(32))]
cap = nb.faces.new(disk)
bmesh.ops.recalc_face_normals(nb, faces=nb.faces[:])
if cap.normal.z < 0: cap.normal_flip()
me = bpy.data.meshes.new('anvil'); nb.to_mesh(me); anv = bpy.data.objects.new('anvil', me); sc.collection.objects.link(anv)
img = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(a[0])), 'anvil_view.png')); IW, IH = img.size
uvl = me.uv_layers.new(name='UVMap').data
for poly in me.polygons:
    nn = poly.normal
    if len(poly.vertices) == 32:  # крышка пня
        for li in poly.loop_indices:
            q = me.vertices[me.loops[li].vertex_index].co
            uvl[li].uv = ((225 + (q.x - CX + CR) / (2 * CR) * 330) / 700, 1 - (420 + (q.y - CY + CR) / (2 * CR) * 8) / 430)
        continue
    for li in poly.loop_indices:
        q = me.vertices[me.loops[li].vertex_index].co.copy()
        if abs(nn.y) < 0.8:  # верх, низ и торцы: брать полоску внутри силуэта, а не ребро
            t = min(1, abs(q.y - Y0) / 0.15); q.x -= nn.x * t * 0.035; q.z -= nn.z * t * 0.035
        px = 80 + (q.x - X0) / S; py = 415 - (q.z - TOP) / S
        uvl[li].uv = (px / 700, 1 - py / 430)
m2 = bpy.data.materials.new('anvil'); m2.use_nodes = True; me.materials.append(m2); t2 = m2.node_tree.nodes.new('ShaderNodeTexImage'); t2.image = img
b2 = m2.node_tree.nodes['Principled BSDF']; m2.node_tree.links.new(t2.outputs['Color'], b2.inputs['Base Color']); b2.inputs['Roughness'].default_value = 0.6; img.pack()
anv.matrix_world = M.copy(); me.transform(Mi)
for o in sc.objects: o.select_set(False)
anv.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.join()
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True); print('ANVIL rebuilt, removed', len(old))

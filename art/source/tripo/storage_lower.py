"""Склад: высота 3,8 → 3,2 м и двустворчатая дверь отдельными узлами door_l / door_r (art/concept/tripo/storage/blender.md).

Замеры (storage.glb после finish, фасад к −y, верх +z): камни-столбики 0…0,59 (два камня, нижний до ~0,3), низ стены 0,59,
низ свеса крыши 2,50, балка над дверью 2,69, конёк 3,83. Дверь (сиреневая) x −0,93…0,935, z 0,61…2,66, створки делятся по x 0.
Высота — непрерывной картой по z (сетка Tripo — россыпь осколков, по островам не делится):
  z < 0,27 — нижний камень срезан; 0,27…0,59 → 0…0,32 (столбики 0,32 м);
  0,59…2,50 → 0,32…2,23 без изменений (стены и дверь ~2,0 м); выше 2,50 — крыша с фронтонами ×0,73 → конёк ~3,2 м.
Створки: дверь разрезана плоскостями, грани фасада внутри проёма ушли в door_l / door_r, у каждой узел на оси петель
(внешняя кромка проёма). За дверью тёмная ниша глубиной 0,35 м, изнанка створок добавляется, только если у фасада нет толщины (здесь 0,11 м — не понадобилась).
Точки use / out_stack / bubble — перед дверью, справа от неё и над коньком.
brun.sh storage_lower.py IN.glb OUT.glb
"""
import bpy, bmesh, sys
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = bpy.data.objects['Body']; root = ob.parent; M = ob.matrix_world.copy()
print('ROOT', root.name, tuple(root.matrix_world.to_euler()), tuple(root.matrix_world.to_scale()))

XL, XR, XC, ZB, ZT = -0.93, 0.935, 0.0, 0.61, 2.66
bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(M)

def front_geom():
    fs = [f for f in bm.faces if (lambda c: c.y < -1.6 and -1.25 < c.x < 1.25 and 0.3 < c.z < 3.0)(f.calc_center_median())]
    es = {e for f in fs for e in f.edges}; vs = {v for f in fs for v in f.verts}
    return list(vs) + list(es) + fs

for co, no in (((XL, 0, 0), (1, 0, 0)), ((XR, 0, 0), (1, 0, 0)), ((XC, 0, 0), (1, 0, 0)), ((0, 0, ZB), (0, 0, 1)), ((0, 0, ZT), (0, 0, 1))):
    bmesh.ops.bisect_plane(bm, geom=front_geom(), plane_co=co, plane_no=no, dist=1e-5)

door = {'door_l': [], 'door_r': []}
for f in bm.faces:
    c = f.calc_center_median()
    if c.y < -1.6 and XL < c.x < XR and ZB < c.z < ZT:
        door['door_l' if c.x < XC else 'door_r'].append(f)
allf = door['door_l'] + door['door_r']
YF = min(v.co.y for f in allf for v in f.verts); YB = max(v.co.y for f in allf for v in f.verts)
print('DOOR faces', len(door['door_l']), len(door['door_r']), 'y', round(YF, 3), round(YB, 3))

# высота: непрерывная карта по z
def zmap(z):
    if z < 0.27: return 0.0
    if z < 2.50: return z - 0.27
    return 2.23 + (z - 2.50) * 0.73
low = [f for f in bm.faces if all(v.co.z < 0.27 for v in f.verts)]
bmesh.ops.delete(bm, geom=low, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
for v in bm.verts: v.co.z = zmap(v.co.z)
zb, zt = zmap(ZB), zmap(ZT)

# створки — отдельные сетки; тёмная изнанка, если у фасада нет толщины
PART = {}
for name, fs in door.items():
    fs = [f for f in fs if f.is_valid]
    bm.faces.index_update(); sub = bm.copy(); sub.faces.index_update()
    keep = {f.index for f in fs}
    bmesh.ops.delete(sub, geom=[f for f in sub.faces if f.index not in keep], context='FACES')
    bmesh.ops.delete(sub, geom=[v for v in sub.verts if not v.link_faces], context='VERTS')
    PART[name] = sub
bmesh.ops.delete(bm, geom=[f for fs in door.values() for f in fs if f.is_valid], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

MI_DARK = len(ob.data.materials)
def quad(b, p, mi):
    f = b.faces.new([b.verts.new(q) for q in p]); f.material_index = mi
# ниша: задняя стенка, бока, верх, низ — лицом к проёму
D = 0.35; y0, y1 = YF + 0.01, YF + D
quad(bm, [(XL, y1, zb), (XR, y1, zb), (XR, y1, zt), (XL, y1, zt)], MI_DARK)
quad(bm, [(XL, y0, zb), (XL, y1, zb), (XL, y1, zt), (XL, y0, zt)], MI_DARK)
quad(bm, [(XR, y1, zb), (XR, y0, zb), (XR, y0, zt), (XR, y1, zt)], MI_DARK)
quad(bm, [(XL, y0, zt), (XL, y1, zt), (XR, y1, zt), (XR, y0, zt)], MI_DARK)
quad(bm, [(XL, y1, zb), (XL, y0, zb), (XR, y0, zb), (XR, y1, zb)], MI_DARK)

def mat(name, rgb, rough):
    m = bpy.data.materials.new(name); b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = 0; b.inputs['Roughness'].default_value = rough
    return m
dark = mat('storage_dark', (0.035, 0.03, 0.028), 0.9)
back = mat('door_back', (0.20, 0.16, 0.12), 0.85)

bm.transform(M.inverted()); bm.to_mesh(ob.data); bm.free(); ob.data.materials.append(dark)

TH = 0.05
for name, sub in PART.items():
    thick = max(v.co.y for v in sub.verts) - min(v.co.y for v in sub.verts)
    mi_back = len(ob.data.materials)
    if thick < 0.03:   # изнанка створки
        xs = [v.co.x for v in sub.verts]; x0, x1 = min(xs), max(xs)
        yb = YF + TH
        quad(sub, [(x0, yb, zb), (x0, yb, zt), (x1, yb, zt), (x1, yb, zb)], mi_back)
    piv = Vector((XL if name == 'door_l' else XR, YF, (zb + zt) / 2))
    for v in sub.verts: v.co -= piv
    me = bpy.data.meshes.new(name); sub.to_mesh(me); sub.free()
    for m_ in ob.data.materials: me.materials.append(m_)
    me.materials.append(back)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.parent = root; o.matrix_world = Matrix.Translation(piv)
    print('PART', name, 'thick', round(thick, 3), 'pivot', tuple(round(t, 3) for t in piv), 'tris', sum(len(p.vertices) - 2 for p in me.polygons))

# точки из записи: use — перед дверью, out_stack — справа от двери, bubble — над коньком
for n, p in (('use', (0, YF - 0.7, 0)), ('out_stack', (1.5, YF - 0.6, 0)), ('bubble', (0, 0, 3.5))):
    if n not in bpy.data.objects:
        e = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.matrix_world = Matrix.Translation(p)
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

"""hall_hub_wall — стена узлового зала: выпрямлены вздутый верх, бока и лицо; задняя половина заменена зеркалом
передней (сзади те же три панели со швами x = ±0,5 и та же фактура), размер 3 × 0,3 × 3 м."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

root, bm, mat, pts = start('hall_hub_wall')
rectify(bm, axes=(0, 1, 2), quadratic=(2,), bottom=True)
fit_size(bm, (3, 0.3, 3))
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, 0, 0),
                       plane_no=(0, 1, 0), clear_outer=True)

# бюджет 10 000 треугольников на обе половины: переднюю чуть упрощаем, кромку реза возвращаем в плоскость
me = bpy.data.meshes.new('half')
bm.to_mesh(me)
half = bpy.data.objects.new('half', me)
bpy.context.scene.collection.objects.link(half)
md = half.modifiers.new('dec', 'DECIMATE')
md.ratio, md.use_collapse_triangulate = 4900 / sum(len(f.verts) - 2 for f in bm.faces), True
small = bpy.data.meshes.new_from_object(half.evaluated_get(bpy.context.evaluated_depsgraph_get()))
bm.clear()
bm.from_mesh(small)
bpy.data.objects.remove(half)
for d in (me, small):
    bpy.data.meshes.remove(d)
for v in {v for e in bm.edges if len(e.link_faces) == 1 for v in e.verts}:
    v.co.y = 0

dup = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])['geom']
for v in (g for g in dup if isinstance(g, bmesh.types.BMVert)):
    v.co.y = -v.co.y
bmesh.ops.reverse_faces(bm, faces=[g for g in dup if isinstance(g, bmesh.types.BMFace)])
bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.y) < 1e-5], dist=1e-4)
bm.normal_update()
fit_size(bm, (3, 0.3, 3))
print('OPEN edges', sum(1 for e in bm.edges if len(e.link_faces) == 1))
tripo_export('hall_hub_wall', root, {'Body': (bm, (0, 0, 0))}, [mat], pts, angle=38)

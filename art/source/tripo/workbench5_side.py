"""Верстак 5: на левом боку (x < 0) Tripo порвал светлую панель — две дыры, в верхней видна стенка с перчатками.
art/source/lib/brun.sh art/source/tripo/workbench5_side.py ВХОД ВЫХОД
Верстак по картинке симметричен слева-направо: наружная поверхность левого бока (x < −1,38, нормаль наружу) снята,
вместо неё — зеркальная копия правого бока (x → −x, порядок вершин обращён), UV те же — текстура родная."""
import bpy, bmesh, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]; M = ob.matrix_world; Mi = M.inverted(); N3 = M.to_3x3()
bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active
def side(f, s, xm=1.38):
    c = M @ f.calc_center_median(); n = (N3 @ f.normal).normalized()
    return c.x * s > xm and n.x * s > 0.5 and c.z < 2.05
kill = [f for f in bm.faces if side(f, -1)]
src = [f for f in bm.faces if side(f, 1)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
vm = {}
for f in src:
    for v in f.verts:
        if v not in vm:
            w = M @ v.co; vm[v] = bm.verts.new(Mi @ Vector((-w.x, w.y, w.z)))
for f in src:
    ls = list(f.loops)[::-1]
    g = bm.faces.new([vm[l.vert] for l in ls]); g.material_index = f.material_index; g.smooth = f.smooth
    for lo, ln in zip(ls, g.loops): ln[uvl].uv = lo[uvl].uv
bmesh.ops.remove_doubles(bm, verts=list(vm.values()), dist=0.0005)
print('SIDE removed', len(kill), 'mirrored', len(src))
bm.to_mesh(ob.data); ob.data.update()
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

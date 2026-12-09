"""Поддоны: кривые синие бруски по бокам (x = ±0,6) заменить ровными (замечание пользователя 2026-12-09:
«синие бруски между досками сейчас неправильной формы, и с дырами»).
art/source/lib/brun.sh art/source/tripo/pallet_blocks.py ВХОД ВЫХОД
Размеры — по сечениям модели: бруски x 0,44…0,60 по обе стороны, y [-0,6,-0,44] [-0,083,0,083] [0,44,0,6], ярусы z [0,02,0,19] и [0,26,0,43].
Старые грани в брусках и в проёмах между ними у боков удаляются; новые бруски берут текстуру с самой ровной синей грани."""
import bpy, bmesh, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]; M = ob.matrix_world; Mi = M.inverted()
X0, X1 = 0.44, 0.603
YS = [(-0.603, -0.44), (-0.083, 0.083), (0.44, 0.603)]; ZS = [(0.02, 0.19), (0.26, 0.43)]
bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active
# UV синей грани: внешняя грань среднего бруска нижнего яруса
best = min((f for f in bm.faces if (M.to_3x3() @ f.normal).x > 0.9), key=lambda f: ((M @ f.calc_center_median()) - Vector((0.6, 0, 0.1))).length)
us = [l[uvl].uv.x for l in best.loops]; vs = [l[uvl].uv.y for l in best.loops]
cu, cv = sum(us) / len(us), sum(vs) / len(vs); hu = (max(us) - min(us)) * 0.35 + 1e-4; hv = (max(vs) - min(vs)) * 0.35 + 1e-4
kill = []
for f in bm.faces:
    c = M @ f.calc_center_median()
    if abs(c.x) > X0 - 0.01 and ZS[0][0] - 0.01 < c.z < ZS[1][1] + 0.01 and not (ZS[0][1] + 0.01 < c.z < ZS[1][0] - 0.01): kill.append(f)
bmesh.ops.delete(bm, geom=kill, context='FACES')
n = 0
for sx in (1, -1):
    for y0, y1 in YS:
        for z0, z1 in ZS:
            xa, xb = sorted((sx * X0, sx * X1))
            r = bmesh.ops.create_cube(bm, size=1)
            for v in r['verts']:
                w = Vector(((xa + xb) / 2 + v.co.x * (xb - xa), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
                v.co = Mi @ w
            fs = list({f for v in r['verts'] for f in v.link_faces})
            for f in fs:
                for l, (du, dv) in zip(f.loops, ((-1, -1), (1, -1), (1, 1), (-1, 1))): l[uvl].uv = (cu + du * hu, cv + dv * hv)
            bmesh.ops.bevel(bm, geom=list({e for f in fs for e in f.edges}), offset=0.008, segments=1, affect='EDGES')
            n += 1
bm.to_mesh(ob.data); ob.data.update()
print('BLOCKS', n, 'deleted', len(kill))
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

"""Ткацкий станок 1: передние опоры навеса висели в воздухе (низ на 0,84 и ~1,0 м) — заявка пользователя 2026-12-09
«В блендере нужно продлить передние опоры навеса». art/source/lib/brun.sh art/source/tripo/loom1_fix.py ВХОД ВЫХОД
Низ задней опоры той же стороны (до земли, то же дерево) копируется под переднюю с заходом внутрь неё; сечение ×0,9 (верх копии прячется в старой опоре), рваный низ старой опоры ниже стыка снят."""
import bpy, bmesh, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]; M = ob.matrix_world; Mi = M.inverted()
bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active
# (задняя опора: коробка x, y; её центр) → (центр передней, до какой высоты копировать)
SIDES = [((-1.20, -0.98, 0.94, 1.15), (-1.094, 1.046), (-1.283, -0.180), 1.00),
         ((0.84, 1.06, 0.94, 1.15), (0.948, 1.044), (1.106, -0.179), 1.30)]
for (x0, x1, y0, y1), bc, fc, ztop in SIDES:
    stub = [f for f in bm.faces if (lambda c: (c.xy - Vector(fc)).length < 0.09 and c.z < ztop - 0.04)(M @ f.calc_center_median())]
    bmesh.ops.delete(bm, geom=stub, context='FACES')   # рваный низ старой опоры, иначе на стыке торчит край
    src = [f for f in bm.faces if (lambda c: x0 < c.x < x1 and y0 < c.y < y1 and c.z < ztop)(M @ f.calc_center_median())]
    vmap = {}
    for f in src:
        for v in f.verts:
            if v not in vmap:
                w = M @ v.co; p = Vector((fc[0] + (w.x - bc[0]) * 0.9, fc[1] + (w.y - bc[1]) * 0.9, w.z))
                vmap[v] = bm.verts.new(Mi @ p)
    for f in src:
        g = bm.faces.new([vmap[v] for v in f.verts]); g.material_index = f.material_index; g.smooth = f.smooth
        for lo, ln in zip(f.loops, g.loops): ln[uvl].uv = lo[uvl].uv
    print('POST copied', len(src), 'faces to', fc, 'stub removed', len(stub))
bm.to_mesh(ob.data); ob.data.update()
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

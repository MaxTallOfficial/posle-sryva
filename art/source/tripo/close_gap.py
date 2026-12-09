"""Сдвинуть половины модели к плоскостям x0 и y0 (закрыть щель, которой Tripo разрезал модель крестом).
art/source/lib/brun.sh art/source/tripo/close_gap.py ВХОД ВЫХОД x0 hx y0 hy — hx, hy: половина ширины щели.
Щель мерить сечениями. Столб у верстака 2026-12-09: 0.322 0.051 -0.136 0.054 («всю модель располовинило на 4 части»)."""
import bpy, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; x0, hx, y0, hy = map(float, a[2:6])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]; M = ob.matrix_world; Mi = M.inverted()
for v in ob.data.vertices:
    w = M @ v.co
    w.x += hx if w.x < x0 else -hx
    w.y += hy if w.y < y0 else -hy
    v.co = Mi @ w
ob.data.update()
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

"""Значки фрез att_tiller_2/3 в том же ракурсе, что у att_tiller_1: вещь плашмя, лицом вверх, хвостовик сверху.
icon_render сам кладёт плашмя только тонкие вещи (глубина < половины высоты), а эти фрезы глубже, поэтому здесь
делается повёрнутая временная копия; сами модели в art/export не меняются.
art/source/lib/brun.sh art/source/tripo/batch3_icon_flat.py ПАПКА_ДЛЯ_КОПИЙ
затем на каждую копию: art/source/lib/brun.sh art/source/lib/icon_render.py ПАПКА/att_tiller_2.glb"""
import math, os, sys
import bpy
from mathutils import Matrix

OUT = os.path.abspath(sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else sys.argv[-1])
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.makedirs(OUT, exist_ok=True)

for name in ('att_tiller_2', 'att_tiller_3'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'art/export', name + '.glb'))
    bpy.context.view_layer.update()
    root = bpy.data.objects[name]
    turn = Matrix.Rotation(math.radians(90), 4, 'X')
    for child in list(root.children):
        child.matrix_world = turn @ child.matrix_world
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB')
    print('TURNED', name)

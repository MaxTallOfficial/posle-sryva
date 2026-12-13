"""boulder_big — верх ровно 1,70 м (масштаб только по высоте). Сетка не пересобирается, свои нормали Tripo сохранены;
точка hit остаётся на передней грани на высоте 1,1 м."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix
from fix56_kit import raw, ART
from fix_kit import finish

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=raw('boulder_big'))
bpy.context.view_layer.update()
body, hit = bpy.data.objects['Body'], bpy.data.objects['hit']
M = body.matrix_world
top = max((M @ v.co).z for v in body.data.vertices)
body.data.transform(M.inverted() @ Matrix.Diagonal((1, 1, 1.70 / top, 1)) @ M)
bpy.context.view_layer.update()
P = [body.matrix_world @ v.co for v in body.data.vertices]
print('SIZE', [round(max(p[i] for p in P) - min(p[i] for p in P), 3) for i in range(3)], 'low', round(min(p.z for p in P), 3),
      'hit', [round(v, 3) for v in hit.matrix_world.translation])
finish(f'{ART}/export/boulder_big.glb')
print('EXPORTED boulder_big')

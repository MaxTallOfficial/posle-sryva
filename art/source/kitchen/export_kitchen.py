# Запекание и выгрузка kitchen → art/export/kitchen.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   Blender -b art/source/kitchen/kitchen.blend --python art/source/kitchen/export_kitchen.py
#   (или python3 art/source/lib/blender_run.py art/source/kitchen/export_kitchen.py — после сборки в той же сцене)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'kitchen.blend')) if not bpy.data.filepath.endswith('kitchen.blend') else None
K.export('kitchen', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2/kitchen/maps')

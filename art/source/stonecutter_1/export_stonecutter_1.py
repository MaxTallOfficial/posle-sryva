# Запекание и выгрузка stonecutter_1 → art/export/stonecutter_1.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   Blender -b art/source/stonecutter_1/stonecutter_1.blend --python art/source/stonecutter_1/export_stonecutter_1.py
#   (или python3 art/source/lib/blender_run.py art/source/stonecutter_1/export_stonecutter_1.py — после сборки в той же сцене)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'stonecutter_1.blend')) if not bpy.data.filepath.endswith('stonecutter_1.blend') else None
K.export('stonecutter_1', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2/stonecutter_1/maps')

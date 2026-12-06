# Запекание и выгрузка items_res → art/export/items_res.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   Blender -b art/source/items_res/items_res.blend --python art/source/items_res/export_items_res.py
#   (или python3 art/source/lib/blender_run.py art/source/items_res/export_items_res.py — после сборки в той же сцене)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'items_res.blend')) if not bpy.data.filepath.endswith('items_res.blend') else None
K.export('items_res', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2/items_res/maps')

# Запекание и выгрузка loom_1 → art/export/loom_1.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   Blender -b art/source/loom_1/loom_1.blend --python art/source/loom_1/export_loom_1.py
#   (или python3 art/source/lib/blender_run.py art/source/loom_1/export_loom_1.py — после сборки в той же сцене)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'loom_1.blend')) if not bpy.data.filepath.endswith('loom_1.blend') else None
K.export_hq('loom_1', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/loom_1/maps')

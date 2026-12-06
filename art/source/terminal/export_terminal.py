# Запекание и выгрузка terminal → art/export/terminal.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   Blender -b art/source/terminal/terminal.blend --python art/source/terminal/export_terminal.py
#   (или python3 art/source/lib/blender_run.py art/source/terminal/export_terminal.py — после сборки в той же сцене)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'terminal.blend')) if not bpy.data.filepath.endswith('terminal.blend') else None
K.export('terminal', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2/terminal/maps', glow={'Screen': 'Screen'})

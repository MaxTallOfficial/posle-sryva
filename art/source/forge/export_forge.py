# Запекание и выгрузка forge → art/export/forge.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   Blender -b art/source/forge/forge.blend --python art/source/forge/export_forge.py
#   (или python3 art/source/lib/blender_run.py art/source/forge/export_forge.py — после сборки в той же сцене)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'forge.blend')) if not bpy.data.filepath.endswith('forge.blend') else None
K.export('forge', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2/forge/maps', glow={'ForgeGlow': 'ForgeGlow'})

# Запекание и выгрузка assembly_rig_1 → art/export/assembly_rig_1.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   Blender -b art/source/assembly_rig_1/assembly_rig_1.blend --python art/source/assembly_rig_1/export_assembly_rig_1.py
#   (или python3 art/source/lib/blender_run.py art/source/assembly_rig_1/export_assembly_rig_1.py — после сборки в той же сцене)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'assembly_rig_1.blend')) if not bpy.data.filepath.endswith('assembly_rig_1.blend') else None
K.export('assembly_rig_1', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2/assembly_rig_1/maps', glow={'CoreGlow': 'CoreGlow'})

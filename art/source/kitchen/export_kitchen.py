# Запекание и выгрузка kitchen → art/export/kitchen.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06).
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/kitchen/kitchen.blend art/source/kitchen/export_kitchen.py   (T — см. build_kitchen.py)
#   Blender -b art/source/kitchen/kitchen.blend --python art/source/kitchen/export_kitchen.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'kitchen.blend')) if not bpy.data.filepath.endswith('kitchen.blend') else None
K.export_hq('kitchen', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/kitchen/maps')

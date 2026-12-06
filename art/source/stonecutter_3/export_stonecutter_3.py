# Запекание и выгрузка stonecutter_3 → art/export/stonecutter_3.glb: круг качества 2026-12-06 — атлас 2048, нормали 1024,
# упаковка выпуклыми островами (build_kit.export_hq); карты-превью — во временной папке.
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   python3 art/source/lib/blender_run.py art/source/stonecutter_3/export_stonecutter_3.py
#   или: brun.sh -f art/source/stonecutter_3/stonecutter_3.blend art/source/stonecutter_3/export_stonecutter_3.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('stonecutter_3.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'stonecutter_3.blend'))
K.export_hq('stonecutter_3', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/stonecutter_3/maps', glow=None)

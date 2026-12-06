# Запекание и выгрузка workbench_4 → art/export/workbench_4.glb: круг качества 2026-12-06 — атлас 2048, нормали 1024,
# упаковка выпуклыми островами (build_kit.export_hq); карты-превью — во временной папке.
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   python3 art/source/lib/blender_run.py art/source/workbench_4/export_workbench_4.py
#   или: brun.sh -f art/source/workbench_4/workbench_4.blend art/source/workbench_4/export_workbench_4.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('workbench_4.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'workbench_4.blend'))
K.export_hq('workbench_4', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/workbench_4/maps', glow={'WB4Lamp': 'WB3Lamp'})

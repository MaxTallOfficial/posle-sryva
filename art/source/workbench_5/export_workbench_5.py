# Запекание и выгрузка workbench_5 → art/export/workbench_5.glb: круг качества 2026-12-06 — атлас 2048, нормали после выгрузки ужимаются до 512,
# упаковка выпуклыми островами (build_kit.export_hq); карты-превью — во временной папке.
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   python3 art/source/lib/blender_run.py art/source/workbench_5/export_workbench_5.py
#   или: brun.sh -f art/source/workbench_5/workbench_5.blend art/source/workbench_5/export_workbench_5.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('workbench_5.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'workbench_5.blend'))
K.export_hq('workbench_5', '/private/tmp/claude-501/s/066565979106/scratchpad/bG/workbench_5/maps', glow={'WB5Lamp': 'WB5Lamp', 'WB5Arc': 'WB5Arc', 'WB5Beacon': 'WB5Beacon'})

# Запекание и выгрузка workbench_2 → art/export/workbench_2.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06).
# Лампа — отдельный материал WB2Lamp (карта свечения; горит, пока идёт крафт — включает игра).
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/workbench_2/workbench_2.blend art/source/workbench_2/export_workbench_2.py   (T — см. build_workbench_2.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('workbench_2.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'workbench_2.blend'))
K.export_hq('workbench_2', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/workbench_2/maps', glow={'WB2Lamp': 'WB2Lamp'})

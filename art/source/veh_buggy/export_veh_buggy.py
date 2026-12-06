# Запекание и выгрузка veh_buggy → art/export/veh_buggy.glb (атлас 2048, нормали 1024 — правила качества 2026-12-06; упаковка островков
# вогнутая — у труб длинные островки, выпуклая заполняла атлас на 40–57 %;
# свет фар — отдельный материал BuggyLight, его включает игра).
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/veh_buggy/veh_buggy.blend art/source/veh_buggy/export_veh_buggy.py   (T — см. build_veh_buggy.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('veh_buggy.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'veh_buggy.blend'))
K.export_hq('veh_buggy', '/private/tmp/claude-501/s/218699006980/scratchpad/veh/veh_buggy/maps',
            shape='CONCAVE', glow={'BuggyLight': 'BuggyLight'})

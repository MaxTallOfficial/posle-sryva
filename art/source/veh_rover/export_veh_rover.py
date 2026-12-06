# Запекание и выгрузка veh_rover → art/export/veh_rover.glb (атлас 2048, нормали 1024 — правила качества 2026-12-06; упаковка островков
# вогнутая — у труб длинные островки, выпуклая заполняла атлас на 40–57 %;
# свет — отдельные материалы RoverLight (фары, люстра) и RoverMod (огни силовых модулей), их включает игра;
# экранирование — узел shield, его показывает игра).
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/veh_rover/veh_rover.blend art/source/veh_rover/export_veh_rover.py   (T — см. build_veh_rover.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('veh_rover.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'veh_rover.blend'))
K.export_hq('veh_rover', '/private/tmp/claude-501/s/218699006980/scratchpad/veh/veh_rover/maps',
            shape='CONCAVE', glow={'RoverLight': 'RoverLight', 'RoverMod': 'RoverMod'})

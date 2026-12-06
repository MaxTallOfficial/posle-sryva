# Запекание и выгрузка workbench_5 → art/export/workbench_5.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/workbench_5/export_workbench_5.py
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import kit_p2 as K2
K2.export_main(HERE, 'workbench_5', glow={'WB5Lamp': 'WB5Lamp', 'WB5Arc': 'WB5Arc', 'WB5Beacon': 'WB5Beacon'})

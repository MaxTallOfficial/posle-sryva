# Запекание и выгрузка ore_incubator_2 → art/export/ore_incubator_2.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/ore_incubator_2/export_ore_incubator_2.py
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import kit_p2 as K2
K2.export_main(HERE, 'ore_incubator_2', glow={'Inc2Brine': 'Inc2Brine', 'Inc2Led': 'Inc2Led'})

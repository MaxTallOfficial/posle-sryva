# Запекание и выгрузка smelter_3 → art/export/smelter_3.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/smelter_3/export_smelter_3.py
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import kit_p2 as K2
K2.export_main(HERE, 'smelter_3', glow={'Smelter3Glow': 'Smelter3Glow', 'Smelter3Arc': 'Smelter3Arc', 'Smelter3Mod': 'Smelter3Mod'})

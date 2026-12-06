# Запекание и выгрузка assembly_rig_5 → art/export/assembly_rig_5.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/assembly_rig_5/export_assembly_rig_5.py
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import kit_p2 as K2
K2.export_main(HERE, 'assembly_rig_5', glow={'CoreGlow': 'CoreGlow', 'Rig5Lamp': 'Rig5Lamp', 'BossCore': 'BossCore'})

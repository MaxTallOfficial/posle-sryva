# Запекание и выгрузка assembly_rig_2 → art/export/assembly_rig_2.glb (атлас 1024, нормали 512 — черновой круг). Свечение гнезда ядра — отдельный материал CoreGlow (силу задаёт игра).
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/assembly_rig_2/export_assembly_rig_2.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import kit_p1 as KP
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'assembly_rig_2.blend'))
KP.export('assembly_rig_2', glow={'CoreGlow': 'CoreGlow'}, fast_pack=False)

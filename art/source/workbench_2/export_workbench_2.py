# Запекание и выгрузка workbench_2 → art/export/workbench_2.glb (атлас 1024, нормали 512 — черновой круг).
# Лампа — отдельный материал WB2Lamp (карта свечения; горит, пока идёт крафт — включает игра).
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/workbench_2/export_workbench_2.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import kit_p1 as KP
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'workbench_2.blend'))
KP.export('workbench_2', glow={'WB2Lamp': 'WB2Lamp'}, fast_pack=False)

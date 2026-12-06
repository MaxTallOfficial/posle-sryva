# Запекание и выгрузка stonecutter_2 → art/export/stonecutter_2.glb (атлас 1024, нормали 512 — черновой круг). 
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/stonecutter_2/export_stonecutter_2.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import kit_p1 as KP
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'stonecutter_2.blend'))
KP.export('stonecutter_2', glow=None, fast_pack=False)

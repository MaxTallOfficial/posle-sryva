# Запекание и выгрузка oil_press → art/export/oil_press.glb (атлас 1024, нормали 512 — черновой круг). 
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/oil_press/export_oil_press.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import kit_p1 as KP
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'oil_press.blend'))
KP.export('oil_press', glow=None, fast_pack=False)

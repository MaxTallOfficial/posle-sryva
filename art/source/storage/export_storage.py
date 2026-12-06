# Запекание и выгрузка склада → art/export/storage.glb (атлас 1024, нормали 512).
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/storage/export_storage.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'storage.blend'))
K.export('storage', '/private/tmp/claude-501/s/085864068538/scratchpad/stream1/storage/maps')

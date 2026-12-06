# Запекание и выгрузка склада → art/export/storage.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06).
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/storage/storage.blend art/source/storage/export_storage.py   (T — см. build_storage.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('storage.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'storage.blend'))
K.export_hq('storage', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/storage/maps')

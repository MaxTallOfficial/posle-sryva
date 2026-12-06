# Запекание и выгрузка medbay → art/export/medbay.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06). 
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/medbay/medbay.blend art/source/medbay/export_medbay.py   (T — см. build_medbay.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('medbay.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'medbay.blend'))
K.export_hq('medbay', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/medbay/maps', glow=None)

# Запекание и выгрузка oil_press → art/export/oil_press.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06). 
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/oil_press/oil_press.blend art/source/oil_press/export_oil_press.py   (T — см. build_oil_press.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('oil_press.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'oil_press.blend'))
K.export_hq('oil_press', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/oil_press/maps', glow=None)

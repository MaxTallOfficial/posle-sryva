# Запекание и выгрузка sewing_table → art/export/sewing_table.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06). 
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/sewing_table/sewing_table.blend art/source/sewing_table/export_sewing_table.py   (T — см. build_sewing_table.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('sewing_table.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'sewing_table.blend'))
K.export_hq('sewing_table', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/sewing_table/maps', glow=None)

# Запекание и выгрузка ammo_press_1 → art/export/ammo_press_1.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06). 
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/ammo_press_1/ammo_press_1.blend art/source/ammo_press_1/export_ammo_press_1.py   (T — см. build_ammo_press_1.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('ammo_press_1.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'ammo_press_1.blend'))
K.export_hq('ammo_press_1', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/ammo_press_1/maps', glow=None)

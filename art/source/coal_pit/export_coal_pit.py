# Запекание и выгрузка coal_pit → art/export/coal_pit.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06). Жар в отдушинах — отдельный материал CoalGlow (пульсацию задаёт игра).
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/coal_pit/coal_pit.blend art/source/coal_pit/export_coal_pit.py   (T — см. build_coal_pit.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('coal_pit.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'coal_pit.blend'))
K.export_hq('coal_pit', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/coal_pit/maps', glow={'CoalGlow': 'CoalGlow'})

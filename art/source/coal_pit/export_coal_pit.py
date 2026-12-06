# Запекание и выгрузка coal_pit → art/export/coal_pit.glb (атлас 1024, нормали 512 — черновой круг). Жар в отдушинах — отдельный материал CoalGlow (пульсацию задаёт игра).
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/coal_pit/export_coal_pit.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import kit_p1 as KP
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'coal_pit.blend'))
KP.export('coal_pit', glow={'CoalGlow': 'CoalGlow'}, fast_pack=False)

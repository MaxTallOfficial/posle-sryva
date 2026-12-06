# Запекание и выгрузка assembly_rig_2 → art/export/assembly_rig_2.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06). Свечение гнезда ядра — отдельный материал CoreGlow (силу задаёт игра).
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/assembly_rig_2/assembly_rig_2.blend art/source/assembly_rig_2/export_assembly_rig_2.py   (T — см. build_assembly_rig_2.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('assembly_rig_2.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'assembly_rig_2.blend'))
K.export_hq('assembly_rig_2', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/assembly_rig_2/maps', glow={'CoreGlow': 'CoreGlow'})

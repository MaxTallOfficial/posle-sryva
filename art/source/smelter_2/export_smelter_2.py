# Запекание и выгрузка smelter_2 → art/export/smelter_2.glb: круг качества 2026-12-06 — атлас 2048, нормали 1024,
# упаковка выпуклыми островами (build_kit.export_hq); карты-превью — во временной папке.
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   python3 art/source/lib/blender_run.py art/source/smelter_2/export_smelter_2.py
#   или: brun.sh -f art/source/smelter_2/smelter_2.blend art/source/smelter_2/export_smelter_2.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('smelter_2.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'smelter_2.blend'))
K.export_hq('smelter_2', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/smelter_2/maps', glow={'Smelter2Glow': 'Smelter2Glow'})

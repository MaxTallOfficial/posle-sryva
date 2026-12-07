# Запекание и выгрузка assembly_rig_5 → art/export/assembly_rig_5.glb: круг качества 2026-12-06 — атлас 2048, нормали 1024,
# упаковка выпуклыми островами (build_kit.export_hq; вогнутая проверена на chemlab — заполнение то же, 56,6 %, вдвое дольше); карты-превью — во временной папке. Круг качества 2026-12-07.
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh -f art/source/assembly_rig_5/assembly_rig_5.blend art/source/assembly_rig_5/export_assembly_rig_5.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('assembly_rig_5.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'assembly_rig_5.blend'))
K.export_hq('assembly_rig_5', '/private/tmp/claude-501/s/066565979106/scratchpad/bB/assembly_rig_5/maps', glow={'CoreGlow': 'CoreGlow', 'Rig5Lamp': 'Rig5Lamp', 'BossCore': 'BossCore'})

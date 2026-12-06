# Запекание и выгрузка chemlab → art/export/chemlab.glb: круг качества 2026-12-06 — атлас 2048, нормали 1024,
# упаковка выпуклыми островами (build_kit.export_hq); карты-превью — во временной папке.
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   python3 art/source/lib/blender_run.py art/source/chemlab/export_chemlab.py
#   или: brun.sh -f art/source/chemlab/chemlab.blend art/source/chemlab/export_chemlab.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('chemlab.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'chemlab.blend'))
K.export_hq('chemlab', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/chemlab/maps', glow={'ChemGlow': 'ChemGlow', 'ChemFire': 'ChemFire'})

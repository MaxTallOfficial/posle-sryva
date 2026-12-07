# Запекание и выгрузка supply_box → art/export/supply_box.glb: круг качества 2026-12-06 — вещь небольшая: атлас и свечение 1024, нормали 512,
# упаковка выпуклыми островами (build_kit.export_hq); карты-превью — во временной папке.
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/supply_box/export_supply_box.py
#   или: brun.sh -f art/source/supply_box/supply_box.blend art/source/supply_box/export_supply_box.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('supply_box.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'supply_box.blend'))
K.export_hq('supply_box', '/private/tmp/claude-501/s/066565979106/scratchpad/bD/supply_box/maps', glow={'SupplyLamp': 'SupplyLamp'},
            size=1024, nsize=512)      # ящик небольшой: цвет и свечение 1024, нормали 512 (решение пользователя)

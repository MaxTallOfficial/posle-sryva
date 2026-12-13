# Запекание и выгрузка грядки → art/export/bed.glb: три корня bed (вскопана), bed_planted, bed_harvested,
# один атлас 2048, нормали 512 (shrink_maps.py). Значки — по одному на состояние.
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/bed/export_bed.py
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/bed.glb kind=building
import bpy, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT
if not bpy.data.filepath.endswith('bed.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'bed.blend'))


def _export(name, preview_dir, glow=None):
    """как build_kit.export, но с плотной (вогнутой) упаковкой атласа: островков мало, время терпимо"""
    out = os.path.abspath(os.path.join(HERE, '..', '..', 'export', name + '.glb'))
    os.makedirs(preview_dir, exist_ok=True)
    items = list(bpy.context.scene.get('items', [name]))
    return IT.export_group(name, items, out, preview_dir, size=2048, nsize=512, glow=glow, keep_bottom=False,
                           fast_pack=False, samples=(8, 24))


_export('bed', os.path.join(tempfile.gettempdir(), 'maps', 'bed'))
K.shrink(os.path.abspath(os.path.join(HERE, '..', '..', 'export', 'bed.glb')))   # lib/shrink_maps.py: карты не крупнее 512

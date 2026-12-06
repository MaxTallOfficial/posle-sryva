# Запекание и выгрузка smelter_1 → art/export/smelter_1.glb (атлас 1024, нормали 512 — черновой круг).
# Свечение устья и расплава — отдельный материал SmelterGlow (карта свечения; цвет и силу задаёт игра).
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/smelter_1/export_smelter_1.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT
if not bpy.data.filepath.endswith('smelter_1.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'smelter_1.blend'))


def _export(name, preview_dir, glow=None):
    """как build_kit.export, но с плотной (вогнутой) упаковкой атласа"""
    out = os.path.abspath(os.path.join(HERE, '..', '..', 'export', name + '.glb'))
    os.makedirs(preview_dir, exist_ok=True)
    items = list(bpy.context.scene.get('items', [name]))
    return IT.export_group(name, items, out, preview_dir, size=2048, nsize=1024, glow=glow, keep_bottom=False,
                           fast_pack=False, samples=(8, 24))


_export('smelter_1', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/smelter_1/maps',
         glow={'SmelterGlow': 'SmelterGlow'})

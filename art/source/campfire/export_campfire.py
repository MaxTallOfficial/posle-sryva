# Запекание и выгрузка костра → art/export/campfire.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06). Пламя и угли — материал
# CampfireGlow (карта свечения); «холодный» — игра прячет узел fire.
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/campfire/export_campfire.py
#   значки: icon_render.py -- art/export/campfire.glb kind=building hide=decal,fire       (→ campfire.png, холодный)
#           icon_render.py -- art/export/campfire.glb kind=building name=campfire_lit (→ campfire_lit.png)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT
if not bpy.data.filepath.endswith('campfire.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'campfire.blend'))


def _export(name, preview_dir, glow=None):
    """как build_kit.export, но с плотной (вогнутой) упаковкой атласа: островков мало, время терпимо"""
    out = os.path.abspath(os.path.join(HERE, '..', '..', 'export', name + '.glb'))
    os.makedirs(preview_dir, exist_ok=True)
    items = list(bpy.context.scene.get('items', [name]))
    return IT.export_group(name, items, out, preview_dir, size=2048, nsize=1024, glow=glow, keep_bottom=False,
                           fast_pack=False, samples=(8, 24))


_export('campfire', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/campfire/maps',
         glow={'CampfireGlow': 'CampfireGlow'})

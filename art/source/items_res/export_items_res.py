# Запекание и выгрузка items_res → art/export/items_res.glb: один атлас 2048 (цвет × затенение), нормали 1024,
# материал items_res, корни res_* с узлом res_*.base (договор контейнера не меняется).
# Запуск (из корня репозитория, после build_items_res.py):
#   Blender -b art/source/items_res/items_res.blend --python art/source/items_res/export_items_res.py
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_res.glb kind=resource
# Превью карт и отчёт .glb — в PREVIEW (временная папка).
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
from lib import items_s2 as IT, look_s2

PREVIEW = '/private/tmp/claude-501/s/218699006980/scratchpad/res/maps'
if not bpy.data.filepath.endswith('items_res.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'items_res.blend'))
look_s2.install()
os.makedirs(PREVIEW, exist_ok=True)
items = list(bpy.context.scene['items'])

out = os.path.abspath(os.path.join(HERE, '..', '..', 'export', 'items_res.glb'))
IT.export_group('items_res', items, out, PREVIEW, size=2048, nsize=1024, keep_bottom=False, fast_pack=False,
                samples=(16, 32))

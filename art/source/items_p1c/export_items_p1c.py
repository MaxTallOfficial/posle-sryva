# Выгрузка пакета 2в (медицина P1) — контейнер art/export/items_p1c.glb: общий атлас 1024² (цвет × затенение), нормали 512²
# (черновое запекание, Mac перегружен).
#
# Запуск (после build_items_p1c.py, который сохраняет items_p1c.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p1c/items_p1c.blend --python art/source/items_p1c/export_items_p1c.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1c.glb kind=resource
# Превью карт и отчёт items_p1c_glb_report.json — в ITEMS_RENDERS/items_p1c/maps.
#
# ===== Договор с игрой (Babylon.js) — как у items_p0.glb =====
# Под корнем сцены — корни предметов (все в начале координат, без поворота, игровой масштаб); начало корня — хват
# grip_r. Имена узлов уникальны: «<предмет>.<узел>». Оси glTF: «лицом» к +Z glTF, дном вниз (−Y glTF).
# Материал всех сеток — items_p1c.
#   med_burn_salve — Body (баночка), lid (крышка с ромашкой; точка — центр резьбы, откручивается вокруг Y glTF);
#                    grip_r (центр).
#   med_antidote   — Body (пузырёк, этикетка, колпачок, груша пипетки); grip_r.
#   med_antistatic — Body (бутылка, головка, носик), trigger (курок; точка — ось курка), Details (трубка);
#                    grip_r (горлышко), fx_spray (носик: +Z пустышки — куда брызгает).
#   med_tonic      — Body (фляжка, этикетка, горлышко, пробка), Details (верёвочка); grip_r.
#   med_kit        — Body (коробка, ручка), lid (крышка с крестом; точка — петли сзади, открывается вокруг X glTF),
#                    Details (защёлки, петли); grip_r (ручка).
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1'),
                       'items_p1c', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
IT.export_group('items_p1c', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p1c.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=False, samples=(8, 32))

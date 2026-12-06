# Выгрузка пакета 2г (блюда P1) — контейнер art/export/items_p1d.glb: общий атлас 1024² (цвет × затенение), нормали 512²
# (черновое запекание, Mac перегружен).
#
# Запуск (после build_items_p1d.py, который сохраняет items_p1d.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p1d/items_p1d.blend --python art/source/items_p1d/export_items_p1d.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1d.glb kind=resource
# Превью карт и отчёт items_p1d_glb_report.json — в ITEMS_RENDERS/items_p1d/maps.
#
# ===== Договор с игрой (Babylon.js) — как у items_p0.glb =====
# Под корнем сцены — корни предметов (все в начале координат, без поворота, игровой масштаб); начало корня — хват
# grip_r. Имена узлов уникальны: «<предмет>.<узел>». Оси glTF: «лицом» к +Z glTF, дном вниз (−Y glTF).
# Материал всех сеток — items_p1d.
#   food_carrot_salad  — Body (банка со стружкой), lid (крышка); grip_r.
#   food_berry_mors    — Body (бутылка, тряпица), Details (нитка); grip_r.
#   food_corn_porridge — Body (котелок, каша, ушки), lid (крышка-миска; точка — задний край), bail (дужка; точка —
#                        ось ушек); grip_r (верх дужки — за неё несут).
#   food_fish_soup     — Body (термос), lid (крышка-кружка; снимается вверх); grip_r.
#   food_pumpkin_stew  — Body (тыква, мякоть среза, рагу), lid (верхушка с хвостиком; точка — край среза); grip_r.
#   food_canned        — Body (банка, этикетка, швы, лента), Details (ключ); grip_r.
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1'),
                       'items_p1d', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
IT.export_group('items_p1d', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p1d.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=False, samples=(8, 32))

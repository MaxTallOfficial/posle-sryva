# Выгрузка пакета 4д (медицина и блюда P2) — контейнер art/export/items_p2e.glb: общий атлас 2048² (цвет × затенение),
# нормали 1024² (черновое запекание).
#
# Запуск (после build_items_p2e.py, который сохраняет items_p2e.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p2e/items_p2e.blend --python art/source/items_p2e/export_items_p2e.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p2e.glb
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2e.glb kind=item \
#       roots=med_stim,med_army_kit,food_pie,food_rare_fish
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2e.glb kind=resource \
#       roots=med_regen_gel,food_spicy_stew,food_reservoir_soup,food_mutant_salad,food_night_brew
#
# ===== Договор с игрой (Babylon.js) — как у items_p1c/d.glb =====
# Корни в начале координат, начало — grip_r; узлы «<предмет>.<узел>». Материал — items_p2e; свечение (база — цвет
# выключенного из атласа, карта items_p2e_emit — серебристо-голубой, сила 2): RegenGel (гель ампулы), NightBrew
# (горлышко ночного отвара). Расходник появляется в руке на время действия (Каталог 3.7). Оси glTF: дном вниз,
# «лицом» к +Z glTF.
#   med_stim            — Body (тюбик, окошко), cap (колпачок — снимается перед уколом), Details; grip_r, tip (игла).
#   med_army_kit        — Body (скатка, клапан, ремешки), Details (нашивка); grip_r.
#   med_regen_gel       — Body (ампула RegenGel, торцы, стойки), Details (поясок); grip_r.
#   food_spicy_stew     — Body (чугунок, ушки), lid (крышка с ручкой и стручком — поднимается), Details (бечёвка);
#                         grip_r.
#   food_pie            — Body (полотенце, пирог, углы); grip_r.
#   food_reservoir_soup — Body (бидончик, ушки), lid (крышка), Details (дужка); grip_r (верх дужки).
#   food_mutant_salad   — Body (плошка, зелень), Details (листья); grip_r.
#   food_rare_fish      — Body (рыбина, хвост), Details (плавник, бечёвка); grip_r (петля бечёвки).
#   food_night_brew     — Body (фляга, горлышко NightBrew, пробка), Details (ремешок); grip_r.
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT, items_p2 as Q

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p2'),
                       'items_p2e', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
G = ('RegenGel', 'NightBrew')
IT.export_group('items_p2e', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p2e.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=False, samples=(8, 32), glow={g: g for g in G}, emit_strength=Q.GLOW_STRENGTH)

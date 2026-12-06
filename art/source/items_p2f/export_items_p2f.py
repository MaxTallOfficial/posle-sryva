# Выгрузка пакета 4е (расходники и находки P2) — контейнер art/export/items_p2f.glb: общий атлас 2048² (цвет ×
# затенение), нормали 1024² (черновое запекание).
#
# Запуск (после build_items_p2f.py, который сохраняет items_p2f.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p2f/items_p2f.blend --python art/source/items_p2f/export_items_p2f.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p2f.glb
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2f.glb kind=item \
#       roots=kit_repair,kit_hack,card_2,card_3,card_4,key_core,rent_tag
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2f.glb kind=resource \
#       roots=bat_lithium,fuel_can,pack_dural,pack_ti,core_zone,core_boss_2,core_boss_3,core_boss_4,part_power,\
#             part_milproc,geode
#
# ===== Договор с игрой (Babylon.js) — как у items_p1e.glb =====
# Корни в начале координат, начало — grip_r; узлы «<предмет>.<узел>». Материал — items_p2f. Светящиеся материалы
# (база — цвет выключенного из атласа, карта items_p2f_emit — цвет «горит», не белый; сила 2; мерцание и цвет по
# состоянию — игра: ядра в луте — холодный белый, в станке и работнике — янтарь): BatCharge, HackScreen, Card3Led,
# Card4Lines, KeyLines, ZoneGlow, BossGlow2, BossGlow3, BossGlow4, PowerLed, MilprocLed. RentTag — ленточка бирки
# отдельным материалом: база светлая, игра красит в цвет игрока-хозяина (baseColorFactor).
# Оси glTF: дном вниз, «лицом» к +Z glTF.
#   bat_lithium  — Body (корпус, торцы, ручки, BatCharge), Details; grip_r, grip_l (двумя руками, 1,5 с).
#   fuel_can     — Body (канистра, рёбра, ручки, горлышко), cap (откидная крышка), Details (рычажок); grip_r, cap.
#   kit_repair   — Body (скатка, завязки, инструменты, маслёнка); grip_r.
#   kit_hack     — Body (плата, планшет, экран HackScreen, рамка), Details (заклёпки, провода, крокодилы, антенна);
#                  grip_r.
#   pack_dural   — Body (рама, мешок, стропы); grip_r (верхняя перекладина), icon_view.
#   pack_ti      — Body (рама-платформа, баулы, стропы); grip_r, icon_view.
#   card_2 / card_3 / card_4 — Body (+ Details у card_2/3); grip_r, card_tip (край, которым вставляют/прикладывают:
#                  +Z пустышки — куда).
#   key_core     — Body (половинка кольца KeyLines, ободки, бородка); grip_r, join (центр кольца: вторая
#                  половинка — та же модель, повёрнутая на 180° вокруг вертикали (Y glTF) через join).
#   core_zone, core_boss_2 … 4 — Body (+ Details); grip_r, socket (низ — точка гнезда станка).
#   part_power   — Body (корпус, ручки, клеммы, PowerLed), Details (медные шапки клемм); grip_r, grip_l.
#   part_milproc — Body (корпус, рёбра, разъём, MilprocLed), Details (болты); grip_r.
#   geode        — Body (корка, полость, кристаллы); grip_r.
#   rent_tag     — Body (табличка RentTag, шнурок с петлёй и узлом), Details (люверс); grip_r, tag (совмещается
#                  с пустышкой tag вещи).
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT, items_p2 as Q

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p2'),
                       'items_p2f', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
G = ('BatCharge', 'HackScreen', 'Card3Led', 'Card4Lines', 'KeyLines', 'ZoneGlow', 'BossGlow2', 'BossGlow3',
     'BossGlow4', 'PowerLed', 'MilprocLed', 'RentTag')
IT.export_group('items_p2f', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p2f.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=False, samples=(8, 32), glow={g: g for g in G}, emit_strength=Q.GLOW_STRENGTH)

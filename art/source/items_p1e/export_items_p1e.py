# Выгрузка пакета 2д (находки P1) — контейнер art/export/items_p1e.glb: общий атлас 1024² (цвет × затенение), нормали 512²
# (черновое запекание, Mac перегружен).
#
# Запуск (после build_items_p1e.py, который сохраняет items_p1e.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p1e/items_p1e.blend --python art/source/items_p1e/export_items_p1e.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1e.glb kind=resource
# Превью карт и отчёт items_p1e_glb_report.json — в ITEMS_RENDERS/items_p1e/maps.
#
# ===== Договор с игрой (Babylon.js) — как у items_p0.glb =====
# Под корнем сцены — корни предметов (все в начале координат, без поворота, игровой масштаб); начало корня — хват
# grip_r. Имена узлов уникальны: «<предмет>.<узел>». Оси glTF: «лицом» к +Z glTF, дном вниз (−Y glTF).
# Материал сеток — items_p1e; свечение ядер — материалы BunkerCoreGlow и BossCoreGlow (база из атласа, свечение —
# карта items_p1e_emit, сила 3; цвет и мерцание задаёт игра: в луте — холодный белый, в станке и работнике — янтарь).
#   card_1      — Body (карта), Details (шнурок); grip_r (центр карты), card_tip (край, которым вставляют в
#                 считыватель: +Z пустышки — куда вставлять).
#   core_bunker — Body (кассета, ручка, кольцо-запор, окошко BunkerCoreGlow), ring (запорное кольцо; поворот вокруг оси
#                 окошка — +Z glTF), Details (болты); grip_r (ручка сверху), socket (низ — точка гнезда станка).
#   core_boss_1 — Body (щит-блок, грани, щель BossCoreGlow), Details (болты); grip_r, socket.
#   part_hermo  — Body (рейка, ригели, ступица), wheel (штурвал; поворот вокруг Z glTF), Details (болты);
#                 grip_r (обод штурвала).
#   parcel      — Body (коробка, лента), Details (наклейка-накладная); grip_r (центр), loot (точка обыска — центр
#                 крышки).
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1'),
                       'items_p1e', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
IT.export_group('items_p1e', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p1e.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=False, samples=(8, 32), glow={'BunkerCoreGlow': 'BunkerCoreGlow', 'BossCoreGlow': 'BossCoreGlow'}, emit_strength=2.0)

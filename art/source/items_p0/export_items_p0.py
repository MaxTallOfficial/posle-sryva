# Выгрузка мелочей героя P0 в игру — контейнер art/export/items_p0.glb (общий атлас мелочей 2048², нормали 1024²).
# Переделка 2026-12-06: самопал — по набору оружия (items_p2c/wpn_kit.py); у самопала, ammo_scrap и med_bandage —
# пустышка icon_view (ракурс значка, игра её не использует).
#
# Запуск (после build_items_p0.py, который сохраняет items_p0.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p0/items_p0.blend --python art/source/items_p0/export_items_p0.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p0.glb   (значки)
# Превью карт и отчёт items_p0_glb_report.json — в ITEMS_RENDERS/items_p0/maps (по умолчанию временная папка).
#
# ===== Договор с игрой (Babylon.js) =====
# Контейнер, как tools_hero.glb: под корнем сцены — корни предметов (bat_lead, core_simple, …), все в начале
# координат, без поворота, игровой масштаб; начало корня — хват grip_r. Имена всех узлов уникальны:
# «<предмет>.<узел>». Игра: LoadAssetContainerAsync → instantiateModelsToScene → оставить корень с нужным именем.
# Оси glTF предмета: мелочь «лицом» (наклейка, крышка) к +Z glTF, дном вниз (−Y glTF); у самопала ствол — +Z glTF,
# верх — +Y glTF.
# Материалы: items_p0 — все сетки (атлас цвет × затенение, нормали); CoreGlow — стекло ядра: база из того же атласа,
# свечение — карта items_p0_emit (белое — горящие точки рожицы), сила 3 (KHR_materials_emissive_strength); цвет
# свечения по состоянию задаёт игра: в луте холодный белый с мерцанием, в станке и работнике — янтарь.
# Узлы и пустышки:
#   bat_lead     — Body (корпус, крышка, клеммы, ремешок), Details (болты клемм, проволока ремешка);
#                  grip_r (середина левого бока), grip_l (середина правого бока). Двумя руками, 1,5 с.
#   core_simple  — Body (корпус, стекло CoreGlow, донце с контактами, ключ-выступ); grip_r (центр шайбы).
#                  Ключ-выступ смотрит в −Z glTF (назад): так ядро входит в core_socket станка.
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2'),
                       'items_p0', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
IT.export_group('items_p0', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p0.glb'), PREVIEW, size=2048,
                nsize=1024, glow={'CoreGlow': 'CoreGlow'}, emit_strength=3.0)

# Выгрузка пакета 4в (огнестрел и патроны P2) — контейнер art/export/items_p2c.glb: общий атлас 2048² (цвет ×
# затенение), нормали 1024². Переделка 2026-12-06: формы и материалы — build_items_p2c.py / wpn_kit.py; у каждого
# ствола и у ammo_cell добавлена пустышка icon_view (ракурс значка, игра её не использует).
#
# Запуск (после build_items_p2c.py, который сохраняет items_p2c.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p2c/items_p2c.blend --python art/source/items_p2c/export_items_p2c.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2c.glb kind=item
#   затем длинные с обрезкой (как в Minecraft, решение пользователя):
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2c.glb kind=item crop=auto roots=gun_army_rifle,gun_discharger,gun_pump_shotgun,gun_railgun,gun_smg_homemade,gun_ti_sniper
# Превью карт и отчёт items_p2c_glb_report.json — в ITEMS_RENDERS/items_p2c/maps.
#
# ===== Договор с игрой (Babylon.js) — как у items_p1a.glb =====
# Корни в начале координат, начало — grip_r; узлы «<предмет>.<узел>». Материал — items_p2c; свечение (база из
# атласа — цвет выключенного; карта items_p2c_emit — цвет «горит», не белый; сила 2, по состоянию — игра):
# DischargeArc (электроды разрядника), SensorEye (линза сенсора штурмовой), RailRing (кольца рельсовой — каждое в
# своём узле ring_N, зажигать по очереди), CellCharge (полоски заряда ячеек).
# Оси glTF: ствол +Z glTF, верх +Y glTF; пустышка muzzle: +Z — вдоль ствола. Патроны — дном вниз, лицом к +Z glTF.
#   gun_steel_pistol  — Body (рамка, рукоять), slide (затвор, мушка, болты: откат по −Z glTF), mag (вниз), Details
#                       (скоба, спуск); grip_r, muzzle, eject (справа), stow (hip_r).
#   gun_pump_shotgun  — Body, pump (цевьё: ход по −Z… glTF вдоль ствола назад-вперёд), Details; grip_r, grip_l (на
#                       помпе), muzzle, eject, stow (back_gun).
#   gun_smg_homemade  — Body (трубы, кожух, приклад, сервоприводы, блок), mag (влево, +X Blender), Details (провода,
#                       качалки, скоба); grip_r, grip_l (кожух), muzzle, eject, stow.
#   gun_army_rifle    — Body, mag (вниз), bipod (сошки: поворот вокруг X у переднего конца цевья — раскрыть вниз),
#                       Details; grip_r, grip_l, muzzle, eject, stow.
#   gun_discharger    — Body (ствол, изоляторы, банки, обмотка, электроды DischargeArc), cell (кассета снизу), Details;
#                       grip_r, grip_l, muzzle, fx_arc, stow.
#   gun_assault_rifle — Body (короб, кожух, сенсор SensorEye, антенна), mag (позади рукояти), Details; grip_r, grip_l,
#                       muzzle, eject, stow.
#   gun_ti_sniper     — Body, bolt (рукоять затвора, справа), Details; grip_r, grip_l, muzzle, eject, stow.
#   gun_railgun       — Body (рельсы, хомуты, блок процессора, приклад), ring_1 … ring_8 (кольца RailRing от казны к
#                       дулу), cell (кассета с полоской CellCharge), Details (золотые контакты); grip_r, grip_l, muzzle,
#                       stow.
#   ammo_ap           — Body (цинк, патроны), lid (крышка с ручкой: шарнир на заднем ребре, приоткрыта на 60°),
#                       Details (защёлка); grip_r (центр), icon_view.
#   ammo_w            — Body (пенал, пена, патроны), lid (откинутая крышка: шарнир на заднем ребре), Details; grip_r.
#   ammo_cell         — Body (держатель, ячейки), Details (полоски CellCharge); grip_r.
# fast_pack: сотни мелких островков (насечки, зубцы планок, рёбра) — вогнутая упаковка идёт больше часа; выпуклая
# даёт ту же заполненность атласа (отчёт ATLAS FILL в выводе).
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT, items_p2 as Q

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p2'),
                       'items_p2c', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
G = ('DischargeArc', 'SensorEye', 'RailRing', 'CellCharge')
IT.export_group('items_p2c', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p2c.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=True, glow={g: g for g in G}, emit_strength=Q.GLOW_STRENGTH)

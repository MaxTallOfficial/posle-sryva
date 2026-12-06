# Выгрузка пакета 2а (оружие и боеприпасы P1) — контейнер art/export/items_p1a.glb: общий атлас 2048² (цвет ×
# затенение), нормали 1024². Переделка 2026-12-06: обрез и винтовка — по набору оружия (items_p2c/wpn_kit.py), у
# стволов пустышка icon_view (ракурс значка, игра её не использует).
#
# Запуск (после build_items_p1a.py, который сохраняет items_p1a.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p1a/items_p1a.blend --python art/source/items_p1a/export_items_p1a.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1a.glb kind=item
#   затем длинные с обрезкой (как в Minecraft, решение пользователя):
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1a.glb kind=item crop=auto roots=wpn_machete,wpn_fireaxe,gun_hunting_rifle
# Превью карт и отчёт items_p1a_glb_report.json — в ITEMS_RENDERS/items_p1a/maps.
#
# ===== Договор с игрой (Babylon.js) — как у tools_t1.glb / items_p0.glb =====
# Под корнем сцены — корни предметов (все в начале координат, без поворота, игровой масштаб); начало корня — хват
# grip_r. Имена узлов уникальны: «<предмет>.<узел>». Материал всех сеток — items_p1a.
# Оси glTF: холодное — −Y к рабочему концу, +Y к концу рукояти, +Z — куда бьёт кромка; огнестрел — ствол +Z glTF,
# верх +Y glTF; мелочи — «лицом» к +Z glTF, дном вниз.
#   wpn_machete       — haft_b (рукоять: плашки, хвостовик; точка — grip_r), head (клинок с зубьями; точка — выход
#                       клинка из рукояти: на нуле клинок отламывается), Details (гвозди рукояти);
#                       пустышки grip_r, blade (+Z — куда рубит), stow (hip_l «в петле, клинком вниз»: оси как у
#                       tools_t1 — совместить stow с hip_l).
#   wpn_fireaxe       — haft_b (grip_r), haft_a (точка излома топорища), head (центр головы), Details (клин);
#                       пустышки grip_r (середина), grip_l (у пятки топорища), blade, stow (back_tool).
#   gun_sawnoff       — Body (колодка, рукоять с обмоткой), break (стволы, цевьё; шарнир — ось переломки, поворот
#                       вокруг X glTF: стволы вниз ≈ 35°), Details (спуск, скоба, ключ, резинка с патронами);
#                       пустышки grip_r, grip_l (цевьё), muzzle_r, muzzle_l, stow (back_gun).
#   gun_hunting_rifle — Body (ложа, ствол, прицел, ремень), bolt (затвор: поворот вокруг оси ствола и ход назад
#                       по +Z… −Z glTF), Details (скоба, спуск, мушка, проволока креплений, антабки);
#                       пустышки grip_r, grip_l, muzzle, eject (окно выброса, справа), fx_glint (линза прицела),
#                       stow (back_gun, стволом вверх).
#   ammo_steel        — Body (коробка), Details (бечёвка, узел); grip_r (центр).
#   thr_can_grenade   — Body (банка, проволока, фитиль), Details (махры фитиля); grip_r, fuse (кончик фитиля —
#                       искры).
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1'),
                       'items_p1a', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
IT.export_group('items_p1a', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p1a.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=False)

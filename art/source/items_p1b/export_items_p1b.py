# Выгрузка пакета 2б (снаряжение P1) — контейнер art/export/items_p1b.glb: общий атлас 1024² (цвет ×
# затенение), нормали 512² (черновое запекание, Mac перегружен; окончательное — 2048/1024, как tools_t1).
#
# Запуск (после build_items_p1b.py, который сохраняет items_p1b.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p1b/items_p1b.blend --python art/source/items_p1b/export_items_p1b.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p1b.glb kind=item
# Превью карт и отчёт items_p1b_glb_report.json — в ITEMS_RENDERS/items_p1b/maps.
#
# ===== Договор с игрой (Babylon.js) — как у tools_t1.glb / items_p0.glb =====
# Под корнем сцены — корни предметов (все в начале координат, без поворота, игровой масштаб); начало корня — хват
# grip_r. Имена узлов уникальны: «<предмет>.<узел>». Материал сеток — items_p1b (кроме стекла фонаря).
# Оси glTF: холодное — −Y к рабочему концу, +Y к концу рукояти, +Z — куда бьёт кромка; огнестрел — ствол +Z glTF,
# верх +Y glTF; мелочи — «лицом» к +Z glTF, дном вниз.
#   tool_rod_1    — Body (комель, хват с обмоткой, колодка катушки), reel (банка-катушка с ручкой; вращение вокруг X
#                   glTF), rod_1…rod_4 (кости удилища цепочкой: rod_2 — ребёнок rod_1 и т. д.; кольца на своих костях),
#                   Details (обвязка колодки); пустышки grip_r (у катушки), grip_l, tip (кончик — отсюда леска), stow.
#   bobber        — Body (пробка, перо), Details (леска, гайка-грузило); grip_r = начало = ватерлиния, line (верх пера —
#                   сюда приходит леска).
#   tool_cutter_1 — Body (труба, мотор с медью, редуктор, кожух-банка, боковая ручка), disc (диск: вращение вокруг Z
#                   glTF… оси шпинделя −Y Blender = +Z glTF), battery (батарея с клеммами — снимается), Details (хомут,
#                   провода); пустышки grip_r, grip_l (боковая ручка), disc (нижняя кромка диска — искры), stow.
#   tool_lantern  — Body (корпус, ободок, стекло, коробка батареи, хомут-клипса), Details (проволоки, провод);
#                   материал LanternGlow — стекло: база из атласа, свечение — карта items_p1b_emit (тёплый белый,
#                   цвет и силу задаёт игра; при ЭМИ гасить); пустышки grip_r = strap (крепление к strap_l), light
#                   (вершина конуса, свет по −Y Blender = +Z glTF).
#   pack_cloth    — Body (мешок, горловина, верёвка, лямки), Details (заплатка); grip_r (узел горловины).
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1'),
                       'items_p1b', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
IT.export_group('items_p1b', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p1b.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=False, samples=(8, 32), glow={'LanternGlass': 'LanternGlow'}, emit_strength=2.0)
# точка «кромка диска» не должна зваться как узел disc (задача 8 ревизии)
import runpy
runpy.run_path(os.path.join(ROOT_DIR, 'art', 'source', 'tripo', 'tool_cutter_1_fix.py'))

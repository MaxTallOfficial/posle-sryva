# Выгрузка пакета 4б (холодное оружие P2) — контейнер art/export/items_p2b.glb: общий атлас 2048² (цвет × затенение),
# нормали 1024² (черновое запекание).
#
# Запуск (после build_items_p2b.py, который сохраняет items_p2b.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p2b/items_p2b.blend --python art/source/items_p2b/export_items_p2b.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2b.glb kind=item
#   затем длинные с обрезкой (как в Minecraft, решение пользователя):
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2b.glb kind=item crop=auto roots=wpn_stun_baton,wpn_ti_hammer,wpn_w_breaker
# Превью карт и отчёт items_p2b_glb_report.json — в ITEMS_RENDERS/items_p2b/maps.
#
# ===== Договор с игрой (Babylon.js) — как у items_p1a.glb =====
# Корни предметов в начале координат, начало — grip_r; узлы «<предмет>.<узел>». Материал — items_p2b; свечение —
# BatonArc (кончики рогов электродубинки: база — медь из атласа, свечение — карта items_p2b_emit, холодный
# бело-голубой, сила 2; мерцание задаёт игра). Оси glTF: −Y к рабочему концу, +Y к концу рукояти, +Z — куда бьёт.
#   wpn_steel_blade — haft_b (рукоять: накладки, обмотка; точка — grip_r), head (клинок с гардой; точка — гарда:
#                     на нуле клинок отламывается), Details (болты); пустышки grip_r, blade, stow (hip_l).
#   wpn_stun_baton  — Body (труба, рукоять, банка, провода, рога), Details (хомуты); пустышки grip_r, head (точка
#                     удара), fx_arc (между рогами — дуга), stow (hip_l).
#   wpn_ti_hammer   — haft_b (grip_r), haft_a (излом трубы), head (короб, бойки), Details (болты); пустышки grip_r,
#                     grip_l, head (боёк), stow (back_tool, головой вверх у правого плеча).
#   wpn_w_breaker   — Body (древко, наконечники, обмотки), Details; пустышки grip_r (задний хват), grip_l
#                     (передний), tip (передний наконечник), stow (back_tool).
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT, items_p2 as Q

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p2'),
                       'items_p2b', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
IT.export_group('items_p2b', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p2b.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=False, glow={'BatonArc': 'BatonArc'},
                emit_strength=Q.GLOW_STRENGTH)

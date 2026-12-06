# Выгрузка инструментов и холодного оружия тира 0–1 (поток 2) — контейнер art/export/tools_t1.glb:
# общий атлас 2048² (цвет × затенение; ≈ 900–1000 px/м, как у tools_hero.glb), нормали 1024².
#
# Запуск (после build_tools_t1.py, который сохраняет tools_t1.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/tools_t1/tools_t1.blend --python art/source/tools_t1/export_tools_t1.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/tools_t1.glb crop=auto   (значки, обрезанный кадр)
# Превью карт и отчёт tools_t1_glb_report.json — в ITEMS_RENDERS/tools_t1/maps (по умолчанию временная папка).
#
# ===== Договор с игрой (Babylon.js) — как у tools_hero.glb (шапка art/source/tools_stone/export_tools_stone.py) =====
# Контейнер: под корнем сцены корни предметов tool_axe_rusty, tool_axe_1, tool_pick_1, tool_shovel_1, wpn_pipe — все в
#   начале координат (лежат друг в друге), без поворота, игровой масштаб; начало корня — хват grip_r. Имена узлов
#   уникальны: «<предмет>.<узел>». Игра берёт предмет так же, как из tools_hero.glb.
# Оси glTF предмета: −Y — вдоль рукояти к рабочему концу, +Y — к концу рукояти; +Z — куда бьёт рабочая кромка
#   (лезвие, клюв, угольник трубы; у лопаты — ребро полотна, копает она в −Y); ±X — плоские стороны.
# В руках: топоры и кирка — корень в hand_r без поворота (grip_r — середина рукояти, grip_l — у конца);
#   лопата — как tool_shovel_wood (поворот −90° вокруг X гнезда; grip_r — Т-ручка, grip_l — середина черенка);
#   труба — одной правой у конца (grip_r), без поворота, как топор.
# Пустышки (оси glTF — в отчёте tools_t1_glb_report.json, поле empties_gltf):
#   blade (топоры, лопата), tip (кирка), head (труба — середина угольника): +Z — направление удара;
#   step (лопата) — куда ставится подошва: верхняя кромка полотна сбоку от тулейки;
#   stow — гнездо покоя: топоры, кирка, лопата — back_tool (как у tools_hero.glb); труба — hip_l «за поясом,
#     угольником вверх»: оси stow те же, игре — совместить stow с hip_l (предложение, подтвердить с моделью героя).
# Узлы поломки: haft_b — неподвижная часть рукояти (точка — grip_r); haft_a — часть рукояти у головы (точка — место
#   излома); head — голова (точка — центр головы). У ржавого топора излом — по трещине под изолентой; у трубы —
#   на середине («угольник трескается» — head отлетает). Материал у всех сеток — tools_t1. Узла Details нет.
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2'),
                       'tools_t1', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
IT.export_group('tools_t1', items, os.path.join(ROOT_DIR, 'art', 'export', 'tools_t1.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=4, samples=(8, 32))

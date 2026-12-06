# Выгрузка пакета 4а (старшие инструменты P2) — контейнер art/export/items_p2a.glb: общий атлас 2048² (цвет ×
# затенение), нормали 1024² (черновое запекание; окончательное — 2048/1024, как tools_t1).
#
# Запуск (после build_items_p2a.py, который сохраняет items_p2a.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p2a/items_p2a.blend --python art/source/items_p2a/export_items_p2a.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2a.glb kind=item
# Превью карт и отчёт items_p2a_glb_report.json — в ITEMS_RENDERS/items_p2a/maps.
#
# ===== Договор с игрой (Babylon.js) — как у tools_t1.glb / items_p1a.glb =====
# Под корнем сцены — корни предметов (все в начале координат, без поворота, игровой масштаб); начало корня — хват
# grip_r. Имена узлов уникальны: «<предмет>.<узел>». Материал сеток — items_p2a; свечение — CutterArc (сопло
# резака: дуга), ChargeStrip (полоска заряда литиевого блока): база из атласа (цвет выключенного), свечение —
# карта items_p2a_emit (цвет «горит», не белый), сила 2; силу по состоянию задаёт игра.
# Оси glTF: −Y к рабочему концу, +Y к концу рукояти, +Z — куда бьёт кромка (у лопат — лицо полотна −X).
#   tool_axe_2 / _2p / _3 — haft_b (grip_r), haft_a (точка излома), head (центр головы), Details (болты, клин);
#                    пустышки grip_r, grip_l (у конца топорища), blade (+Z — куда рубит), stow (back_tool).
#   tool_pick_2 / _2p / _3 — то же; вместо blade — tip (кончик клюва).
#   tool_shovel_2 / _2p — haft_b (D-ручка, черенок до излома), haft_a, head (тулейка и полотно), Details (заклёпки);
#                    пустышки grip_r (перекладина D-ручки), grip_l, blade (низ полотна), step (куда ставится нога),
#                    stow.
#   tool_rod_2     — Body (рукоять, катушка-корпус, комель), reel (шпуля и ручка: вращение вокруг оси удилища,
#                    Y glTF), rod_1 … rod_4 (колена-кости, вложены по цепочке; точка — замок колена), Details;
#                    пустышки grip_r, grip_l, tip (от него идёт леска к bobber_2.line), stow.
#   tool_rod_2_folded — Body, reel, Details; grip_r, stow (сложенная до 0,9 м — на спине).
#   bobber_2       — Body, Details (ушко); grip_r (ватерлиния), line (верх антенны — леска).
#   tool_cutter_2p — Body (горелка, сопло, свечение CutterArc на кончике), cable (кабель из торца рукояти),
#                    battery (литиевый блок с клипсой и полоской ChargeStrip — на пояс героя), Details (курок,
#                    скоба); пустышки grip_r, grip_l (левая держит кабель), nozzle (+Z — куда бьёт дуга), stow.
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT, items_p2 as Q

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p2'),
                       'items_p2a', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
IT.export_group('items_p2a', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p2a.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=False, samples=(8, 32), glow={'CutterArc': 'CutterArc', 'ChargeStrip': 'ChargeStrip'},
                emit_strength=Q.GLOW_STRENGTH)

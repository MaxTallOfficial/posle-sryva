# Выгрузка пакета 4г (гранаты, приманки, заряды P2) — контейнер art/export/items_p2d.glb: общий атлас 2048² (цвет ×
# затенение), нормали 1024² (черновое запекание).
#
# Запуск (после build_items_p2d.py, который сохраняет items_p2d.blend; отдельным процессом — файл открывается):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/items_p2d/items_p2d.blend --python art/source/items_p2d/export_items_p2d.py --python-exit-code 1
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p2d.glb
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2d.glb kind=item \
#       roots=thr_noise_lure,thr_emp,thr_emp_trap,thr_charge
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/items_p2d.glb kind=resource \
#       roots=thr_smoke,thr_thermite
#
# ===== Договор с игрой (Babylon.js) — как у items_p1a.glb =====
# Корни в начале координат, начало — grip_r; узлы «<предмет>.<узел>». Материал — items_p2d; свечение (база —
# цвет выключенного из атласа, карта items_p2d_emit — цвет «горит», сила 2; мигание задаёт игра): LureLed (голубой
# светодиод приманки), EmpCrystal (кристалл ЭМИ), TrapLed («взведено»), ChargeLed (холодный белый, чаще к взрыву).
# Оси glTF: дном вниз, «лицом» к +Z glTF.
#   thr_noise_lure — Body (шайба, батарея, LureLed), Details (изолента); grip_r, led, fx_rings.
#   thr_smoke      — Body (банка, крышка, шнур), pin (колпачок с кольцом — срывается), Details (цепочка);
#                    grip_r, pin, fx_smoke.
#   thr_emp        — Body (катушка, окошко, кристалл EmpCrystal, ручка-банка), Details (выводы); grip_r (на ручке),
#                    core_glow, fx_wave.
#   thr_emp_trap   — Body (катушка, ноги, плата, TrapLed), plate (нажимная пластина: проседает по −Y glTF), Details
#                    (стойка, антенна); grip_r, led, plate, fx_wave.
#   thr_thermite   — Body (фляга), cap (колпачок-запал — срывается), Details; grip_r, cap, fx_burn.
#   thr_charge     — Body (кирпич, лента, взрыватель, ChargeLed), switch (тумблер: поворот вокруг X glTF), Details
#                    (провода); grip_r, switch, led.
import bpy, os, sys
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import items_s2 as IT, items_p2 as Q

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('ITEMS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2p2'),
                       'items_p2d', 'maps')
os.makedirs(PREVIEW, exist_ok=True)
items = bpy.context.scene['items'].split(',')
G = ('LureLed', 'EmpCrystal', 'TrapLed', 'ChargeLed')
IT.export_group('items_p2d', items, os.path.join(ROOT_DIR, 'art', 'export', 'items_p2d.glb'), PREVIEW, size=2048,
                nsize=1024, margin_px=3, fast_pack=False, glow={g: g for g in G}, emit_strength=Q.GLOW_STRENGTH)

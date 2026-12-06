# Торговый терминал — terminal (Каталог 2.1; ТЗ 4.2): постамат корпорации — белый пластиковый шкаф с ячейками,
# экран чёрного стекла; караванщики прикрутили антенну, козырёк из жести и жестяной флажок (поднимается, когда
# пришёл караван). Модель 1,8 × 0,8 × 2,2 м; площадка 2 × 1,5 м → 2 × 1 клетки = 3 × 1,5 м.
# Тона: выгоревший тёплый белый #ECEDE7 / графит, чёрное стекло, тёмные ячейки / бирюзовая линейка доставки на
# дверцах и холодный свет экрана. Износ: корпус заброшенный, заплаты караванщиков — рабочие.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/terminal/build_terminal.py          (→ terminal.blend)
#   Blender -b art/source/terminal/terminal.blend --python art/source/terminal/export_terminal.py
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots.py -- art/export/terminal.glb cells=2x1
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/terminal.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo
from lib.nodes import hx

K.reset()
B = K.Building('terminal', cells=(2, 1))
K.PAL['white'] = ('plastic_ivory', '#E6E7E0', 0.15, 0.6,
                  dict(under='#9C9C94', fade='#F0F0EA', peel=dict(thr=0.66, scale=1.5, col='#8A8A84')), {})
m = K.mats('white', 'graphite', 'teal', 'corr', 'steel', 'rust', 'rubber', 'stone', 'red')
m['screen'] = K.mat('glass', name='Screen', emit=('#7FE6E0', 0.0), gloss=0.6)
rnd = random.Random(3)

W, D, H, Y0 = 1.8, 0.62, 2.0, 0.0     # корпус: ширина, глубина, высота; лицо — y = Y0 − D/2
FY = Y0 - D / 2
B.add('plinth', K.box((W + 0.08, D + 0.08, 0.12), (0, Y0, 0.06), r=0.02), m['graphite'])
B.add('body', K.box((W, D, H - 0.12), (0, Y0, 0.12 + (H - 0.12) / 2), r=0.03), m['white'])
B.add('top', K.box((W + 0.04, D + 0.04, 0.06), (0, Y0, H + 0.03), r=0.02), m['white'])

# ---------- ячейки ----------
doors, stripes = [], []
cols = [(-0.86, -0.46), (-0.44, -0.04), (0.46, 0.86)]
rows = [(0.18, 0.52), (0.54, 0.88), (0.90, 1.24), (1.26, 1.60), (1.62, 1.92)]
CELL_OPEN = (2, 1)          # эта ячейка открывается (правая колонка, вторая снизу)
for ci, (x0, x1) in enumerate(cols):
    for ri, (z0, z1) in enumerate(rows):
        if (ci, ri) == CELL_OPEN:
            continue
        doors.append(K.box((x1 - x0 - 0.02, 0.03, z1 - z0 - 0.02), ((x0 + x1) / 2, FY - 0.012, (z0 + z1) / 2), r=0.006))
        stripes.append(K.box((x1 - x0 - 0.04, 0.012, 0.035), ((x0 + x1) / 2, FY - 0.03, z1 - 0.06)))
B.add('doors', K.merge(*doors), m['graphite'])
B.add('stripes', K.merge(*stripes), m['teal'])
# открывающаяся ячейка: шарнир по левой кромке
x0, x1 = cols[CELL_OPEN[0]]
z0, z1 = rows[CELL_OPEN[1]]
B.add('cell_hole', K.box((x1 - x0 - 0.03, 0.02, z1 - z0 - 0.03), ((x0 + x1) / 2, FY + 0.005, (z0 + z1) / 2)),
      m['graphite'])
B.node('cell_door', (x0 + 0.01, FY - 0.03, (z0 + z1) / 2))
B.add('cell_door', K.merge(K.box((x1 - x0 - 0.02, 0.03, z1 - z0 - 0.02), ((x0 + x1) / 2, FY - 0.012, (z0 + z1) / 2),
                                 r=0.006)), m['graphite'], 'cell_door')
B.add('cell_stripe', K.box((x1 - x0 - 0.04, 0.012, 0.035), ((x0 + x1) / 2, FY - 0.03, z1 - 0.06)), m['teal'],
      'cell_door')

# ---------- экран и щель выдачи ----------
SX = 0.21
B.add('screen_frame', K.merge(K.box((0.44, 0.06, 0.5), (SX, FY - 0.02, 1.32), r=0.02),
                              K.box((0.3, 0.05, 0.12), (SX, FY - 0.02, 0.86), r=0.01),
                              K.box((0.36, 0.08, 0.2), (SX, FY - 0.03, 0.45), r=0.02)), m['graphite'])
B.node('screen', (SX, FY - 0.055, 1.33))
B.add('screen', K.box((0.36, 0.012, 0.4), (SX, FY - 0.05, 1.33)), m['screen'], 'screen')
B.add('keypad', K.merge(*[K.box((0.05, 0.015, 0.03), (SX - 0.08 + i * 0.08, FY - 0.05, 0.84 + j * 0.04))
                          for i in range(3) for j in range(2)]), m['white'])

# ---------- заплаты караванщиков: козырёк из жести, антенна, флажок ----------
M = Matrix.Translation((0, FY - 0.32, H + 0.24)) @ Matrix.Rotation(math.radians(-14), 4, 'X')
B.add('visor', K.corrugated(W + 0.3, D + 0.5, M), m['corr'])
B.add('visor_brackets', K.merge(*[K.beam((x, FY + 0.15, H + 0.05), (x, FY - 0.25, H + 0.22), 0.03)
                                  for x in (-0.8, 0.0, 0.8)]), m['rust'])
B.add('antenna', K.merge(K.cyl((0.72, Y0 + 0.2, H + 0.25), (0.72, Y0 + 0.2, H + 1.05), 0.012, 5),
                         K.box((0.08, 0.08, 0.1), (0.72, Y0 + 0.2, H + 0.25))), m['steel'])
B.add('antenna_wire', K.tube([(0.72, Y0 + 0.2, H + 0.3), (0.9, Y0 + 0.26, H - 0.2), (0.93, Y0 + 0.2, 0.8),
                              (0.9, Y0 + 0.1, 0.15)], 0.008, 4), m['rubber'])
# флажок на правом боку: ось шарнира — X (поднимается из горизонтали вверх)
FXW = W / 2 + 0.03
B.add('flag_mount', K.box((0.04, 0.08, 0.08), (FXW, Y0 - 0.1, 1.2)), m['rust'])
B.node('flag', (FXW + 0.03, Y0 - 0.1, 1.2))
B.add('flag', K.merge(K.beam((FXW + 0.03, Y0 - 0.1, 1.2), (FXW + 0.03, Y0 - 0.1 - 0.42, 1.2), 0.025),
                      K.box((0.012, 0.18, 0.13), (FXW + 0.03, Y0 - 0.1 - 0.5, 1.2))), m['red'], 'flag')
# камни у основания (подложены под перекошенный угол)
B.add('stones', K.merge(K.box((0.3, 0.25, 0.1), (-0.85, FY + 0.02, 0.04), r=0.03, rot=(0, 0, 18)),
                        K.box((0.24, 0.22, 0.09), (0.88, FY + 0.05, 0.035), r=0.03, rot=(0, 0, -12))), m['stone'])

# ---------- пустышки ----------
B.empty('use', (SX, FY - 0.6, 0), K.FACE_N)
B.empty('bubble', (0.0, Y0, H + 1.35))

B.save(os.path.join(HERE, 'terminal.blend'))

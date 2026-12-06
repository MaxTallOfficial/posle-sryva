# Торговый терминал — terminal (Каталог 2.1; ТЗ 4.2): постамат корпорации — белый пластиковый шкаф с ячейками,
# экран чёрного стекла; караванщики прикрутили антенну, козырёк из жести и жестяной флажок (поднимается, когда
# пришёл караван). Модель 1,8 × 0,8 × 2,2 м; площадка 2 × 1,5 м → 2 × 1 клетки = 3 × 1,5 м.
# Тона: выгоревший тёплый белый #ECEDE7 / графит, чёрное стекло, тёмные ячейки / бирюзовая линейка доставки на
# дверцах и холодный свет экрана. Износ: корпус заброшенный, заплаты караванщиков — рабочие.
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq), фаски в 2 сегмента, рисунок фактур ярче; на дверцах ручки-
# выемки и таблички номеров, шапка-вывеска с полосой линейки, рамка экрана с камерой, картоприёмником и щелью чека,
# жалюзи на боках, опоры-регуляторы, на левом боку заплата из профлиста на заклёпках, антенна-«волновой канал»
# с рамой и растяжкой, кабель в гофре; бюджет 4–9 тыс.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/terminal/build_terminal.py                                      (→ terminal.blend)
#   $T/brun.sh -f art/source/terminal/terminal.blend art/source/terminal/export_terminal.py (→ art/export/terminal.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/terminal.glb cells=2x1 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/terminal.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo
from lib.nodes import hx

K.reset()
K.hq()
B = K.Building('terminal', cells=(2, 1))
K.PAL['white'] = ('plastic_ivory', '#E6E7E0', 0.15, 0.6,
                  dict(under='#9C9C94', fade='#F0F0EA', peel=dict(thr=0.66, scale=1.5, col='#8A8A84')), {})
m = K.mats('white', 'graphite', 'teal', 'corr', 'steel', 'rust', 'rubber', 'stone', 'red', 'glass')
m['screen'] = K.mat('glass', name='Screen', emit=('#7FE6E0', 0.0), gloss=0.6)
rnd = random.Random(3)

W, D, H, Y0 = 1.8, 0.62, 2.0, 0.0     # корпус: ширина, глубина, высота; лицо — y = Y0 − D/2
FY = Y0 - D / 2
B.add('plinth', K.box((W + 0.08, D + 0.08, 0.12), (0, Y0, 0.06), r=0.02), m['graphite'])
B.add('body', K.box((W, D, H - 0.12), (0, Y0, 0.12 + (H - 0.12) / 2), r=0.03), m['white'])
B.add('top', K.box((W + 0.04, D + 0.04, 0.06), (0, Y0, H + 0.03), r=0.02), m['white'])
# шапка-вывеска над ячейками: выступающий короб с полосой линейки доставки
B.add('header', K.box((W - 0.04, 0.07, 0.1), (0, FY - 0.03, H - 0.06), r=0.015), m['white'])
B.add('header_stripe', K.box((W - 0.2, 0.012, 0.035), (0, FY - 0.07, H - 0.06), r=0.004), m['teal'])
# опоры-регуляторы под цоколем
B.add('feet', K.merge(*[K.disc((sx * (W / 2 - 0.05), Y0 + sy * (D / 2 - 0.05), 0.015), 0.04, 0.03, 'Z')
                        for sx in (-1, 1) for sy in (-1, 1)]), m['steel'], smooth=True)
# жалюзи вентиляции на обоих боках
B.add('vents', K.merge(*[K.box((0.03, 0.34, 0.025), (sx * (W / 2 + 0.008), Y0 + 0.02, 1.55 + k * 0.05), r=0.006,
                               rot=(0, sx * 25, 0)) for sx in (-1, 1) for k in range(5)]), m['graphite'])
# заплата караванщиков на левом боку: кусок профлиста на заклёпках поверх пролома
Mp = (Matrix.Translation((-W / 2 - 0.012, Y0 - 0.22, 0.45)) @ Matrix.Rotation(math.radians(90), 4, 'Y') @
      Matrix.Rotation(math.radians(-90), 4, 'Z') @ Matrix.Rotation(math.radians(3), 4, 'Z'))
B.add('side_patch', K.corrugated(0.5, 0.48, Mp @ Matrix.Rotation(math.radians(180), 4, 'Y'), period=0.1, height=0.02),
      m['corr'])
B.add('patch_rivets', K.merge(*[K.box((0.02, 0.025, 0.025), (-W / 2 - 0.035, Y0 - 0.22 + dy, 0.45 + dz))
                                for dy in (0.03, 0.44) for dz in (0.04, 0.24, 0.44)]), m['rust'])

# ---------- ячейки ----------
doors, stripes, pulls, plates = [], [], [], []
cols = [(-0.86, -0.46), (-0.44, -0.04), (0.46, 0.86)]
rows = [(0.18, 0.52), (0.54, 0.88), (0.90, 1.24), (1.26, 1.60), (1.62, 1.92)]
CELL_OPEN = (2, 1)          # эта ячейка открывается (правая колонка, вторая снизу)
for ci, (x0, x1) in enumerate(cols):
    for ri, (z0, z1) in enumerate(rows):
        if (ci, ri) == CELL_OPEN:
            continue
        doors.append(K.box((x1 - x0 - 0.02, 0.03, z1 - z0 - 0.02), ((x0 + x1) / 2, FY - 0.012, (z0 + z1) / 2), r=0.006))
        stripes.append(K.box((x1 - x0 - 0.04, 0.012, 0.035), ((x0 + x1) / 2, FY - 0.03, z1 - 0.06)))
        pulls.append(K.box((0.1, 0.02, 0.03), (x1 - 0.09, FY - 0.03, (z0 + z1) / 2 - 0.04), r=0.006))
        plates.append(K.box((0.07, 0.008, 0.045), (x0 + 0.06, FY - 0.03, (z0 + z1) / 2 + 0.03)))
B.add('doors', K.merge(*doors), m['graphite'])
B.add('stripes', K.merge(*stripes), m['teal'])
B.add('door_pulls', K.merge(*pulls), m['steel'])
B.add('number_plates', K.merge(*plates), m['white'])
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
B.add('keypad', K.merge(*[K.box((0.05, 0.015, 0.03), (SX - 0.08 + i * 0.08, FY - 0.05, 0.84 + j * 0.04), r=0.005)
                          for i in range(3) for j in range(2)]), m['white'])
# камера над экраном, картоприёмник и щель чека
B.add('cam_lens', K.merge(K.disc((SX, FY - 0.055, 1.62), 0.03, 0.02, 'Y'), K.disc((SX, FY - 0.065, 1.62), 0.017, 0.012, 'Y')),
      m['glass'], smooth=True)
B.add('card_slot', K.merge(K.box((0.13, 0.04, 0.05), (SX + 0.1, FY - 0.06, 0.98), r=0.01),
                           K.box((0.16, 0.03, 0.02), (SX - 0.08, FY - 0.055, 0.98), r=0.005)), m['white'])
B.add('slot_mouth', K.box((0.26, 0.02, 0.05), (SX, FY - 0.07, 0.46), r=0.008), m['glass'])

# ---------- заплаты караванщиков: козырёк из жести, антенна, флажок ----------
M = Matrix.Translation((0, FY - 0.32, H + 0.24)) @ Matrix.Rotation(math.radians(-14), 4, 'X')
B.add('visor', K.corrugated(W + 0.3, D + 0.5, M), m['corr'])
B.add('visor_brackets', K.merge(*[K.beam((x, FY + 0.15, H + 0.05), (x, FY - 0.25, H + 0.22), 0.03, r=0.004)
                                  for x in (-0.8, 0.0, 0.8)],
                                *[K.beam((x, FY + 0.12, H + 0.06), (x, FY + 0.12, H + 0.0), 0.05, 0.04)
                                  for x in (-0.8, 0.0, 0.8)]), m['rust'])
# антенна «волновой канал»: мачта, траверса, вибратор и директоры
AX_, AY_ = 0.72, Y0 + 0.2
ant = [K.cyl((AX_, AY_, H + 0.25), (AX_, AY_, H + 1.1), 0.016),
       K.cyl((AX_, AY_ - 0.35, H + 1.05), (AX_, AY_ + 0.3, H + 1.05), 0.012)]
for k, (y, w) in enumerate(((-0.3, 0.3), (-0.17, 0.34), (-0.04, 0.38), (0.12, 0.46), (0.26, 0.5))):
    ant.append(K.box((w, 0.012, 0.012), (AX_, AY_ + y, H + 1.05)))
B.add('antenna', K.merge(*ant, K.box((0.08, 0.08, 0.1), (AX_, AY_, H + 0.25), r=0.01)), m['steel'], smooth=True)
B.add('antenna_clamp', K.merge(K.disc((AX_, AY_, H + 0.32), 0.03, 0.04, 'Z'), K.disc((AX_, AY_, H + 0.6), 0.03, 0.04, 'Z')),
      m['rust'], smooth=True)
B.add('antenna_wire', K.tube([(AX_, AY_, H + 0.3), (0.9, Y0 + 0.26, H - 0.2), (0.93, Y0 + 0.2, 0.8),
                              (0.9, Y0 + 0.1, 0.15), (0.95, Y0 + 0.05, 0.02)], 0.01), m['rubber'], smooth=True)
# флажок на правом боку: ось шарнира — X (поднимается из горизонтали вверх)
FXW = W / 2 + 0.03
B.add('flag_mount', K.merge(K.box((0.04, 0.08, 0.08), (FXW, Y0 - 0.1, 1.2), r=0.008),
                            K.cyl((FXW, Y0 - 0.1, 1.2), (FXW + 0.05, Y0 - 0.1, 1.2), 0.018)), m['rust'], smooth=True)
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

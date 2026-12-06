# Станок ур. 1 — assembly_rig_1 (Каталог 2.5; ТЗ): автомастерская под открытым небом — П-образная сварная рама
# из труб с ручной жёлтой талью (на крюке собирают корпус работника — сам корпус отдельная модель работника),
# дощатый настил, стол с тисками, ящик для ядра с мягкой подложкой (гнездо светится янтарём), на лапах рамы —
# камни-грузы (рецепт: 60 досок, 40 камня, 20 железа). Высота 3,5 м.
# Площадка по ТЗ 6 × 5 м → 4 × 3 клетки = 6 × 4,5 м.
# Тона: светлый настил и стол / тёмная рама / жёлтая таль, янтарь ядра при сборке. Износ «рабочее».
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/assembly_rig_1/build_assembly_rig_1.py
#   Blender -b art/source/assembly_rig_1/assembly_rig_1.blend --python art/source/assembly_rig_1/export_assembly_rig_1.py
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots.py -- art/export/assembly_rig_1.glb cells=4x3
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/assembly_rig_1.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
B = K.Building('assembly_rig_1', cells=(4, 3))
m = K.mats('plank', 'plank_v', 'old', 'dark', 'steel', 'steel_l', 'yellow', 'stone', 'rubber', 'cloth', 'rust',
           'graphite')
m['glow'] = K.mat('rust', name='CoreGlow', emit=('#FFB030', 0.0))
rnd = random.Random(11)

# ---------- дощатый настил ----------
DX0, DX1, DY0, DY1 = -2.7, 1.2, -1.9, 1.9
boards = []
n = 13
for i in range(n):
    w = (DY1 - DY0) / n
    y = DY0 + w / 2 + i * w
    boards.append(K.box((DX1 - DX0 + rnd.uniform(-0.1, 0.1), w - 0.015, 0.04), ((DX0 + DX1) / 2 + rnd.uniform(-0.05, 0.05), y, 0.1)))
B.add('deck', K.merge(*boards), m['plank'])
B.add('deck_joists', K.merge(*[K.beam((x, DY0, 0.04), (x, DY1, 0.04), 0.1, 0.08) for x in (-2.5, -0.75, 1.0)]),
      m['dark'])

# ---------- П-рама: две А-образные стойки и верхняя балка ----------
GX, GZ, CY = 1.75, 3.35, 0.0
CX = -0.75
frame = []
for s in (-1, 1):
    x = CX + s * GX
    frame.append(K.cyl((x, CY - 0.9, 0.12), (x, CY, GZ), 0.06, 8))
    frame.append(K.cyl((x, CY + 0.9, 0.12), (x, CY, GZ), 0.06, 8))
    frame.append(K.cyl((x, CY - 0.55, 1.2), (x, CY + 0.55, 1.2), 0.04, 6))
    frame.append(K.box((0.22, 0.22, 0.04), (x, CY - 0.9, 0.14)))
    frame.append(K.box((0.22, 0.22, 0.04), (x, CY + 0.9, 0.14)))
B.add('frame_legs', K.merge(*frame), m['steel'])
B.add('frame_beam', K.merge(K.box((2 * GX + 0.4, 0.16, 0.2), (CX, CY, GZ + 0.1), r=0.01),
                            K.beam((CX - GX, CY, GZ - 0.5), (CX - GX + 0.5, CY, GZ), 0.06),
                            K.beam((CX + GX, CY, GZ - 0.5), (CX + GX - 0.5, CY, GZ), 0.06)), m['steel'])
# камни-грузы на лапах
st = []
for s in (-1, 1):
    for yy in (-0.9, 0.9):
        for k in range(2):
            r = rnd.uniform(0.12, 0.16)
            bm = geo.bm_ico(r, 1, squash=0.7)
            geo.move(bm, Vector((CX + s * GX + rnd.uniform(-0.1, 0.1) + (0.18 if k else -0.18) * s, CY + yy, 0.18 + r * 0.5)))
            st.append(bm)
B.add('weights', K.merge(*st), m['stone'])

# ---------- таль: корпус на балке, цепь, крюк ----------
HZ = GZ - 0.05
B.node('hoist', (CX, CY, HZ))
B.add('hoist_body', K.merge(K.box((0.3, 0.22, 0.32), (CX, CY, HZ - 0.3), r=0.04),
                            K.disc((CX, CY - 0.14, HZ - 0.3), 0.17, 0.05, 'Y', 14)), m['yellow'], 'hoist')
B.add('hoist_hanger', K.merge(K.box((0.08, 0.08, 0.16), (CX, CY, HZ - 0.08))), m['graphite'], 'hoist')
# ручная цепь — петля сбоку
B.add('hand_chain', K.merge(K.cyl((CX - 0.03, CY - 0.17, HZ - 0.4), (CX - 0.03, CY - 0.17, 1.2), 0.012, 4),
                            K.cyl((CX + 0.03, CY - 0.17, HZ - 0.4), (CX + 0.03, CY - 0.17, 1.15), 0.012, 4)),
      m['steel'], 'hoist')
CHZ = 1.65                               # низ грузовой цепи, крюк
B.node('chain', (CX, CY, HZ - 0.46), parent='hoist')
links = []
z = HZ - 0.48
k = 0
while z > CHZ + 0.1:
    if k % 2:
        links.append(K.box((0.012, 0.05, 0.08), (CX, CY, z)))
    else:
        links.append(K.box((0.05, 0.012, 0.08), (CX, CY, z)))
    z -= 0.07
    k += 1
B.add('chain', K.merge(*links), m['steel'], 'chain')
B.node('hook', (CX, CY, CHZ), parent='chain')
hook = IT.bm_sweep([Vector(p) for p in ((CX, CY, CHZ + 0.06), (CX, CY, CHZ - 0.1), (CX + 0.06, CY, CHZ - 0.16),
                                         (CX + 0.11, CY, CHZ - 0.1), (CX + 0.1, CY, CHZ - 0.05))], 0.018, seg=6,
                   up=(0, 1, 0))
B.add('hook', K.merge(hook, K.box((0.07, 0.07, 0.1), (CX, CY, CHZ + 0.08))), m['steel'], 'hook')

# ---------- стол с тисками и ящик ядра (правый передний угол) ----------
TX, TY, TZ = 2.05, -1.05, 0.9
legs = [K.beam((TX + dx, TY + dy, 0), (TX + dx, TY + dy, TZ - 0.04), 0.07)
        for dx in (-0.55, 0.55) for dy in (-0.3, 0.3)]
legs.append(K.beam((TX - 0.55, TY + 0.3, 0.3), (TX + 0.55, TY + 0.3, 0.3), 0.05))
B.add('table_legs', K.merge(*legs), m['old'])
B.add('table_top', K.merge(*[K.box((1.3, 0.24, 0.05), (TX, TY - 0.25 + i * 0.25, TZ - 0.02)) for i in range(3)]),
      m['plank'])
B.add('vise', K.merge(K.box((0.14, 0.2, 0.08), (TX - 0.42, TY - 0.25, TZ + 0.05)),
                      K.box((0.16, 0.05, 0.12), (TX - 0.42, TY - 0.37, TZ + 0.07)),
                      K.box((0.16, 0.05, 0.12), (TX - 0.42, TY - 0.15, TZ + 0.07)),
                      K.cyl((TX - 0.42, TY - 0.4, TZ + 0.06), (TX - 0.42, TY - 0.5, TZ + 0.06), 0.015, 6),
                      K.cyl((TX - 0.5, TY - 0.5, TZ + 0.06), (TX - 0.34, TY - 0.5, TZ + 0.06), 0.01, 5)), m['steel'])
# ящик ядра: деревянный ящик, мягкая подложка, гнездо
BX, BY = TX + 0.22, TY - 0.05
B.add('core_box', K.merge(K.box((0.46, 0.36, 0.04), (BX, BY, TZ + 0.02)),
                          K.box((0.46, 0.04, 0.16), (BX, BY - 0.16, TZ + 0.1)),
                          K.box((0.46, 0.04, 0.16), (BX, BY + 0.16, TZ + 0.1)),
                          K.box((0.04, 0.32, 0.16), (BX - 0.21, BY, TZ + 0.1)),
                          K.box((0.04, 0.32, 0.16), (BX + 0.21, BY, TZ + 0.1))), m['plank_v'])
B.add('core_pad', K.box((0.38, 0.28, 0.08), (BX, BY, TZ + 0.08), r=0.03), m['cloth'])
B.add('core_socket', K.merge(K.disc((BX, BY, TZ + 0.125), 0.08, 0.012, 'Z', 14)), m['glow'])
# кабель-удлинитель и инструмент на столе
B.add('tools', K.merge(K.box((0.3, 0.05, 0.03), (TX - 0.05, TY + 0.2, TZ + 0.015), rot=(0, 0, 20)),
                       K.box((0.06, 0.06, 0.05), (TX - 0.16, TY + 0.15, TZ + 0.025), rot=(0, 0, 20))), m['rust'])
# лежачие запчасти работника на настиле: колесо и бочонок-корпус старого робота (подсказка, что здесь собирают)
B.add('spare_wheel', K.merge(K.disc((-2.25, 1.35, 0.15), 0.24, 0.1, 'Z', 14)), m['rubber'])
B.add('spare_drum', K.merge(K.cyl((-2.25, 0.75, 0.12), (-2.25, 0.75, 0.62), 0.22, 12)), m['steel_l'])

# ---------- пустышки ----------
B.empty('slot_1', (CX, CY - 0.05, 0.12), (0, 0, 0))          # здесь встаёт готовый работник, лицом на юг
B.empty('core_socket', (BX, BY, TZ + 0.13))
B.empty('fx_weld', (CX + 0.15, CY - 0.25, 1.2))
B.empty('use', (TX + 0.1, TY - 0.85, 0), K.FACE_N)
B.empty('bubble', (CX, CY, GZ + 0.9))
B.empty('ready', (CX, CY - 0.7, GZ - 0.2))

B.save(os.path.join(HERE, 'assembly_rig_1.blend'))

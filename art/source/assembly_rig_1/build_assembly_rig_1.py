# Станок ур. 1 — assembly_rig_1 (Каталог 2.5; ТЗ): автомастерская под открытым небом — П-образная сварная рама
# из труб с ручной жёлтой талью (на крюке собирают корпус работника — сам корпус отдельная модель работника),
# дощатый настил, стол с тисками, ящик для ядра с мягкой подложкой (гнездо светится янтарём), на лапах рамы —
# камни-грузы (рецепт: 60 досок, 40 камня, 20 железа). Высота 3,5 м.
# Площадка по ТЗ 6 × 5 м → 4 × 3 клетки = 6 × 4,5 м.
# Тона: светлый настил и стол / тёмная рама / жёлтая таль, янтарь ядра при сборке. Износ «рабочее».
# Круг качества 2026-12-06: круглое 64 сегмента (K.hq), фаски в 2 сегмента, рисунок фактур ярче; рама из труб 64 с
# косынками и опорными пятаками на болтах, таль с цепным колесом и петлёй ручной цепи из звеньев, звенья грузовой
# цепи, крюк с защёлкой, винт и вороток тисков, щит с инструментом за столом, сварочный баллон с редуктором и
# аппарат с кабелем, ящик для инструмента на настиле, шина-запаска; бюджет 4–9 тыс.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/assembly_rig_1/build_assembly_rig_1.py
#   $T/brun.sh -f art/source/assembly_rig_1/assembly_rig_1.blend art/source/assembly_rig_1/export_assembly_rig_1.py
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/assembly_rig_1.glb cells=4x3 out=<папка>
#   $T/brun.sh art/source/lib/icon_render.py art/export/assembly_rig_1.glb kind=building
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свои свежие модули
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, items_s2 as IT, geo

K.reset()
K.hq()
B = K.Building('assembly_rig_1', cells=(4, 3))
m = K.mats('plank', 'plank_v', 'old', 'old_h', 'dark', 'steel', 'steel_l', 'yellow', 'stone', 'rubber', 'cloth',
           'rust', 'graphite', 'red', 'blue')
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
B.add('deck_joists', K.merge(*[K.beam((x, DY0 - 0.05, 0.04), (x, DY1 + 0.05, 0.04), 0.1, 0.08, r=0.008)
                               for x in (-2.5, -0.75, 1.0)]), m['dark'])
# торцевые доски-бортики настила (кромки читаются с камеры)
B.add('deck_edge', K.merge(K.box((DX1 - DX0, 0.04, 0.16), ((DX0 + DX1) / 2, DY0 - 0.02, 0.06), r=0.006),
                           K.box((0.04, DY1 - DY0, 0.16), (DX1 + 0.02, 0, 0.06), r=0.006)), m['old_h'])

# ---------- П-рама: две А-образные стойки и верхняя балка ----------
GX, GZ, CY = 1.75, 3.35, 0.0
CX = -0.75
frame = []
for s in (-1, 1):
    x = CX + s * GX
    frame.append(K.cyl((x, CY - 0.9, 0.12), (x, CY, GZ), 0.06))
    frame.append(K.cyl((x, CY + 0.9, 0.12), (x, CY, GZ), 0.06))
    frame.append(K.cyl((x, CY - 0.55, 1.2), (x, CY + 0.55, 1.2), 0.04))
    frame.append(K.box((0.24, 0.24, 0.03), (x, CY - 0.9, 0.135), r=0.008))
    frame.append(K.box((0.24, 0.24, 0.03), (x, CY + 0.9, 0.135), r=0.008))
    frame.append(K.box((0.012, 0.36, 0.28), (x, CY, GZ - 0.2)))                       # косынка в вершине А
B.add('frame_legs', K.merge(*frame), m['steel'])
# двутавр: полки и стенка (таль висит на нижней полке)
B.add('frame_beam', K.merge(K.box((2 * GX + 0.4, 0.18, 0.025), (CX, CY, GZ + 0.19), r=0.004),
                            K.box((2 * GX + 0.4, 0.18, 0.025), (CX, CY, GZ + 0.01), r=0.004),
                            K.box((2 * GX + 0.4, 0.025, 0.17), (CX, CY, GZ + 0.1)),
                            K.beam((CX - GX, CY, GZ - 0.5), (CX - GX + 0.5, CY, GZ), 0.06),
                            K.beam((CX + GX, CY, GZ - 0.5), (CX + GX - 0.5, CY, GZ), 0.06)), m['steel'])
# камни-грузы на лапах
st = []
for s in (-1, 1):
    for yy in (-0.9, 0.9):
        for k in range(2):
            r = rnd.uniform(0.12, 0.16)
            bm = geo.bm_ico(r, 2, squash=0.7)
            geo.move(bm, Vector((CX + s * GX + rnd.uniform(-0.1, 0.1) + (0.18 if k else -0.18) * s, CY + yy, 0.18 + r * 0.5)))
            st.append(bm)
B.add('weights', K.merge(*st), m['stone'])
B.add('base_bolts', K.merge(*[K.box((0.035, 0.035, 0.03), (CX + s * GX + dx, CY + yy + dy, 0.165))
                              for s in (-1, 1) for yy in (-0.9, 0.9) for dx in (-0.08, 0.08) for dy in (-0.08, 0.08)]),
      m['rust'])

# ---------- таль: корпус на балке, цепь, крюк ----------
HZ = GZ - 0.05
B.node('hoist', (CX, CY, HZ))
B.add('hoist_body', K.merge(K.box((0.3, 0.22, 0.32), (CX, CY, HZ - 0.3), r=0.04),
                            K.disc((CX, CY - 0.14, HZ - 0.3), 0.17, 0.05, 'Y')), m['yellow'], 'hoist', smooth=True)
# цепное колесо ручного привода и колпак
B.add('hoist_wheel', K.merge(K.disc((CX, CY - 0.175, HZ - 0.3), 0.15, 0.02, 'Y'),
                             K.disc((CX, CY - 0.19, HZ - 0.3), 0.05, 0.03, 'Y')), m['graphite'], 'hoist', smooth=True)
B.add('hoist_hanger', K.merge(K.box((0.08, 0.08, 0.16), (CX, CY, HZ - 0.08))), m['graphite'], 'hoist')
# ручная цепь — петля сбоку
hc = [K.cyl((CX + sx, CY - 0.18, HZ - 0.32), (CX + sx, CY - 0.18, 1.15 + (0.06 if sx > 0 else 0)), 0.008)
      for sx in (-0.14, 0.14)]                     # петля ручной цепи: две ветви по краям колеса до пояса
B.add('hand_chain', K.merge(*hc), m['steel'], 'hoist')
CHZ = 1.65                               # низ грузовой цепи, крюк
B.node('chain', (CX, CY, HZ - 0.46), parent='hoist')
links = []
z = HZ - 0.48
k = 0
while z > CHZ + 0.1:                     # звенья грузовой цепи — овальные кольца, через одно повёрнуты
    t = K.HQ['raw_torus'](0.03, 0.009, seg=12, rseg=6)
    IT.xf(t, Matrix.Rotation(math.radians(90 * (k % 2)), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X') @
          Matrix.Diagonal((0.62, 1.0, 1.0, 1.0)) @ Matrix.Rotation(math.radians(90), 4, 'Z'))
    geo.move(t, Vector((CX, CY, z)))
    links.append(t)
    z -= 0.065
    k += 1
B.add('chain', K.merge(*links), m['steel'], 'chain')
B.node('hook', (CX, CY, CHZ), parent='chain')
hook = IT.bm_sweep([Vector(p) for p in ((CX, CY, CHZ + 0.06), (CX, CY, CHZ - 0.1), (CX + 0.06, CY, CHZ - 0.16),
                                         (CX + 0.11, CY, CHZ - 0.1), (CX + 0.1, CY, CHZ - 0.05))], 0.02, seg=64,
                   up=(0, 1, 0))
B.add('hook', K.merge(hook, K.box((0.08, 0.07, 0.12), (CX, CY, CHZ + 0.08), r=0.012),
                      K.box((0.1, 0.006, 0.012), (CX + 0.05, CY, CHZ - 0.02), rot=(0, -30, 0))), m['steel'], 'hook',
      smooth=True)

# ---------- стол с тисками и ящик ядра (правый передний угол) ----------
TX, TY, TZ = 2.05, -1.05, 0.9
legs = [K.beam((TX + dx, TY + dy, 0), (TX + dx, TY + dy, TZ - 0.04), 0.07, r=0.006)
        for dx in (-0.55, 0.55) for dy in (-0.3, 0.3)]
legs.append(K.beam((TX - 0.55, TY + 0.3, 0.3), (TX + 0.55, TY + 0.3, 0.3), 0.05, r=0.005))
legs.append(K.beam((TX - 0.55, TY - 0.3, 0.3), (TX + 0.55, TY - 0.3, 0.3), 0.05, r=0.005))
legs.append(K.box((1.1, 0.6, 0.025), (TX, TY, 0.33)))                                    # нижняя полка
B.add('table_legs', K.merge(*legs), m['old'])
B.add('table_top', K.merge(*[K.box((1.3, 0.24, 0.05), (TX, TY - 0.25 + i * 0.25, TZ - 0.02), r=0.006) for i in range(3)]),
      m['plank'])
B.add('vise', K.merge(K.box((0.14, 0.2, 0.08), (TX - 0.42, TY - 0.25, TZ + 0.05), r=0.01),
                      K.box((0.18, 0.05, 0.13), (TX - 0.42, TY - 0.37, TZ + 0.075), r=0.008),
                      K.box((0.18, 0.05, 0.13), (TX - 0.42, TY - 0.15, TZ + 0.075), r=0.008),
                      K.cyl((TX - 0.42, TY - 0.4, TZ + 0.06), (TX - 0.42, TY - 0.5, TZ + 0.06), 0.016)), m['blue'],
      smooth=True)
B.add('vise_handle', K.merge(K.cyl((TX - 0.52, TY - 0.5, TZ + 0.06), (TX - 0.32, TY - 0.5, TZ + 0.06), 0.009),
                             *[K.box((0.025, 0.03, 0.03), (TX - 0.42 + sx * 0.105, TY - 0.5, TZ + 0.06), r=0.008)
                               for sx in (-1, 1)]),
      m['steel'], smooth=True)
# щит с инструментом за столом
B.add('tool_board', K.merge(K.box((1.2, 0.03, 0.6), (TX, TY + 0.4, TZ + 0.55), r=0.006),
                            *[K.beam((TX + sx * 0.55, TY + 0.42, TZ - 0.05), (TX + sx * 0.55, TY + 0.42, TZ + 0.9), 0.05,
                                     r=0.005) for sx in (-1, 1)]), m['old'])
tl = [K.box((0.04, 0.012, 0.26), (TX - 0.35, TY + 0.38, TZ + 0.6), ),                 # ключ
      K.box((0.1, 0.014, 0.04), (TX - 0.35, TY + 0.38, TZ + 0.74), r=0.006),
      K.box((0.12, 0.02, 0.05), (TX - 0.1, TY + 0.37, TZ + 0.75), r=0.008),                  # молоток
      K.box((0.022, 0.014, 0.28), (TX - 0.1, TY + 0.375, TZ + 0.6), r=0.006),
      K.box((0.03, 0.012, 0.22), (TX + 0.12, TY + 0.38, TZ + 0.58), rot=(0, 12, 0), r=0.004),  # клещи
      K.box((0.03, 0.012, 0.22), (TX + 0.16, TY + 0.38, TZ + 0.58), rot=(0, -12, 0), r=0.004)]
B.add('tools_hung', K.merge(*tl), m['steel'])
B.add('tool_grips', K.merge(K.box((0.035, 0.02, 0.12), (TX + 0.11, TY + 0.375, TZ + 0.45), r=0.008),
                            K.box((0.035, 0.02, 0.12), (TX + 0.17, TY + 0.375, TZ + 0.45), r=0.008)), m['red'])
# сварка: баллон с редуктором на цепи у стойки рамы и аппарат на нижней полке стола
GBX, GBY = CX + GX + 0.35, CY + 0.6
gb = geo.bm_lathe([(0.0, 0.0), (0.11, 0.0), (0.12, 0.03), (0.12, 1.05), (0.09, 1.16), (0.035, 1.2), (0.035, 1.25),
                   (0.0, 1.25)], seg=64)
geo.move(gb, Vector((GBX, GBY, 0.12)))
B.add('gas_bottle', gb, m['blue'], smooth=True)
B.add('gas_valve', K.merge(K.cyl((GBX, GBY, 1.37), (GBX, GBY, 1.43), 0.03),
                           K.cyl((GBX, GBY, 1.4), (GBX, GBY - 0.1, 1.4), 0.02),
                           K.disc((GBX, GBY - 0.11, 1.4), 0.04, 0.03, 'Y')), m['steel_l'], smooth=True)
B.add('welder', K.merge(K.box((0.36, 0.24, 0.26), (TX - 0.2, TY - 0.05, 0.48), r=0.02)), m['red'])
B.add('welder_face', K.merge(K.disc((TX - 0.28, TY - 0.175, 0.5), 0.04, 0.02, 'Y'),
                             K.box((0.1, 0.02, 0.06), (TX - 0.1, TY - 0.175, 0.52), r=0.006)), m['graphite'],
      smooth=True)
B.add('weld_cable', K.tube([(TX - 0.28, TY - 0.2, 0.45), (TX - 0.6, TY - 0.45, 0.13), (CX + 0.8, CY - 0.6, 0.15),
                            (CX + 0.25, CY - 0.35, 0.15)], 0.014), m['rubber'], smooth=True)
# ящик для инструмента на настиле
B.add('toolbox', K.merge(K.box((0.5, 0.24, 0.2), (-2.25, -1.35, 0.22), r=0.015),
                         K.box((0.52, 0.26, 0.04), (-2.25, -1.35, 0.33), r=0.012)), m['red'])
B.add('toolbox_handle', K.merge(K.cyl((-2.4, -1.35, 0.42), (-2.1, -1.35, 0.42), 0.012),
                                *[K.box((0.015, 0.015, 0.08), (-2.25 + sx * 0.15, -1.35, 0.385)) for sx in (-1, 1)]),
      m['graphite'], smooth=True)
# ящик ядра: деревянный ящик, мягкая подложка, гнездо
BX, BY = TX + 0.22, TY - 0.05
B.add('core_box', K.merge(K.box((0.46, 0.36, 0.04), (BX, BY, TZ + 0.02)),
                          K.box((0.46, 0.04, 0.16), (BX, BY - 0.16, TZ + 0.1)),
                          K.box((0.46, 0.04, 0.16), (BX, BY + 0.16, TZ + 0.1)),
                          K.box((0.04, 0.32, 0.16), (BX - 0.21, BY, TZ + 0.1)),
                          K.box((0.04, 0.32, 0.16), (BX + 0.21, BY, TZ + 0.1))), m['plank_v'])
B.add('core_pad', K.box((0.38, 0.28, 0.08), (BX, BY, TZ + 0.08), r=0.03), m['cloth'])
B.add('core_socket', K.merge(K.disc((BX, BY, TZ + 0.125), 0.08, 0.012, 'Z')), m['glow'], smooth=True)
cr_ = geo.bm_lathe([(0.08, 0.0), (0.105, 0.0), (0.105, 0.02), (0.08, 0.02)], seg=64)
geo.move(cr_, Vector((BX, BY, TZ + 0.115)))
B.add('core_ring', cr_, m['steel_l'], smooth=True)
# кабель-удлинитель и инструмент на столе
B.add('tools', K.merge(K.box((0.3, 0.05, 0.03), (TX - 0.05, TY + 0.2, TZ + 0.015), rot=(0, 0, 20)),
                       K.box((0.06, 0.06, 0.05), (TX - 0.16, TY + 0.15, TZ + 0.025), rot=(0, 0, 20))), m['rust'])
# лежачие запчасти работника на настиле: колесо и бочонок-корпус старого робота (подсказка, что здесь собирают)
tire = geo.bm_lathe([(0.12, 0.0), (0.21, 0.0), (0.25, 0.04), (0.25, 0.1), (0.21, 0.14), (0.12, 0.14), (0.12, 0.0)],
                    seg=64, cap0=False, cap1=False)
geo.move(tire, Vector((-2.25, 1.35, 0.12)))
B.add('spare_wheel', tire, m['rubber'], smooth=True)
B.add('spare_hub', K.disc((-2.25, 1.35, 0.19), 0.1, 0.08, 'Z'), m['steel_l'], smooth=True)
drum = geo.bm_lathe([(0.0, 0.0), (0.22, 0.0), (0.22, 0.04), (0.205, 0.05), (0.205, 0.45), (0.22, 0.46), (0.22, 0.5),
                     (0.0, 0.5)], seg=64)
geo.move(drum, Vector((-2.25, 0.75, 0.12)))
B.add('spare_drum', drum, m['steel_l'], smooth=True)

# ---------- пустышки ----------
B.empty('slot_1', (CX, CY - 0.05, 0.12), (0, 0, 0))          # здесь встаёт готовый работник, лицом на юг
B.empty('core_socket', (BX, BY, TZ + 0.13))
B.empty('fx_weld', (CX + 0.15, CY - 0.25, 1.2))
B.empty('use', (TX + 0.1, TY - 0.85, 0), K.FACE_N)
B.empty('bubble', (CX, CY, GZ + 0.9))
B.empty('ready', (CX, CY - 0.7, GZ - 0.2))

B.save(os.path.join(HERE, 'assembly_rig_1.blend'))

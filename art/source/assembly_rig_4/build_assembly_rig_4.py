# Станок ур. 4 — assembly_rig_4 (Каталог 2.5, таблица уровней): эпоха «трофейное». Два пролёта по 3 м (второй
# слот) в той же площадке; между ними — стенка из тёмной стали с гермодверью бункера: рама с жёлто-чёрной
# разметкой ГО и штурвал (рецепт виден: 4 гермомеханизма); в каждом пролёте — своя кран-балка вдоль Y с
# электроталью и крюком, своё гнездо ядра на тумбе и янтарный огонёк над пролётом; стены (запад, север) — тёмная
# легированная сталь, крыша из дюраля на заклёпках над задней половиной (крюки с игровой камеры видны).
# Площадка 6 × 5 м → 4 × 3 клетки (6 × 4,5 м), как у ур. 1–3. Фасад — юг (−Y). Высота 4,2 м.
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: светлый дюраль / тёмные стенки / жёлто-чёрная разметка гермодвери, два янтарных огонька.
# Подвижное: trolley/hoist/chain/hook и trolley_2/hoist_2/chain_2/hook_2 (пролёты независимы),
# hatch (гермодверь, ось Z) → hermo_wheel (штурвал, ось X), core_socket / core_socket_2 (CoreGlow),
# bay_lamp_1 / bay_lamp_2 (Rig4Lamp, янтарь); пустышки slot_1, slot_2, fx_weld, fx_weld_2.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/assembly_rig_4/build_assembly_rig_4.py        (→ assembly_rig_4.blend)
#   python3 art/source/lib/blender_run.py art/source/assembly_rig_4/export_assembly_rig_4.py       (→ art/export/assembly_rig_4.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/assembly_rig_4.glb cells=4x3 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/assembly_rig_4.glb kind=building
import bpy, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, kit_p2 as K2, geo, items_s2 as IT

K.reset()
K.hq()                       # круг качества 2026-12-06: круглое 64, фаски 2 сегмента, рисунок фактур ярче
K2.install_hq()             # + фактуры круга качества: kit_p1.PAL_P1_HQ, kit_p2.PAL_P2_HQ
B = K.Building('assembly_rig_4', cells=(4, 3))
m = K2.mats('dural', 'alloy', 'steel_d', 'steel_l', 'graphite', 'hz_y', 'hz_k', 'rubber', 'concrete', 'block_l', 'cloth',
            'blue', 'steel', 'yellow')
m['glow'] = K.mat('rust', name='CoreGlow', emit=('#FFB030', 0.0))
m['lamp'] = K.mat('white', name='Rig4Lamp', emit=('#FFB030', 3.0))
rnd = random.Random(74)
B.node('Details')

X0, X1, Y0, Y1 = -2.78, 2.78, -1.95, 1.98
DZ = 0.12
B.add('slab', K.box((X1 - X0, Y1 - Y0, DZ), (0, (Y0 + Y1) / 2, DZ / 2), r=0.02), m['concrete'])
B.add('slab_stripes', K.merge(*[K2.hazard_band((x - 1.3, Y0 + 0.06, DZ), (x + 1.3, Y0 + 0.06, DZ), 0.08, 0.008, 12)[0]
                                for x in (-1.45, 1.45)]), m['hz_y'], 'Details')

# ---------- стены: север, запад; перегородка с гермодверью ----------
WH = 3.6
pan, ribs = [], []
for i in range(10):
    w = (X1 - X0) / 10
    pan.append(K.box((w - 0.01, 0.05, WH), (X0 + w * (i + 0.5), Y1 - 0.03, DZ + WH / 2)))
    ribs.append(K.box((0.1, 0.1, WH), (X0 + w * i, Y1 - 0.1, DZ + WH / 2)))
for i in range(5):
    w = (Y1 + 0.4) / 5
    pan.append(K.box((0.05, w - 0.01, WH), (X0 + 0.03, -0.4 + w * (i + 0.5), DZ + WH / 2)))
    ribs.append(K.box((0.1, 0.1, WH), (X0 + 0.1, -0.4 + w * i, DZ + WH / 2)))
# перегородка x = 0 от y = -1.0 до севера, с проёмом под гермодверь
PY0 = -1.0
DY0, DY1 = -0.15, 0.75
for ya, yb in ((PY0, DY0), (DY1, Y1 - 0.06)):
    pan.append(K.box((0.14, yb - ya, WH), (0.0, (ya + yb) / 2, DZ + WH / 2)))
pan.append(K.box((0.14, DY1 - DY0, WH - 2.0), (0.0, (DY0 + DY1) / 2, DZ + 2.0 + (WH - 2.0) / 2)))
B.add('walls', K.merge(*pan), m['alloy'])
B.add('wall_ribs', K.merge(*ribs, K.box((X1 - X0, 0.1, 0.12), (0, Y1 - 0.1, DZ + WH)), K.box((0.16, Y1 - PY0, 0.12), (0, (Y1 + PY0) / 2, DZ + WH))),
      m['steel_d'])
B.add('wall_rivets', K.merge(K2.rivets((X0, Y1 - 0.065, DZ + 1.2), (X1, Y1 - 0.065, DZ + 1.2), 20, 0.02, 'Y'),
                             K2.rivets((0.075, PY0, DZ + 1.2), (0.075, Y1, DZ + 1.2), 10, 0.02, 'X')), m['steel_l'], 'Details')
# гермодверь на восточной стороне перегородки
FX = 0.08
DZ0, DZ1 = DZ + 0.05, DZ + 1.95
B.add('door_frame', K.merge(K.box((0.12, DY1 - DY0 + 0.24, 0.12), (FX + 0.02, (DY0 + DY1) / 2, DZ1 + 0.05)),
                            K.box((0.12, 0.12, DZ1 - DZ0), (FX + 0.02, DY0 - 0.06, (DZ0 + DZ1) / 2)),
                            K.box((0.12, 0.12, DZ1 - DZ0), (FX + 0.02, DY1 + 0.06, (DZ0 + DZ1) / 2))), m['alloy'])
hy, hk = [], []
for p0, p1, up in (((FX + 0.085, DY0 - 0.12, DZ1 + 0.05), (FX + 0.085, DY1 + 0.12, DZ1 + 0.05), (1, 0, 0)),
                   ((FX + 0.085, DY0 - 0.06, DZ0), (FX + 0.085, DY0 - 0.06, DZ1), (0, 1, 0)),
                   ((FX + 0.085, DY1 + 0.06, DZ0), (FX + 0.085, DY1 + 0.06, DZ1), (0, 1, 0))):
    a, b = K2.hazard_band(p0, p1, 0.1, 0.012, 8, up=up)
    hy.append(a)
    hk.append(b)
B.add('door_stripes_y', K.merge(*hy), m['hz_y'])
B.add('door_stripes_k', K.merge(*hk), m['hz_k'])
B.node('hatch', (FX + 0.1, DY0 + 0.02, DZ0))
B.add('door_leaf', K.merge(K.box((0.1, DY1 - DY0 - 0.06, DZ1 - DZ0 - 0.08), (FX + 0.1, (DY0 + DY1) / 2, (DZ0 + DZ1) / 2), r=0.06),
                           K.box((0.03, DY1 - DY0 - 0.24, DZ1 - DZ0 - 0.3), (FX + 0.16, (DY0 + DY1) / 2, (DZ0 + DZ1) / 2), r=0.04)),
      m['alloy'], 'hatch')
B.add('door_dogs', K.merge(*[K.box((0.05, 0.12, 0.06), (FX + 0.16, DY1 - 0.06, z)) for z in (DZ0 + 0.3, (DZ0 + DZ1) / 2, DZ1 - 0.3)]),
      m['steel_d'], 'hatch')
WC = (FX + 0.22, (DY0 + DY1) / 2, (DZ0 + DZ1) / 2 + 0.05)
B.node('hermo_wheel', WC, parent='hatch')
B.add('hermo_wheel', K2.handwheel(WC, 0.26, axis='X', spokes=4), m['hz_y'], 'hermo_wheel')

# ---------- крыша из дюраля над задней половиной ----------
_sh, _fo = K2.seam_roof(X0 - 0.06, X1 + 0.06, 0.5, Y1 + 0.12, 4.15, 3.85, n=6, t=0.04)      # листы с фальцами
B.add('roof', _sh, m['dural'])
B.add('roof_folds', _fo, m['dural'])
B.add('roof_beams', K.merge(*[K.beam((x, Y1 - 0.1, 3.72), (x, 0.55, 4.08), 0.1, 0.14) for x in (-2.7, 0.0, 2.7)]), m['steel_d'])
B.add('roof_posts', K.merge(*[K.box((0.12, 0.12, 4.0 - DZ), (x, 0.55, DZ + (4.0 - DZ) / 2)) for x in (X1 - 0.08,)]), m['steel_d'])
B.add('roof_rivets', K2.rivets((X0, 0.62, 4.16), (X1, 0.62, 4.16), 18, 0.02, 'Z'), m['dural'], 'Details')


# ---------- кран-балки в пролётах (вдоль Y) ----------
def bay_crane(bx, sfx, bz=3.55, ty=-0.35):
    B.add('crane_beam' + sfx, K.merge(K.box((0.08, Y1 - (-1.7), 0.3), (bx, (Y1 - 1.7) / 2, bz + 0.05)),
                                      K.box((0.2, Y1 + 1.7, 0.03), (bx, (Y1 - 1.7) / 2, bz - 0.1)),
                                      K.box((0.2, Y1 + 1.7, 0.03), (bx, (Y1 - 1.7) / 2, bz + 0.2))), m['graphite'])
    B.add('crane_post' + sfx, K.merge(K.box((0.16, 0.16, bz - DZ), (bx, -1.7, DZ + (bz - DZ) / 2)),
                                      K.box((0.4, 0.4, 0.03), (bx, -1.7, DZ + 0.015)),
                                      K.beam((bx, -1.7, bz - 0.7), (bx, -1.2, bz - 0.1), 0.07, 0.07)), m['steel_d'])
    tz = bz - 0.12
    B.node('trolley' + sfx, (bx, ty, tz))
    B.add('trolley' + sfx, K.merge(K.box((0.06, 0.36, 0.22), (bx - 0.14, ty, tz - 0.03)), K.box((0.06, 0.36, 0.22), (bx + 0.14, ty, tz - 0.03))),
          m['steel_d'], 'trolley' + sfx)
    hz = bz - 0.28
    B.node('hoist' + sfx, (bx, ty, hz), parent='trolley' + sfx)
    B.add('hoist_body' + sfx, K.merge(K.cyl((bx, ty - 0.3, hz - 0.12), (bx, ty + 0.3, hz - 0.12), 0.15, 16),
                                      K.box((0.26, 0.22, 0.26), (bx, ty + 0.38, hz - 0.12), r=0.03)), m['blue'], 'hoist' + sfx)
    B.add('pendant' + sfx, K.merge(K.cyl((bx + 0.05, ty + 0.38, hz - 0.26), (bx + 0.35, ty + 0.4, 1.35), 0.012, 4),
                                   K.box((0.07, 0.09, 0.24), (bx + 0.35, ty + 0.4, 1.25), r=0.02)), m['graphite'], 'hoist' + sfx)
    chz = 1.85
    B.node('chain' + sfx, (bx, ty, hz - 0.28), parent='hoist' + sfx)
    links, z, k = [], hz - 0.3, 0
    while z > chz + 0.1:
        links.append(K.box((0.012, 0.05, 0.08), (bx, ty, z)) if k % 2 else K.box((0.05, 0.012, 0.08), (bx, ty, z)))
        z -= 0.07
        k += 1
    B.add('chain' + sfx, K.merge(*links), m['steel'], 'chain' + sfx)
    B.node('hook' + sfx, (bx, ty, chz), parent='chain' + sfx)
    hook = IT.bm_sweep([Vector(p) for p in ((bx, ty, chz + 0.06), (bx, ty, chz - 0.1), (bx + 0.06, ty, chz - 0.16),
                                             (bx + 0.11, ty, chz - 0.1), (bx + 0.1, ty, chz - 0.05))], 0.02, seg=6, up=(0, 1, 0))
    B.add('hook' + sfx, K.merge(hook, K.box((0.1, 0.1, 0.12), (bx, ty, chz + 0.08))), m['steel_d'], 'hook' + sfx)


bay_crane(-1.45, '')
bay_crane(1.45, '_2')


# ---------- тумбы с гнёздами ядра, янтарные огоньки ----------
def core_stand(qx, qy, sfx, lamp_x):
    B.add('core_stand' + sfx, K.merge(K.box((0.5, 0.42, 0.9), (qx, qy, DZ + 0.45), r=0.02)), m['alloy'])
    B.add('core_box' + sfx, K.merge(K.box((0.46, 0.38, 0.04), (qx, qy, DZ + 0.92)),
                                    K.box((0.46, 0.04, 0.14), (qx, qy - 0.17, DZ + 0.99)), K.box((0.46, 0.04, 0.14), (qx, qy + 0.17, DZ + 0.99)),
                                    K.box((0.04, 0.34, 0.14), (qx - 0.21, qy, DZ + 0.99)), K.box((0.04, 0.34, 0.14), (qx + 0.21, qy, DZ + 0.99))),
          m['steel_d'])
    B.add('core_pad' + sfx, K.box((0.38, 0.3, 0.08), (qx, qy, DZ + 0.97), r=0.03), m['cloth'])
    B.add('core_socket' + sfx, K.disc((qx, qy, DZ + 1.015), 0.08, 0.012, 'Z', 14), m['glow'])
    B.add('stand_stripe' + sfx, K2.hazard_band((qx - 0.25, qy - 0.215, DZ + 0.75), (qx + 0.25, qy - 0.215, DZ + 0.75), 0.08, 0.01, 4, up=(0, 1, 0))[0],
          m['hz_y'], 'Details')
    B.empty('core_socket' + sfx, (qx, qy, DZ + 1.02))
    nd = 'bay_lamp' + ('_2' if sfx else '_1')
    B.node(nd, (lamp_x, PY0 + 0.1, DZ + WH - 0.2))
    B.add(nd + '_body', K.merge(K.box((0.18, 0.12, 0.16), (lamp_x, PY0 + 0.0, DZ + WH - 0.2), r=0.03)), m['steel_d'], nd)
    B.add(nd + '_glass', K.merge(K.disc((lamp_x, PY0 - 0.07, DZ + WH - 0.2), 0.06, 0.04, 'Y', 12)), m['lamp'], nd)


core_stand(-0.45, -1.2, '', -0.12)
core_stand(2.3, -1.25, '_2', 0.12)
# у западной стены — стеллаж запчастей, у северной — сварочный аппарат
B.add('rack', K.merge(*[K.box((0.4, 1.2, 0.03), (X0 + 0.3, 0.9, DZ + z)) for z in (0.6, 1.2, 1.8)],
                      *[K.box((0.04, 0.04, 1.9), (X0 + 0.48, y, DZ + 0.95)) for y in (0.32, 1.48)]), m['steel_d'])
B.add('rack_parts', K.merge(K.box((0.3, 0.34, 0.24), (X0 + 0.3, 0.7, DZ + 0.74), r=0.02),
                            K.cyl((X0 + 0.3, 1.2, DZ + 1.23), (X0 + 0.3, 1.2, DZ + 1.5), 0.13, 10),
                            K.box((0.3, 0.5, 0.16), (X0 + 0.3, 0.9, DZ + 1.9), r=0.02)), m['steel_l'], 'Details')
B.add('welder', K.merge(K.box((0.5, 0.36, 0.42), (1.6, 1.55, DZ + 0.21), r=0.03)), m['blue'])
B.add('weld_cables', K.merge(K.tube([(1.6, 1.36, DZ + 0.3), (1.6, 0.6, DZ + 0.02), (1.45, -0.3, DZ + 0.02)], 0.022, 5),
                             K.tube([(-1.0, Y1 - 0.15, 2.0), (-1.0, Y1 - 0.15, DZ + 0.02), (-1.45, 0.2, DZ + 0.02)], 0.022, 5)),
      m['rubber'], 'Details')

# ---------- пустышки ----------
B.empty('slot_1', (-1.45, -1.3, DZ))
B.empty('slot_2', (1.45, -1.3, DZ))
B.empty('fx_weld', (-1.3, -0.6, 1.3))
B.empty('fx_weld_2', (1.6, -0.6, 1.3))
B.empty('use', (2.35, -2.05, 0), K.FACE_N)
B.empty('bubble', (-1.45, -0.35, 4.6))
B.empty('ready', (0.0, -1.55, 2.9))
B.empty('ready_2', (1.0, -1.55, 2.9))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'assembly_rig_4.blend'))

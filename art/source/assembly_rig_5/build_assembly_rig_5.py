# Станок ур. 5 — assembly_rig_5 (Каталог 2.5, таблица уровней): эпоха «ладно». Сервисный стенд Опекуна на два
# пролёта: стены из белых пластиковых панелей с янтарной световой полосой; в центре — белая башня-колонна, сквозь
# крышу поднимается стеклянный колпак, в нём на подставке светится ядро босса 2-го тира (рецепт виден, примета
# издалека — светящийся купол над крышей, 4,5 м); к колонне сходятся кабели от стойки силовых модулей (рецепт:
# 4 силовых модуля); на крыше — две солнечные панели; в каждом пролёте — кран-балка с электроталью, тумба с
# гнездом ядра (как у ур. 4), янтарный огонёк пролёта.
# Площадка 6 × 5 м → 4 × 3 клетки (6 × 4,5 м), как у ур. 1–4. Фасад — юг (−Y).
# Круг качества 2026-12-06: K.hq() + K2.install_hq() — круглое 64 (мелочь, которой много: 32/16), обручи и
# кольца — плоские полосы, дюраль и светлая сталь — листовая жесть, бетон — шлакоблочная фактура; выгрузка 2048/1024.
# Тона: белый пластик и солнечные панели / тёмная сталь / янтарное ядро под колпаком.
# Подвижное: boss_core (ядро «дышит» — материал BossCore, янтарь; узел вращается медленно вокруг Z),
# trolley/hoist/chain/hook и *_2, core_socket / core_socket_2 (CoreGlow), bay_lamp_1 / bay_lamp_2 и полоса
# light_strip (Rig5Lamp, янтарь), core_dome (колпак светится янтарём — BossCore); пустышки slot_1, slot_2, fx_weld, fx_weld_2, fx_core.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/assembly_rig_5/build_assembly_rig_5.py        (→ assembly_rig_5.blend)
#   python3 art/source/lib/blender_run.py art/source/assembly_rig_5/export_assembly_rig_5.py       (→ art/export/assembly_rig_5.glb)
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/assembly_rig_5.glb cells=4x3 out=/private/tmp/claude-501/s/085864068538/scratchpad/stream1p2
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/assembly_rig_5.glb kind=building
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
B = K.Building('assembly_rig_5', cells=(4, 3))
m = K2.mats('white_p', 'alloy', 'steel_d', 'steel_l', 'graphite', 'hz_y', 'rubber', 'concrete', 'cloth', 'steel',
            'solar', 'glass_c', 'dural')
m['blue'] = m['white_p']
m['glow'] = K.mat('rust', name='CoreGlow', emit=('#FFB030', 0.0))
m['lamp'] = K2.mat('white_p', name='Rig5Lamp', emit=('#FFB030', 3.0))
m['boss'] = K2.mat('white_p', name='BossCore', emit=('#FFA020', 3.0))
B.node('Details')

X0, X1, Y0, Y1 = -2.78, 2.78, -1.95, 1.98
DZ = 0.12
WH = 3.5
PY0 = -1.0
B.add('slab', K.box((X1 - X0, Y1 - Y0, DZ), (0, (Y0 + Y1) / 2, DZ / 2), r=0.02), m['concrete'])

# ---------- белые панели стен со световой полосой ----------
pan, frames = [], []
for i in range(8):
    w = (X1 - X0) / 8
    pan.append(K.box((w - 0.04, 0.06, WH - 0.1), (X0 + w * (i + 0.5), Y1 - 0.04, DZ + WH / 2), r=0.02))
    frames.append(K.box((0.06, 0.08, WH), (X0 + w * i, Y1 - 0.08, DZ + WH / 2)))
for i in range(4):
    w = (Y1 + 0.4) / 4
    pan.append(K.box((0.06, w - 0.04, WH - 0.1), (X0 + 0.04, -0.4 + w * (i + 0.5), DZ + WH / 2), r=0.02))
    frames.append(K.box((0.08, 0.06, WH), (X0 + 0.08, -0.4 + w * i, DZ + WH / 2)))
B.add('walls', K.merge(*pan), m['white_p'])
B.add('wall_frames', K.merge(*frames, K.box((X1 - X0, 0.1, 0.12), (0, Y1 - 0.08, DZ + WH)),
                             K.box((0.1, Y1 + 0.4, 0.12), (X0 + 0.08, (Y1 - 0.4) / 2, DZ + WH))), m['steel_d'])
B.node('light_strip', (0, Y1 - 0.1, DZ + 2.5))
B.add('light_strip', K.merge(K.box((X1 - X0 - 0.2, 0.03, 0.06), (0, Y1 - 0.085, DZ + 2.5)),
                             K.box((0.03, Y1 + 0.3, 0.06), (X0 + 0.085, (Y1 - 0.4) / 2, DZ + 2.5))), m['lamp'], 'light_strip')

# ---------- центральная колонна, колпак с ядром босса ----------
CXc, CYc = 0.0, 0.55
RZ = 3.85
B.add('tower', K.merge(K.box((0.7, 0.7, RZ + 0.1 - DZ), (CXc, CYc, DZ + (RZ + 0.1 - DZ) / 2), r=0.06)), m['white_p'])
B.add('tower_ribs', K.merge(*[K.box((0.04, 0.72, RZ - 0.4), (CXc + s * 0.25, CYc, DZ + (RZ - 0.4) / 2 + 0.2)) for s in (-1, 1)],
                            K.box((0.5, 0.02, 0.1), (CXc, CYc - 0.36, 2.6))), m['steel_d'])
B.add('tower_strip', K.box((0.5, 0.02, 0.06), (CXc, CYc - 0.365, 2.62)), m['lamp'], 'light_strip')
B.add('dome_ring', K.merge(K.disc((CXc, CYc, RZ + 0.15), 0.5, 0.1, 'Z', 24), K.disc((CXc, CYc, RZ + 0.24), 0.44, 0.06, 'Z', 24)), m['steel_d'])
dome = geo.bm_lathe([(0.42, RZ + 0.27), (0.42, RZ + 0.45)] + [(0.42 * math.cos(math.radians(a)), RZ + 0.45 + 0.42 * math.sin(math.radians(a)))
                                                             for a in range(15, 91, 15)], seg=20)
geo.move(dome, Vector((CXc, CYc, 0)))
B.node('core_dome', (CXc, CYc, RZ + 0.27))
B.add('dome', dome, m['boss'], 'core_dome')
B.add('dome_ribs', K.merge(*[K.tube([(CXc + 0.44 * math.cos(a) * math.cos(math.radians(b)), CYc + 0.44 * math.sin(a) * math.cos(math.radians(b)), RZ + 0.45 + 0.44 * math.sin(math.radians(b))) for b in (0, 30, 60, 85)], 0.02, 5) for a in [k * math.pi / 3 for k in range(6)]]), m['steel_d'])
B.add('core_stand', K.merge(K2.lathe_at([(0.0, 0.0), (0.16, 0.0), (0.06, 0.1), (0.06, 0.22), (0.14, 0.26), (0.0, 0.26)],
                                        (CXc, CYc, RZ + 0.27), 14)), m['alloy'])
B.node('boss_core', (CXc, CYc, RZ + 0.72))
core = geo.bm_ico(0.17, 1)
geo.move(core, Vector((CXc, CYc, RZ + 0.72)))
B.add('boss_core', core, m['boss'], 'boss_core')
B.add('core_cage', K.merge(*[K.cyl((CXc + 0.22 * math.cos(a), CYc + 0.22 * math.sin(a), RZ + 0.5),
                                   (CXc + 0.22 * math.cos(a), CYc + 0.22 * math.sin(a), RZ + 0.95), 0.012, 4)
                             for a in [k * 2 * math.pi / 3 for k in range(3)]]), m['steel_d'], 'boss_core')

# ---------- крыша и солнечные панели ----------
_sh, _fo = K2.seam_roof(X0 - 0.05, X1 + 0.05, 0.05, Y1 + 0.1, RZ + 0.05, RZ + 0.05, n=6, t=0.06)    # панели со швами
B.add('roof', _sh, m['white_p'])
B.add('roof_folds', _fo, m['steel_d'])
B.add('roof_edge', K.merge(K.box((X1 - X0 + 0.12, 0.08, 0.16), (0, 0.06, RZ)), K.box((0.1, 0.1, RZ - DZ), (X1 - 0.08, 0.1, DZ + (RZ - DZ) / 2))),
      m['steel_d'])
_s = math.sin(math.radians(25))
for sx in (-1.6, 1.6):
    fr, gl = K2.solar_panel((sx, 1.05, RZ + 0.45), 1.7, 1.2, 25)
    B.add('solar_frame%+d' % int(sx), fr, m['steel_l'])
    B.add('solar_glass%+d' % int(sx), gl, m['solar'])
    B.add('solar_legs%+d' % int(sx), K.merge(*[K.cyl((sx + dx, 1.05 + dy, RZ + 0.08), (sx + dx, 1.05 + dy, RZ + 0.45 + dy * _s - 0.03), 0.025, 6)
                                              for dx in (-0.7, 0.7) for dy in (-0.45, 0.45)]), m['steel_d'])

# ---------- стойка силовых модулей у северной стены, кабели к колонне ----------
MX = -1.2
B.add('module_rack', K.merge(*[K.box((0.05, 0.4, 1.9), (MX + s * 0.6, Y1 - 0.3, DZ + 0.95)) for s in (-1, 1)],
                             *[K.box((1.25, 0.4, 0.04), (MX, Y1 - 0.3, DZ + z)) for z in (0.4, 0.95, 1.5)]), m['steel_d'])
mods, lights = [], []
for z in (0.42, 0.97):
    for k in range(4):
        x = MX - 0.45 + k * 0.3
        mods.append(K.box((0.24, 0.32, 0.42), (x, Y1 - 0.31, DZ + z + 0.22), r=0.03))
        lights.append(K.box((0.12, 0.02, 0.04), (x, Y1 - 0.48, DZ + z + 0.32)))
B.add('modules', K.merge(*mods), m['white_p'])
B.add('module_lights', K.merge(*lights), m['lamp'], 'Details')
B.add('module_cables', K.merge(*[K.tube([(MX - 0.45 + k * 0.3, Y1 - 0.15, DZ + 1.7), (MX - 0.3 + k * 0.2, Y1 - 0.3, DZ + 2.3),
                                         (CXc - 0.36, CYc + 0.1 + k * 0.06, DZ + 2.9)], 0.03, 6) for k in range(4)]),
      m['rubber'])

# ---------- кран-балки в пролётах (вдоль Y) ----------
def bay_crane(bx, sfx, bz=3.55, ty=-0.35):
    B.add('crane_beam' + sfx, K.merge(K.box((0.08, Y1 - (-1.7), 0.3), (bx, (Y1 - 1.7) / 2 - 0.1, bz + 0.05)),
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


bay_crane(-1.45, '', bz=3.4)
bay_crane(1.45, '_2', bz=3.4)


# ---------- тумбы с гнёздами ядра, янтарные огоньки ----------
def core_stand(qx, qy, sfx, lamp_x):
    B.add('core_stand' + sfx, K.merge(K.box((0.5, 0.42, 0.9), (qx, qy, DZ + 0.45), r=0.02)), m['white_p'])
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
    B.node(nd, (lamp_x, CYc - 0.36, DZ + 3.0))
    B.add(nd + '_body', K.merge(K.box((0.18, 0.12, 0.16), (lamp_x, CYc - 0.36, DZ + 3.0), r=0.03)), m['steel_d'], nd)
    B.add(nd + '_glass', K.merge(K.disc((lamp_x, CYc - 0.43, DZ + 3.0), 0.06, 0.04, 'Y', 12)), m['lamp'], nd)


core_stand(-0.45, -1.2, '', -0.4)
core_stand(2.3, -1.25, '_2', 0.4)

# ---------- пустышки ----------
B.empty('slot_1', (-1.45, -1.3, DZ))
B.empty('slot_2', (1.45, -1.3, DZ))
B.empty('fx_weld', (-1.3, -0.6, 1.3))
B.empty('fx_weld_2', (1.6, -0.6, 1.3))
B.empty('fx_core', (CXc, CYc, RZ + 0.72))
B.empty('use', (2.35, -2.05, 0), K.FACE_N)
B.empty('bubble', (-1.45, -0.35, 4.6))
B.empty('ready', (-0.6, -1.55, 2.9))
B.empty('ready_2', (1.0, -1.55, 2.9))

KP.tris_by_node(B)
B.save(os.path.join(HERE, 'assembly_rig_5.blend'))

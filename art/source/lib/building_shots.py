# Кадры построек потока 2 по готовому .glb (запечённые карты + тун-шейдер, контур как в игре).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots.py -- art/export/sawmill_1.glb cells=3x2
#   … out=папка  frames=close,game,game20,night
# Кадры — в out/<постройка>/:
#   01_close.png   — крупно, перспектива 3/4 спереди-слева;
#   02_game.png    — игровая камера (lib/camera_iso.json: орто 45°/45°, ширина кадра 8 м), болванка героя 1,75 м
#                    в точке use, клетки основания тонкими линиями;
#   03_game20.png  — то же, ширина кадра 20 м;
#   04_night.png   — игровая камера 8 м ночью.
import bpy, sys, os, math, json
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import preview as P, items_s2 as IT, shelter as SH, toon, geo
from lib.nodes import hx
rad = math.radians

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OPT = dict(x.split('=', 1) for x in a if '=' in x)
a = [x for x in a if '=' not in x]
SRC = a[0] if os.path.isabs(a[0]) else os.path.join(ROOT_DIR, a[0])
OUT = OPT.get('out', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2')
FRAMES = OPT.get('frames', 'close,game,game20,night').split(',')
ISO = json.load(open(os.path.join(HERE, 'camera_iso.json')))
CELL = ISO['cell_m']

sc = P.setup_scene((1600, 1200), 32)
SH.make_shelter_ground()
new, roots = IT.import_glb(SRC)
name = os.path.splitext(os.path.basename(SRC))[0]
root = roots.get(name) or list(roots.values())[0]
if len(roots) > 1:                       # набор модулей (стройка): в ряд через клетку
    for k, r in enumerate(sorted(roots.values(), key=lambda o: o.name)):
        r.location.x += (k - (len(roots) - 1) / 2) * 2 * CELL
meshes = [o for o in new if o.type == 'MESH']
for o in meshes:
    o.pass_index = 1
bpy.context.view_layer.update()
lo, hi = IT.world_bbox(meshes)
ctr = (Vector(lo) + Vector(hi)) / 2


def emp(nm):
    return next((o for o in new if o.name == name + '.' + nm), None)


use = emp('use')
hero_parts = []
if use is not None:
    up = use.matrix_world.translation.copy()
    up.z = 0
    look = up + use.matrix_world.to_3x3() @ Vector((0, -1, 0))
    h = P.make_hero(up, look)
    hero_parts = [c for c in h.children]

# клетки основания
if 'cells' in OPT:
    cx, cy = [int(v) for v in OPT['cells'].lower().split('x')]
    gm = toon.toon_mat('GridLine', color=hx('#3E5A2A'))
    W, D = cx * CELL, cy * CELL
    import bmesh
    for i in range(cx + 1):
        x = -W / 2 + i * CELL
        geo.mk_obj('grid_x%d' % i, IT.bm_box((0.025, D, 0.004), center=(x, 0, 0.002)), gm, smooth=False)
    for j in range(cy + 1):
        y = -D / 2 + j * CELL
        geo.mk_obj('grid_y%d' % j, IT.bm_box((W, 0.025, 0.004), center=(0, y, 0.002)), gm, smooth=False)

P.setup_outline([(meshes, 1, False), (hero_parts, 2, False)])
cam = P.ST['cam']
d = os.path.join(OUT, name)
os.makedirs(d, exist_ok=True)


def iso(width, target):
    e, az = rad(ISO['elevation_deg']), rad(ISO['azimuth_deg'])
    v = Vector((math.cos(e) * math.sin(az), -math.cos(e) * math.cos(az), math.sin(e)))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = width
    cam.location = Vector(target) + v * 60
    cam.rotation_euler = (rad(90) - e, 0, az)


tgt = Vector((ctr.x, ctr.y, 0.0))
if 'close' in FRAMES:
    P.set_mode(False)
    diag = (Vector(hi) - Vector(lo)).length
    v = Vector((-0.55, -1.0, 0.62)).normalized()
    P.look_at(ctr + v * diag * 1.9, ctr, 30)
    P.render(os.path.join(d, '01_close.png'))
if 'game' in FRAMES:
    P.set_mode(False)
    iso(ISO['frame_width_m']['default'], tgt + Vector((0, 0, 0.8)))
    P.render(os.path.join(d, '02_game.png'))
if 'game20' in FRAMES:
    P.set_mode(False)
    iso(ISO['frame_width_m']['pinch_max'], tgt)
    P.render(os.path.join(d, '03_game20.png'))
if 'night' in FRAMES:
    P.set_mode(True)
    iso(ISO['frame_width_m']['default'], tgt + Vector((0, 0, 0.8)))
    P.render(os.path.join(d, '04_night.png'))
print('SHOTS', d)

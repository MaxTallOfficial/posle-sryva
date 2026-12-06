# Полный набор кадров постройки по готовому .glb (поток 1): то же, что lib/building_shots.py (поток 2, его не меняем),
# плюс силуэт, силуэт с 20 м в 8 направлениях, сбоку на уровне земли, сзади, ч/б 20 м; скрытие узлов для состояний.
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/lib/building_shots_full.py -- art/export/smelter_1.glb cells=2x2
#   … out=папка  frames=close,game,game20,night,sil,sil8,side,back  hide=fire,planted  tag=_cold  root=bed_planted
# Кадры — в out/<постройка><tag>/:
#   01_close, 02_game (8 м, болванка героя в use), 03_game20, 04_night, 05_sil (силуэт, игровая камера),
#   06_sil8 (силуэт 20 м, 8 поворотов по 45°), 07_side (сбоку с востока на уровне земли), 08_back (сзади, с северо-запада),
#   09_game20_bw (ч/б 03_game20 и размытая копия рядом).
import bpy, sys, os, math, json
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import preview as P, items_s2 as IT, shelter as SH, toon, geo
from lib.nodes import hx
import numpy as np
rad = math.radians

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OPT = dict(x.split('=', 1) for x in a if '=' in x)
a = [x for x in a if '=' not in x]
SRC = a[0] if os.path.isabs(a[0]) else os.path.join(ROOT_DIR, a[0])
OUT = OPT.get('out', '/private/tmp/claude-501/s/085864068538/scratchpad/stream1')
FRAMES = OPT.get('frames', 'close,game,game20,night,sil,sil8,side,back').split(',')
HIDE = [h for h in OPT.get('hide', '').split(',') if h]
ISO = json.load(open(os.path.join(HERE, 'camera_iso.json')))
CELL = ISO['cell_m']

sc = P.setup_scene((1600, 1200), 32)
SH.make_shelter_ground()
new, roots = IT.import_glb(SRC)
name = os.path.splitext(os.path.basename(SRC))[0]
root = roots.get(name) or list(roots.values())[0]


def hidden(o):
    p = o
    while p is not None:
        if any(h == p.name.split('.')[-1] for h in HIDE):
            return True
        p = p.parent
    return False


ONLY = OPT.get('root')          # несколько корней в одном .glb (состояния) — показать только этот


def top(o):
    while o.parent is not None and o.parent.name.split('.')[0] != '__root__' and o.parent.parent is not None:
        o = o.parent
    return o


if ONLY:
    root = roots.get(ONLY, root)
    mine = set(IT.descendants(root)) | {root}
for o in new:
    if o.type == 'MESH' and (hidden(o) or (ONLY and o not in mine)):
        o.hide_render = True
meshes = [o for o in new if o.type == 'MESH' and not o.hide_render]
for o in meshes:
    o.pass_index = 1
bpy.context.view_layer.update()
lo, hi = IT.world_bbox(meshes)
ctr = (Vector(lo) + Vector(hi)) / 2


def emp(nm):
    return next((o for o in new if o.name == (ONLY or name) + '.' + nm), None)


use = emp('use')
hero_parts = []
if use is not None:
    up = use.matrix_world.translation.copy()
    up.z = 0
    look = up + use.matrix_world.to_3x3() @ Vector((0, -1, 0))
    h = P.make_hero(up, look)
    hero_parts = [c for c in h.children]

grid = []
if 'cells' in OPT:
    cx, cy = [int(v) for v in OPT['cells'].lower().split('x')]
    gm = toon.toon_mat('GridLine', color=hx('#3E5A2A'))
    W, D = cx * CELL, cy * CELL
    for i in range(cx + 1):
        x = -W / 2 + i * CELL
        grid.append(geo.mk_obj('grid_x%d' % i, IT.bm_box((0.025, D, 0.004), center=(x, 0, 0.002)), gm, smooth=False))
    for j in range(cy + 1):
        y = -D / 2 + j * CELL
        grid.append(geo.mk_obj('grid_y%d' % j, IT.bm_box((W, 0.025, 0.004), center=(0, y, 0.002)), gm, smooth=False))

P.setup_outline([(meshes, 1, False), (hero_parts, 2, False)])
cam = P.ST['cam']
d = os.path.join(OUT, (ONLY or name) + OPT.get('tag', ''))
os.makedirs(d, exist_ok=True)


def iso(width, target, az_deg=None):
    e = rad(ISO['elevation_deg'])
    az = rad(ISO['azimuth_deg'] if az_deg is None else az_deg)
    v = Vector((math.cos(e) * math.sin(az), -math.cos(e) * math.cos(az), math.sin(e)))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = width
    cam.location = Vector(target) + v * 60
    cam.rotation_euler = (rad(90) - e, 0, az)


tgt = Vector((ctr.x, ctr.y, 0.0))
diag = (Vector(hi) - Vector(lo)).length
if 'close' in FRAMES:
    P.set_mode(False)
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
    a_ = P._load(os.path.join(d, '03_game20.png'))
    g = (a_[..., 0] * 0.299 + a_[..., 1] * 0.587 + a_[..., 2] * 0.114)
    k = 9
    pad = np.pad(g, k, mode='edge')
    bl = np.zeros_like(g)
    for dy in range(-k, k + 1, 3):
        for dx in range(-k, k + 1, 3):
            bl += pad[k + dy:k + dy + g.shape[0], k + dx:k + dx + g.shape[1]]
    bl /= ((2 * k) // 3 + 1) ** 2
    out = np.ones((g.shape[0], g.shape[1] * 2, 4), dtype=np.float32)
    out[:, :g.shape[1], 0] = out[:, :g.shape[1], 1] = out[:, :g.shape[1], 2] = g
    out[:, g.shape[1]:, 0] = out[:, g.shape[1]:, 1] = out[:, g.shape[1]:, 2] = bl
    P._save(out, os.path.join(d, '09_game20_bw.png'))
if 'night' in FRAMES:
    P.set_mode(True)
    iso(ISO['frame_width_m']['default'], tgt + Vector((0, 0, 0.8)))
    P.render(os.path.join(d, '04_night.png'))
    P.set_mode(False)
if 'side' in FRAMES:
    P.set_mode(False)
    P.look_at(Vector((ctr.x + diag * 2.2, ctr.y - diag * 0.35, 0.6)), Vector((ctr.x, ctr.y, ctr.z * 0.8)), 30)
    P.render(os.path.join(d, '07_side.png'))
if 'back' in FRAMES:
    P.set_mode(False)
    iso(ISO['frame_width_m']['default'], tgt + Vector((0, 0, 0.8)), az_deg=ISO['azimuth_deg'] + 180)
    P.render(os.path.join(d, '08_back.png'))
for o in grid:
    o.hide_render = True
if 'sil' in FRAMES or 'sil8' in FRAMES:
    P.silhouette(True, keep=meshes)
    if 'sil' in FRAMES:
        iso(ISO['frame_width_m']['default'], tgt + Vector((0, 0, 0.8)))
        P.render(os.path.join(d, '05_sil.png'))
    if 'sil8' in FRAMES:
        tiles = []
        for k8 in range(8):                      # поворот модели на 45° k8 = камера на −45° k8 по азимуту
            iso(ISO['frame_width_m']['pinch_max'] * 0.45, Vector((0, 0, 0.6)), az_deg=ISO['azimuth_deg'] - 45 * k8)
            pth = os.path.join(d, '_sil8_%d.png' % k8)
            P.render(pth, res=(400, 300))
            tiles.append(pth)
        P.montage(tiles, 4, os.path.join(d, '06_sil8.png'))
        for pth in tiles:
            os.remove(pth)
    P.silhouette(False)
print('SHOTS', d)

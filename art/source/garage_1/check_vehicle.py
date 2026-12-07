# Проверка гаража на машину: .glb гаража и .glb машины вместе (обе только читаются).
#   garage_1 ← veh_buggy (ворота распахнуты), garage_2 ← veh_rover с экранированием и сложенными мачтами (ворота подняты,
#   крюк тали в позе по умолчанию — поднят). Печатает запас проёма и внутри, ищет пересечения сеток на всём пути выезда (шаг 0,1 м).
# Запуск: art/source/lib/brun.sh art/source/garage_1/check_vehicle.py garage_2 out=<папка>
# Кадры: <гараж>_veh_door.png (фасад в лоб, машина в проёме), _veh_game.png (игровая камера, машина выезжает),
#   _veh_slot.png (машина на veh_slot, разрез сверху), _veh_slot_side.png (разрез сбоку).
import bpy, os, sys, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import preview as P, items_s2 as IT, shelter as SH, look
a = sys.argv[sys.argv.index('--') + 1:]
OPT = dict(x.split('=', 1) for x in a if '=' in x)
G = [x for x in a if '=' not in x][0]
VEH = {'garage_1': 'veh_buggy', 'garage_2': 'veh_rover'}[G]
EXP = os.path.join(HERE, '..', '..', 'export')
OUT = OPT['out']
os.makedirs(OUT, exist_ok=True)
sc = P.setup_scene((1600, 1200), 32)
SH.make_shelter_ground()
gn, groots = IT.import_glb(os.path.join(EXP, G + '.glb'))
vn, vroots = IT.import_glb(os.path.join(EXP, VEH + '.glb'))
by = {o.name: o for o in gn}
vy = {o.name: o for o in vn}


def turn(o, ax, deg):
    o.rotation_mode = 'XYZ'
    o.rotation_euler['XYZ'.index(ax)] += math.radians(deg)


if G == 'garage_2':
    by[G + '.door_roll'].scale.z = 0.02
    # крюк — в позе по умолчанию (поднят), без ручного подъёма
    for s in 'lr':
        turn(vy['veh_rover.mast_' + s], 'X', -120)
    OPEN = ('door_roll',)
else:
    turn(by[G + '.gate_l'], 'Z', -100)
    turn(by[G + '.gate_r'], 'Z', 100)
    OPEN = ()
bpy.context.view_layer.update()
slot = by[G + '.veh_slot'].matrix_world.translation.copy()
vr = vroots[VEH]
base0 = vr.matrix_world.copy()


def pts(objs):
    return [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]


FACE = {}


def bvh(objs, keep=False):
    V, F = [], []
    for o in objs:
        if o.type == 'MESH':
            k = len(V)
            V += [o.matrix_world @ v.co for v in o.data.vertices]
            for p in o.data.polygons:
                if keep:
                    FACE[len(F)] = (o.name, max(V[k + i].z for i in p.vertices))
                F.append(tuple(k + i for i in p.vertices))
    return BVHTree.FromPolygons(V, F)


gm = [o for o in gn if o.type == 'MESH']
tree = bvh([o for o in gm if not any(o.name.endswith(x) for x in OPEN)], keep=True)


def put(y):
    vr.matrix_world = Matrix.Translation((slot.x, y, slot.z + 0.005)) @ base0
    bpy.context.view_layer.update()


put(slot.y)
vp = pts(vn)
lo = [min(p[i] for p in vp) for i in range(3)]
hi = [max(p[i] for p in vp) for i in range(3)]
print('VEH на veh_slot: x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f (высота от пола %.2f)' % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], hi[2] - slot.z))
bad = []
y = slot.y
while y > slot.y - 11.0:
    put(y)
    # касание пола протектором не считаем: грань гаража целиком ниже 3 см над полом veh_slot
    ov = [FACE[i][0] for i, j in tree.overlap(bvh(vn)) if FACE[i][1] > slot.z + 0.03]
    if ov:
        bad.append((round(y, 2), len(ov), sorted(set(ov))[:4]))
    y -= 0.25
print('ПУТЬ выезда: пересечений', bad if bad else 'нет')
# запас: лучи от габаритной рамки машины в проёме
put(slot.y)
cz = (lo[2] + hi[2]) / 2
for nm, d in (('вверх', (0, 0, 1)), ('влево', (-1, 0, 0)), ('вправо', (1, 0, 0)), ('вперёд', (0, -1, 0)), ('назад', (0, 1, 0))):
    best = 9.0
    dv = Vector(d)
    for p in vp[::3]:
        h = tree.ray_cast(p + dv * 0.001, dv, 9.0)
        if h[0] is not None and p.z > slot.z + 0.15:
            best = min(best, h[3])
    print('ЗАПАС на месте %s %.2f' % (nm, best))
P.setup_outline([(gm, 1, False), ([o for o in vn if o.type == 'MESH'], 2, False)])
cam = P.ST['cam']
P.set_mode(False)


def ortho(width, target, e, az, clip=0.1, dist=60):
    e, az = math.radians(e), math.radians(az)
    v = Vector((math.cos(e) * math.sin(az), -math.cos(e) * math.cos(az), math.sin(e)))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = width
    cam.location = Vector(target) + v * dist
    cam.rotation_euler = (math.radians(90) - e, 0, az)
    cam.data.clip_start = clip
    cam.data.clip_end = 400


H = hi[2]
yd = {'garage_1': -2.3, 'garage_2': -3.0}[G]
put(yd + (0.2 if G == 'garage_1' else 1.2))
ortho(9.0 if G == 'garage_2' else 7.0, (0, 0, 2.6 if G == 'garage_2' else 2.0), 2, 0)
P.render(os.path.join(OUT, G + '_veh_door.png'))
put(yd - 0.4)
ortho(15.0 if G == 'garage_2' else 12.0, (0, -1.5, 1.5), 45, 45)
P.render(os.path.join(OUT, G + '_veh_game.png'))
put(slot.y)
cut = 3.6 if G == 'garage_2' else 2.6
ortho(13.5, (0, 0, 0), 89.9, 0, clip=60 - cut)
P.render(os.path.join(OUT, G + '_veh_slot.png'))
ortho(12.5, (0, 0, 2.6), 1, 90, clip=60 - 2.2 if G == 'garage_2' else 60 - 1.4)
P.render(os.path.join(OUT, G + '_veh_slot_side.png'))
# «стены и крыша скрыты»: игра растворяет то, что между камерой и героем. Убираем ближние к камере стену фасада,
# восточную стену и крышу (garage_2 — восточную половину арки), смотрим игровой камерой: машина на veh_slot, пол
# и внутренние стороны дальних стен должны быть видны и освещены.
import bmesh
CUT = {'garage_1': lambda c: c.z > 0.3 and (c.y < -2.3 + 0.6 or c.x > 2.7 - 0.6 or c.z > 2.85),
       'garage_2': lambda c: c.z > 0.3 and (c.x > 0.15 or c.y < -3.0 + 0.6)}[G]
for o in gm:
    bm = bmesh.new()
    bm.from_mesh(o.data)
    mw = o.matrix_world
    kill = [f for f in bm.faces if CUT(mw @ f.calc_center_median())]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(o.data)
    bm.free()
put(slot.y)
bpy.context.view_layer.update()
ortho(15.0 if G == 'garage_2' else 12.0, (0, 0.5, 1.0), 45, 45)
P.render(os.path.join(OUT, G + '_veh_cut.png'))
P.set_mode(True)
P.render(os.path.join(OUT, G + '_veh_cut_night.png'))
P.set_mode(False)
print('CHECK_VEH', OUT)

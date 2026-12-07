# Кадр .glb постройки в позе (дверцы открыты, друза на ступени роста) — честный вид: запечённые карты, тун-шейдер, контур.
# Запуск: art/source/lib/brun.sh art/source/garage_1/pose_shot.py art/export/<модель>.glb out=<файл.png> width=6 at=0,0,1
#   [rot=door_1:Z:-110,…] [scale=crystal_1:0.35,…] [move=crane_hook:Z:0.9] [night=1] [az=45 el=45] [res=1600x1200]
#   hero=1 — болванка героя на пустышке use (как в building_shots_full)
#   sil8=<ширина кадра, м> — вместо кадра лист из 8 силуэтов через 45° (гаражи не влезают в лист building_shots_full)
# Оси — как в Blender после загрузки .glb (Z — вверх).
import bpy, os, sys, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import preview as P, items_s2 as IT, shelter as SH
a = sys.argv[sys.argv.index('--') + 1:]
OPT = dict(x.split('=', 1) for x in a if '=' in x)
src = os.path.join(HERE, '..', '..', '..', [x for x in a if '=' not in x][0])
name = os.path.splitext(os.path.basename(src))[0]
sc = P.setup_scene(tuple(int(v) for v in OPT.get('res', '1600x1200').split('x')), 32)
SH.make_shelter_ground()
new, roots = IT.import_glb(src)
by = {o.name: o for o in new}
for r in [x for x in OPT.get('rot', '').split(',') if x]:
    nd, ax, deg = r.split(':')
    o = by[name + '.' + nd]
    o.rotation_mode = 'XYZ'
    o.rotation_euler['XYZ'.index(ax)] += math.radians(float(deg))
for r in [x for x in OPT.get('scale', '').split(',') if x]:
    nd, k = r.split(':')
    by[name + '.' + nd].scale = (float(k),) * 3
for r in [x for x in OPT.get('move', '').split(',') if x]:
    nd, ax, d = r.split(':')
    by[name + '.' + nd].location['XYZ'.index(ax)] += float(d)
hero_parts = []
if OPT.get('hero') == '1':                      # болванка героя 1,75 м на пустышке use, лицом к постройке
    use = by.get(name + '.use')
    if use is not None:
        bpy.context.view_layer.update()
        up = use.matrix_world.translation.copy()
        up.z = 0
        h = P.make_hero(up, up + use.matrix_world.to_3x3() @ Vector((0, -1, 0)))
        hero_parts = [c for c in h.children]
P.setup_outline([([o for o in new if o.type == 'MESH'], 1, False), (hero_parts, 2, False)])
P.set_mode(OPT.get('night') == '1')
cam = P.ST['cam']
os.makedirs(os.path.dirname(OPT['out']), exist_ok=True)


def view(e, az, width, at):
    e, az = math.radians(e), math.radians(az)
    v = Vector((math.cos(e) * math.sin(az), -math.cos(e) * math.cos(az), math.sin(e)))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = width
    cam.location = Vector(at) + v * 60
    cam.rotation_euler = (math.radians(90) - e, 0, az)


AT = [float(x) for x in OPT.get('at', '0,0,1').split(',')]
if OPT.get('sil8'):
    P.silhouette(True, keep=[o for o in new if o.type == 'MESH'])
    tiles = []
    for k in range(8):
        view(45, 45 - 45 * k, float(OPT['sil8']), AT)
        tiles.append(OPT['out'] + '.%d.png' % k)
        P.render(tiles[-1], res=(400, 300))
    P.montage(tiles, 4, OPT['out'])
    for t in tiles:
        os.remove(t)
else:
    view(float(OPT.get('el', 45)), float(OPT.get('az', 45)), float(OPT.get('width', 6)), AT)
    P.render(OPT['out'])
print('POSE', OPT['out'])

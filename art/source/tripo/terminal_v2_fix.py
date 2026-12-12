"""Торговый терминал terminal_v2 (задача 8 ревизии, 2026-12-13): подвижные части и пустышки по записи terminal.

Исходник — модель из репозитория до правки (в art/source её нет), поэтому прогон повторяемый:
brun.sh terminal_v2_fix.py → art/export/terminal_v2.glb
Узлы: cell_door (правая нижняя ячейка, петли слева, поворот вокруг вертикали; за ней ниша со свёртком),
flag (флажок на правом боку: в файле опущен, поднять — 180° вокруг оси «перед — зад»), screen, use, bubble."""
import bpy, bmesh, sys, os, math, subprocess, tempfile
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from station_parts import steel, flatten, take, bisect, origin, point, cylinder, join, by_center, inbox

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
SRC_REV = 'b07a6ea:art/export/terminal_v2.glb'
src = os.path.join(tempfile.mkdtemp(), 'terminal_v2_src.glb')
with open(src, 'wb') as f:
    pointer = subprocess.run(['git', '-C', REPO, 'show', SRC_REV], capture_output=True, check=True).stdout
    subprocess.run(['git', '-C', REPO, 'lfs', 'smudge'], input=pointer, stdout=f, check=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
bpy.context.view_layer.update()
objs = list(bpy.context.scene.objects)
root = next(o for o in objs if o.type == 'EMPTY')
body = next(o for o in objs if o.type == 'MESH')
body.parent = None
flatten(body)

# ---------- ячейка ----------
X0, X1, Z0, Z1, YF, YB = 0.362, 0.688, 0.592, 0.866, -0.13, 0.02
zone = (X0 - 0.03, X1 + 0.03, -0.2, YF, Z0 - 0.03, Z1 + 0.03)
for axis, at in ((0, X0), (0, X1), (2, Z0), (2, Z1)):
    bisect(body, axis, at, zone)
door = take(objs, body, 'cell_door', by_center((X0, X1, -0.2, YF, Z0, Z1)))


def box(bm, x0, x1, y0, y1, z0, z1, slot, inward=False, skip=()):
    vs = bmesh.ops.create_cube(bm, size=1)['verts']
    for v in vs:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
    faces = list({f for v in vs for f in v.link_faces})
    bm.normal_update()
    gone = []
    for f in faces:
        f.material_index = slot
        n = f.normal
        if any(n[a] * s > 0.9 for a, s in skip):
            gone.append(f)
        elif inward:
            f.normal_flip()
    bmesh.ops.delete(bm, geom=gone, context='FACES_ONLY')


def add(obj, mats, boxes):
    slots = []
    for m in mats:
        obj.data.materials.append(m)
        slots.append(len(obj.data.materials) - 1)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for args, m, kw in boxes:
        box(bm, *args, slots[m], **kw)
    bm.to_mesh(obj.data)
    bm.free()


dark = steel('term_cell', (0.10, 0.11, 0.12))
paper = steel('term_parcel', (0.66, 0.52, 0.34))
twine = steel('term_twine', (0.25, 0.17, 0.10))
inside = steel('term_door_back', (0.24, 0.25, 0.27))
FRONT = -0.163
add(body, [dark, paper, twine], [
    ((X0, X1, FRONT, YB, Z0, Z1), 0, dict(inward=True, skip=((1, -1),))),              # ниша, открыта спереди
    ((0.43, 0.63, -0.12, -0.02, Z0, Z0 + 0.13), 1, {}),                                # свёрток
    ((0.522, 0.538, -0.122, -0.018, Z0, Z0 + 0.132), 2, {}),                           # бечёвка
    ((0.428, 0.632, -0.122, -0.018, Z0 + 0.06, Z0 + 0.074), 2, {}),
])
add(door, [inside], [((X0 + 0.004, X1 - 0.004, -0.149, -0.139, Z0 + 0.004, Z1 - 0.004), 0, {})])  # толщина дверцы, за выемкой таблички
origin(door, (X0, -0.156, (Z0 + Z1) / 2))

# ---------- флажок ----------
FX, FY, FZ = 0.955, -0.1, 1.2
red = steel('term_flag', (0.72, 0.17, 0.10))
rod = steel('term_flag_rod', (0.30, 0.31, 0.33))
arm = cylinder(objs, 'flag', (FX, FY, FZ - 0.14), 0.014, 0.28, 2, rod, 8)
disc = cylinder(objs, 'disc', (FX, FY, FZ - 0.33), 0.085, 0.022, 1, red, 20)
rim = cylinder(objs, 'rim', (FX, FY - 0.013, FZ - 0.33), 0.055, 0.006, 1, steel('term_flag_mark', (0.86, 0.82, 0.72)), 20,
               hole=0.036)
hub = cylinder(objs, 'hub', (FX, FY, FZ), 0.03, 0.04, 1, rod, 12)
for o in (arm, disc, rim, hub):
    o.data.transform(o.matrix_world)
    o.matrix_world.identity()
flag = join(objs, [arm, disc, rim, hub], 'flag')
origin(flag, (FX, FY, FZ))
# кронштейн на боку корпуса
add(body, [rod], [((0.81, FX, FY + 0.022, FY + 0.05, FZ - 0.025, FZ + 0.025), 0, {}),
                  ((FX - 0.02, FX + 0.02, FY + 0.012, FY + 0.05, FZ - 0.02, FZ + 0.02), 0, {})])

# ---------- точки ----------
screen = point(objs, 'screen', (0.0, -0.18, 1.2))
use = point(objs, 'use', (0.0, -0.91, 0.0))
bubble = point(objs, 'bubble', (0.0, 0.0, 2.55))
for o in (body, door, flag, screen, use, bubble):
    keep = o.matrix_world.copy()
    o.parent = root
    bpy.context.view_layer.update()
    o.matrix_world = keep
body.name = 'Body'

tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in (body, door, flag)}
print('TRIS', tris, sum(tris.values()))
bpy.ops.export_scene.gltf(filepath=f'{REPO}/art/export/terminal_v2.glb', export_format='GLB', export_yup=True,
                          export_image_format='AUTO')

"""Общее для правок приёмки 2026-12-12 «не бета»: вход — готовая модель art/concept/tripo/<id>/<id>.glb
(не меняется), выход — art/export/<id>.glb, поэтому повторный запуск даёт тот же результат."""
import bpy, bmesh, math, os, subprocess, tempfile
from mathutils import Vector

ROOT = '/Users/maxtall/Farm/art'


def local(path):
    """Если на диске только указатель git-lfs (модель выгружена), развернуть копию во временной папке."""
    with open(path, 'rb') as f:
        data = f.read(200)
    if not data.startswith(b'version https://git-lfs'):
        return path
    full = os.path.join(tempfile.mkdtemp(), os.path.basename(path))
    with open(full, 'wb') as f:
        subprocess.run(['git', '-C', ROOT, 'lfs', 'smudge'], input=data, stdout=f, check=True)
    return full


def load(key):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=local(f'{ROOT}/concept/tripo/{key}/{key}.glb'))
    bpy.context.view_layer.update()
    return {o.name: o for o in bpy.context.scene.objects}


def deform(o, f):
    """f(точка мира) -> точка мира для каждой вершины; у пустышки двигается место."""
    if o.type != 'MESH':
        o.matrix_world.translation = f(o.matrix_world.translation.copy())
        return
    M = o.matrix_world.copy(); inv = M.inverted()
    for v in o.data.vertices:
        v.co = inv @ f(M @ v.co)
    o.data.update()


def welded_open(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    n = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    bm.free()
    return n


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def save(key):
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
    size = [round(max(p[i] for p in pts) - min(p[i] for p in pts), 3) for i in range(3)]
    print('REPORT', key, 'SIZE', size, 'TRIS', sum(map(tris, ms)), 'OPEN', {o.name: welded_open(o) for o in ms})
    bpy.ops.export_scene.gltf(filepath=f'{ROOT}/export/{key}.glb', export_format='GLB', export_yup=True,
                              export_image_format='AUTO')

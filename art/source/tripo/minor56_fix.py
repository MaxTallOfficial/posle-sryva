"""Мелочи приёмки 56 (reports/models-2026-12-12/Приёмка-56.md). Берёт готовые модели из art/export и пишет туда же;
повторный запуск ничего не меняет. Идёт после скриптов правки самих вещей.

- размеры: geode ниже, crop_carrot_s1 шире, pack_dural по ширине и глубине, cellar_village глубже — до записи;
- инструменты: рабочий конец tool_pick_2, tool_pick_3, tool_axe_2, tool_axe_3 смотрел по +X, у остальных и у
  tools_t1 / tools_hero — по −Y (в кисть инструмент встаёт без поворота): поворот на −90° вокруг вертикали.
  Пустышки только переезжают, своего поворота не получают (как у прочих отдельных инструментов).

art/source/lib/brun.sh art/source/tripo/minor56_fix.py"""
import bpy, math, os
from mathutils import Vector, Matrix

EXPORT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../export')
SIZE = {'geode': (None, None, 0.16), 'crop_carrot_s1': (0.15, None, None), 'pack_dural': (0.5, 0.3, None),
        'cellar_village': (None, 3.6, None)}
TURN = {'tool_pick_2': 'tip', 'tool_pick_3': 'tip', 'tool_axe_2': 'blade', 'tool_axe_3': 'blade'}


def load(ident):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'{EXPORT}/{ident}.glb')
    bpy.context.view_layer.update()
    return bpy.data.objects[ident]


def size():
    pts = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
    return [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]


def apply(root, M):
    """M (поворот или масштаб вокруг начала) — в вершины и в места узлов; свой поворот узлов не меняется"""
    obs, stack = [], list(root.children)
    while stack:
        o = stack.pop(0); obs.append(o); stack += o.children
    world = {o: o.matrix_world.copy() for o in obs}
    for o in obs:
        w = world[o]
        if o.type == 'MESH':
            R = w.to_3x3().to_4x4()
            o.data.transform(R.inverted() @ M @ R)
        new = w.copy(); new.translation = M @ w.translation
        o.matrix_world = new
        bpy.context.view_layer.update()


def save(ident):
    print('SIZE', ident, [round(x, 3) for x in size()])
    for o in bpy.data.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{EXPORT}/{ident}.glb', export_format='GLB', export_yup=True,
                              export_image_format='AUTO')


for ident, want in SIZE.items():
    root = load(ident); now = size()
    k = [w / n if w and abs(w / n - 1) > 0.02 else 1.0 for w, n in zip(want, now)]
    if k == [1.0, 1.0, 1.0]:
        print('SKIP', ident); continue
    apply(root, Matrix.Diagonal((*k, 1.0))); save(ident)

for ident, mark in TURN.items():
    root = load(ident); p = bpy.data.objects[mark].matrix_world.translation
    if not p.x > abs(p.y):
        print('SKIP', ident); continue
    apply(root, Matrix.Rotation(-math.pi / 2, 4, 'Z')); save(ident)

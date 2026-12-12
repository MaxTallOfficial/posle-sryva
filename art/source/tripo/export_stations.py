"""Новые модели станков из Tripo -> art/export/<id>.glb по договору узлов старых моделей.

art/source/lib/brun.sh art/source/tripo/export_stations.py [id ...]     (без id — все)

Договор старой модели (имена, иерархия, пустышки, габариты) снимается один раз в
export_stations.json: дальше art/export/<id>.glb уже новый, читать с него нечего.
Неотделённые подвижные части не строятся, их список печатается строкой REPORT."""
import bpy, sys, json, os
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import station_parts, vise_split

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # art/
CONTRACT = f'{ROOT}/source/tripo/export_stations.json'
IDS = ('forge garage_1 kitchen loom_1 loom_2 medbay smelter_3 stonecutter_1 stonecutter_2 stonecutter_3 storage '
       'supply_box terminal toolbox_old workbench_0 workbench_1 workbench_2 workbench_3 workbench_4 '
       'worker_post yard_pole').split()  # workbench_5 — чужая незакоммиченная правка, не трогать

# сжатие (по горизонтали, по высоте): у плавильни 3 кладка с батареями и краном 4,4 м при площадке 2,7 × 2,7
SCALE = {'smelter_3': (0.60, 0.85)}
# точки, которые пропорциональный пересчёт ставит мимо (метры Blender, Z вверх, фасад −Y)
POINTS = {
    'forge': {'smoke': (-0.66, 0.06, 3.95), 'fx_sparks': (0.5, -0.85, 1.2), 'use': (1.3, -0.8, 0), 'worker_spot': (0.95, -0.3, 0)},
    'kitchen': {'smoke': (-1.63, 0.41, 3.2), 'steam': (-0.18, -0.03, 2.0)},
    # скип идёт от шкива вперёд вдоль правой опоры, готовое — на полочке слева
    'smelter_3': {'smoke': (-0.84, 0.63, 3.3), 'fx_arc': (0, 0.39, 2.05), 'fx_sparks': (0, -0.3, 1.55), 'use': (0.7, -1.5, 0),
                  'skip_low': (0.81, -0.8, 0.6), 'skip_high': (0.81, -0.15, 2.2), 'load': (0.81, -0.85, 0.8),
                  'out_shelf': (-1.16, -0.64, 0.57), 'out_shelf_1': (-1.3, -0.64, 0.57), 'out_shelf_2': (-1.16, -0.64, 0.57),
                  'out_shelf_3': (-1.02, -0.64, 0.57)},
    'stonecutter_3': {'out_pallet': (1.61, -0.66, 0.23), 'out_pallet_1': (1.61, -0.66, 0.23),
                      'out_pallet_2': (1.61, -0.66, 0.43), 'out_pallet_3': (1.61, -0.66, 0.63)},
    # верстаки: use и fx_work держатся тисков новой модели с тем же отступом, что у старой
    'workbench_0': {'vise': (1.13, -0.83, 1.27), 'fx_work': (1.13, -0.8, 1.33), 'use': (1.53, -1.15, 0), 'out_top': (0.19, -0.05, 1.02)},
    'workbench_1': {'vise': (1.14, -0.83, 1.17), 'fx_work': (1.14, -0.8, 1.23), 'use': (1.54, -1.15, 0),
                    'out_top': (0.2, -0.31, 0.98), 'out_top_2': (-0.62, -0.37, 0.98)},
    'workbench_2': {'fx_work': (1.14, -0.56, 1.37), 'use': (0.95, -1.25, 0), 'fx_drill': (0.72, -0.3, 1.3),
                    'out_top': (-0.92, -0.26, 1.15), 'out_top_2': (-0.36, -0.3, 1.15)},
    'workbench_3': {'fx_work': (1.05, -0.56, 1.18), 'use': (0.85, -1.27, 0), 'fx_sparks': (-0.55, -0.85, 1.1),
                    'out_top': (-0.2, -0.3, 0.8), 'out_top_2': (0.3, -0.3, 0.8)},
    'workbench_4': {'fx_work': (1.04, -0.59, 1.12), 'use': (0.85, -1.3, 0),
                    'out_top': (-0.97, -0.34, 0.76), 'out_top_2': (-0.45, -0.34, 0.76)},
}
# части, которые игра крутит, а крутить нечем: начало координат на земле — partAxis() их не вращает
NO_SPIN = {('loom_2', 'rollers')}


def world_points(objs):
    return [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]


def bounds(objs):
    p = world_points(objs)
    return [[min(v[i] for v in p) for i in range(3)], [max(v[i] for v in p) for i in range(3)]]


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere')]:
        bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    return list(bpy.context.scene.objects)


def contract(key):
    data = json.load(open(CONTRACT)) if os.path.exists(CONTRACT) else {}
    if key not in data:
        objs = load(f'{ROOT}/export/{key}.glb')
        data[key] = {'bounds': bounds(objs), 'nodes': [
            {'name': o.name, 'parent': o.parent.name if o.parent else None, 'mesh': o.type == 'MESH',
             'pos': list(o.matrix_world.translation), 'rot': list(o.matrix_world.to_quaternion())}
            for o in objs]}
        json.dump(data, open(CONTRACT, 'w'), ensure_ascii=False, indent=0, sort_keys=True)
    return data[key]


def short(name):
    return name.rsplit('.', 1)[-1]


def move_origin(o, to):
    """Переносит начало координат меша в точку мира, не двигая саму геометрию."""
    local = o.matrix_world.inverted() @ to
    o.data.transform(Matrix.Translation(-local))
    o.matrix_world = o.matrix_world @ Matrix.Translation(local)


def remap(p, old, new):
    """Внутри габаритов — пропорционально, снаружи — тот же отступ от грани."""
    out = []
    for i in range(3):
        lo, hi, nlo, nhi = old[0][i], old[1][i], new[0][i], new[1][i]
        if p[i] < lo:
            out.append(nlo - (lo - p[i]))
        elif p[i] > hi:
            out.append(nhi + (p[i] - hi))
        else:
            out.append(nlo + (p[i] - lo) / max(hi - lo, 1e-6) * (nhi - nlo))
    return Vector(out)


def clear_front(objs, o):
    """Точка героя внутри вещи отъезжает вперёд (к −Y), пока вокруг не станет 0,3 м."""
    verts, faces = [], []
    for m in objs:
        if m.type == 'MESH':
            n = len(verts)
            verts += [m.matrix_world @ v.co for v in m.data.vertices]
            faces += [[n + i for i in p.vertices] for p in m.data.polygons]
    tree = BVHTree.FromPolygons(verts, faces)
    p = o.matrix_world.translation.copy()
    while min(tree.find_nearest(p + Vector((0, 0, z)))[3] for z in (0.5, 0.8, 1.1, 1.4)) < 0.3:
        p.y -= 0.05
    o.matrix_world.translation = p


def export(key):
    old = contract(key)
    objs = load(f'{ROOT}/concept/tripo/{key}/{key}.glb')
    bpy.ops.object.select_all(action='DESELECT')
    world = {o: o.matrix_world.copy() for o in objs}
    for o in objs:  # плоская сцена: дальше всё в мировых координатах, иерархию соберём заново
        o.parent = None
        o.matrix_world = world[o]

    h, v = SCALE.get(key, (1, 1))
    k = Matrix.Diagonal((h, h, v, 1))
    for o in objs:
        loc, rot, sca = o.matrix_world.decompose()
        if o.type == 'MESH':  # сжатие запекаем в вершины, чтобы у узлов не было неравного масштаба
            o.data.transform(rot.to_matrix().to_4x4().inverted() @ k @ Matrix.LocRotScale(None, rot, sca))
        o.matrix_world = Matrix.LocRotScale(k @ loc, rot, None)
    bpy.context.view_layer.update()
    lift = Vector((0, 0, -bounds(objs)[0][2]))
    for o in objs:
        if o.name != key:
            o.matrix_world = Matrix.Translation(lift) @ o.matrix_world
    bpy.context.view_layer.update()
    new = bounds(objs)
    vise_split.split(key, objs)  # тиски верстаков 0 и 1: узлы, которые двигает workbench.ts
    station_parts.split(key, objs)  # остальные подвижные части, слитые Tripo

    nodes = {n['name']: n for n in old['nodes']}
    base = f'{key}.base' if f'{key}.base' in nodes else None
    by_short = {short(n).lower(): n for n in nodes}
    made = {key: next(o for o in objs if o.name == key)}
    extra = []
    for o in objs:
        if o.name == key:
            continue
        name = (base or 'Body') if o.name == 'Body' else by_short.get(o.name.lower())
        if name is None:
            extra.append(o)
            continue
        o.name = name
        made[name] = o

    def depth(n):
        return 0 if n['parent'] is None else 1 + depth(nodes[n['parent']])

    for n in sorted(old['nodes'], key=depth):
        name, s = n['name'], short(n['name'])
        goods = s.startswith('out_')  # кучки готового: в новой это только место, без геометрии
        if name not in made:
            if n['mesh'] and not goods:
                continue
            o = bpy.data.objects.new(name, None)
            bpy.context.scene.collection.objects.link(o)
            o.empty_display_size = 0.1
            pos = Vector(POINTS.get(key, {}).get(s) or remap(n['pos'], old['bounds'], new))
            o.matrix_world = Matrix.LocRotScale(pos, Quaternion(n['rot']), None)
            made[name] = o
        else:
            o = made[name]
            if o.type == 'EMPTY' and name != key:  # пустышка уже есть в новой: место берём новое, поворот старый
                pos = Vector(POINTS.get(key, {}).get(s) or o.matrix_world.translation)
                o.matrix_world = Matrix.LocRotScale(pos, Quaternion(n['rot']), None)
            if (key, s) in NO_SPIN:
                move_origin(o, Vector((o.matrix_world.translation.x, o.matrix_world.translation.y, 0)))
    for o in made.values():
        if o.type == 'EMPTY' and short(o.name) == 'use' and key != 'garage_1':
            clear_front(objs, o)
    for o in extra:
        o.name = f'{key}.{o.name}' if base else o.name
        made[o.name] = o
    bpy.context.view_layer.update()

    for name, o in made.items():
        if name == key:
            continue
        parent = nodes[name]['parent'] if name in nodes else (base or key)
        p = made.get(parent) or made[key]
        keep = o.matrix_world.copy()
        o.parent = p
        o.matrix_parent_inverse = Matrix()
        bpy.context.view_layer.update()
        o.matrix_world = keep
        bpy.context.view_layer.update()

    shorts = {short(o.name): o for o in made.values()}
    for child, par in station_parts.NEST.get(key, {}).items():
        o, keep = shorts[child], shorts[child].matrix_world.copy()
        o.parent = shorts[par]
        o.matrix_parent_inverse = Matrix()
        bpy.context.view_layer.update()
        o.matrix_world = keep
        bpy.context.view_layer.update()

    bpy.ops.export_scene.gltf(filepath=f'{ROOT}/export/{key}.glb', export_format='GLB', export_yup=True)
    size = [round(new[1][i] - new[0][i], 2) for i in range(3)]
    missing = sorted(short(n['name']) for n in old['nodes']
                     if n['mesh'] and (n['name'] not in made or made[n['name']].type != 'MESH')
                     and short(n['name']) not in ('base', 'Body', 'Details') and not short(n['name']).startswith('out_'))
    print('REPORT', key, 'dims', size, 'unbuilt', missing, 'extra', sorted(o.name for o in extra))


for key in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) or IDS:
    export(key)

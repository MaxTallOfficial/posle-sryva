# Проверка газонокосильщика: голова при поворотах и наклонах не входит в корпус, крышку мотора и мешок.
# Позы — как в игре (game/src/mower.ts): поворот головы до ±75° (покой качает ±30°), наклон −8° («вздрогнул»)
# и +24° (остов), антенна свисает на 72° (ЭМИ, остов) и качается на ±6°.
#
# Запуск (по выгруженному .glb):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b --factory-startup --python art/source/mower/check_mower.py --python-exit-code 1 -- [путь к .glb]
# Таблица — в выводе и в MOWER_RENDERS/maps/head_clearance.json. Шея (стоит в деке) из проверки исключена.
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

YAWS = (0, 30, -30, 60, -60, 75, -75)
PITCHES = (-8, 0, 24)
DROOPS = (-6.3, 0, 72)
EXTRA = {'остов': (8.6, 24, 72)}      # yaw 0,15 рад, голова поникла, антенна свисла


def _tris_world(obj, M, skip=None):
    """Треугольники сетки в мире с матрицей M; skip — множество индексов граней, которые не считать."""
    me = obj.data
    me.calc_loop_triangles()
    vs = [M @ v.co for v in me.vertices]
    polys = []
    for t in me.loop_triangles:
        if skip and t.polygon_index in skip:
            continue
        polys.append(tuple(t.vertices))
    return vs, polys


def _bvh(parts):
    """BVH по треугольникам и список вершин, которые в них входят (для замера зазора)."""
    verts, polys = [], []
    for obj, M, skip in parts:
        vs, ps = _tris_world(obj, M, skip)
        off = len(verts)
        verts += vs
        polys += [tuple(i + off for i in p) for p in ps]
    used = sorted({i for p in polys for i in p})
    return BVHTree.FromPolygons(verts, polys, all_triangles=True), [verts[i] for i in used]


def neck_faces(obj, pivot_world, r_max=0.075, h_max=0.11):
    """Грани шеи: связные куски сетки головы у самой оси поворота и ниже h_max над шарниром."""
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    inv = pivot_world.inverted() @ obj.matrix_world
    seen, skip = set(), set()
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        comp, stack = [], [f0]
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index); stack.append(g)
        pts = [inv @ v.co for f in comp for v in f.verts]
        if max(Vector((p.x, p.y)).length for p in pts) < r_max and max(p.z for p in pts) < h_max:
            skip |= {f.index for f in comp}
    bm.free()
    return skip


def clearance(head, antenna, obstacles, pivot_world, ant_world):
    """head = [(obj, skip)], antenna = [(obj, skip)], obstacles = [obj]; мировые матрицы шарниров головы и антенны.
    Возвращает список поз: пары пересекающихся треугольников и наименьший зазор (м) до препятствий."""
    ob_tree, _ = _bvh([(o, o.matrix_world, None) for o in obstacles])
    P = pivot_world
    A = ant_world
    rows = []
    poses = [(y, p, d) for y in YAWS for p in PITCHES for d in DROOPS]
    poses += list(EXTRA.values())
    for yaw, pitch, droop in poses:
        Mh = P @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ P.inverted()
        Ma = Mh @ A @ Matrix.Rotation(math.radians(droop), 4, 'X') @ A.inverted()
        parts = [(o, Mh @ o.matrix_world, s) for o, s in head] + [(o, Ma @ o.matrix_world, s) for o, s in antenna]
        tree, verts = _bvh(parts)
        hits = len(tree.overlap(ob_tree))
        gap = min((ob_tree.find_nearest(v)[3] for v in verts), default=9.0)
        rows.append(dict(yaw=yaw, pitch=pitch, droop=droop, hits=hits, gap=round(gap, 4)))
    return rows


def report(rows, title):
    bad = [r for r in rows if r['hits']]
    print('CLEARANCE', title, 'поз:', len(rows), 'с пересечениями:', len(bad),
          'наименьший зазор, см: %.1f' % (100 * min(r['gap'] for r in rows)))
    for p in PITCHES + (None,):
        sel = [r for r in rows if (p is None and (r['yaw'], r['pitch'], r['droop']) in EXTRA.values()) or
               (p is not None and r['pitch'] == p and (r['yaw'], r['pitch'], r['droop']) not in EXTRA.values())]
        if not sel:
            continue
        cells = []
        for y in YAWS if p is not None else sorted({r['yaw'] for r in sel}):
            rs = [r for r in sel if r['yaw'] == y]
            cells.append('%+d°: %d / %.1f см' % (y, sum(r['hits'] for r in rs), 100 * min(r['gap'] for r in rs)))
        print('  наклон %s:' % ('остов' if p is None else '%+d°' % p), ' | '.join(cells))
    return bad


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    here = os.path.dirname(os.path.abspath(__file__))
    glb = args[0] if args else os.path.join(here, '..', '..', 'export', 'mower.glb')
    out = os.path.join(os.environ.get('MOWER_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/mower-v3'), 'maps')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
    O = {o.name: o for o in bpy.data.objects}
    hp, ant = O['HeadPivot'], O['Antenna']
    head = [(O['Head'], neck_faces(O['Head'], hp.matrix_world)), (O['Face'], None)]
    moving = {'Head', 'Face', 'Antenna'}
    obst = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in moving]
    print('OBSTACLES', sorted(o.name for o in obst), 'NECK FACES', len(head[0][1]))
    rows = clearance(head, [(ant, None)], obst, hp.matrix_world.copy(), ant.matrix_world.copy())
    bad = report(rows, os.path.basename(glb))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'head_clearance.json'), 'w') as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    if bad:
        raise SystemExit('ГОЛОВА ПЕРЕСЕКАЕТСЯ С КОРПУСОМ: %d поз' % len(bad))

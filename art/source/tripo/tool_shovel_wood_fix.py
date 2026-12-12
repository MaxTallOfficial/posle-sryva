"""tool_shovel_wood — приёмка 2026-12-12: доска и Т-ручка 0,37 м при 0,22; 7,3 тыс. треугольников при 4000.
Всё дальше 3 см от оси черенка сжато поперёк (черенок круглый, как был); сетки сварены и прорежены
(проволочная обмотка узла поломки — сильнее всех). art/source/lib/brun.sh art/source/tripo/tool_shovel_wood_fix.py"""
import bpy, bmesh, sys, os, math
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from station_parts import flatten, islands, take, bisect, cap, add_object, origin, bbox

KEY, WIDTH, R, BUDGET = 'tool_shovel_wood', 0.22, 0.03, 3720
o = N.load(KEY)
ms = [ob for ob in o.values() if ob.type == 'MESH']
half = max(abs((ob.matrix_world @ v.co).x) for ob in ms for v in ob.data.vertices if (ob.matrix_world @ v.co).z < 0.06)
k = (WIDTH / 2 - R) / (half - R)


def narrow(p):
    if abs(p.x) > R:
        p.x = math.copysign(R + (abs(p.x) - R) * k, p.x)
    return p


for ob in o.values():
    N.deform(ob, narrow)

for ob in ms:
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bm.to_mesh(ob.data); bm.free()
print('SHOVEL k', round(k, 3), 'open before', {ob.name: N.welded_open(ob) for ob in ms})


def thin(ob, ratio):
    md = ob.modifiers.new('thin', 'DECIMATE'); md.ratio = ratio; md.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier='thin')


body = o['Body']
for ob in ms:
    if ob is not body:
        thin(ob, 0.25)
rest = sum(N.tris(ob) for ob in ms if ob is not body)
if N.tris(body) + rest > BUDGET:
    thin(body, (BUDGET - rest) / N.tris(body))

# узлы поломки (запись «moving», «Каталог» 1.6): head (head_a, head_b — доска вдоль), haft_a, haft_b — черенок пополам
ANY = (-1, 1, -1, 1, -1, 2)
objs = list(bpy.context.scene.objects)
root = body.parent
M = body.matrix_world.copy(); body.parent = None; body.matrix_world = M
flatten(body)


def pieces(test):
    """Связные куски Body, чей габарит проходит test(lo, hi)."""
    out = set()
    left = islands(body, ANY)
    bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bm.free()
    key = {v.index: tuple(round(c, 4) for c in v.co) for v in body.data.vertices}
    top = {}

    def find(a):
        while top.setdefault(a, a) != a:
            top[a] = top[top[a]]
            a = top[a]
        return a

    for p in body.data.polygons:
        first = find(key[p.vertices[0]])
        for i in p.vertices[1:]:
            top[find(key[i])] = first
    groups = {}
    for p in body.data.polygons:
        groups.setdefault(find(key[p.vertices[0]]), []).append(p)
    for g in groups.values():
        pts = [body.data.vertices[i].co for p in g for i in p.vertices]
        lo = [min(v[a] for v in pts) for a in range(3)]
        hi = [max(v[a] for v in pts) for a in range(3)]
        if test(lo, hi):
            out |= {p.index for p in g}
    return out


board = take(objs, body, 'head_a', pieces(lambda lo, hi: hi[2] > 1.0))
bisect(board, 0, 0.0, ANY)
right = take(objs, board, 'head_b', lambda f: f.calc_center_median().x > 0)
for half in (board, right):
    cap(half, 0, 0.0, ANY)
CUT = 0.40
haft = take(objs, body, 'haft_a', pieces(lambda lo, hi: hi[2] < 0.15 or (lo[2] < 0 and hi[2] > 0.8)
                                       or (lo[2] > 0.6 and hi[0] - lo[0] < 0.09)))
bisect(haft, 2, CUT, ANY)
upper = take(objs, haft, 'haft_b', lambda f: f.calc_center_median().z > CUT)
for half in (haft, upper):
    cap(half, 2, CUT, ANY)
bpy.context.view_layer.update()
lo, hi = bbox(board); lo2, hi2 = bbox(right)
head = add_object(objs, 'head')
head.matrix_world.translation = (0.0, (lo.y + hi.y) / 2, lo.z)
for part in (board, right, haft, upper):
    a, b = bbox(part)
    origin(part, ((a.x + b.x) / 2, (a.y + b.y) / 2, a.z))
bpy.context.view_layer.update()
for child, parent in ((head, root), (haft, root), (upper, root), (body, root), (board, head), (right, head)):
    bpy.context.view_layer.update()
    W = child.matrix_world.copy(); child.parent = parent; child.matrix_world = W
print('PARTS', {o.name: N.tris(o) for o in (body, board, right, haft, upper)})
N.save(KEY)

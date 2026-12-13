"""Сеть, тир 1: серая сплошная плёнка внизу внутри обруча (слита с нижней дугой) вырезана вместе с этим куском;
дуга обруча и две обвязки построены заново, на месте плёнки — ячейки сетки.
art/source/lib/brun.sh art/source/tripo/att_net_1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *
from mathutils.bvhtree import BVHTree
from fix_kit import tube
from mathutils.kdtree import KDTree

# обруч по замерам: окружность в плоскости XZ, труба радиусом 0,028 на глубине y = 0,012
CX, CZ, R, Y0, RT = -0.003, 0.818, 0.345, 0.012, 0.028
X, Z0, Z1, Y1 = 0.182, 0.447, 0.60, 0.17

root, body, bm, mat = start('att_net_1')
C = face_rgb(bm, mat)
lay = bm.loops.layers.uv.active


def face_uv(f):
    return sum((l[lay].uv for l in f.loops), Vector((0, 0))) / len(f.loops)


def median_uv(faces):
    med = np.median(np.array([C[f.index] for f in faces]), axis=0)
    return face_uv(min(faces, key=lambda f: float(((C[f.index] - med) ** 2).sum())))


uv_net = median_uv([f for f in bm.faces if C[f.index][0] - C[f.index][2] > 0.28 and f.calc_center_median().y > 0.06])
uv_hoop = median_uv([f for f in bm.faces if C[f.index][0] - C[f.index][2] < 0.2 and f.calc_center_median().z > 0.9
                     and abs(f.calc_center_median().y) < 0.05])


def cut_plane(co, no):
    near = [f for f in bm.faces if f.calc_center_median().z < 0.65 and f.calc_center_median().y < 0.22]
    geom = set(near) | {e for f in near for e in f.edges} | {v for f in near for v in f.verts}
    bmesh.ops.bisect_plane(bm, geom=list(geom), plane_co=co, plane_no=no)


for co, no in (((CX - X, 0, 0), (1, 0, 0)), ((CX + X, 0, 0), (1, 0, 0)), ((0, 0, Z0), (0, 0, 1))):
    cut_plane(co, no)
bm.normal_update()
gone = []
for f in bm.faces:
    c = f.calc_center_median()
    if abs(c.x - CX) < X and Z0 < c.z < Z1 and c.y < Y1:
        gone.append(f)
print('FILM faces', len(gone))
bmesh.ops.delete(bm, geom=gone, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
cap(bm, name='net')


def arc_z(x):
    return CZ - math.sqrt(R * R - (x - CX) ** 2)


# мелкие оторванные куски сетки после выреза
seen = set()
for f in list(bm.faces):
    if not f.is_valid or f in seen:
        continue
    comp, st = [], [f]
    seen.add(f)
    while st:
        g = st.pop()
        comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h not in seen:
                    seen.add(h)
                    st.append(h)
    if len(comp) < 60 and comp[0].calc_center_median().z < 0.75:
        bmesh.ops.delete(bm, geom=comp, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
KEPT = [v.co.copy() for v in bm.verts if 0.45 < v.co.z < 0.65 and v.co.y > 0.05 and abs(v.co.x - CX) < X + 0.05]
kd = KDTree(len(KEPT))
for i, p in enumerate(KEPT):
    kd.insert(p, i)
kd.balance()


def snap(x, y):
    """чаша сетки: от дуги обруча назад с подъёмом 4,5 см; у краёв конец ребра садится на оставшуюся сетку"""
    x = min(max(x, CX - X - 0.012), CX + X + 0.012)
    if y < Y0 + 0.012:
        return Vector((x, Y0, arc_z(x)))
    p = Vector((x, y, arc_z(x) + 0.045 * min(1.0, (y - Y0) / (Y1 - Y0))))
    if y > Y1 - 0.035 or abs(x - CX) > X - 0.03:
        q, _, d = kd.find(p)
        if q is not None and d < 0.04:
            return q.copy()
    return p


def add(part, uv):
    bmesh.ops.recalc_face_normals(part, faces=part.faces[:])
    l2 = part.loops.layers.uv.active
    for f in part.faces:
        f.smooth = True
        for l in f.loops:
            l[l2].uv = uv
    me = bpy.data.meshes.new('_t')
    part.to_mesh(me)
    part.free()
    bm.from_mesh(me)


def fresh():
    part = bmesh.new()
    part.loops.layers.uv.new(lay.name)
    return part


# соты на месте плёнки: рёбра шестиугольников в плане, концы прижаты к бывшей поверхности
A = 0.042
edges = set()
for i in range(-8, 9):
    for j in range(-3, 9):
        cx, cy = i * A * 1.5, j * A * math.sqrt(3) + (i % 2) * A * math.sqrt(3) / 2
        K = [(round(cx + A * math.cos(math.radians(60 * k)), 4), round(cy + A * math.sin(math.radians(60 * k)), 4)) for k in range(6)]
        for k in range(6):
            edges.add(tuple(sorted((K[k], K[(k + 1) % 6]))))
net, n = fresh(), 0
for p, q in sorted(edges):
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    if not (0.02 < m[1] < Y1 + 0.02 and abs(m[0] - CX) < X + 0.012):
        continue
    pts = [snap(*p), snap(*m), snap(*q)]
    if not 0.012 < (pts[0] - pts[2]).length < 0.13:
        continue
    tube(net, [pts[0], pts[2]], 0.0098, 4, True)
    n += 1
add(net, uv_net)
print('STRANDS', n)

span = math.asin((X + 0.022) / R)
arc = fresh()
tube(arc, [Vector((CX + R * math.sin(a), Y0, CZ - R * math.cos(a))) for a in np.linspace(-span, span, 13)], RT + 0.003, 8, True)
add(arc, uv_hoop)
for x in (CX - X - 0.008, -0.075, 0.07, CX + X + 0.008):   # обвязки сетки на обруче (крайние прикрывают стыки)
    a0 = math.asin((x - CX) / R)
    ring = fresh()
    tube(ring, [Vector((CX + R * math.sin(a), Y0, CZ - R * math.cos(a))) for a in (a0 - 0.035, a0 + 0.035)], RT + 0.011, 8, True)
    add(ring, uv_net)
sleeve = fresh()                                # муфта: стойка входит в обруч
tube(sleeve, [Vector((CX, 0.006, 0.385)), Vector((CX, 0.008, 0.462))], 0.05, 8, True)
add(sleeve, uv_hoop)
set_body(body, bm)
done('att_net_1')

"""worker_builder_2 — приёмка 2026-12-14: модель выровнена по низу гусениц (тангаж -8.5°, крен 5°), стрела опущена,
ковш лежит на земле, локоть ~1,3 м; гусеницы раздвинуты и шасси расширено (ширина 1,3, голова и ковш не тянутся);
боковые гнёзда заделаны, гнездо — по центру спины; цилиндров ровно три (пара у стрелы заменена одним по центру),
построены заново: гильза на своём звене, шток на следующем. Узлы Track_L/R (L = -X, как в проекте), Arm_1 > Arm_2 >
Bucket, HeadPivot; точки BatterySlot, BucketTip. Координаты — после выравнивания и сдвига к середине, перед = -Y.
art/source/lib/brun.sh art/source/tripo/worker_builder_2_fix.py"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_point_line
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import cook_kit as C
import nb_kit as N
from split_kit import cut, take, cap, node, empty, UVSource
from worker_kit import merge_into

KEY = 'worker_builder_2'
root, body = C.load(KEY)
mat = body.data.materials[0]

# ---------------------------------------------------------------- выравнивание по низу гусениц
V = np.array([v.co for v in body.data.vertices])
P = []
for sx in (-1, 1):
    S = V[(V[:, 0] * sx > 0.28) & (V[:, 2] < 0.45) & (V[:, 1] > -0.15)]
    ys = np.linspace(S[:, 1].min() + 0.12, S[:, 1].max() - 0.12, 14)
    for a, b in zip(ys[:-1], ys[1:]):
        B = S[(S[:, 1] >= a) & (S[:, 1] < b)]
        if len(B):
            P.append(B[B[:, 2].argmin()])
P = np.array(P)
A = np.c_[P[:, 0], P[:, 1], np.ones(len(P))]
w = np.ones(len(P))
for it in range(6):
    co = np.linalg.lstsq(A * w[:, None], P[:, 2] * w, rcond=None)[0]
    w = 1 / (1 + (np.maximum(P[:, 2] - A @ co, 0) / 0.012) ** 2)
q = Vector((-co[0], -co[1], 1)).normalized().rotation_difference(Vector((0, 0, 1)))
body.data.transform(q.to_matrix().to_4x4())
body.data.transform(Matrix.Translation((-0.028, 0, -min(v.co.z for v in body.data.vertices))))
a_ = body.data.attributes.get('custom_normal')
if a_:
    body.data.attributes.remove(a_)

bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
src = UVSource(bm)
ROD, TUBE, IRON = src.at((0.0, -0.62, 1.63)), src.at((0.0, -0.36, 1.54)), src.at((0.0, -0.45, 1.45))
BLUE, DARK = (0.315, 0.72, 1.22), (0.0, 0.3, 0.75)


def Y(y, z, x=0.0):
    return Vector((x, y, z))


def dseg(p, a, b):
    q_, t = intersect_point_line(p, a, b)
    return (p - (a if t < 0 else b if t > 1 else q_)).length, t


def drop(pred, uv, name, flat=None):
    d = take(bm, lambda c, f: pred(c)); print('DROP', name, len(d.faces)); d.free()
    if flat is not None:
        for v in {v for e in bm.edges if len(e.link_faces) == 1 for v in e.verts}:
            v.co.x = flat
    cap(bm, src, uv, name=name)


# ---------------------------------------------------------------- старые цилиндры
CYL = [(Y(0.03, 0.675, -0.128), Y(-0.13, 1.28, -0.128), 0.062, 0.04, 0.93), (Y(0.03, 0.675, 0.118), Y(-0.13, 1.28, 0.118), 0.062, 0.04, 0.93),
       (Y(-0.18, 1.46), Y(-0.76, 1.715), 0.058, 0.1, 0.9), (Y(-0.94, 1.51), Y(-1.075, 0.92), 0.064, 0.08, 0.91)]


def in_cyl(c):
    for a, b, r, t0, t1 in CYL:
        d, t = dseg(c, a, b)
        if d < r and t0 < t < t1:
            return True
    return False


drop(in_cyl, IRON, 'cylinders')
seen, junk = set(), []
for f0 in bm.faces:
    if f0 in seen:
        continue
    comp, st = [], [f0]; seen.add(f0)
    while st:
        f = st.pop(); comp.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g not in seen:
                    seen.add(g); st.append(g)
    mid = sum((f.calc_center_median() for f in comp), Vector()) / len(comp)
    if len(comp) < 60 and any(dseg(mid, a, b)[0] < 0.11 for a, b, *_ in CYL):
        junk += comp
print('JUNK', len(junk))
bmesh.ops.delete(bm, geom=junk, context='FACES')

# ---------------------------------------------------------------- боковые гнёзда ящика — заделать
for sx in (-1, 1):
    wall = 0.312 * sx
    near = lambda c: abs(c.x - wall) < 0.12 and 0.3 < c.y < 0.76 and 0.82 < c.z < 1.18
    for co_, no in (((0, 0.345, 0), (0, 1, 0)), ((0, 0.715, 0), (0, 1, 0)), ((0, 0, 0.868), (0, 0, 1)), ((0, 0, 1.133), (0, 0, 1))):
        cut(bm, co_, no, near)
    drop(lambda c: (c.x - wall) * sx > -0.11 and (c.x - wall) * sx < 0.06 and 0.345 < c.y < 0.715 and 0.868 < c.z < 1.133,
         (wall, 0.55, 1.22), 'side_slot', flat=wall)

# ---------------------------------------------------------------- гнездо — по центру спины
bm, mats, SLOT = C.slot(bm, mat, 0.0, 1.02, 0.21, 0.135)

# ---------------------------------------------------------------- голова
cut(bm, (0, 0, 1.355), (0, 0, 1), lambda c: c.y > 0.22 and 1.25 < c.z < 1.46)
head = take(bm, lambda c, f: c.y > 0.22 and c.z > 1.355)
print('PART head', len(head.faces))
cap(head, name='head')

# ---------------------------------------------------------------- рука
cut(bm, (0, 0, 0.775), (0, 0, 1), lambda c: c.y < 0.25 and 0.7 < c.z < 0.85 and abs(c.x) < 0.26)
cut(bm, (0, 0.202, 0), (0, 1, 0), lambda c: 0.14 < c.y < 0.27 and c.z > 0.77 and abs(c.x) < 0.26)
arm = take(bm, lambda c, f: c.y < -0.3 or (c.y < -0.1 and c.z > 0.43) or (c.y < 0.202 and c.z > 0.775 and abs(c.x) < 0.25))
print('PART arm', len(arm.faces))
cap(arm, name='arm')
P1, E, B = Y(0.16, 0.76), Y(-0.74, 1.45), Y(-0.96, 0.77)
d = (B - E).normalized()
n = Vector((0, 0.974, -0.226))
cut(arm, B - d * 0.04, d, lambda c: (c - B).length < 0.2)
bucket = take(arm, lambda c, f: (c - B).dot(d) > -0.04 and c.z < 0.95)
cut(arm, E + n * 0.085, n, lambda c: (c - E).length < 0.24)
stick = take(arm, lambda c, f: (c - E).dot(n) < 0.085)
boom = arm
print('PART boom', len(boom.faces), 'stick', len(stick.faces), 'bucket', len(bucket.faces))
for nm, b in (('boom', boom), ('stick', stick), ('bucket', bucket)):
    cap(b, name=nm)

# ---------------------------------------------------------------- ковш на землю
low = min(v.co.z for v in bucket.verts)


def rot(deg):
    return Matrix.Translation(P1) @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Matrix.Translation(-P1)


theta = min((k / 10 for k in range(20, 400)), key=lambda t: abs(low + (rot(t) @ B).z - B.z - 0.006))
R = rot(theta)
boom.transform(R); stick.transform(R)
bucket.transform(Matrix.Translation(R @ B - B))
E2, B2 = R @ E, R @ B
print('POSE boom', theta, 'elbow', [round(v, 3) for v in E2], 'pin', [round(v, 3) for v in B2])


# ---------------------------------------------------------------- три цилиндра заново
def rod_part(target, a, b, r, uv, segs=10):
    lay = target.loops.layers.uv.active
    dv = b - a
    M = Matrix.Translation((a + b) / 2) @ dv.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    g = bmesh.ops.create_cone(target, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=dv.length, matrix=M)
    for f in {f for v in g['verts'] for f in v.link_faces}:
        f.material_index = 0
        f.smooth = len(f.verts) == 4
        for lp in f.loops:
            lp[lay].uv = uv
    for f in {f for v in g['verts'] for f in v.link_faces}:
        for e in f.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.7:
                e.smooth = False


def eye(target, p, uv=IRON, w=0.09, r=0.036):
    rod_part(target, p - Vector((w / 2, 0, 0)), p + Vector((w / 2, 0, 0)), r, uv, 12)


def cylinder(a, b, low_b, high_b):
    """гильза от a (звено low_b), шток от b (звено high_b); проушины на обоих концах"""
    u = (b - a).normalized(); L = (b - a).length
    rod_part(low_b, a, a + u * L * 0.6, 0.033, TUBE)
    rod_part(low_b, a + u * L * 0.56, a + u * L * 0.62, 0.041, IRON)
    rod_part(high_b, a + u * L * 0.45, b, 0.019, ROD)
    eye(low_b, a); eye(high_b, b)


def bracket(target, p, to, w=0.07, t=0.05):
    """кронштейн: брусок от проушины p до поверхности to"""
    rod_part(target, p, to, t / 1.6, IRON, 6)


# стрела: снизу — кронштейн на передке шасси, сверху — на передней грани стрелы у колена
C0 = Y(-0.055, 0.665)
knee = R @ Y(-0.13, 1.27)
hit = BVHTree.FromBMesh(boom).ray_cast(Vector((0, -2.0, knee.z - 0.055)), Vector((0, 1, 0)))[0]
C1 = hit + Vector((0, -0.04, 0))
cylinder(C0, C1, bm, boom)
bracket(bm, C0 + Vector((0, 0, -0.005)), Y(0.11, 0.65), t=0.075); bracket(boom, C1, hit + Vector((0, 0.05, 0)))
# рукоять и ковш: проушины на прежних местах
cylinder(R @ Y(-0.18, 1.46), R @ Y(-0.765, 1.718), boom, stick)
cylinder(R @ Y(-0.94, 1.505), R @ Y(-1.072, 0.925), stick, bucket)


# ---------------------------------------------------------------- шире: гусеницы врозь, шасси и рама растянуты
def spread(b, pick, shift, a0, da):
    for v in b.verts:
        if pick(v.co):
            k = min(max((abs(v.co.x) - a0) / da, 0), 1)
            v.co.x += math.copysign(shift * k, v.co.x)


cut(bm, (0.229, 0, 0), (1, 0, 0), lambda c: c.z < 0.43 and 0.12 < c.x < 0.34)
cut(bm, (-0.229, 0, 0), (1, 0, 0), lambda c: c.z < 0.43 and -0.34 < c.x < -0.12)
tracks = {}
for nm, sx in (('Track_L', -1), ('Track_R', 1)):
    t = take(bm, lambda c, f: c.z < 0.43 and c.x * sx > 0.229)
    print('PART', nm, len(t.faces)); cap(t, name=nm)
    xs = [v.co.x for v in t.verts]; cx = (min(xs) + max(xs)) / 2
    for v in t.verts:
        v.co.x = cx + (v.co.x - cx) * 1.1 + 0.085 * sx
    tracks[nm] = t
cap(bm, src, DARK, name='frame')
cut(bm, (0, 0, 0.702), (0, 0, 1), lambda c: c.y > 0.18 and 0.62 < c.z < 0.8)     # ящик отдельно, чтобы не расползся
box_ = take(bm, lambda c, f: c.y > 0.18 and c.z > 0.702)
cap(bm, src, (0.36, 0.5, 0.66), name='chassis_top'); cap(box_, name='box_bottom')
spread(bm, lambda c: c.z < 0.45, 0.085, 0.08, 0.12)
spread(bm, lambda c: 0.45 <= c.z < 0.75 and c.y > -0.1, 0.1, 0.2, 0.1)
merge_into(bm, box_)

# ---------------------------------------------------------------- посадка, высота 2,0, узлы
parts = dict(body=bm, Arm_1=boom, Arm_2=stick, Bucket=bucket, HeadPivot=head, **tracks)
W = [v.co for b in parts.values() for v in b.verts]
lo = Vector([min(v[i] for v in W) for i in range(3)]); hi = Vector([max(v[i] for v in W) for i in range(3)])
k = 2.0 / (hi.z - lo.z)
T = Matrix.Scale(k, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
tip = min((v.co for v in bucket.verts), key=lambda c: c.z * 3 + c.y)
tip = Vector(((min(v.co.x for v in bucket.verts) + max(v.co.x for v in bucket.verts)) / 2, min(v.co.y for v in bucket.verts), tip.z))
for b in parts.values():
    b.transform(T)
print('SCALE', round(k, 3), 'size', [round((hi - lo)[i] * k, 3) for i in range(3)], 'elbow_z', round((T @ E2).z, 3), 'bucket_low', round((low + (B2 - B).z) * k, 3))
root.name = KEY
body = bpy.data.objects['Body']
body.data.materials.clear()
for m in mats:
    body.data.materials.append(m)
bm.to_mesh(body.data); bm.free()
piv = dict(Arm_1=P1, Arm_2=E2, Bucket=B2, HeadPivot=Vector((0, 0.52, 1.355)),
           **{nm: Vector((sum(v.co.x for v in b.verts) / len(b.verts), sum(v.co.y for v in b.verts) / len(b.verts), 0)) / k for nm, b in tracks.items()})
objs = {}
for nm, parent in (('Track_L', None), ('Track_R', None), ('Arm_1', None), ('Arm_2', 'Arm_1'), ('Bucket', 'Arm_2'), ('HeadPivot', None)):
    p = piv[nm]
    if nm.startswith('Track'):
        V_ = [v.co for v in parts[nm].verts]
        p = Vector([(min(v[i] for v in V_) + max(v[i] for v in V_)) / 2 for i in range(3)])
    else:
        p = T @ p
    objs[nm] = node(parts[nm], nm, mats, objs[parent] if parent else root, p)
bpy.context.view_layer.update()
empty('BatterySlot', root, T @ SLOT)
empty('BucketTip', objs['Bucket'], T @ tip)
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    used = sorted({p.material_index for p in o.data.polygons})
    keep = [o.data.materials[i] for i in used]
    idx = [used.index(p.material_index) for p in o.data.polygons]
    o.data.materials.clear()
    for m in keep:
        o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index', idx)
    b = bmesh.new(); b.from_mesh(o.data)
    for f in b.faces:
        f.smooth = True
    for e in b.edges:
        e.smooth = len(e.link_faces) != 2 or e.calc_face_angle(0) < math.radians(38)
    b.to_mesh(o.data); b.free()
for v in objs['Arm_1'].data.vertices:     # язычок от старой гильзы — прижать к стреле
    c = objs['Arm_1'].matrix_world @ v.co
    if -0.75 < c.y < -0.62 and 1.50 < c.z < 1.62 and c.x < -0.04:
        v.co.x += -0.03 - c.x
total = sum(N.tris(o) for o in bpy.context.scene.objects if o.type == 'MESH')
if total > 9990:
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    ratio = 9990 / total
    for o in obs:
        o.data = o.data.copy()
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=m.name)
    print('DECIMATE', total, round(ratio, 3))
N.save(KEY)

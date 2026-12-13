"""worker_pitman_2: гнездо батареи стояло на правом боку баллона — срезано вместе с кабелем, бок баллона закрыт
заново (краска с чистой левой стороны), гнездо построено в середине спины, от него кабель в двух скобах вверх в
плечевую раму. Рука Arm_1 → Arm_2 → Coupling (прямые участки укорочены), голова HeadPivot; BatterySlot, ToolMount;
габарит 0,7 × 1,2 × 1,5.
art/source/lib/brun.sh art/source/tripo/worker_pitman_2_fix.py"""
import os, sys, math
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import barycentric_transform
from mathutils.geometry import delaunay_2d_cdt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *
from split_kit import cap, open_loops
from worker_kit import strays, slot_box
from fix_kit import tube, cbox
from batch3_kit import Src, atlas_mat
from b6_kit import Atlas

ID = 'worker_pitman_2'
CX, CY, R = -0.03, 0.372, 0.29                              # ось и радиус баллона
T0, T1, Z0, Z1 = -40.0, 45.0, 0.38, 0.885                   # вырезаемый сектор правого бока
Y0, Y1 = CY + R * math.sin(math.radians(T0 - 3)), CY + R * math.sin(math.radians(T1 + 3))

S = Src(ID)
tile = S.bake((-1, Y0, Z1), (-1, Y1, Z1), (-1, Y1, Z0), (-1, Y0, Z0), (1, 0, 0), 256, 320)


def radial(t, z):
    """цвет поверхности баллона под углом t (градусы) на высоте z — луч снаружи к оси"""
    d = Vector((math.cos(math.radians(t)), math.sin(math.radians(t)), 0))
    hit, _, i, _ = S.bvh.ray_cast(Vector((CX, CY, z)) + d * (R + 0.012), -d)
    L = S.bm.faces[i].loops
    q = barycentric_transform(hit, L[0].vert.co, L[1].vert.co, L[2].vert.co,
                              *(l[S.uvl].uv.to_3d() for l in L))
    ph, pw = S.px.shape[:2]
    return S.px[int(q.y * ph) % ph, int(q.x * pw) % pw]


def smooth(a, k=15):
    b = np.stack([np.median(a[max(0, i - k):i + k + 1], axis=0) for i in range(len(a))])
    return np.stack([b[max(0, i - k):i + k + 1].mean(axis=0) for i in range(len(b))])


# бок закрывается краской левой стороны; по краям сектора цвет подтягивается к тому, что вокруг
H_, W_ = tile.shape[:2]
ys = Y0 + (np.arange(W_) + 0.5) / W_ * (Y1 - Y0)
ts = np.degrees(np.arcsin(np.clip((ys - CY) / R, -1, 1)))
zs = Z1 - (np.arange(H_) + 0.5) / H_ * (Z1 - Z0)
col = lambda t: min(W_ - 1, max(0, int((CY + R * math.sin(math.radians(t)) - Y0) / (Y1 - Y0) * W_)))
top = smooth(np.stack([radial(t, Z1 + 0.008) - tile[0, i] for i, t in enumerate(ts)]))
bot = smooth(np.stack([radial(t, Z0 - 0.012) - tile[-1, i] for i, t in enumerate(ts)]))
lef = smooth(np.stack([radial(T0 - 2, z) - tile[j, col(T0)] for j, z in enumerate(zs)]))
rig = smooth(np.stack([radial(T1 + 2, z) - tile[j, col(T1)] for j, z in enumerate(zs)]))
u = np.clip((ts - T0) / (T1 - T0), 0, 1)[None, :, None]
v = ((np.arange(H_) + 0.5) / H_)[:, None, None]
i0, i1 = col(T0), col(T1)
corner = ((1 - u) * (1 - v) * top[i0] + u * (1 - v) * top[i1] + (1 - u) * v * bot[i0] + u * v * bot[i1])
fix = (1 - v) * top[None] + v * bot[None] + (1 - u) * lef[:, None] + u * rig[:, None] - corner
tile = np.clip(tile + fix, 0, 1)
S.clear()
A = Atlas(512)
A.put('tile', (0, 0, 256, 320), tile)

root, body, bm, mat = start(ID)
uvl = bm.loops.layers.uv.active


def uvat(p):
    return min((l for f in bm.faces for l in f.loops), key=lambda l: (l.vert.co - Vector(p)).length)[uvl].uv.copy()


STEEL, DARK = uvat((0.366, 0.36, 0.55)), uvat((0.276, 0.52, 0.8))
ang = lambda c: math.degrees(math.atan2(c.y - CY, c.x - CX))

for z in (Z0, Z1):
    cut(bm, (0, 0, z), (0, 0, 1), lambda c, z=z: c.x > 0.07 and abs(c.z - z) < 0.09)
for t in (T0, T1):
    n = (-math.sin(math.radians(t)), math.cos(math.radians(t)), 0)
    cut(bm, (CX, CY, 0), n, lambda c, t=t: c.x > 0.07 and 0.3 < c.z < 0.96 and abs(ang(c) - t) < 18)
gone = [f for f in bm.faces if (lambda c: c.x > 0.07 and Z0 < c.z < Z1 and T0 < ang(c) < T1)(f.calc_center_median())]
bmesh.ops.delete(bm, geom=gone, context='FACES')
print('SECTOR faces removed', len(gone))


def in_sector(v):
    return T0 - 2 < ang(v.co) < T1 + 2 and Z0 - 0.01 < v.co.z < Z1 + 0.01 and math.hypot(v.co.x - CX, v.co.y - CY) < 0.31


rings = [r for r, ok in open_loops(bm) if ok and all(in_sector(v) for v in r)]
ring = max(rings, key=len)
print('SECTOR loops', [len(r) for r in rings])
P2 = [Vector((math.radians(ang(v.co)) * R, v.co.z)) for v in ring]
area = sum(P2[i - 1].x * P2[i].y - P2[i].x * P2[i - 1].y for i in range(len(P2)))
order = list(range(len(P2))) if area > 0 else list(range(len(P2)))[::-1]
step = 0.055
u = math.radians(T0) * R + step * 0.7
while u < math.radians(T1) * R - step * 0.5:
    z = Z0 + step * 0.7
    while z < Z1 - step * 0.5:
        P2.append(Vector((u, z)))
        z += step
    u += step
out_v, _, out_f, orig, _, _ = delaunay_2d_cdt(P2, [], [order], 1, 1e-6)
vmap = []
for i, p in enumerate(out_v):
    k = next((j for j in orig[i] if j < len(ring)), None)
    if k is not None:
        vmap.append(ring[k])
    else:
        t = p.x / R
        vmap.append(bm.verts.new((CX + R * math.cos(t), CY + R * math.sin(t), p.y)))
body.data.materials.append(atlas_mat(ID, A, 0.7))
made = 0
for f in out_f:
    V3 = [vmap[i] for i in f]
    if len(set(V3)) < 3 or bm.faces.get(V3):
        continue
    nf = bm.faces.new(V3)
    nf.normal_update()
    c = nf.calc_center_median()
    if nf.normal.dot(Vector((c.x - CX, c.y - CY, 0))) < 0:
        nf.normal_flip()
    nf.material_index = 1
    nf.smooth = True
    for l in nf.loops:
        l[uvl].uv = A.uv('tile', (l.vert.co.y - Y0) / (Y1 - Y0), (Z1 - l.vert.co.z) / (Z1 - Z0))
    made += 1
print('PATCH faces', made)

# --- рука ----------------------------------------------------------------------------------------------------------
cut(bm, (0, 0.04, 0), (0, 1, 0), lambda c: -0.19 < c.x < 0.15 and 0.4 < c.z < 1.12 and abs(c.y - 0.04) < 0.07)
for x in (-0.175, 0.135):
    cut(bm, (x, 0, 0), (1, 0, 0), lambda c, x=x: c.y < 0.06 and 0.45 < c.z < 1.12 and abs(c.x - x) < 0.07)
arm = take(bm, lambda c, f: c.y < 0.04 and -0.175 < c.x < 0.135 and 0.4 < c.z < 1.12)
SH, E = Vector((-0.04, 0.0, 0.99)), Vector((-0.04, -0.275, 0.79))
NE = Vector((0, -0.91, -0.38)).normalized()
cut(arm, (0, -0.655, 0), (0, 1, 0), lambda c: abs(c.y + 0.655) < 0.05)
coup = take(arm, lambda c, f: c.y < -0.655)
cut(arm, E, NE, lambda c: (c - E).length < 0.12)
cut(arm, (0, -0.02, 0), (0, 1, 0), lambda c: c.z < 0.64 and abs(c.y + 0.02) < 0.04)
cut(arm, (0, 0.03, 0.565), (0, 0.315, 1), lambda c: -0.45 < c.y < 0.03 and abs(c.z - 0.565 - (0.03 - c.y) * 0.315) < 0.035)
fore = take(arm, lambda c, f: (c - E).dot(NE) > 0 or (c.y < -0.02 and c.z < 0.565 + (0.03 - c.y) * 0.315))
l, h = bounds(coup)
TM = Vector(((l.x + h.x) / 2, l.y, (l.z + h.z) / 2))
CP = Vector((TM.x, -0.655, TM.z))
head = bsplit(bm, (-0.22, 0.1, 1.235), (0.2, 0.66, 1.62), 'z', 'HeadPivot')
parts = {'body': bm, 'Arm_1': arm, 'Arm_2': fore, 'Coupling': coup, 'HeadPivot': head}
strays(parts)
for n, b in parts.items():
    print('PART', n, len(b.faces))
    cap(b, name=n)

# --- гнездо на спине, кабель, скобы ---------------------------------------------------------------------------------
D = slot_box(bm, (CX - 0.12, 0.62, 0.44), (CX + 0.12, 0.73, 0.655), 0.028, '+y', STEEL, DARK)
duv = D.loops.layers.uv.active
path = [(CX, 0.695, 0.645), (CX, 0.684, 0.72), (CX, 0.678, 0.85), (CX, 0.678, 1.0), (CX, 0.652, 1.12), (CX, 0.6, 1.175)]
side, caps = tube(D, path, 0.017, 8)[:2]
for f in side + caps:
    for lp in f.loops:
        lp[duv].uv = DARK
for z in (0.79, 0.97):
    before = set(D.faces)
    cbox(D, (CX - 0.042, 0.645, z - 0.018), (CX + 0.042, 0.703, z + 0.018), 0.006)
    for f in set(D.faces) - before:
        for lp in f.loops:
            lp[duv].uv = STEEL
bmesh.ops.triangulate(D, faces=D.faces[:])

set_body(body, bm)
l, h = bounds(head)
node(D, 'Details', [mat], root, Vector((CX, 0.66, 0.55)))
o1 = node(arm, 'Arm_1', [mat], root, SH)
o2 = node(fore, 'Arm_2', [mat], o1, E)
oc = node(coup, 'Coupling', [mat], o2, CP)
empty('ToolMount', oc, TM)
node(head, 'HeadPivot', [mat], root, Vector(((l.x + h.x) / 2, (l.y + h.y) / 2, 1.235)))
empty('BatterySlot', root, Vector((CX, 0.7, 0.55)))
restore_normals()


def fy(y, k=0.4):
    """прямые участки плеча и предплечья сжаты, суставы и гидроцилиндры у крепления не трогаются"""
    return y + sum(max(0.0, min(b - a, b - y)) * (1 - k) for a, b in ((-0.23, -0.04), (-0.44, -0.31)))


bpy.context.view_layer.update()
chain = [bpy.data.objects[n] for n in ('Arm_1', 'Arm_2', 'Coupling', 'ToolMount')]
W = {o.name: o.matrix_world.translation.copy() for o in chain}
co = {o.name: [o.matrix_world @ v.co for v in o.data.vertices] for o in chain if o.type == 'MESH'}
for o in chain:
    p = W[o.name]
    np_ = Vector((p.x, fy(p.y), p.z))
    pp = Vector((0, 0, 0)) if o.parent is root else Vector((W[o.parent.name].x, fy(W[o.parent.name].y), W[o.parent.name].z))
    o.location = np_ - pp
    if o.type == 'MESH':
        for v, w in zip(o.data.vertices, co[o.name]):
            v.co = Vector((w.x, fy(w.y), w.z)) - np_
bpy.context.view_layer.update()
Q = [o.matrix_world @ v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
size = [max(p[i] for p in Q) - min(p[i] for p in Q) for i in range(3)]
print('SIZE before', [round(s, 3) for s in size])
scale_all(sx=0.7 / size[0], sy=1.2 / size[1], sz=1.5 / size[2])
for o in bpy.data.objects:
    if o.type == 'MESH':
        m = bmesh.new()
        m.from_mesh(o.data)
        P = [o.matrix_world @ v.co for e in m.edges if e.is_boundary for v in e.verts]
        if P:
            print('OPEN', o.name, len(P) // 2, [round(min(p[i] for p in P), 3) for i in range(3)],
                  [round(max(p[i] for p in P), 3) for i in range(3)])
        m.free()
done(ID)

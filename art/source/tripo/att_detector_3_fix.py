"""att_detector_3 (приёмка 13): три висевших куска собраны — плата поставлена вертикально (Ø0,6, верхние 2/3),
стержень доведён до нижней кромки платы, вместо самодельной батареи каноничная bat_lithium прижата к спине,
кабель из её графитовой базы в тыл платы под катушкой. Окна — как на принятой картинке (3 овальных и центр).
art/source/lib/brun.sh art/source/tripo/att_detector_3_fix.py"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import *

ID = 'att_detector_3'
root, bm, mat, pts = start(ID)
lay = bm.loops.layers.uv.active
bm.faces.ensure_lookup_table()
seen, isl = set(), []
for f in bm.faces:
    if f in seen:
        continue
    st, part = [f], []
    seen.add(f)
    while st:
        g = st.pop()
        part.append(g)
        for v in g.verts:
            for h in v.link_faces:
                if h not in seen:
                    seen.add(h)
                    st.append(h)
    isl.append(part)
isl.sort(key=len, reverse=True)
print('INFO islands', [len(p) for p in isl[:6]])


def zmin(p):
    return min(v.co.z for f in p for v in f.verts)


def ymax(p):
    return max(v.co.y for f in p for v in f.verts)


big = isl[:3]
rod_i = min(big, key=zmin)
bat_i = max((p for p in big if p is not rod_i), key=ymax)
plate_i = next(p for p in big if p is not rod_i and p is not bat_i)
img = next(n.image for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage')
W, Hh = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(Hh, W, 4)
C = []                                               # цвет кабеля — с петли самодельной батареи, из тёмных
for f in bat_i:
    if f.calc_center_median().x < -0.04:
        uv = sum((l[lay].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
        C.append((float(px[int(uv.y % 1 * (Hh - 1)), int(uv.x % 1 * (W - 1)), :3].mean()), uv.x, uv.y))
C.sort()
cab_uv = Vector(C[int(len(C) * 0.2)][1:])


def extract(faces):
    fs = set(faces)
    out = bm.copy()
    out.faces.ensure_lookup_table()
    bm.faces.index_update()
    keep = {f.index for f in fs}
    bmesh.ops.delete(out, geom=[f for f in out.faces if f.index not in keep], context='FACES')
    bmesh.ops.delete(out, geom=[v for v in out.verts if not v.link_faces], context='VERTS')
    return out


bm.faces.index_update()
plate = extract(plate_i)
rodm = extract(rod_i)

# плата: ось диска (меньшая главная ось) → вдоль Y
P = np.array([v.co for v in plate.verts])
c = P.mean(axis=0)
w, V = np.linalg.eigh(np.cov((P - c).T))
n = Vector(V[:, 0])
if n.y > 0:
    n = -n
q = n.rotation_difference(Vector((0, -1, 0)))
C = Vector(c)
warp(plate, lambda co: q @ (co - C) + C)
lo, hi = bounds(plate)
C = (lo + hi) / 2
sx, sz = 0.6 / (hi.x - lo.x), 0.6 / (hi.z - lo.z)
sy = 0.055 / (hi.y - lo.y)
print('INFO plate', [round(v, 3) for v in hi - lo], 'normal', [round(v, 3) for v in n])
warp(plate, lambda co: ((co.x - C.x) * sx, (co.y - C.y) * sy, (co.z - C.z) * sz + 0.6))

# стержень: огрызок на месте, штанга до нижней кромки платы
lo, hi = bounds(rodm)
S = [v.co for v in rodm.verts if v.co.z < 0.04]
ax = (min(p.x for p in S) + max(p.x for p in S)) / 2
ay = (min(p.y for p in S) + max(p.y for p in S)) / 2
M = [v.co for v in rodm.verts if 0.45 < v.co.z]
tx = sum(p.x for p in M) / len(M)
ty = sum(p.y for p in M) / len(M)


def rfn(co):
    t = max(co.z, 0) / hi.z
    cx, cy = ax + (tx - ax) * t, ay + (ty - ay) * t
    return ((co.x - cx) * 1.2, (co.y - cy) * 1.2, pw(co.z, [(lo.z, 0.0), (0.06, 0.066), (hi.z, 0.312)]))


warp(rodm, rfn)
# рёбра штанги рублены только по торцам — для вида достаточно
body = join(plate, rodm)

K = 0.8
zb = 0.6 - 0.066
YB = max((ray(body, (x, 1, z), (0, -1, 0)) or Vector((0, -1, 0))).y
         for x in (-0.07, -0.035, 0.0, 0.035, 0.07) for z in (zb + 0.005, zb + 0.04, zb + 0.08, zb + 0.125))
print('INFO back', round(YB, 4))
yc = ray(body, (0, 1, 0.405), (0, -1, 0))
yc = yc.y if yc else 0.02


def plain(p, uv):
    pl = p.loops.layers.uv.active
    for f in p.faces:
        for l in f.loops:
            l[pl].uv = uv
    return p


tb = new_bm()
tube(tb, [Vector(p) for p in [(0, YB + 0.04, zb + 0.004), (0, YB + 0.04, zb - 0.045), (0, YB + 0.03, zb - 0.085),
                              (0, yc + 0.012, 0.415), (0, yc - 0.008, 0.405)]], 0.015, 10, True)
bmesh.ops.recalc_face_normals(tb, faces=tb.faces[:])
plain(tb, cab_uv)
slim(node(body, 'Body', [mat], root, (0, 0, 0)), 2250)     # вместе с кабелем и батареей — в бюджете tool 4000
node(tb, 'cable', [mat], root, (0, 0, 0))
canon_battery(root, Matrix.Translation((0, YB + 0.048 * K - 0.001, zb)) @ Matrix.Rotation(math.pi, 4, 'Z')
              @ Matrix.Scale(K, 4), size=512)
bm.free()
empty('Stub', root, (0, 0, 0))
finish13(ID, root)

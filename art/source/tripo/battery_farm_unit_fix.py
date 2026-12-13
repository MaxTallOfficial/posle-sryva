"""battery_farm_unit — блок батарейной фермы 4,5 × 1,8 × 2,7 м. Tripo дал скошенную в плане и по крыше коробку и
выдумал двери с решётками сзади. Стороны выровнены, зад срезан на 0,13 м и закрыт ровной белой панелью того же
контура (фактура — белый бок с картинки)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *
from split_kit import open_loops

root, bm, mat, pts = start('battery_farm_unit')
body = lambda c: c.x < 1.55 and c.z > 0.25
rectify(bm, axes=(0, 1, 2), pick=body)
fit_size(bm, (4.5, 1.8, 2.7))

T = Tex('battery_farm_unit')
T.img('white', 1024, 640, [(985, 545), (1108, 478), (1108, 690), (985, 758)], nx=3)
new, R = T.build(0.7)

lo, hi = bounds(bm)
yb = max(v.co.y for v in bm.verts if body(v.co) and v.co.z > 0.5)
yc = yb - 0.13
cut(bm, (0, yc, 0), (0, 1, 0))
take(bm, lambda c, f: c.y > yc)
loops = [r for r, ok in open_loops(bm) if ok and len(r) > 3]
ring = max(loops, key=lambda r: (max(v.co.x for v in r) - min(v.co.x for v in r)) * (max(v.co.z for v in r) - min(v.co.z for v in r)))
P = [v.co.copy() for v in ring]
cx = sum(p.x for p in P) / len(P)
cz = sum(p.z for p in P) / len(P)
x0, x1 = min(p.x for p in P), max(p.x for p in P)
z0, z1 = min(p.z for p in P), max(p.z for p in P)
lay = bm.loops.layers.uv.active


def inset(p, d):
    return Vector((cx + (p.x - cx) * (1 - 2 * d / (x1 - x0)), p.y, cz + (p.z - cz) * (1 - 2 * d / (z1 - z0))))


r1 = [bm.verts.new((p.x, yb - 0.025, p.z)) for p in P]
r2 = [bm.verts.new((inset(p, 0.025).x, yb, inset(p, 0.025).z)) for p in P]
faces = []
n = len(ring)
r3 = [bm.verts.new((inset(p, 0.14).x, yb, inset(p, 0.14).z)) for p in P]   # плоское кольцо: ровные нормали крышки
for a, b in ((ring, r1), (r1, r2), (r2, r3)):
    for i in range(n):
        faces.append(bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])))
faces.append(bm.faces.new(r3))
bmesh.ops.recalc_face_normals(bm, faces=faces)
if faces[-1].normal.y < 0:
    for f in faces:
        f.normal_flip()
for f in faces:
    f.material_index = 1
    for l in f.loops:
        l[lay].uv = uvr(R, 'white', (x1 - l.vert.co.x) / (x1 - x0), (z1 - l.vert.co.z) / (z1 - z0))
bm.normal_update()
tripo_export('battery_farm_unit', root, {'Body': (bm, (0, 0, 0))}, [mat, new], pts, angle=38)

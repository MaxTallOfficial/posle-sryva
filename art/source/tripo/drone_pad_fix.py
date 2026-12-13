"""drone_pad: на настиле бирюзовые отметки почти стёрты, круг размыт. Настил в текстуре перерисован проекцией
с concept.png (круг и четыре отметки под куполами-фонарями); геометрия не менялась.
art/source/lib/brun.sh art/source/tripo/drone_pad_fix.py"""
import os, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *
from b6_kit import concept

ID = 'drone_pad'
root, body, bm, mat = start(ID)
C = concept(ID)                                      # строка 0 — верх, 2048 px
RR, R_IN, ZTOP = 0.73, 1.16, 0.228                   # радиус круга отметок, край настила, выше — бортик

# гомография «плоскость настила (x, y) → пиксель картинки» по четырём отметкам (на картинке они по диагоналям,
# в модели — по осям, под куполами)
world = [(0, RR), (RR, 0), (0, -RR), (-RR, 0)]
pix = [(695, 781), (1354, 781), (1354, 1158), (695, 1158)]
A, b = [], []
for (x, y), (u, v) in zip(world, pix):
    A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    b += [u, v]
h = np.linalg.solve(np.array(A, float), np.array(b, float))
H3 = np.array([[h[0], h[1], h[2]], [h[3], h[4], h[5]], [h[6], h[7], 1.0]])

bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
node = bsdf.inputs['Base Color'].links[0].from_node
im = node.image
W, Hh = im.size
px = np.array(im.pixels[:], np.float32).reshape(Hh, W, 4)
uvl = bm.loops.layers.uv.active
bm.faces.ensure_lookup_table()
tris = bm.calc_loop_triangles()
done_n = 0
for t in tris:
    P = np.array([l.vert.co[:] for l in t])
    f = t[0].face
    if f.normal.z < 0.25 or P[:, 2].min() < 0.15 or np.hypot(P[:, 0], P[:, 1]).min() > R_IN:
        continue
    U = np.array([l[uvl].uv[:] for l in t]) * [W, Hh]
    lo = np.floor(U.min(0) - 2).astype(int)
    hi = np.ceil(U.max(0) + 2).astype(int)
    xs, ys = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5)
    d = (U[1, 1] - U[2, 1]) * (U[0, 0] - U[2, 0]) + (U[2, 0] - U[1, 0]) * (U[0, 1] - U[2, 1])
    if abs(d) < 1e-6:
        continue
    l0 = ((U[1, 1] - U[2, 1]) * (xs - U[2, 0]) + (U[2, 0] - U[1, 0]) * (ys - U[2, 1])) / d
    l1 = ((U[2, 1] - U[0, 1]) * (xs - U[2, 0]) + (U[0, 0] - U[2, 0]) * (ys - U[2, 1])) / d
    l2 = 1 - l0 - l1
    edge = 2.0 / np.sqrt(abs(d))                     # запас в пару пикселей под швы
    inside = (l0 > -edge) & (l1 > -edge) & (l2 > -edge)
    w = l0[..., None] * P[0] + l1[..., None] * P[1] + l2[..., None] * P[2]
    r = np.hypot(w[..., 0], w[..., 1])
    k = np.clip((R_IN - r) / 0.05, 0, 1) * ((w[..., 2] < ZTOP) & inside)
    if not (k > 0).any():
        continue
    q = np.stack([w[..., 0], w[..., 1], np.ones_like(r)], -1) @ H3.T
    cu = np.clip(q[..., 0] / q[..., 2], 0, C.shape[1] - 1).astype(int)
    cv = np.clip(q[..., 1] / q[..., 2], 0, C.shape[0] - 1).astype(int)
    col = C[cv, cu]
    yi, xi = (ys.astype(int)) % Hh, (xs.astype(int)) % W
    m = k > 0
    old = px[yi[m], xi[m], :3]
    px[yi[m], xi[m], :3] = old * (1 - k[m][:, None]) + col[m] * k[m][:, None]
    done_n += 1
print('PAINT tris', done_n)
ni = bpy.data.images.new(f'{ID}_deck', W, Hh)
ni.pixels.foreach_set(px.ravel())
path = os.path.join(tempfile.mkdtemp(), f'{ID}_deck.jpg')
ni.filepath_raw = path
ni.file_format = 'JPEG'
ni.save()
bpy.data.images.remove(ni)
node.image = bpy.data.images.load(path)
bm.free()
done(ID)

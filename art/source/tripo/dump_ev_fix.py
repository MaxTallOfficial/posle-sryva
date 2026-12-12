"""Остов электромобиля (dump_ev): растянут до 4 × 1,8 × 1,5 м (Tripo дал 4 × 1,95 × 1,74; арки и при 1,5 не
сплющены); два задних боковых окна (сквозные) закрыты: снаружи крышка вровень с кузовом и рамка окна перекрашены
в цвет соседней панели, изнутри — тёмная крышка.
brun.sh dump_ev_fix.py IN.glb OUT.glb"""
import os, sys, math, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dump_kit import *

o, im, px, out = load(); scale_to(o, 1.8, 1.5); T = bvh(o)
ids, pos = raster(o, im.size); covered = ids >= 0; H, W = ids.shape

# окно: заливка по клеткам 1 см, где луч сбоку проходит насквозь
step = 0.01
thru = lambda x, z: T.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0)))[0] is None
xs, zs = np.arange(-1.7, -0.3, step), np.arange(0.7, 1.45, step)
G = np.array([[thru(x, z) for x in xs] for z in zs]); seen = np.zeros_like(G); comps = []
for j, i in zip(*np.nonzero(G)):
    if seen[j, i]: continue
    st, c = [(j, i)], []; seen[j, i] = True
    while st:
        a, b = st.pop(); c.append((a, b))
        for u, v in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
            if 0 <= u < G.shape[0] and 0 <= v < G.shape[1] and G[u, v] and not seen[u, v]: seen[u, v] = True; st.append((u, v))
    comps.append(c)
cells = max((c for c in comps if all(0 < a < G.shape[0] - 1 and 0 < b < G.shape[1] - 1 for a, b in c)), key=len)   # без фона за кузовом
cx = float(np.mean([xs[i] for j, i in cells])); cz = float(np.mean([zs[j] for j, i in cells]))
print('WINDOW центр', round(cx, 3), round(cz, 3), 'размер', round(float(np.ptp([xs[i] for j, i in cells])), 2), round(float(np.ptp([zs[j] for j, i in cells])), 2))

N = 40; ang = [2 * math.pi * k / N for k in range(N)]; rad = []
for a in ang:
    r = 0.0
    while thru(cx + r * math.cos(a), cz + r * math.sin(a)) and r < 0.8: r += 0.004
    rad.append(r)
PT = lambda k, d: (cx + (rad[k] + d) * math.cos(ang[k]), cz + (rad[k] + d) * math.sin(ang[k]))
FRAME = 0.065                                                   # ширина тёмной рамки окна вокруг проёма

# свободный квадрат карты под два образца цвета
def free():
    for y in range(0, H - 40, 8):
        for x in range(0, W - 40, 8):
            if not covered[y:y + 40, x:x + 40].any(): return x, y
    raise SystemExit('нет свободного места в атласе')
poly = np.array([PT(k, FRAME) for k in range(N)])
def in_poly(X, Z, P):
    r = np.zeros(X.shape, bool)
    for (x1, z1), (x2, z2) in zip(P, np.roll(P, -1, 0)):
        r ^= ((z1 > Z) != (z2 > Z)) & (X < (x2 - x1) * (Z - z1) / (z2 - z1 + 1e-12) + x1)
    return r
sx, sy = free(); covered[sy:sy + 40, sx:sx + 40] = True
x0, y0 = free()
new = {}
for side in (-1, 1):
    hit = [T.ray_cast(Vector((PT(k, FRAME + 0.02)[0], side * 5, PT(k, FRAME + 0.02)[1])), Vector((0, -side, 0)))[0] for k in range(N)]
    A = np.array([[1, h.x, h.z] for h in hit]); coef = np.linalg.lstsq(A, np.array([h.y for h in hit]), rcond=None)[0]
    plane = lambda x, z, c=coef: float(c @ (1, x, z))
    # поверхность кузова этой стороны в районе окна: перекрасить рамку в цвет панели
    near = covered & (ids >= 0) & (side * pos[..., 1] > 0.3) & (np.abs(pos[..., 1] - (coef[0] + coef[1] * pos[..., 0] + coef[2] * pos[..., 2])) < 0.14)
    frame = near & in_poly(pos[..., 0], pos[..., 2], poly)
    ring = near & ~frame & in_poly(pos[..., 0], pos[..., 2], np.array([PT(k, FRAME + 0.05) for k in range(N)])) & (px[..., :3].mean(2) > 0.55)
    col = np.median(px[ring][:, :3], 0); new[side] = (hit, plane, col)
    px[bleed(frame, ids >= 0), :3] = col
    print('SIDE', side, 'цвет', [int(v * 255) for v in col], 'пикселей', int(frame.sum()))
col = (new[-1][2] + new[1][2]) / 2
dark = np.array([0x3C, 0x32, 0x2D]) / 255
px[sy:sy + 40, sx:sx + 40, :3] = col; px[y0:y0 + 40, x0:x0 + 40, :3] = dark
uvc = lambda x, y: ((x + 20) / W, (y + 20) / H)

bm = bmesh.new(); bm.from_mesh(o.data); uvl = bm.loops.layers.uv.active
for side in (-1, 1):
    hit, plane, _ = new[side]
    for inner, uv in ((False, uvc(sx, sy)), (True, uvc(x0, y0))):
        rings = []
        for t in (1.0, 0.55):
            vs = []
            for k in range(N):
                x, z = PT(k, 0.02); x, z = cx + (x - cx) * t, cz + (z - cz) * t
                vs.append(bm.verts.new((x, plane(x, z) - side * (0.045 if inner else 0.004), z)))
            rings.append(vs)
        mid = bm.verts.new((cx, plane(cx, cz) - side * (0.045 if inner else 0.004), cz))
        faces = []
        for k in range(N):
            j = (k + 1) % N
            faces += [bm.faces.new((rings[0][k], rings[0][j], rings[1][j], rings[1][k])), bm.faces.new((rings[1][k], rings[1][j], mid))]
        out_dir = -side if inner else side
        for f in faces:
            f.normal_update()
            if f.normal.y * out_dir < 0: f.normal_flip()
            f.smooth = True
            for l in f.loops: l[uvl].uv = uv
bm.to_mesh(o.data); bm.free(); o.data.update()
save(im, px, out)

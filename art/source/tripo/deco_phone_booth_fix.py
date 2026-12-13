"""deco_phone_booth: каркас собран заново ровным (0,9 × 0,9 × 2,2 м), 4 полупрозрачных стекла плоскостями, телефон с
трубкой переставлен на заднюю стенку (центр 1,3 м). Краска и металл — с концепта.
art/source/lib/brun.sh art/source/tripo/deco_phone_booth_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
from b4_kit import *

ID = 'deco_phone_booth'
root, body = load(ID)
me = body.data
P = coords(me); inv, adj = welded(me)
seen = -np.ones(len(adj), int); n = 0
for s in range(len(adj)):
    if seen[s] >= 0:
        continue
    st = [s]; seen[s] = n
    while st:
        i = st.pop()
        for j in adj[i]:
            if seen[j] < 0:
                seen[j] = n; st.append(j)
    n += 1
vc = seen[inv]
drop = {c for c in range(n) if np.ptp(P[vc == c][:, 0]) > 0.5}
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[v for v in bm.verts if vc[v.index] in drop], context='VERTS')
bm.to_mesh(me); bm.free()
print('PART phone faces', len(me.polygons))
lo, hi = bounds()
xform(body, Matrix.Translation((-(lo.x + hi.x) / 2, 0.374 - hi.y, 1.3 - (lo.z + hi.z) / 2)))

A = sample(ID, [(372 / 800, 92 / 800), (432 / 800, 92 / 800), (432 / 800, 128 / 800), (372 / 800, 128 / 800)])
A[..., :3] = np.clip(A[..., :3] * (0.82, 0.93, 1.06), 0, 1); A[..., 3] = 1          # под синий стоек концепта
A = np.concatenate([A, A[:, ::-1]], 1); A = np.concatenate([A, A[::-1]], 0)
paint = image_mat('booth_paint', A)
metal = concept_mat('booth_metal', ID, [(292 / 800, 622 / 800), (332 / 800, 618 / 800), (334 / 800, 640 / 800), (294 / 800, 644 / 800)], gain=1.3)
b = Builder([paint, metal], 1.3)
E = 0.45
for sx in (-1, 1):                                   # стойки
    for sy in (-1, 1):
        b.box((sx * 0.41 - 0.04, sy * 0.41 - 0.04, 0.0), (sx * 0.41 + 0.04, sy * 0.41 + 0.04, 2.1), 0, bevel=0.01)
        b.box((sx * 0.39 - 0.06, sy * 0.39 - 0.06, 2.02), (sx * 0.39 + 0.06, sy * 0.39 + 0.06, 2.178), 0, bevel=0.016)
        b.ball((sx * 0.39, sy * 0.39, 2.175), 0.025, 1)
        b.ball((sx * 0.39, sy * 0.444, 2.1), 0.022, 1)
b.box((-0.43, -0.43, 0.02), (0.43, 0.43, 0.09), 1)                                    # пол
b.box((-0.43, -0.43, 2.08), (0.43, 0.43, 2.17), 0, bevel=0.012)                       # крыша
for z0, z1 in ((0.09, 0.19), (2.0, 2.09)):                                            # пояса
    for sx in (-1, 1):
        b.box((sx * 0.41 - 0.028, -0.37, z0), (sx * 0.41 + 0.028, 0.37, z1), 0, bevel=0.006)
    b.box((-0.37, 0.382, z0), (0.37, 0.438, z1), 0, bevel=0.006)
b.box((-0.37, -0.438, 0.09), (0.37, -0.39, 0.13), 0)                                  # порог
# дверь
for x0, x1 in ((-0.366, -0.29), (0.29, 0.366)):
    b.box((x0, -0.43, 0.14), (x1, -0.386, 2.06), 0, bevel=0.008)
for z0, z1 in ((0.14, 0.26), (1.96, 2.06)):
    b.box((-0.292, -0.428, z0), (0.292, -0.388, z1), 0, bevel=0.008)
for z in (0.46, 1.68):                                                                # петли
    b.box((-0.395, -0.448, z - 0.09), (-0.33, -0.426, z + 0.09), 1, bevel=0.007)
    for dz in (-0.05, 0.05):
        b.ball((-0.362, -0.448, z + dz), 0.014, 1)
b.box((0.3, -0.442, 0.93), (0.36, -0.427, 1.23), 1, bevel=0.005)                      # ручка
b.tube([(0.33, -0.437, 0.96), (0.33, -0.47, 0.975), (0.33, -0.478, 1.01), (0.33, -0.478, 1.15), (0.33, -0.47, 1.185),
        (0.33, -0.437, 1.2)], 0.017, sides=6, mat=1)
b.box((-0.23, 0.372, 0.94), (0.23, 0.386, 1.66), 1, bevel=0.006)                      # щиток под телефоном
for x in (-0.23, 0.23):                                                               # планки щитка к стойкам
    for z in (1.0, 1.58):
        b.box((min(x, x * 1.65), 0.386, z), (max(x, x * 1.65), 0.402, z + 0.05), 1)
frame = b.object('frame', root)

u = np.linspace(0, 1, 128, endpoint=False)[None, :]; v = np.linspace(0, 1, 128, endpoint=False)[:, None]
s = (u + v) % 1.0
streak = ((s > 0.12) & (s < 0.2)) | ((s > 0.27) & (s < 0.3))
G = np.zeros((128, 128, 4), np.float32)
G[...] = (0.62, 0.73, 0.80, 0.2)
G[streak] = (0.86, 0.91, 0.94, 0.34)
glass = image_mat('booth_glass', G, rough=0.2, alpha=True)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
for pts in (((-0.37, 0.41, 0.18), (0.37, 0.41, 0.18), (0.37, 0.41, 2.01), (-0.37, 0.41, 2.01)),
            ((-0.41, -0.37, 0.18), (-0.41, 0.37, 0.18), (-0.41, 0.37, 2.01), (-0.41, -0.37, 2.01)),
            ((0.41, 0.37, 0.18), (0.41, -0.37, 0.18), (0.41, -0.37, 2.01), (0.41, 0.37, 2.01)),
            ((-0.295, -0.408, 0.255), (0.295, -0.408, 0.255), (0.295, -0.408, 1.965), (-0.295, -0.408, 1.965))):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    for l, t in zip(f.loops, ((0, 0), (0.75, 0), (0.75, 1.75), (0, 1.75))):
        l[uvl].uv = t
gm = bpy.data.meshes.new('glass'); bm.to_mesh(gm); bm.free(); gm.materials.append(glass)
pane = bpy.data.objects.new('glass', gm); bpy.context.scene.collection.objects.link(pane); pane.parent = root
join(body, [frame, pane])
export(ID)

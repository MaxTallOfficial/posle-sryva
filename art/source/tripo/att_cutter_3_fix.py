"""att_cutter_3 (приёмка 13): на задних фасках вырезы заделаны (по записи — по 3 справа и слева, всего 6, спереди),
кабель по спине оставлен; сечение доведено до 0,18 × 0,22, длина 0,7; ось приведена к огрызку крепления.
art/source/lib/brun.sh art/source/tripo/att_cutter_3_fix.py"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import *

ID = 'att_cutter_3'
root, bm, mat, pts = start(ID)
lay = bm.loops.layers.uv.active
bm.normal_update()

# цвет заплаты — точка фактуры на чистой стенке корпуса с медианной яркостью
img = next(n.image for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage')
W, Hh = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(Hh, W, 4)


def lum(uv):
    return float(px[int(uv.y % 1 * (Hh - 1)), int(uv.x % 1 * (W - 1)), :3].mean())


C = []
for f in bm.faces:
    m = f.calc_center_median()
    n = f.normal
    if 0.14 < m.z < 0.49 and abs(n.z) < 0.15 and abs(n.x) > 0.55 and abs(n.y) > 0.55 and f.calc_area() > 1e-4:
        uv = sum((l[lay].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
        C.append((lum(uv), uv.x, uv.y))
C.sort()
_, u, v = C[int(len(C) * 0.85)]
ruv = Vector((u, v))

Z0, Z1 = 0.135, 0.495
patches = []
for sx in (1, -1):
    n = Vector((sx * 0.693, 0.721, 0.0)).normalized()
    D = max(n.dot(v.co) for v in bm.verts if 0.235 < v.co.z < 0.39 and 0.018 < sx * v.co.x < 0.062 and v.co.y > 0.03)
    print('D', sx, round(D, 4))

    def line(x, off):
        return (sx * x, (D + off - n.x * sx * x) / n.y)
    for v in bm.verts:                             # ничего не торчит сквозь заплату
        if Z0 - 0.004 < v.co.z < Z1 + 0.004 and 0.013 < sx * v.co.x < 0.066 and v.co.y > 0.025:
            over = n.dot(v.co) - (D - 0.004)
            if over > 0:
                v.co -= n * over
    p = extrude_profile([line(0.013, 0.0015), line(0.064, 0.0015), line(0.064, -0.012), line(0.013, -0.012)],
                        2, Z0, Z1)
    patches.append(p)
for p in patches:
    pl = p.loops.layers.uv.active
    for f in p.faces:
        f.material_index = 0
        for l in f.loops:
            l[pl].uv = ruv
    join(bm, p)

# ось — через огрызок крепления
P = [v.co for v in bm.verts if v.co.z < 0.05]
ax = (min(p.x for p in P) + max(p.x for p in P)) / 2
ay = (min(p.y for p in P) + max(p.y for p in P)) / 2
lo, hi = bounds(bm)
kx, ky = 0.18 / (hi.x - lo.x), 0.22 / (hi.y - lo.y)
top = 0.7 / (hi.z - lo.z)
warp(bm, lambda c: ((c.x - ax) * kx, (c.y - ay) * ky, (c.z - lo.z) * top))
node(bm, 'Body', [mat], root, (0, 0, 0))
P = [v.co for v in bpy.data.objects['Body'].data.vertices if v.co.z > 0.695]
tx = sum(p.x for p in P) / len(P)
ty = sum(p.y for p in P) / len(P)
empty('Stub', root, (0, 0, 0))
empty('Tip', root, (tx, ty, 0.7))
print('TIP', round(tx, 4), round(ty, 4))
finish13(ID, root)

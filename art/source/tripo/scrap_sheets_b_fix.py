"""scrap_sheets_b (приёмка 2026-12-12), собрано из цилиндров и уголков: 4 толстые трубы, 3 тонкие поперечные с
открытыми торцами, 3 уголка слева направо и 2, загнутых вниз через передний край (повёрнуты на 3–8°), скоб нет,
1,3×1,05×0,6. Фактура с картинки. brun.sh scrap_sheets_b_fix.py IN OUT"""
import os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from scrap_kit import *
import bmesh

out = scene('scrap_sheets_b')
I = 'scrap_sheets_b'
pipe = mat(I, 'pipe', (0.065, 0.752, 0.47, 0.812), (1.3, 0.42), gain=1.08, size=512)
thin = mat(I, 'thin', (0.065, 0.752, 0.47, 0.812), (1.0, 0.28), gain=1.2, size=256)
bar = mat(I, 'angle', (0.065, 0.212, 0.485, 0.2335), (1.2, 0.07), gain=1.05, size=256)
steel = flat('scrap_worn_steel', (0.64, 0.56, 0.48), 0.16)
dark = flat('scrap_pipe_inside', (0.17, 0.11, 0.08), 0.2)


def angle(name, path, width=0.085, t=0.016, yaw=0.0):
    """Уголок по пути в плоскости YZ (точки (y, z)): верхняя полка сверху, вторая свисает справа."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    sec = [(0, 0), (width, 0), (width, -t), (t, -t), (t, -width), (0, -width)]
    pts = [Vector((0, y, z)) for y, z in path]
    rings, run = [], [0.0]
    for i, p in enumerate(pts):
        a = (pts[i] - pts[i - 1]).normalized() if i else None
        b = (pts[i + 1] - pts[i]).normalized() if i + 1 < len(pts) else None
        T = ((a or b) + (b or a)).normalized()
        N = T.cross(Vector((1, 0, 0))).normalized()
        if N.z < -0.01 or (abs(N.z) <= 0.01 and N.y > 0):
            N = -N
        rings.append([bm.verts.new(p + Vector((x - width / 2, 0, 0)) + N * z) for x, z in sec])
        if i:
            run.append(run[-1] + (p - pts[i - 1]).length)
    girth = [0.0]
    for k in range(6):
        girth.append(girth[-1] + (Vector(sec[(k + 1) % 6]) - Vector(sec[k])).length)
    for i in range(len(pts) - 1):
        for k in range(6):
            j = (k + 1) % 6
            f = bm.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]))
            m = steel if k == 0 else bar
            f.material_index = 1 if k == 0 else 0
            uv = [(run[i], girth[k]), (run[i], girth[k + 1]), (run[i + 1], girth[k + 1]), (run[i + 1], girth[k])]
            for lp, (u, v) in zip(f.loops, uv):
                lp[uvl].uv = (u / m['tile'][0], v / m['tile'][1])
    for ring in (rings[0][::-1], rings[-1]):
        f = bm.faces.new(ring)
        f.material_index = 1
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x, lp.vert.co.z)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj(name, bm, [bar, steel])
    c = Vector((0, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, 0))
    o.data.transform(Matrix.Translation(c) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Translation(-c))
    return o


parts = []
R = 0.13
for i, dx in enumerate((0.0, 0.012, -0.01, 0.006)):               # четыре толстые слева направо
    y = -0.39 + i * 0.26
    parts.append(tube('thick', (-0.65 + dx, y, R), (0.65 + dx, y, R), R, pipe, wall=0.024, n=16, inside=dark, segs=2))
r = 0.082
for x, yaw, dy in ((-0.40, 2.0, 0.0), (0.0, -1.5, 0.02), (0.40, 1.0, -0.015)):       # три тонкие спереди назад
    d = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0)) * 0.50
    c = Vector((x, dy, 2 * R + r - 0.022))
    parts.append(tube('thin', c - d, c + d, r, thin, wall=0.018, n=14, inside=dark, segs=2))
top = 2 * R + 2 * r - 0.022                                       # 0,40

# три уголка слева направо: строим вдоль Y и разворачиваем
for y, yaw, z in ((0.31, -3.5, 0.0), (0.07, 5.0, 0.004), (-0.19, -6.0, 0.0)):
    o = angle('long', [(-0.635, top + 0.085 + z), (0.635, top + 0.085 + z)])
    o.data.transform(Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.radians(90 + yaw), 4, 'Z'))
    parts.append(o)
# два загнутых вниз через передний край
high = top + 0.085
for x, yaw, back in ((-0.34, -5.0, 0.040), (0.30, 6.5, 0.015)):
    o = angle('bent', [(0.42, high + 0.085 + back), (0.02, high + 0.090), (-0.45, high + 0.082), (-0.535, high + 0.045),
                       (-0.580, high - 0.04), (-0.605, 0.17)], yaw=yaw)
    o.data.transform(Matrix.Translation((x, 0, 0)))
    parts.append(o)

o = assemble(parts)
print('OPEN', open_edges(o))
co = coords(o)
mn, mx = co.min(0), co.max(0)
print('OPEN raw', [round(float(v), 3) for v in mx - mn])
S = Matrix.Diagonal((1.3 / (mx[0] - mn[0]), 1.05 / (mx[1] - mn[1]), 0.6 / (mx[2] - mn[2]), 1))
S = S @ Matrix.Translation((-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -mn[2]))
o.data.transform(S)
point('hit', tuple(S @ Vector((0.30, -0.66, 0.40))))
export(out)

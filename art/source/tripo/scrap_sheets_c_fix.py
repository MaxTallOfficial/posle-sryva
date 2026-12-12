"""scrap_sheets_c (приёмка 2026-12-12): нижние трубы и наклонные столбики построены заново без муфт, столбики
обрезаны по верху рулона, верх рулона высветлен, 1,3×1,05×0,6. brun.sh scrap_sheets_c_fix.py IN OUT"""
import os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from scrap_kit import *
from dump_kit import raster
import bmesh

body, out = load()
I = 'scrap_sheets_c'
RY, RZ, RR = 0.044, 0.29, 0.228                                  # ось и радиус рулона
posts = [((s * 0.55, 0.50, 0.03), (s * 0.466, 0.18, 0.51)) for s in (-1, 1)]
full = [((s * 0.55, 0.50, 0.03), (s * 0.43, 0.09, 0.66)) for s in (-1, 1)]   # где стояли столбики генерации


def seg_dist(p, a, b):
    a, b = Vector(a), Vector(b)
    t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
    return (p - a - (b - a) * t).length


def old_post(f):
    c = f.calc_center_median()
    r = math.hypot(c.y - RY, c.z - RZ)
    if 0.30 < abs(c.x) < 0.60 and c.y > 0.05 and c.z > 0.34 and max(math.hypot(v.co.y - RY, v.co.z - RZ) for v in f.verts) > 0.236:
        return True                                              # верх столбика с муфтой над рулоном
    return r > RR + 0.006 and c.y > 0.08 and any(seg_dist(c, a, b) < 0.11 for a, b in full)


def old_base(f):
    return all(v.co.z < 0.118 and -0.15 < v.co.y < 0.26 for v in f.verts)


delete(body, old_post)
delete(body, old_base)

# верх рулона светлее
me = body.data
img = next(n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
W, H = img.size
ids, pos = raster(body, img.size)
px = np.empty(W * H * 4, np.float32)
img.pixels.foreach_get(px)
px = px.reshape(H, W, 4)
m = ids >= 0
x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
up = np.clip((z - 0.30) / 0.19, 0, 1) * (np.abs(x) < 0.66)
gain = 1 + 0.55 * up[m][:, None]
px[m, :3] = np.clip(px[m, :3] * gain + 0.045 * up[m][:, None], 0, 1)
img.pixels.foreach_set(px.ravel())
img.pack()

rust = mat('scrap_sheets_b', 'pipe_c', (0.065, 0.735, 0.47, 0.80), (1.35, 0.22), gain=0.82, size=256)
cap_m = mat('scrap_sheets_b', 'pipe_c_end', (0.065, 0.735, 0.47, 0.80), (1.35, 0.22), gain=1.05, size=128)
parts = [body]
for yy in (-0.083, 0.055, 0.19):
    parts.append(tube('base', (-0.645, yy, 0.056), (0.645, yy, 0.056), 0.056, rust, wall=0, n=8, segs=3))
    for s in (-1, 1):
        parts.append(tube('base_end', (s * 0.645, yy, 0.056), (s * 0.652, yy, 0.056), 0.042, cap_m, wall=0, n=8))
for a, b in posts:
    d = (Vector(b) - Vector(a)).normalized()
    parts.append(tube('post', a, b, 0.047, rust, wall=0, n=8, segs=2))
    parts.append(tube('post_end', b, tuple(Vector(b) + d * 0.006), 0.034, cap_m, wall=0, n=8))
o = assemble(parts, smooth=body)
bm = bmesh.new()                                                # петля, которую не взял holes_fill
bm.from_mesh(o.data)
bmesh.ops.triangle_fill(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1], use_beauty=True)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(len(e.link_faces) == 1 for e in f.edges)
                        and any(len(e.link_faces) > 2 for e in f.edges)], context='FACES_ONLY')
bm.to_mesh(o.data)
bm.free()
print('OPEN', open_edges(o))
co = coords(o)
mn, mx = co.min(0), co.max(0)
S = Matrix.Diagonal((1.3 / (mx[0] - mn[0]), 1.05 / (mx[1] - mn[1]), 0.6 / (mx[2] - mn[2]), 1))
S = S @ Matrix.Translation((-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -mn[2]))
o.data.transform(S)
point('hit', tuple(S @ Vector((0.0, RY - 0.17, RZ + 0.175))))
export(out)

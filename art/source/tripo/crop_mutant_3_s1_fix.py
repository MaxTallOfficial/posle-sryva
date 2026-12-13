"""Мутант 3, росток: три изогнутые капсулы заново (короткая вперёд-влево, две высокие в стороны), цвета с модели снизу вверх.
art/source/lib/brun.sh art/source/tripo/crop_mutant_3_s1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('crop_mutant_3_s1', straight=False)
def pick(x, y):
    q = [(x - 5, y - 5), (x + 5, y - 5), (x + 5, y + 5), (x - 5, y + 5)]
    return [float(v) for v in np.median(crop('crop_mutant_3_s1', q, 16).reshape(-1, 3), 0)]


low, mid, tip = pick(268, 450), pick(400, 270), pick(478, 160)     # точки concept.png (600×600)
print('COLORS', [round(v, 2) for v in low], [round(v, 2) for v in mid], [round(v, 2) for v in tip])
t = np.linspace(1, 0, 256)     # строка 0 — верх плитки (кончик)
knots = [0.0, 0.16, 0.42, 0.66, 0.88, 1.0]
cols = [np.array(c) for c in (low, low, mid, mid, tip, tip)]
grad = np.stack([np.interp(t, knots, [c[i] for c in cols]) for i in range(3)], 1)
tile = np.repeat(grad[:, None, :], 256, 1) * (solid((1, 1, 1), 0.08))
atlas = Atlas('crop_mutant_3_s1', {'stem': np.clip(tile, 0, 1).astype(np.float32)}, roughness=0.7)
bm = bmesh.new()
bm.loops.layers.uv.new('UVMap')
R, H, r = 0.078, 0.150, 0.0205
for ang, h, rr in ((235, 0.118, R * 0.92), (155, 0.150, R), (15, 0.140, R)):
    d = Vector((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0))
    p0, p1 = d * 0.008, d * 0.020 + Vector((0, 0, h * 0.55))
    p2 = d * rr + Vector((0, 0, h - r))
    path = [p0 * (1 - u) ** 2 + p1 * 2 * u * (1 - u) + p2 * u * u for u in (i / 7 for i in range(8))]
    rad = [r * (0.78 + 0.22 * min(i / 5, 1)) for i in range(8)]
    tg = (path[-1] - path[-2]).normalized()
    for a in (35, 65, 86):
        path.append(path[7] + tg * (r * math.sin(math.radians(a))))
        rad.append(r * math.cos(math.radians(a)))
    tube_bm(bm, atlas, 'stem', path, r, n=11, mi=0, rfn=lambda i, rad=rad: rad[i])
for f in bm.faces:
    f.smooth = True
P = [v.co.copy() for v in bm.verts]
lo = [min(p[i] for p in P) for i in range(3)]
hi = [max(p[i] for p in P) for i in range(3)]
size = (0.18, 0.18, 0.15)
for v in bm.verts:
    v.co = Vector(((v.co.x - (lo[0] + hi[0]) / 2) * size[0] / (hi[0] - lo[0]), (v.co.y - (lo[1] + hi[1]) / 2) * size[1] / (hi[1] - lo[1]),
                   (v.co.z - lo[2]) * size[2] / (hi[2] - lo[2])))
import fix56_kit
fix56_kit._REF.clear()
set_body(body, bm)
body.data.materials.clear()
body.data.materials.append(atlas.mat)
done('crop_mutant_3_s1')

"""Подводный тайник: крышка с обручем lid снимается вверх (внутри бочки полость); буёк с тросом от обруча — узел buoy,
буёк ⌀0,3 м на 1,5 м над крышкой, точка use у буйка.
art/source/lib/brun.sh art/source/tripo/loot_stash_water_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('loot_stash_water', straight=False)
blue = tone(body, lambda c, n: c.x < -0.05 and 0.55 < c.z < 0.72 and c.y < 0)
rope = tone(body, lambda c, n: 0.12 < c.x < 0.6 and 0.24 < c.z < 0.32 and c.y < 0)
print('COLORS', [round(v, 2) for v in blue], [round(v, 2) for v in rope])
u = np.linspace(0, 1, 256)
strand = (((u[None, :] * 2 + u[::-1, None] * 56) % 1.0) < 0.28)
rope_tile = np.where(strand[..., None], solid([v * 0.62 for v in rope], 0.1), solid([min(v * 1.08, 1) for v in rope], 0.1)).astype(np.float32)
atlas = Atlas('loot_stash_water', {'inside': [v * 0.4 for v in blue], 'rim': [v * 0.8 for v in blue], 'rope': rope_tile,
                                   'red': (0.72, 0.13, 0.09), 'white': (0.90, 0.89, 0.85), 'steel': (0.45, 0.44, 0.42)}, roughness=0.55)
thin(body, 0.66)
bm = newbm(body)
CO, NO = Vector((-0.3, 0, 0.8)), Vector((0.052, -0.079, 1)).normalized()
barrel = lambda c: c.x < -0.03 and c.z > 0.68
cut_faces(bm, lambda f: barrel(f.calc_center_median()), [(tuple(CO), tuple(NO))])
lid = take(bm, lambda c, f: barrel(c) and (c - CO).dot(NO) > 0)
P = [v.co for e in bm.edges if len(e.link_faces) == 1 for v in e.verts if barrel(v.co) and abs((v.co - CO).dot(NO)) < 0.004]
cx = (min(p.x for p in P) + max(p.x for p in P)) / 2
cy = (min(p.y for p in P) + max(p.y for p in P)) / 2
r = (max(p.x for p in P) - min(p.x for p in P)) / 2
print('LID faces', len(lid.faces), 'centre', round(cx, 3), round(cy, 3), 'r', round(r, 3))
zp = lambda x, y: CO.z - (NO.x * (x - CO.x) + NO.y * (y - CO.y)) / NO.z
N = 16
circ = [(math.cos(2 * math.pi * k / N), math.sin(2 * math.pi * k / N)) for k in range(N)]
ring = lambda rr, z=None: [bm.verts.new((cx + rr * a, cy + rr * b, zp(cx + rr * a, cy + rr * b) if z is None else z)) for a, b in circ]
outer, inner, low = ring(r - 0.006), ring(r - 0.03), ring(r - 0.03, 0.06)
top, side = [], []
for k in range(N):
    j = (k + 1) % N
    top.append(bm.faces.new((outer[k], outer[j], inner[j], inner[k])))
    side.append(bm.faces.new((inner[k], inner[j], low[j], low[k])))
paint_faces(bm, top, atlas, 'rim')
paint_faces(bm, side, atlas, 'inside')
ngon(bm, atlas, 'inside', [v.co.copy() for v in low], up=(0, 0, 1))
ngon(lid, atlas, 'inside', [(cx + (r - 0.006) * a, cy + (r - 0.006) * b, zp(cx + (r - 0.006) * a, cy + (r - 0.006) * b) + 0.002) for a, b in circ], up=(0, 0, -1))
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
# буёк и трос: от замка обруча (спереди справа) к буйку над серединой крышки
A = Vector((-0.162, -0.232, 0.815))
TOP, RB = 0.9 + 1.5, 0.15
B = Vector((cx, cy, TOP - RB - 0.05))
buoy = bmesh.new()
buoy.loops.layers.uv.new('UVMap')
path = []
for i in range(17):
    t = i / 16
    s = t * t * (3 - 2 * t)
    p = Vector((A.x + (B.x - A.x) * s, A.y + (B.y - A.y) * s, A.z + (B.z - A.z) * t))
    p.x += math.sin(t * math.pi * 3) * 0.022 * math.sin(t * math.pi)
    p.y -= math.sin(min(t * 6, 1) * math.pi / 2) * 0.03 * (1 - t)
    path.append(p)
tube_bm(buoy, atlas, 'rope', path, 0.017, n=6)
tube_bm(buoy, atlas, 'rope', [A + Vector((-0.02, 0, 0)), A + Vector((0.02, 0.004, 0))], 0.026, n=10)
C = Vector((cx, cy, TOP))
eye = [Vector((cx + math.cos(a) * 0.028, cy, TOP - RB - 0.022 + math.sin(a) * 0.028)) for a in (2 * math.pi * k / 14 for k in range(14))]
tube_bm(buoy, atlas, 'steel', eye, 0.009, n=6, closed=True)
lat = [-90, -72, -54, -36, -18, -17.9, 0, 17.9, 18, 36, 54, 72, 90]
rows_ = [[buoy.verts.new(C + Vector((math.cos(math.radians(a)) * math.cos(2 * math.pi * k / N) * RB,
                                     math.cos(math.radians(a)) * math.sin(2 * math.pi * k / N) * RB,
                                     math.sin(math.radians(a)) * RB))) for k in range(N)] for a in lat[1:-1]]
poles = [buoy.verts.new(C + Vector((0, 0, -RB))), buoy.verts.new(C + Vector((0, 0, RB)))]
color = lambda z: 'white' if abs(z - TOP) < RB * 0.308 else 'red'
new = []
for k in range(N):
    j = (k + 1) % N
    new.append(buoy.faces.new((poles[0], rows_[0][j], rows_[0][k])))
    new.append(buoy.faces.new((poles[1], rows_[-1][k], rows_[-1][j])))
    for a, b in zip(rows_, rows_[1:]):
        new.append(buoy.faces.new((a[k], a[j], b[j], b[k])))
for f in new:
    f.normal_update()
    paint_faces(buoy, [f], atlas, color(f.calc_center_median().z))
    f.smooth = True
add_part(root, mats, lid, 'lid', (cx, cy, zp(cx, cy)))
add_part(root, mats, buoy, 'buoy', tuple(A))
points(root, use=(cx, cy, TOP), loot=(-0.3, 0, 0.95))
done('loot_stash_water')

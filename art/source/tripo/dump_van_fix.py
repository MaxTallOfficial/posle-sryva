"""Остов фургона (dump_van): растянут по осям до 5 × 2 × 2,3 м (Tripo дал 5 × 1,73 × 1,93); руль в лобовом проёме
слит с кузовом одной сеткой — он и всё, что видно сквозь проём, залито тёмным #3C322D, а сразу за рамой проёма
поставлена ровная тёмная перегородка того же цвета (мятые тени кабины и руль не видны).
brun.sh dump_van_fix.py IN.glb OUT.glb"""
import os, sys, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dump_kit import *

o, im, px, out = load(); scale_to(o, 2.0, 2.3); T = bvh(o)
back = Vector((-1, 0, 0)); inside = set()
for z in np.arange(1.38, 1.97, 0.01):
    pillar = [T.ray_cast(Vector((5, s * 0.83, z)), back)[0] for s in (-1, 1)]
    fx = max((h.x for h in pillar if h), default=None)              # плоскость рамы лобового окна на этой высоте
    if fx is None: continue
    for y in np.arange(-0.73, 0.74, 0.01):
        h, n, i, d = T.ray_cast(Vector((5, y, z)), back)
        if h and h.x < fx - (0.04 if z < 1.52 and 0.15 < y < 0.75 else 0.14): inside.add(i)   # низ справа — сам руль
ids, pos = raster(o, im.size)
m = bleed(np.isin(ids, list(inside)), ids >= 0)
px[m, :3] = np.array([0x3C, 0x32, 0x2D]) / 255

# свободный квадрат атласа под образец цвета и перегородка за рамой, по её наклону
H, W = ids.shape; used = ids >= 0
sx, sy = next((x, y) for y in range(0, H - 40, 8) for x in range(0, W - 40, 8) if not used[y:y + 40, x:x + 40].any())
px[sy:sy + 40, sx:sx + 40, :3] = np.array([0x3C, 0x32, 0x2D]) / 255
zz = [z for z in np.arange(1.45, 1.95, 0.05)]
fxz = [max(h.x for h in (T.ray_cast(Vector((5, s * 0.83, z)), back)[0] for s in (-1, 1)) if h) for z in zz]
k, b = np.polyfit(zz, fxz, 1)
bm = bmesh.new(); bm.from_mesh(o.data); uvl = bm.loops.layers.uv.active
V = [bm.verts.new((b + k * z - 0.04, y, z)) for y, z in ((-0.80, 1.38), (0.80, 1.38), (0.80, 1.99), (-0.80, 1.99))]
f = bm.faces.new(V); f.normal_update()
if f.normal.x < 0: f.normal_flip()
for l in f.loops: l[uvl].uv = ((sx + 20) / W, (sy + 20) / H)
bm.to_mesh(o.data); bm.free(); o.data.update()
print('PAINT треугольников', len(inside), 'пикселей', int(m.sum()))
save(im, px, out)

"""wild_chamomile — приёмка 2026-12-14: лепестки слиплись в пятиугольные бляшки. Головки срезаны и построены
заново на прежних местах (10 плоских лепестков + выпуклая жёлтая середина, картинка — из concept.png), они в
отдельном узле flowers (прячется после сбора); куртинка растянута до 0,7 x 0,6 x 0,45; точка use осталась.
art/source/lib/brun.sh art/source/tripo/wild_chamomile_fix.py"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N

KEY = 'wild_chamomile'
o = N.load(KEY)
body = next(x for x in o.values() if x.type == 'MESH')
mat = body.data.materials[0]; mat.use_backface_culling = False
img = next(n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage').image
W, H = img.size
px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)

# ---------------------------------------------------------------- старые головки: грани белого и жёлтого цвета
bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
uv = bm.loops.layers.uv.active


def colour(f):
    pts = [l[uv].uv for l in f.loops]
    c = sum(pts, Vector((0, 0))) / len(pts)
    s = [c] + [c * 0.4 + p * 0.6 for p in pts]
    return np.median([px[int(p.y * H) % H, int(p.x * W) % W, :3] for p in s], axis=0)


head = {f for f in bm.faces if (lambda r, g, b: r > 0.55 and r >= g * 0.98 and g > 0.45)(*colour(f))}
seen, heads = set(), []
for f in head:
    if f in seen:
        continue
    seen.add(f); st = [f]; g = []
    while st:
        a = st.pop(); g.append(a)
        for e in a.edges:
            for b in e.link_faces:
                if b in head and b not in seen:
                    seen.add(b); st.append(b)
    if len(g) >= 30:
        vs = {v for f in g for v in f.verts}
        heads.append((sum((v.co for v in vs), Vector()) / len(vs),
                      sum((f.normal * f.calc_area() for f in g), Vector()).normalized(), g))
assert len(heads) == 14, len(heads)
# вся головка с изнанкой: грани внутри «шайбы» вокруг прежнего центра (верх стебля под ней скроет новая головка)
kill = set()
for c, n, g in heads:
    ext = max((v.co - c).length for f in g for v in f.verts)
    for f in bm.faces:
        d = f.calc_center_median() - c
        h = d.dot(n)
        if f in g or (-0.035 < h < 0.05 and (d - n * h).length < ext + 0.008):
            kill.add(f)
bmesh.ops.delete(bm, geom=list(kill), context='FACES')
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=16)
lo = [min(v.co[i] for v in bm.verts) for i in range(3)]; hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
SC = Vector((0.7 / 0.546, 0.6 / 0.562, 1.0))
bmesh.ops.transform(bm, matrix=Matrix.Diagonal((*SC, 1)), verts=bm.verts[:])
bm.to_mesh(body.data); bm.free()
body.matrix_world.identity()

# ---------------------------------------------------------------- атлас головок из картинки (2048)
src = bpy.data.images.load(f'{N.ROOT}/concept/tripo/{KEY}/concept.png')
w, h = src.size
cp = np.empty(w * h * 4, np.float32); src.pixels.foreach_get(cp); cp = cp.reshape(h, w, 4)[::-1]
K = w / 2048


def crop(x0, y0, x1, y1, ww, hh):
    a = cp[int(y0 * K):int(y1 * K), int(x0 * K):int(x1 * K)]
    return a[(np.arange(hh) * a.shape[0] // hh)][:, np.arange(ww) * a.shape[1] // ww]


atlas = np.ones((256, 256, 4), np.float32)
atlas[:, :128] = crop(1034, 1290, 1086, 1362, 128, 256)          # лепесток: сверху основание, снизу конец
atlas[:, 128:] = crop(1022, 1202, 1094, 1268, 128, 256)          # жёлтая середина
fim = bpy.data.images.new(f'{KEY}_flowers', 256, 256, alpha=True)
fim.pixels.foreach_set(atlas[::-1].ravel()); fim.pack()
fm = mat.copy(); fm.name = 'flowers'
next(n for n in fm.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage').image = fim

# ---------------------------------------------------------------- новые головки
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')


def face(pts, uvs, smooth=False):
    f = bm.faces.new([bm.verts.new(p) for p in pts]); f.smooth = smooth
    for l, t in zip(f.loops, uvs):
        l[uv].uv = t


rng = np.random.default_rng(5)
for i, (c, n, _) in enumerate(sorted(heads, key=lambda t: (t[0].x, t[0].y))):
    c = Vector((c.x * SC.x, c.y * SC.y, c.z))
    n = (n + Vector((0, -0.3, 0.1))).normalized()
    a = n.orthogonal().normalized(); b = n.cross(a)
    R = 0.064 * rng.uniform(0.95, 1.08); turn = rng.uniform(0, 0.6)
    base = c - n * 0.010
    for k in range(10):
        t = turn + k * math.tau / 10
        d = a * math.cos(t) + b * math.sin(t); s = n.cross(d)
        P = lambda r, side, up: base + d * r + s * side + n * up
        lift = 0.0022 if k % 2 else 0.0
        face([P(0.008, 0, lift), P(R * 0.70, -0.0150, 0.004 + lift), P(R, -0.0075, lift - 0.001),
              P(R, 0.0075, lift - 0.001), P(R * 0.70, 0.0150, 0.004 + lift)],
             [(0.25, 0.97), (0.04, 0.3), (0.13, 0.05), (0.37, 0.05), (0.46, 0.3)])
    top = base + n * 0.022
    ring = [base + (a * math.cos(turn + k * math.tau / 7) + b * math.sin(turn + k * math.tau / 7)) * 0.023 + n * 0.008 for k in range(7)]
    U = lambda k: (0.75 + 0.22 * math.cos(k * math.tau / 7), 0.5 + 0.45 * math.sin(k * math.tau / 7))
    for k in range(7):
        face([top, ring[k], ring[(k + 1) % 7]], [(0.75, 0.5), U(k), U(k + 1)])
me = bpy.data.meshes.new('flowers'); bm.to_mesh(me); bm.free()
me.materials.append(fm)
fl = bpy.data.objects.new('flowers', me); bpy.context.scene.collection.objects.link(fl)
fl.parent = body.parent

# ---------------------------------------------------------------- точный габарит
V = [v.co for m in (body.data, me) for v in m.vertices]
lo = Vector([min(v[i] for v in V) for i in range(3)]); hi = Vector([max(v[i] for v in V) for i in range(3)])
S = Matrix.Diagonal((0.7 / (hi.x - lo.x), 0.6 / (hi.y - lo.y), 0.45 / (hi.z - lo.z), 1))
T = S @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
body.data.transform(T); me.transform(T)
N.save(KEY)

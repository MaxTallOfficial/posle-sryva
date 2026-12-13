"""concrete_block_s2 — приёмка 2026-12-14 (сетка новой генерации, бетон и прутья слиты): модель построена заново.
Бетон 0,8 x 0,8 x 0,55 — ступенчатый сколотый кусок (160 треугольников), каркас 0,8 м: 4 прута (все концы на земле)
и ровно 3 квадратные петли; атлас 1024 вырезан из concept.png (верх и бок бетона, ржавый хомут); точка hit.
art/source/lib/brun.sh art/source/tripo/concrete_block_s2_fix.py"""
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N

KEY, RR, HR = 'concrete_block_s2', 0.04, 0.031
o = N.load(KEY)
body = next(ob for ob in o.values() if ob.type == 'MESH')
random.seed(11)

# ---------------------------------------------------------------- атлас из картинки
src = bpy.data.images.load(f'{N.ROOT}/concept/tripo/{KEY}/concept.png')
W, H = src.size
px = np.empty(W * H * 4, np.float32); src.pixels.foreach_get(px)
px = px.reshape(H, W, 4)[::-1]                      # сверху вниз, как на картинке
K = W / 1254


def patch(x0, y0, x1, y1, w, h, zoom, tone, k=1.15):
    """куски картинки внахлёст с мягкими краями (без повторов и зеркальных ромбов), средний цвет — tone"""
    a = px[int(y0 * K):int(y1 * K), int(x0 * K):int(x1 * K), :3]
    yy = (np.arange(int(a.shape[0] * zoom)) / zoom).astype(int); xx = (np.arange(int(a.shape[1] * zoom)) / zoom).astype(int)
    a = a[yy][:, xx]
    n = min(a.shape[0], a.shape[1], 180)
    g = np.minimum(np.arange(n) + 1, n - np.arange(n)) / (n * 0.25)
    m = np.clip(np.minimum(g[:, None], g[None, :]), 0.02, 1)[..., None]
    acc = np.zeros((h + 2 * n, w + 2 * n, 3)); wsum = np.zeros((h + 2 * n, w + 2 * n, 1))
    rng = np.random.default_rng(3)
    for y in range(0, h + n, n // 2):
        for x in range(0, w + n, n // 2):
            sy, sx = rng.integers(0, a.shape[0] - n + 1), rng.integers(0, a.shape[1] - n + 1)
            acc[y:y + n, x:x + n] += a[sy:sy + n, sx:sx + n] * m ** 3
            wsum[y:y + n, x:x + n] += m ** 3
    out = (acc / np.maximum(wsum, 1e-9))[n // 2:n // 2 + h, n // 2:n // 2 + w]
    mean = out.reshape(-1, 3).mean(0)
    return np.clip(mean + (out - mean) * k + (np.array(tone) / 255 - mean), 0, 1)


S = 1024
atlas = np.ones((S, S, 4), np.float32)
atlas[:512, :512, :3] = patch(140, 590, 300, 705, 512, 512, 1.5, (188, 165, 144))    # верх и скол
atlas[:512, 512:, :3] = patch(140, 590, 300, 705, 512, 512, 1.5, (146, 122, 101))    # бока
atlas[512:, :, :3] = patch(578, 575, 598, 720, 1024, 512, 2.6, (156, 94, 62), 0.45)  # ржавчина прутьев
img = bpy.data.images.new(f'{KEY}_basecolor', S, S, alpha=True)
img.pixels.foreach_set(atlas[::-1].ravel()); img.pack()
mat = body.data.materials[0]
for nd in [n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage']:
    nd.image = img
mat.use_backface_culling = True

# ---------------------------------------------------------------- бетон
bm = bmesh.new()
uv = bm.loops.layers.uv.new('UVMap')
NX, NY, NZ = 5, 5, 4
# по y (спереди назад): высота верха у левого торца и у скола
TOP_L = [0.40, 0.40, 0.54, 0.55, 0.53]
TOP_R = [0.27, 0.34, 0.43, 0.52, 0.47]
YS = [-0.4, -0.1, -0.04, 0.2, 0.4]
END_BOT = [-0.02, 0.0, -0.09, -0.01, -0.05]         # где кончается бетон внизу и вверху
END_TOP = [-0.24, -0.15, -0.29, -0.17, -0.23]
jit = {}


def P(i, j, k):
    if (i, j, k) in jit:
        return jit[(i, j, k)]
    t = i / (NX - 1); s = k / (NZ - 1)
    y = YS[j]
    end = END_BOT[j] + (END_TOP[j] - END_BOT[j]) * s
    x = -0.8 + (end + 0.8) * [0, 0.07, 0.5, 0.76, 1][i]
    h = TOP_L[j] + (TOP_R[j] - TOP_L[j]) * [0, 0, 0.25, 1, 1][i]
    z = h * [0, 0.34, 0.72, 1][k]
    inner_end = i == NX - 1 and 0 < j < NY - 1 and 0 < k < NZ - 1
    if inner_end:
        x += random.uniform(-0.06, 0.05); z += random.uniform(-0.04, 0.04)
    if i == NX - 2 and 0 < k:
        x += random.uniform(-0.03, 0.03)
    if k == NZ - 1 and 1 < i and 0 < j < NY - 1:
        z += random.uniform(-0.035, 0.025)
    if i == 0:                                       # фаска левого торца
        if j in (0, NY - 1): y *= 0.95
        if k == NZ - 1: z -= 0.025
    jit[(i, j, k)] = bm.verts.new((x, y, z))
    return jit[(i, j, k)]


def quad(a, b, c, d, out, tile, plane):
    for tri in ((a, b, c), (a, c, d)):
        f = bm.faces.new(tri)
        f.normal_update()
        if f.normal.dot(Vector(out)) < 0:
            f.normal_flip()
        ox, oy = (0.0, 0.5) if tile == 0 else (0.5, 0.5)
        for l in f.loops:
            c3 = l.vert.co
            u = (c3[plane[0]] + 0.85) / 1.75 if plane[0] == 0 else (c3[plane[0]] + 0.45) / 1.75
            v = (c3[plane[1]] + (0.45 if plane[1] == 1 else 0.05)) / 1.75
            l[uv].uv = (ox + min(max(u, 0.004), 0.496), oy + min(max(v, 0.004), 0.496))


for i in range(NX - 1):
    for j in range(NY - 1):
        quad(P(i, j, NZ - 1), P(i + 1, j, NZ - 1), P(i + 1, j + 1, NZ - 1), P(i, j + 1, NZ - 1), (0, 0, 1), 0, (0, 1))
        quad(P(i, j, 0), P(i + 1, j, 0), P(i + 1, j + 1, 0), P(i, j + 1, 0), (0, 0, -1), 1, (0, 1))
for i in range(NX - 1):
    for k in range(NZ - 1):
        for j, sg in ((0, -1), (NY - 1, 1)):
            quad(P(i, j, k), P(i + 1, j, k), P(i + 1, j, k + 1), P(i, j, k + 1), (0, sg, 0), 1, (0, 2))
for j in range(NY - 1):
    for k in range(NZ - 1):
        quad(P(0, j, k), P(0, j + 1, k), P(0, j + 1, k + 1), P(0, j, k + 1), (-1, 0, 0), 1, (1, 2))
        quad(P(NX - 1, j, k), P(NX - 1, j + 1, k), P(NX - 1, j + 1, k + 1), P(NX - 1, j, k + 1), (1, 0, 0), 0, (1, 2))
stone = len(bm.faces)


# ---------------------------------------------------------------- прутья и петли
def face(vs, us):
    f = bm.faces.new(vs); f.smooth = True
    for l, u in zip(f.loops, us):
        l[uv].uv = u
    return f


def tube(path, r, sides, closed=False):
    rings, n, along = [], len(path), [0.0]
    for i in range(1, n + 1):
        along.append(along[-1] + (path[i % n] - path[i - 1]).length)
    for i, p in enumerate(path):
        a = path[(i - 1) % n] if closed or i > 0 else p
        b = path[(i + 1) % n] if closed or i < n - 1 else p
        d = (b - a).normalized()
        s = Vector((1, 0, 0)) if closed else d.orthogonal().normalized()
        t = d.cross(s).normalized()
        rings.append([bm.verts.new(p + (s * math.cos((k + 0.5) * math.tau / sides) + t * math.sin((k + 0.5) * math.tau / sides)) * r)
                      for k in range(sides)])
    made = []
    U = lambda i, k: ((along[i] * 0.55) % 0.45 + 0.02 + (0.5 if along[i] > along[-1] * 0.5 else 0), 0.05 + 0.4 * k / sides)
    for i in range(n if closed else n - 1):
        a, b = rings[i], rings[(i + 1) % n]
        u0 = 0.02 + (i % 4) * 0.22
        u1 = u0 + min(0.2, (path[(i + 1) % n] - path[i]).length * 0.55)
        for k in range(sides):
            j = (k + 1) % sides
            v0, v1 = 0.03 + 0.42 * k / sides, 0.03 + 0.42 * (k + 1) / sides
            made.append(face((a[k], a[j], b[j]), ((u0, v0), (u0, v1), (u1, v1))))
            made.append(face((a[k], b[j], b[k]), ((u0, v0), (u1, v1), (u1, v0))))
    if not closed:
        for ring in (list(reversed(rings[0])), rings[-1]):
            us = [(0.1 + 0.05 * math.cos(k * math.tau / sides), 0.2 + 0.05 * math.sin(k * math.tau / sides)) for k in range(sides)]
            for k in range(1, sides - 1):
                made.append(face((ring[0], ring[k], ring[k + 1]), (us[0], us[k], us[k + 1])))
    bmesh.ops.recalc_face_normals(bm, faces=made)


def at(x, sy, top):
    d = min(1.0, max(0.0, (x - 0.08) / 0.72)) ** 1.7
    if top:
        return Vector((x, sy * (0.25 + 0.05 * d), 0.37 - (0.37 - RR * 0.81) * d))
    return Vector((x, sy * (0.25 - 0.03 * d), 0.12 - (0.12 - RR * 0.81) * d))


XS = [-0.36, 0.08, 0.34, 0.54, 0.69, 0.8]
for sy in (-1, 1):
    for top in (True, False):
        tube([at(x, sy, top) for x in XS], RR, 5)
for x in (0.08, 0.34, 0.56):
    tl, tr, bl, br = at(x, -1, True), at(x, 1, True), at(x, -1, False), at(x, 1, False)
    g = RR * 0.75                                     # петля охватывает прутья снаружи
    tl = tl + Vector((0, -g, g)); tr = tr + Vector((0, g, g)); bl = bl + Vector((0, -g, -g)); br = br + Vector((0, g, -g))
    bl.z, br.z = max(bl.z, HR), max(br.z, HR)
    c = min(0.04, (tl.z - bl.z) * 0.3)
    V = lambda p, dy, dz: p + Vector((0, dy, dz))
    tube([V(tl, c, 0), V(tr, -c, 0), V(tr, 0, -c), V(br, 0, c), V(br, -c, 0), V(bl, c, 0), V(bl, 0, c), V(tl, 0, -c)],
         HR, 4, closed=True)

# прутья ложатся на землю точно
low = min(v.co.z for v in bm.verts)
for v in bm.verts:
    if v.co.z < 0.015:
        v.co.z = 0.0 if v.co.x > -0.02 or v.co.z < 0.0 else v.co.z
hi = max(v.co.x for v in bm.verts)
for v in bm.verts:
    if v.co.x > 0:
        v.co.x *= 0.8 / hi
    v.co.z *= 1.0
top = max(v.co.z for v in list(jit.values()))
for v in jit.values():
    v.co.z *= 0.55 / top
print('CONCRETE tris', stone, 'low', round(low, 3))

me = bpy.data.meshes.new('Body')
bm.to_mesh(me); bm.free()
me.materials.append(mat)
old = body.data
body.matrix_world.identity()
body.data = me
bpy.data.meshes.remove(old)
hit = bpy.data.objects.new('hit', None)
bpy.context.scene.collection.objects.link(hit)
hit.parent = body.parent
hit.location = (-0.45, -0.4, 0.32)
N.save(KEY)

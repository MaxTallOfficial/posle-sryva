"""sawmill_2 — приёмка 2026-12-14. Модель развёрнута на 180° (мотор сзади). Из Tripo взяты и переставлены: крыша,
столбы с тумбами и подкосами, бетонные опоры, ролики, мотор с блоком. Построены заново: стол с прорезью (чистое
железо), диск с валом и шкивом (узел saw_disc), жёлтый кожух и его рычаг от задней кромки, шкив мотора, ремень одной
вертикальной петлёй (узел belt, своя бесшовная фактура, U вдоль ремня), провод в землю. Размер 4,2 × 2,7 × 3,0, верх
стола 1,0, стол 2,3; крыша от диска назад со скатом 3,0 → 2,4; стол 2,3 × 1,14. Перед = -Y.
art/source/lib/brun.sh art/source/tripo/sawmill_2_fix.py"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from split_kit import cut, take, cap, node, empty

KEY = 'sawmill_2'
S = N.load(KEY)
body = S['Body']; root = body.parent
body.data.transform(body.matrix_world); body.parent = None; body.matrix_world = Matrix()
body.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))
a_ = body.data.attributes.get('custom_normal')
if a_:
    body.data.attributes.remove(a_)
orig = body.data.materials[0]
root.name = KEY

bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
UVN = bm.loops.layers.uv.active.name
bpy.data.objects.remove(body)


def comps(b):
    seen = set()
    for f0 in b.faces:
        if f0 in seen:
            continue
        st, c = [f0], []; seen.add(f0)
        while st:
            f = st.pop(); c.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g); st.append(g)
        yield c


C = sorted(comps(bm), key=len, reverse=True)
big = C[:2]
top = max(big, key=lambda c: max(v.co.z for f in c for v in f.verts))
topset = set(top)
machine = set(big[0] if big[1] is top else big[1])
canopy = take(bm, lambda c, f: f in topset)
bm2 = take(bm, lambda c, f: f in machine)
bm.free()
mach = bm2


def box_of(b):
    return [(min(v.co[i] for v in b.verts), max(v.co[i] for v in b.verts)) for i in range(3)]


def join(dst, src, free=True):
    me = bpy.data.meshes.new('_j'); src.to_mesh(me); dst.from_mesh(me); bpy.data.meshes.remove(me)
    if free:
        src.free()


def move(b, fn):
    for v in b.verts:
        v.co = fn(v.co.copy())


# ---------------------------------------------------------------- навес
cut(canopy, (0, 0, 3.66), (0, 0, 1), lambda c: c.z > 3.5)
roof = take(canopy, lambda c, f: c.z > 3.66)
cap(roof, name='roof')      # верх балок не закрываю: он под крышей
for yy in (-0.92, 0.92):
    cut(canopy, (0, yy, 0), (0, 1, 0), lambda c: abs(c.y - yy) < 0.4 and c.z > 2.6 and abs(c.x) > 1.5)
side = take(canopy, lambda c, f: abs(c.y) < 0.92 and c.z > 2.6 and abs(c.x) > 1.5)     # боковые балки и подкосы
print('DROP side', len(side.faces)); side.free()
lay = canopy.loops.layers.uv.active
for sx in (-1, 1):
    for sy in (-1, 1):        # торцы обрезков боковых балок
        E = {e for e in canopy.edges if len(e.link_faces) == 1
             and all(abs(v.co.y - 0.92 * sy) < 0.004 and v.co.x * sx > 1.5 and v.co.z > 2.6 for v in e.verts)}
        if not E:
            continue
        uv = next(iter(E)).link_loops[0][lay].uv.copy()
        deg = {}
        for e in E:
            for v in e.verts:
                deg[v] = deg.get(v, 0) + 1
        ends = {v for v, n in deg.items() if n == 1}
        while ends:       # сверху сечение открыто (верх балки под крышей) — замыкаю цепочки
            v0 = ends.pop(); seen, st = {v0}, [v0]
            while st:
                v = st.pop()
                for g in v.link_edges:
                    w = g.other_vert(v)
                    if g in E and w not in seen:
                        seen.add(w); st.append(w)
            other = [v for v in seen if v in ends]
            if other:
                ends.discard(other[0])
                E.add(canopy.edges.get((v0, other[0])) or canopy.edges.new((v0, other[0])))
        g = bmesh.ops.triangle_fill(canopy, edges=list(E), use_beauty=True, use_dissolve=False)
        faces = [f for f in g['geom'] if isinstance(f, bmesh.types.BMFace)]
        for f in faces:
            f.normal_update()
            if f.normal.y * sy > 0:
                f.normal_flip()
            for l in f.loops:
                l[lay].uv = uv
        print('STUB', sx, sy, len(E), len(faces))
TF, TB = -1.34, -0.2                      # передняя и задняя кромка стола
RF = (TF + TB) / 2                        # передняя кромка крыши — над диском
SL = 0.6 / (1.35 - RF)


def roof_top(y):
    return 3.0 - SL * (y - RF)


(_, _), (ry0, ry1), (_, rz1) = box_of(roof)


def roof_map(c):
    y = RF + (c.y - ry0) / (ry1 - ry0) * (1.35 - RF)
    return Vector((c.x, y, roof_top(y) - (rz1 - c.z)))


move(roof, roof_map)


def zmap(z, off):
    if z <= 1.15:
        return z - 0.12
    if z >= 2.75:
        return z - off
    return 1.03 + (z - 1.15) / 1.6 * (2.75 - off - 1.03)


print('SPAN', sum(1 for f in canopy.faces if max(v.co.y for v in f.verts) - min(v.co.y for v in f.verts) > 0.8))
front = take(canopy, lambda c, f: c.y < 0)
back = canopy
for part, yc, ny in ((front, -1.07, -0.05), (back, 1.07, 1.10)):
    off = 3.66 - (roof_top(ny) - 0.15)
    move(part, lambda c: Vector((c.x, c.y + ny - yc, zmap(c.z, off))))
canopy = front
join(canopy, back); join(canopy, roof)

# ---------------------------------------------------------------- из машины: опоры, ролики, мотор
cut(mach, (0, 0, 1.14), (0, 0, 1), lambda c: abs(c.x) > 0.6 and 1.0 < c.z < 1.3)
for sx in (-1, 1):
    cut(mach, (sx * 1.45, 0, 0), (1, 0, 0), lambda c: c.x * sx > 1.3 and c.z > 1.0)
rollers = {sx: take(mach, lambda c, f: c.x * sx > 1.45 and c.z > 1.05) for sx in (-1, 1)}
supports = {sx: take(mach, lambda c, f: c.x * sx > 0.68 and c.z < 1.14) for sx in (-1, 1)}
cut(mach, (0, 0.215, 0), (0, 1, 0), lambda c: -0.6 < c.x < 0.3 and 0.1 < c.y < 0.35 and c.z < 0.95)
motor = take(mach, lambda c, f: -0.55 < c.x < 0.22 and c.y > 0.215 and c.z < 0.93)
mach.free()

parts = bmesh.new(); parts.loops.layers.uv.new(UVN)
for sx, b in supports.items():
    for z in (0.42, 0.9):
        cut(b, (0, 0, z), (0, 0, 1), lambda c: abs(c.z - z) < 0.3)
    mid = take(b, lambda c, f: 0.42 < c.z < 0.9); mid.free()
    up = take(b, lambda c, f: c.z >= 0.9)
    cap(b, name='sup_lo'); cap(up, name='sup_hi')
    move(up, lambda c: c - Vector((0, 0, 0.5)))
    join(b, up)
    (x0, x1), (y0, y1), (z0, z1) = box_of(b)
    move(b, lambda c: Vector((c.x - (x0 + x1) / 2 + sx * 0.905, (c.y - (y0 + y1) / 2) * (TB - TF - 0.08) / (y1 - y0) + RF, (c.z - z0) * 0.705 / (z1 - z0))))
    print('PART support', len(b.faces)); join(parts, b)
for sx, b in rollers.items():
    cap(b, name='roller')
    (x0, x1), (y0, y1), (z0, z1) = box_of(b)
    dx = sx * 1.14 - (x0 if sx > 0 else x1)
    move(b, lambda c: Vector((c.x + dx, (c.y - (y0 + y1) / 2) * (TB - TF - 0.08) / (y1 - y0) + RF, c.z + 1.0 - z1)))
    print('PART roller', len(b.faces)); join(parts, b)
cap(motor, name='motor')
(x0, x1), (y0, y1), (z0, z1) = box_of(motor)
move(motor, lambda c: c + Vector((0.14, -0.04 - y0, -z0)))
print('PART motor', len(motor.faces), [[round(v, 2) for v in p] for p in box_of(motor)]); join(parts, motor)


# ---------------------------------------------------------------- фактуры новых деталей
def image(name, arr):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :3] = np.clip(arr / 255, 0, 1)
    im.pixels.foreach_set(rgba.ravel()); im.pack()
    return im


rng = np.random.default_rng(7)


def blobs(h, w, n, amp):
    g = rng.uniform(-1, 1, (n + 1, n + 1))
    y, x = np.linspace(0, n - 1e-3, h), np.linspace(0, n - 1e-3, w)
    iy, ix = y.astype(int), x.astype(int); fy, fx = (y - iy)[:, None], (x - ix)[None, :]
    return amp * ((g[iy][:, ix] * (1 - fx) + g[iy][:, ix + 1] * fx) * (1 - fy) + (g[iy + 1][:, ix] * (1 - fx) + g[iy + 1][:, ix + 1] * fx) * fy)


def paint(base, streak=4, blot=9):
    a = blobs(256, 256, 6, blot) + blobs(256, 256, 24, blot * 0.5) + rng.normal(0, 2, (256, 256)) + np.repeat(rng.normal(0, streak, (256, 1)), 256, 1)
    return np.array(base, float)[None, None, :] + a[..., None]


yy, xx = np.mgrid[0:256, 0:256]
r = np.hypot(xx - 127.5, yy - 127.5) / 127.5; th = np.arctan2(yy - 127.5, xx - 127.5)
ring = rng.normal(0, 6, 200)[np.clip((r * 120).astype(int), 0, 199)]
disc = np.array((150, 143, 136), float)[None, None, :] + (ring + 26 * np.cos(th - 0.9) ** 8 + rng.normal(0, 1.5, r.shape))[..., None]
disc[r < 0.2] = (112, 103, 95); disc[(r > 0.185) & (r < 0.215)] = (70, 62, 55); disc[r < 0.06] = (80, 72, 64)
atlas = np.zeros((512, 512, 3))
atlas[256:, :256] = paint((150, 129, 111))          # железо стола
atlas[256:, 256:] = paint((96, 82, 70), 3, 7)       # тёмное железо
atlas[:256, :256] = paint((216, 148, 42), 2, 10)    # жёлтая краска
atlas[:256, 256:] = disc
for _ in range(9):                                  # сколы на жёлтом
    cy, cx = rng.integers(20, 236, 2)
    m = np.hypot((yy - cy) / 1.0, (xx - cx) / 1.7) < rng.integers(3, 8)
    atlas[:256, :256][m] = (176, 124, 62)
QUAD = dict(iron=(0, 0.5), dark=(0.5, 0.5), yellow=(0, 0), disc=(0.5, 0))

v_, u_ = np.mgrid[0:64, 0:128] / np.array([64, 128])[:, None, None]
belt_px = np.array((56, 49, 44), float)[None, None, :] + (rng.normal(0, 4, u_.shape))[..., None]
belt_px[(u_ > 0.42) & (u_ < 0.55)] -= 18
belt_px[(u_ > 0.55) & (u_ < 0.6)] += 22
belt_px[(v_ < 0.14) | (v_ > 0.86)] += 18


def material(name, img, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    nt.nodes.active = t
    return m


detail = material('saw_detail', image('saw_detail', atlas), 0.6, 0.15)
rubber = material('saw_belt', image('saw_belt', belt_px), 0.85, 0.0)


# ---------------------------------------------------------------- построение
def new():
    b = bmesh.new(); b.loops.layers.uv.new(UVN)
    return b


def uv_planar(b, quad, mi):
    lay = b.loops.layers.uv.active
    u0, v0 = QUAD[quad]
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    b.normal_update()
    for f in b.faces:
        f.material_index = mi
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        i, j = [(1, 2), (0, 2), (0, 1)][ax]
        P = [l.vert.co for l in f.loops]
        lo = (min(p[i] for p in P), min(p[j] for p in P))
        ext = (max(p[i] for p in P) - lo[0], max(p[j] for p in P) - lo[1])
        k = 0.42 / max(max(ext), 0.45)
        sh = ((f.calc_center_median().x * 0.37) % 0.04, (f.calc_center_median().z * 0.53 + f.calc_center_median().y * 0.29) % 0.04)
        for l in f.loops:
            l[lay].uv = (u0 + 0.02 + (l.vert.co[i] - lo[0]) * k + sh[0], v0 + 0.02 + (l.vert.co[j] - lo[1]) * k + sh[1])


def box(dst, x, y, z, quad='iron', bev=0.012, mi=1):
    b = new()
    g = bmesh.ops.create_cube(b, size=1)
    bmesh.ops.scale(b, vec=(x[1] - x[0], y[1] - y[0], z[1] - z[0]), verts=b.verts)
    bmesh.ops.translate(b, vec=(sum(x) / 2, sum(y) / 2, sum(z) / 2), verts=b.verts)
    if bev:
        bmesh.ops.bevel(b, geom=b.edges[:], offset=bev, segments=1, affect='EDGES', profile=0.5)
    uv_planar(b, quad, mi); join(dst, b)


def cyl(dst, a, c, rad, quad='dark', segs=14, mi=1):
    a, c = Vector(a), Vector(c); d = c - a
    b = new()
    bmesh.ops.create_cone(b, cap_ends=True, segments=segs, radius1=rad, radius2=rad, depth=d.length,
                          matrix=Matrix.Translation((a + c) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    uv_planar(b, quad, mi); join(dst, b)


def prism(dst, pts, y0, y1, quad, mi=1, uvfn=None):
    """многоугольник в плоскости XZ, выдавленный по Y"""
    b = new()
    A = [b.verts.new((x, y0, z)) for x, z in pts]; B = [b.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    b.faces.new(A); b.faces.new(B[::-1])
    for i in range(n):
        j = (i + 1) % n
        b.faces.new((A[j], A[i], B[i], B[j]))
    uv_planar(b, quad, mi)
    if uvfn:
        lay = b.loops.layers.uv.active
        for f in b.faces:
            if abs(f.normal.y) > 0.9:
                for l in f.loops:
                    l[lay].uv = uvfn(l.vert.co)
    join(dst, b)


def arc(dst, cz, r0, r1, a0, a1, y0, y1, quad, n=12):
    """дуга кольца в XZ как ряд выпуклых кусков"""
    b = new()
    ring = []
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        ring.append([b.verts.new((rr * math.cos(a), yy_, cz + rr * math.sin(a))) for rr, yy_ in ((r0, y0), (r1, y0), (r1, y1), (r0, y1))])
    for k in range(n):
        for i in range(4):
            j = (i + 1) % 4
            b.faces.new((ring[k][i], ring[k][j], ring[k + 1][j], ring[k + 1][i]))
    b.faces.new(ring[0]); b.faces.new(ring[-1][::-1])
    uv_planar(b, quad, 1)
    lay = b.loops.layers.uv.active; u0, v0 = QUAD[quad]
    for f in b.faces:
        for l in f.loops:
            c = l.vert.co
            l[lay].uv = (u0 + 0.25 + c.x * 0.36, v0 + 0.08 + (c.z - cz) * 0.6)
    join(dst, b)


YB, ZD, RD = RF, 0.92, 0.46          # плоскость диска, высота вала, радиус диска
static = new()
# стол: верх из четырёх плит вокруг прорези, рама под кромками
box(static, (-1.15, 1.15), (TF, YB - 0.04), (0.88, 1.0))
box(static, (-1.15, 1.15), (YB + 0.04, -0.2), (0.88, 1.0))
for sx in (-1, 1):
    box(static, tuple(sorted((sx * 0.52, sx * 1.15))), (YB - 0.042, YB + 0.042), (0.88, 0.997), bev=0.004)
    box(static, tuple(sorted((sx * 1.04, sx * 1.13))), (TF + 0.1, -0.3), (0.70, 0.89), 'dark')
    for y in (TF + 0.08, -0.28):
        cyl(static, (sx * 1.07, y, 0.99), (sx * 1.07, y, 1.012), 0.022, segs=8)
box(static, (-1.13, 1.13), (TF + 0.02, TF + 0.1), (0.70, 0.89), 'dark')
box(static, (-1.13, 1.13), (-0.30, -0.22), (0.70, 0.89), 'dark')
for x in (-0.98, -0.7, 0.7, 0.98):
    cyl(static, (x, TF + 0.022, 0.80), (x, TF - 0.002, 0.80), 0.024, 'iron', 8)
box(static, (-0.075, 0.075), (-0.22, -0.13), (0.84, 0.995), 'dark')            # подшипник вала
# кожух: две щёки, обод, болты; рычаг от задней кромки
for y in (YB - 0.055, YB + 0.043):
    arc(static, ZD, 0.385, 0.515, 24, 156, y, y + 0.012, 'yellow')
arc(static, ZD, 0.50, 0.53, 24, 156, YB - 0.06, YB + 0.06, 'yellow')
for a in (36, 90, 144):
    x, z = 0.45 * math.cos(math.radians(a)), ZD + 0.45 * math.sin(math.radians(a))
    cyl(static, (x, YB - 0.054, z), (x, YB - 0.072, z), 0.02, 'iron', 8)
box(static, (-0.05, 0.05), (-0.235, -0.165), (0.70, 1.56), 'dark')
box(static, (-0.04, 0.04), (YB - 0.04, -0.165), (1.50, 1.57), 'dark')
box(static, (-0.035, 0.035), (YB - 0.035, YB + 0.035), (1.43, 1.51), 'dark', 0.006)
cyl(static, (-0.055, -0.20, 1.535), (0.055, -0.20, 1.535), 0.02, 'iron', 10)
cyl(static, (0, -0.20, 1.34), (0, -0.40, 1.52), 0.022, 'dark', 8)


def pulley(dst, z, rad, y=-0.085):
    cyl(dst, (0, y - 0.03, z), (0, y + 0.03, z), rad, 'dark', 20)
    for s in (-1, 1):
        cyl(dst, (0, y + s * 0.028, z), (0, y + s * 0.038, z), rad + 0.028, 'dark', 20)
    cyl(dst, (0, y - 0.052, z), (0, y + 0.05, z), 0.035, 'iron', 10)


mz = 0.48
pulley(static, mz, 0.14)
cyl(static, (0, -0.085, mz), (0, 0.03, mz), 0.03, 'iron', 10)
# провод от мотора в землю за площадкой
path = [(-0.2, 0.3, 0.42), (-0.36, 0.36, 0.3), (-0.45, 0.55, 0.05), (-0.52, 0.85, 0.022), (-0.5, 1.33, 0.022)]
for a, b_ in zip(path[:-1], path[1:]):
    cyl(static, a, b_, 0.02, 'dark', 6)

# диск с валом и шкивом
disc_bm = new()
pts = []
NT = 30
for i in range(NT):
    a = 2 * math.pi * i / NT
    for da, rr in ((0.0, RD - 0.05), (0.72, RD), (0.82, RD - 0.012)):
        aa = a + da * 2 * math.pi / NT
        pts.append((rr * math.cos(aa), ZD + rr * math.sin(aa)))
u0, v0 = QUAD['disc']
prism(disc_bm, pts, YB - 0.009, YB + 0.009, 'disc', uvfn=lambda c: (u0 + 0.25 + c.x / RD * 0.247, v0 + 0.25 + (c.z - ZD) / RD * 0.247))
cyl(disc_bm, (0, YB - 0.035, ZD), (0, YB + 0.035, ZD), 0.07, 'dark', 14)
cyl(disc_bm, (0, YB - 0.052, ZD), (0, YB - 0.035, ZD), 0.035, 'iron', 6)
cyl(disc_bm, (0, YB, ZD), (0, -0.09, ZD), 0.028, 'iron', 10)
pulley(disc_bm, ZD, 0.12)


# ремень: петля вокруг двух шкивов, U — по длине
def belt_mesh():
    b = bmesh.new(); lay = b.loops.layers.uv.new(UVN)
    r1, r2, d, t, y0, y1 = 0.12, 0.14, ZD - mz, 0.016, -0.11, -0.06
    beta = math.asin((r1 - r2) / d)
    samples = [(ZD, r1, -beta + (math.pi + 2 * beta) * k / 14) for k in range(15)]
    samples += [(mz, r2, math.pi + beta + (math.pi - 2 * beta) * k / 14) for k in range(15)]
    samples.append(samples[0])
    mid = [Vector(((r + t / 2) * math.cos(a), 0, cz + (r + t / 2) * math.sin(a))) for cz, r, a in samples]
    s = [0]
    for p, q_ in zip(mid[:-1], mid[1:]):
        s.append(s[-1] + (q_ - p).length)
    n = round(s[-1] / 0.14)
    u = [v * n / s[-1] for v in s]
    R = []
    for cz, r, a in samples[:-1]:
        R.append([b.verts.new((rr * math.cos(a), y, cz + rr * math.sin(a))) for rr, y in ((r, y0), (r + t, y0), (r + t, y1), (r, y1))])
    for k in range(len(samples) - 1):
        A, B = R[k], R[(k + 1) % len(R)]
        for i, (va, vb) in enumerate(((0.0, 0.12), (0.0, 1.0), (0.88, 1.0), (1.0, 0.0))):
            j = (i + 1) % 4
            f = b.faces.new((A[i], A[j], B[j], B[i]))
            for l, uv in zip(f.loops, ((u[k], va), (u[k], vb), (u[k + 1], vb), (u[k + 1], va))):
                l[lay].uv = uv
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    print('BELT repeats', n, 'length', round(s[-1], 3))
    return b


belt = belt_mesh()


# ---------------------------------------------------------------- сборка узлов
def tri(b):
    return sum(len(f.verts) - 2 for f in b.faces)


fixed = tri(parts) + tri(static) + tri(disc_bm) + tri(belt)
budget = 14800 - fixed      # станок: до 15к и 4K
print('TRIS fixed', fixed, 'canopy', tri(canopy))
me = bpy.data.meshes.new('_c'); canopy.to_mesh(me); me.materials.append(orig)
tmp = bpy.data.objects.new('_c', me); bpy.context.scene.collection.objects.link(tmp)
if tri(canopy) > budget:
    mod = tmp.modifiers.new('d', 'DECIMATE'); mod.ratio = budget / tri(canopy)
    bpy.context.view_layer.objects.active = tmp
    bpy.ops.object.modifier_apply(modifier=mod.name)
canopy.free()
full = new(); full.from_mesh(tmp.data); bpy.data.objects.remove(tmp)
join(full, parts); join(full, static)


def smooth(o, deg=38):
    b = bmesh.new(); b.from_mesh(o.data)
    for f in b.faces:
        f.smooth = True
    for e in b.edges:
        e.smooth = len(e.link_faces) != 2 or e.calc_face_angle(0) < math.radians(deg)
    b.to_mesh(o.data); b.free()


def make(bm_, name, mats, pivot):
    me = bpy.data.meshes.new(name)
    for m in mats:
        me.materials.append(m)
    bmesh.ops.translate(bm_, vec=-Vector(pivot), verts=bm_.verts)
    bm_.to_mesh(me); bm_.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.parent = root; o.location = pivot
    smooth(o)
    return o


make(full, 'Body', [orig, detail], (0, 0, 0))
for f in disc_bm.faces:
    f.material_index = 0
make(disc_bm, 'saw_disc', [detail], (0, YB, ZD))
make(belt, 'belt', [rubber], (0, -0.085, (ZD + mz) / 2))
for name, p in (('log_feed', (-0.75, YB, 1.0)), ('use', (0, -1.75, 0)), ('bubble', (0, -0.3, 3.4)), ('ready', (0.55, YB, 1.75)),
                ('log_in', (-1.75, YB, 1.0)), ('out_stack', (1.55, -1.25, 0.0)), ('fx_sawdust', (-0.35, YB, 1.03))):
    empty(name, root, p)

bpy.context.view_layer.update()
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('REPORT', KEY, 'SIZE', [round(max(p[i] for p in P) - min(p[i] for p in P), 3) for i in range(3)],
      'LO', [round(min(p[i] for p in P), 3) for i in range(3)], 'TRIS', sum(map(N.tris, ms)), {o.name: N.tris(o) for o in ms})
bpy.ops.export_scene.gltf(filepath=f'{N.ROOT}/export/{KEY}.glb', export_format='GLB', export_yup=True,
                          export_image_format='JPEG', export_image_quality=90)

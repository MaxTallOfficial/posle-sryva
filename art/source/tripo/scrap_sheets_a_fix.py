"""scrap_sheets_a (приёмка 2026-12-12), построено с нуля: два гофролиста внизу с нахлёстом, два смятых поперёк них
с поднятыми задними углами, верхний перегнут через передний край до земли, сверху водосток с изгибом 20°.
Лист 0,75×1,0 м, 10 волн (шаг 0,075, глубина 0,035), толщина 0,004; 1,3×1,05×0,6. Цвета с concept.png.
brun.sh scrap_sheets_a_fix.py IN OUT"""
import os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from scrap_kit import *
from mathutils.bvhtree import BVHTree
import bmesh

out = scene('scrap_sheets_a')
I = 'scrap_sheets_a'
WIDTH, LEN, PITCH, DEPTH, THICK = 0.75, 1.0, 0.075, 0.035, 0.004

# ---------- краски с картинки ----------
c = concept(I)[..., :3]
c = c[::4, ::4].reshape(-1, 3)
hi, lo = c.max(1), c.min(1)
sat = (hi - lo) / np.maximum(hi, 1e-3)
BASE = np.median(c[(sat < 0.14) & (hi > 0.66) & (hi < 0.80) | (sat > 0.04) & (sat < 0.14) & (hi > 0.80)], 0) * np.array((1.08, 1.04, 0.97))
RUST = np.median(c[(sat > 0.45) & (hi > 0.35) & (c[:, 0] > c[:, 2])], 0) * np.array((1.1, 1.02, 0.9))
print('OPEN colors', [round(float(v), 2) for v in BASE], [round(float(v), 2) for v in RUST])


def noise(rng, n, cells):
    g = rng.random((cells + 1, cells + 1))
    t = np.linspace(0, cells, n, endpoint=False)
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    a = g[i][:, i] * (1 - f)[None] + g[i][:, i + 1] * f[None]
    b = g[i + 1][:, i] * (1 - f)[None] + g[i + 1][:, i + 1] * f[None]
    return a * (1 - f)[:, None] + b * f[:, None]


def paint(name, seed, size=512, base=BASE, spots=True, waves=10):
    """Выгоревший серый, пятна старой краски, ржавчина по кромкам. u — поперёк волны, v — вдоль листа."""
    rng = np.random.default_rng(seed)
    v, u = np.mgrid[0:size, 0:size] / size
    n1, n2, n3 = noise(rng, size, 5), noise(rng, size, 17), noise(rng, size, 53)
    col = base * (1 + (n1 - 0.5) * 0.12 + (n3 - 0.5) * 0.08)[..., None]
    streak = noise(rng, size, 60)[size // 2]
    col *= (1 + (streak - 0.5) * 0.10)[None, :, None]
    if spots:
        for tone in ((0.62, 0.67, 0.67), (0.74, 0.68, 0.56), (0.66, 0.69, 0.66)):
            m = (noise(rng, size, 4) * 0.7 + noise(rng, size, 19) * 0.3) > 0.70
            col[m] = col[m] * 0.5 + np.array(tone) * 0.5
    if waves:                                                    # впадины чуть темнее, как на картинке
        phase = (u * waves) % 1
        col *= np.where((phase > 0.45) & (phase < 0.85), 0.93, np.where(phase < 0.3, 1.02, 0.97))[..., None]
    edge = np.minimum(np.minimum(u * WIDTH, (1 - u) * WIDTH), np.minimum(v * LEN, (1 - v) * LEN))
    reach = 0.002 + 0.065 * np.clip(n2 * 1.8 - 0.65, 0, 1) + 0.018 * n3
    rusty = (edge < reach) | ((n1 * 0.6 + n2 * 0.4) > 0.765)
    tone = RUST * (1 + (n3 - 0.5) * 0.5 + (n2 - 0.5) * 0.25)[..., None]
    halo = (edge < reach + 0.014) & ~rusty
    col[halo] = col[halo] * 0.55 + tone[halo] * 0.45
    col[rusty] = tone[rusty]
    px = np.ones((size, size, 4), np.float32)
    px[..., :3] = np.clip(col, 0, 1)
    return image_mat(f'{I}_{name}', px, (1, 1), rough=0.7)


skins = [paint(f'sheet{i}', 21 + i) for i in range(3)]


# ---------- лист ----------
def profile():
    """Точки поперёк листа: (расстояние, высота волны) — трапеция, 4 точки на волну."""
    pts = []
    for k in range(10):
        for ph, h in ((0.0, 0.5), (0.3, 0.5), (0.5, -0.5), (0.8, -0.5)):
            pts.append(((k + ph) * PITCH, h * DEPTH))
    pts.append((10 * PITCH, 0.5 * DEPTH))
    return pts


def sheet(name, surface, rows, material, jag=0.0, seed=1):
    """surface(s поперёк 0..0,75, t вдоль 0..1, волна) → точка. Верх + кромка толщиной 4 мм (материал двусторонний)."""
    g = random.Random(seed)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    prof = profile()
    V, UV = [], []
    for j, t in enumerate(rows):
        row, uvr = [], []
        for i, (s, h) in enumerate(prof):
            tt = t
            if j in (0, len(rows) - 1) and jag:
                tt = t + (g.uniform(0, jag) if j == 0 else -g.uniform(0, jag))
            row.append(bm.verts.new(surface(s, tt, h)))
            uvr.append((s / WIDTH, t))
        V.append(row)
        UV.append(uvr)
    nj, ni = len(V), len(V[0])
    for j in range(nj - 1):
        for i in range(ni - 1):
            keys = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
            f = bm.faces.new([V[a][b] for a, b in keys])
            for lp, (a, b) in zip(f.loops, keys):
                lp[uvl].uv = UV[a][b]
    bm.normal_update()
    ring = ([(0, i) for i in range(ni)] + [(j, ni - 1) for j in range(1, nj)]
            + [(nj - 1, i) for i in range(ni - 2, -1, -1)] + [(j, 0) for j in range(nj - 2, 0, -1)])
    low = {k: bm.verts.new(V[k[0]][k[1]].co - V[k[0]][k[1]].normal * THICK) for k in ring}
    for n, a in enumerate(ring):
        b = ring[(n + 1) % len(ring)]
        f = bm.faces.new((V[a[0]][a[1]], low[a], low[b], V[b[0]][b[1]]))
        for lp in f.loops:
            lp[uvl].uv = (0.004, 0.5)                            # кромка — ржавая
    bm.normal_update()
    return obj(name, bm, [material])


def rot_z(p, c, deg):
    return Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Translation(-c) @ p


def lift(p, a, b, deg):
    """Загиб угла: всё по дальнюю сторону линии a→b (в плане) поворачивается вверх на deg вокруг неё."""
    a3, b3 = Vector((a[0], a[1], p.z)), Vector((b[0], b[1], p.z))
    d = (b3 - a3).normalized()
    side = d.x * (p.y - a[1]) - d.y * (p.x - a[0])
    if side <= 0:
        return p
    k = min(1.0, side / 0.08)                                    # мягкий сгиб
    return a3 + Matrix.Rotation(math.radians(deg * k), 4, d) @ (p - a3)


def lerp_path(pts, t):
    """Ломаная pts, t — доля длины."""
    P = [Vector(p) for p in pts]
    L = [(P[i + 1] - P[i]).length for i in range(len(P) - 1)]
    d = t * sum(L)
    for i, l in enumerate(L):
        if d <= l or i == len(L) - 1:
            return P[i].lerp(P[i + 1], d / l)
        d -= l


parts = []
# нижние два: волна слева направо, нахлёст
for n, (x0, z0, z1, yaw, dy) in enumerate(((-0.65, 0.022, 0.026, 1.5, 0.0), (-0.20, 0.072, 0.024, -2.5, -0.012))):
    cx = x0 + WIDTH / 2

    def surf(s, t, h, x0=x0, z0=z0, z1=z1, yaw=yaw, cx=cx, dy=dy):
        x = x0 + s
        z = z0 + (z1 - z0) * s / WIDTH + h
        return rot_z(Vector((x, -0.46 + dy + t * LEN, z)), Vector((cx, 0.04, 0)), yaw)
    parts.append(sheet(f'low{n}', surf, [0.0, 1.0], skins[n], jag=0.025, seed=3 + n))


def mid_left(s, t, h):
    x = -0.63 + t * 0.95
    y = -0.33 + s
    z = float(np.interp(x, (-0.63, -0.42, -0.08, 0.32), (0.062, 0.17, 0.375, 0.29))) + h
    z += 0.05 * (s / WIDTH - 0.5)
    z = max(0.05 + h, z - 0.19 * abs(2 * s / WIDTH - 1) ** 2.2)          # края провисают до нижних листов
    p = lift(Vector((x, y, z)), (-0.66, 0.10), (-0.30, 0.44), 36)
    return rot_z(p, Vector((-0.15, 0.05, 0)), 6)


def mid_right(s, t, h):
    x = -0.34 + t * 0.90
    y = -0.38 + s
    z = float(np.interp(x, (-0.34, -0.05, 0.25, 0.56), (0.30, 0.45, 0.29, 0.07))) + h
    z -= 0.06 * (s / WIDTH - 0.5)
    z = max(0.06 + h, z - 0.20 * abs(2 * s / WIDTH - 1) ** 2.2)
    p = lift(Vector((x, y, z)), (0.22, 0.40), (0.56, 0.06), 33)
    return rot_z(p, Vector((0.1, 0.0, 0)), -7)


parts.append(sheet('mid_l', mid_left, [0, 0.22, 0.55, 0.8, 1], skins[2], jag=0.02, seed=7))
parts.append(sheet('mid_r', mid_right, [0, 0.33, 0.66, 0.85, 1], skins[0], jag=0.02, seed=9))

# верхний: лежит на смятых (без пустой арки под ним) и перегнут через передний край до земли
def top_sheet(s, t, h):
    x = -0.45 + s
    crest = float(np.interp(x, (-0.45, -0.22, -0.05, 0.12, 0.30), (0.25, 0.47, 0.505, 0.43, 0.385)))
    over = lambda y: crest - (0.17 * (abs(y - 0.02) / 0.34) ** 2 if y > 0.02 else 0.11 * (abs(y - 0.02) / 0.42) ** 2.2)
    pts = [(0, y, over(y)) for y in (0.34, 0.18, 0.02, -0.14, -0.30, -0.40)]
    pts += [(0, -0.47, over(-0.40) * 0.68), (0, -0.505, 0.012)]
    p = lerp_path(pts, t)
    d = (lerp_path(pts, min(1, t + 0.03)) - lerp_path(pts, max(0, t - 0.03))).normalized()
    nrm = d.cross(Vector((1, 0, 0))).normalized()
    if nrm.dot(Vector((0, -0.6, 0.8))) < 0:
        nrm = -nrm
    q = p + nrm * h + Vector((x, 0, 0))
    q.z = max(q.z, 0.004)
    return rot_z(q, Vector((-0.07, -0.3, 0)), -4)


parts.append(sheet('top', top_sheet, [0, 0.13, 0.27, 0.41, 0.55, 0.66, 0.73, 0.86, 1], skins[1], jag=0.012, seed=11))


# ---------- водосток: полутруба, изгиб 20° посередине, открытый конец за правым краем ----------
def support(xy, r):
    bpy.context.view_layer.update()
    trees = []
    for o in parts:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        trees.append(BVHTree.FromBMesh(bm))
        bm.free()
    best = 0.0
    for dx in (-r, 0, r):
        for dy in (-r, 0, r):
            for t in trees:
                hit = t.ray_cast(Vector((xy[0] + dx, xy[1] + dy, 2)), Vector((0, 0, -1)))[0]
                if hit:
                    best = max(best, hit.z - (0.0 if abs(dy) < r / 2 else 0.035))
    return best


R = 0.075
mid = Vector((0.16, 0.02, 0))
a1, a2 = math.radians(-6), math.radians(-26)                     # изгиб 20° в плане
left = mid - Vector((math.cos(a1), math.sin(a1), 0)) * 0.49
right = mid + Vector((math.cos(a2), math.sin(a2), 0)) * 0.545
right.x = 0.65
need = lambda p: support((p.x, p.y), R * 0.3) + R + 0.006
mid.z = need(mid)
# каждая прямая половина опускается, пока не ляжет на лист под ней
for end in (left, right):
    end.z = max((need(end.lerp(mid, t)) - mid.z * t) / (1 - t) for t in (0.0, 0.15, 0.3, 0.45, 0.6, 0.72, 0.84))
    end.z = min(end.z, mid.z + 0.02)
print('OPEN gutter z', [round(v, 3) for v in (left.z, mid.z, right.z)])
metal = paint('gutter', 5, size=256, base=BASE * np.array((0.80, 0.76, 0.72)), spots=False, waves=0)


def gutter(path, r=R, t=0.008, n=7):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    rings = []
    for i, p in enumerate(path):
        d = ((path[min(i + 1, len(path) - 1)] - path[i]).normalized() if i < len(path) - 1 else Vector()) \
            + ((path[i] - path[i - 1]).normalized() if i else Vector())
        d.normalize()
        side = Vector((0, 0, 1)).cross(d).normalized()
        up = d.cross(side).normalized()
        ang = [math.radians(180 + 185 * k / (n - 1) - 2.5) for k in range(n)]
        o_ = [bm.verts.new(p + side * math.cos(a) * r + up * math.sin(a) * r) for a in ang]
        i_ = [bm.verts.new(p + side * math.cos(a) * (r - t) + up * math.sin(a) * (r - t)) for a in ang]
        rings.append(o_ + i_[::-1])
    m = len(rings[0])
    run = 0.0
    for i in range(len(path) - 1):
        L = (path[i + 1] - path[i]).length
        for k in range(m):
            j = (k + 1) % m
            f = bm.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]))
            for lp, uv in zip(f.loops, ((k, run), (j if j else m, run), (j if j else m, run + L), (k, run + L))):
                lp[uvl].uv = (0.1 + 0.8 * uv[0] / m, 0.05 + 0.9 * uv[1] / 1.1)
        run += L
    for ring in (rings[0], rings[-1]):
        for k in range(n - 1):
            f = bm.faces.new((ring[k], ring[k + 1], ring[m - 2 - k], ring[m - 1 - k]))
            for lp in f.loops:
                lp[uvl].uv = (0.02, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj('gutter', bm, [metal])


ql, qr = left.lerp(mid, 0.93), mid.lerp(right, 0.07)
parts.append(gutter([left, ql, qr, right]))
parts.append(gutter([mid.lerp(left, 0.07), mid, mid.lerp(right, 0.07)], r=R + 0.007, t=0.012))   # стык колена

o = assemble(parts)
co = coords(o)
mn, mx = co.min(0), co.max(0)
print('OPEN raw', [round(float(v), 3) for v in mx - mn], 'low', round(float(mn[2]), 3))
S = Matrix.Diagonal((1.3 / (mx[0] - mn[0]), 1.05 / (mx[1] - mn[1]), 0.6 / (mx[2] - mn[2]), 1))
S = S @ Matrix.Translation((-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -mn[2]))
o.data.transform(S)
point('hit', tuple(S @ rot_z(Vector((-0.07, -0.44, 0.37)), Vector((-0.07, -0.3, 0)), -4)))
export(out)

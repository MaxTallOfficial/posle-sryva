"""Общие куски пачки 1 (20 моделей мира и построек, скрипты <id>_fix.py).

Два пути:
- построить заново по размерам записи (objects/*.json), фактура — вырезки из concept.png (класс Model + Tex);
- подправить сетку Tripo (tripo(): выпрямить стороны по плоскостям, привести к размеру, вырезать узлы).
Вход сетки всегда art/concept/tripo/<id>/<id>.glb (выход finish.py, не меняется), выход — art/export/<id>.glb.
Запуск: art/source/lib/brun.sh art/source/tripo/<id>_fix.py
Оси: перед — −Y, право — +X, верх — Z; начало — центр низа.
"""
import bpy, bmesh, math, os, sys, tempfile
import numpy as np
from mathutils import Matrix, Vector

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from fix13_kit import start, concept_px, quad, finish13, bounds, warp, pw, ART
from fix56_build import atlas, new_bm, uv_box, lathe
from fix56_kit import empty
from fix_kit import uvr, tex_mat, tube, cbox, box as _box
from split_kit import node, take, cut, cap


# --- фактура ----------------------------------------------------------------------------------------------------------
class Tex:
    """атлас из кусков concept.png: img / compose / solid, затем build() → (материал, прямоугольники)"""

    def __init__(self, ident):
        self.ident = ident
        self.C = concept_px(ident)
        self.items = []

    def patch(self, q, w, h, k=1.0, nx=1, ny=1):
        """вырезка четырёхугольника q [TL, TR, BR, BL] в w×h; nx, ny > 1 — зеркальная плитка"""
        tw, th = max(w // nx, 1), max(h // ny, 1)
        t = quad(self.C, q, tw, th) * np.array(k, np.float32)
        row = np.concatenate([t if i % 2 == 0 else t[:, ::-1] for i in range(nx)], axis=1)
        out = np.concatenate([row if j % 2 == 0 else row[::-1] for j in range(ny)], axis=0)
        ys = np.linspace(0, out.shape[0] - 1, h).astype(int)
        xs = np.linspace(0, out.shape[1] - 1, w).astype(int)
        return np.clip(out[ys][:, xs], 0, 1)

    def add(self, name, w, h, arr):
        self.items.append((name, w, h, arr))

    def img(self, name, w, h, q, k=1.0, nx=1, ny=1):
        self.add(name, w, h, self.patch(q, w, h, k, nx, ny))

    def mean(self, q):
        return quad(self.C, q, 32, 32).reshape(-1, 3).mean(0)

    def solid(self, name, rgb, noise=0.05, w=128, h=128, cells=12, seed=1):
        """ровный цвет крупными пятнами"""
        rng = np.random.default_rng(seed)
        g = rng.uniform(-1, 1, (cells + 1, cells + 1))
        ys, xs = np.linspace(0, cells - 1e-3, h), np.linspace(0, cells - 1e-3, w)
        iy, ix = ys.astype(int), xs.astype(int)
        fy, fx = (ys - iy)[:, None], (xs - ix)[None, :]
        n = (g[iy][:, ix] * (1 - fx) + g[iy][:, ix + 1] * fx) * (1 - fy) + (g[iy + 1][:, ix] * (1 - fx) + g[iy + 1][:, ix + 1] * fx) * fy
        self.add(name, w, h, np.clip(np.array(rgb, np.float32) + n[..., None] * noise, 0, 1).astype(np.float32))

    def build(self, rough=0.75, width=2048):
        x = y = row = 0
        place = []
        for name, w, h, arr in sorted(self.items, key=lambda i: -i[2]):
            if x + w > width:
                x, y, row = 0, y + row, 0
            place.append((name, (x, y, x + w, y + h), arr))
            x += w
            row = max(row, h)
        height = next(p for p in (256, 512, 1024, 2048, 4096) if p >= y + row)
        painted = {n: (r, (lambda a: (lambda w, h: a))(a)) for n, r, a in place}
        mat, R = atlas(self.ident, (width, height), {}, painted=painted, rough=rough, name=f'{self.ident}_new')
        tex = next(n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage')
        im = tex.image
        im.pixels[0]
        path = os.path.join(tempfile.mkdtemp(), f'{self.ident}_new.jpg')
        sc = bpy.context.scene
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 90
        sc.view_settings.view_transform = 'Standard'
        im.save_render(path, scene=sc)
        tex.image = bpy.data.images.load(path)
        bpy.data.images.remove(im)
        return mat, R


# --- детали (каждая — отдельный bmesh) ---------------------------------------------------------------------------------
def fixn(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    return bm


def box(lo, hi, ch=0.0, seg=1):
    bm = new_bm()
    _box(bm, lo, hi)
    if ch:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=ch, segments=seg, affect='EDGES', profile=0.5, clamp_overlap=True)
    return fixn(bm)


def rod(path, r, sides=10, r_end=None):
    bm = new_bm()
    n = len(path)
    tube(bm, [Vector(p) for p in path], r, sides, True,
         None if r_end is None else (lambda i: r + (r_end - r) * i / (n - 1)))
    return fixn(bm)


def sweep(path, profile, up=(0, 0, 1), caps=True, scale=None):
    """профиль [(вбок, вверх)] по пути; вбок = касательная × up; scale(i) — (по вбок, по вверх) сечения"""
    bm = new_bm()
    P = [Vector(p) for p in path]
    rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        a = d.cross(Vector(up(i) if callable(up) else up)).normalized()
        b = a.cross(d).normalized()
        ka, kb = scale(i) if scale else (1, 1)
        rings.append([bm.verts.new(p + a * u * ka + b * v * kb) for u, v in profile])
    n = len(profile)
    for i in range(len(rings) - 1):
        for k in range(n):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k]))
    if caps:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return fixn(bm)


def prism(pts, axis, a0, a1, ch=0.0):
    """призма: контур pts по двум другим осям (по порядку), толщина a0..a1 вдоль axis"""
    bm = new_bm()
    o = [i for i in range(3) if i != axis]

    def V(p, a):
        c = [0.0, 0.0, 0.0]
        c[axis] = a
        c[o[0]], c[o[1]] = p
        return bm.verts.new(c)
    A = [V(p, a0) for p in pts]
    B = [V(p, a1) for p in pts]
    n = len(pts)
    for i in range(n):
        bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(list(reversed(A)))
    bm.faces.new(B)
    fixn(bm)
    if ch:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=ch, segments=1, affect='EDGES', profile=0.5, clamp_overlap=True)
    return fixn(bm)


def sheet(grid, flip=False):
    """лист по сетке точек grid[i][j] (i — вдоль, j — поперёк)"""
    bm = new_bm()
    V = [[bm.verts.new(p) if p is not None else None for p in row] for row in grid]
    for i in range(len(V) - 1):
        for j in range(len(V[i]) - 1):
            q = (V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1])
            bm.faces.new(tuple(reversed(q)) if flip else q)
    bm.normal_update()
    return bm


def mapuv(bm, R, name, fn):
    """UV по своей функции fn(co, normal) → (s, t), t = 0 — верх вырезки"""
    lay = bm.loops.layers.uv.active
    bm.normal_update()
    for f in bm.faces:
        for l in f.loops:
            l[lay].uv = uvr(R, name, *fn(l.vert.co, f.normal))
    return bm


class Model:
    """сборка модели заново: узлы Body и подвижные, общий атлас"""

    def __init__(self, ident):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.ident = ident
        self.root = bpy.data.objects.new(ident, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.parts = {'Body': new_bm()}
        self.pivots = {'Body': (0, 0, 0)}
        self.mats = []
        self.R = None

    def textures(self, tex, rough=0.75):
        mat, self.R = tex.build(rough)
        self.mats.append(mat)

    def material(self, mat):
        self.mats.append(mat)
        return len(self.mats) - 1

    def node(self, name, pivot):
        self.parts[name] = new_bm()
        self.pivots[name] = pivot

    def add(self, bm, tex=None, to='Body', mi=0):
        """tex — имя вырезки: развёртка по сторонам коробки детали; None — UV уже заданы"""
        if tex:
            uv_box(bm, self.R, {'all': tex})
        for f in bm.faces:
            f.material_index = mi
        me = bpy.data.meshes.new('_t')
        bm.to_mesh(me)
        bm.free()
        self.parts[to].from_mesh(me)
        bpy.data.meshes.remove(me)

    def export(self, points=None, angle=38):
        for name, bm in self.parts.items():
            if not bm.faces:
                continue
            for v in bm.verts:
                v.co.z = max(v.co.z, 0.0)
            bm.normal_update()
            node(bm, name, self.mats, self.root, self.pivots[name])
        for n, p in (points or {}).items():
            empty(n, self.root, p)
        finish13(self.ident, self.root, angle)


# --- сетка Tripo -----------------------------------------------------------------------------------------------------
def fit_side(bm, a, s, quadratic=False, pick=None):
    """плоскость (или парабола по u) стороны: pos_a = f(u, v). Взвешенно по площади, выбросы отсекаются повторами"""
    u, v = [i for i in range(3) if i != a]
    lo, hi = bounds(bm)
    ext = hi[a] - lo[a]
    X, y, w = [], [], []
    for f in bm.faces:
        n = f.normal
        c = f.calc_center_median()
        if n[a] * s < 0.8 or (pick and not pick(c)):
            continue
        if (s > 0 and c[a] < hi[a] - 0.45 * ext) or (s < 0 and c[a] > lo[a] + 0.45 * ext):
            continue
        X.append([1, c[u], c[v]] + ([c[u] ** 2, c[v] ** 2] if quadratic else []))
        y.append(c[a])
        w.append(f.calc_area())
    X, y, w = np.array(X), np.array(y), np.array(w)
    k = np.ones(len(y))
    for _ in range(12):
        sw = np.sqrt(w * k)
        coef = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0]
        r = np.abs(X @ coef - y)
        sc = max(0.012 * ext, 1e-4)
        k = 1 / (1 + (r / sc) ** 4)

    def fn(co):
        p = [1, co[u], co[v]] + ([co[u] ** 2, co[v] ** 2] if quadratic else [])
        return float(np.dot(coef, p))
    return fn


def rectify(bm, axes=(0, 1), quadratic=(), pick=None, bottom=False):
    """стороны коробки Tripo (скос, трапеция, вздутый верх) → ровные плоскости. axes — какие оси править;
    для Z низ по умолчанию считается ровным (z = 0)."""
    bm.normal_update()
    lo, hi = bounds(bm)
    mid = (lo + hi) / 2
    S = {}
    for a in axes:
        hf = fit_side(bm, a, 1, a in quadratic, pick)
        lf = fit_side(bm, a, -1, a in quadratic, pick) if (a != 2 or bottom) else (lambda co, z=lo[a]: z)
        S[a] = (lf, hf, lf(mid), hf(mid))
        print('RECT', 'XYZ'[a], 'lo', round(S[a][2], 3), 'hi', round(S[a][3], 3))

    def fn(co):
        out = co.copy()
        for a, (lf, hf, L, Hh) in S.items():
            l, h = lf(co), hf(co)
            out[a] = L + (co[a] - l) / (h - l) * (Hh - L)
        return out
    warp(bm, fn)


def fit_size(bm, size, only=(0, 1, 2)):
    """растянуть к size_m, низ на ноль, центр в плане"""
    lo, hi = bounds(bm)
    k = [size[i] / (hi[i] - lo[i]) if i in only else 1.0 for i in range(3)]
    c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    print('FIT scale', [round(x, 3) for x in k])
    warp(bm, lambda co: Vector([(co[i] - c[i]) * k[i] for i in range(3)]))


def tripo_export(ident, root, parts, mats, points=None, angle=45):
    """parts: {имя узла: (bmesh, начало)}"""
    for name, (bm, pivot) in parts.items():
        bm.normal_update()
        node(bm, name, mats, root, pivot)
    for n, p in (points or {}).items():
        empty(n, root, p)
    finish13(ident, root, angle)

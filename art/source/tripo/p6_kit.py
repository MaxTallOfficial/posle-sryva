"""Общее для пачки 6 (ящики, растения, станок), скрипты <id>_fix.py.

Вход art/concept/tripo/<id>/<id>.glb (выход finish.py, не меняется), выход art/export/<id>.glb.
Оси: перед −Y, право +X, верх Z. Основные приёмы — из b5_kit (carve_front, hollow, Atlas)."""
from b5_kit import *
from mathutils.interpolate import poly_3d_calc

# размеры по записи и приёмке (None — ось не трогать)
SIZES = {'loot_mil_ammo': (0.55, 0.35, 0.45), 'loot_mil_2': (0.8, 0.5, 1.1), 'loot_safe_code': (0.65, 0.6, 0.75),
         'loot_safe_office': (0.5, 0.45, 1.2), 'loot_stash_water': (1.2, 0.6, 0.9), 'token_crate_small': (0.5, 0.35, 0.3),
         'token_crate_big': (0.9, 0.6, 0.6), 'trophy_plinth': (1.5, 1.5, 0.6), 'loot_tool_bench': (1.6, 0.65, 0.9),
         'loot_med_cabinet': (0.8, 0.4, 1.75)}


def prep6(ident, straight=True, shear=False):
    """(root, body, материал): выровнено, растянуто к SIZES, низ на нуле, старые пустышки убраны"""
    root, body, bm, mat = start(ident)
    bm.free()
    if straight:
        lk.straighten(body, shear=shear)
    lk.ground(body)
    if ident in SIZES:
        fit_all(body, SIZES[ident])
    body.data.update()
    bpy.context.view_layer.update()
    remember(body)
    for o in [o for o in bpy.data.objects if o.type == 'EMPTY' and o is not root]:
        bpy.data.objects.remove(o)
    return root, body, mat


def tone(body, pred):
    """средний цвет атласа модели по граням pred(центр, нормаль)"""
    return lk.sample(body, pred)


def cavity_box(bm, atlas, lo, hi, tile='inside', open_='-y'):
    """полость: пять стенок внутрь (без стороны open_)"""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    sides = {'-x': ((x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)),
             '+x': ((x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)),
             '-y': ((x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)),
             '+y': ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)),
             '-z': ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)),
             '+z': ((x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1))}
    for k, P in sides.items():
        if k != open_:
            f = bm.faces.new([bm.verts.new(p) for p in P])
            paint_faces(bm, [f], atlas, tile)


def ngon(bm, atlas, tile, pts, up=None, mi=1):
    """плоская многоугольная крышка; up — куда смотрит"""
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.normal_update()
    if up is not None and f.normal.dot(Vector(up)) < 0:
        f.normal_flip()
    paint_faces(bm, [f], atlas, tile, mi)
    return f


def octa(x0, x1, y0, y1, c, z):
    return [(x0 + c, y0, z), (x1 - c, y0, z), (x1, y0 + c, z), (x1, y1 - c, z),
            (x1 - c, y1, z), (x0 + c, y1, z), (x0, y1 - c, z), (x0, y0 + c, z)]


def rim_well(bm, atlas, outer, inner, z, floor, c=0.02, rim='rim', tile='inside'):
    """горизонтальная кромка ящика на высоте z (кольцо outer→inner) и колодец вниз до floor; outer/inner = (x0,x1,y0,y1)"""
    O = [bm.verts.new(p) for p in octa(*outer, c, z)]
    I = [bm.verts.new(p) for p in octa(*inner, c, z)]
    B = [bm.verts.new(p) for p in octa(*inner, c, floor)]
    top, side = [], []
    for k in range(8):
        j = (k + 1) % 8
        top.append(bm.faces.new((O[k], O[j], I[j], I[k])))
        side.append(bm.faces.new((I[k], I[j], B[j], B[k])))
    paint_faces(bm, top, atlas, rim)
    paint_faces(bm, side, atlas, tile)
    f = bm.faces.new(B)
    paint_faces(bm, [f], atlas, tile)


def disc(bm, atlas, tile, center, r, normal=(0, -1, 0), n=20, mi=1):
    c, nv = Vector(center), Vector(normal).normalized()
    a = nv.orthogonal().normalized()
    b = nv.cross(a)
    return ngon(bm, atlas, tile, [c + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r
                                   for k in range(n)], nv, mi)


def tube_bm(bm, atlas, tile, path, r, n=6, closed=False, mi=1, caps=True, rfn=None):
    """труба по ломаной; closed — кольцо"""
    P = [Vector(p) for p in path]
    N = len(P)
    rings, side = [], None
    for i, p in enumerate(P):
        a, b = P[(i - 1) % N] if closed else P[max(i - 1, 0)], P[(i + 1) % N] if closed else P[min(i + 1, N - 1)]
        t = (b - a).normalized()
        side = t.orthogonal().normalized() if side is None else (side - t * side.dot(t)).normalized()
        up = t.cross(side)
        rr = rfn(i) if rfn else r
        rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * k / n) + up * math.sin(2 * math.pi * k / n)) * rr)
                      for k in range(n)])
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    L = [0.0]
    for i in range(1, N):
        L.append(L[-1] + (P[i] - P[i - 1]).length)
    faces = []
    for i in range(N if closed else N - 1):
        j = (i + 1) % N
        shift = 0
        if closed and j == 0:   # замыкающее звено: совместить кольца без перекрута
            shift = min(range(n), key=lambda s: (rings[0][s].co - rings[i][0].co).length)
        for k in range(n):
            q = (k + 1) % n
            f = bm.faces.new((rings[i][k], rings[i][q], rings[j][(q + shift) % n], rings[j][(k + shift) % n]))
            va, vb = (L[i] / max(L[-1], 1e-6)), (L[min(i + 1, N - 1)] / max(L[-1], 1e-6))
            for l, (u, v) in zip(f.loops, ((k / n, va), ((k + 1) / n, va), ((k + 1) / n, vb), (k / n, vb))):
                l[uvl].uv = atlas.uv(tile, u, v)
            f.material_index = mi
            f.smooth = True
            faces.append(f)
    if caps and not closed:
        for ring, end in ((rings[0][::-1], 0.0), (rings[-1], 1.0)):
            f = bm.faces.new(ring)
            for k, l in enumerate(f.loops):
                l[uvl].uv = atlas.uv(tile, 0.5, end)
            f.material_index = mi
            faces.append(f)
    return faces


# --- дверцы, крышки, корпуса ----------------------------------------------------------------------------------------
def wall(body, origin, d):
    """координата стенки по лучу"""
    p = ray(body, origin, d)
    return p[max(range(3), key=lambda i: abs(d[i]))]


def cut_faces(bm, sel, planes):
    for co, no in planes:
        bisect_where(bm, sel, co, no)


def carve(bm, rect, ylim, also=None, but=None, extra=()):
    """часть передней оболочки (прямоугольник x0, x1, z0, z1 ближе ylim) → новый bmesh.
    also(c) — ещё эти грани (петли), but(c) — эти оставить корпусу; extra — дополнительные резы [(co, no)]"""
    x0, x1, z0, z1 = rect
    over = lambda f: (min(v.co.x for v in f.verts) < x1 + 0.03 and max(v.co.x for v in f.verts) > x0 - 0.03
                      and min(v.co.z for v in f.verts) < z1 + 0.03 and max(v.co.z for v in f.verts) > z0 - 0.03
                      and min(v.co.y for v in f.verts) < ylim + 0.008)
    cut_faces(bm, over, [((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z0), (0, 0, 1)),
                         ((0, 0, z1), (0, 0, 1)), ((0, ylim, 0), (0, 1, 0)), *extra])

    def inside(c, f):
        if but and but(c):
            return False
        return (x0 < c.x < x1 and z0 < c.z < z1 and c.y < ylim) or bool(also and also(c))
    part = take(bm, inside)
    assert part.faces
    return part


def flatten(bm, y, tol, rect=None):
    """убрать вмятины: вершины у плоскости y — на плоскость"""
    for v in bm.verts:
        c = v.co
        if abs(c.y - y) < tol and (rect is None or (rect[0] - 1e-4 <= c.x <= rect[1] + 1e-4 and rect[2] - 1e-4 <= c.z <= rect[3] + 1e-4)):
            c.y = y


def drop(bm, pred):
    bm.normal_update()
    kill = [f for f in bm.faces if pred(f.calc_center_median(), f.normal)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    return len(kill)


def framed_box(bm, atlas, lo, hi, openings, depth, tile='wall', in_tile='inside', bevel=0.01):
    """новый корпус-брусок с проёмами спереди и полостями за ними"""
    tmp = bmesh.new()
    add_box(tmp, atlas, tile, lo, hi, bevel=bevel)
    front = lambda f: all(abs(v.co.y - lo[1]) < 1e-5 for v in f.verts)
    for x0, x1, z0, z1 in openings:
        for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))):
            tmp.normal_update()
            bisect_where(tmp, front, co, no)
    drop(tmp, lambda c, n: abs(c.y - lo[1]) < 1e-5 and any(o[0] < c.x < o[1] and o[2] < c.z < o[3] for o in openings))
    add_bm(bm, tmp)
    tmp.free()
    for x0, x1, z0, z1 in openings:
        cavity_box(bm, atlas, (x0, lo[1], z0), (x1, lo[1] + depth, z1), tile=in_tile)


def mark(bm, atlas, x, z, s, tile='white'):
    """трафарет без букв и цифр: треугольник и две полосы, прижатые к передней поверхности"""
    tree = BVHTree.FromBMesh(bm)
    shapes = [[(-1.0, -0.42), (-0.2, -0.42), (-0.6, 0.42)],
              [(0.02, 0.1), (1.0, 0.1), (1.0, 0.36), (0.02, 0.36)],
              [(0.02, -0.36), (0.74, -0.36), (0.74, -0.1), (0.02, -0.1)]]
    for sh in shapes:
        pts = [on_front(tree, x + a * s, z + b * s, 0.002) for a, b in sh]
        if all(pts):
            f = bm.faces.new([bm.verts.new(p) for p in pts])
            f.normal_update()
            if f.normal.y > 0:
                f.normal_flip()
            paint_faces(bm, [f], atlas, tile)


def texels(body, mat, pred, n=4000, seed=3):
    """случайные точки атласа модели на гранях pred(центр, нормаль) → цвета Nx3"""
    img = next(t.image for t in mat.node_tree.nodes if t.bl_idname == 'ShaderNodeTexImage')
    W, Hh = img.size
    px = np.array(img.pixels[:], np.float32).reshape(Hh, W, 4)[..., :3]
    uv = body.data.uv_layers.active.data
    rng = np.random.default_rng(seed)
    F = [p for p in body.data.polygons if pred(p.center, p.normal)]
    area = np.array([p.area for p in F])
    out = []
    for i in rng.choice(len(F), n, p=area / area.sum()):
        L = list(F[i].loop_indices)
        a, b = rng.random(2)
        if a + b > 1:
            a, b = 1 - a, 1 - b
        q = uv[L[0]].uv * (1 - a - b) + uv[L[1]].uv * a + uv[L[2]].uv * b
        out.append(px[int(q.y % 1 * (Hh - 1)), int(q.x % 1 * (W - 1))])
    return np.array(out)


def stripes(yellow, dark, U, H, period, duty, slant, seed=5):
    """плитка жёлто-чёрных полос «/»: U × H метров"""
    um = np.linspace(0, U, 256)[None, :]
    vm = np.linspace(H, 0, 256)[:, None]
    d = (um - vm * slant) % period
    w = period * duty
    sd = np.where(d < w, np.minimum(d, w - d), -np.minimum(d - w, period - d))
    k = np.clip(sd / (1.4 * U / 256) + 0.5, 0, 1)[..., None]      # сглаженные края полос
    return (solid(dark, 0.14, seed + 1) * (1 - k) + solid(yellow, 0.18, seed) * k).astype(np.float32)


def stripe_walls(bm, atlas, hx, hy, z0, z1, ylim_front):
    """полосы на левую и заднюю стенки: развёртка по обходу ящика, u растёт вправо для смотрящего снаружи"""
    near = lambda f: (min(v.co.z for v in f.verts) < z1 and max(v.co.z for v in f.verts) > z0
                      and (min(v.co.x for v in f.verts) < -hx + 0.08 or max(v.co.y for v in f.verts) > hy - 0.08))
    cut_faces(bm, near, [((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))])
    bm.normal_update()
    uvl = bm.loops.layers.uv.active
    U = 2 * hx + 2 * hy
    n_ = 0
    for f in bm.faces:
        c, n = f.calc_center_median(), f.normal
        if not (z0 < c.z < z1 and abs(n.z) < 0.6 and c.y > ylim_front):
            continue
        back = n.y > 0.5 and c.y > hy - 0.06
        left = n.x < -0.5 and c.x < -hx + 0.06
        if not (back or left):
            continue
        for l in f.loops:
            p = l.vert.co
            u = hx - p.x if back and n.y >= -n.x else 2 * hx + (hy - p.y)
            l[uvl].uv = atlas.uv('stripes', u / U, (p.z - z0) / (z1 - z0))
        f.material_index = 1
        f.smooth = False
        n_ += 1
    print('STRIPES faces', n_)


def lid_split(bm, zl, keep=None, over=None):
    """крышка: всё выше z = zl, кроме keep(c)"""
    cut_faces(bm, over or (lambda f: True), [((0, 0, zl), (0, 0, 1))])
    part = take(bm, lambda c, f: c.z > zl and not (keep and keep(c)))
    print('PART lid faces', len(part.faces))
    return part


def heal(bm, atlas, tile, rect, ylim, side=-1):
    """ровная стенка вместо куска с вмятинами и приросшими деталями: вырезать прямоугольник (x0, x1, z0, z1)
    на стороне side (−1 перед, +1 зад; дальше ylim) и вставить плоскую плиту; кромку свести в одну плоскость"""
    x0, x1, z0, z1 = rect
    far = lambda y: y < ylim if side < 0 else y > ylim
    over = lambda f: (min(v.co.x for v in f.verts) < x1 + 0.01 and max(v.co.x for v in f.verts) > x0 - 0.01
                      and min(v.co.z for v in f.verts) < z1 + 0.01 and max(v.co.z for v in f.verts) > z0 - 0.01
                      and any(far(v.co.y) for v in f.verts))
    cut_faces(bm, over, [((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))])
    n = drop(bm, lambda c, f: x0 < c.x < x1 and z0 < c.z < z1 and far(c.y))
    on = lambda p: (far(p.y) and x0 - 1e-4 <= p.x <= x1 + 1e-4 and z0 - 1e-4 <= p.z <= z1 + 1e-4
                    and min(abs(p.x - x0), abs(p.x - x1), abs(p.z - z0), abs(p.z - z1)) < 2e-4)
    V = {v for e in bm.edges if len(e.link_faces) == 1 and on(e.verts[0].co) and on(e.verts[1].co) for v in e.verts}
    assert V, 'нет кромки'
    y = float(np.median([v.co.y for v in V]))
    for v in V:
        v.co.y = y
    f = bm.faces.new([bm.verts.new(p) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))])
    f.normal_update()
    if f.normal.y * side < 0:
        f.normal_flip()
    paint_faces(bm, [f], atlas, tile)
    print('HEAL faces', n, 'at', round(y, 3))


def bake_tile(body, mat, rect, y, side=-1, tol=0.006, size=256):
    """плитка для заплатки: цвет самой стенки, снятый лучами по прямоугольнику (x0, x1, z0, z1); то, что выступает
    дальше tol от плоскости y (штурвал, диск, дыра), закрашивается от краёв"""
    img = next(t.image for t in mat.node_tree.nodes if t.bl_idname == 'ShaderNodeTexImage')
    W, Hh = img.size
    px = np.array(img.pixels[:], np.float32).reshape(Hh, W, 4)[..., :3]
    me = body.data
    uv = me.uv_layers.active.data
    x0, x1, z0, z1 = rect
    out = np.zeros((size, size, 3), np.float32)
    ok = np.zeros((size, size), bool)
    for r in range(size):
        z = z1 - (r + 0.5) / size * (z1 - z0)
        for c in range(size):
            x = x0 + (c + 0.5) / size * (x1 - x0)
            hit, p, n, i = body.ray_cast(Vector((x, side * 10, z)), Vector((0, -side, 0)))
            if not hit or n.y * side < 0.9 or abs(p.y - y) > tol:
                continue
            L = list(me.polygons[i].loop_indices)
            w = poly_3d_calc([me.vertices[me.loops[l].vertex_index].co for l in L], p)
            q = sum((uv[l].uv * k for l, k in zip(L, w)), Vector((0, 0)))
            out[r, c] = px[int(q.y % 1 * (Hh - 1)), int(q.x % 1 * (W - 1))]
            ok[r, c] = True
    print('BAKE', rect, f'{ok.mean():.2f}')
    assert ok.mean() > 0.15
    fill_, known = out.copy(), ok.copy()
    pad = lambda a: np.pad(a, [(1, 1), (1, 1)] + [(0, 0)] * (a.ndim - 2), mode='edge')

    def around(a):
        q = pad(a)
        return q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]
    while not known.all():
        k = around(known.astype(np.float32))
        v = around(fill_ * known[..., None])
        new = ~known & (k > 0)
        fill_[new] = v[new] / k[new][:, None]
        known |= new
    for _ in range(600):
        fill_[~ok] = (around(fill_) / 4)[~ok]
    noise = solid((0.5, 0.5, 0.5), 0.05, 9)
    noise = np.array(noise)[:size, :size] - 0.5
    fill_[~ok] += noise[~ok]
    return np.clip(fill_, 0, 1).astype(np.float32)


def thin(body, ratio):
    """слегка проредить сетку модели, чтобы с новыми частями вещь уложилась в бюджет треугольников"""
    dec = body.modifiers.new('dec', 'DECIMATE')
    dec.ratio = ratio
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=dec.name)

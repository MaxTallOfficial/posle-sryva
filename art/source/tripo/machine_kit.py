"""Общее для машин Tripo (разбор 2026-12-13): детали ходовой и достройки простыми телами цветом с картинки."""
import bpy, bmesh, math, subprocess
from mathutils import Vector, Matrix
from station_parts import steel, add_object, origin, strip_materials

REPO = '/Users/maxtall/Farm'


def pinned(rev, path, to):
    """Файл из коммита (с разворотом git-lfs) во временную папку to."""
    blob = subprocess.run(['git', '-C', REPO, 'show', f'{rev}:{path}'], capture_output=True, check=True).stdout
    if blob.startswith(b'version https://git-lfs'):
        blob = subprocess.run(['git', '-C', REPO, 'lfs', 'smudge'], input=blob, capture_output=True, check=True).stdout
    with open(to, 'wb') as f:
        f.write(blob)
    return to


class Part:
    """Сетка из простых тел с несколькими материалами."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def mat(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def face(self, verts, m, smooth=False):
        f = self.bm.faces.new(verts)
        f.material_index = self.mat(m)
        f.smooth = smooth
        return f

    def box(self, center, size, m, rot=None, bevel=0.0):
        c, h = Vector(center), Vector(size) / 2
        R = rot or Matrix()
        if not bevel:
            v = [self.bm.verts.new(c + R @ Vector((sx * h.x, sy * h.y, sz * h.z)))
                 for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
            for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
                self.face([v[i] for i in q], m)
            return
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1)
        bmesh.ops.scale(tmp, vec=size, verts=tmp.verts[:])
        bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=bevel, segments=1, affect='EDGES')
        new = {v: self.bm.verts.new(c + R @ v.co) for v in tmp.verts}
        for f in tmp.faces:
            self.face([new[v] for v in f.verts], m)
        tmp.free()

    def revolve(self, at, axis, profile, m, sides=20, mats=None, smooth=True, phase=0.0):
        """profile — список (смещение по оси, радиус); концы закрываются, если радиус > 0."""
        at, a = Vector(at), Vector(axis).normalized()
        u = a.orthogonal().normalized()
        w = a.cross(u)
        rings = []
        for h, r in profile:
            if r <= 1e-5:
                rings.append([self.bm.verts.new(at + a * h)])
                continue
            rings.append([self.bm.verts.new(at + a * h + (u * math.cos(t) + w * math.sin(t)) * r)
                          for t in (phase + i * math.tau / sides for i in range(sides))])
        for k, (p, q) in enumerate(zip(rings, rings[1:])):
            mm = mats[k] if mats else m
            for i in range(sides):
                j = (i + 1) % sides
                if len(p) == 1:
                    self.face([p[0], q[j], q[i]], mm)
                elif len(q) == 1:
                    self.face([p[i], p[j], q[0]], mm)
                else:
                    self.face([p[i], p[j], q[j], q[i]], mm, smooth and abs(profile[k][0] - profile[k + 1][0]) > 1e-4)
        if len(rings[0]) > 1:
            self.face(rings[0][::-1], mats[0] if mats else m)
        if len(rings[-1]) > 1:
            self.face(rings[-1], mats[-1] if mats else m)

    def cyl(self, a, b, r, m, sides=12):
        a, b = Vector(a), Vector(b)
        self.revolve(a, b - a, [(0, r), ((b - a).length, r)], m, sides)

    def bar(self, a, b, width, height, m, bevel=0.0, up=(0, 0, 1)):
        a, b = Vector(a), Vector(b)
        x = (b - a).normalized()
        y = Vector(up).cross(x)
        y = y.normalized() if y.length > 1e-4 else x.orthogonal().normalized()
        z = x.cross(y)
        R = Matrix((x, y, z)).transposed().to_4x4()
        self.box((a + b) / 2, ((b - a).length, width, height), m, R, bevel)

    def tube(self, points, r, m, sides=8, steps=6, smooth_path=True):
        """Шланг по точкам (сплайн Катмулла — Рома)."""
        P = [Vector(p) for p in points]
        if smooth_path and len(P) > 2:
            Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
            path = []
            for i in range(1, len(Q) - 2):
                p0, p1, p2, p3 = Q[i - 1:i + 3]
                for s in range(steps):
                    t = s / steps
                    path.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                       + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
            path.append(P[-1])
        else:
            path = P
        rings, side = [], None
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            side = d.orthogonal().normalized() if side is None else (side - d * side.dot(d)).normalized()
            other = d.cross(side)
            rings.append([self.bm.verts.new(p + (side * math.cos(t) + other * math.sin(t)) * r)
                          for t in (k * math.tau / sides for k in range(sides))])
        for p, q in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                self.face([p[i], p[j], q[j], q[i]], m, True)
        self.face(rings[0][::-1], m)
        self.face(rings[-1], m)

    def build(self, objs, name, at=None):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        o = add_object(objs, name, self.bm, self.mats)
        if at is not None:
            origin(o, at)
        return o


def wheel(p, center, radius, width, tyre, hub, hub2, side, lugs=14, sides=24):
    """Толстое колесо с крупным протектором; side=+1 — наружная грань ступицы смотрит в +X."""
    c = Vector(center)
    a = Vector((side, 0, 0))
    w, R = width / 2, radius
    lug = 0.075 * R
    r0 = R - lug
    prof = [(-w * 0.86, R * 0.46), (-w * 0.99, R * 0.62), (-w, R * 0.78), (-w * 0.9, r0 * 0.97), (-w * 0.7, r0),
            (w * 0.7, r0), (w * 0.9, r0 * 0.97), (w, R * 0.78), (w * 0.99, R * 0.62), (w * 0.86, R * 0.46),
            (w * 0.72, R * 0.45), (w * 0.82, R * 0.42), (w * 0.86, R * 0.29), (w * 0.99, R * 0.27), (w * 1.03, R * 0.18),
            (w * 1.03, 0)]
    mats = [tyre] * 9 + [hub2, hub, hub, hub2, hub, hub]
    p.revolve(c, a, prof, tyre, sides, mats)
    for i in range(lugs):
        t = i * math.tau / lugs
        for half, dt in ((-1, 0.0), (1, math.pi / lugs * 0.8)):
            u = t + dt
            out = Vector((0, math.cos(u), math.sin(u)))
            along = a.cross(out)
            x = (a + along * 0.45 * half).normalized()
            Rm = Matrix((x, out.cross(x).normalized(), out)).transposed().to_4x4()
            p.box(c + a * (half * w * 0.42) + out * (r0 + lug * 0.35), (w * 0.92, R * 0.19, lug * 1.3), tyre, Rm)
    for i in range(5):
        t = i * math.tau / 5 + 0.3
        q = c + a * (w * 0.86) + Vector((0, math.cos(t), math.sin(t))) * R * 0.36
        p.revolve(q, a, [(0, R * 0.04), (R * 0.05, R * 0.03)], hub2, 8)


def piston(p, a, b, r, sleeve, rod, eye, split=0.6):
    """Гидроцилиндр: гильза от a, шток к b, проушины на концах."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    m = a.lerp(b, split)
    p.cyl(a, m, r, sleeve, 14)
    p.cyl(m - d * r * 0.3, m + d * r * 0.35, r * 1.18, sleeve, 14)
    p.cyl(m, b, r * 0.55, rod, 12)
    for q in (a, b):
        u = d.orthogonal().normalized()
        p.cyl(q - u * r * 1.1, q + u * r * 1.1, r * 0.75, eye, 10)


def thin(o, ratio):
    """Прореживание с переносом нормалей исходной сетки: иначе стёкла и листы идут пятнами."""
    src = o.copy()
    src.data = o.data.copy()
    bpy.context.scene.collection.objects.link(src)
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('d', 'DECIMATE')
    m.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=m.name)
    m = o.modifiers.new('n', 'DATA_TRANSFER')
    m.object, m.use_loop_data, m.data_types_loops = src, True, {'CUSTOM_NORMAL'}
    m.loop_mapping = 'POLYINTERP_NEAREST'
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(src)


def fit(limit):
    """Уложить всю модель в лимит треугольников: крупные узлы прореживаются поровну, мелочь не трогается."""
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    n = {o: sum(len(q.vertices) - 2 for q in o.data.polygons) for o in ms}
    big = [o for o in ms if n[o] > 400]
    ratio = (limit - sum(n[o] for o in ms if o not in big)) / sum(n[o] for o in big)
    if ratio < 1:
        for o in big:
            thin(o, ratio * 0.99)


def grille(objs, name, surf, x, z, width, height, slats, mats):
    """Решётка двигателя на задней (+Y) грани, по её изгибу; surf(x, z) — y грани. mats — рамка, проём, планки."""
    frame, dark, slat = mats
    g = Part()
    g.box((x, -0.01, z), (width, 0.07, height), frame, bevel=min(0.025, height * 0.08))
    g.box((x, 0.028, z), (width * 0.86, 0.012, height * 0.78), dark)
    step = height * 0.78 / slats
    for i in range(slats):
        g.box((x, 0.045, z - height * 0.39 + step * (i + 0.5)), (width * 0.86, 0.022, step * 0.45), slat,
              Matrix.Rotation(math.radians(-22), 4, 'X'))
    for sx in (-1, 1):
        for sz in (-1, 1):
            g.revolve((x + sx * width * 0.46, 0.02, z + sz * height * 0.43), (0, 1, 0),
                      [(0, 0.022), (0.016, 0.014)], slat, 8)
    bmesh.ops.subdivide_edges(g.bm, edges=[e for e in g.bm.edges if e.calc_length() > width * 0.3], cuts=4, use_grid_fill=True)
    for v in g.bm.verts:
        v.co.y += surf(v.co.x, v.co.z)
    return g.build(objs, name)


def join(objs, main, *others):
    bpy.ops.object.select_all(action='DESELECT')
    for o in (main, *others):
        o.select_set(True)
    bpy.context.view_layer.objects.active = main
    bpy.ops.object.join()
    for o in others:
        objs.remove(o)
    return main

"""«Дороговизна видом» (решение пользователя): тёмные стальные накладки на работниках 3-го уровня (нагрудник,
наплечники, щитки над колёсами) и скромная обшивка на рыбаке и носильщике 1-го уровня. Ставится поверх выгрузки
art/export/<id>.glb: узлы, начала и точки не меняются, накладки — материал armor_steel в узле Body; повторный запуск
снимает прежние и ставит заново. У дровосека ур. 3 в панели спины прорезано пустое гнездо батареи (своей у модели нет). У рыбака ур. 3 такое же
гнездо на середине спины вместо переднего коробка: коробок снят, панель под ним заделана, BatterySlot перенесён.
art/source/lib/brun.sh art/source/tripo/worker_armor_fix.py [id …]"""
import bpy, bmesh, math, os, sys, tempfile
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import ART, finish, img_mat


def steel_atlas():
    """u 0…0,72 — лицо пластины (мазки, царапины, рыжина по низу, светлый верх), 0,75…1 — светлая кромка"""
    n = 256
    rng = np.random.default_rng(11)

    def noise(k):
        g = rng.random((k + 1, k + 1)).astype(np.float32)
        t = np.linspace(0, k - 1e-3, n)
        i = t.astype(int)
        f = t - i
        a = g[i][:, i] * (1 - f) + g[i][:, i + 1] * f
        b = g[i + 1][:, i] * (1 - f) + g[i + 1][:, i + 1] * f
        return a * (1 - f[:, None]) + b * f[:, None]

    yy, xx = np.mgrid[0:n, 0:n] / n
    v = 0.225 + 0.09 * (noise(5) - 0.5) + 0.05 * (noise(19) - 0.5) + 0.02 * (noise(80) - 0.5) + 0.07 * (1 - yy) - 0.035
    t = np.stack([v * 1.0, v * 1.01, v * 1.06], axis=-1)
    for _ in range(26):                                                  # царапины
        x, y = rng.integers(8, 170), rng.integers(8, 240)
        for k in range(int(rng.integers(8, 28))):
            t[min(y + k // 3, n - 1), min(x + k, n - 1)] += 0.11
    rust = np.clip((noise(13) - 0.55) * 4 + (yy - 0.8) * 2, 0, 1)[..., None] * 0.6
    t = t * (1 - rust) + np.array([0.36, 0.22, 0.14], np.float32) * rust
    edge = xx > 0.74
    t[edge] = (np.array([0.44, 0.43, 0.43], np.float32) * (0.9 + 0.25 * noise(21)[edge])[:, None])
    t[edge & (yy > 0.9)] = (0.07, 0.065, 0.062)                          # тёмное нутро гнезда батареи (v < 0,1)
    return img_mat('armor_steel', np.clip(t, 0, 1).astype(np.float32), 0.45, 0.55, size=(n, n))


class Armor:
    def __init__(self, body):
        self.bm = bmesh.new()
        self.slots = []                          # гнёзда в задней панели: (x, z, ширина, высота, глубина)
        self.plugs = []                          # что снять с передней панели и заделать: (x0, x1, z0, z1, y панели)
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        me, mw = body.data, body.matrix_world
        self.tree = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])

    def face(self, P, region=0, frame=None):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in P])
        if frame:                                # лицо: (начало, ось u, ось v) → [0,02…0,7] × [0,03…0,97]
            o, u, v = frame
            for l in f.loops:
                d = l.vert.co - o
                l[self.uv].uv = (0.02 + 0.68 * (d.dot(u) / u.length_squared), 0.03 + 0.94 * (d.dot(v) / v.length_squared))
        else:
            a = 0.78 if region else 0.3
            for l, q in zip(f.loops, ((a, 0.2), (a + 0.18, 0.2), (a + 0.18, 0.8), (a, 0.8), (a, 0.5))):
                l[self.uv].uv = q
        return f

    def surface(self, c, n, w, h, up, reach=0.25):
        """самая выступающая точка тела под прямоугольником w×h вокруг c (смотрим вдоль −n) → смещение вдоль n"""
        right = up.cross(n).normalized()
        best = None
        for i in range(5):
            for j in range(5):
                p = c + right * (w * (i / 4 - 0.5) * 0.8) + up * (h * (j / 4 - 0.5) * 0.8)
                hit = self.tree.ray_cast(p + n * reach, -n, reach * 2)
                if hit[0] is not None:
                    d = (hit[0] - c).dot(n)
                    best = d if best is None else max(best, d)
        return best

    def plate(self, c, n, w, h, t=0.022, ch=0.3, up=(0, 0, 1), rivets=True, snap=True, taper=1.0):
        """восьмиугольная пластина с фаской и заклёпками; c — центр у поверхности, n — наружу"""
        c, n = Vector(c), Vector(n).normalized()
        up = Vector(up)
        up = (up - n * up.dot(n)).normalized()
        right = up.cross(n).normalized()
        if snap:
            d = self.surface(c, n, w, h, up)
            if d is not None:
                c = c + n * (d - 0.004)
        k = min(w, h) * ch
        a, b = w / 2, h / 2
        out = [(-a + k, -b), (a - k, -b), (a, -b + k), (a, b - k), (a - k, b), (-a + k, b), (-a, b - k), (-a, -b + k)]
        out = [(x * (taper if y < 0 else 1.0), y) for x, y in out]
        bv = min(t * 0.6, 0.014)

        def ring(pts, depth, shrink):
            return [c + right * (x - math.copysign(min(shrink, abs(x)), x)) + up * (y - math.copysign(min(shrink, abs(y)), y))
                    + n * depth for x, y in pts]

        back, mid, top = ring(out, -0.012, 0), ring(out, t - bv, 0), ring(out, t, bv)
        for i in range(8):
            j = (i + 1) % 8
            self.face([back[i], back[j], mid[j], mid[i]], 0)
            self.face([mid[i], mid[j], top[j], top[i]], 1)
        o = c - right * a - up * b
        self.face(top, frame=(o, right * w, up * h))
        if rivets:
            r = max(0.008, min(w, h) * 0.055)
            ix, iy = a - max(k * 0.55, r * 2.4), b - max(k * 0.55, r * 2.4)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    self.rivet(c + right * sx * ix * (taper if sy < 0 else 1.0) + up * sy * iy + n * t, n, right, r)
        return c

    def rivet(self, p, n, right, r):
        u2 = n.cross(right)
        base = [p + (right * math.cos(a) + u2 * math.sin(a)) * r for a in (i * math.pi / 3 for i in range(6))]
        tip = [p + (right * math.cos(a) + u2 * math.sin(a)) * r * 0.55 + n * r * 0.6 for a in (i * math.pi / 3 for i in range(6))]
        for i in range(6):
            j = (i + 1) % 6
            self.face([base[i], base[j], tip[j], tip[i]], 1)
        f = self.bm.faces.new([self.bm.verts.new(q) for q in tip])
        for l in f.loops:
            l[self.uv].uv = (0.85, 0.5)

    def arch(self, c, r, width, a0, a1, t=0.022, seg=7, axis='x'):
        """щиток-дуга над колесом: ось колеса вдоль X, c — центр колеса, r — внутренний радиус, углы в градусах
        в плоскости YZ (0° — вперёд −Y, 90° — вверх); посередине приподнятая кромка и заклёпки"""
        c = Vector(c)
        X = Vector((1, 0, 0))

        def rad(a):
            a = math.radians(a)
            return Vector((0, -math.cos(a), math.sin(a)))

        prof = [(-width / 2, 0.0), (-width / 2, t), (-width / 2 + t * 0.8, t * 1.7), (width / 2 - t * 0.8, t * 1.7),
                (width / 2, t), (width / 2, 0.0)]
        rings = []
        for i in range(seg + 1):
            d = rad(a0 + (a1 - a0) * i / seg)
            rings.append([c + X * x + d * (r + h) for x, h in prof])
        for i in range(seg):
            A, B = rings[i], rings[i + 1]
            for j in range(len(prof)):
                k = (j + 1) % len(prof)
                q = [A[j], B[j], B[k], A[k]]
                if j == 2:
                    fr = (c + X * (-width / 2) + rad(a0) * r, X * width, rad((a0 + a1) / 2 + 90) * (r * math.radians(a1 - a0)))
                    f = self.face(q)
                    for l, uv in zip(f.loops, ((0.05, i / seg), (0.05, (i + 1) / seg), (0.68, (i + 1) / seg), (0.68, i / seg))):
                        l[self.uv].uv = uv
                else:
                    self.face(q, 1 if j in (1, 3) else 0)
        for end in (rings[0], rings[-1]):
            self.face(end[:], 0) if len(end) == 4 else self.ngon(end)
        for a in (a0 + 9, (a0 + a1) / 2, a1 - 9):
            d = rad(a)
            self.rivet(c + d * (r + t * 1.7), d, X, max(0.008, width * 0.07))

    def dome(self, c, rx, ry, rz, out=1):
        """наплечник: полукупол с отогнутой кромкой; c — центр нижней кромки, out = ±1 — куда смотрит (по X)"""
        c = Vector(c)
        n = 12

        def ring(k, z):
            return [c + Vector((math.cos(a) * rx * k, math.sin(a) * ry * k, z))
                    for a in (i * 2 * math.pi / n for i in range(n))]

        levels = [(1.12, -0.03, 1), (1.14, -0.008, 1), (1.0, 0.004, 0), (0.93, rz * 0.45, 0), (0.68, rz * 0.8, 0),
                  (0.34, rz * 0.97, 0)]
        rings = [ring(k, z) for k, z, _ in levels]
        for L in range(len(levels) - 1):
            for i in range(n):
                j = (i + 1) % n
                q = [rings[L][i], rings[L][j], rings[L + 1][j], rings[L + 1][i]]
                if levels[L + 1][2]:
                    self.face(q, 1)
                else:
                    f = self.face(q)
                    v0, v1 = L / len(levels), (L + 1) / len(levels)
                    for l, uv in zip(f.loops, ((i, v0), (i + 1, v0), (i + 1, v1), (i, v1))):
                        l[self.uv].uv = (0.02 + 0.68 * uv[0] / n, uv[1])
        self.ngon(rings[-1])
        self.ngon(rings[0][::-1])
        for i in range(n):                               # заклёпки по кромке
            a = i * 2 * math.pi / n
            if i % 2 == 0 and math.cos(a) * out > -0.3:
                d = Vector((math.cos(a) * rx, math.sin(a) * ry, 0))
                nn = Vector((math.cos(a) / rx, math.sin(a) / ry, 0)).normalized()
                self.rivet(c + d * 1.13 + Vector((0, 0, -0.019)), nn, Vector((-nn.y, nn.x, 0)), 0.011)

    def recess(self, x, z, w, h, depth, lip=0.016, up=0.007):
        """гнездо в задней (+Y) панели: светлая фаска вокруг проёма, тёмные стенки и дно. Звать после recalc —
        оболочка открытая, стороны граней заданы здесь"""
        def surf(px, pz):
            return self.tree.ray_cast(Vector((px, 2, pz)), Vector((0, -1, 0)))[0].y

        def ring(grow, dy):
            a, b = w / 2 + grow, h / 2 + grow
            return [Vector((x + sx * a, surf(x + sx * (w / 2 + lip), z + sz * (h / 2 + lip)) + dy, z + sz * b))
                    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

        def quad(q, want, uv):
            f = self.bm.faces.new([self.bm.verts.new(p) for p in q])
            f.normal_update()
            if f.normal.dot(want) < 0:
                f.normal_flip()
            for l in f.loops:
                l[self.uv].uv = uv

        foot, crest, mouth, floor = ring(lip, -0.004), ring(lip * 0.55, up), ring(0, up), ring(0, -depth)
        Y, mid = Vector((0, 1, 0)), Vector((x, 0, z))
        light, dark = (0.87, 0.5), (0.87, 0.04)
        for i in range(4):
            j = (i + 1) % 4
            out = (foot[i] + foot[j]) / 2 - mid
            out.y = 0
            quad([foot[i], foot[j], crest[j], crest[i]], out.normalized() + Y, light)
            quad([crest[i], crest[j], mouth[j], mouth[i]], Y, light)
            quad([mouth[i], mouth[j], floor[j], floor[i]], -out.normalized(), dark)
        quad(floor, Y, dark)

    def ngon(self, P):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in P])
        for l in f.loops:
            l[self.uv].uv = (0.85, 0.5)


def load(ident):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'{ART}/export/{ident}.glb')
    bpy.context.view_layer.update()
    body = bpy.data.objects['Body']
    bm = bmesh.new()
    bm.from_mesh(body.data)
    old = {i for i, m in enumerate(body.data.materials) if m and m.name.startswith('armor_steel')}
    if old:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in old], context='FACES')
        bm.to_mesh(body.data)
        for i in sorted(old, reverse=True):
            body.data.materials.pop(index=i)
    bm.free()
    return body


def hole(body, x, z, w, h, y_min=0.55):
    """прямоугольный проём в задней (+Y) панели тела: ровные резы и удаление граней внутри; повторный запуск
    по уже прорезанному ничего не меняет"""
    mw = body.matrix_world
    x0, x1, z0, z1 = x - w / 2, x + w / 2, z - h / 2, z + h / 2
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.transform(mw)

    def near():
        bm.normal_update()
        out = []
        for f in bm.faces:
            P = [v.co for v in f.verts]
            if f.normal.y > 0.5 and min(p.y for p in P) > y_min and max(p.x for p in P) > x0 and \
                    min(p.x for p in P) < x1 and max(p.z for p in P) > z0 and min(p.z for p in P) < z1:
                out.append(f)
        return out

    for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))):
        fs = near()
        geom = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, dist=1e-5)
    inside = [f for f in near() if x0 < f.calc_center_median().x < x1 and z0 < f.calc_center_median().z < z1]
    print('HOLE faces', len(inside))
    bmesh.ops.delete(bm, geom=inside, context='FACES')
    bm.transform(mw.inverted())
    bm.to_mesh(body.data)
    bm.free()


def plug(body, x0, x1, z0, z1, yp):
    """снять выступ с передней (−Y) панели тела (коробок с нутром) по его подошве x0…x1 × z0…z1 и заделать панель
    заподлицо; цвет — с соседнего большого треугольника той же панели. Повторный запуск ничего не меняет"""
    mw = body.matrix_world
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.transform(mw)

    def inside(p, m=0.004):
        return x0 - m < p.x < x1 + m and z0 - m < p.z < z1 + m and yp - 0.085 < p.y < yp + 0.06

    if not any(inside(v.co, -0.01) and v.co.y < yp - 0.02 for v in bm.verts):
        bm.free()
        return
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if inside(v.co, 0.03)], dist=1e-5)
    bm.normal_update()
    uvl = bm.loops.layers.uv.active
    src = max((f for f in bm.faces if f.normal.y < -0.8 and abs(f.calc_center_median().y - yp) < 0.012
               and not inside(f.calc_center_median()) and f.calc_center_median().z > z0 + 0.01 and (f.calc_center_median() - Vector(((x0 + x1) / 2, yp, z0))).length < 0.4),
              key=lambda f: f.calc_area())
    tri = [l[uvl].uv.copy() for l in src.loops]
    mid = sum(tri, Vector((0, 0))) / len(tri)
    rad = min((mid - (a + b) / 2).length for a, b in zip(tri, tri[1:] + tri[:1]))
    mi = src.material_index
    gone = [f for f in bm.faces if inside(f.calc_center_median())]
    rim = {e for f in gone for e in f.edges}
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    rim = [e for e in rim if e.is_valid and len(e.link_faces) == 1]
    new = [g for g in bmesh.ops.triangle_fill(bm, edges=rim, use_beauty=True, use_dissolve=False)['geom']
           if isinstance(g, bmesh.types.BMFace)]
    print('PLUG removed', len(gone), 'rim', len(rim), 'patch', len(new))
    assert new, 'панель не заделана'
    for f in new:
        f.material_index, f.smooth = mi, True
        f.normal_update()
        if f.normal.y > 0:
            f.normal_flip()
        for l in f.loops:
            d = Vector(((l.vert.co.x - (x0 + x1) / 2) / (x1 - x0), (l.vert.co.z - (z0 + z1) / 2) / (z1 - z0)))
            l[uvl].uv = mid + d * rad * 1.3
    bm.transform(mw.inverted())
    bm.to_mesh(body.data)
    bm.free()


def put(ident, build):
    body = load(ident)
    ar = Armor(body)
    wheels = {}
    for o in bpy.data.objects:
        if o.name.startswith('Wheel_') and o.type == 'MESH':
            P = [o.matrix_world @ v.co for v in o.data.vertices]
            lo = Vector([min(p[i] for p in P) for i in range(3)])
            hi = Vector([max(p[i] for p in P) for i in range(3)])
            wheels[o.name] = ((lo + hi) / 2, max(hi.y - lo.y, hi.z - lo.z) / 2, hi.x - lo.x)
    build(ar, wheels)
    mat = steel_atlas()
    bmesh.ops.recalc_face_normals(ar.bm, faces=ar.bm.faces[:])
    for p in ar.plugs:
        plug(body, *p)
    for x, z, w, h, depth in ar.slots:
        hole(body, x, z, w, h)
        ar.recess(x, z, w, h, depth)
    bmesh.ops.translate(ar.bm, vec=-body.matrix_world.translation, verts=ar.bm.verts)
    idx = len(body.data.materials)
    body.data.materials.append(mat)
    for f in ar.bm.faces:
        f.material_index = idx
    me = bpy.data.meshes.new('_a')
    ar.bm.to_mesh(me)
    lay = body.data.uv_layers.active.name
    me.uv_layers[0].name = lay
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.from_mesh(me)
    bm.to_mesh(body.data)
    bm.free()
    bpy.data.meshes.remove(me)
    finish(f'{ART}/export/{ident}.glb')
    print('EXPORTED', ident)


X, mX, mY = (1, 0, 0), (-1, 0, 0), (0, -1, 0)


def fenders(ar, wheels, names, a0=30, a1=150, gap=0.022):
    for nm in names:
        c, r, w = wheels[nm]
        ar.arch(c, r + gap, w + 0.03, a0, a1, t=0.022)


def cook3(ar, W):
    ar.plate((0.015, -0.2, 0.41), mY, 0.34, 0.22, 0.028)                  # нагрудник на корпусе
    ar.plate((-0.05, -0.12, 0.925), mY, 0.22, 0.13, 0.024)                # грудная пластина под головой
    ar.dome((-0.19, 0.04, 0.955), 0.1, 0.14, 0.095, -1)
    ar.dome((0.22, 0.07, 0.955), 0.1, 0.13, 0.095, 1)
    for x, s in ((-0.2, mX), (0.23, X)):                                  # щитки нижних углов
        ar.plate((x, -0.2, 0.235), mY, 0.11, 0.13, 0.024)
        for y in (-0.13, 0.36):
            ar.plate((x + (-0.06 if s == mX else 0.06), y, 0.235), s, 0.13, 0.13, 0.024)


def woodcutter3(ar, W):
    ar.plate((-0.035, 0.14, 0.61), mY, 0.3, 0.34, 0.03, taper=0.82)
    ar.dome((-0.21, 0.4, 1.12), 0.1, 0.21, 0.1, -1)
    ar.dome((0.23, 0.4, 1.12), 0.1, 0.21, 0.1, 1)
    fenders(ar, W, ('Wheel_FL', 'Wheel_FR', 'Wheel_RL', 'Wheel_RR'))
    ar.slots.append((0.0, 0.8, 0.2, 0.12, 0.035))                         # гнездо батареи, точка BatterySlot


def porter3(ar, W):
    ar.plate((0.0, -0.9, 0.33), mY, 0.6, 0.3, 0.032, taper=0.88)
    ar.dome((-0.35, -0.6, 1.53), 0.11, 0.2, 0.1, -1)
    ar.dome((0.36, -0.6, 1.53), 0.11, 0.2, 0.1, 1)
    fenders(ar, W, ('Wheel_FL', 'Wheel_FR', 'Wheel_RL', 'Wheel_RR'), 32, 148)
    ar.plate((-0.45, -0.1, 0.36), mX, 0.54, 0.26, 0.028)
    ar.plate((0.46, -0.27, 0.36), X, 0.2, 0.26, 0.028)
    ar.plate((0.46, 0.25, 0.36), X, 0.2, 0.26, 0.028)


def fisher3(ar, W):
    ar.plate((-0.01, -0.19, 0.17), mY, 0.46, 0.21, 0.028)
    for x, s, o in ((-0.36, mX, -1), (0.33, X, 1)):
        ar.plate((x, 0.05, 0.45), s, 0.22, 0.15, 0.028)                   # колено
        ar.plate((x, 0.45, 0.62), s, 0.3, 0.36, 0.028)                    # борт
        ar.dome((x - o * 0.02, 0.66, 1.33), 0.08, 0.13, 0.1, o)
    ar.plugs.append((-0.191, 0.099, 1.121, 1.284, 0.606))                 # передний коробок снят, панель заделана
    ar.slots.append((-0.045, 0.9, 0.2, 0.12, 0.035))                      # гнездо батареи на середине спины
    bpy.data.objects['BatterySlot'].location = (-0.045, 0.671, 0.9)


def fisher1(ar, W):
    ar.plate((0.045, -0.12, 0.125), mY, 0.46, 0.15, 0.018)
    ar.plate((-0.3, 0.27, 0.125), mX, 0.5, 0.15, 0.018)
    ar.plate((0.39, 0.27, 0.125), X, 0.5, 0.15, 0.018)


def porter1(ar, W):
    for x, s in ((-0.29, mX), (0.33, X)):
        ar.plate((x, 0.03, 0.76), s, 0.78, 0.2, 0.016, ch=0.22)
    ar.plate((0.0, -0.63, 0.365), mY, 0.34, 0.11, 0.016)


BUILD = {'worker_cook_3': cook3, 'worker_fisher_3': fisher3, 'worker_porter_3': porter3,
         'worker_woodcutter_3': woodcutter3, 'worker_fisher_1': fisher1, 'worker_porter_1': porter1}

if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for ident in (want or BUILD):
        put(ident, BUILD[ident])

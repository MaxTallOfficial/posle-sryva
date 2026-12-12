"""Общее для правок мест обыска (loot_*_fix.py IN OUT): выравнивание, разрезы, отделение дверец, новые детали.

Новые детали красятся в одну маленькую картинку-палитру: цвета сняты с текстуры самой модели."""
import bpy, bmesh, math, sys
import numpy as np
from mathutils import Matrix, Vector


def load():
    src, out = sys.argv[sys.argv.index('--') + 1:][:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    for o in [o for o in bpy.context.scene.objects if o.name.startswith('Icosphere')]:
        bpy.data.objects.remove(o)
    body = bpy.data.objects['Body']
    bpy.context.view_layer.update()
    world = body.matrix_world.copy()
    body.parent = None
    body.matrix_world = Matrix()
    body.data.transform(world)
    body.parent = bpy.data.objects[src.split('/')[-1][:-4]]
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(body.data)
    bm.free()
    if 'custom_normal' in body.data.attributes:
        body.data.attributes.remove(body.data.attributes['custom_normal'])
    return body, out


def coords(o):
    return np.array([v.co for v in o.data.vertices])


def bounds(o):
    p = coords(o)
    return Vector(p.min(0)), Vector(p.max(0))


def straighten(o, shear=False):
    """Ставит модель ровно: оси коробки берутся из нормалей её плоских стенок."""
    for _ in range(3):
        o.data.update()
        axes = []
        for i in range(3):
            total = Vector()
            for f in o.data.polygons:
                if abs(f.normal[i]) > 0.9:
                    total += f.normal * f.area * (1 if f.normal[i] > 0 else -1)
            axes.append(total.normalized())
        u, _s, vt = np.linalg.svd(np.array(axes).T)
        # shear: заодно убрать перекос (стенки не под прямым углом) — строки матрицы и есть нормали стенок
        a = np.array(axes) if shear else (u @ vt).T
        o.data.transform(Matrix(a.tolist()).to_4x4())


def ground(o):
    """Начало координат — середина низа."""
    lo, hi = bounds(o)
    o.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))


def bisect(o, co, no, clear=None, only=None):
    """Разрез плоскостью; clear='outer'|'inner' выбрасывает половину; only(face) — резать лишь эти грани."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    faces = [f for f in bm.faces if only is None or only(f)]
    geom = list({v for f in faces for v in f.verts} | {e for f in faces for e in f.edges}) + faces
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no,
                           clear_outer=clear == 'outer', clear_inner=clear == 'inner')
    bm.to_mesh(o.data)
    bm.free()


def take(o, pick, name):
    """Отделяет грани pick(центр, нормаль) в новый объект с тем же материалом."""
    new = o.copy()
    new.data = o.data.copy()
    new.name = name
    bpy.context.scene.collection.objects.link(new)
    for obj, keep in ((o, False), (new, True)):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.normal_update()
        kill = [f for f in bm.faces if pick(f.calc_center_median(), f.normal) != keep]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        bm.to_mesh(obj.data)
        bm.free()
    return new


def pivot(o, at, rz=0.0):
    """Переносит начало координат узла в точку at (ось петли), геометрию не сдвигает."""
    frame = Matrix.Translation(at) @ Matrix.Rotation(rz, 4, 'Z')
    o.data.transform(frame.inverted())
    o.parent = next(x for x in bpy.context.scene.objects if x.parent is None and x.type == 'EMPTY')
    o.matrix_parent_inverse = Matrix()
    o.matrix_basis = frame


class Paint:
    """Палитра новых деталей: 256×256, по клетке 64×64 на цвет, с лёгкими разводами."""

    def __init__(self, ident, colors):
        self.names = list(colors)
        rng = np.random.default_rng(7)
        px = np.zeros((256, 256, 4), np.float32)
        px[..., 3] = 1
        for i, name in enumerate(self.names):
            r, c = divmod(i, 4)
            blot = np.kron(rng.random((8, 8)), np.ones((8, 8)))
            blot = (blot + np.roll(blot, 3, 0) + np.roll(blot, 5, 1) + np.roll(blot, 4, (0, 1))) / 4
            px[r * 64:r * 64 + 64, c * 64:c * 64 + 64, :3] = np.clip(
                np.array(colors[name], np.float32) * (1 + (blot[..., None] - 0.5) * 0.22), 0, 1)
        img = bpy.data.images.new(f'{ident}_paint', 256, 256, alpha=True)
        img.pixels.foreach_set(px.ravel())
        img.pack()
        self.mat = bpy.data.materials.new(f'{ident}_paint')
        self.mat.use_nodes = True
        self.mat.use_backface_culling = False
        nodes = self.mat.node_tree.nodes
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = img
        bsdf = nodes['Principled BSDF']
        bsdf.inputs['Roughness'].default_value = 0.75
        self.mat.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])

    def uv(self, name, a, b):
        r, c = divmod(self.names.index(name), 4)
        return ((c * 64 + 6 + 52 * a) / 256, (r * 64 + 6 + 52 * b) / 256)


def mesh(name, faces, material, parent=None):
    """faces: список (вершины против часовой, их uv)."""
    verts, polys, uvs = [], [], []
    for pts, uv in faces:
        polys.append(range(len(verts), len(verts) + len(pts)))
        verts += [tuple(p) for p in pts]
        uvs += uv
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [list(p) for p in polys])
    layer = me.uv_layers.new(name='UVMap')
    for i, uv in enumerate(uvs):
        layer.data[i].uv = uv
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def quad(paint, color, a, b, c, d):
    return ([Vector(a), Vector(b), Vector(c), Vector(d)], [paint.uv(color, *t) for t in ((0, 0), (1, 0), (1, 1), (0, 1))])


def box(paint, color, lo, hi, skip=()):
    """Грани ящика наружу; skip — из '-x +x -y +y -z +z'."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    sides = {'-y': ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)),
             '+y': ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)),
             '-x': ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)),
             '+x': ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)),
             '+z': ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)),
             '-z': ((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0))}
    return [quad(paint, color, *p) for k, p in sides.items() if k not in skip]


def rod(paint, color, path, radius, n=8, caps=True):
    """Труба по ломаной path."""
    rings, faces = [], []
    pts = [Vector(p) for p in path]
    side = None
    for i, p in enumerate(pts):
        t = ((pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])).normalized()
        side = t.orthogonal().normalized() if side is None else (side - t * side.dot(t)).normalized()
        up = t.cross(side)
        rings.append([p + (side * math.cos(2 * math.pi * k / n) + up * math.sin(2 * math.pi * k / n)) * radius
                      for k in range(n)])
    for i in range(len(rings) - 1):
        for k in range(n):
            j = (k + 1) % n
            faces.append(([rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]],
                          [paint.uv(color, k / n, 0), paint.uv(color, (k + 1) / n, 0),
                           paint.uv(color, (k + 1) / n, 1), paint.uv(color, k / n, 1)]))
    if caps:
        for ring in (rings[0][::-1], rings[-1]):
            faces.append((ring, [paint.uv(color, 0.5 + 0.4 * math.cos(2 * math.pi * k / n),
                                          0.5 + 0.4 * math.sin(2 * math.pi * k / n)) for k in range(n)]))
    return faces


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def save(out):
    for m in {o.data for o in bpy.context.scene.objects if o.type == 'MESH'}:
        m.set_sharp_from_angle(angle=math.radians(35))  # после сварки нормали смяты: острые рёбра заново
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_image_format='AUTO')
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in bpy.context.scene.objects if o.type == 'MESH' for v in o.data.vertices]
    print('FIXED dims', [round(max(p[i] for p in pts) - min(p[i] for p in pts), 3) for i in range(3)],
          'z0', round(min(p.z for p in pts), 3),
          'tris', sum(len(p.vertices) - 2 for o in bpy.context.scene.objects if o.type == 'MESH' for p in o.data.polygons))


def sample(o, pred):
    """Средний цвет текстуры по граням, где pred(центр, нормаль)."""
    img = next(n.image for n in o.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    uv = o.data.uv_layers.active.data
    got = []
    for f in o.data.polygons:
        if pred(f.center, f.normal):
            u = sum((uv[i].uv for i in f.loop_indices), Vector((0, 0))) / len(f.loop_indices)
            got.append(px[int(u.y % 1 * (h - 1)), int(u.x % 1 * (w - 1)), :3])
    return [float(v) for v in np.median(np.array(got), 0)]

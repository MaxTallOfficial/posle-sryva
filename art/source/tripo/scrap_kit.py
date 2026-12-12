"""Общее для мест разбора Свалки (scrap_*_fix.py IN OUT): новые детали с фактурой, вырезанной из картинки вещи.

mat(ident, имя, рамка в долях картинки, размер плитки в метрах) → материал; box / tube / sheet строят детали
с развёрткой в метрах. Остальное (загрузка, разрезы, выгрузка) — loot_kit."""
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
from loot_kit import load, save, join, bisect, coords, bounds  # noqa: F401

CONCEPT = os.path.abspath(HERE + '/../../concept/tripo')
rnd = random.Random(11)
_PX = {}


def scene(ident):
    """Пустая сцена с корнем — для вещей, которые строятся с нуля. Возвращает выходной путь."""
    out = sys.argv[sys.argv.index('--') + 1:][-1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _PX.clear()
    root_ = bpy.data.objects.new(ident, None)
    bpy.context.scene.collection.objects.link(root_)
    return out


def root():
    return next(o for o in bpy.context.scene.objects if o.parent is None and o.type == 'EMPTY')


def concept(ident):
    if ident not in _PX:
        img = bpy.data.images.load(f'{CONCEPT}/{ident}/concept.png')
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        _PX[ident] = px.reshape(h, w, 4)[::-1].copy()          # строка 0 — верх картинки
        bpy.data.images.remove(img)
    return _PX[ident]


def mat(ident, name, rect, tile, gain=1.0, tint=None, size=256, rough=0.78):
    """Материал из куска картинки rect=(x0, y0, x1, y1) в долях; tile — сколько метров занимает кусок (u, v).
    Кусок отражается по обеим осям, чтобы плитка стыковалась без швов."""
    a = concept(ident)
    h, w = a.shape[:2]
    c = a[int(rect[1] * h):int(rect[3] * h), int(rect[0] * w):int(rect[2] * w), :3]
    half = size // 2

    def shrink(arr, axis, n):
        ss = 4
        idx = ((np.arange(n * ss) + 0.5) * arr.shape[axis] / (n * ss)).astype(int)
        arr = np.take(arr, idx, axis)
        shape = arr.shape[:axis] + (n, ss) + arr.shape[axis + 1:]
        return arr.reshape(shape).mean(axis + 1)
    c = shrink(shrink(c, 0, half), 1, half)
    c = np.concatenate([c, c[:, ::-1]], 1)
    c = np.concatenate([c, c[::-1]], 0)
    if tint is not None:                                         # перекрасить в нужный тон, рисунок оставить
        lum = c.mean(2, keepdims=True)
        c = np.array(tint, np.float32) * (lum / lum.mean())
    px = np.ones((size, size, 4), np.float32)
    px[..., :3] = np.clip(c * gain, 0, 1)[::-1]
    return image_mat(f'{ident}_{name}', px, (tile[0] * 2, tile[1] * 2), rough)


def image_mat(name, px, tile, rough=0.78):
    n = px.shape[0]
    img = bpy.data.images.new(name, n, n, alpha=True)
    img.pixels.foreach_set(px.astype(np.float32).ravel())
    img.pack()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    nodes = m.node_tree.nodes
    t = nodes.new('ShaderNodeTexImage')
    t.image = img
    b = nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    m['tile'] = tile
    return m


def flat(name, color, spread=0.12):
    """Ровный цвет с лёгкими разводами."""
    g = np.random.default_rng(5)
    b = np.kron(g.random((8, 8)), np.ones((8, 8)))
    b = (b + np.roll(b, 3, 0) + np.roll(b, 5, 1) + np.roll(b, 4, (0, 1))) / 4
    px = np.ones((64, 64, 4), np.float32)
    px[..., :3] = np.clip(np.array(color) * (1 + (b[..., None] - 0.5) * spread * 2), 0, 1)
    return image_mat(name, px, (0.6, 0.6))


def obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = root()
    return o


def box_uv(bm, faces, tile, long=None, shift=None):
    uvl = bm.loops.layers.uv.get('UVMap') or bm.loops.layers.uv.new('UVMap')
    du, dv = shift or (rnd.random(), rnd.random())
    for f in faces:
        f.normal_update()
        n = max(range(3), key=lambda i: abs(f.normal[i]))
        j, k = [i for i in range(3) if i != n]
        if long == k:
            j, k = k, j
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co[j] / tile[0] + du, lp.vert.co[k] / tile[1] + dv)


def box(name, size, at, material, rot=(0, 0, 0), bevel=0.012, long=None, edge=None, inner=None):
    """Брус с фаской. edge — материал верхних фасок (протёртые кромки); inner(нормаль) → True — грани берут inner[1]."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type='OFFSET', segments=1, profile=0.5,
                        affect='EDGES', clamp_overlap=True)
    bm.normal_update()
    if long is None:
        long = max(range(3), key=lambda i: size[i])
    box_uv(bm, bm.faces, material['tile'], long)
    mats = [material]
    if edge:
        mats.append(edge)
        for f in bm.faces:
            n = f.normal
            if max(abs(c) for c in n) < 0.9 and n.z > 0.4:
                f.material_index = 1
    if inner:
        mats.append(inner[1])
        for f in bm.faces:
            if inner[0](f.normal):
                f.material_index = len(mats) - 1
    frame = Matrix.Translation(at) @ euler(rot)
    bm.transform(frame)
    return obj(name, bm, mats)


def euler(rot):
    return (Matrix.Rotation(math.radians(rot[2]), 4, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 4, 'Y')
            @ Matrix.Rotation(math.radians(rot[0]), 4, 'X'))


def grid(name, rows, material, uvs, thick=0.0, mats=None, pick=None):
    """Поверхность по сетке точек rows[i][j]; uvs[i][j] — метры; thick > 0 — вторая сторона и кромки (лист)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    tile = material['tile']
    R = [[Vector(p) for p in r] for r in rows]
    ni, nj = len(R), len(R[0])
    top = [[bm.verts.new(p) for p in r] for r in R]

    def face(verts, keys, mi=0):
        f = bm.faces.new(verts)
        f.material_index = mi
        for lp, (i, j) in zip(f.loops, keys):
            lp[uvl].uv = (uvs[i][j][0] / tile[0], uvs[i][j][1] / tile[1])
        return f
    for i in range(ni - 1):
        for j in range(nj - 1):
            keys = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            face([top[a][b] for a, b in keys], keys, pick(i, j) if pick else 0)
    if thick:
        bm.normal_update()
        low = [[bm.verts.new(top[i][j].co - top[i][j].normal * thick) for j in range(nj)] for i in range(ni)]
        for i in range(ni - 1):
            for j in range(nj - 1):
                keys = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
                face([low[a][b] for a, b in keys], keys)
        ring = ([(i, 0) for i in range(ni)] + [(ni - 1, j) for j in range(1, nj)]
                + [(i, nj - 1) for i in range(ni - 2, -1, -1)] + [(0, j) for j in range(nj - 2, 0, -1)])
        for k, a in enumerate(ring):
            b = ring[(k + 1) % len(ring)]
            face([top[a[0]][a[1]], low[a[0]][a[1]], low[b[0]][b[1]], top[b[0]][b[1]]], (a, a, b, b))
    bm.normal_update()
    return obj(name, bm, mats or [material])


def tube(name, p0, p1, r, material, wall=0.012, n=10, inside=None, segs=1):
    """Труба с открытыми торцами (стенка wall; wall=0 — сплошной пруток с крышками)."""
    p0, p1 = Vector(p0), Vector(p1)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    tile = material['tile']
    z = (p1 - p0).normalized()
    x = z.orthogonal().normalized()
    y = z.cross(x)
    L = (p1 - p0).length
    du = rnd.random()

    def ring(t, rad):
        c = p0.lerp(p1, t)
        return [bm.verts.new(c + (x * math.cos(2 * math.pi * k / n) + y * math.sin(2 * math.pi * k / n)) * rad)
                for k in range(n)]

    def face(vs, uv, mi=0):
        f = bm.faces.new(vs)
        f.material_index = mi
        for lp, c in zip(f.loops, uv):
            lp[uvl].uv = (c[0] / tile[0] + du, c[1] / tile[1])
    step = 2 * math.pi * r / n
    outer = [ring(i / segs, r) for i in range(segs + 1)]
    for i in range(segs):
        for k in range(n):
            j = (k + 1) % n
            face([outer[i][k], outer[i][j], outer[i + 1][j], outer[i + 1][k]],
                 [(L * i / segs, k * step), (L * i / segs, (k + 1) * step), (L * (i + 1) / segs, (k + 1) * step),
                  (L * (i + 1) / segs, k * step)])
    if wall:
        a, b = ring(0, r - wall), ring(1, r - wall)
        mi = 1 if inside else 0
        for k in range(n):
            j = (k + 1) % n
            face([a[j], a[k], b[k], b[j]], [(0, (k + 1) * step), (0, k * step), (L, k * step), (L, (k + 1) * step)], mi)
            face([outer[0][j], outer[0][k], a[k], a[j]], [(0, 0), (step, 0), (step, wall), (0, wall)])
            face([outer[-1][k], outer[-1][j], b[j], b[k]], [(0, 0), (step, 0), (step, wall), (0, wall)])
    else:
        for vs in (outer[0][::-1], outer[-1]):
            face(vs, [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)])
    bm.normal_update()
    return obj(name, bm, [material, inside] if inside else [material])


def point(name, at):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.parent = root()
    e.location = at
    return e


def assemble(parts, name='Body', smooth=None):
    """Соединяет детали в один меш-узел под корнем. smooth — кузов из генерации: острыми только крутые изломы
    (свои нормали Tripo после сварки потеряны); у новых деталей острые от 35°."""
    for o in parts:
        o.data.set_sharp_from_angle(angle=math.radians(80 if o is smooth else 35))
    o = join(parts, name) if len(parts) > 1 else parts[0]
    o.name = name
    o.data.name = name
    return o


def export(out):
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_image_format='AUTO')
    bpy.context.view_layer.update()
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    pts = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
    print('FIXED', bpy.path.basename(out), 'dims', [round(max(p[i] for p in pts) - min(p[i] for p in pts), 3) for i in range(3)],
          'z0', round(min(p.z for p in pts), 3), 'tris', sum(len(p.vertices) - 2 for o in ms for p in o.data.polygons))


def brick_stack(cx, cy, brick, mortar, h=0.18, w=0.36, bevel=0.008):
    """Стопка кирпичей: три ряда, средний из двух половинок (как на картинке)."""
    out = []
    c = h / 3
    for i in range(3):
        z = c * i + c / 2
        if i == 1:
            for s in (-1, 1):
                out.append(box('brick', (w / 2 - 0.012, w - 0.02, c - 0.006), (cx + s * w / 4, cy, z), brick,
                               rot=(0, 0, rnd.uniform(-2, 2)), bevel=bevel, long=0))
        else:
            out.append(box('brick', (w, w - 0.008, c - 0.004), (cx, cy, z), brick, rot=(0, 0, rnd.uniform(-2, 2)),
                           bevel=bevel, long=0))
    out.append(box('mortar', (w - 0.05, w - 0.06, h - 0.02), (cx, cy, h / 2 - 0.005), mortar, bevel=0))
    return out


def delete(o, pick):
    """Удаляет грани, у которых pick(грань bmesh) истинно, и затягивает получившиеся дыры."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if pick(f)], context='FACES')
    cap(bm)
    bm.to_mesh(o.data)
    bm.free()


def cap(bm):
    """Затягивает открытые края, развёртку берёт с соседних граней."""
    edges = [e for e in bm.edges if len(e.link_faces) == 1]
    if not edges:
        return
    uvl = bm.loops.layers.uv.active
    near = {}
    for e in edges:
        for v in e.verts:
            lp = next(l for l in v.link_loops)
            near[v] = lp[uvl].uv.copy()
    new = bmesh.ops.holes_fill(bm, edges=edges, sides=0)['faces']
    for f in new:
        uv = sum((near.get(v, Vector((0, 0))) for v in f.verts), Vector((0, 0))) / len(f.verts)
        for lp in f.loops:
            lp[uvl].uv = uv + (near.get(lp.vert, uv) - uv) * 0.05


def assign(o, pick, material):
    """Грани pick(грань) получают другой материал и развёртку по коробке."""
    o.data.materials.append(material)
    k = len(o.data.materials) - 1
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    faces = [f for f in bm.faces if pick(f)]
    for f in faces:
        f.material_index = k
    box_uv(bm, faces, material['tile'], shift=(0, 0))
    bm.to_mesh(o.data)
    bm.free()
    return len(faces)


def open_edges(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    n = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    bm.free()
    return n


def channel(L, W, side, z0, h, web, dark, edge, flange=0.13, rivets=None):
    """Лонжерон-швеллер вдоль X: side −1/+1 — по какую сторону от оси; открыт внутрь, внутренность тёмная."""
    out = []
    inner = -side
    yc = side * (W / 2 - 0.01 - flange / 2)
    yw = side * (W / 2 - 0.01 - 0.02)
    shade = (lambda n: n.y * inner > 0.9, dark)
    out.append(box('web', (L - 0.006, 0.04, h - 0.01), (0, yw, z0 + h / 2), web, bevel=0.008, long=0, inner=shade))
    out.append(box('flange_top', (L, flange, 0.05), (0, yc, z0 + h - 0.025), web, bevel=0.017, long=0, edge=edge,
                   inner=(lambda n: n.z < -0.9, dark)))
    out.append(box('flange_low', (L, flange, 0.045), (0, yc, z0 + 0.0225), web, bevel=0.012, long=0,
                   inner=(lambda n: n.z > 0.9, dark)))
    if rivets:
        m, xs = rivets
        for x in xs:
            for z in (z0 + 0.08, z0 + h - 0.085):
                out.append(tube('rivet', (x, side * (W / 2 - 0.03), z), (x, side * (W / 2), z), 0.024, m, wall=0, n=8))
    return out

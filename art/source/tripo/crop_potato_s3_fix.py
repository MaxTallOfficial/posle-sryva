"""Картофель, стадия 3, пересобран (приёмка 56: брак — приземистая розетка вместо высокого куста): 4 стебля из одной
точки, на каждом 3 пары крупных овальных листьев, 0,6 × 0,6 × 0,75 м. Фактура листа — от модели: передний лист
снят ортографически вдоль своей нормали и наложен на листовые пластины.
art/source/lib/brun.sh art/source/tripo/crop_potato_s3_fix.py"""
import os, sys, math, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils.bvhtree import BVHTree
from fix56_build import *
from fix56_kit import raw


def leaf_shot():
    """снимок переднего листа исходной модели -> массив h×w×3 (обрезан по листу, фон залит средним цветом)"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=raw('crop_potato_s3'))
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    body = bpy.data.objects['Body']
    me, mw = body.data, body.matrix_world
    tree = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    e = math.radians(10)
    view = Vector((0, -math.cos(e), math.sin(e)))
    up = Vector((0, math.sin(e), math.cos(e)))
    o = Vector((0, 0, 0.35)) + up * -0.11 + view * 5
    hit = tree.ray_cast(o, -view)
    assert hit[0] is not None
    p = hit[0]
    ns = [Vector(n) for loc, n, i, d in tree.find_nearest_range(p, 0.05) if Vector(n).dot(view) > 0.3]
    n = sum(ns, Vector()).normalized()
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale, cam.clip_start, cam.clip_end = 'ORTHO', 0.34, 0.9, 1.05
    co = bpy.data.objects.new('c', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    co.location = p + n * 1.0
    co.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type = 'FLAT', 'TEXTURE'
    sc.view_settings.view_transform = 'Standard'
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 512
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filepath = os.path.join(tempfile.mkdtemp(), 'leaf.png')
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath)
    a = np.array(im.pixels[:], np.float32).reshape(512, 512, 4)[::-1]
    mask = a[..., 3] > 0.9
    # связное пятно под центром кадра
    seen = np.zeros_like(mask)
    ys, xs = np.nonzero(mask)
    k = np.argmin((ys - 256) ** 2 + (xs - 256) ** 2)
    st = [(ys[k], xs[k])]
    seen[ys[k], xs[k]] = True
    while st:
        y, x = st.pop()
        for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= yy < 512 and 0 <= xx < 512 and mask[yy, xx] and not seen[yy, xx]:
                seen[yy, xx] = True
                st.append((yy, xx))
    ys, xs = np.nonzero(seen)
    rgb = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1, :3].copy()
    m = seen[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    mean = rgb[m].mean(0)
    m &= rgb.sum(-1) > 0.72 * mean.sum()      # тени соседних листьев у черешка — в средний цвет
    mean = rgb[m].mean(0)
    rgb[~m] = mean
    print('LEAF px', rgb.shape, 'mean', [round(float(v), 3) for v in mean])
    return rgb, mean


rgb, mean = leaf_shot()


def paint_leaf(w, h):
    yy = np.linspace(0, rgb.shape[0] - 1, h).astype(int)
    xx = np.linspace(0, rgb.shape[1] - 1, w).astype(int)
    return np.clip(rgb[yy][:, xx] * np.array((0.92, 0.95, 0.9), np.float32), 0, 1)


def paint_stem(w, h):
    g = np.linspace(1.15, 0.7, h)[:, None, None]
    s = 1 + 0.12 * np.sin(np.linspace(0, 9 * math.pi, w))[None, :, None]
    return np.clip(np.zeros((h, w, 3), np.float32) + mean * np.array((1.0, 1.05, 0.85)) * g * s, 0, 1)


root = begin('crop_potato_s3')
mat, R = atlas('crop_potato_s3', (640, 512), {}, painted={'leaf': ((0, 0, 512, 512), paint_leaf),
                                                          'stem': ((512, 0, 640, 512), paint_stem)}, rough=0.8)
bm = new_bm()
lay = bm.loops.layers.uv.active


def stem(path, r0, r1, sides):
    side, cap_, L, rings = tube(bm, path, r0, sides, True, lambda i: r0 + (r1 - r0) * i / (len(path) - 1))
    for f in side + cap_:
        for l in f.loops:
            v = l.vert.co
            l[lay].uv = uvr(R, 'stem', (math.atan2(v.y - path[0].y, v.x - path[0].x) / math.tau) % 1, 1 - v.z / 0.75)


def blade(base, d, length, width, up):
    """овальный лист: от base вдоль d, сложен по средней жилке, кончик чуть опущен"""
    d = d.normalized()
    side = d.cross(up).normalized()
    nrm = side.cross(d).normalized()
    rows = []
    for u, k in ((0.0, 0.10), (0.12, 0.66), (0.32, 0.96), (0.55, 1.0), (0.77, 0.80), (0.92, 0.46), (1.0, 0.0)):
        c = base + d * (length * u) + nrm * (0.022 * math.sin(math.pi * u * 0.85) - 0.028 * u ** 2)
        if k == 0.0:
            rows.append([(bm.verts.new(c), 0.5, u)])
            continue
        w = width / 2 * k
        rows.append([(bm.verts.new(c - side * w + nrm * 0.010 * k), 0.5 - 0.42 * k, u),
                     (bm.verts.new(c - nrm * 0.006), 0.5, u),
                     (bm.verts.new(c + side * w + nrm * 0.010 * k), 0.5 + 0.42 * k, u)])
    for a, b in zip(rows, rows[1:]):
        quads = [(a[0], a[1], b[1], b[0]), (a[1], a[2], b[2], b[1])] if len(b) == 3 else \
                [(a[0], a[1], b[0]), (a[1], a[2], b[0])]
        for q in quads:
            f = bm.faces.new([v for v, s, t in q])
            for l, (v, s, t) in zip(f.loops, q):
                l[lay].uv = uvr(R, 'leaf', 0.08 + 0.84 * s, 0.1 + 0.82 * t, pad=1)


Z = Vector((0, 0, 1))
for i, (ax, top) in enumerate(((0.0, 0.66), (math.pi / 2, 0.71), (math.pi, 0.64), (-math.pi / 2, 0.69))):
    ax += math.radians(20)
    out = Vector((math.cos(ax), math.sin(ax), 0))
    path = [out * 0.012, out * 0.04 + Z * top * 0.3, out * 0.085 + Z * top * 0.66, out * 0.14 + Z * top]
    stem(path, 0.024, 0.01, 8)

    def on_stem(t):
        k = min(int(t * 3), 2)
        return path[k].lerp(path[k + 1], t * 3 - k)

    for j, (t, size) in enumerate(((0.45, 1.0), (0.72, 0.95), (0.97, 0.86))):
        turn = ax + math.pi / 2 + (0.55, -0.35, 0.3)[j] * (1 if i % 2 else -1)
        for sgn in (1, -1):
            a = turn if sgn > 0 else turn + math.pi
            h = Vector((math.cos(a), math.sin(a), 0))
            # наружу от куста чуть сильнее, чем внутрь
            h = (h + out * 0.45).normalized()
            d = h + Z * ((0.35, 0.5, 0.75)[j] + random.uniform(-0.1, 0.1))
            p0 = on_stem(t)
            p1 = p0 + d.normalized() * 0.035
            stem([p0, p1], 0.006, 0.004, 5)
            blade(p1, d, 0.175 * size, 0.125 * size, Z)

# точный размер по записи
P = [v.co for v in bm.verts]
lo = [min(p[i] for p in P) for i in range(3)]
hi = [max(p[i] for p in P) for i in range(3)]
for v in bm.verts:
    v.co.x *= 0.6 / (hi[0] - lo[0])
    v.co.y *= 0.6 / (hi[1] - lo[1])
    v.co.z = v.co.z * 0.75 / hi[2] if v.co.z > 0 else 0.0
mesh(bm, 'Body', mat, root)
finish_build('crop_potato_s3', root, angle=60)

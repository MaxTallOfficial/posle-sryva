"""Общие куски для правок пачки 6Б (бункер): текстура с картинки, атлас, проекции UV, сборка и выгрузка.

Картинка concept.png читается как есть (без перевода цвета), куски граней выпрямляются по 4 углам
(билинейно) и раскладываются по атласу. Строки массивов — сверху вниз, при записи переворачиваются.
"""
import bpy, bmesh, os
import numpy as np
from mathutils import Vector
from split_kit import load, node, empty, check_open
from tools8a_kit import save_tex

TRIPO = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo')


def concept(ident):
    im = bpy.data.images.load(f'{TRIPO}/{ident}/concept.png'); W, H = im.size
    px = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(px)
    return px.reshape(H, W, 4)[::-1, :, :3].copy()


def rect(img, TL, TR, BL, BR, W, H):
    """четырёхугольник картинки (углы в пикселях x, y) → W×H, билинейно"""
    TL, TR, BL, BR = (np.array(p, np.float32) for p in (TL, TR, BL, BR))
    u, v = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
    P = lambda i: (1 - u) * (1 - v) * TL[i] + u * (1 - v) * TR[i] + (1 - u) * v * BL[i] + u * v * BR[i]
    X, Y = P(0) - 0.5, P(1) - 0.5
    x0 = np.clip(np.floor(X).astype(int), 0, img.shape[1] - 2); y0 = np.clip(np.floor(Y).astype(int), 0, img.shape[0] - 2)
    fx = np.clip(X - x0, 0, 1)[..., None]; fy = np.clip(Y - y0, 0, 1)[..., None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
            + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)


def crop(img, x0, y0, x1, y1, W, H):
    """прямоугольник картинки → W×H"""
    return rect(img, (x0, y0), (x1, y0), (x0, y1), (x1, y1), W, H)


def blur(a, r):
    if r < 1: return a
    k = 2 * r + 1; p = np.pad(a, ((r, r), (r, r), (0, 0)), mode='edge')
    c = np.cumsum(np.cumsum(p, 0), 1); c = np.pad(c, ((1, 0), (1, 0), (0, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


class Atlas:
    def __init__(self, size):
        self.S = size; self.A = np.zeros((size, size, 3), np.float32); self.R = {}

    def put(self, name, box, patch):
        x0, y0, x1, y1 = box; self.R[name] = box
        self.A[y0:y1, x0:x1] = crop(patch, 0, 0, patch.shape[1], patch.shape[0], x1 - x0, y1 - y0)

    def fill(self, name, box, rgb):
        x0, y0, x1, y1 = box; self.R[name] = box; self.A[y0:y1, x0:x1] = rgb

    def uv(self, name, s, t, pad=1.0):
        x0, y0, x1, y1 = self.R[name]; s = min(max(s, 0.0), 1.0); t = min(max(t, 0.0), 1.0)
        return ((x0 + pad + s * (x1 - x0 - 2 * pad)) / self.S, 1 - (y0 + pad + t * (y1 - y0 - 2 * pad)) / self.S)

    def proj(self, bm, faces, name, fn):
        """fn(co) → (s, t) в долях куска name (t сверху вниз)"""
        uvl = bm.loops.layers.uv.active
        for f in faces:
            for l in f.loops: l[uvl].uv = self.uv(name, *fn(l.vert.co))

    def save(self, mat, path):
        tex = np.ones((self.S, self.S, 4), np.float32); tex[:, :, :3] = self.A[::-1]
        im = save_tex(mat, tex, path); im.pack(); os.remove(path)          # картинка внутри .glb, файл не нужен


def dump(a, path):
    """отладка: массив сверху вниз → PPM"""
    a = (np.clip(a, 0, 1) * 255).astype(np.uint8); h, w = a.shape[:2]
    with open(path, 'wb') as f: f.write(b'P6 %d %d 255\n' % (w, h)); f.write(a.tobytes())


def newbm():
    b = bmesh.new(); b.loops.layers.uv.new('UVMap'); return b


def outward(bm, faces):
    """замкнутый кусок: нормали наружу по знаку объёма (recalc у тонких коробок иногда ошибается)"""
    faces = list(faces); v = 0.0
    for f in faces:
        P = [l.vert.co for l in f.loops]
        for i in range(1, len(P) - 1): v += P[0].dot(P[i].cross(P[i + 1]))
    if v < 0: bmesh.ops.reverse_faces(bm, faces=faces)
    return faces


def axis_of(f):
    n = f.normal; a = max(range(3), key=lambda i: abs(n[i]))
    return 'xyz'[a] + ('+' if n[a] > 0 else '-')


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def build(root, mat, parts, points, out):
    """parts: {имя: (bm, начало)}; points: {имя: (x, y, z)} — всё в координатах модели"""
    for o in list(bpy.data.objects):
        if o is not root: bpy.data.objects.remove(o)
    root.location = (0, 0, 0)
    for nm, (b, piv) in parts.items():
        bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
        check_open(nm, b); node(b, nm, [mat], root, Vector(piv))
    for nm, p in points.items():
        if nm not in parts: empty(nm, root, Vector(p))
    for m in bpy.data.materials: m.use_backface_culling = False
    bpy.context.view_layer.update()
    ms = [o for o in bpy.data.objects if o.type == 'MESH']
    print('TRIS', {o.name: tri_count(o) for o in ms}, sum(tri_count(o) for o in ms))
    P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
    print('BOX', [round(min(p[i] for p in P), 3) for i in range(3)], [round(max(p[i] for p in P), 3) for i in range(3)])
    for o in bpy.data.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_image_format='AUTO')
    print('EXPORTED', out)

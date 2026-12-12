"""Общее для правок декора Свалки (dump_van_fix.py, dump_ev_fix.py, deco_rubbish_c_fix.py): модель после finish.py,
пиксели карты цвета, позиция каждого пикселя на поверхности (для покраски по месту), выгрузка."""
import bpy, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def load():
    a = sys.argv[sys.argv.index('--') + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
    o = bpy.data.objects['Body']; im = next(i for i in bpy.data.images if i.size[0])
    W, H = im.size; px = np.array(im.pixels[:], np.float32).reshape(H, W, 4)     # строка 0 — низ (v = 0)
    return o, im, px, a[1]


def scale_to(o, y, z):
    """растянуть по глубине и высоте до y × z м (длина уже задана finish.py)"""
    P = np.array([v.co for v in o.data.vertices]); d = P.max(0) - P.min(0)
    for v in o.data.vertices: v.co.y *= y / d[1]; v.co.z *= z / d[2]
    o.data.update()


def bvh(o):
    o.data.calc_loop_triangles()
    return BVHTree.FromPolygons([v.co for v in o.data.vertices], [list(t.vertices) for t in o.data.loop_triangles])


def raster(o, size):
    """(номер треугольника или −1, позиция 3D) для каждого пикселя карты"""
    W, H = size; me = o.data; me.calc_loop_triangles(); uv = me.uv_layers.active.data
    ids = np.full((H, W), -1, np.int32); pos = np.zeros((H, W, 3), np.float32)
    for k, t in enumerate(me.loop_triangles):
        q = np.array([[uv[l].uv.x * W, uv[l].uv.y * H] for l in t.loops]); p = np.array([me.vertices[v].co for v in t.vertices])
        x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1 + 1, W), min(y1 + 1, H)
        M = np.array([q[1] - q[0], q[2] - q[0]]).T
        if x1 <= x0 or y1 <= y0 or abs(np.linalg.det(M)) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        b = np.linalg.solve(M, np.stack([X.ravel() - q[0][0], Y.ravel() - q[0][1]])).T
        s = ((b[:, 0] >= -.01) & (b[:, 1] >= -.01) & (b.sum(1) <= 1.01)).reshape(X.shape)
        P = (p[0] + b[:, :1] * (p[1] - p[0]) + b[:, 1:] * (p[2] - p[0])).reshape(X.shape + (3,))
        ids[y0:y1, x0:x1][s] = k; pos[y0:y1, x0:x1][s] = P[s]
    return ids, pos


def bleed(mask, covered, n=4):
    """расширить маску в пустые поля развёртки, не залезая на чужие острова"""
    m = mask.copy()
    for _ in range(n):
        g = m.copy(); g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = m | (g & ~covered)
    return m


def save(im, px, out):
    im.pixels[:] = px.ravel(); im.update(); im.pack()
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_image_format='AUTO')
    P = np.array([v.co for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices])
    print('FIXED', out.rsplit('/', 1)[1], [round(float(v), 3) for v in P.max(0) - P.min(0)], 'низ', round(float(P[:, 2].min()), 3))

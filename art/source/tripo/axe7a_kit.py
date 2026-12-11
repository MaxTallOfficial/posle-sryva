"""Общие куски для пачки 7А (tool_axe_2, tool_axe_3, tool_pick_2): перекраска дерева и клеймо на текстуре Tripo.

wood_recolor(px, mask, sat, target, k): пиксели mask (дерево) — насыщенность ×sat, среднее сдвинуто к target на долю k.
stamp(px, bm, p, n, size, ...): клеймо кузнеца рисуется в текстуре вокруг точки p поверхности (n — нормаль наружу):
  тёмный вдавленный треугольник с наковальней внутри и светлой кромкой снизу-справа (рельеф светом), без букв.
"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from split_kit import UVSource


def wood_recolor(px, mask, sat=0.75, target=(0x96 / 255, 0x6B / 255, 0x49 / 255), k=0.6):
    rgb = px[..., :3]; W = rgb[mask]
    if not len(W): return 0
    mx = W.max(1, keepdims=True); mn = W.min(1, keepdims=True); grey = (mx + mn) / 2
    W = grey + (W - grey) * sat
    W = W + (np.array(target, np.float32) - W.mean(0)) * k
    rgb[mask] = np.clip(W, 0, 1); px[..., :3] = rgb
    return int(mask.sum())


def uv_frame(uvs, p, a1, a2, d=0.004):
    """UV точки p и производные UV по метру вдоль a1, a2 (касательные); из разностей вперёд и назад берётся меньшая —
    у шва UV одна из них огромная"""
    u0 = np.array(uvs.at(p))
    def der(a):
        f = (np.array(uvs.at(p + a * d)) - u0) / d; b = (u0 - np.array(uvs.at(p - a * d))) / d
        return f if np.linalg.norm(f) <= np.linalg.norm(b) else b
    return u0, der(a1), der(a2)


def _shape(s, t):
    """клеймо в долях стороны: треугольник вершиной вниз (кайма) и наковальня внутри; t вверх"""
    inside = (t < 0.3) & (t > -0.55) & (np.abs(s) < (t + 0.55) * 0.6)
    inner = (t < 0.18) & (t > -0.38) & (np.abs(s) < (t + 0.38) * 0.6 - 0.02)
    anvil = ((np.abs(t + 0.02) < 0.05) & (np.abs(s) < 0.22)) | ((np.abs(s) < 0.05) & (t < 0.0) & (t > -0.2))
    return (inside & ~inner) | (inner & anvil)


def stamp(px, bm, p, n, size=0.018, up=Vector((0, 0, 1))):
    """клеймо вокруг точки p поверхности (n — нормаль наружу), size — сторона, метры. Рисуется по граням: для каждого
    текселя под UV ближних граней считается точка поверхности, поэтому швы UV и мелкие острова не мешают."""
    import bmesh
    from mathutils.geometry import closest_point_on_tri
    H, W = px.shape[:2]; p = Vector(p); n = Vector(n).normalized()
    a2 = (up - n * up.dot(n)).normalized(); a1 = a2.cross(n)
    T = bm.copy(); bmesh.ops.triangulate(T, faces=T.faces[:]); uvl = T.loops.layers.uv.active; cnt = 0
    for f in T.faces:
        P = [l.vert.co for l in f.loops]
        if (closest_point_on_tri(p, *P) - p).length > size * 0.9: continue          # без проверки нормали: у Tripo бывают вывернутые грани
        U = np.array([(l[uvl].uv.x * W, l[uvl].uv.y * H) for l in f.loops])
        x0, x1 = int(max(U[:, 0].min() - 1, 0)), int(min(U[:, 0].max() + 2, W)); y0, y1 = int(max(U[:, 1].min() - 1, 0)), int(min(U[:, 1].max() + 2, H))
        if x1 <= x0 or y1 <= y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        A, B, C = U; d = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
        if abs(d) < 1e-9: continue
        l1 = ((B[1] - C[1]) * (gx - C[0]) + (C[0] - B[0]) * (gy - C[1])) / d
        l2 = ((C[1] - A[1]) * (gx - C[0]) + (A[0] - C[0]) * (gy - C[1])) / d; l3 = 1 - l1 - l2
        ins = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        Q = [np.array(q) - np.array(p) for q in P]
        X = l1[..., None] * Q[0] + l2[..., None] * Q[1] + l3[..., None] * Q[2]
        s = X @ np.array(a1) / size; t = X @ np.array(a2) / size
        m = ins & _shape(s, t)
        e = m & ~_shape(s - 0.07, t + 0.07)                     # светлая кромка снизу-справа (свет сверху-слева)
        sub = px[y0:y1, x0:x1, :3]
        sub[m & ~e] *= 0.55
        sub[e] = np.clip(sub[e] * 1.5 + 0.05, 0, 1)
        cnt += int(m.sum())
    T.free()
    return cnt


def hit(bm, origin, d):
    t = BVHTree.FromBMesh(bm); h = t.ray_cast(Vector(origin), Vector(d), 10)
    return (h[0], h[1]) if h[0] is not None else (None, None)


def obj_bm(o):
    """сетка объекта в координатах мира (с UV)"""
    import bmesh
    import bpy; bpy.context.view_layer.update()
    b = bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); return b

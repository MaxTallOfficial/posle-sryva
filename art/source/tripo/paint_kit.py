"""Роспись атласа Tripo по положению в мире (thr_noise_lure_fix.py, thr_emp_fix.py, wpn_ti_hammer_fix.py).

texels(bm, faces, W, H) → (ys, xs, P, N): пиксели атласа под гранями faces, точка поверхности P (N×3) и нормаль грани N
  для каждого пикселя — чтобы красить по форме в мире (полосы, знак), а не по островам UV.
Подключение: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paint_kit import *
"""
import numpy as np


def texels(bm, faces, W, H):
    uvl = bm.loops.layers.uv.active
    YS, XS, PS, NS = [], [], [], []
    for f in faces:
        L = list(f.loops); n = np.array(f.normal[:])
        U = np.array([(l[uvl].uv.x * W, l[uvl].uv.y * H) for l in L]); V = np.array([l.vert.co[:] for l in L])
        for i in range(1, len(L) - 1):
            A, B, C = U[0], U[i], U[i + 1]
            x0, x1 = int(max(min(A[0], B[0], C[0]) - 1, 0)), int(min(max(A[0], B[0], C[0]) + 2, W))
            y0, y1 = int(max(min(A[1], B[1], C[1]) - 1, 0)), int(min(max(A[1], B[1], C[1]) + 2, H))
            if x1 <= x0 or y1 <= y0: continue
            d = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
            if abs(d) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            l1 = ((B[1] - C[1]) * (gx - C[0]) + (C[0] - B[0]) * (gy - C[1])) / d
            l2 = ((C[1] - A[1]) * (gx - C[0]) + (A[0] - C[0]) * (gy - C[1])) / d
            l3 = 1 - l1 - l2
            m = (l1 >= -0.03) & (l2 >= -0.03) & (l3 >= -0.03)
            if not m.any(): continue
            b = np.stack([l1[m], l2[m], l3[m]], 1).clip(0, 1); b /= b.sum(1, keepdims=True)
            YS.append((gy[m] - 0.5).astype(int)); XS.append((gx[m] - 0.5).astype(int))
            PS.append(b @ np.array([V[0], V[i], V[i + 1]])); NS.append(np.repeat(n[None], m.sum(), 0))
    if not YS: return (np.zeros(0, int),) * 2 + (np.zeros((0, 3)),) * 2
    return np.concatenate(YS), np.concatenate(XS), np.concatenate(PS), np.concatenate(NS)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def lum(c):
    return c[..., 0] * 0.3 + c[..., 1] * 0.59 + c[..., 2] * 0.11

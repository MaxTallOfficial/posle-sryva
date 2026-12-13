"""Общие куски правок всходов (приёмка 2026-12-14): ось стебля, направления листьев, плавные веса."""
import numpy as np


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def axis(P):
    """(x, y) стебля — середина нижних вершин"""
    low = P[P[:, 2] < P[:, 2].min() + 0.008]
    return (low.min(0)[:2] + low.max(0)[:2]) / 2


def leaf_angles(P, c, n, r0):
    """направления n листьев: k-средних по углу для вершин дальше r0 от оси, старт — равный веер с лучшим поворотом"""
    d = P[:, :2] - c
    far = np.linalg.norm(d, axis=1) > r0
    a = np.arctan2(d[far, 1], d[far, 0])
    best = None
    for turn0 in np.linspace(0, 2 * np.pi / n, 12, endpoint=False):
        m = turn0 + np.arange(n) * 2 * np.pi / n
        for _ in range(30):
            k, off = nearest(a, m)
            m = np.array([m[i] + off[k == i].mean() if (k == i).any() else m[i] for i in range(n)])
        cost = float((nearest(a, m)[1] ** 2).sum())
        if best is None or cost < best[0]:
            best = (cost, m)
    print('LEAVES', sorted(round(float(np.degrees(v)) % 360) for v in best[1]))
    return best[1]


def nearest(phi, angles):
    """номер листа и угол от его середины"""
    d = np.angle(np.exp(1j * (phi[:, None] - angles[None, :])))
    k = np.abs(d).argmin(1)
    return k, d[np.arange(len(phi)), k]

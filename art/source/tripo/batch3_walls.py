"""Стены бункера 2–4: ровная плита 3 × 0,4 × 3 с фаской, краска с сырой модели.

wall(ident) вызывают bunker_wall_2_fix.py и bunker_wall_4_fix.py. Жёлтая полоса (если есть) снимается с переда,
выравнивается по горизонтали и рисуется только спереди; спина гладкая.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_kit import *

N = 768


def stripe(F):
    """(передняя краска с ровной полосой, та же краска без полосы)"""
    org = (F[..., 0] > F[..., 2] * 1.6) & (F[..., 0] > 0.45)
    cols, cen, hgt = [], [], []
    for i in range(F.shape[1]):
        r = np.where(org[:, i])[0]
        if len(r) > 10:
            cols.append(i); cen.append((r[0] + r[-1]) / 2); hgt.append(r[-1] - r[0])
    k, b = np.polyfit(cols, cen, 1)
    half = int(np.median(hgt) / 2)
    mid = int(round(k * F.shape[1] / 2 + b))
    print('STRIPE slope', round(float(k), 4), 'half', half, 'mid', mid)
    clean = F.copy()
    front_band = np.zeros((2 * half, F.shape[1], 3), np.float32)
    pad, n = 12, 2 * half + 26
    for i in range(F.shape[1]):
        c = int(round(k * i + b))
        clean[c - half - pad:c + half + pad + 2, i] = F[c - half - pad - n:c + half + pad + 2 - n, i]
        front_band[:, i] = F[c - half:c + half, i]
    front = clean.copy()
    front[mid - half:mid + half] = front_band
    return front, clean


def wall(ident, quad, rough, has_stripe=False):
    """quad — углы передней грани сырой модели (x, z): TL, TR, BR, BL, уже внутри фаски"""
    S = Src(ident)
    F = S.bake(*[(x, -2, z) for x, z in quad], (0, 1, 0), N, N)
    z0, z1 = 0.15, min(z for _, z in quad[:2]) - 0.15
    side = S.bake((3, -0.17, z1), (3, 0.17, z1), (3, 0.17, z0), (3, -0.17, z0), (-1, 0, 0), 128, 768)
    top = S.bake((-1.2, -0.15, 6), (1.2, -0.15, 6), (1.2, 0.15, 6), (-1.2, 0.15, 6), (0, 0, -1), 768, 96)
    front, back = stripe(F) if has_stripe else (F, F[:, ::-1])
    S.clear()
    A = Atlas(2048)
    A.put('front', (0, 0, 1024, 1024), front)
    A.put('back', (1024, 0, 2048, 1024), back)
    A.put('side', (0, 1024, 160, 2048), side)
    A.put('top', (176, 1024, 1200, 1152), top)
    A.put('edge', (176, 1168, 432, 1424), np.clip(top * 1.28, 0, 1))
    mat = atlas_mat(ident, A, rough)
    bm = newbm()
    slab(bm, A, (-1.5, -0.2, 0.0), (1.5, 0.2, 3.0), 0.035, 'front', 'back', 'side', 'top', 'edge')
    part(bm, 'Body', mat, S.root)
    save(ident)

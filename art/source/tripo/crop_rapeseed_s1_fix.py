"""crop_rapeseed_s1 (приёмка 2026-12-14): листья почти плоские, высота 0,067 против 0,12.
Каждый из 5 листьев повёрнут вверх у основания на 22°, края загнуты, остаток высоты — стеблем; план 0,2 × 0,19.
art/source/lib/brun.sh art/source/tripo/crop_rapeseed_s1_fix.py"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from b4_kit import *
from sprout_kit import *

ID = 'crop_rapeseed_s1'
root, body = load(ID)
P = coords(body.data)
c = axis(P)
ang = leaf_angles(P, c, 5, 0.05)
RB = 0.015
zm = float(np.median(P[np.linalg.norm(P[:, :2] - c, axis=1) > 0.03, 2]))


def cup(Q):
    d = Q[:, :2] - c
    r = np.linalg.norm(d, axis=1)
    phi = np.arctan2(d[:, 1], d[:, 0])
    _, off = nearest(phi, ang)
    t = smooth((r - 0.012) / 0.022)
    th = math.radians(22) * t
    dr, dz = r - RB, Q[:, 2] - zm
    r2 = np.where(t > 0, RB + dr * np.cos(th) - dz * np.sin(th), r)
    z2 = np.where(t > 0, zm + dr * np.sin(th) + dz * np.cos(th), Q[:, 2])
    z2 = z2 + 8.0 * t * (r * np.sin(off)) ** 2
    out = Q.copy()
    out[:, :2] = c + d * (r2 / np.maximum(r, 1e-9))[:, None]
    out[:, 2] = z2
    return out


remap(body, cup)
fit_radial(body, tuple(c), 0.01, 0.2, 0.19)
D = 0.12 - coords(body.data)[:, 2].max()


def stretch(Q):
    r = np.linalg.norm(Q[:, :2] - c, axis=1)
    out = Q.copy()
    out[:, 2] += D * np.maximum(smooth((r - 0.012) / 0.012), np.clip(Q[:, 2] / 0.045, 0, 1))
    return out


print('STEM +', round(float(D), 3))
remap(body, stretch)
export(ID)

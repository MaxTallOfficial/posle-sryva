"""crop_moonflower_s1 (приёмка 2026-12-14): розетка лежала плоскими толстыми плитками, высота 0,086 против 0,15.
Листья вдвое тоньше (сжаты к средней поверхности своего листа), концы подняты на 18°, стебель вытянут до 0,15.
art/source/lib/brun.sh art/source/tripo/crop_moonflower_s1_fix.py"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from b4_kit import *
from sprout_kit import *

ID = 'crop_moonflower_s1'
root, body = load(ID)
P = coords(body.data)
c = axis(P)
ang = leaf_angles(P, c, 4, 0.05)


def polar(Q):
    d = Q[:, :2] - c
    return np.linalg.norm(d, axis=1), np.arctan2(d[:, 1], d[:, 0])


def quad(Q):
    x, y = Q[:, 0] - c[0], Q[:, 1] - c[1]
    return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], axis=1)


r, phi = polar(P)
k, _ = nearest(phi, ang)
mid = [np.linalg.lstsq(quad(P[(k == i) & (r > 0.035)]), P[(k == i) & (r > 0.035), 2], rcond=None)[0] for i in range(4)]


def thin(Q):
    r, phi = polar(Q)
    k, _ = nearest(phi, ang)
    z = np.einsum('ij,ij->i', quad(Q), np.array(mid)[k])
    out = Q.copy()
    out[:, 2] += smooth((r - 0.015) / 0.02) * 0.5 * (z - Q[:, 2])
    return out


def raise_tips(Q):
    r, _ = polar(Q)
    g = np.where(r < 0.02, 0.0, np.where(r < 0.04, (r - 0.02) ** 2 / 0.04, r - 0.03))
    out = Q.copy()
    out[:, 2] += g * math.tan(math.radians(18))
    return out


remap(body, thin)
remap(body, raise_tips)
D = 0.15 - coords(body.data)[:, 2].max()
zj = 0.06


def stretch(Q):
    r, _ = polar(Q)
    t = smooth((r - 0.004) / 0.036) * smooth(Q[:, 2] / 0.04)  # развилка поднимается на 0,6 хода, черешки идут от неё вверх к листьям
    out = Q.copy()
    out[:, 2] += D * ((1 - t) * 0.6 * np.clip(Q[:, 2] / zj, 0, 1) + t)
    return out


print('STEM +', round(float(D), 3))
remap(body, stretch)
export(ID)

"""cargo_drone_mil_wreck: крылья стояли слишком крутой V: тангаж убран, половины опущены вокруг оси складки до высоты 1,5 м,
размах 7 м, глубина 3,2 м. Законцовки и решётка сохранены (как на концепте).
art/source/lib/brun.sh art/source/tripo/cargo_drone_mil_wreck_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
from b4_kit import *

ID = 'cargo_drone_mil_wreck'
root, body = load(ID)
P = coords(body.data)
PITCH = math.radians(-9.6)
ZC = float(np.median(P[np.abs(P[:, 0]) < 0.35][:, 2]))


def level(Q):
    c, s = math.cos(PITCH), math.sin(PITCH)
    y, z = Q[:, 1].copy(), Q[:, 2].copy()
    Q[:, 1] = y * c - z * s
    Q[:, 2] = y * s + z * c
    return Q


remap(body, level)
P = coords(body.data)
ZC = float(np.median(P[np.abs(P[:, 0]) < 0.35][:, 2]))


def fold(th):
    def f(Q):
        x, z = Q[:, 0].copy(), Q[:, 2] - ZC
        t = np.clip(np.abs(x) / 0.35, 0, 1)
        a = th * np.sign(x) * t * t * (3 - 2 * t)
        Q[:, 0] = x * np.cos(a) + z * np.sin(a)
        Q[:, 2] = -x * np.sin(a) + z * np.cos(a) + ZC
        return Q
    return f


lo_, hi_ = 0.0, math.radians(35)
for _ in range(30):
    th = (lo_ + hi_) / 2
    Q = fold(th)(P.copy())
    if np.ptp(Q[:, 2]) > 1.5:
        lo_ = th
    else:
        hi_ = th
print('FOLD', round(math.degrees(th), 1), 'высота', round(float(np.ptp(fold(th)(P.copy())[:, 2])), 3))
remap(body, fold(th))
lo, hi = bounds()
remap(body, lambda Q: Q - np.array([(lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z]))
lo, hi = bounds()
scale_all(7.0 / (hi.x - lo.x), 3.2 / (hi.y - lo.y), 1.5 / (hi.z - lo.z))
P = coords(body.data)
tips = P[np.abs(P[:, 0]) > 3.0]
print('FOLD законцовки z', round(float(tips[:, 2].min()), 2), round(float(tips[:, 2].max()), 2))
export(ID)

"""Пень ивы: ствол растянут по Z до 0,45, корни — низкие (≤ 0,15) и раскинуты по земле (повторная приёмка 2026-12-13),
точка hit на переднем крае среза.  art/source/lib/brun.sh art/source/tripo/stump_willow_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

RT, ZTOP, HT, HR = 0.265, 0.24, 0.45, 0.15     # радиус ствола, сырой низ кромки среза, высота пня, потолок корней

root, body = whole('stump_willow')
me = body.data
lo, hi = dims(body)
top = [v.co for v in me.vertices if v.co.z > hi.z - 0.04]
C = sum(top, Vector()) / len(top)              # ось ствола
kz = HT / hi.z


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


for v in me.vertices:
    p = v.co
    dx, dy = p.x - C.x, p.y - C.y
    r, a = math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)) % 360
    w = smooth(RT, RT + 0.035, r) if p.z < ZTOP else 0.0
    # круглый ком спереди-справа (265–310°) сузить в корень
    if 255 < a < 320 and w > 0:
        a += (288 - a) * 0.3 * w
    cap_ = HR - max(0.0, r - 0.30) * 0.75      # к концу корень стелется
    zr = min(p.z * 0.72, max(0.035, cap_))
    r2 = r + w * max(0.0, r - RT) * 0.35
    a = math.radians(a)
    v.co = (C.x + r2 * math.cos(a), C.y + r2 * math.sin(a), (1 - w) * p.z * kz + w * zr)
me.update()
# пятно 0,85 × 0,85: ствол не трогаем, тянется только то, что за стволом
lo, hi = dims(body)
for v in me.vertices:
    p = v.co
    for i, c in ((0, C.x), (1, C.y)):
        edge = (lo if p[i] < c else hi)[i]
        half = abs(edge - c)
        d = abs(p[i] - c)
        if d > RT:
            want = 0.425 - (c if p[i] > c else -c)
            p[i] = c + math.copysign(RT + (d - RT) * (want - RT) / (half - RT), p[i] - c)
me.update()
lo, hi = dims(body)
stretch(body, sz=HT / hi.z)
me.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, 0)))
lo, hi = dims(body)
print('ROOTS top z', round(max((v.co.z for v in me.vertices if math.hypot(v.co.x - C.x, v.co.y - C.y) > 0.31), default=0), 3))
top = [v.co for v in me.vertices if v.co.z > hi.z - 0.06 and abs(v.co.x) < 0.12]
y = min(p.y for p in top) + 0.03
put(root, 'hit', V(0, y, top_at(body, 0, y)))
end('stump_willow', body)

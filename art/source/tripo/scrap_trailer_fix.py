"""Ржавый прицеп построен заново (у Tripo два колеса, второе запрещено): открытый кузов, дышло треугольником с петлёй
на земле, ось под серединой кузова, одно спущенное колесо сзади, голый конец оси спереди, кузов завален на 19 градусов
в сторону без колеса; фактура с картинки, ржавчина полосой по низу стенок.
art/source/lib/brun.sh art/source/tripo/scrap_trailer_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *
from batch1_kit import Tex, Model, box, rod, mapuv, fixn
from fix_kit import tube

X0, X1, Y0, Y1, H = -1.5, 0.5, -0.6, 0.56, 0.48        # кузов до наклона
T, LIFT, TH = 0.045, 0.036, math.radians(19)
AX = -0.5                                               # ось под серединой кузова
ROLL = Matrix.Translation((0, Y0, LIFT)) @ Matrix.Rotation(TH, 4, 'X') @ Matrix.Translation((0, -Y0, 0))

M = Model('scrap_trailer')
tx = Tex('scrap_trailer')
grey = tx.patch([(92, 462), (215, 522), (208, 552), (86, 494)], 512, 192, k=1.08, nx=2)
rust = tx.patch([(330, 440), (470, 505), (420, 535), (290, 470)], 512, 192, k=1.0, nx=3)
orange = np.clip(rust * 0.45 + np.array((0.52, 0.29, 0.11), np.float32), 0, 1)
rng = np.random.default_rng(7)
jag = np.interp(np.arange(512), np.arange(0, 529, 16), rng.uniform(-0.10, 0.10, 34)) + np.interp(np.arange(512), np.arange(0, 517, 5), rng.uniform(-0.03, 0.03, 104))
tt = np.linspace(0, 1, 192)[:, None]
mask = (tt > 0.64 + jag[None, :])[..., None]
tx.add('wall', 512, 192, np.where(mask, orange, grey).astype(np.float32))
tx.img('floor', 512, 288, [(330, 425), (778, 592), (622, 688), (208, 452)])
tx.img('bar', 384, 48, [(712, 758), (1090, 815), (1088, 840), (710, 798)])
tx.solid('tyre', tx.mean([(90, 668), (108, 660), (110, 735), (92, 728)]) * 0.95, noise=0.04, seed=2)
tx.solid('rim', tx.mean([(128, 690), (160, 690), (160, 725), (128, 725)]), noise=0.08, seed=3)
M.textures(tx, rough=0.75)


def place(bm, name, fn=None, m=ROLL):
    """развёртка в своих координатах, потом на место (вместе с креном)"""
    bm.normal_update()
    mapuv(bm, M.R, name, fn or (lambda co, n: (co.x * 1.3 % 1.0 if abs(n.x) < 0.9 else co.y % 1.0, 0.5 + co.z % 0.3)))
    if m is not None:
        bm.transform(m)
    M.add(bm)


def wallmap(co, n):
    s = (co.x - X0) / (X1 - X0) if abs(n.y) >= abs(n.x) else (co.y - Y0) / (Y1 - Y0)
    return s, 1 - co.z / H


def flatmap(co, n):
    return (co.x - X0) / (X1 - X0), (co.y - Y0) / (Y1 - Y0)


def barmap(a):
    return lambda co, n: (min(max((co[a] + 1.5) / 3.0, 0), 1), (co.z * 9 + co.y * 7 * (a == 0) + co.x * 7 * (a == 1)) % 1.0)


place(box((X0, Y0, 0.0), (X1, Y1, 0.06), 0.008), 'floor', flatmap)
for y0 in (Y0, Y1 - T):
    place(box((X0, y0, 0.02), (X1, y0 + T, H), 0.008), 'wall', wallmap)
for x0 in (X0, X1 - T):
    place(box((x0, Y0 + T - 0.004, 0.02), (x0 + T, Y1 - T + 0.004, H), 0.008), 'wall', wallmap)
# верхний кант и угловые стойки
for y0 in (Y0 - 0.008, Y1 - T - 0.008):
    place(box((X0 - 0.008, y0, H - 0.015), (X1 + 0.008, y0 + T + 0.016, H + 0.022), 0.01), 'bar', barmap(0))
for x0 in (X0 - 0.008, X1 - T - 0.008):
    place(box((x0, Y0 + T, H - 0.015), (x0 + T + 0.016, Y1 - T, H + 0.022), 0.01), 'bar', barmap(1))
for x in (X0 - 0.01, X1 - 0.05):
    for y in (Y0 - 0.01, Y1 - 0.05):
        place(box((x, y, 0.0), (x + 0.06, y + 0.06, H + 0.012), 0.012), 'wall', wallmap)
# коленчатая ось: короткий голый конец спереди, колесо на заднем
place(rod([(AX, -0.74, 0.03), (AX, -0.54, 0.03), (AX, -0.31, -0.062), (AX, 0.75, -0.062)], 0.036, 8), 'bar', barmap(1))
place(rod([(AX, -0.755, 0.03), (AX, -0.70, 0.03)], 0.06, 8), 'rim', lambda co, n: ((co.x * 5) % 1, (co.z * 5) % 1))
for y in (-0.24, 0.34):
    place(box((AX - 0.16, y, -0.045), (AX + 0.16, y + 0.07, 0.004), 0.008), 'bar', barmap(0))


def lathe(profile, seg, c, wob=None):
    """профиль [(радиус, y)] вокруг оси Y через точку c"""
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    rings = []
    for k, (r, y) in enumerate(profile):
        if r == 0:
            rings.append([bm.verts.new((c[0], c[1] + y, c[2]))])
            continue
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            rr = r if wob is None else r + wob(k, i)
            ring.append(bm.verts.new((c[0] + rr * math.cos(a), c[1] + y, c[2] + rr * math.sin(a))))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    return fixn(bm)


WC = (AX, 0.69, -0.062)
round_uv = lambda co, n: (0.5 + (co.x - WC[0]) * 1.1, 0.5 - (co.z - WC[2]) * 1.1 + co.y * 0.3)
tyre = lathe([(0.245, -0.085), (0.34, -0.112), (0.40, -0.098), (0.43, -0.05), (0.43, 0.05), (0.40, 0.098), (0.34, 0.112),
              (0.245, 0.085), (0.245, -0.085)], 32, WC, lambda k, i: -0.018 if k in (3, 4) and i % 2 else 0)
tyre.transform(ROLL)
for v in tyre.verts:                                    # спущена: низ плоский и раздут вбок
    if v.co.z < 0.13:
        wy = (ROLL @ Vector(WC)).y
        v.co.y = wy + (v.co.y - wy) * (1 + 0.45 * min(1.0, (0.13 - v.co.z) / 0.13))
place(tyre, 'tyre', lambda co, n: ((co.x * 2.3) % 1, (co.z * 2.3 + co.y) % 1), None)
place(lathe([(0.0, -0.06), (0.17, -0.06), (0.19, -0.095), (0.25, -0.095), (0.255, 0.095), (0.19, 0.095), (0.17, 0.06), (0.0, 0.06)],
            20, WC), 'rim', round_uv)
for s in (-1, 1):
    place(rod([(WC[0], WC[1] + s * 0.05, WC[2]), (WC[0], WC[1] + s * 0.125, WC[2])], 0.062, 10), 'rim', round_uv)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        x, z = WC[0] + 0.115 * math.cos(a), WC[2] + 0.115 * math.sin(a)
        place(rod([(x, WC[1] + s * 0.05, z), (x, WC[1] + s * 0.085, z)], 0.022, 6), 'rim', round_uv)
# дышло: две балки от задних углов торца к петле на земле
yc = (ROLL @ Vector((0, (Y0 + Y1) / 2, 0))).y
TIP = Vector((1.40, yc, 0.036))
for y in (Y0 + 0.14, Y1 - 0.14):
    a = ROLL @ Vector((X1 - 0.02, y, 0.06))
    d = (TIP - a).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized() * 0.042
    up = side.cross(d).normalized() * 0.033
    if up.z < 0:
        up = -up
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    q = [[bm.verts.new(p + side * sx + up * sz) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, TIP - d * 0.04)]
    for i in range(4):
        bm.faces.new((q[0][i], q[0][(i + 1) % 4], q[1][(i + 1) % 4], q[1][i]))
    bm.faces.new(q[0][::-1])
    bm.faces.new(q[1])
    fixn(bm)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, segments=1, affect='EDGES', clamp_overlap=True)
    place(fixn(bm), 'bar', barmap(0), None)
    place(box((X1 - 0.004, y - 0.06, 0.03), (X1 + 0.028, y + 0.06, 0.2), 0.008), 'bar', barmap(1))
ring = bmesh.new()
ring.loops.layers.uv.new('UVMap')
C = TIP + Vector((0.035, 0, 0))
N, S, R_, r_ = 16, 8, 0.068, 0.03
rings = [[ring.verts.new(C + Vector((math.cos(2 * math.pi * i / N) * (R_ + r_ * math.cos(2 * math.pi * k / S)),
                                     math.sin(2 * math.pi * i / N) * (R_ + r_ * math.cos(2 * math.pi * k / S)),
                                     r_ * math.sin(2 * math.pi * k / S)))) for k in range(S)] for i in range(N)]
for i in range(N):
    for k in range(S):
        ring.faces.new((rings[i][k], rings[(i + 1) % N][k], rings[(i + 1) % N][(k + 1) % S], rings[i][(k + 1) % S]))
place(fixn(ring), 'bar', lambda co, n: ((co.x * 2) % 1, (co.y * 7 + co.z * 5) % 1), None)

hit = ROLL @ Vector((AX, Y0 - 0.01, 0.25))
P = [v.co for v in M.parts['Body'].verts]
print('SIZE', [round(max(p[i] for p in P) - min(p[i] for p in P), 3) for i in range(3)], 'zmin', round(min(p.z for p in P), 3))
M.export(points={'hit': tuple(hit)})
print('EXPORTED scrap_trailer')

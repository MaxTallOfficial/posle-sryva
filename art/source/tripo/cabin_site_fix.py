"""cabin_site — стройбытовка 6 × 2,9 × 2,9 м. Tripo выдумал окна сзади и дал другие высоту и глубину, поэтому
построена заново по записи и fix_ru: ящик 5,8 × 2,2 из профлиста на двух балках, плоская крыша, дверь слева —
узел door (петли на левом краю, открывается наружу), лестница в две ступени (верхняя на 0,1 м ниже порога),
окно 1,0 × 0,9 м с решёткой (низ 1,2, верх 2,1). Зад и бока глухие. Фактуры — с картинки, точка use у лестницы."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

m = Model('cabin_site')
T = Tex(m.ident)
PER = 0.257                    # шаг волны профлиста, м
T.img('wall', 1024, 512, [(372, 494), (545, 524), (545, 868), (372, 836)], nx=2, k=1.03)
T.img('door', 448, 896, [(200, 500), (335, 523), (335, 800), (200, 778)])
T.img('frame', 128, 128, [(722, 566), (737, 569), (737, 744), (722, 741)])
T.img('glass', 384, 384, [(744, 592), (890, 613), (890, 750), (744, 727)])
T.img('roof', 1024, 448, [(335, 280), (1120, 425), (955, 525), (140, 392)])
T.img('beam', 1024, 64, [(372, 845), (960, 942), (960, 958), (372, 866)])
T.img('tread', 512, 128, [(170, 802), (332, 829), (320, 843), (162, 817)])
T.solid('metal', (0.34, 0.30, 0.27), 0.08)
T.solid('dark', (0.09, 0.08, 0.075), 0.02)
m.textures(T)

X0, X1, YF, YB, Z0, Z1 = -2.9, 2.9, -0.85, 1.35, 0.3, 2.75
DOOR = (-2.6, -1.7, 0.3, 2.2)      # от 0,3 до 1,2 м от левого края, 1,9 м от пола
WIN = (1.7, 2.7, 1.2, 2.1)         # fix_ru: 1,0 × 0,9, низ 1,2
AMP = 0.016


def wave(u):
    """трапециевидная волна профлиста: 0 — гребень, AMP — впадина"""
    t = (u / PER) % 1.0
    return AMP * float(np.interp(t, [0, 0.35, 0.5, 0.85, 1], [0, 0, 1, 1, 0]))


def corrugated(a0, a1, base, axis, out, holes=()):
    """стенка профлиста по u от a0 до a1; axis — ось u (0 — вдоль X, 1 — вдоль Y), base — плоскость стены,
    out — знак наружу; holes [(u0, u1, z0, z1)] — проёмы"""
    us = {a0, a1}
    for h in holes:
        us |= {h[0], h[1]}
    k = math.floor(a0 / PER)
    while k * PER < a1:
        us |= {min(max((k + t) * PER, a0), a1) for t in (0, 0.35, 0.5, 0.85)}
        k += 1
    us = sorted(us)
    zs = sorted({Z0, Z1} | {z for h in holes for z in h[2:]})
    bm = new_bm()
    lay = bm.loops.layers.uv.active

    def P(u, z):
        d = base - out * wave(u)
        return (u, d, z) if axis == 0 else (d, u, z)
    for u0, u1 in zip(us, us[1:]):
        if u1 - u0 < 1e-4:
            continue
        for z0, z1 in zip(zs, zs[1:]):
            if any(h[0] - 1e-4 <= u0 and u1 <= h[1] + 1e-4 and h[2] - 1e-4 <= z0 and z1 <= h[3] + 1e-4 for h in holes):
                continue
            q = [bm.verts.new(P(u, z)) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
            f = bm.faces.new(q)
            f.normal_update()
            if f.normal[1 - axis] * out < 0:
                f.normal_flip()
            tile = math.floor(u0 / 2.4 + 1e-4)
            for l in f.loops:
                u, z = l.vert.co[axis], l.vert.co.z
                s = min(max(u / 2.4 - tile, 0), 1)
                l[lay].uv = uvr(m.R, 'wall', s if tile % 2 == 0 else 1 - s, (Z1 - z) / (Z1 - Z0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return bm


m.add(corrugated(X0, X1, YF, 0, -1, holes=[DOOR, WIN]))
m.add(corrugated(X0, X1, YB, 0, 1))
m.add(corrugated(YF, YB, X0, 1, -1))
m.add(corrugated(YF, YB, X1, 1, 1))
# уголки, пояса, балки, крыша, пол
for x in (X0, X1):
    for y in (YF, YB):
        m.add(box((x - 0.05, y - 0.028, Z0), (x + 0.05, y + 0.028, Z1), 0.012) if True else None, 'metal')
for z0, z1 in ((Z0 - 0.02, Z0 + 0.08), (Z1 - 0.08, Z1 + 0.01)):
    for y in (YF, YB):
        if y == YF and z0 < 1:
            m.add(box((X0, y - 0.024, z0), (DOOR[0] - 0.02, y + 0.024, z1), 0.01), 'metal')
            m.add(box((DOOR[1] + 0.02, y - 0.024, z0), (X1, y + 0.024, z1), 0.01), 'metal')
            continue
        m.add(box((X0, y - 0.024, z0), (X1, y + 0.024, z1), 0.01), 'metal')
    for x in (X0, X1):
        m.add(box((x - 0.024, YF, z0), (x + 0.024, YB, z1), 0.01), 'metal')
m.add(box((X0, YF + 0.02, 0.2), (X1, YB - 0.02, 0.3)), 'dark')
for y0 in (YF, YB - 0.15):
    b = box((-2.95, y0, 0.0), (2.95, y0 + 0.15, 0.2), 0.02)
    m.add(b, 'beam')
m.add(box((-3.0, -0.95, 2.75), (3.0, 1.45, 2.9), 0.035), 'roof')
# дверной проём: тёмная ниша и коробка
m.add(box((DOOR[0] - 0.01, YF + 0.09, DOOR[2]), (DOOR[1] + 0.01, YF + 0.11, DOOR[3])), 'dark')
for x in (DOOR[0] - 0.035, DOOR[1] + 0.035):
    m.add(box((x - 0.035, YF - 0.035, DOOR[2] - 0.02), (x + 0.035, YF + 0.1, DOOR[3] + 0.07), 0.01), 'frame')
m.add(box((DOOR[0], YF - 0.035, DOOR[3]), (DOOR[1], YF + 0.1, DOOR[3] + 0.07), 0.01), 'frame')
m.add(box((DOOR[0], YF - 0.035, DOOR[2] - 0.02), (DOOR[1], YF + 0.1, DOOR[2]), 0.006), 'metal')
# дверь
m.node('door', (DOOR[0], YF - 0.02, DOOR[2]))
leaf = box((DOOR[0] + 0.006, YF - 0.022, DOOR[2] + 0.006), (DOOR[1] - 0.006, YF + 0.03, DOOR[3] - 0.006), 0.006)
uv_box(leaf, m.R, {'all': 'door'})
m.add(leaf, to='door')
hx = DOOR[1] - 0.12
for z in (1.19, 1.31):
    m.add(box((hx - 0.022, YF - 0.06, z - 0.015), (hx + 0.022, YF - 0.02, z + 0.015), 0.005), 'metal', to='door')
m.add(box((hx - 0.022, YF - 0.075, 1.16), (hx + 0.022, YF - 0.048, 1.34), 0.008), 'metal', to='door')
for z in (0.55, 1.25, 1.95):
    m.add(rod([(DOOR[0] - 0.004, YF - 0.035, z - 0.07), (DOOR[0] - 0.004, YF - 0.035, z + 0.07)], 0.022, 8), 'metal', to='door')
# окно: стекло в глубине, рама, 4 прута
g = sheet([[(WIN[0], YF + 0.03, WIN[3]), (WIN[0], YF + 0.03, WIN[2])], [(WIN[1], YF + 0.03, WIN[3]), (WIN[1], YF + 0.03, WIN[2])]])
for f in g.faces:
    if f.normal.y > 0:
        f.normal_flip()
mapuv(g, m.R, 'glass', lambda co, n: ((co.x - WIN[0]) / 1.0, (WIN[3] - co.z) / 0.9))
m.add(g)
for x0, x1, z0, z1 in ((WIN[0] - 0.07, WIN[0], WIN[2] - 0.07, WIN[3] + 0.07), (WIN[1], WIN[1] + 0.07, WIN[2] - 0.07, WIN[3] + 0.07),
                       (WIN[0], WIN[1], WIN[2] - 0.07, WIN[2]), (WIN[0], WIN[1], WIN[3], WIN[3] + 0.07)):
    m.add(box((x0, YF - 0.05, z0), (x1, YF + 0.04, z1), 0.012), 'frame')
for i in range(4):
    x = WIN[0] + 0.2 + i * 0.2
    m.add(rod([(x, YF - 0.02, WIN[2]), (x, YF - 0.02, WIN[3])], 0.018, 8), 'metal')
# лестница: две ступени шириной с дверь, вылет 0,6 (0,5 перед крышей)
for y0, y1, z in ((-1.15, -0.85, 0.2), (-1.45, -1.15, 0.1)):
    b = box((DOOR[0], y0 + 0.004, z - 0.04), (DOOR[1], y1 - 0.004, z), 0.008)
    m.add(b, 'tread')
for x in (DOOR[0] - 0.01, DOOR[1] + 0.01):
    m.add(prism([(-1.45, 0.0), (-0.85, 0.0), (-0.85, 0.19), (-1.15, 0.19), (-1.15, 0.09), (-1.45, 0.09)], 0, x - 0.02, x + 0.02), 'metal')
m.export(points={'use': (-2.15, -1.9, 0)})

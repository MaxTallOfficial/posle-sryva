"""Праздничное дерево из проводов: колесо с модели, труба и семь плоских ярусов построены заново (цвета кабелей с модели),
на каждом ярусе свой кусок гирлянды с тремя лампочками по спирали. Узлы tier_1 (низ) … tier_7, точки use, bubble.
art/source/lib/brun.sh art/source/tripo/event_wire_tree_fix.py"""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('event_wire_tree', straight=False)
T = texels(body, mat, lambda c, n: math.hypot(c.x, c.y) > 0.3 and c.z > 0.6, n=8000)
green_m = (T[:, 1] > T[:, 0] * 1.01) & (T[:, 1] > T[:, 2])
green = np.median(T[green_m], 0) if green_m.sum() > 100 else np.array((0.24, 0.28, 0.17))
lum = T @ np.array([0.3, 0.59, 0.11])
dark = np.median(T[lum < np.percentile(lum, 20)], 0)
pipe_c = tone(body, lambda c, n: math.hypot(c.x, c.y) < 0.1 and 0.4 < c.z < 0.65)
print('COLORS', green.round(2), dark.round(2), [round(v, 2) for v in pipe_c])


def twisted(rgb, seed):
    u = np.linspace(0, 1, 256)
    s = np.sin((u[None, :] * 6 + u[::-1, None] * 40) * 2 * math.pi)[..., None]
    return np.clip(solid(list(rgb), 0.12, seed) * (1 + 0.16 * s), 0, 1).astype(np.float32)


atlas = Atlas('event_wire_tree', {'green': twisted(np.clip(green * np.array((0.95, 1.3, 0.95)), 0, 1), 1), 'black': twisted(np.maximum(dark, 0.09), 2),
                                  'grey': twisted((0.34, 0.35, 0.33), 3), 'pipe': pipe_c, 'tie': (0.42, 0.30, 0.18),
                                  'glass': (0.74, 0.77, 0.74), 'glint': (0.93, 0.95, 0.93), 'brass': (0.45, 0.37, 0.22)}, roughness=0.55)
bm = newbm(body)
ZW = 0.36
cut_faces(bm, lambda f: True, [((0, 0, ZW), (0, 0, 1))])
drop(bm, lambda c, n: c.z > ZW)


def tube(b, tile, path, r, n=4, closed=False, caps=False):
    tube_bm(b, atlas, tile, path, r, n=n, closed=closed, caps=caps)


# труба от колеса и заглушка сверху; крышка над разрезом ступицы
tube(bm, 'pipe', [(0, 0, 0.12), (0, 0, 4.5)], 0.075, n=12, caps=True)
ngon(bm, atlas, 'black', [(0.17 * math.cos(a), 0.17 * math.sin(a), ZW - 0.004) for a in (2 * math.pi * k / 16 for k in range(16))], up=(0, 0, 1))
rng = random.Random(11)
tiers = []
for i in range(7):
    R = 1.39 - 1.10 * i / 6
    z = 1.0 + 0.53 * i
    t = bmesh.new()
    t.loops.layers.uv.new('UVMap')
    seg = int(12 + 8 * R)
    w = 0.038 + 0.038 * R / 1.5            # полуширина связки
    P = lambda a, r, dz=0.0: Vector((r * math.cos(a), r * math.sin(a), z + dz))
    # связка кабелей кольцом: зелёного больше всего
    for k, col in enumerate(('green', 'grey', 'green', 'black')):
        ph, ph2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        ro = R - 0.06 + w * math.cos(k * math.pi / 2)
        zo = w * 0.8 * math.sin(k * math.pi / 2)
        wob = rng.choice((3, 4, 5))
        path = [P(a, ro + 0.028 * math.sin(wob * a + ph), zo + 0.022 * math.sin((wob - 1) * a + ph2)) for a in (2 * math.pi * j / seg for j in range(seg))]
        tube(t, col, path, 0.047 if R > 0.6 else 0.036, closed=True)
    # короткие провисающие петли по кругу
    nl = 6 if R > 0.8 else 5
    for j in range(nl):
        a0 = 2 * math.pi * j / nl + i * 0.45 + rng.uniform(-0.1, 0.1)
        span = 2 * math.pi / nl * 0.72
        drop_ = 0.10 + 0.07 * R
        path = [P(a0 + span * s, R - 0.045 + 0.04 * math.sin(math.pi * s), -0.03 - drop_ * math.sin(math.pi * s)) for s in (m / 6 for m in range(7))]
        tube(t, ('green', 'black', 'green', 'grey')[j % 4], path, 0.021, n=3)
    # растяжки к трубе и хомуты
    for j in range(3):
        a = 2 * math.pi * j / 3 + math.pi / 2 + i * 0.3
        tube(t, 'black', [P(a, 0.07, 0.07), P(a, (R - 0.06) * 0.55, 0.0), P(a, R - 0.06, 0.02)], 0.018)
        tube(t, 'tie', [P(a, R - 0.06 - w - 0.02, 0.0), P(a, R - 0.06 + w + 0.02, 0.0)], 0.02)
    tube(t, 'tie', [(0, 0, z + 0.03), (0, 0, z + 0.12)], 0.098, n=10, caps=True)
    # гирлянда яруса: три лампочки по спирали и провод между ними
    a0 = math.radians(-90 + 41 * i)
    bulbs = [a0 + 2 * math.pi * k / 3 for k in range(3)]
    for k, a in enumerate(bulbs):
        rb = R + 0.05
        top = P(a, rb, -0.055)
        tube(t, 'brass', [top, top + Vector((0, 0, -0.07))], 0.036, n=6, caps=True)
        c = top + Vector((0, 0, -0.162))
        made = bmesh.ops.create_icosphere(t, subdivisions=2, radius=0.105)
        V = made['verts']
        bmesh.ops.scale(t, vec=(1, 1, 1.12), verts=V)
        bmesh.ops.translate(t, vec=c, verts=V)
        faces = {f for v in V for f in v.link_faces}
        light = [f for f in faces if (f.calc_center_median() - c).normalized().dot(Vector((-0.45, -0.6, 0.66)).normalized()) > 0.9]
        paint_faces(t, list(faces), atlas, 'glass')
        if light:
            paint_faces(t, light, atlas, 'glint')
        for f in faces:
            f.smooth = True
        a2 = bulbs[(k + 1) % 3] + (0 if k < 2 else 2 * math.pi)
        path = [P(a + (a2 - a) * s, rb + 0.01, -0.055 - 0.07 * math.sin(math.pi * s)) for s in (m / 6 for m in range(7))]
        if k < 2:                       # на ярусе кусок нити: между первой и третьей лампочкой разрыв
            tube(t, 'black', path, 0.012, n=3)
    tiers.append((t, z))
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
for i, (t, z) in enumerate(tiers, 1):
    add_part(root, mats, t, f'tier_{i}', (0, 0, z))
points(root, use=(0, -1.75, 0), bubble=(0, 0, 5.0))
done('event_wire_tree')

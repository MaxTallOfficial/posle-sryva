"""greenhouse_robotic — теплица 6 × 9 × 4 м. Tripo дал другие пропорции, дыру в торце и мутное стекло, поэтому
построена заново по записи: ровно 6 белых рёбер (прямые стенки до 2,2, свод до 4), прозрачное стекло (BLEND),
в правой стене нет трёх стёкол в разных пролётах, два графитовых лотка с сухой землёй, дверь 1,2 × 2 спереди,
рельс под коньком на каждом ребре, синяя каретка с штангой 5,2 м и шестью соплами — узел carriage, шланг тремя
петлями на кольцах к задней стене."""
import os, sys, math, random, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

random.seed(5)
m = Model('greenhouse_robotic')
T = Tex(m.ident)


def glass(w, h, dirty):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.zeros((h, w, 3), np.float32) + np.array((0.66, 0.73, 0.77), np.float32)
    d = (x / w + y / h * 0.55)
    for c, wd, k in ((0.42, 0.07, 0.2), (0.6, 0.025, 0.16), (1.12, 0.05, 0.12)):
        g += (np.clip(1 - np.abs(d - c) / wd, 0, 1) * k)[..., None]
    if dirty:
        t = np.clip((y / h - 0.62) / 0.38, 0, 1)[..., None]
        g = g * (1 - t) + np.array((0.56, 0.56, 0.38), np.float32) * t
    return np.clip(g, 0, 1)


T.solid('cream', (0.87, 0.83, 0.75), 0.04, 256, 256, 18)
T.solid('dirty', (0.70, 0.65, 0.50), 0.09, 256, 128, 24, seed=4)
T.solid('floor', (0.66, 0.58, 0.48), 0.05, 512, 512, 20, seed=7)
T.img('soil', 1024, 128, [(202, 882), (318, 834), (324, 862), (208, 912)], nx=4, k=0.95)
T.img('trough', 1024, 192, [(192, 962), (278, 918), (278, 954), (192, 998)], nx=4)
T.img('blue', 512, 192, [(548, 530), (688, 553), (688, 573), (548, 550)])
T.solid('metal', (0.52, 0.43, 0.35), 0.06)
T.solid('pipe', (0.50, 0.47, 0.43), 0.05)
T.solid('black', (0.13, 0.125, 0.12), 0.02)
m.textures(T, rough=0.6)
# стекло — отдельная картинка с альфой (значок и игра видят прозрачность): верхняя половина чистая, нижняя в налёте
rows = []
for dirty in (False, True):          # строки снизу вверх у Blender: сначала будущий низ картинки
    c = glass(256, 256, dirty)
    a = np.clip(0.24 + (c.mean(2) - 0.72) * 0.9, 0.2, 0.55)
    if dirty:
        y = np.mgrid[0:256, 0:256][0] / 256
        a = np.maximum(a, np.clip((y - 0.62) / 0.38, 0, 1) * 0.65)
    rows.append(np.dstack([c, a]).astype(np.float32))
img = bpy.data.images.new('greenhouse_glass', 256, 512, alpha=True)
img.pixels.foreach_set(np.concatenate([rows[0], rows[1]])[::-1].ravel())
img.filepath_raw = os.path.join(tempfile.mkdtemp(), 'greenhouse_glass.png')
img.file_format = 'PNG'
img.save()
gm = bpy.data.materials.new('greenhouse_glass')
gm.use_nodes = True
bsdf = next(n for n in gm.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
tn = gm.node_tree.nodes.new('ShaderNodeTexImage')
tn.image = img
gm.node_tree.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
gm.node_tree.links.new(tn.outputs['Alpha'], bsdf.inputs['Alpha'])
bsdf.inputs['Roughness'].default_value = 0.25
gm.surface_render_method = 'BLENDED'
GLASS = m.material(gm)

RX, EAVE, RZ = 2.92, 2.2, 1.72
YS = [-4.4 + i * 8.8 / 5 for i in range(6)]
arch = lambda x, rx=RX, rz=RZ: EAVE + rz * math.sqrt(max(1 - (x / rx) ** 2, 0))
sq = lambda a, b: [(-a, -b), (a, -b), (a, b), (-a, b)]

# рёбра
path = [(RX, 0.0), (RX, EAVE)] + [(RX * math.cos(math.pi * k / 28), EAVE + RZ * math.sin(math.pi * k / 28)) for k in range(1, 28)] + [(-RX, EAVE), (-RX, 0.0)]
for y in YS:
    m.add(sweep([(x, y, z) for x, z in path], sq(0.075, 0.075), up=(0, 1, 0)), 'cream')
    for x in (-RX, RX):
        m.add(box((x - 0.08 if x > 0 else x - 0.08, y - 0.1, 0), (x + 0.08, y + 0.1, 0.26), 0.02), 'dirty')
# продольные обвязки
for x in (-RX, RX):
    m.add(box((x - 0.06, YS[0], 0), (x + 0.06, YS[-1], 0.2), 0.015), 'dirty')
    for z, h in ((1.15, 0.035), (EAVE, 0.05)):
        m.add(box((x - 0.045, YS[0], z - h), (x + 0.045, YS[-1], z + h), 0.012), 'cream')
# пол
m.add(box((-RX, YS[0], 0), (RX, YS[-1], 0.025)), 'floor')


def pane(pts, tex='glass'):
    """стекло по сетке точек pts[i][j]; UV по сетке"""
    bm = sheet(pts)
    lay = bm.loops.layers.uv.active
    bm.verts.ensure_lookup_table()
    ni, nj = len(pts) - 1, len(pts[0]) - 1
    uv = {}
    k = 0
    for i in range(ni + 1):
        for j in range(nj + 1):
            uv[k] = (i / ni, 1 - j / nj)
            k += 1
    bm.verts.index_update()
    for f in bm.faces:
        for l in f.loops:
            u, v = uv[l.vert.index]     # v = 1 — низ стекла
            l[lay].uv = (0.005 + u * 0.99, (0.5 if tex == 'glass' else 0.0) + 0.005 + (1 - v) * 0.49)
    m.add(bm, mi=GLASS)


MISSING = {(1, 'up'), (2, 'low'), (3, 'up')}      # правая стена, разные пролёты
for i in range(5):
    y0, y1 = YS[i] + 0.04, YS[i + 1] - 0.04
    for x in (-RX, RX):
        for key, z0, z1 in (('low', 0.18, 1.13), ('up', 1.17, EAVE - 0.02)):
            if x > 0 and (i, key) in MISSING:
                continue
            pane([[(x, y, z0), (x, y, z1)] for y in (y0, y1)], 'glasslow' if key == 'low' else 'glass')
    for a0, a1 in ((0, 90), (90, 180)):
        A = [math.radians(a0 + (a1 - a0) * k / 10) for k in range(11)]
        pane([[(RX * math.cos(a), y, EAVE + RZ * math.sin(a)) for a in A] for y in (y0, y1)])

# торцы
for y, front in ((YS[0], True), (YS[-1], False)):
    mull = (-1.8, -0.66, 0.66, 1.8)
    for x in mull:
        m.add(box((x - 0.05, y - 0.05, 0), (x + 0.05, y + 0.05, arch(x) - 0.02), 0.012), 'cream')
    m.add(box((-RX, y - 0.045, EAVE - 0.05), (RX, y + 0.045, EAVE + 0.05), 0.012), 'cream')
    spans = [(-RX, -1.8), (-1.8, -0.66), (-0.66, 0.66), (0.66, 1.8), (1.8, RX)]
    for x0, x1 in spans:
        door = front and x0 < 0 < x1
        if door:
            pane([[(x, y, z) for z in (2.08, EAVE)] for x in (x0, x1)])
        else:
            pane([[(x, y, z) for z in (0.18, 1.13)] for x in (x0, x1)], 'glasslow')
            pane([[(x, y, z) for z in (1.17, EAVE)] for x in (x0, x1)])
            for z0, z1 in ((0, 0.2), (1.12, 1.18)):
                m.add(box((x0, y - 0.04, z0), (x1, y + 0.04, z1), 0.01), 'dirty' if z0 == 0 else 'cream')
        X = [x0 + (x1 - x0) * k / 6 for k in range(7)]
        pane([[(x, y, EAVE), (x, y, max(arch(x), EAVE + 0.02))] for x in X])
    if front:
        for x in (-0.66, 0.66):
            m.add(box((x - 0.065, y - 0.065, 0), (x + 0.065, y + 0.065, 2.1), 0.02), 'cream')
        m.add(box((-0.66, y - 0.065, 2.0), (0.66, y + 0.065, 2.12), 0.02), 'cream')

# лотки с землёй
for sx in (-1, 1):
    xi, xo = sx * 2.02, sx * 2.82
    a, b = min(xi, xo), max(xi, xo)
    for x0, x1, y0, y1 in ((a, a + 0.08, -4.0, 4.0), (b - 0.08, b, -4.0, 4.0), (a + 0.08, b - 0.08, -4.0, -3.92), (a + 0.08, b - 0.08, 3.92, 4.0)):
        m.add(box((x0, y0, 0), (x1, y1, 0.6), 0.018), 'trough')
    for yy in (-2.0, 0.0, 2.0):
        m.add(box((a - 0.012, yy - 0.025, 0), (b + 0.012, yy + 0.025, 0.585), 0.008), 'trough')
    grid = [[(a + 0.075 + (b - a - 0.15) * j / 4, -3.93 + 7.86 * i / 44,
              0.49 + (random.uniform(-0.04, 0.06) if 0 < j < 4 else 0)) for j in range(5)] for i in range(45)]
    g = sheet(grid)
    for f in g.faces:
        if f.normal.z < 0:
            f.normal_flip()
    g.normal_update()
    mapuv(g, m.R, 'soil', lambda co, n, a=a, b=b: (((co.y + 4) / 4) % 1.0 if co.y < 3.99 else 1.0, (co.x - a) / (b - a)))
    m.add(g)

# рельс и кронштейны на каждом ребре
m.add(box((-0.07, YS[0], 3.64), (0.07, YS[-1], 3.76), 0.015), 'metal')
for y in YS:
    m.add(box((-0.14, y - 0.095, 3.6), (0.14, y + 0.095, 3.87), 0.025), 'metal')
    d = -1 if y > 0 else 1
    for x in (-0.08, 0.08):
        m.add(rod([(x, y + d * 0.095, 3.79), (x, y + d * 0.12, 3.79)], 0.028, 8), 'pipe')

# каретка
m.node('carriage', (0, 0, 3.7))
C = 'carriage'
m.add(box((-1.0, -0.42, 3.02), (1.0, 0.42, 3.42), 0.07, 2), 'blue', to=C)
m.add(box((-0.75, -0.3, 2.93), (0.75, 0.3, 3.03), 0.02), 'metal', to=C)
for x in (-0.72, 0.72):
    m.add(box((x - 0.05, -0.44, 3.02), (x + 0.05, -0.415, 3.38), 0.008), 'metal', to=C)
for y in (-0.3, 0.3):
    m.add(box((-0.2, y - 0.06, 3.4), (-0.11, y + 0.06, 3.76), 0.012), 'metal', to=C)
    m.add(box((0.11, y - 0.06, 3.4), (0.2, y + 0.06, 3.76), 0.012), 'metal', to=C)
    m.add(rod([(-0.24, y, 3.73), (0.24, y, 3.73)], 0.045, 10), 'pipe', to=C)
for x in (-0.55, 0.55):
    m.add(rod([(x, 0, 2.96), (x, 0, 2.8)], 0.055, 10), 'pipe', to=C)
m.add(rod([(-2.6, 0, 2.8), (2.6, 0, 2.8)], 0.045, 10), 'pipe', to=C)
for x in (-2.6, -2.35, -2.1, 2.1, 2.35, 2.6):
    m.add(rod([(x, 0, 2.82), (x, 0, 2.72)], 0.055, 10), 'metal', to=C)
    m.add(rod([(x, 0, 2.73), (x, 0, 2.62)], 0.045, 12, 0.11), 'pipe', to=C)

# шланг: три петли на кольцах
HX, HZ = 0.2, 3.54
hang = [(0.45, 3.3), (1.7, HZ), (3.0, HZ), (4.34, 3.42)]
pts = []
for (ya, za), (yb, zb) in zip(hang, hang[1:]):
    for k in range(14):
        t = k / 14
        pts.append((HX, ya + (yb - ya) * t, za + (zb - za) * t - 0.55 * 4 * t * (1 - t)))
pts.append((HX, hang[-1][0], hang[-1][1]))
m.add(rod([(HX, 0.38, 3.28)] + pts, 0.042, 8), 'black')
for y, z in hang[1:-1]:
    ring = [(HX + 0.075 * math.cos(a), y, HZ + 0.075 * math.sin(a)) for a in (math.tau * k / 14 for k in range(15))]
    m.add(rod(ring, 0.018, 6), 'metal')
    m.add(box((0.05, y - 0.03, HZ + 0.02), (HX + 0.01, y + 0.03, 3.66), 0.008), 'metal')
m.add(rod([(HX, 4.3, 3.42), (HX, YS[-1] + 0.02, 3.42)], 0.09, 14), 'metal')
m.add(box((-0.66, YS[-1] - 0.03, 3.36), (0.66, YS[-1] + 0.03, 3.48), 0.008), 'cream')
m.export(points={'use': (0, -4.4, 0)})

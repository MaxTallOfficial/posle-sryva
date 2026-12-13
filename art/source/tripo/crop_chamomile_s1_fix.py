"""crop_chamomile_s1 (приёмка 2026-12-14): вместо перистых листьев были сплошные лопасти — зелень построена заново.
7 карточек с альфой (MASK), лист вырезан из concept.png (верхний), веером из одной точки, самый длинный вперёд (-Y).
art/source/lib/brun.sh art/source/tripo/crop_chamomile_s1_fix.py"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from b4_kit import *

ID = 'crop_chamomile_s1'
root, body = load(ID)
bpy.data.objects.remove(body)


def cp(x, y):
    """точка на рабочем кадре (кроп концепта 100,250 в масштабе 0,75) -> пиксели concept.png"""
    return np.array((100 + x / 0.75, 250 + y / 0.75))


src, w, h = concept_pixels(ID)
rgb = src[..., :3]
green = ((rgb.max(2) - rgb.min(2)) > 0.11) | (rgb.mean(2) < 0.55)
# только верхний лист: многоугольник и связный кусок от жилки
poly = [cp(*p) for p in ((690, 25), (750, 25), (862, 150), (852, 300), (800, 345), (798, 420), (762, 470), (740, 560),
                         (724, 620), (716, 662), (668, 662), (655, 590), (620, 500), (575, 420), (532, 300), (538, 150), (620, 70))]
yy, xx = np.mgrid[0:h, 0:w]
inside = np.zeros((h, w), bool)
for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
    if y1 != y2:
        inside ^= ((y1 > yy) != (y2 > yy)) & (xx < x1 + (yy - y1) / (y2 - y1) * (x2 - x1))
want = green & inside
sx, sy = cp(693, 400).astype(int)
leaf = np.zeros((h, w), bool)
seed = np.argwhere(want[sy - 15:sy + 15, sx - 15:sx + 15])[0] + (sy - 15, sx - 15)
stack = [tuple(seed)]
leaf[stack[0]] = True
while stack:
    y, x = stack.pop()
    for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
        if want[q] and not leaf[q]:
            leaf[q] = True
            stack.append(q)
print('LEAF px', int(leaf.sum()))

# выпрямить: ряд 0 — кончик, низ — основание черешка
TW, TH = 256, 512
base, tip = cp(692, 660), cp(718, 36)
d = tip - base
L = np.linalg.norm(d)
d /= L
n = np.array((-d[1], d[0]))  # вправо на картинке
WPX = 430.0
acc = np.zeros((TH, TW, 4))
for ox, oy in ((.25, .25), (.75, .25), (.25, .75), (.75, .75)):
    u = (np.arange(TW) + ox) / TW - 0.5
    t = 1 - (np.arange(TH) + oy) / TH
    p = base + d * (t[:, None, None] * L) + n * (u[None, :, None] * WPX)
    x = np.clip(p[..., 0].astype(int), 0, w - 1)
    y = np.clip(p[..., 1].astype(int), 0, h - 1)
    a = leaf[y, x].astype(float)
    acc[..., :3] += rgb[y, x] * a[..., None]
    acc[..., 3] += a
col = acc[..., :3] / np.maximum(acc[..., 3:4], 1e-6)
alpha = acc[..., 3] / 4
# цвет листа расползается в прозрачное, чтобы на мипах не было серой каймы
known = alpha > 0
col[~known] = 0
while not known.all():
    s = np.zeros_like(col)
    m = np.zeros(known.shape)
    for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
        k = np.roll(known, sh, ax)
        s += np.roll(col, sh, ax) * k[..., None]
        m += k
    new = ~known & (m > 0)
    col[new] = s[new] / m[new][:, None]
    known |= new
rgba = np.dstack([col, alpha]).astype(np.float32)

im = bpy.data.images.new('chamomile_leaf', TW, TH, alpha=True)
im.pixels = rgba[::-1].ravel()
im.pack()
mat = bpy.data.materials.new('leaf')
mat.use_nodes = True
nt = mat.node_tree
bsdf = next(nd for nd in nt.nodes if nd.bl_idname == 'ShaderNodeBsdfPrincipled')
tx = nt.nodes.new('ShaderNodeTexImage')
tx.image = im
tx.extension = 'EXTEND'
rnd = nt.nodes.new('ShaderNodeMath')
rnd.operation = 'ROUND'  # экспортёр glTF читает это как alphaMode MASK, порог 0,5
nt.links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
nt.links.new(tx.outputs['Alpha'], rnd.inputs[0])
nt.links.new(rnd.outputs[0], bsdf.inputs['Alpha'])
bsdf.inputs['Roughness'].default_value = 0.85
bsdf.inputs['Metallic'].default_value = 0.0

# карточки: края ряда идут по силуэту листа
NU, NV = 4, 9
solid = alpha > 0.5
rows = []
for j in range(NV + 1):
    t = j / NV
    r0 = int(np.clip((1 - (j + 0.7) / NV) * TH, 0, TH - 1))
    r1 = int(np.clip((1 - (j - 0.7) / NV) * TH, 1, TH))
    xs = np.nonzero(solid[r0:r1].any(0))[0]
    lo, hi = (xs.min() / TW, (xs.max() + 1) / TW) if len(xs) else (0.45, 0.55)
    rows.append((t, max(0.0, lo - 0.015), min(1.0, hi + 0.015)))
# (азимут от «вперёд» -Y, длина, подъём)
LEAVES = ((0, 0.084, 0.0), (52, 0.073, 0.0012), (103, 0.077, 0.0004), (154, 0.072, 0.0016),
          (207, 0.074, 0.0008), (257, 0.078, 0.0020), (309, 0.072, 0.0010))
verts, faces, uvs, opaque = [], [], [], []
for az, length, lift in LEAVES:
    a = math.radians(az)
    f = np.array((math.sin(a), -math.cos(a), 0.0))
    s = np.array((-f[1], f[0], 0.0))
    width = length * WPX / L * 1.08

    def at(t, u, length=length, width=width, lift=lift):
        k = min(t / 0.7, 1.0)
        z = 0.004 + 0.03 * (1 - (1 - k) ** 2) - 0.007 * max(0.0, (t - 0.7) / 0.3) ** 2
        off = (u - 0.5) * width
        return f * (t * length) + s * off + np.array((0, 0, z + lift + 0.3 * abs(off)))

    i0 = len(verts)
    for t, lo, hi in rows:
        for i in range(NU + 1):
            u = lo + (hi - lo) * i / NU
            verts.append(at(t, u))
            uvs.append((u, t))
        opaque += [at(t, lo + 0.015), at(t, hi - 0.015)]
    for j in range(NV):
        for i in range(NU):
            q = i0 + j * (NU + 1) + i
            faces.append((q, q + 1, q + NU + 2, q + NU + 1))
# узелок в точке, откуда растут листья
px = (0.5, 0.03)
yk = int((1 - px[1]) * TH)
xs = np.nonzero(solid[yk])[0]
px = ((xs[len(xs) // 2] + 0.5) / TW, px[1])
i0, K = len(verts), 7
for rad, z in ((0.0065, 0.0), (0.0048, 0.0075)):
    for i in range(K):
        a = 2 * math.pi * i / K
        verts.append(np.array((rad * math.cos(a), rad * math.sin(a), z)))
        uvs.append(px)
verts.append(np.array((0, 0, 0.0105)))
uvs.append(px)
for i in range(K):
    j = (i + 1) % K
    faces.append((i0 + i, i0 + j, i0 + K + j, i0 + K + i))
    faces.append((i0 + K + i, i0 + K + j, i0 + 2 * K))

# видимый габарит 0,15 × 0,15 × 0,04
V_ = np.array(verts)
O = np.array(opaque + verts[i0:])
lo, hi = O.min(0), O.max(0)
S = np.array((0.15, 0.15, 0.04)) / np.array((hi[0] - lo[0], hi[1] - lo[1], hi[2]))
V_ *= S
me = bpy.data.meshes.new('Body')
me.from_pydata(V_.tolist(), [], faces)
lay = me.uv_layers.new(name='UVMap')
li = 0
for poly_ in me.polygons:
    poly_.use_smooth = True
    for i in poly_.loop_indices:
        lay.data[i].uv = uvs[me.loops[i].vertex_index]
me.materials.append(mat)
ob = bpy.data.objects.new('Body', me)
bpy.context.scene.collection.objects.link(ob)
ob.parent = root
print('VISIBLE', np.round((O.max(0) - O.min(0)) * S, 3).tolist())
export(ID)

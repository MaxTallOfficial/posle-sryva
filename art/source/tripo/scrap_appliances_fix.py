"""scrap_appliances (приёмка 2026-12-12), собрано заново по картинке: лежачий холодильник, дверца — узел
fridge_door (начало на нижней передней кромке, открывается поворотом +X), за ней камера; стиралка отдельно, наклонена
вперёд ~10° на заднюю кромку холодильника; микроволновка на корпусе; решётка вентилятора у правого торца; ржавых
пятен ровно 4 (два внизу дверцы, по одному на боках стиралки); 2,4×1,8×1,4. brun.sh scrap_appliances_fix.py IN OUT"""
import os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from scrap_kit import *
import bmesh

out = scene('scrap_appliances')
I = 'scrap_appliances'


def crop(x0, y0, x1, y1):                                        # рамка в пикселях картинки 1200
    a = concept(I)
    s = a.shape[1] / 1200
    return a[int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s), :3].copy()


def resize(c, n):
    ss = 4
    for axis in (0, 1):
        idx = ((np.arange(n * ss) + 0.5) * c.shape[axis] / (n * ss)).astype(int)
        c = np.take(c, idx, axis)
        c = c.reshape(c.shape[:axis] + (n, ss) + c.shape[axis + 1:]).mean(axis + 1)
    return c


GAIN = 1.09
ENAMEL = np.median(crop(120, 920, 340, 1040).reshape(-1, 3), 0)


def pic(name, rect, keep=None, size=512, erase=(), blob=None):
    """Картинка грани: кусок концепта; ржавчина вне keep(u, v) и прямоугольники erase (доли куска) — эмаль."""
    c = resize(crop(*rect), size)
    v, u = np.mgrid[0:size, 0:size] / size
    sat = (c.max(2) - c.min(2)) / np.maximum(c.max(2), 1e-3)
    bad = (sat > 0.27) & (c[..., 0] > c[..., 2])
    for _ in range(3):
        g = bad.copy()
        g[1:] |= bad[:-1]; g[:-1] |= bad[1:]; g[:, 1:] |= bad[:, :-1]; g[:, :-1] |= bad[:, 1:]
        bad = g
    if keep is not None:
        bad &= ~keep(u, v)
    for x0, y0, x1, y1 in erase:
        bad |= (u >= x0) & (u <= x1) & (v >= y0) & (v <= y1)
    wave = 0.02 * np.sin(13 * u + 5 * v) * np.sin(11 * v - 3 * u)
    good = ~bad & (sat < 0.25) & (c.max(2) > 0.5)
    fill = np.median(c[good], 0) if good.sum() > 500 else ENAMEL   # эмаль своего куска, без заплат по тону
    c[bad] = np.clip(fill * (1 + wave[bad][:, None]), 0, 1)
    if blob is not None:                                         # своё пятно: (u, v, радиус по u, по v)
        du, dv = (u - blob[0]) / blob[2], (v - blob[1]) / blob[3]
        ang = np.arctan2(dv, du)
        edge = 1 + 0.09 * np.sin(3 * ang + 1) + 0.07 * np.sin(7 * ang) + 0.05 * np.sin(17 * ang + 2)
        d = np.sqrt(du * du + dv * dv) / edge
        tone = 1 + 0.14 * np.sin(21 * u + 9 * v) * np.sin(17 * v - 6 * u)
        c[d < 1.0] = np.array((0.50, 0.29, 0.19)) * tone[d < 1.0][:, None]
        ring = (d >= 1.0) & (d < 1.09)
        c[ring] = c[ring] * 0.5 + np.array((0.62, 0.42, 0.28)) * 0.5
    px = np.ones((size, size, 4), np.float32)
    px[..., :3] = np.clip(c * GAIN, 0, 1)[::-1]
    return image_mat(f'{I}_{name}', px, (1, 1))


def project(o, face_pick, material, uv):
    """Грани face_pick(нормаль) получают картинку: uv(точка) → (u вправо, v вверх) в долях."""
    o.data.materials.append(material)
    k = len(o.data.materials) - 1
    layer = o.data.uv_layers.active.data
    o.data.update()
    for p in o.data.polygons:
        if face_pick(p.normal):
            p.material_index = k
            for li in p.loop_indices:
                layer[li].uv = uv(o.data.vertices[o.data.loops[li].vertex_index].co)


def clamp(v):
    return min(0.999, max(0.001, v))


def torus(name, center, axis, R, r, material, n=20, m=8):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    tile = material['tile']
    rot = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized()).to_matrix()
    V = [[bm.verts.new(Vector(center) + rot @ Vector(((R + r * math.cos(2 * math.pi * j / m)) * math.cos(2 * math.pi * i / n),
                                                      (R + r * math.cos(2 * math.pi * j / m)) * math.sin(2 * math.pi * i / n),
                                                      r * math.sin(2 * math.pi * j / m)))) for j in range(m)]
         for i in range(n)]
    for i in range(n):
        for j in range(m):
            keys = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            f = bm.faces.new([V[a % n][b % m] for a, b in keys])
            for lp, (a, b) in zip(f.loops, keys):
                lp[uvl].uv = (a * 2 * math.pi * R / n / tile[0], b * 2 * math.pi * r / m / tile[1])
    bm.normal_update()
    return obj(name, bm, [material])


enamel = mat(I, 'enamel', (120 / 1200, 920 / 1200, 340 / 1200, 1040 / 1200), (0.85, 0.55), size=256, gain=GAIN, rough=0.55)
liner = flat('scrap_fridge_liner', (0.72, 0.71, 0.66), 0.08)
metal = flat('scrap_appl_metal', (0.50, 0.47, 0.43), 0.14)
rusty = flat('scrap_appl_rusty', (0.45, 0.32, 0.23), 0.3)
dark = flat('scrap_appl_dark', (0.17, 0.155, 0.14), 0.1)

# ---------- холодильник: корпус с камерой ----------
FX0, FX1, FY0, FY1, FZ0, FZ1 = -1.2, 0.90, -0.80, -0.10, 0.0, 0.74
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1)
bmesh.ops.scale(bm, vec=(FX1 - FX0, FY1 - FY0, FZ1 - FZ0), verts=bm.verts)
bm.transform(Matrix.Translation(((FX0 + FX1) / 2, (FY0 + FY1) / 2, (FZ0 + FZ1) / 2)))
bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.045, offset_type='OFFSET', segments=2, profile=0.5, affect='EDGES')
bm.normal_update()
front = max((f for f in bm.faces if f.normal.y < -0.99), key=lambda f: f.calc_area())
inset = bmesh.ops.inset_region(bm, faces=[front], thickness=0.075, use_even_offset=True)
deep = bmesh.ops.extrude_discrete_faces(bm, faces=[front])['faces'][0]
bmesh.ops.translate(bm, vec=(0, 0.34, 0), verts=deep.verts)
bm.normal_update()
box_uv(bm, bm.faces, enamel['tile'], long=0, shift=(0.15, 0.1))
inner = [f for f in bm.faces if f is deep or (all(FX0 + 0.1 < v.co.x < FX1 - 0.1 for v in f.verts)
                                              and all(v.co.y < FY0 + 0.36 for v in f.verts)
                                              and all(0.1 < v.co.z < FZ1 - 0.1 for v in f.verts))]
for f in inner:
    f.material_index = 1
box_uv(bm, inner, liner['tile'])
parts = [obj('fridge', bm, [enamel, liner])]
parts.append(box('shelf', (1.86, 0.30, 0.016), (-0.15, FY0 + 0.19, 0.38), metal, bevel=0.004, long=0))

# ---------- дверца ----------
DX0, DX1, DZ0, DZ1, DY = FX0 + 0.075, FX1 - 0.04, 0.045, 0.697, -0.862
door_parts = [box('slab', (DX1 - DX0, 0.062, DZ1 - DZ0), ((DX0 + DX1) / 2, DY + 0.031, (DZ0 + DZ1) / 2), enamel,
                  bevel=0.022, long=0)]
front_pic = pic('door', (92, 342, 602, 532), size=512,
                keep=lambda u, v: (v > 0.6) & ((u < 0.22) | ((u > 0.6) & (u < 0.86))),
                erase=((0.02, 0.02, 0.50, 0.23),))
project(door_parts[0], lambda n: n.y < -0.9, front_pic,
        lambda c: (clamp((c.x - DX0) / (DX1 - DX0)), clamp((c.z - DZ0) / (DZ1 - DZ0))))
project(door_parts[0], lambda n: n.y > 0.9, liner, lambda c: (c.x / 0.6, c.z / 0.6))
for x in (-0.99, -0.29):
    door_parts.append(box('post', (0.05, 0.05, 0.05), (x, DY - 0.012, 0.60), metal, bevel=0.01))
door_parts.append(tube('handle', (-1.04, DY - 0.035, 0.60), (-0.24, DY - 0.035, 0.60), 0.026, metal, wall=0, n=10))

# ---------- микроволновка на корпусе ----------
MX0, MX1, MY0, MY1, MZ0, MZ1 = 0.15, 0.82, -0.70, -0.20, 0.74, 1.155
mw = box('micro', (MX1 - MX0, MY1 - MY0, MZ1 - MZ0), ((MX0 + MX1) / 2, (MY0 + MY1) / 2, (MZ0 + MZ1) / 2), enamel,
         bevel=0.03, long=0)
project(mw, lambda n: n.y < -0.9, pic('micro', (431, 222, 604, 326)),
        lambda c: (clamp((c.x - MX0) / (MX1 - MX0)), clamp((c.z - MZ0) / (MZ1 - MZ0))))
parts.append(mw)
for z in (1.004, 0.873):
    parts.append(tube('knob', (0.743, MY0 + 0.01, z), (0.743, MY0 - 0.028, z), 0.043, metal, wall=0, n=12))
    parts.append(box('notch', (0.016, 0.012, 0.062), (0.743, MY0 - 0.028, z), dark, rot=(0, 25, 0), bevel=0))

# ---------- решётка вентилятора, прислонена к правому торцу ----------
GR = 0.385
gp = []
gp.append(torus('ring', (0, 0, 0), (1, 0, 0), GR, 0.038, metal, n=20, m=8))
gp.append(torus('ring_in', (0.008, 0, 0), (1, 0, 0), GR - 0.055, 0.016, rusty, n=20, m=6))
for i in range(9):
    y = -0.28 + i * 0.07
    h = math.sqrt((GR - 0.03) ** 2 - y * y)
    gp.append(tube('bar', (0, y, -h), (0, y, h), 0.015, rusty if i % 4 == 1 else metal, wall=0, n=6))
for z in (-0.13, 0.13):
    h = math.sqrt((GR - 0.03) ** 2 - z * z)
    gp.append(tube('rail', (-0.024, -h, z), (-0.024, h, z), 0.014, metal, wall=0, n=6))
lean = Matrix.Rotation(math.radians(-16), 4, 'Z') @ Matrix.Rotation(math.radians(-13), 4, 'Y')
pts = [lean @ v.co for o in gp for v in o.data.vertices]
move = Matrix.Translation((1.2 - max(p.x for p in pts), -0.44, -min(p.z for p in pts))) @ lean
for o in gp:
    o.data.transform(move)
parts += gp

# ---------- стиралка (строится стоя, начало на нижней передней кромке) ----------
WW, WD, WH = 0.84, 0.66, 1.28
w = []
body_w = box('washer', (WW, WD, WH), (0, WD / 2, WH / 2), enamel, bevel=0.05, long=2)
project(body_w, lambda n: n.x < -0.9, pic('washer_l', (795, 815, 915, 1070), keep=lambda u, v: v > 0.42),
        lambda c: (clamp((WD - c.y) / WD), clamp(c.z / WH)))
project(body_w, lambda n: n.x > 0.9, pic('washer_r', (120, 920, 340, 1040), blob=(0.56, 0.68, 0.30, 0.17)),
        lambda c: (clamp(c.y / WD), clamp(c.z / WH)))
w.append(body_w)
w.append(box('lid', (WW + 0.03, WD + 0.03, 0.085), (0, WD / 2, WH - 0.02), enamel, bevel=0.028, long=0))
w.append(box('panel', (WW - 0.07, 0.03, 0.175), (0, -0.006, WH - 0.135), liner, bevel=0.01, long=0))
w.append(box('drawer', (0.22, 0.014, 0.085), (-0.245, -0.024, WH - 0.135), metal, bevel=0.005))
w.append(box('slot', (0.15, 0.008, 0.022), (-0.245, -0.033, WH - 0.145), dark, bevel=0))
w.append(box('screen', (0.20, 0.014, 0.09), (0.25, -0.022, WH - 0.135), dark, bevel=0.005))
w.append(tube('dial', (0.015, -0.015, WH - 0.135), (0.015, -0.06, WH - 0.135), 0.046, metal, wall=0, n=14))
PZ = 0.80
w.append(torus('port', (0, -0.012, PZ), (0, 1, 0), 0.225, 0.052, metal, n=26, m=8))
w.append(torus('seal', (0, -0.012, PZ), (0, 1, 0), 0.168, 0.02, dark, n=24, m=6))
bm = bmesh.new()                                                  # стекло-купол
uvl = bm.loops.layers.uv.new('UVMap')
glass = pic('glass', (214, 213, 302, 299), size=256)
rings = [(0.175, 0.0), (0.14, -0.035), (0.08, -0.058)]
V = [[bm.verts.new((r * math.cos(2 * math.pi * k / 20), y, PZ + r * math.sin(2 * math.pi * k / 20))) for k in range(20)]
     for r, y in rings]
tip = bm.verts.new((0, -0.066, PZ))
for a in range(len(rings) - 1):
    for k in range(20):
        bm.faces.new((V[a][k], V[a][(k + 1) % 20], V[a + 1][(k + 1) % 20], V[a + 1][k]))
for k in range(20):
    bm.faces.new((V[-1][k], V[-1][(k + 1) % 20], tip))
bm.faces.new(V[0][::-1])
for f in bm.faces:
    for lp in f.loops:
        lp[uvl].uv = (0.5 + lp.vert.co.x / 0.36, 0.5 + (lp.vert.co.z - PZ) / 0.36)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
w.append(obj('glass', bm, [glass]))
w.append(box('latch', (0.05, 0.03, 0.13), (0.268, -0.045, PZ), metal, bevel=0.012))
w.append(box('back_panel', (WW - 0.18, 0.016, WH - 0.34), (0, WD + 0.004, WH / 2 - 0.04), enamel, bevel=0.008, long=2))

# наклон вперёд 10° и вбок 8°, затем опустить на землю и прижать к задней кромке холодильника
tilt = Matrix.Rotation(math.radians(8), 4, 'Y') @ Matrix.Rotation(math.radians(10), 4, 'X')
for o in w:
    o.data.transform(tilt)
pts = np.concatenate([coords(o) for o in w])
k = (1.4 + 0.0) / (pts[:, 2].max() - pts[:, 2].min())            # высота кучи — ровно 1,4 м
low = pts[:, 2].min()
for o in w:
    o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((0, 0, -low)))
pts = np.concatenate([coords(o) for o in w])
# касание: ни одна точка стиралки не заходит в холодильник (сверху y < FY1 ниже FZ1)
bvh_pts = []
for o in w:
    me = o.data
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        a, b, c = (np.array(me.vertices[i].co) for i in t.vertices)
        for i in range(9):
            for j in range(9 - i):
                bvh_pts.append(a + (b - a) * i / 8 + (c - a) * j / 8)
bvh_pts = np.array(bvh_pts)
push = FY1 + 0.004 - bvh_pts[bvh_pts[:, 2] < FZ1][:, 1].min()
left = -1.19 - pts[:, 0].min()
for o in w:
    o.data.transform(Matrix.Translation((left, push, 0)))
parts += w

body = assemble(parts)
door = assemble(door_parts, name='fridge_door')

# ---------- габарит 2,4×1,8×1,4 ----------
co = np.concatenate([coords(body), coords(door)])
mn, mx = co.min(0), co.max(0)
print('OPEN raw dims', [round(float(v), 3) for v in mx - mn], 'washer k', round(float(k), 3), 'push', round(float(push), 3))
S = Matrix.Diagonal((2.4 / (mx[0] - mn[0]), 1.8 / (mx[1] - mn[1]), 1.4 / (mx[2] - mn[2]), 1))
S = S @ Matrix.Translation((-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -mn[2]))
body.data.transform(S)
door.data.transform(S)
hinge = S @ Vector(((DX0 + DX1) / 2, DY, DZ0))
door.data.transform(Matrix.Translation(-hinge))
door.location = hinge
door.name = door.data.name = 'fridge_door'
point('hit', tuple(S @ Vector((0.84, DY - 0.02, 0.66))))
print('OPEN body', open_edges(body), 'door', open_edges(door), 'hinge', [round(v, 3) for v in hinge])
export(out)

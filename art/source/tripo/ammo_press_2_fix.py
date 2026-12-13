"""Патронный пресс ур. 2: механика построена заново по записи (ось под ползуном, кривошип, две тяги вверх, толкатель от того же
пальца, шкив на прямой оси, ремень, подшипниковая стойка), без шестигранника под ползуном; рама светлой сталью; прутков 12;
стенка ровная: скошенный верх срезан на 2,80, сверху ряд блоков до 3,15
(size_m 3,1); карта цвета 2048. Узлы turret, ram, pulley, links, push_rod, drive_belt.
art/source/lib/brun.sh art/source/tripo/ammo_press_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('ammo_press_2', straight=False)
AY, AZ = -0.46, 1.80                     # ось: слева направо, под ползуном
PY, PZ = -0.60, 1.80                     # палец кривошипа (вперёд)
WY, WZ = -0.48, 2.15                     # палец ползуна
WX = 1.32                                # шкив
MY, MZ, MR = 0.0, 0.58, 0.34             # нижний охват ремня (мотор)
TC = Vector((-0.033, -0.364, 2.70))      # ось головки
SEG = [((0.49, 1.84), (0.28, 0.40)), ((-0.52, 1.84), (-0.32, 0.40))]      # прежние ветви ремня (y, z)

iron = tone(body, lambda c, n: c.x > 1.1 and c.z > 1.4 and -0.45 < c.y < 0.3)
# плитки блоков — с чистой задней стороны стенки
ybw = wall(body, (-1.3, 10, 2.2), (0, -1, 0))
blockA = bake_tile(body, mat, (-1.55, -1.05, 2.12, 2.36), ybw, side=1, tol=0.06)
blockB = bake_tile(body, mat, (0.35, 0.85, 1.55, 1.79), ybw, side=1, tol=0.06)
# яркость — как у лицевых блоков
want = np.array(tone(body, lambda c, n: n.y < -0.9 and c.x < -0.9 and 2.3 < c.z < 2.9 and c.y > 0.3))
print('BLOCK', want.round(2), blockA.mean((0, 1)).round(2))
blockA, blockB = [np.clip(t * (want * 1.04 / t.mean((0, 1))), 0, 1).astype(np.float32) for t in (blockA, blockB)]
atlas = Atlas('ammo_press_2', {'iron': iron, 'iron_dark': [v * 0.7 for v in iron], 'steel': (0.55, 0.56, 0.57), 'rod': (0.66, 0.67, 0.69),
                               'belt': (0.17, 0.16, 0.15), 'blockA': blockA, 'blockB': blockB, 'mortar': (0.22, 0.20, 0.17)}, roughness=0.6)


def empty_bm():
    b = bmesh.new()
    b.loops.layers.uv.new('UVMap')
    return b


def seg_dist(p, a, b):
    a, b, p = Vector(a), Vector(b), Vector(p)
    t = max(0, min(1, (p - a).dot(b - a) / (b - a).length_squared))
    return (a + (b - a) * t - p).length


# треугольники: новые части не должны вывести вещь за 15 000 — сетку модели слегка прореживаем
dec = body.modifiers.new('dec', 'DECIMATE')
dec.ratio = 0.77
bpy.context.view_layer.objects.active = body
bpy.ops.object.modifier_apply(modifier=dec.name)
bm = newbm(body)
# --- головка --------------------------------------------------------------------------------------------------------
rad = lambda c: math.hypot(c.x - TC.x, c.y - TC.y)
cut_faces(bm, lambda f: rad(f.calc_center_median()) < 0.66 and f.calc_center_median().z > 2.6, [((0, 0, 2.688), (0, 0, 1))])
turret = take(bm, lambda c, f: c.z > 2.688 and rad(c) < 0.62)
ngon(turret, atlas, 'iron_dark', [(TC.x + 0.22 * math.cos(a), TC.y + 0.22 * math.sin(a), 2.70) for a in (2 * math.pi * k / 20 for k in range(20))], up=(0, 0, -1))
# --- прежние шкив, верх ремня, стойка и хвост оси -------------------------------------------------------------------
zone = lambda f: f.calc_center_median().x > 0.5 and f.calc_center_median().y < 0.5
cut_faces(bm, zone, [((0.575, 0, 0), (1, 0, 0)), ((0, 0, 1.262), (0, 0, 1))])
print('DROP right', drop(bm, lambda c, n: c.x > 0.575 and 1.262 < c.z < 2.66 and c.y < 0.47))
print('DROP belt', drop(bm, lambda c, n: 1.0 < c.x < 1.6 and 0.36 < c.z <= 1.262 and c.y < 0.47
                        and (min(seg_dist((c.y, c.z), a, b) for a, b in SEG) < 0.05 or (c.z > 0.93 and c.x > 1.07))))
# --- прежние ползун, тяги, кривошип, толкатель ----------------------------------------------------------------------
box_ = lambda x0, x1, y0, y1, z0, z1: (lambda c, n=None: x0 < c.x < x1 and y0 < c.y < y1 and z0 < c.z < z1)
near = lambda f: -0.4 < f.calc_center_median().x < 0.46 and -0.95 < f.calc_center_median().y < 0.2 and 1.3 < f.calc_center_median().z < 2.6
cut_faces(bm, near, [((-0.275, 0, 0), (1, 0, 0)), ((0.345, 0, 0), (1, 0, 0)), ((0, 0, 1.47), (0, 0, 1)), ((0, 0, 2.362), (0, 0, 1)),
                     ((0, 0, 1.388), (0, 0, 1))])
print('DROP mech', drop(bm, box_(-0.275, 0.345, -0.95, 0.2, 1.47, 2.362)))
rod_old = [v.co for v in bm.verts if 0.24 < v.co.x < 0.40 and 2.40 < v.co.z < 2.50 and v.co.y < -0.45]
gy = float(np.median([v.y for v in rod_old])) if rod_old else -0.62
print('ROD old y', round(gy, 3), len(rod_old))
print('DROP rod', drop(bm, box_(0.24, 0.40, gy - 0.09, gy + 0.09, 2.362, 2.545)))
print('DROP hex', drop(bm, box_(-0.22, 0.22, -0.82, -0.38, 1.388, 1.52)))
ngon(bm, atlas, 'steel', [(-0.01 + 0.19 * math.cos(a), -0.59 + 0.17 * math.sin(a), 1.386) for a in (2 * math.pi * k / 24 for k in range(24))], up=(0, 0, 1))
# --- прежние прутки -------------------------------------------------------------------------------------------------
rk = lambda f: 0.8 < f.calc_center_median().x < 1.95 and f.calc_center_median().y < -0.65 and f.calc_center_median().z < 0.8
cut_faces(bm, rk, [((0, 0, 0.375), (0, 0, 1))])
print('DROP rods', drop(bm, box_(0.89, 1.845, -1.15, -0.70, 0.375, 0.8)))

# --- рама светлой сталью: перекрашиваем её место в атласе -----------------------------------------------------------
bm.normal_update()
uvl = bm.loops.layers.uv.active
frame = [f for f in bm.faces if f.material_index == 0 and box_(-0.6, 0.63, -0.82, -0.1, 1.262, 2.686)(f.calc_center_median())]
tris_uv = [[tuple(l[uvl].uv) for l in f.loops] for f in frame]
print('FRAME faces', len(frame))


def light_steel(px):
    H_, W_ = px.shape[:2]
    mask = np.zeros((H_, W_), bool)
    for poly in tris_uv:
        P = np.array(poly) * (W_ - 1, H_ - 1)
        for k in range(1, len(P) - 1):
            a, b, c = P[0], P[k], P[k + 1]
            x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 2
            x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 3
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W_), min(y1, H_)
            if x1 <= x0 or y1 <= y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
            d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(d) < 1e-6:
                continue
            u = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / d
            v = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / d
            # запас 1,5 пикселя вокруг треугольника
            e = 1.5 / math.sqrt(abs(d))
            mask[y0:y1, x0:x1] |= (u >= -e) & (v >= -e) & (u + v <= 1 + e)
    lum = px[mask] @ np.array([0.3, 0.59, 0.11], np.float32)
    px[mask] = np.clip((0.19 + lum * 0.98)[:, None] * np.array([0.98, 1.0, 1.03], np.float32), 0, 1)
    print('STEEL pixels', int(mask.sum()))
    return px


# --- новые части -----------------------------------------------------------------------------------------------------
def cyl(b, tile, a, c, r, n=14, rfn=None):
    tube_bm(b, atlas, tile, [a, c], r, n=n, rfn=rfn)


def bar(b, tile, a, c, w, t, x):
    """плоская тяга в плоскости x = const от a=(y, z) до c=(y, z): ширина w, толщина t"""
    a, c = Vector((x, *a)), Vector((x, *c))
    d = (c - a).normalized()
    s = Vector((0, -d.z, d.y)) * w / 2
    X = Vector((t / 2, 0, 0))
    V = [b.verts.new(p + q + k) for p in (a, c) for q in (-s, s) for k in (-X, X)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    faces = [b.faces.new([V[i] for i in f]) for f in F]
    bmesh.ops.recalc_face_normals(b, faces=faces)
    paint_faces(b, faces, atlas, tile)


pulley, links, ram, push, belt = empty_bm(), empty_bm(), empty_bm(), empty_bm(), empty_bm()
# ось, кривошип, палец
cyl(pulley, 'iron', (-0.50, AY, AZ), (WX + 0.15, AY, AZ), 0.06)
cyl(pulley, 'iron_dark', (-0.055, AY, AZ), (0.055, AY, AZ), 0.10, 18)
bar(pulley, 'iron_dark', (AY, AZ), (PY, PZ), 0.11, 0.09, 0.0)
cyl(pulley, 'steel', (-0.12, PY, PZ), (0.35, PY, PZ), 0.032)
# шкив: обод, шесть спиц, ступица
C = Vector((WX, AY, AZ))
prof = [(-0.10, 0.452), (-0.115, 0.47), (-0.115, 0.505), (-0.095, 0.522), (0.095, 0.522), (0.115, 0.505), (0.115, 0.47), (0.10, 0.452)]
NS = 40
rim = [[pulley.verts.new(C + Vector((dx, r * math.cos(2 * math.pi * k / NS), r * math.sin(2 * math.pi * k / NS)))) for dx, r in prof] for k in range(NS)]
rf = []
for k in range(NS):
    a, b_ = rim[k], rim[(k + 1) % NS]
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        rf.append(pulley.faces.new((a[i], a[j], b_[j], b_[i])))
bmesh.ops.recalc_face_normals(pulley, faces=rf)
paint_faces(pulley, rf, atlas, 'iron')
for k in range(6):
    a = 2 * math.pi * k / 6 + 0.26
    d = Vector((0, math.cos(a), math.sin(a)))
    tube_bm(pulley, atlas, 'iron', [C + d * 0.09, C + d * 0.46], 0.042, n=8)
cyl(pulley, 'iron', C + Vector((-0.095, 0, 0)), C + Vector((0.095, 0, 0)), 0.13, 20)
cyl(pulley, 'steel', C + Vector((-0.13, 0, 0)), C + Vector((0.135, 0, 0)), 0.05, 12)
# две тяги вверх от пальца к ползуну
for x in (-0.085, 0.085):
    bar(links, 'iron', (PY, PZ), (WY, WZ), 0.085, 0.032, x)
    for y, z in ((PY, PZ), (WY, WZ)):
        cyl(links, 'iron', (x - 0.02, y, z), (x + 0.02, y, z), 0.052, 16)
        cyl(links, 'steel', (x - 0.028, y, z), (x + 0.028, y, z), 0.02, 8)
# ползун: вилка на пальце, втулка, шток в направляющую
cyl(ram, 'steel', (-0.12, WY, WZ), (0.12, WY, WZ), 0.027)
add_box(ram, atlas, 'iron', (-0.058, WY - 0.062, WZ - 0.045), (0.058, WY + 0.062, WZ + 0.065), bevel=0.012)
cyl(ram, 'iron_dark', (0, WY, WZ + 0.055), (0, WY, WZ + 0.135), 0.075, 18)
cyl(ram, 'steel', (0, WY, WZ + 0.12), (0, WY, 2.43), 0.036)
# толкатель от того же пальца к зубчатому колесу
lo_, hi_ = Vector((0.31, PY, PZ)), Vector((0.31, gy, 2.565))
d = (hi_ - lo_).normalized()
cyl(push, 'iron', (0.272, PY, PZ), (0.348, PY, PZ), 0.052, 16)
cyl(push, 'iron', lo_, lo_ + d * 0.22, 0.036)
cyl(push, 'steel', lo_ + d * 0.2, hi_, 0.021, 10)
# ремень
C1, C2 = Vector((AY, AZ)), Vector((MY, MZ))
R1, R2 = 0.535, MR
v12 = C2 - C1
th, al = math.atan2(v12.y, v12.x), math.acos((R1 - R2) / v12.length)
pt = lambda c, r, a: (c + Vector((math.cos(a), math.sin(a))) * r, Vector((math.cos(a), math.sin(a))))
path = [pt(C1, R1, th + al + (2 * math.pi - 2 * al) * i / 24) for i in range(25)]
path += [pt(C2, R2, th - al + 2 * al * i / 12) for i in range(13)]
sec = []
for p, n in path:
    sec.append([belt.verts.new((WX + sx * 0.085, p.x + n.x * sr * 0.013, p.y + n.y * sr * 0.013)) for sx, sr in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
bf = []
for i, a in enumerate(sec):
    b_ = sec[(i + 1) % len(sec)]
    for k in range(4):
        bf.append(belt.faces.new((a[k], a[(k + 1) % 4], b_[(k + 1) % 4], b_[k])))
bmesh.ops.recalc_face_normals(belt, faces=bf)
paint_faces(belt, bf, atlas, 'belt')
# подшипники на стойках рамы (там, где проходит ось) и стойка у конца верстака
tree = BVHTree.FromBMesh(bm)
for ox, dx in ((-0.05, -1), (0.05, 1), (-5, 1), (0.70, -1)):
    hit = tree.ray_cast(Vector((ox, AY, AZ + 0.13)), Vector((dx, 0, 0)))[0]
    x = hit.x if hit else {(-0.05): -0.285, (0.05): 0.355, (-5): -0.50, (0.70): 0.56}[ox]
    s = -1 if (ox, dx) in ((-0.05, -1), (0.70, -1)) else 1
    face = x - s * 0.0 if hit else x
    out = 1 if (ox, dx) in ((0.05, 1), (-5, 1)) else -1
    inward = {(-0.05, -1): 1, (0.05, 1): -1, (-5, 1): -1, (0.70, -1): 1}[(ox, dx)]
    add_box(bm, atlas, 'steel', (min(x - inward * 0.02, x + inward * 0.035), AY - 0.12, AZ - 0.12), (max(x - inward * 0.02, x + inward * 0.035), AY + 0.11, AZ + 0.19), bevel=0.012)
    cyl(bm, 'iron_dark', (x, AY, AZ), (x + inward * 0.055, AY, AZ), 0.095, 18)
    print('BOSS', ox, round(x, 3), bool(hit))
add_box(bm, atlas, 'iron', (0.74, AY - 0.17, 1.245), (1.0, AY + 0.17, 1.31), bevel=0.012)
add_box(bm, atlas, 'iron', (0.805, AY - 0.10, 1.30), (0.935, AY + 0.10, AZ), bevel=0.02)
cyl(bm, 'iron', (0.795, AY, AZ), (0.945, AY, AZ), 0.125, 20)
cyl(bm, 'iron_dark', (0.775, AY, AZ), (0.965, AY, AZ), 0.085, 18)
for x in (0.765, 0.975):
    for y in (AY - 0.12, AY + 0.12):
        cyl(bm, 'steel', (x, y, 1.30), (x, y, 1.34), 0.024, 8)
# 12 прутков
A, B = Vector((0.935, -0.927, 0)), Vector((1.81, -0.822, 0))
side = Vector((-(B - A).y, (B - A).x, 0)).normalized() * 0.055
for q in (0.378,):
    Z = Vector((0, 0, q))
    ngon(bm, atlas, 'iron_dark', [A - (B - A).normalized() * 0.04 - side + Z, B + (B - A).normalized() * 0.04 - side + Z,
                                  B + (B - A).normalized() * 0.04 + side + Z, A - (B - A).normalized() * 0.04 + side + Z], up=(0, 0, 1))
for i in range(12):
    p = A.lerp(B, i / 11)
    tube_bm(bm, atlas, 'rod', [(p.x, p.y, 0.36), (p.x, p.y, 0.615), (p.x, p.y, 0.63)], 0.029, n=10, rfn=lambda k: 0.029 if k < 2 else 0.019)
# задняя стенка ровная: у Tripo верх наклонный (3,13 слева, 2,87 справа) — срезаем на ZC, сверху ряд блоков до ZT;
# боковые крылья ниже ZC и не задеты
ZC, ZT = 2.80, 3.15
yb_ = wall(body, (-1.5, 10, 2.7), (0, -1, 0))
yf_ = wall(body, (-1.5, -10, 2.7), (0, 1, 0))
print('WALL top y', round(yf_, 3), round(yb_, 3))
top = lambda c: c.y > 0.45 and -1.75 < c.x < 1.5
cut_faces(bm, lambda f: top(f.calc_center_median()) and f.calc_center_median().z > 2.4, [((0, 0, ZC), (0, 0, 1))])
print('DROP wall top', drop(bm, lambda c, n: top(c) and c.z > ZC))
add_box(bm, atlas, 'mortar', (-1.672, yf_ + 0.02, ZC - 0.015), (1.342, yb_ - 0.02, ZC + 0.02))      # закрыть срез
joints = [-1.69, -1.42, -0.73, 0.12, 0.93, 1.36]
for i, (x0, x1) in enumerate(zip(joints, joints[1:])):
    jit = (0.0, 0.008, -0.006, 0.005, -0.004)[i]
    add_box(bm, atlas, ('blockA', 'blockB')[i % 2], (x0 + 0.006, yf_ + jit, ZC), (x1 - 0.006, yb_ - jit, ZT), bevel=0.022)
    if i:
        add_box(bm, atlas, 'mortar', (x0 - 0.008, yf_ + 0.035, ZC), (x0 + 0.02, yb_ - 0.035, ZT - 0.04))

# за прежним шкивом в стенке дыра и смазанная фактура: два ряда блоков заново поверх
face = min(wall(bm, (x, -10, z), (0, 1, 0)) for x, z in ((1.44, 1.66), (1.44, 2.0), (0.62, 1.66), (0.62, 2.05)))
print('PATCH y', round(face, 3))
for i, (z0, z1, xs) in enumerate(((1.49, 1.83, (0.60, 1.11, 1.50)), (1.83, 2.17, (0.56, 0.90, 1.50)), (2.17, 2.45, (0.62, 1.20, 1.36)))):
    for j, (x0, x1) in enumerate(zip(xs, xs[1:])):
        add_box(bm, atlas, ('blockA', 'blockB')[(i + j) % 2], (x0 + 0.005, face - 0.022 + 0.003 * j, z0 + 0.005), (x1 - 0.005, face + 0.09, z1 - 0.005), bevel=0.02)

repaint(mat, light_steel)
# карта цвета не больше 2048 (у Tripo 4096)
tex = next(t for t in mat.node_tree.nodes if t.bl_idname == 'ShaderNodeTexImage')
small = tex.image.copy()
small.scale(2048, 2048)
sc = bpy.context.scene
sc.render.image_settings.file_format, sc.render.image_settings.quality = 'JPEG', 90
sc.view_settings.view_transform = 'Standard'
path = os.path.join(tempfile.mkdtemp(), 'ammo_press_2_basecolor.jpg')
small.save_render(path, scene=sc)
tex.image = bpy.data.images.load(path)
tex.image.pack()
bpy.data.images.remove(small)
set_body(body, bm)
body.data.materials.append(atlas.mat)
mats = [mat, atlas.mat]
add_part(root, mats, turret, 'turret', tuple(TC))
add_part(root, mats, ram, 'ram', (0.0, WY, WZ))
add_part(root, mats, pulley, 'pulley', (0.0, AY, AZ))
add_part(root, mats, links, 'links', (0.0, WY, WZ))
add_part(root, mats, push, 'push_rod', (0.31, PY, PZ))
add_part(root, mats, belt, 'drive_belt', (WX, AY, AZ))
points(root, use=(0, -1.6, 0), bubble=(0, 0, 3.65), ready=(0.78, -0.82, 2.4), out_boxes=(0.78, -0.82, 1.26))
done('ammo_press_2')

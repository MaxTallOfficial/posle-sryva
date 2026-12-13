"""perimeter_gate (приёмка 13, записи parts / layout_en): рама, створка, колея, мотор, рейка и кабель построены заново
точно по размерам записи (7,5 × 0,8 × 5, проём 5 × 4,5, паз в балке, сквозной паз у задней части правого торца,
клина сзади нет); рупоры — с сырой модели, переставлены на передние грани опор на 3,75 м; знак Надзора на створке.
Узлы leaf (с рейкой и знаком), gear, strip; клип open: створка уезжает на 5 м вправо, шестерня крутится.
art/source/lib/brun.sh art/source/tripo/perimeter_gate_fix.py"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import *

ID = 'perimeter_gate'
root, old, mat, pts = start(ID)

# --- рупоры с сырой модели ----------------------------------------------------------------------------------------------
deskew(old, 0, 1)
lo, hi = bounds(old)
horns = []
for side in (-1, 1):
    front = [v.co for v in old.verts if side * v.co.x > 1.8 and v.co.z > 4.0]
    xc = side * (hi.x - 0.62)
    yf = ray(old, (side * (hi.x - 0.25), -5, 4.2), (0, 1, 0)).y
    tip = [p for p in front if p.y < yf - 0.3]
    a, b = min(p.x for p in tip), max(p.x for p in tip)
    c, d = min(p.z for p in tip), max(p.z for p in tip)
    h = take(old, lambda m, f: a - 0.1 < m.x < b + 0.1 and c - 0.1 < m.z < d + 0.1 and m.y < yf - 0.025)
    print('INFO horn', side, 'front', round(yf, 3), 'x', round(a, 2), round(b, 2), 'z', round(c, 2), round(d, 2))
    horns.append((h, side, (a + b) / 2, (c + d) / 2, b - a))
old.free()

# --- фактуры ------------------------------------------------------------------------------------------------------------
ci = bpy.data.images.load(f'{ART}/concept/tripo/{ID}/concept.png')
W, Hc = ci.size
C = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, W, 4)[::-1, :, :3].copy()


def tile_mat(name, patch, rough, k=1.0, size=256, metal=0.0, contrast=1.0):
    """бесшовная плитка: вырезка картинки, отражённая по обеим осям"""
    t = np.concatenate([patch, patch[:, ::-1]], axis=1)
    t = np.concatenate([t, t[::-1]], axis=0)
    ys = (np.linspace(0, 1, size) * (t.shape[0] - 1)).astype(int)
    xs = (np.linspace(0, 1, size) * (t.shape[1] - 1)).astype(int)
    t = t[ys][:, xs]
    t = np.clip((t.mean(axis=(0, 1)) + (t - t.mean(axis=(0, 1))) * contrast) * k, 0, 1)
    im = bpy.data.images.new(name, size, size)
    px = np.ones((size, size, 4), np.float32)
    px[:, :, :3] = t[::-1]
    im.pixels[:] = px.ravel()
    path = os.path.join(tempfile.mkdtemp(), name + '.jpg')
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    sc.view_settings.view_transform = 'Standard'
    im.save_render(path, scene=sc)
    bpy.data.images.remove(im)
    return tex_mat(name, path, rough, metal)


concrete = tile_mat('gate_concrete', C[930:1220, 268:408], 0.9, 0.98, 512, contrast=0.6)
steel = tile_mat('gate_steel', C[1660:1770, 1515:1558], 0.5, 1.0, 128, 0.3)
glassm, R = concept(ID, {'glass': [(575, 575), (1320, 851), (1320, 1518), (575, 1300)],   # правее на картинке уже рупор
                         'strip': [(674, 494), (1236, 692), (1236, 738), (674, 540)]}, cols=2, cell=256, rough=0.16)


def world_uv(bm, mi, scale):
    """проекция по главной оси нормали в мировых метрах: плитка scale м"""
    lay = bm.loops.layers.uv.active
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        u, v = [i for i in range(3) if i != a]
        for l in f.loops:
            l[lay].uv = (l.vert.co[u] / scale + 0.17 * a, l.vert.co[v] / scale)
        f.material_index = mi
    return bm


def solid(lo, hi, mi=1, ch=0.012, scale=0.8):
    return world_uv(prism(lo, hi, ch), mi, scale)


# --- бетонная рама: объединение и пазы --------------------------------------------------------------------------------
def obj_box(lo, hi, name):
    bm = prism(lo, hi, 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


frame = obj_box((-3.75, -0.4, 0.0), (-2.5, 0.4, 5.0), 'frame')
extra = []
for i, (lo_, hi_, op) in enumerate([
        ((2.5, -0.4, 0.0), (3.75, 0.4, 5.0), 'UNION'),
        ((-2.55, -0.36, 4.5), (2.55, 0.399, 4.99), 'UNION'),
        ((-2.62, 0.17, 4.35), (2.62, 0.33, 4.62), 'DIFFERENCE'),        # паз под балкой
        ((-2.62, 0.17, -0.1), (-2.45, 0.33, 4.62), 'DIFFERENCE'),       # паз в левой опоре
        ((2.45, 0.14, -0.1), (3.85, 0.34, 4.6), 'DIFFERENCE'),          # сквозной паз правой опоры
        ((-2.43, -0.5, 4.69), (2.43, -0.33, 4.83), 'DIFFERENCE')]):     # гнездо красной полосы
    o = obj_box(lo_, hi_, f'cut{i}')
    m = frame.modifiers.new(f'm{i}', 'BOOLEAN')
    m.operation, m.object, m.solver = op, o, 'EXACT'
    extra.append(o)
bv = frame.modifiers.new('bevel', 'BEVEL')
bv.width, bv.segments, bv.limit_method, bv.angle_limit = 0.045, 1, 'ANGLE', math.radians(50)
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(frame.evaluated_get(dg))
fr = new_bm()
fr.from_mesh(me)
if not fr.loops.layers.uv.active:
    fr.loops.layers.uv.new('UVMap')
for o in [frame] + extra:
    bpy.data.objects.remove(o)
world_uv(fr, 0, 3.0)
body = fr                                                               # материалы: 0 бетон, 1 сталь

# --- колея ------------------------------------------------------------------------------------------------------------
for lo_, hi_ in (((-2.5, 0.02, 0.0), (2.5, 0.37, 0.022)), ((-2.5, 0.02, 0.0), (2.5, 0.185, 0.12)),
                 ((-2.5, 0.315, 0.0), (2.5, 0.37, 0.12))):
    join(body, solid(lo_, hi_))

# --- мотор-редуктор у ноги правой опоры -------------------------------------------------------------------------------
GX, GZ = 1.86, 0.33
for lo_, hi_, ch in (((1.98, -0.43, 0.0), (2.5, 0.125, 0.07), 0.012), ((2.04, -0.4, 0.07), (2.5, 0.12, 0.55), 0.03),
                     ((2.12, -0.425, 0.13), (2.34, -0.39, 0.36), 0.008), ((GX - 0.04, 0.06, GZ - 0.045),
                                                                          (2.08, 0.112, GZ + 0.045), 0.012)):
    join(body, solid(lo_, hi_, ch=ch))
for x in (2.09, 2.45):
    for z in (0.12, 0.5):
        join(body, world_uv(rod([(x, -0.39, z), (x, -0.425, z)], 0.022, 8), 1, 0.4))
join(body, world_uv(rod([(GX, 0.06, GZ), (GX, 0.14, GZ)], 0.05, 14), 1, 0.4))
# кабель: из верха коробки за угол опоры в её переднюю грань
cable_path = [(2.27, -0.26, 0.54), (2.27, -0.3, 0.8), (2.29, -0.37, 1.0), (2.38, -0.455, 1.15), (2.55, -0.465, 1.2),
              (2.85, -0.465, 1.2), (2.98, -0.45, 1.2), (3.02, -0.38, 1.2)]
join(body, world_uv(rod(cable_path, 0.042, 10), 1, 0.3))
join(body, world_uv(rod([(2.27, -0.26, 0.545), (2.27, -0.262, 0.6)], 0.062, 10), 1, 0.3))
for x in (2.62, 2.86):
    join(body, solid((x - 0.03, -0.515, 1.12), (x + 0.03, -0.39, 1.28), ch=0.01))

# --- рупоры -----------------------------------------------------------------------------------------------------------
for h, side, x, z, wid in horns:
    s = 0.62 / wid
    ymax = max(v.co.y for v in h.verts)
    bmesh.ops.transform(h, matrix=Matrix.Translation((side * 3.125, -0.39, 3.75)) @ Matrix.Diagonal((s, s * 0.72, s, 1))
                        @ Matrix.Translation((-x, -ymax, -z)), verts=h.verts)
    for f in h.faces:
        f.material_index = 2
    join(body, h)
node(body, 'Body', [concrete, steel, mat], root, (0, 0, 0))

# --- створка с рейкой и знаком ----------------------------------------------------------------------------------------
leaf = prism((-2.57, 0.2, 0.022), (2.57, 0.3, 4.57), 0.012)
uv_box(leaf, R, {'all': 'glass'})
for f in leaf.faces:
    f.material_index = 0
PITCH = math.tau * 0.135 / 14
join(leaf, solid((-2.45, 0.14, 0.14), (2.45, 0.2, 0.19), ch=0.006))
n = int(4.86 / PITCH)
x0 = -n * PITCH / 2
for i in range(n):
    a = x0 + i * PITCH
    t = extrude_profile([(a + 0.004, 0.188), (a + PITCH - 0.012, 0.188), (a + PITCH * 0.62, 0.22),
                         (a + PITCH * 0.22, 0.22)], 1, 0.145, 0.195)
    join(leaf, world_uv(t, 1, 0.4))
for x in (-2.38, 2.38):
    join(leaf, world_uv(rod([(x, 0.14, 0.165), (x, 0.12, 0.165)], 0.02, 8), 1, 0.4))
leaf_o = node(leaf, 'leaf', [glassm, steel], root, (0, 0.25, 0))

strip = prism((-2.4, -0.368, 4.704), (2.4, -0.33, 4.816), 0.008)
uv_box(strip, R, {'all': 'strip'})
node(strip, 'strip', [glassm], root, (0, -0.35, 4.76))

prof = []
for i in range(14):
    for da, r in ((-0.36, 0.118), (-0.17, 0.152), (0.17, 0.152), (0.36, 0.118)):
        a = math.tau * (i + da) / 14 - math.pi / 2
        prof.append((GX + r * math.cos(a), GZ + r * math.sin(a)))
gear = world_uv(extrude_profile(prof, 1, 0.14, 0.19), 0, 0.5)
join(gear, world_uv(rod([(GX, 0.14, GZ), (GX, 0.118, GZ)], 0.06, 14), 0, 0.4))
join(gear, world_uv(rod([(GX, 0.12, GZ), (GX, 0.095, GZ)], 0.028, 8), 0, 0.3))
for k in range(5):
    a = math.tau * k / 5
    p = (GX + 0.082 * math.cos(a), GZ + 0.082 * math.sin(a))
    join(gear, world_uv(rod([(p[0], 0.141, p[1]), (p[0], 0.133, p[1])], 0.014, 8), 0, 0.3))
for f in gear.faces:
    f.material_index = 0
gear_o = node(gear, 'gear', [steel], root, (GX, 0.165, GZ))

# знак Надзора: кольцо с вертикальной щелью-зрачком (как на посту Надзора)
RO, RI = 0.62, 0.50
PH, PW = RI * 0.78, RI * 0.20
B = new_bm()
N = 56
outer = [B.verts.new((RO * math.cos(math.tau * i / N), 0, RO * math.sin(math.tau * i / N))) for i in range(N)]
inner = [B.verts.new((RI * math.cos(math.tau * i / N), 0, RI * math.sin(math.tau * i / N))) for i in range(N)]
for i in range(N):
    B.faces.new((outer[i], outer[(i + 1) % N], inner[(i + 1) % N], inner[i]))
lens = []
for i in range(32):
    t = math.tau * i / 32
    cth = math.cos(t)
    lens.append(B.verts.new((PW * cth * abs(cth) ** 0.3, 0, PH * math.sin(t))))
cv = B.verts.new((0, 0, 0))
for i in range(32):
    B.faces.new((cv, lens[i], lens[(i + 1) % 32]))
for f in B.faces:
    f.normal_update()
    if f.normal.y > 0:
        f.normal_flip()
lay = B.loops.layers.uv.active
for f in B.faces:
    for l in f.loops:
        l[lay].uv = (0.5 + l.vert.co.x / (2 * RO), 0.5 + l.vert.co.z / (2 * RO))
bmesh.ops.translate(B, vec=(0, 0.196, 2.55), verts=B.verts)
sm = tile_mat('overseer_sign', np.tile(np.array([0.80, 0.82, 0.84], np.float32), (8, 4, 1)), 0.35, 1.0, 8)
decal = node(B, 'decal_sign', [sm], leaf_o, (0, 0.196, 2.55))

# --- клип open ----------------------------------------------------------------------------------------------------------
bpy.context.scene.render.fps = 24
END = 72
for o, path, idx, v1 in ((leaf_o, 'location', 0, leaf_o.location.x + 5.0),
                         (gear_o, 'rotation_euler', 1, -5.0 / 0.135)):
    v0 = getattr(o, path)[idx]
    for fr_ in range(0, END + 1, 4):
        t = fr_ / END
        getattr(o, path)[idx] = v0 + (v1 - v0) * t * t * (3 - 2 * t)
        o.keyframe_insert(path, index=idx, frame=fr_)
    ad = o.animation_data
    act = ad.action
    tr = ad.nla_tracks.new()
    tr.name = 'open'
    st = tr.strips.new('open', 0, act)
    ad.action = None
    getattr(o, path)[idx] = v0
bpy.context.scene.frame_set(0)
finish13(ID, root)

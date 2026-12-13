"""bunker_entrance_1 (приёмка 13, записи layout_en / decals): построен заново 6 × 4,5 × 3,9 — блок 3 м в глубину, плита
крыши 0,4 со свесом 0,3, две боковые стенки на 1,5 м вперёд, проём 3 × 3 глубиной 1 м тёмный и закрытый, жёлто-чёрная
рамка 0,3, фонарь в клетке (узел lamp), трафареты «ГО / Гражданская оборона» и «Бункер № 1». Фактуры бетона —
вырезки граней с картинки. art/source/lib/brun.sh art/source/tripo/bunker_entrance_1_fix.py"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_kit import *

ID = 'bunker_entrance_1'
root, old, mat, pts = start(ID)
old.free()
C = concept_px(ID)
side_px = quad(C, [(1392, 915), (1920, 690), (1924, 1322), (1394, 1584)], 512, 512)
roof_px = quad(C, [(1020, 290), (1925, 566), (1376, 808), (480, 508)], 1024, 512)
other = roof_px[:, 250:762]                          # вторая половина — без отражения, тон под стену
other = other * (side_px.mean(axis=(0, 1)) / other.mean(axis=(0, 1)))
wall_m = img_mat('bk_wall', np.concatenate([side_px, other], axis=1), 0.93, k=1.24, size=(1024, 512))
roof_m = img_mat('bk_roof', roof_px, 0.93, k=1.0, size=(1024, 512))
jamb_m = img_mat('bk_jamb', side_px, 0.95, k=0.45, size=(256, 256))
deep_m = img_mat('bk_deep', side_px, 1.0, k=0.14, contrast=0.6, size=(128, 128))

# краска рамки: косые полосы с потёртостями до бетона
N = 512
rng = np.random.default_rng(3)


def noise(n):
    g = rng.random((n + 1, n + 1)).astype(np.float32)
    g[n, :], g[:, n] = g[0, :], g[:, 0]
    t = np.linspace(0, n, N, endpoint=False)
    i = t.astype(int)
    f = (t - i)[:, None]
    a = g[i][:, i] * (1 - f.T) + g[i][:, i + 1] * f.T
    b = g[i + 1][:, i] * (1 - f.T) + g[i + 1][:, i + 1] * f.T
    return a * (1 - f) + b * f


yy, xx = np.mgrid[0:N, 0:N] / N
band = ((xx - yy) * 4.0) % 1.0 < 0.5
tex = np.where(band[..., None], np.array([0.83, 0.57, 0.17], np.float32), np.array([0.21, 0.18, 0.15], np.float32))
wear = 0.55 * noise(9) + 0.3 * noise(29) + 0.15 * noise(97)
conc = side_px[(yy * 511).astype(int), (xx * 511).astype(int)] * 1.1
tex = tex * (0.86 + 0.28 * noise(17)[..., None])
tex = np.where((wear > 0.64)[..., None], conc, tex)
stripe_m = img_mat('bk_stripes', tex.astype(np.float32), 0.8, size=(512, 512))
paint_m = img_mat('bk_paint', np.clip(side_px[100:164, 100:164] * 0.3, 0, 1), 0.8, size=(64, 64))
glass_m = img_mat('bk_glass', np.full((8, 8, 3), 0.0, np.float32) + np.array([0.82, 0.84, 0.74], np.float32), 0.2, size=(8, 8))
iron_m = img_mat('bk_iron', quad(C, [(940, 830), (964, 850), (960, 880), (940, 860)], 16, 16), 0.5, 0.5, size=(32, 32))
MATS = [wall_m, roof_m, jamb_m, deep_m, stripe_m, paint_m]
WALL, ROOF, JAMB, DEEP, STRIPE, PAINT = range(6)
FY = -0.75

# блок с нишей проёма
body = boolean(prism((-2.92, FY, 0.0), (2.92, 2.25, 3.52), 0),
               [(prism((-1.5, FY - 0.3, -0.3), (1.5, 0.25, 3.0), 0), 'DIFFERENCE')], 0.07)
lay = body.loops.layers.uv.active
for f in body.faces:
    m, n = f.calc_center_median(), f.normal
    inside = abs(m.x) < 1.56 and FY + 0.05 < m.y < 0.3 and m.z < 3.06
    if inside:
        f.material_index = DEEP if n.y < -0.6 else JAMB
        for l in f.loops:
            co = l.vert.co
            l[lay].uv = ((co.x + co.y) / 3.0 + 0.5, co.z / 3.5)
        continue
    f.material_index = WALL
    for l in f.loops:
        co = l.vert.co
        if abs(n.x) > 0.7:
            u = (co.y - FY) / 3.0 * 0.5
            u = u if n.x > 0 else 1.0 - u
        elif abs(n.z) > 0.7:
            u = (co.x + 2.92) / 5.84
        else:
            u = (co.x + 2.92) / 5.84
        l[lay].uv = (u, (co.z if abs(n.z) <= 0.7 else co.y) / 3.52)

# плита крыши
roof = bevel(prism((-3.0, FY - 0.3, 3.5), (3.0, 2.25, 3.9), 0), 0.09)
lay = roof.loops.layers.uv.active or roof.loops.layers.uv.new('UVMap')
for f in roof.faces:
    n = f.normal
    f.material_index = ROOF
    for l in f.loops:
        co = l.vert.co
        if n.z > 0.6:
            l[lay].uv = ((co.x + 3.0) / 6.0, (co.y - FY + 0.3) / 3.3)
        else:
            u = (co.x + 3.0) / 6.0 if abs(n.x) < 0.6 else (co.y + 1.05) / 6.0
            l[lay].uv = (u, 0.04 + (co.z - 3.5) * 0.45)
join(body, roof)

# боковые стенки: у блока 3,0, скат к передней кромке
for s in (-1, 1):
    x0, x1 = sorted((s * 2.55, s * 2.98))
    w = extrude_profile([(-2.25, 0.0), (FY + 0.03, 0.0), (FY + 0.03, 3.0), (-1.04, 3.0), (-2.25, 0.52)], 0, x0, x1)
    bevel(w, 0.07, 25)
    lay = w.loops.layers.uv.active or w.loops.layers.uv.new('UVMap')
    for f in w.faces:
        n = f.normal
        f.material_index = WALL
        for l in f.loops:
            co = l.vert.co
            if abs(n.x) > 0.7:
                l[lay].uv = (0.04 + (co.y + 2.25) / 3.0 * 0.5, co.z / 3.4)
            else:
                l[lay].uv = (0.55 + (co.x - x0) / 6.0, (co.z + co.y + 2.25) / 4.0)
    join(body, w)


def panel(x0, x1, z0, z1, y=FY - 0.008):
    bm = new_bm()
    lay = bm.loops.layers.uv.active
    f = bm.faces.new([bm.verts.new((x, y, z)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))])
    for l in f.loops:
        l[lay].uv = (l.vert.co.x / 1.2, l.vert.co.z / 1.2)
    f.material_index = STRIPE
    return bm


join(body, panel(-1.8, 1.8, 3.0, 3.3))
join(body, panel(-1.8, -1.5, 0.0, 3.0))
join(body, panel(1.5, 1.8, 0.0, 3.0))

FONT = bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf')


def stencil(text, size, cx, z, maxw):
    """надпись по буквам в плоскости стены, с трафаретной перемычкой посередине каждой буквы"""
    def glyph(s):
        cu = bpy.data.curves.new('t', 'FONT')
        cu.body, cu.font, cu.size, cu.resolution_u = s, FONT, size, 2
        o = bpy.data.objects.new('t', cu)
        bpy.context.scene.collection.objects.link(o)
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(o)
        return me

    adv, parts = 0.0, []
    for ch in text:
        if ch == ' ':
            adv += size * 0.25
            continue
        me = glyph(ch)
        bm = new_bm()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        xs = [v.co.x for v in bm.verts]
        lo, hi = min(xs), max(xs)
        for v in bm.verts:
            v.co.x += adv - lo
        adv += hi - lo + size * 0.09
        parts.append((bm, (hi - lo) / 2 + adv - (hi - lo) - size * 0.09))
    adv -= size * 0.09
    k = min(1.0, maxw / adv)
    for bm, mid in parts:
        gap = size * 0.028
        for c in (mid - gap, mid + gap):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(c, 0, 0), plane_no=(1, 0, 0))
        if max(v.co.x for v in bm.verts) - min(v.co.x for v in bm.verts) > size * 0.25:
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x - mid) < gap],
                             context='FACES')
        lay = bm.loops.layers.uv.active
        for v in bm.verts:
            x, y = v.co.x, v.co.y
            v.co = Vector((cx + (x - adv / 2) * k, FY - 0.006, z + y * k))
        for f in bm.faces:
            f.material_index = PAINT
            for l in f.loops:
                l[lay].uv = (l.vert.co.x, l.vert.co.z)
        bm.normal_update()
        for f in bm.faces:
            if f.normal.y > 0:
                f.normal_flip()
        join(body, bm)


# всё на левом простенке: правый с игровой камеры закрыт боковой стенкой
stencil('ГО', 0.55, -2.17, 2.45, 0.64)
stencil('ГРАЖДАНСКАЯ', 0.17, -2.17, 2.2, 0.66)
stencil('ОБОРОНА', 0.17, -2.17, 2.0, 0.66)
stencil('БУНКЕР', 0.22, -2.17, 1.55, 0.64)
stencil('№ 1', 0.55, -2.17, 1.0, 0.64)
node(body, 'Body', MATS, root, (0, 0, 0))

# фонарь в клетке на верхней полосе рамки
LZ, LY = 3.22, FY - 0.02     # ниже свеса: с игровой камеры не прячется под крышей


def one(bm, mi):
    world_uv(bm, mi, 0.3)
    return bm


lamp = one(rod([(0, LY + 0.01, LZ), (0, LY - 0.05, LZ)], 0.168, 20), 0)
dome = [Vector((0, LY - 0.05 - 0.1 * math.sin(a), LZ)) for a in (0, 0.5, 0.95, 1.3, 1.5)]
for i, (a, r) in enumerate(zip(dome[:-1], (0.115, 0.102, 0.072, 0.038))):
    join(lamp, one(rod([a, dome[i + 1]], r, 16, rfn=None), 1))
join(lamp, one(torus((0, LY - 0.058, LZ), 0.14, 0.018, (1, 0, 0), (0, 0, 1), 24, 6), 0))
join(lamp, one(torus((0, LY - 0.112, LZ), 0.105, 0.011, (1, 0, 0), (0, 0, 1), 24, 6), 0))
for q in range(4):
    a = math.pi / 4 + q * math.pi / 2
    d = Vector((math.cos(a), 0, math.sin(a)))
    arc = [Vector((0, LY - 0.052 - 0.125 * math.sin(t), LZ)) + d * (0.14 * math.cos(t)) for t in (0, 0.45, 0.9, 1.25, math.pi / 2)]
    join(lamp, one(rod(arc, 0.011, 6), 0))
node(lamp, 'lamp', [iron_m, glass_m], root, (0, LY, LZ))
empty('use', root, (0, -1.5, 0))
finish13(ID, root)

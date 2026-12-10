"""Тканевый рюкзак (pack_cloth): заплатка — точно вперёд, мешок площе по глубине, две верёвочные лямки сзади заново.

Что было не так (2026-12-10, сразу после Tripo и finish.py): сетка цельная, без дыр; но
- синяя заплатка смотрит не вперёд, а вперёд-влево (Tripo повторил ракурс изометрии);
- лямка одна — двойная верёвка свисает сбоку-сзади справа от горловины к одному нижнему углу; по записи две
  лямки сзади, слева и справа: каждая от завязанной горловины к своему нижнему углу, там обвязана;
- мешок почти круглый: глубина 0,37 м при ширине 0,42, по записи 0,45 × 0,25 × 0,55 («flatter back»).
Что сделано:
- поворот вокруг Z: средняя нормаль граней заплатки (синие по текстуре) — в −Y;
- глубина ×0,72 (только мешок сзади-вперёд; высота 0,55 и ширина как были);
- старая лямка снята: грани ниже обвязки горловины в задней половине, которые луч с оси мешка видит «из-за»
  ткани (то есть висят снаружи мешка); узел Tripo на правом нижнем углу оставлен; прорехи закрыты плоско
  тканью из concept.png;
- две лямки заново: верёвка Ø 2,6 см от обвязки горловины по линии старой лямки и зеркально слева, с отступом
  от спины до 5 см (под плечо), к нижним углам; справа — в старый узел, слева — новое двойное кольцо; текстура — вырезка верёвки из concept.png (атлас pack_cloth_tex.png);
- лямки — узел straps (в игре их можно прятать или качать), мешок — Body.
brun.sh pack_cloth_fix.py IN.glb OUT.glb [debug]
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import *

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; DEBUG = len(a) > 2
TEX = H + '/pack_cloth_tex.png'
KY = 0.72                     # глубина мешка
RR = 0.013                    # радиус верёвки

bpy.ops.wm.read_factory_settings(use_empty=True)
R = build_atlas('pack_cloth', (256, 512), {'rope': ((0, 0, 128, 512), (899, 600, 917, 760), 1.3),
                                          'cloth': ((128, 0, 256, 256), (560, 560, 760, 760), 1.0),
                                          'cloth2': ((128, 256, 256, 512), (230, 820, 420, 980), 1.0)}, TEX)
mat = tex_mat('pack_rope', TEX, rough=0.8)
bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['pack_cloth']; body = bpy.data.objects['Body']; me = body.data; orig = me.materials[0]
tex = [n for n in orig.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
TW, TH = tex.size; px = np.array(tex.pixels[:], dtype=np.float32).reshape(TH, TW, 4)

bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)      # швы развёртки glTF — одна сетка
def col(f):
    u = np.mean([l[uvl].uv[:] for l in f.loops], axis=0)
    return px[min(int(u[1] % 1 * TH), TH - 1), min(int(u[0] % 1 * TW), TW - 1), :3]
C = {f: col(f) for f in bm.faces}
blue = [f for f in bm.faces if C[f][2] > C[f][0] + 0.03 and C[f][2] > 0.25]
print('BLUE', len(blue))

# --- поворот: заплатка в −Y
n = sum((f.normal * f.calc_area() for f in blue), Vector()); ang = math.atan2(-n.x, -n.y)
print('PATCH normal', [round(x, 3) for x in n.normalized()], 'turn', round(math.degrees(ang), 1))
bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(ang, 3, 'Z'))
P = np.array([v.co[:] for v in bm.verts]); cx, cy = (P[:, 0].min() + P[:, 0].max()) / 2, (P[:, 1].min() + P[:, 1].max()) / 2
for v in bm.verts: v.co.x -= cx; v.co.y = (v.co.y - cy) * KY
bm.normal_update(); bm.faces.ensure_lookup_table()

# --- горловина: самое узкое сечение выше половины высоты (там обвязка)
P = np.array([v.co[:] for v in bm.verts]); ZT = P[:, 2].max()
best = None
for z in np.arange(0.5 * ZT, 0.9 * ZT, 0.01):
    s_ = P[(P[:, 2] > z) & (P[:, 2] < z + 0.01)]
    if len(s_) < 8: continue
    w = float(np.median(np.hypot(s_[:, 0], s_[:, 1])))
    if best is None or w < best[1]: best = (z, w)
zn = best[0]; zn0 = zn - 0.03; zn1 = zn + 0.03
print('NECK z', round(zn, 3), 'median r', round(best[1], 3))

# --- старая лямка: грани, закрытые от оси мешка (луч с оси на той же высоте упирается раньше — снаружи мешка),
# ниже обвязки, не спереди (там концы узла)
tree0 = BVHTree.FromBMesh(bm)
def hidden(f):
    c = f.calc_center_median(); o = Vector((0, 0, min(max(c.z, 0.06), ZT - 0.05))); d = c - o
    if d.length < 1e-4: return False
    h = tree0.ray_cast(o, d.normalized(), d.length)
    return h[0] is not None and (h[0] - c).length > 0.007 and h[2] != f.index
ZK = 0.12                                       # ниже — узел Tripo на правом нижнем углу, его оставляем
hid = [f for f in bm.faces if f.calc_center_median().z < zn0 + 0.03 and f.calc_center_median().y > -0.03 and hidden(f)]
old = [f for f in hid if f.calc_center_median().z > ZK]
knot = [f.calc_center_median() for f in hid if f.calc_center_median().z <= ZK]
oc = [f.calc_center_median() for f in old]; zt_, zb_ = max(c.z for c in oc), min(c.z for c in oc)
top_end = sum((c for c in oc if c.z > zt_ - 0.04), Vector()) / sum(1 for c in oc if c.z > zt_ - 0.04)
knot_c = sum(knot, Vector()) / len(knot) if knot else sum((c for c in oc if c.z < zb_ + 0.04), Vector()) / sum(1 for c in oc if c.z < zb_ + 0.04)
print('OLD strap faces', len(old), 'top', [round(x, 3) for x in top_end], 'knot', [round(x, 3) for x in knot_c], len(knot))
if DEBUG:
    m2 = orig.copy(); m2.name = 'DBG'; me.materials.append(m2)
    for f in old: f.material_index = 1
    bm.to_mesh(me); finish(OUT); sys.exit(0)
bmesh.ops.delete(bm, geom=old, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# мелкие острова (обрывки верёвки) — убрать
seen = set(); isl = []
for f in bm.faces:
    if f in seen: continue
    st = [f]; seen.add(f); F = []
    while st:
        x = st.pop(); F.append(x)
        for e in x.edges:
            for g in e.link_faces:
                if g not in seen: seen.add(g); st.append(g)
    isl.append(F)
isl.sort(key=len, reverse=True)
print('ISLANDS after cut', [len(i) for i in isl[:6]])
for F in isl[1:]:
    if len(F) < 200: bmesh.ops.delete(bm, geom=F, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
loops = open_loops(bm); print('HOLES', sorted(len(l) for l in loops))
caps = cap_loops(bm, loops, want=lambda c: Vector((c.x, c.y, c.z - 0.25)))
uv_planar(bm, caps, R, 'cloth', 0.2)
for f in caps: f.material_index = 1
me.materials.append(mat)
bm.to_mesh(me); bm.free()

# --- новые лямки: по спине с отступом, от обвязки к нижним задним углам
bpy.context.view_layer.update()
bmb = bmesh.new(); bmb.from_mesh(me); tree = BVHTree.FromBMesh(bmb)
P = np.array([v.co[:] for v in me.vertices]); XW = P[:, 0].max(); ZT = P[:, 2].max()
def surf(p, off):
    """точка на мешке по лучу от оси на той же высоте + отступ наружу"""
    o = Vector((0, 0, p.z)); d = Vector((p.x, p.y, 0)).normalized()
    h = tree.ray_cast(o, d, 1.0)
    return (h[0] if h[0] else p) + d * off
sb = bmesh.new(); lay = sb.loops.layers.uv.new('UVMap')
def rope_tube(path, rr):
    side, cap, L, rings = tube(sb, path, rr, 8, True)
    idx = {v: (i, k) for i, r in enumerate(rings) for k, v in enumerate(r)}
    for f in side + cap:
        ks = [idx[l.vert][1] for l in f.loops]
        for l in f.loops:
            i, k = idx[l.vert]
            if k == 0 and max(ks) == 7: k = 8
            l[lay].uv = uvr(R, 'rope', k / 8, ((L[i] / 0.12) % 1.0) if f in side else 0.5)
    tri(sb, cap)
for sgn in (1, -1):                              # справа — к узлу Tripo, слева — зеркально, со своим кольцом
    t0 = Vector((sgn * abs(top_end.x), top_end.y, top_end.z)); k0 = Vector((sgn * abs(knot_c.x), knot_c.y, knot_c.z))
    pts = []
    for t in np.linspace(0, 1, 10):
        p = t0.lerp(k0, t); w = math.sin(math.pi * t) ** 1.3
        pts.append(surf(p, RR * 0.8 + 0.045 * w) if 0 < t < 1 else p)
    pts[0] = surf(t0, -0.004); pts[-1] = surf(k0, -0.01)
    rope_tube(catmull(pts, 2), RR)
    if sgn < 0:   # обвязка угла: кольцо вокруг собранного угла, ось — от центра мешка к углу
        cen = surf(k0, 0.0); axd = (Vector((k0.x, k0.y, k0.z - 0.25))).normalized()
        u1 = axd.cross(Vector((0, 0, 1))).normalized(); u2 = axd.cross(u1)
        for rad, dz in ((0.03, 0.0), (0.026, 0.02)):
            ring = [cen - axd * dz + (u1 * math.cos(2 * math.pi * k / 10) + u2 * math.sin(2 * math.pi * k / 10)) * rad for k in range(11)]
            rope_tube(ring, RR * 1.05)
    print('STRAP', sgn, [round(x, 3) for x in pts[0]], [round(x, 3) for x in pts[-1]])
bmb.free()
to_object(sb, 'straps', [mat], root, (0, 0, 0))
finish(OUT)

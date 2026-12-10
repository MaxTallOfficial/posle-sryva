"""Медпункт (medbay): полог и травы — отдельными узлами, задний скат без креста, дыра закрыта, точки.

Что было не так (2026-12-10, сразу после Tripo и finish.py): сетка одна, без островов;
- зелёный квадрат с белым крестом Tripo нарисовал и на ЗАДНЕМ скате крыши; по записи крест один — на переднем
  скате (задняя, левая и правая стены «plain»);
- полог у левого края входа (curtain) и верёвка с пятью пучками ромашки (herbs) срослись с каркасом — в записи
  оба качаются, нужны отдельные узлы;
- под помостом спереди-справа одна прореха 0,7 м по периметру (из неё видно небо снизу);
- точек нет.
Что сделано:
- задний скат: грани зелёного квадрата с крестом (по области на скате) — свой материал medbay_canvas, ткань
  вырезана с переднего ската concept.png (участок без креста), развёртка плоская; яркость подогнана под
  ткань Tripo вокруг;
- полог: светлые грани (по цвету текстуры) у левого переднего столба, ниже крыши → узел curtain, шарнир — верх
  полога у верёвки; места среза на каркасе закрыты;
- травы: всё между передними столбами под краем крыши (верёвка и пять пучков) → узел herbs, шарнир — середина
  верёвки; концы верёвки, обмотанные вокруг столбов, остались на каркасе; пучки ромашки у Tripo — тонкие
  ленточки, поэтому на каждый из пяти пучков надета связка-конус с вырезкой пучка из concept.png (тот же узел);
- прореха под помостом закрыта плоско;
- точки: use (вход, середина передней полосы помоста), worker_spot (у кушетки), out_shelf (перед полкой справа,
  где герой «осматривает»), ready (на открытой передней полосе, не под крышей), bubble (над коньком).
brun.sh medbay_fix.py IN.glb OUT.glb [debug]
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import *

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; DEBUG = len(a) > 2
TEX = H + '/medbay_tex.png'

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['medbay']; body = bpy.data.objects['Body']; me = body.data; orig = me.materials[0]
tex = [n for n in orig.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
TW, TH = tex.size; px = np.array(tex.pixels[:], dtype=np.float32).reshape(TH, TW, 4)
bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
def col(f):
    u = np.mean([l[uvl].uv[:] for l in f.loops], axis=0)
    return px[min(int(u[1] % 1 * TH), TH - 1), min(int(u[0] % 1 * TW), TW - 1), :3]
C = {f: col(f) for f in bm.faces}; M = {f: f.calc_center_median() for f in bm.faces}
P = np.array([v.co[:] for v in bm.verts]); ZT = P[:, 2].max()
light = lambda c: c.mean() > 0.44

# --- области (метры после finish.py; перед — −Y)
inb = lambda c, x0, x1, y0, y1, z0, z1: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1
XC0, XC1, YC0, YC1 = -0.80, 0.75, 0.30, 1.65            # квадрат с крестом на заднем скате (вид сверху)
green = lambda c: c[1] > c[0] + 0.04 and c[1] > c[2]
cross = [f for f in bm.faces if M[f].z > 3.0 and M[f].y > 0.1 and (f.normal.y > 0.15 and inb(M[f], XC0, XC1, YC0, YC1, 0, 9) or green(C[f]))]
box_c = [f for f in bm.faces if inb(M[f], -1.68, -1.22, -1.62, -1.12, 0.50, 2.93)]
curtain = [f for f in box_c if light(C[f])]
herbs = [f for f in bm.faces if inb(M[f], -1.35, 1.52, -1.80, -1.05, 2.25, 2.92)]
for nm, F in (('cross', cross), ('curtain', curtain), ('herbs', herbs)):
    if F:
        Q = np.array([M[f][:] for f in F]); print(nm.upper(), len(F), Q.min(0).round(3), Q.max(0).round(3))
if DEBUG:
    for i, (nm, F) in enumerate((('cross', cross), ('curtain', curtain), ('herbs', herbs))):
        m2 = orig.copy(); m2.name = 'DBG_' + nm; me.materials.append(m2)
        for f in F: f.material_index = i + 1
    bm.to_mesh(me); finish(OUT); sys.exit(0)

# --- 1. задний скат: квадрат с крестом → ткань с переднего ската concept.png (участок без креста)
ring = [f for f in bm.faces if M[f].z > 3.0 and f.normal.y > 0.15 and not inb(M[f], XC0 - 0.05, XC1 + 0.05, YC0 - 0.05, YC1 + 0.05, 0, 9)
        and inb(M[f], -1.5, 1.5, 0.2, 1.8, 0, 9)]
ref = np.mean([C[f] for f in ring if light(C[f])], axis=0); CAN = np.array([0.844, 0.765, 0.692])
kb = float(ref.mean() / CAN.mean()); print('CANVAS tripo', ref.round(3), 'k', round(kb, 3))
R = build_atlas('medbay', (512, 512), {'canvas': ((0, 0, 512, 256), (230, 150, 470, 300), 1.0),
                                      'bunch': ((0, 256, 128, 512), (285, 445, 365, 535), 1.05)}, TEX)
# ткань concept.png светлее и холоднее ткани Tripo — по каналам к ткани Tripo вокруг
ai = bpy.data.images.load(TEX); aw, ah = ai.size; ap = np.array(ai.pixels[:], np.float32).reshape(ah, aw, 4)
cr = ap[ah - 256:ah, :, :3]; cr *= (ref / cr.reshape(-1, 3).mean(0))[None, None, :]
ai.pixels[:] = ap.ravel(); ai.filepath_raw = TEX; ai.save(); bpy.data.images.remove(ai)
mtex = tex_mat('medbay_canvas', TEX, rough=0.85)
me.materials.append(mtex); MI = len(me.materials) - 1
for f in cross: f.material_index = MI
uv_planar(bm, cross, R, 'canvas', 1.75, origin=((XC0 + XC1) / 2, (YC0 + YC1) / 2, 0), tile=False)

# --- 2. прореха под помостом
loops = open_loops(bm); print('HOLES before', [len(l) for l in loops])
caps = cap_loops(bm, loops, want=lambda c: Vector((0, 0, -1)))
for f in caps: f.material_index = 0
uvs = [l[uvl].uv.copy() for f in bm.faces if f not in caps and (M.get(f) or Vector()).z < 0.4 and (M.get(f) or Vector((9, 9, 9))).y < -1.0 for l in f.loops[:1]][:1]
for f in caps:
    for l in f.loops: l[uvl].uv = uvs[0]

# --- 3. полог и травы — отдельные объекты
def split_out(F, name, pivot):
    sel = set(F); nb = bm.copy(); nb.faces.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    idx = {f.index for f in sel}
    bmesh.ops.delete(nb, geom=[f for f in nb.faces if f.index not in idx], context='FACES')
    bmesh.ops.delete(nb, geom=[v for v in nb.verts if not v.link_faces], context='VERTS')
    o = to_object(nb, name, list(me.materials), root, pivot)
    return o
bm.faces.index_update()
cP = np.array([M[f][:] for f in curtain]); hP = np.array([M[f][:] for f in herbs])
piv_c = Vector((cP[:, 0].mean(), cP[:, 1].mean(), cP[:, 2].max()))
rope_z = float(np.percentile(hP[:, 2], 97)); piv_h = Vector((0.0, float(np.median(hP[:, 1])), rope_z))
oc = split_out(curtain, 'curtain', piv_c)

# пучки ромашки: Tripo дал тонкие ленточки — на каждый пучок кладём связку-конус с вырезкой пучка из concept.png
low = hP[hP[:, 2] < rope_z - 0.12]
xs = np.sort(low[:, 0]); groups = [[xs[0]]]
for x in xs[1:]:
    (groups[-1].append(x) if x - groups[-1][-1] < 0.12 else groups.append([x]))
groups = [g for g in groups if len(g) > 8]
print('BUNCHES', len(groups), [round(float(np.mean(g)), 2) for g in groups])
hb = bmesh.new(); lay = hb.loops.layers.uv.new('UVMap')
for g in groups:
    gx = float(np.mean(g)); sel = hP[np.abs(hP[:, 0] - gx) < 0.1]
    gy = float(np.median(sel[:, 1])); top = rope_z - 0.05; bot = float(sel[:, 2].min()) - 0.04
    N = 7; rings = []
    for i, (z, r) in enumerate(((top, 0.025), (top - 0.06, 0.03), ((top + bot) / 2 - 0.02, 0.075), (bot, 0.085))):
        rings.append([hb.verts.new((gx + r * math.cos(2 * math.pi * k / N + i * 0.4), gy + r * math.sin(2 * math.pi * k / N + i * 0.4), z)) for k in range(N)])
    for i in range(3):
        for k in range(N):
            f = hb.faces.new((rings[i][k], rings[i][(k + 1) % N], rings[i + 1][(k + 1) % N], rings[i + 1][k]))
            for l, (s_, t_) in zip(f.loops, ((k / N, i / 3), ((k + 1) / N, i / 3), ((k + 1) / N, (i + 1) / 3), (k / N, (i + 1) / 3))):
                l[lay].uv = uvr(R, 'bunch', s_, t_)
    f = hb.faces.new(list(reversed(rings[3])))
    for l in f.loops: l[lay].uv = uvr(R, 'bunch', 0.5, 0.95)
bmesh.ops.recalc_face_normals(hb, faces=hb.faces); tri(hb, list(hb.faces))
# травы Tripo + связки в один узел herbs
bm.faces.ensure_lookup_table()
oh = split_out(herbs, 'herbs', piv_h)
hb_me = bpy.data.meshes.new('bunches'); bmesh.ops.translate(hb, vec=-piv_h, verts=hb.verts); hb.to_mesh(hb_me); hb.free()
hm = oh.data; nb = bmesh.new(); nb.from_mesh(hm); nb.from_mesh(hb_me)
for f in nb.faces[len(hm.polygons):] if False else []: pass
nb.to_mesh(hm); nb.free()
# материал связок: последний полигоны (их столько, сколько в hb_me) → medbay_canvas
hm.polygons.foreach_set('material_index', [p.material_index for p in hm.polygons])
nh = len(hb_me.polygons)
for p in list(hm.polygons)[-nh:]: p.material_index = MI

# --- срезать вынесенное с каркаса, закрыть срезы
cut = set(curtain) | set(herbs)
bmesh.ops.delete(bm, geom=list(cut), context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
loops = open_loops(bm); print('CUT loops', sorted(len(l) for l in loops)[-8:], len(loops))
cap_loops(bm, [l for l in loops if len(l) <= 40])
bm.to_mesh(me); bm.free()

# --- точки
bpy.context.view_layer.update()
from mathutils.bvhtree import BVHTree
dep = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(body, dep)
def floor(x, y):
    h = tree.ray_cast(Vector((x, y, 2.4)), Vector((0, 0, -1)), 3.0); return h[0].z if h[0] else 0.5
mw = body.matrix_world
sh = [mw @ v.co for v in me.vertices if 0.7 < (mw @ v.co).x < 1.5 and 0.6 < (mw @ v.co).z < 2.4 and -1.3 < (mw @ v.co).y < 1.2]
S_ = np.array([p[:] for p in sh]); print('SHELF', S_.min(0).round(2), S_.max(0).round(2))
sx = float((S_[:, 0].min() + S_[:, 0].max()) / 2); sy0 = float(S_[:, 1].min())
yf = -1.85; zf = floor(0.0, yf); print('DECK z', round(zf, 3))
point('use', root, (-0.45, yf, zf))
point('ready', root, (0.45, yf, zf + 0.05))
point('worker_spot', root, (-0.45, -0.55, floor(-0.45, -0.55)))
point('out_shelf', root, (sx, sy0 - 0.35, floor(sx, sy0 - 0.35)))
point('bubble', root, (0.0, 0.0, ZT + 0.5))

# --- размер по записи 4 × 2,7 × 3 (после Tripo и finish.py 4 × 4,30 × 3,96): всё — сетки, узлы, точки — одним
# масштабом по осям от середины низа; узлы без поворотов, поэтому масштаб запекается в сетки и в location
SIZE = (4.0, 2.7, 3.0)
if os.environ.get('MEDBAY_SIZE', '1') == '1':
    bpy.context.view_layer.update()
    assert root.matrix_world == Matrix.Identity(4)
    ms = [o for o in bpy.data.objects if o.type == 'MESH']
    Q = np.array([(o.matrix_world @ v.co)[:] for o in ms for v in o.data.vertices]); lo, hi = Q.min(0), Q.max(0)
    k = [SIZE[i] / (hi[i] - lo[i]) for i in range(3)]; c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    for o in bpy.data.objects:
        if o is root: continue
        assert o.rotation_euler[:] == (0, 0, 0) and o.scale[:] == (1, 1, 1), o.name
        if o.type == 'MESH': o.data.transform(Matrix.Diagonal((k[0], k[1], k[2], 1))); o.data.update()
        o.location = Vector([c[i] + (o.location[i] - c[i]) * k[i] for i in range(3)])
    bpy.data.objects['bubble'].location.z = SIZE[2] + 0.5
    print('SIZE', (hi - lo).round(3), '->', SIZE, 'k', [round(float(x), 3) for x in k])
finish(OUT)

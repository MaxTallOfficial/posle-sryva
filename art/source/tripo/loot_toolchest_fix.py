"""Ящик для инструментов (loot_toolchest): крышка lid на задней петле, защёлки latch_l и latch_r — отдельные узлы;
под крышкой — полость с дном.

Что было не так (2026-12-10, сразу после Tripo и finish.py): ящик одной сеткой — крышку и защёлки не открыть; внутри
пусто (оболочка Tripo), под крышкой не было бы дна.
Замеры (лучи спереди и сбоку по finish-модели): передняя стенка y = −0,2477 + 0,0258·x + 0,0308·z (у Tripo ящик чуть
перекошен), обод крышки выступает на 12 мм, низ обода спереди z ≈ 0,478 − 0,0125·x, к задней стенке поднимается
на ~1,5 см. Защёлки: левая x −0,325…−0,16, правая x 0,228…0,368, от z 0,25 (низ планки) до обода, выступ до 50 мм.
Что сделано:
- плоскость шва z = 0,465 − 0,0125·x + 0,034·(y + 0,25) — на 5–8 мм ниже обода по всему кругу: всё выше — крышка
  (с ободом, верхними планками защёлок и половинками задних петель), ниже — корпус; рез ровный по плоскости;
- защёлки (рычаг и нижняя планка) срезаны плоскостью в 4 мм перед стенкой (рез затем прижат к стенке) и плоскостью
  шва — узлы latch_l, latch_r;
  место под ними на стенке закрыто плоской заплаткой в краске стенки (без дыры), у самих защёлок закрыты зад и верх;
  начало координат защёлки — на стенке под швом, по центру защёлки: откидывается вверх поворотом вокруг своей X;
- крышка — узел lid, снизу закрыта плоской изнанкой; начало координат — на заднем нижнем ребре обода по центру:
  открывается поворотом вокруг своей X (назад, ~100°);
- в корпусе от края шва — кромка стенки 12 мм внутрь до прямоугольника по осям ящика, внутренние стенки вниз
  и дно на высоте 0,09 м; каждая сторона вверху и внизу отодвинута лучом от наружной оболочки не ближе 8 мм
  (стенки Tripo кривые, иначе полость вылезала сзади);
  изнанка крышки и полость — синяя краска из concept.png (передняя стенка), затемнённая (атлас loot_toolchest_tex.png).
- 2026-12-10: задняя стенка (у Tripo ровная тёмная сине-серая, без износа) перекрашена краской передней стенки
  из concept.png — материал toolchest_back, атлас loot_toolchest_back.png.
Точки use и loot — как в finish.json.
brun.sh loot_toolchest_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
H = os.path.dirname(os.path.abspath(__file__))
CONCEPT = os.path.abspath(H + '/../../concept/tripo/loot_toolchest/concept.png'); TEX = H + '/loot_toolchest_tex.png'
FW = lambda x, z: -0.2477 + 0.0258 * x + 0.0308 * z            # лицо передней стенки
ZC = lambda x, y: 0.465 - 0.0125 * x + 0.034 * (y + 0.25)      # шов крышки
WALL, ZFLOOR = 0.012, 0.09
LATCH = {'latch_l': (-0.33, -0.155), 'latch_r': (0.222, 0.373)}
ZLB = 0.235                                                     # ниже низа планок защёлок

# --- атлас: краска передней стенки из concept.png (1254 px): как есть (заплатки под защёлками), изнанка крышки ×0.6, полость ×0.33
bpy.ops.wm.read_factory_settings(use_empty=True)
ci = bpy.data.images.load(CONCEPT); Wc, Hc = ci.size; cpx = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, Wc, 4)[::-1]
k = Wc / 800; crop = cpx[int(405 * k):int(485 * k), int(240 * k):int(420 * k)]
ys = np.linspace(0, crop.shape[0] - 1, 256).astype(int); xs = np.linspace(0, crop.shape[1] - 1, 256).astype(int)
crop = crop[ys][:, xs]; lidin = crop.copy(); lidin[..., :3] *= 0.6; dark = crop.copy(); dark[..., :3] *= 0.33
wallc = crop.copy(); wallc[..., :3] *= 0.85
at = np.concatenate([wallc, lidin, dark], axis=1)[::-1]; ti = bpy.data.images.new('loot_toolchest_tex', 768, 256)
ti.pixels[:] = at.ravel(); ti.filepath_raw = TEX; ti.file_format = 'PNG'; ti.save()

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['loot_toolchest']; body = bpy.data.objects['Body']; orig = body.data.materials[0]
inside = bpy.data.materials.new('toolchest_inside'); inside.use_backface_culling = False
b = [n for n in inside.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
t = inside.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX)
inside.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.75

bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
uvl = bm.loops.layers.uv.active

# --- плоскости: шов (выше — крышка), перед стенки −4 мм (перед — защёлки)
PZ = (Vector((0, -0.25, 0.465)), Vector((0.0125, -0.034, 1)).normalized())
PY = (Vector((0, -0.2477 - 0.004, 0)), Vector((-0.0258, 1, -0.0308)).normalized())
sd = lambda p, P: (p - P[0]).dot(P[1])
TOL = 3e-4


def bisect(P, faces):
    ed = {e for f in faces for e in f.edges}; vs = {v for e in ed for v in e.verts}
    bmesh.ops.bisect_plane(bm, geom=list(vs) + list(ed) + list(faces), dist=1e-5, plane_co=P[0], plane_no=P[1])


bisect(PZ, list(bm.faces))
in_lr = lambda c, r: r[0] < c.x < r[1] and ZLB < c.z and sd(c, PZ) < 0.003 and c.y < -0.15
bisect(PY, [f for f in bm.faces if any(in_lr(f.calc_center_median(), r) for r in LATCH.values())])

lid = [f for f in bm.faces if sd(f.calc_center_median(), PZ) > 0]
lat = {n: [f for f in bm.faces if in_lr(f.calc_center_median(), r) and sd(f.calc_center_median(), PZ) < 0
           and sd(f.calc_center_median(), PY) < 0] for n, r in LATCH.items()}
print('FACES lid', len(lid), {n: len(v) for n, v in lat.items()})
# рез защёлок прижат к стенке: вершины в плоскости PY сдвинуты на лицо стенки — пеньки исчезают (иначе тёмные разводы
# от нормалей вокруг заплаток), защёлка садится на стенку без щели
for v in bm.verts:
    if abs(sd(v.co, PY)) < TOL and sd(v.co, PZ) < TOL: v.co.y = FW(v.co.x, v.co.z)
PY = (Vector((0, -0.2477, 0)), PY[1])


def loops_of(B):
    open_e = {e for e in B.edges if len(e.link_faces) == 1}; out = []
    while open_e:
        e = open_e.pop(); f = e.link_faces[0]
        lp = [l for l in f.loops if l.edge == e][0]; start, cur = lp.vert, lp.link_loop_next.vert; ring = [start]
        while cur is not start:
            ring.append(cur)
            nx = [x for x in cur.link_edges if x in open_e]
            if not nx: break
            x = nx[0]; open_e.discard(x); cur = x.other_vert(cur)
        out.append(ring)
    return out


def plen(r): return sum((r[i].co - r[i - 1].co).length for i in range(len(r)))


def uv_flat(B, faces, u0, layer):
    for f in faces:
        f.normal_update(); n = f.normal
        for l in f.loops:
            p = l.vert.co
            if abs(n.z) > max(abs(n.x), abs(n.y)): s_, t_ = p.x, p.y
            elif abs(n.x) > abs(n.y): s_, t_ = p.y, p.z
            else: s_, t_ = p.x, p.z
            l[layer].uv = (u0 + 0.01 + 0.31 * ((s_ / 0.6) % 1.0), 0.02 + 0.96 * ((t_ / 0.6) % 1.0))


def tri(B, faces):
    out = bmesh.ops.triangulate(B, faces=faces, quad_method='BEAUTY', ngon_method='BEAUTY')['faces']
    return list({f for f in faces if f.is_valid} | set(out))       # исходная грань остаётся одним из треугольников


def split_off(ring, onA):
    """петля → (вершины в плоскости A по порядку, [куски вне плоскости вместе с соседями в плоскости])"""
    n = len(ring); f = [onA(v) for v in ring]
    if all(f): return list(ring), []
    if not any(f): return [], [list(ring)]
    i0 = next(i for i in range(n) if f[i] and not f[(i + 1) % n])   # последняя в плоскости перед куском вне
    on, offs, cur = [], [], None
    for k in range(n):
        i = (i0 + k) % n; v = ring[i]
        if f[i]:
            if cur is not None: cur.append(v); offs.append(cur); cur = None
            on.append(v)
            if not f[(i + 1) % n]: cur = [v]
        else: cur.append(v)
    return on, offs


# --- куски: крышка, защёлки
def piece(faces):
    keep = set(f.index for f in faces); D = bm.copy(); D.faces.ensure_lookup_table()
    bmesh.ops.delete(D, geom=[f for f in D.faces if f.index not in keep], context='FACES')
    bmesh.ops.delete(D, geom=[v for v in D.verts if not v.link_faces], context='VERTS')
    return D


bm.faces.index_update()
pieces = {'lid': piece(lid)}; pieces.update({n: piece(v) for n, v in lat.items()})
bmesh.ops.delete(bm, geom=lid + [f for v in lat.values() for f in v], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

# --- корпус: заплатки под защёлками (куски петли в плоскости PY) и полость от шва
onZ = lambda v: abs(sd(v.co, PZ)) < TOL
onY = lambda v: abs(sd(v.co, PY)) < TOL
rings = loops_of(bm)
print('BODY loops', sorted(len(r) for r in rings))
ring = max(rings, key=plen)
new = []
for r in rings:      # петли целиком в плоскости PY — следы защёлок на стенке; мелкие — щели Tripo
    if r is ring: continue
    if all(onY(v) for v in r) or len(r) <= 8: new.append(bm.faces.new(r))
    else: print('  LEFT loop', len(r))
top, offs = split_off(ring, onZ)
for run in offs:                              # кусок вниз по месту защёлки: плоская заплатка
    f = bm.faces.new(run); f.material_index = 0; new.append(f)
    print('  patch', len(run), 'onY', sum(onY(v) for v in run))
patch = tri(bm, new)
for f in patch:
    f.material_index = 1; f.normal_update()
    if f.normal.y > 0: f.normal_flip()        # заплатка смотрит наружу, как стенка
uv_flat(bm, patch, 0.0, uvl)                  # заплатка — краска стенки из concept.png
# полость: прямоугольник по осям ящика (у Tripo повёрнут на 1,5°) — кромка шва 12 мм внутрь, стенки вниз с уклоном, дно
phi = math.atan(0.0258); cs_, sn_ = math.cos(phi), math.sin(phi)
P = [v.co for v in top]; cx = sum(p.x for p in P) / len(P); cy = sum(p.y for p in P) / len(P)
loc = lambda p: ((p.x - cx) * cs_ + (p.y - cy) * sn_, -(p.x - cx) * sn_ + (p.y - cy) * cs_)
wor = lambda u, w: (cx + u * cs_ - w * sn_, cy + u * sn_ + w * cs_)
U = sorted(loc(p)[0] for p in P); Wl = sorted(loc(p)[1] for p in P); q = lambda L, f: L[int(f * (len(L) - 1))]
u0, u1, w0, w1 = q(U, 0.03) + WALL, q(U, 0.97) - WALL, q(Wl, 0.03) + WALL, q(Wl, 0.97) - WALL
print('CAVITY local', round(u0, 3), round(u1, 3), round(w0, 3), round(w1, 3))
# стенки Tripo не прямые (ящик перекошен): каждую сторону полости вверху и внизу отодвинуть от наружной оболочки
# не ближе 8 мм — лучом наружу из точек стороны
from mathutils.bvhtree import BVHTree
tree = BVHTree.FromBMesh(bm)
def clear(side, z, ext):
    """сколько сдвинуть сторону внутрь на высоте z (ext — границы прямоугольника)"""
    a0, a1, b0, b1 = ext; need = 0.0
    for t in np.linspace(0.05, 0.95, 9):
        if side in ('u0', 'u1'): u, w = (a0 if side == 'u0' else a1), b0 + (b1 - b0) * t; d = (-1 if side == 'u0' else 1, 0)
        else: u, w = a0 + (a1 - a0) * t, (b0 if side == 'w0' else b1); d = (0, -1 if side == 'w0' else 1)
        p = Vector((*wor(u, w), z)); dv = Vector((*wor(d[0], d[1]), 0)) - Vector((*wor(0, 0), 0))
        h = tree.ray_cast(p - dv * 0.08, dv, 1.0)
        if h[0]: need = max(need, 0.008 - (h[3] - 0.08))
    return need
top_e = [u0, u1, w0, w1]; bot_e = [u0 + 0.015, u1 - 0.015, w0 + 0.015, w1 - 0.015]
for E, z in ((top_e, ZC(cx, cy) - 0.03), (bot_e, ZFLOOR + 0.005)):
    for _ in range(3):
        for i, side in enumerate(('u0', 'u1', 'w0', 'w1')):
            n = clear(side, z, E)
            if n > 0: E[i] += n if i % 2 == 0 else -n
print('CAVITY top', [round(x, 3) for x in top_e], 'bottom', [round(x, 3) for x in bot_e])
area = sum(loc(P[i - 1])[0] * loc(P[i])[1] - loc(P[i])[0] * loc(P[i - 1])[1] for i in range(len(P)))
order = [(0, 2), (1, 2), (1, 3), (0, 3)]                          # против часовой
if area < 0: order = order[::-1]
cr = [(top_e[i], top_e[j]) for i, j in order]
C = [bm.verts.new((*wor(u, w), ZC(*wor(u, w)))) for u, w in cr]
F = [bm.verts.new((*wor(bot_e[i], bot_e[j]), ZFLOOR)) for i, j in order]
ca = [math.atan2(w, u) for u, w in cr]
def sector(p):
    t = math.atan2(*loc(p)[::-1])
    for k in range(4):
        a0, a1 = ca[k], ca[(k + 1) % 4]
        d = lambda x: (x - a0) % (2 * math.pi) if area > 0 else (a0 - x) % (2 * math.pi)
        if d(t) < d(a1): return k
    return 3
sec = [sector(v.co) for v in top]
i0 = next(i for i in range(len(top)) if sec[i] != sec[i - 1]); top = top[i0:] + top[:i0]; sec = sec[i0:] + sec[:i0]
arcs = []
for v, k in zip(top, sec):
    if not arcs or arcs[-1][0] != k: arcs.append((k, [v]))
    else: arcs[-1][1].append(v)
print('ARCS', [(k, len(v)) for k, v in arcs])
cav = []
for n, (k, arc) in enumerate(arcs):
    nxt = arcs[(n + 1) % len(arcs)]
    cav.append(bm.faces.new(arc + [nxt[1][0], C[(k + 1) % 4], C[k]]))
for k in range(4):
    cav.append(bm.faces.new((C[k], C[(k + 1) % 4], F[(k + 1) % 4], F[k])))
cav.append(bm.faces.new(F[::-1]))
for f in cav: f.material_index = 1
cav = tri(bm, cav)
bmesh.ops.recalc_face_normals(bm, faces=cav)
for f in cav:
    f.normal_update()
    c = f.calc_center_median()
    want = Vector((cx - c.x, cy - c.y, 0)) if abs(f.normal.z) < 0.5 else Vector((0, 0, 1))
    if f.normal.dot(want) < 0: f.normal_flip()
uv_flat(bm, cav, 2 / 3, uvl)
bm.transform(body.matrix_world.inverted()); bm.to_mesh(body.data); bm.free(); body.data.materials.append(inside)


def close_piece(name, D, inner_u):
    """закрыть все петли куска: каждый кусок петли в одной плоскости — своя плоская грань"""
    lay = D.loops.layers.uv.active; new = []
    for r in loops_of(D):
        if len(r) <= 8 and plen(r) < 0.05:
            try: new.append(D.faces.new(r))
            except ValueError: pass
            continue
        on, offs = split_off(r, onZ)
        if len(on) >= 3: new.append(D.faces.new(on))
        for run in offs: new.append(D.faces.new(run))
        print('  ', name, 'loop', len(r), 'on Z', len(on), 'off', [len(x) for x in offs])
    for f in new: f.material_index = 1
    tri_ = tri(D, new); uv_flat(D, tri_, inner_u, lay)
    return tri_


objs = {}
for name, D in pieces.items():
    nf = close_piece(name, D, 1 / 3 if name == 'lid' else 0.0)
    if name == 'lid':
        ymax = max(v.co.y for v in D.verts); piv = Vector((0, ymax, ZC(0, ymax)))
        for f in nf:
            if f.normal.z > 0: f.normal_flip()              # изнанка смотрит вниз
    else:
        r = LATCH[name]; xc = (r[0] + r[1]) / 2; zc = ZC(xc, -0.25); piv = Vector((xc, FW(xc, zc), zc))
    bmesh.ops.translate(D, vec=-piv, verts=D.verts)
    me = bpy.data.meshes.new(name); D.to_mesh(me); D.free(); me.materials.append(orig); me.materials.append(inside)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = piv
    print('PIVOT', name, [round(x, 4) for x in piv])

# --- 2026-12-10 (замечание сессии картинок «задняя стенка синяя — исправить цвет»): Tripo закрасил заднюю стенку
# ровной тёмной сине-серой краской без износа — сзади ящик выглядел другим, «просто синим». Стенку перекрашиваем
# краской передней стенки из concept.png: полоса между защёлками (x 345…685 px из 1254), выпрямленная по наклону
# изометрии, с ржавой полосой у дна; слева направо полоса и её зеркало, чтобы не тянуть рисунок вдвое.
# Отдельный материал toolchest_back (атлас loot_toolchest_back.png), плоская развёртка по x и z стенки.
BACK_TEX = H + '/loot_toolchest_back.png'
ci = bpy.data.images.load(CONCEPT); Wc, Hc = ci.size; cpx = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, Wc, 4)[::-1]
k = Wc / 1254; strip = np.zeros((256, 256, 4), np.float32)
for j, xs_ in enumerate(np.linspace(345, 685, 256)):
    top, bot = 526 + (xs_ - 350) * 0.218, 880 + (xs_ - 350) * 0.22         # под тенью обода … низ стенки
    rows = np.linspace(top, bot, 256)
    strip[:, j] = cpx[(rows * k).astype(int), int(xs_ * k)]
back = np.concatenate([strip, strip[:, ::-1]], axis=1); back[..., :3] *= 0.92
bi = bpy.data.images.new('loot_toolchest_back', 512, 256); bi.pixels[:] = back[::-1].ravel()
bi.filepath_raw = BACK_TEX; bi.file_format = 'PNG'; bi.save()
bmat = bpy.data.materials.new('toolchest_back'); bmat.use_backface_culling = False
bb_ = [n for n in bmat.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
bt = bmat.node_tree.nodes.new('ShaderNodeTexImage'); bt.image = bpy.data.images.load(BACK_TEX)
bmat.node_tree.links.new(bt.outputs['Color'], bb_.inputs['Base Color']); bb_.inputs['Roughness'].default_value = 0.75

me = body.data; Mw = body.matrix_world; Rn = Mw.to_3x3()
cand = []
for p in me.polygons:
    if p.material_index != 0: continue
    n = (Rn @ p.normal).normalized(); c = Mw @ p.center
    if n.y > 0.7 and c.y > 0.15 and 0.05 < c.z < 0.48: cand.append((p, c))
# плоскость стенки y = a + b·x + d·z по медианам — петли и обод (выступают назад) не попадают
A_ = np.array([[1, c.x, c.z] for _, c in cand]); Y_ = np.array([c.y for _, c in cand])
coef = np.linalg.lstsq(A_, Y_, rcond=None)[0]
for _ in range(3):
    r = Y_ - A_ @ coef; keep = np.abs(r) < max(0.004, 2.5 * np.median(np.abs(r)))
    coef = np.linalg.lstsq(A_[keep], Y_[keep], rcond=None)[0]
wall = [p for (p, c) in cand if abs(c.y - (coef[0] + coef[1] * c.x + coef[2] * c.z)) < 0.006]
zs = [(Mw @ me.vertices[v].co).z for p in wall for v in p.vertices]; z0, z1 = min(zs), max(zs)
xs2 = [(Mw @ me.vertices[v].co).x for p in wall for v in p.vertices]; x0, x1 = min(xs2), max(xs2)
me.materials.append(bmat); mi = len(me.materials) - 1; uvd = me.uv_layers.active.data
for p in wall:
    p.material_index = mi
    for li in p.loop_indices:
        q = Mw @ me.vertices[me.loops[li].vertex_index].co
        uvd[li].uv = ((x1 - q.x) / (x1 - x0), (q.z - z0) / (z1 - z0))        # вид сзади: левый край стенки — x1
print('BACK wall faces', len(wall), 'of', len(cand), 'plane', [round(x, 4) for x in coef], 'x', round(x0, 3), round(x1, 3), 'z', round(z0, 3), round(z1, 3))

for m in bpy.data.materials: m.use_backface_culling = False
trc = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print('TRIS', {o.name: trc(o) for o in bpy.data.objects if o.type == 'MESH'}, sum(trc(o) for o in bpy.data.objects if o.type == 'MESH'))
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')

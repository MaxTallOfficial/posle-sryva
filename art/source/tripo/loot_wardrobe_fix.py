"""Шкаф (loot_wardrobe): створки door_l и door_r — отдельные узлы на петлях, за ними полость с задней стенкой и полками;
дерево приглушено из оранжевого в средне-тёплый коричневый.

Что было не так (2026-12-10, сразу после Tripo и finish.py): шкаф одной сеткой — створки не отделить, открыть нечем;
за створками нет ничего (оболочка Tripo пустая внутри); дерево на атласе слишком оранжевое (тон 25°, насыщенность 0,71
против 0,49 у «wood» в build_docs.py) — замечание fix_ru.
Замеры (лучи спереди по finish-модели): перед створок — плоскость y = −0,3063 + 0,0384·x + 0,0237·z (шкаф у Tripo
чуть перекошен: 2,2° по z, 1,4° назад), створки выступают над рамой на 17–30 мм. Кромки створок: левая внешняя
x = −0,406 + 0,009·z, правая внешняя x = 0,4326 − 0,0148·z, шов посередине x ≈ 0,025 − 0,0087·z, верх z ≈ 1,62,
низ z ≈ 0,167.
Что сделано:
- атлас Tripo: насыщенность ×0,8, тон +2°, яркость ×0,95 (латунь ручек и петель тускнеет вместе с деревом);
- сетка (вершины, разбитые швами UV, слиты) разрезана четырьмя плоскостями по контуру створок, в 3–4 мм за кромкой
  на полу рамы (рез ровный, рваных краёв нет), и плоскостью шва посередине; створки с ручками и половинками петель —
  узлы door_l и door_r; у каждой сзади стенка на 36 мм за лицом (толщина створки), торцы закрыты;
- начало координат узлов — на оси петли: внешняя вертикальная кромка створки, по лицу створки, внизу створки;
  створка открывается поворотом вокруг своей Z (door_l — по часовой при виде сверху, door_r — против);
- в корпусе вместо створок проём; от его края внутрь идут стенки полости (в тех же плоскостях реза, без щелей),
  задняя стенка на 0,50 м за лицом, две полки (z 0,70 и 1,22) — дерево из concept.png (правый бок шкафа),
  тёмное; оборот створок — то же дерево без затемнения (атлас loot_wardrobe_tex.png).
Треугольники: 3772 → 5008 (лимит faces.py 4400): разрез и полость добавили ~1240. Упрощать пробовал — и слияние плоских
граней, и Decimate портят сетку Tripo (пятна затенения, ломаются швы UV, на боку светлые заплатки), поэтому оставлено так.
Точки use и loot — как в finish.json.
brun.sh loot_wardrobe_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
H = os.path.dirname(os.path.abspath(__file__))
CONCEPT = os.path.abspath(H + '/../../concept/tripo/loot_wardrobe/concept.png'); TEX = H + '/loot_wardrobe_tex.png'
FY = lambda x, z: -0.3063 + 0.0384 * x + 0.0237 * z          # лицо створок
DOOR_T, INNER = 0.036, 0.50                                   # толщина створки, глубина полости от лица


def rgb2hsv(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]; mx = c[..., :3].max(-1); mn = c[..., :3].min(-1); d = mx - mn + 1e-9
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    return h, np.where(mx > 0, (mx - mn) / (mx + 1e-9), 0), mx


def hsv2rgb(h, s, v):
    i = np.floor(h * 6) % 6; f = h * 6 - np.floor(h * 6); p = v * (1 - s); q = v * (1 - f * s); t = v * (1 - (1 - f) * s)
    out = np.zeros(h.shape + (3,), np.float32)
    for k, (R, G, B) in enumerate(((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))):
        m = i == k; out[m, 0], out[m, 1], out[m, 2] = R[m], G[m], B[m]
    return out


def tone(px):
    """px: (..., 4) linear-free sRGB пиксели Blender (float). Тон дерева fix_ru."""
    h, s, v = rgb2hsv(px); h = (h + 2 / 360) % 1; s = s * 0.8; v = np.clip(v * 0.95, 0, 1)
    out = px.copy(); out[..., :3] = hsv2rgb(h, s, v); return out


# --- атлас изнанки: правый бок шкафа из concept.png (1254 px), тон как у атласа; слева оборот створок, справа полость
bpy.ops.wm.read_factory_settings(use_empty=True)
ci = bpy.data.images.load(CONCEPT); Wc, Hc = ci.size; cpx = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, Wc, 4)[::-1]
k = Wc / 800; crop = cpx[int(250 * k):int(600 * k), int(528 * k):int(588 * k)]
ys = np.linspace(0, crop.shape[0] - 1, 512).astype(int); xs = np.linspace(0, crop.shape[1] - 1, 128).astype(int)
crop = tone(crop[ys][:, xs]); back = crop.copy(); back[..., :3] *= 0.85; dark = crop.copy(); dark[..., :3] *= 0.32
at = np.concatenate([back, dark], axis=1)[::-1]; ti = bpy.data.images.new('loot_wardrobe_tex', 256, 512)
ti.pixels[:] = at.ravel(); ti.filepath_raw = TEX; ti.file_format = 'PNG'; ti.save()

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['loot_wardrobe']; body = bpy.data.objects['Body']
orig = body.data.materials[0]

# --- тон атласа Tripo (упаковывается в GLB)
img = [n for n in orig.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
W_, H_ = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(H_, W_, 4)
img.pixels[:] = tone(px).ravel(); img.update(); img.pack()

inside = bpy.data.materials.new('wardrobe_inside'); inside.use_backface_culling = False
b = [n for n in inside.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
t = inside.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX)
inside.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85

bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
uv = bm.loops.layers.uv.active

# --- плоскости реза: (точка, нормаль); «внутри створок» — по знаку
PL = {
    'L': (Vector((-0.4095, 0, 0)), Vector((1, 0, -0.009)).normalized()),     # внутри: > 0
    'R': (Vector((0.4362, 0, 0)), Vector((-1, 0, -0.0148)).normalized()),    # внутри: > 0
    'T': (Vector((0, 0, 1.6255)), Vector((-0.025, 0, -1)).normalized()),     # внутри: > 0 (ниже верха)
    'B': (Vector((0, 0, 0.1635)), Vector((-0.0125, 0, 1)).normalized()),     # внутри: > 0 (выше низа)
    'M': (Vector((0.02525, 0, 0)), Vector((1, 0, 0.00865)).normalized()),    # > 0 — правая створка
}
sd = lambda p, k: (p - PL[k][0]).dot(PL[k][1])
front = lambda p: p.y - FY(p.x, p.z) < 0.06
for k in 'LRTBM':
    geom = [f for f in bm.faces if front(f.calc_center_median())]
    gs = set(geom); ed = {e for f in geom for e in f.edges}; vs = {v for e in ed for v in e.verts}
    bmesh.ops.bisect_plane(bm, geom=list(vs) + list(ed) + geom, dist=1e-5, plane_co=PL[k][0], plane_no=PL[k][1])

def in_door(f):
    c = f.calc_center_median()
    return all(sd(c, k) > 0 for k in 'LRTB') and c.y - FY(c.x, c.z) < 0.034

door = [f for f in bm.faces if in_door(f)]
side = {f: sd(f.calc_center_median(), 'M') > 0 for f in door}
print('DOOR faces', len(door), 'R', sum(side.values()))


def loops_of(B):
    """упорядоченные петли открытых краёв"""
    open_e = {e for e in B.edges if len(e.link_faces) == 1}; out = []
    while open_e:
        e = open_e.pop(); f = e.link_faces[0]
        # направление по петле грани, чтобы обход был согласован
        lp = [l for l in f.loops if l.edge == e][0]; start, cur = lp.vert, lp.link_loop_next.vert; ring = [start]
        while cur is not start:
            ring.append(cur)
            nx = [x for x in cur.link_edges if x in open_e]
            if not nx: break
            x = nx[0]; open_e.discard(x); cur = x.other_vert(cur)
        out.append(ring)
    return out


def quad_uv(f, u0, mode):
    """плоская развёртка в атласе изнанки: u0 = 0 оборот створок, 0.5 — полость"""
    n = f.normal
    for l in f.loops:
        p = l.vert.co
        if mode == 'x' or (mode == 'auto' and abs(n.x) > max(abs(n.y), abs(n.z))): s_, t_ = p.y, p.z
        elif mode == 'auto' and abs(n.z) > abs(n.y): s_, t_ = p.x, p.y
        else: s_, t_ = p.x, p.z
        l[uvl].uv = (u0 + 0.02 + 0.46 * ((s_ * 1.3) % 1.0), (t_ / 1.9) % 1.0)


def close_back(B, ring, depth, mi, planes):
    """от петли края (лежит в плоскостях реза planes) — по стенке назад на каждую сторону (одна грань-многоугольник
    в плоскости реза) до плоскости лицо+depth и прямоугольная заглушка из 4 углов; возвращает новые грани"""
    on = [{k for k in planes if abs(sd(v.co, k)) < 3e-4} for v in ring]
    if not all(on): raise SystemExit(f'ring vert off planes: {sum(1 for x in on if not x)}')
    cs, seen = [], set()
    for i, x in enumerate(on):
        if len(x) >= 2 and frozenset(x) not in seen: cs.append(i); seen.add(frozenset(x))   # двойная вершина в углу — одна
    print('  ring', len(ring), 'corners', len(cs), 'max depth', round(max(v.co.y - FY(v.co.x, v.co.z) for v in ring), 4))
    if len(cs) != 4: raise SystemExit('corners != 4: ' + str([(sorted(on[i]), [round(x, 4) for x in ring[i].co]) for i in cs]))
    bk = {i: B.verts.new((ring[i].co.x, FY(ring[i].co.x, ring[i].co.z) + depth, ring[i].co.z)) for i in cs}
    new = []
    for a_, b_ in zip(cs, cs[1:] + cs[:1]):
        seq = [ring[i % len(ring)] for i in range(a_, (b_ if b_ > a_ else b_ + len(ring)) + 1)]
        f = B.faces.new(seq + [bk[b_], bk[a_]]); f.material_index = mi; new.append(f)
    f = B.faces.new([bk[i] for i in cs]); f.material_index = mi; new.append(f)
    tri = bmesh.ops.triangulate(B, faces=new, quad_method='BEAUTY', ngon_method='BEAUTY')['faces']
    return list({f for f in new if f.is_valid} | set(tri))       # исходная грань остаётся одним из треугольников


def fill_small(B):
    for r in loops_of(B):
        if len(r) <= 8:
            try: B.faces.new(r)
            except ValueError: pass


# --- створки: копии с одной створкой
pieces = {}
bm.faces.index_update()
for name, want in (('door_l', False), ('door_r', True)):
    D = bm.copy(); D.faces.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    keep = {D.faces[f.index] for f in door if side[f] == want}
    bmesh.ops.delete(D, geom=[f for f in D.faces if f not in keep], context='FACES')
    bmesh.ops.delete(D, geom=[v for v in D.verts if not v.link_faces], context='VERTS')
    pieces[name] = D
bmesh.ops.delete(bm, geom=door, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')


def add_inner_mat(o):
    if len(o.data.materials) < 2: o.data.materials.append(inside)


# --- полость за проёмом
uvl = uv
fill_small(bm)
rings = loops_of(bm)
big = max(rings, key=lambda r: sum((r[i].co - r[i - 1].co).length for i in range(len(r))))
print('BODY loops', len(rings), 'hole verts', len(big), 'other', sorted(len(r) for r in rings if r is not big)[-6:])
# проверка направления: нормаль стенок полости внутрь проёма
nf = close_back(bm, big, INNER, 1, 'LRTB')
for f in nf: f.normal_update()
cx = sum((v.co for v in big), Vector()) / len(big)
wall = [f for f in nf if abs(f.normal.y) < 0.5]
if sum((cx - f.calc_center_median()).dot(f.normal) for f in wall) < 0:       # смотрят наружу — перевернуть
    for f in nf: f.normal_flip()
for f in nf: f.normal_update(); quad_uv(f, 0.5, 'auto')

# полки: доски 2 см, от задней стенки до 6 см за обратной стороной створок, концы на 5 мм в боковых стенках
def shelf(zc):
    xl = -0.4095 + 0.009 * zc - 0.005; xr = 0.4362 - 0.0148 * zc + 0.005; out = []
    P = [Vector((x, 0, z)) for x in (xl, xr) for z in (zc - 0.01, zc + 0.01)]
    V = {}
    for x in (xl, xr):
        for z in (zc - 0.01, zc + 0.01):
            for d in (DOOR_T + 0.06, INNER):
                V[(x, z, d)] = bm.verts.new((x, FY(x, z) + d, z))
    X, Z, Dd = (xl, xr), (zc - 0.01, zc + 0.01), (DOOR_T + 0.06, INNER)
    def q(a_, b_, c_, d_):
        f = bm.faces.new((V[a_], V[b_], V[c_], V[d_])); f.material_index = 1; out.append(f)
    q((X[0], Z[1], Dd[0]), (X[1], Z[1], Dd[0]), (X[1], Z[1], Dd[1]), (X[0], Z[1], Dd[1]))   # верх
    q((X[0], Z[0], Dd[1]), (X[1], Z[0], Dd[1]), (X[1], Z[0], Dd[0]), (X[0], Z[0], Dd[0]))   # низ
    q((X[0], Z[0], Dd[0]), (X[1], Z[0], Dd[0]), (X[1], Z[1], Dd[0]), (X[0], Z[1], Dd[0]))   # кромка
    for f in out: f.normal_update(); quad_uv(f, 0.5, 'auto')
for zc in (0.70, 1.22): shelf(zc)

bm.transform(body.matrix_world.inverted()); bm.to_mesh(body.data); bm.free(); add_inner_mat(body)

# --- створки: оборот, начало координат на оси петли
for name, D in pieces.items():
    uvl = D.loops.layers.uv.active
    fill_small(D); rs = loops_of(D)
    big = max(rs, key=lambda r: sum((r[i].co - r[i - 1].co).length for i in range(len(r))))
    print(name, 'loops', len(rs), 'perimeter verts', len(big), 'other', sorted(len(r) for r in rs if r is not big)[-6:])
    nf = close_back(D, big, DOOR_T, 1, 'LTBM' if name == 'door_l' else 'MRTB')
    for f in nf: f.normal_update()
    cap = [f for f in nf if f.normal.y > 0.5 or f.normal.y < -0.5]
    if sum(f.normal.y for f in cap) < 0:   # оборот должен смотреть назад (+y)
        for f in nf: f.normal_flip()
    for f in nf: f.normal_update(); quad_uv(f, 0.0, 'auto')
    z0 = 0.1635
    xh = (-0.4095 + 0.009 * z0) if name == 'door_l' else (0.4362 - 0.0148 * z0)
    piv = Vector((xh, FY(xh, z0), z0))
    bmesh.ops.translate(D, vec=-piv, verts=D.verts)
    me = bpy.data.meshes.new(name); D.to_mesh(me); D.free(); me.materials.append(orig); me.materials.append(inside)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = piv
    print('PIVOT', name, [round(x, 4) for x in piv])

# --- 2026-12-10 (решение сессии картинок): габарит по записи 1,0 × 0,55 × 1,9 м — неравномерный масштаб всего шкафа
# от низа по центру; створки масштабируются вокруг своей оси петли, сама ось — как точка корпуса (остаётся вертикальной)
bpy.context.view_layer.update()
MS = [o for o in bpy.data.objects if o.type == 'MESH']
P_ = [o.matrix_world @ v.co for o in MS for v in o.data.vertices]
lo = Vector([min(p[i] for p in P_) for i in range(3)]); hi = Vector([max(p[i] for p in P_) for i in range(3)])
K = Vector((1.0 / (hi.x - lo.x), 0.55 / (hi.y - lo.y), 1.9 / (hi.z - lo.z)))
C = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
from mathutils import Matrix
SM = Matrix.Diagonal((K.x, K.y, K.z, 1.0))
for o in MS:
    if o is body:
        o.data.transform(Matrix.Translation(-C)); o.data.transform(SM)
    else:
        o.data.transform(SM); o.location = Vector([(o.location[i] - C[i]) * K[i] for i in range(3)])
bpy.context.view_layer.update()
P_ = [o.matrix_world @ v.co for o in MS for v in o.data.vertices]
lo = Vector([min(p[i] for p in P_) for i in range(3)]); hi = Vector([max(p[i] for p in P_) for i in range(3)])
print('SCALE', [round(x, 4) for x in K], 'BOX', [round(x, 3) for x in lo], [round(x, 3) for x in hi])
FYs = lambda x, z: (FY(x / K.x + C.x, z / K.z + C.z) - C.y) * K.y        # лицо створок после масштаба
bpy.data.objects['use'].location = (0, round(lo.y - 0.6, 3), 0)          # 0,6 м перед лицом створок
bpy.data.objects['loot'].location = (0, round(FYs(0, 1.0) + (INNER * K.y) / 2, 3), 1.0)   # в середине полости на 1,0 м
for n in ('use', 'loot'): print('POINT', n, [round(x, 3) for x in bpy.data.objects[n].location])

# проверка хода створок 0…100°: пересечения с корпусом (BVH) и между створками
from mathutils.bvhtree import BVHTree
def bvh(o, M):
    return BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
bb = bvh(body, body.matrix_world)
def swing(o, sgn, off):
    """пары пересекающихся треугольников створки и корпуса на углах 5…100°, если ось петли сдвинуть на off"""
    me = o.data.copy(); me.transform(Matrix.Translation(-off)); hits = []
    # касание по плоскости реза — не пересечение: створку для проверки сжимаем на 3 мм к её середине
    cc = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
    for v in me.vertices:
        d = v.co - cc; v.co = cc + Vector([d[i] - math.copysign(min(0.003, abs(d[i])), d[i]) for i in range(3)])
    for ang in range(5, 101, 5):
        M = Matrix.Translation(o.location + off) @ Matrix.Rotation(math.radians(sgn * ang), 4, 'Z')
        t_ = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
        n = len(bb.overlap(t_))
        if n: hits.append((ang, n))
    bpy.data.meshes.remove(me); return hits


# нижняя левая петля Tripo: половина корпуса заходит на лицо створки door_l (до 3 см правее кромки, z 0,4–0,65) —
# при открытии створка прошла бы сквозь неё; эту часть прижимаем к кромке (петля чуть уже, остаётся в зазоре)
pl = bpy.data.objects['door_l'].location; nclamp = 0
for v in body.data.vertices:
    p = body.matrix_world @ v.co
    if 0.3 < p.z < 0.75 and p.x > pl.x - 0.001 and p.x < pl.x + 0.05 and p.y < pl.y + 0.015:
        v.co.x = (body.matrix_world.inverted() @ Vector((pl.x - 0.001, p.y, p.z))).x; nclamp += 1
print('HINGE_L clamp verts', nclamp); bb = bvh(body, body.matrix_world)


# ось петли — как у настоящей петли: чуть наружу и вперёд от угла створки (у угла лица створка касается рамы корпуса)
for name, sgn in (('door_l', -1), ('door_r', 1)):
    o = bpy.data.objects[name]; out_x = -1 if name == 'door_l' else 1; best = None
    for d in (0.0, 0.003, 0.006, 0.01, 0.015, 0.02):
        for dx, dy in ((d, 0.0), (d, -d), (0.0, -d), (d / 2, -d)):
            off = Vector((out_x * dx, dy, 0)); h = swing(o, sgn, off)
            if not h: best = off; break
        if best is not None: break
    if best is None:
        print('SWING', name, 'не нашлось оси без пересечений', swing(o, sgn, Vector()))
        if os.environ.get('SWDBG'):
            for ang in (10, 90):
                M = Matrix.Translation(o.location) @ Matrix.Rotation(math.radians(sgn * ang), 4, 'Z')
                pr = bb.overlap(bvh(o, M)); bv = [body.matrix_world @ v.co for v in body.data.vertices]
                cen = lambda o_, V, i: sum((V[k] for k in o_.data.polygons[i].vertices), Vector()) / len(o_.data.polygons[i].vertices)
                dv = [o.location + v.co for v in o.data.vertices]
                for a_, b_ in pr[:8]: print('  P', ang, [round(x, 3) for x in cen(body, bv, a_)], 'door(закр.)', [round(x, 3) for x in cen(o, dv, b_)], len(body.data.polygons[a_].vertices))
        continue
    o.data.transform(Matrix.Translation(-best)); o.location = o.location + best
    print('SWING', name, 'ось сдвинута на', [round(x, 3) for x in best], 'пересечений 5…100°:', swing(o, sgn, Vector()))

for m in bpy.data.materials: m.use_backface_culling = False
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print('TRIS', {o.name: tri(o) for o in bpy.data.objects if o.type == 'MESH'}, sum(tri(o) for o in bpy.data.objects if o.type == 'MESH'))
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')

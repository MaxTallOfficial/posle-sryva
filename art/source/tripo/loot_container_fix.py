"""Морской контейнер (loot_container): две створки торца door_l и door_r — отдельные узлы на петлях у наружных кромок,
за ними тёмная закрытая полость.

Что было не так (2026-12-10, сразу после Tripo и finish.py): контейнер одной сеткой — двери не открыть; за дверями
пустая оболочка Tripo. По записи двери повёрнуты к фасаду (−Y) — finish.json rot −90, длина 6,1 м по Y.
Замеры (лучи со стороны дверей): лицо дверей y = −2,9502 + 0,039·z (торец у Tripo завален назад на 2,2° и повёрнут
вокруг оси Y на ~2,5°: кромки наклонные). Пазы вокруг дверей глубиной ~40 мм: левый x = −1,044 + 0,0428·z, верхний
z = 2,396 − 0,015·x, нижний z = 0,335 − 0,0125·x; справа паза нет — дверь упирается в выступающую стойку, рез на
8–15 мм левее стойки x = 1,045 + 0,015·z; середина — полоска между двумя пазами, x = −0,009 + 0,035·z.
Что сделано:
- сетка (вершины, разбитые швами UV, слиты) разрезана плоскостями по дну пазов (рез ровный) и плоскостью середины;
  створки с запорными штангами, ручками и половинками петель — узлы door_l (−X) и door_r (+X); у каждой сзади
  стенка на 60 мм за лицом, торцы закрыты; штанги и упоры, разрезанные верхним и нижним резом, закрыты плоско
  (верхние и нижние упоры штанг остались на раме — как у настоящего контейнера);
- начало координат узлов — на оси петли: наружная вертикальная кромка створки, по лицу, внизу створки; открываются
  поворотом вокруг своей Z наружу до 180° (door_l — по часовой при виде сверху, door_r — против);
- в корпусе вместо дверей проём; от его края внутрь — стенки полости в тех же плоскостях реза (без щелей) до
  задней стенки в 5,7 м за лицом (торец Tripo вогнут и скошен: 2,89–2,97 м); полость и оборот створок — синяя краска с торца из concept.png, тёмная
  (атлас loot_container_tex.png: оборот ×0,55, полость ×0,22);
- глухой торец у Tripo залит тёмно-серым (на картинке его не видно) — перекрашен той же краской с картинки.
Точки use и loot — в finish.json (use в 0,8 м перед дверями, loot у дверей внутри на 1 м).
brun.sh loot_container_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
H = os.path.dirname(os.path.abspath(__file__))
CONCEPT = os.path.abspath(H + '/../../concept/tripo/loot_container/concept.png'); TEX = H + '/loot_container_tex.png'
FY = lambda x, z: -2.9502 + 0.0000436 * x + 0.0391 * z       # лицо дверей
DOOR_T, INNER = 0.06, 5.70                                    # толщина створки, глубина полости от лица


# --- атлас: краска правой двери из concept.png (1254 px, между штангой и ручкой): оборот ×0.55, полость ×0.22, глухой торец ×1
bpy.ops.wm.read_factory_settings(use_empty=True)
ci = bpy.data.images.load(CONCEPT); Wc, Hc = ci.size; cpx = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, Wc, 4)[::-1]
k = Wc / 800; crop = cpx[int(380 * k):int(470 * k), int(615 * k):int(665 * k)]
ys = np.linspace(0, crop.shape[0] - 1, 256).astype(int); xs = np.linspace(0, crop.shape[1] - 1, 128).astype(int)
crop = crop[ys][:, xs]; back = crop.copy(); back[..., :3] *= 0.55; dark = crop.copy(); dark[..., :3] *= 0.22
at = np.concatenate([back, dark, crop], axis=1)[::-1]; ti = bpy.data.images.new('loot_container_tex', 384, 256)
ti.pixels[:] = at.ravel(); ti.filepath_raw = TEX; ti.file_format = 'PNG'; ti.save()

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['loot_container']; body = bpy.data.objects['Body']
orig = body.data.materials[0]

inside = bpy.data.materials.new('container_inside'); inside.use_backface_culling = False
b = [n for n in inside.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
t = inside.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX)
inside.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85

bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
uv = bm.loops.layers.uv.active

# --- плоскости реза: (точка, нормаль); «внутри створок» — по знаку
PL = {
    'L': (Vector((-1.044, 0, 0)), Vector((1, 0, -0.0428)).normalized()),     # внутри: > 0
    'R': (Vector((1.045, 0, 0)), Vector((-1, 0, 0.015)).normalized()),       # внутри: > 0
    'T': (Vector((0, 0, 2.396)), Vector((-0.015, 0, -1)).normalized()),      # внутри: > 0 (ниже верха)
    'B': (Vector((0, 0, 0.335)), Vector((0.0125, 0, 1)).normalized()),       # внутри: > 0 (выше низа)
    'M': (Vector((-0.009, 0, 0)), Vector((1, 0, -0.035)).normalized()),      # > 0 — правая створка
}
sd = lambda p, k: (p - PL[k][0]).dot(PL[k][1])
front = lambda p: p.y - FY(p.x, p.z) < 0.25
for k in 'LRTBM':
    geom = [f for f in bm.faces if front(f.calc_center_median())]
    gs = set(geom); ed = {e for f in geom for e in f.edges}; vs = {v for e in ed for v in e.verts}
    bmesh.ops.bisect_plane(bm, geom=list(vs) + list(ed) + geom, dist=1e-5, plane_co=PL[k][0], plane_no=PL[k][1])

def in_door(f):
    c = f.calc_center_median()
    return all(sd(c, k) > 0 for k in 'LRTB') and c.y - FY(c.x, c.z) < 0.05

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
        l[uvl].uv = (u0 + 0.01 + 0.31 * ((s_ / 1.2) % 1.0), (t_ / 2.4) % 1.0)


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
    """мелкие щели и сечения штанг/упоров, целиком лежащие в одной плоскости реза, — плоской гранью"""
    for r in loops_of(B):
        planar = any(all(abs(sd(v.co, k)) < 3e-4 for v in r) for k in PL)
        if len(r) <= 8 or planar:
            try:
                f = B.faces.new(r); f.material_index = 1; f.normal_update(); quad_uv(f, 0.0, 'auto')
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
for f in nf: f.normal_update(); quad_uv(f, 1 / 3, 'auto')

# глухой торец: у Tripo сплошная тёмно-серая заливка (торца на картинке не видно) — краска с картинки
for f in bm.faces:
    c = f.calc_center_median()
    if f.normal.y > 0.7 and c.y > 2.8 and abs(c.x) < 1.12 and 0.22 < c.z < 2.47: f.material_index = 1; quad_uv(f, 2 / 3, 'auto')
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
    z0 = 0.335
    xh = (-1.044 + 0.0428 * z0) if name == 'door_l' else (1.045 - 0.015 * z0)
    piv = Vector((xh, FY(xh, z0), z0))
    bmesh.ops.translate(D, vec=-piv, verts=D.verts)
    me = bpy.data.meshes.new(name); D.to_mesh(me); D.free(); me.materials.append(orig); me.materials.append(inside)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = piv
    print('PIVOT', name, [round(x, 4) for x in piv])

for m in bpy.data.materials: m.use_backface_culling = False
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print('TRIS', {o.name: tri(o) for o in bpy.data.objects if o.type == 'MESH'}, sum(tri(o) for o in bpy.data.objects if o.type == 'MESH'))
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')

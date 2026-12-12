"""Руина пристройки ruin_annex (задача 8 ревизии, 2026-12-13): разборные части и люк по записи и fix_ru.

Исходник — модель из репозитория до правки (Tripo, одна сваренная сетка), поэтому прогон повторяемый:
brun.sh ruin_annex_fix.py → art/export/ruin_annex.glb
Узлы: beams (балки и две стойки), bricks (обе груды кирпича), sheets (два листа кровли), hatch (люк, закрыт;
петли сзади, открыть — поворот вокруг оси X), use_hatch. Стены — из модели Tripo; пол и всё разборное построены заново (у Tripo обломки сварены с полом в одну
корку и под ними дыра), раскраска — вид сверху на ту же модель."""
import bpy, bmesh, sys, os, math, random, subprocess, tempfile
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from station_parts import steel, flatten, origin, point, add_object, bbox

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
SRC_REV = 'b07a6ea:art/export/ruin_annex.glb'
src = os.path.join(tempfile.mkdtemp(), 'ruin_annex_src.glb')
with open(src, 'wb') as f:
    pointer = subprocess.run(['git', '-C', REPO, 'show', SRC_REV], capture_output=True, check=True).stdout
    subprocess.run(['git', '-C', REPO, 'lfs', 'smudge'], input=pointer, stdout=f, check=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
bpy.context.view_layer.update()
objs = list(bpy.context.scene.objects)
root = next(o for o in objs if o.type == 'EMPTY')
body = next(o for o in objs if o.type == 'MESH')
body.parent = None
flatten(body)
mat = body.data.materials[0]


random.seed(7)
tmp = os.path.dirname(src)

# ---------- раскраска: вид сверху на модель без света ----------
TW, TH, TS = 1024, 810, 7.2
sc = bpy.context.scene
cam = bpy.data.cameras.new('c')
cam.type = 'ORTHO'
cam.ortho_scale = TS
co = bpy.data.objects.new('c', cam)
co.location = (0, 0, 20)
sc.collection.objects.link(co)
sc.camera = co
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'FLAT'
sc.display.shading.color_type = 'TEXTURE'
sc.display.shading.background_type = 'VIEWPORT'
sc.display.shading.background_color = (0.2, 0.17, 0.14)
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = TW, TH
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 92
sc.render.filepath = os.path.join(tmp, 'annex_top.jpg')
bpy.ops.render.render(write_still=True)
bpy.data.objects.remove(co)
top = bpy.data.images.load(sc.render.filepath)
top.name = 'annex_debris'
top.pack()
deb = bpy.data.materials.new('annex_debris')
deb.use_nodes = True
tex = deb.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = top
bsdf = deb.node_tree.nodes['Principled BSDF']
deb.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.9


def UV(x, y):
    """Точка вида сверху -> координата раскраски."""
    return Vector((x / TS + 0.5, y / (TS * TH / TW) + 0.5))


# ---------- стены: всё внутри коробки и две стойки убираем ----------
POSTS = ((Vector((-1.68, 0.78, 0.45)), Vector((-2.70, 2.56, 3.40))),
         (Vector((-0.74, 0.96, 0.45)), Vector((-1.86, 2.58, 3.34))))


def near_post(c):
    for a, b in POSTS:
        t = max(0.0, min(1.2, (c - a).dot(b - a) / (b - a).length_squared))
        if (c - a - (b - a) * t).length < 0.27:
            return True
    return False


img = next(n.image for n in body.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE'
           and any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links))
W, H = img.size
pix = list(img.pixels)
bm = bmesh.new()
bm.from_mesh(body.data)
suv = bm.loops.layers.uv.active


def dark(f):
    """Яркость грани по фактуре."""
    pts = [l[suv].uv for l in f.loops]
    c = sum(pts, Vector((0, 0))) / len(pts)
    s = 0.0
    for q in [c] + [(c + q) / 2 for q in pts]:
        k = (int(q.y % 1 * H) % H * W + int(q.x % 1 * W) % W) * 4
        s += sum(pix[k:k + 3]) / 3
    return s / (len(pts) + 1)


dead = []
for f in bm.faces:
    c = f.calc_center_median()
    inner = abs(c.x) < 3.045 and -2.19 < c.y < 2.19
    door = abs(c.x) < 0.9 and c.y <= -2.19 and c.z < 0.3
    over = -3.1 < c.x < -0.6 and c.y >= 1.9 and (c.z > 2.12 or (c.z > 1.45 and near_post(c)))
    skirt = 0.9 <= abs(c.x) < 3.045 and -2.31 < c.y <= -2.19 and c.z < 0.6
    # обрывки торца стойки на гребне задней стены
    shard = -2.5 < c.x < -0.6 and c.y > 1.9 and c.z > 1.8 and dark(f) < 0.36
    if inner or door or over or skirt or shard:
        dead.append(f)
bmesh.ops.delete(bm, geom=dead, context='FACES')
bm.to_mesh(body.data)
bm.free()
body.data.materials.append(deb)
uvname = body.data.uv_layers.active.name


def new_bm():
    bm = bmesh.new()
    return bm, bm.loops.layers.uv.new(uvname)


def face(bm, layer, pts, uvs, slot=0):
    f = bm.faces.new([p if isinstance(p, bmesh.types.BMVert) else bm.verts.new(p) for p in pts])
    f.material_index = slot
    for loop, q in zip(f.loops, uvs):
        loop[layer].uv = q
    return f


def patch_uv(cx, cy, r, n):
    """n точек по кругу чистого куска раскраски."""
    return [UV(cx + r * math.cos(2 * math.pi * (i + 0.5) / n), cy + r * math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]


# ---------- пол ----------
def fz(y):
    return 0.36 if y >= -1.2 else 0.15 if y <= -2.3 else 0.36 - 0.21 * (-1.2 - y) / 1.1


bm = bmesh.new()
bm.from_mesh(body.data)
layer = bm.loops.layers.uv.active
xs = [-3.14 + 6.28 * i / 6 for i in range(7)]
ys = [-2.34, -1.72, -1.2, -0.3, 0.55, 1.4, 2.25]


def tile(x0, x1, y0, y1, z0, z1, i, j):
    a, b = (0.0, 0.9) if i % 2 == 0 else (0.9, 0.0)
    c, d = (-2.05, -1.2) if j % 2 == 0 else (-1.2, -2.05)
    face(bm, layer, ((x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)), (UV(a, c), UV(b, c), UV(b, d), UV(a, d)), 1)


for i in range(6):
    for j in range(len(ys) - 1):
        tile(xs[i], xs[i + 1], ys[j], ys[j + 1], fz(ys[j]), fz(ys[j + 1]), i, j)
tile(-0.98, 0.0, -2.79, -2.34, 0.15, fz(-2.34), 0, 0)
tile(0.0, 0.98, -2.79, -2.34, 0.15, fz(-2.34), 1, 0)
face(bm, layer, ((-0.98, -2.79, 0.0), (0.98, -2.79, 0.0), (0.98, -2.79, 0.15), (-0.98, -2.79, 0.15)),
     (UV(0, -2.0), UV(0.9, -2.0), UV(0.9, -1.9), UV(0, -1.9)), 1)


# ---------- люк: лаз и рама ----------
def box(bm, layer, x0, x1, y0, y1, z0, z1, slot, patch=None):
    vs = bmesh.ops.create_cube(bm, size=1)['verts']
    for v in vs:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = slot
        if patch:
            for loop, q in zip(f.loops, patch_uv(*patch, 4)):
                loop[layer].uv = q


HX, HY, S, HZ = -1.25, 0.05, 0.55, 0.36  # под листом и балками
iron = steel('annex_iron', (0.24, 0.22, 0.21))
pit = steel('annex_pit', (0.035, 0.03, 0.025))
body.data.materials.append(pit)    # слот 2
body.data.materials.append(iron)   # слот 3
box(bm, layer, HX - S, HX + S, HY - S, HY + S, HZ - 0.02, HZ + 0.004, 2)
for x0, x1, y0, y1 in ((HX - S - 0.09, HX - S, HY - S - 0.09, HY + S + 0.09), (HX + S, HX + S + 0.09, HY - S - 0.09, HY + S + 0.09),
                       (HX - S, HX + S, HY - S - 0.09, HY - S), (HX - S, HX + S, HY + S, HY + S + 0.09)):
    box(bm, layer, x0, x1, y0, y1, HZ - 0.02, HZ + 0.035, 3)
bm.to_mesh(body.data)
bm.free()

# ---------- балки ----------
WOOD = (Vector((0.22, -0.16)), Vector((0.74, -0.65)), 0.085)  # чистый кусок балки на виде сверху


def wood_uv(t, s):
    a, b, w = WOOD
    d = b - a
    n = Vector((-d.y, d.x)).normalized()
    p = a + d * t + n * (s * w)
    return UV(p.x, p.y)


def beam(bm, layer, a, b, w):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(d)
    ring = [(-1, -0.6), (-0.6, -1), (0.6, -1), (1, -0.6), (1, 0.6), (0.6, 1), (-0.6, 1), (-1, 0.6)]
    rings = []
    for k in range(3):
        p = a.lerp(b, k / 2)
        row = []
        for i, (u, v) in enumerate(ring):
            jag = d * (random.uniform(-0.09, 0.09) if k != 1 else 0.0)  # обломанные концы
            row.append(bm.verts.new(p + side * u * w / 2 * random.uniform(0.92, 1.06) + up * v * w / 2 + jag))
        rings.append(row)
    for k in range(2):
        for i in range(8):
            j = (i + 1) % 8
            s0, s1 = -1 + (i % 4) * 0.5, -0.5 + (i % 4) * 0.5
            face(bm, layer, (rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]),
                 (wood_uv(k / 2, s0), wood_uv(k / 2, s1), wood_uv((k + 1) / 2, s1), wood_uv((k + 1) / 2, s0)))
    face(bm, layer, rings[0][::-1], [wood_uv(0.5 + 0.14 * math.cos(i * math.pi / 4), 0.8 * math.sin(i * math.pi / 4)) for i in range(8)])
    face(bm, layer, rings[2], [wood_uv(0.5 + 0.14 * math.cos(i * math.pi / 4), 0.8 * math.sin(i * math.pi / 4)) for i in range(8)])


bm, layer = new_bm()
for a, b, w in (((-2.90, 1.95, 0.52), (-1.25, 0.70, 0.62), 0.27),
                ((-2.75, -0.75, 0.49), (-0.95, 0.55, 0.60), 0.27),
                ((-2.30, 0.05, 0.50), (0.05, 0.95, 0.66), 0.25),
                ((-0.85, 1.45, 0.52), (0.45, 2.02, 0.66), 0.26),
                ((-0.95, -0.35, 0.49), (-0.45, -1.35, 0.46), 0.27),
                ((-0.35, 0.45, 0.62), (0.95, -0.78, 0.50), 0.28),
                ((0.20, 0.68, 0.52), (1.22, 0.14, 0.56), 0.26),
                ((-1.30, 2.10, 0.50), (-0.95, 0.20, 0.78), 0.22)):
    beam(bm, layer, a, b, w)
for a, b in POSTS:
    beam(bm, layer, a, b, 0.30)
beams = add_object(objs, 'beams', bm, [deb])


# ---------- листы кровли: гофра, раскраска — вид сверху на тот же лист ----------
def sheet(bm, layer, corners):
    """corners: по кругу, ближний-левый, дальний-левый, дальний-правый, ближний-правый."""
    c0, c1, c2, c3 = [Vector(c) for c in corners]
    nu, nv = 16, 3
    wave = [0.01, 0.035, 0.06, 0.035]
    rows = []
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu + 1):
            u = i / nu
            p = c0.lerp(c3, u).lerp(c1.lerp(c2, u), v)
            jag = random.uniform(-0.035, 0.035) if j in (0, nv) else 0.0
            p += (c1 - c0).normalized() * jag
            p.z += wave[i % 4] - 0.035
            row.append(p)
        rows.append(row)
    top_v = [[bm.verts.new(p) for p in r] for r in rows]
    low_v = [[bm.verts.new(p - Vector((0, 0, 0.014))) for p in r] for r in rows]
    for j in range(nv):
        for i in range(nu):
            q = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
            face(bm, layer, [top_v[a][b] for a, b in q], [UV(rows[a][b].x, rows[a][b].y) for a, b in q])
            face(bm, layer, [low_v[a][b] for a, b in q[::-1]], [UV(rows[a][b].x, rows[a][b].y) for a, b in q[::-1]])


bm, layer = new_bm()
sheet(bm, layer, ((-1.64, -0.80, 0.80), (-2.46, -0.29, 0.93), (-1.52, 1.12, 1.30), (-0.72, 0.89, 1.16)))
sheet(bm, layer, ((-0.42, -0.90, 0.80), (-1.30, -0.68, 0.86), (-0.34, 1.46, 1.36), (0.68, 1.34, 1.13)))
sheets = add_object(objs, 'sheets', bm, [deb])
for p in sheets.data.polygons:
    p.use_smooth = True  # мягкая волна, без полос от плоского затенения

# ---------- кирпич ----------
STONE = ((1.66, 1.70, 0.11), (2.02, 1.18, 0.17), (2.25, -1.21, 0.12), (1.90, -1.86, 0.10))


def stone(bm, layer, x, y, z, sx, sy, sz, yaw, n, slot=0):
    tmpb = bmesh.new()
    bmesh.ops.create_cube(tmpb, size=1)
    bmesh.ops.bevel(tmpb, geom=list(tmpb.edges) + list(tmpb.verts), offset=0.16, offset_type='OFFSET', segments=1,
                    affect='EDGES', profile=0.5)
    rot = Matrix.Rotation(yaw, 3, 'Z')
    moved = {v: bm.verts.new(rot @ Vector((v.co.x * sx * random.uniform(0.85, 1.12), v.co.y * sy * random.uniform(0.85, 1.12),
                                           v.co.z * sz * random.uniform(0.85, 1.12))) + Vector((x, y, z + sz / 2)))
             for v in tmpb.verts}
    cx, cy, r = STONE[n % len(STONE)]
    for f in tmpb.faces:
        k = len(f.verts)
        face(bm, layer, [moved[v] for v in f.verts], patch_uv(cx, cy, r * (1.0 if k == 4 else 0.7), k), slot)
    tmpb.free()


bm, layer = new_bm()
for n, (x, y, lvl, sx, sy, sz, yaw) in enumerate((
        (1.65, 1.70, 0, .46, .40, .30, .5), (2.15, 1.68, 0, .44, .40, .28, -.3), (2.02, 1.18, 0, .70, .62, .38, .9),
        (2.66, 1.38, 0, .50, .72, .34, .2), (1.20, 0.78, 0, .94, .44, .30, .85), (1.55, 0.38, 0, 1.05, .46, .28, -.55),
        (2.55, 0.62, 0, .48, .46, .30, -.7), (2.62, 0.22, 0, .50, .50, .26, .4), (2.20, 0.10, 0, .42, .40, .24, -.2),
        (2.25, -1.20, 0, .48, .46, .30, .3), (1.64, -1.58, 0, .52, .50, .28, -.6), (2.28, -1.76, 0, .58, .62, .34, .8),
        (1.90, -1.86, 0, .42, .50, .26, .1), (2.74, -1.62, 0, .46, .58, .30, -.4), (2.86, -1.14, 0, .34, .46, .24, .2),
        (2.30, 1.40, 1, .44, .42, .26, -.8), (2.62, 1.02, 1, .46, .38, .24, .6), (2.20, -1.52, 1, .44, .40, .24, .2),
        (2.68, -1.46, 1, .36, .42, .22, -.9))):
    stone(bm, layer, x, y, fz(y) - 0.03 + lvl * 0.27, sx, sy, sz, yaw, n)
bricks = add_object(objs, 'bricks', bm, [deb])

bm = bmesh.new()
bm.from_mesh(body.data)
stone(bm, bm.loops.layers.uv.active, -2.30, 2.44, 1.62, .34, .40, .28, 0.05, 1, slot=1)  # камень на гребне вместо стойки
bm.to_mesh(body.data)
bm.free()

# ---------- крышка люка ----------
bm, layer = new_bm()
n = 5
for i in range(n):
    a = HX - S + 2 * S * i / n
    x0, x1, y0, y1 = a + 0.006, a + 2 * S / n - 0.006, HY - S + 0.008, HY + S - 0.008
    vs = bmesh.ops.create_cube(bm, size=1)['verts']
    for v in vs:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, HZ + 0.01 if v.co.z < 0 else HZ + 0.055))
    for f in {f for v in vs for f in v.link_faces}:
        for loop in f.loops:
            p = loop.vert.co
            loop[layer].uv = wood_uv((p.y - y0) / (y1 - y0), (p.x - x0) / (x1 - x0) * 1.6 - 0.8)
for y in (HY - 0.36, HY + 0.30):
    box(bm, layer, HX - S + 0.02, HX + S - 0.02, y, y + 0.08, HZ + 0.055, HZ + 0.067, 1)
for x in (HX - 0.30, HX + 0.24):
    box(bm, layer, x, x + 0.07, HY + S - 0.20, HY + S + 0.04, HZ + 0.067, HZ + 0.078, 1)
for x0, x1, y0, y1 in ((-0.09, -0.065, -0.45, -0.30), (0.065, 0.09, -0.45, -0.30), (-0.065, 0.065, -0.45, -0.425),
                       (-0.065, 0.065, -0.325, -0.30)):
    box(bm, layer, HX + x0, HX + x1, HY + y0, HY + y1, HZ + 0.055, HZ + 0.085, 1)
hatch = add_object(objs, 'hatch', bm, [deb, iron])
origin(hatch, (HX, HY + S, HZ + 0.03))

# ---------- сборка ----------
use = point(objs, 'use_hatch', (HX, HY - S - 0.45, HZ))
parts = [beams, bricks, sheets]
for o in parts:
    lo, hi = bbox(o)
    origin(o, ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
for o in [body, hatch, use, *parts]:
    keep = o.matrix_world.copy()
    o.parent = root
    bpy.context.view_layer.update()
    o.matrix_world = keep
body.name = 'Body'

tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in [body, hatch, *parts]}
print('TRIS', tris, sum(tris.values()))
bpy.ops.export_scene.gltf(filepath=f'{REPO}/art/export/ruin_annex.glb', export_format='GLB', export_yup=True,
                          export_image_format='AUTO')

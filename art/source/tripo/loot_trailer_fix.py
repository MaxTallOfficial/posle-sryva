"""Фура: кузов 13,6 × 2,5 на высоте 1,0…4,0, колёса Ø0,9, ворота `door_l/door_r` на правом торце, опоры в 3,4 м слева.

Кузов берётся из модели и выравнивается по восьми углам, ворота с передней стенки убираются,
ходовая строится заново (колесо — с модели).
art/source/lib/brun.sh art/source/tripo/loot_trailer_fix.py IN.glb OUT.glb   (после finish.py)"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
import loot_kit as k

body, out = k.load()
scene = bpy.context.scene

# стенки исходного кузова (подобраны по лучам, отклонение до 2 см); он стоит наклонно и клином
x0 = lambda y, z: -6.7286 - 0.0599 * y + 0.0242 * z
x1 = lambda y, z: 6.8117 + 0.0234 * y - 0.0427 * z
y0 = lambda x, z: -1.2159 - 0.0065 * x
y1 = lambda x, z: 1.4279 + 0.0124 * x - 0.0063 * z
zb = lambda x: 2.325 + 0.015 * x
zt = lambda x, y: 5.5113 + 0.0537 * x + 0.0757 * y
END, HALF, LOW, HIGH = 6.74, 1.25, 1.0, 4.0


def copy(o, name):
    c = o.copy()
    c.data = o.data.copy()
    c.name = name
    scene.collection.objects.link(c)
    return c


def keep(o, pick):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not pick(f.calc_center_median(), f.normal)], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()


def fill(o, mat_index=0):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bm.to_mesh(o.data)
    bm.free()


def island(o, seed):
    """Индексы вершин связного куска, содержащего вершину seed."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    seen, stack = {seed}, [bm.verts[seed]]
    while stack:
        for e in stack.pop().link_edges:
            for v in e.verts:
                if v.index not in seen:
                    seen.add(v.index)
                    stack.append(v)
    bm.free()
    return seen


# --- колесо: ближнее колесо первой оси (отдельный кусок на 526 вершин) ---
todo, wheel_ids = set(range(len(body.data.vertices))), None
while todo and wheel_ids is None:
    ids = island(body, todo.pop())
    todo -= ids
    c = k.coords(body)[sorted(ids)]
    if c[:, 0].min() < 0.3 < 1.4 < c[:, 0].max() and c[:, 2].max() < 1.9:
        wheel_ids = ids
assert wheel_ids, 'не нашёл колесо'
wheel = copy(body, 'wheel')
bm = bmesh.new()
bm.from_mesh(wheel.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in wheel_ids], context='VERTS')
bm.to_mesh(wheel.data)
bm.free()
k.bisect(wheel, (0, -0.5, 0), (0, 1, 0), clear='outer')
fill(wheel)
lo, hi = k.bounds(wheel)
wheel.data.transform(Matrix.Diagonal((0.9 / (hi.x - lo.x), 0.38 / (hi.y - lo.y), 0.9 / (hi.z - lo.z), 1)))
lo, hi = k.bounds(wheel)
wheel.data.transform(Matrix.Translation(-(lo + hi) / 2))

paint = k.Paint('loot_trailer', {
    'inside': (0.035, 0.028, 0.022),
    'frame': k.sample(body, lambda c, n: n.y < -0.8 and 2.02 < c.z < 2.2 and -3 < c.x < 0),
    'dark': (0.11, 0.08, 0.06),
    'steel': k.sample(body, lambda c, n: n.y < -0.7 and 4.3 < c.x < 4.9 and 3.2 < c.z < 4.8 and c.y < -1.35),
    'wall': k.sample(body, lambda c, n: n.x > 0.9 and c.x > 6 and 3.0 < c.z < 4.8 and abs(c.y) < 0.8)})

# --- кузов: всё ниже днища долой, восемь углов — в ровный ящик ---
k.bisect(body, (0, 0, zb(0) - 0.005), (-0.015, 0, 1), clear='inner')
for v in body.data.vertices:
    x, y, z = v.co
    u = (x - x0(y, z)) / (x1(y, z) - x0(y, z))
    w = max(0.0, (z - zb(x)) / (zt(x, y) - zb(x)))
    t = (y - y0(x, z)) / (y1(x, z) - y0(x, z))
    v.co = (-6.8 + (END + 6.8) * u, -HALF + 2 * HALF * t, LOW + (HIGH - LOW) * w)


# --- развёртка передней стенки в картинку: ею же закрашиваются бывшие ворота ---
def wall_image():
    cam = bpy.data.cameras.new('c')
    cam.type, cam.ortho_scale = 'ORTHO', END + 6.8
    co = bpy.data.objects.new('c', cam)
    scene.collection.objects.link(co)
    co.location = ((END - 6.8) / 2, -20, (LOW + HIGH) / 2)
    co.rotation_euler = (np.pi / 2, 0, 0)
    scene.camera = co
    others = [o for o in scene.collection.objects if o.type == 'MESH' and o != body]
    for o in others:
        o.hide_render = True
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'FLAT'
    scene.display.shading.color_type = 'TEXTURE'
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x, scene.render.resolution_y = 1024, round(1024 * (HIGH - LOW) / (END + 6.8))
    scene.render.film_transparent = True
    path = os.path.join(tempfile.mkdtemp(), 'loot_trailer_wall.png')
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    img.name = 'loot_trailer_wall'
    img.pack()
    bpy.data.objects.remove(co)
    for o in others:
        o.hide_render = False
    mat = bpy.data.materials.new('loot_trailer_wall')
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.85
    return mat


wall_mat = wall_image()
uvname = body.data.uv_layers[0].name


def panel(name, corners, uvs):
    me = bpy.data.meshes.new(name)
    me.from_pydata(corners, [], [(0, 1, 2, 3)])
    layer = me.uv_layers.new(name=uvname)
    for loop, uv in zip(layer.data, uvs):
        loop.uv = uv
    me.materials.append(wall_mat)
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o


def wall_uv(x, z):
    return ((x + 6.8) / (END + 6.8), (z - LOW) / (HIGH - LOW))


# волны до 3 см — в плоскость, рейки выступают сильнее и остаются
for v in body.data.vertices:
    for i, at in ((1, -HALF), (1, HALF), (2, HIGH)):
        if abs(v.co[i] - at) < 0.03:
            v.co[i] = at

# --- передняя стенка без ворот: полоса с воротами заменяется копией соседней (те же рейки и потёки) ---
DX, XE, SHIFT, FY = 3.6, 6.66, 3.45, -HALF + 0.15
for co, no in (((DX, 0, 0), (1, 0, 0)), ((XE, 0, 0), (1, 0, 0)), ((DX - SHIFT, 0, 0), (1, 0, 0)),
               ((XE - SHIFT, 0, 0), (1, 0, 0)), ((0, FY, 0), (0, 1, 0))):
    k.bisect(body, co, no)
patch = copy(body, 'patch')
keep(patch, lambda c, n: DX - SHIFT < c.x < XE - SHIFT and c.y < FY)
patch.data.transform(Matrix.Translation((SHIFT, 0, 0)))
keep(body, lambda c, n: not (DX < c.x < XE and c.y < FY))
for v in body.data.vertices:
    if v.co.x > XE - 0.05 and v.co.y < -HALF - 0.035:
        v.co.y = -HALF - 0.035
parts = [patch]

# --- проём на правом торце ---
IY, IA, IB = 1.17, 1.09, 3.91
for co, no in (((0, -IY, 0), (0, 1, 0)), ((0, IY, 0), (0, 1, 0)), ((0, 0, IA), (0, 0, 1)), ((0, 0, IB), (0, 0, 1))):
    k.bisect(body, co, no)
keep(body, lambda c, n: not (c.x > 6.3 and abs(c.y) < IY and IA < c.z < IB))
# петли старых ворот и бобышки за торцом
for v in body.data.vertices:
    v.co.x = min(v.co.x, END + 0.005)

extra = []


def add(name, faces):
    o = k.mesh(name, faces, paint.mat)
    o.data.uv_layers[0].name = uvname
    extra.append(o)
    return o


add('inner', k.box(paint, 'inside', (4.4, -IY, IA), (END - 0.02, IY, IB), skip=('+x',)))
add('floor', [k.quad(paint, 'dark', (-6.72, -1.2, LOW + 0.004), (END - 0.04, -1.2, LOW + 0.004),
                     (END - 0.04, 1.2, LOW + 0.004), (-6.72, 1.2, LOW + 0.004))])

# --- рама, подвеска, опоры ---
AXLES = (2.7, 4.0, 5.3)
chassis = []
for s in (-1, 1):
    chassis += k.box(paint, 'frame', (-6.72, s * 0.6 - 0.07, 0.74), (6.7, s * 0.6 + 0.07, 1.0))
    chassis += k.box(paint, 'frame', (-6.74, s * 1.2 - 0.04, 0.93), (6.72, s * 1.2 + 0.04, 1.0))
    for ax in AXLES:
        for i, (half, z) in enumerate(((0.6, 0.66), (0.46, 0.61), (0.32, 0.56))):
            chassis += k.rod(paint, 'frame', [(ax - half, s * 0.73, z + 0.05 - i * 0.01), (ax - half * 0.5, s * 0.73, z),
                                             (ax + half * 0.5, s * 0.73, z), (ax + half, s * 0.73, z + 0.05 - i * 0.01)],
                             0.03, n=6)
        chassis += k.box(paint, 'frame', (ax - 0.09, s * 0.73 - 0.07, 0.4), (ax + 0.09, s * 0.73 + 0.07, 0.6))
        for end in (-0.6, 0.6):
            chassis += k.box(paint, 'frame', (ax + end - 0.05, s * 0.73 - 0.05, 0.66), (ax + end + 0.05, s * 0.73 + 0.05, 0.78))
    # опора: пята, стойка, накладка с болтами на балке
    lx, ly = -3.4, s * 0.6
    chassis += k.box(paint, 'dark', (lx - 0.2, ly - 0.2, 0.0), (lx + 0.2, ly + 0.2, 0.06))
    chassis += k.box(paint, 'frame', (lx - 0.14, ly - 0.14, 0.06), (lx + 0.14, ly + 0.14, 0.11))
    chassis += k.box(paint, 'frame', (lx - 0.09, ly - 0.09, 0.11), (lx + 0.09, ly + 0.09, 0.76))
    face = ly + s * 0.085
    chassis += k.box(paint, 'frame', (lx - 0.17, min(face, face + s * 0.04), 0.68), (lx + 0.17, max(face, face + s * 0.04), 0.98))
    for bx in (-0.11, 0.11):
        for bz in (0.74, 0.92):
            chassis += k.rod(paint, 'steel', [(lx + bx, face, bz), (lx + bx, face + s * 0.065, bz)], 0.028, n=6)
for x in (-6.6, -3.4, -0.4, 2.0, 3.35, 4.65, 6.55):
    chassis += k.box(paint, 'frame', (x - 0.06, -0.55, 0.8), (x + 0.06, 0.55, 0.98))
for ax in AXLES:
    chassis += k.rod(paint, 'dark', [(ax, -1.05, 0.45), (ax, 1.05, 0.45)], 0.075, n=8)
add('chassis', chassis)

wheels = []
for ax in AXLES:
    for s in (-1, 1):
        w = copy(wheel, 'w')
        if s > 0:
            w.data.transform(Matrix.Rotation(np.pi, 4, 'Z'))
        w.data.transform(Matrix.Translation((ax, s * 1.04, 0.445)))
        for v in w.data.vertices:
            v.co.z = max(v.co.z, 0.0)
        wheels.append(w)
bpy.data.objects.remove(wheel)

# --- ворота ---
doors = {}
for name, s in (('door_l', -1), ('door_r', 1)):
    a, b = sorted((s * HALF, s * 0.004))
    face = panel('leaf', [(END + 0.05, a, LOW), (END + 0.05, b, LOW), (END + 0.05, b, HIGH), (END + 0.05, a, HIGH)],
                 [wall_uv(-2.0 + a, LOW + 0.1), wall_uv(-2.0 + b, LOW + 0.1),
                  wall_uv(-2.0 + b, HIGH - 0.1), wall_uv(-2.0 + a, HIGH - 0.1)])
    fs = k.box(paint, 'wall', (END + 0.01, a, LOW), (END + 0.05, b, HIGH), skip=('+x',))
    for y, z0_, z1_ in ((a, LOW, HIGH), (b - 0.05, LOW, HIGH)):
        fs += k.box(paint, 'frame', (END + 0.045, y, z0_), (END + 0.062, y + 0.05, z1_), skip=('-x',))
    for z in (LOW, HIGH - 0.06):
        fs += k.box(paint, 'frame', (END + 0.045, a + 0.05, z), (END + 0.062, b - 0.05, z + 0.06), skip=('-x',))
    mid = (a + b) / 2
    for y in (mid - 0.27, mid + 0.27):
        fs += k.rod(paint, 'steel', [(END + 0.085, y, LOW + 0.04), (END + 0.085, y, HIGH - 0.04)], 0.028, n=8)
        for z in (LOW + 0.07, 2.2, 3.1, HIGH - 0.07):
            fs += k.box(paint, 'frame', (END + 0.05, y - 0.06, z - 0.045), (END + 0.12, y + 0.06, z + 0.045), skip=('-x',))
    # ручка на 1,6 м: от внутренней штанги к середине ворот
    yr = mid - s * 0.27
    fs += k.box(paint, 'dark', (END + 0.05, yr - 0.07, 1.53), (END + 0.13, yr + 0.07, 1.67), skip=('-x',))
    fs += k.rod(paint, 'steel', [(END + 0.13, yr, 1.6), (END + 0.13, yr + s * 0.36, 1.6)], 0.024, n=8)
    for z in (1.35, 2.5, 3.65):
        fs += k.box(paint, 'frame', (END + 0.045, s * HALF - 0.07, z - 0.09), (END + 0.095, s * HALF + 0.015, z + 0.09))
    leaf = k.mesh(name, fs, paint.mat)
    leaf.data.uv_layers[0].name = uvname
    doors[name] = (k.join([leaf, face], name), s)

body = k.join([body] + parts + extra + wheels, 'Body')
for name, (o, s) in doors.items():
    o.name = name
    k.pivot(o, Vector((END + 0.06, s * HALF, LOW)))
k.save(out)

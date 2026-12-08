# Разбор станка из Tripo: крюк отдельно, цепь заново звеньями, пропорции, точки каталога, анимация тали.
# Запуск: art/source/lib/brun.sh art/concept/tripo/assembly_rig_1/split_rig.py [папка_кадров]
import bpy, bmesh, math, os, sys, colorsys
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv and sys.argv[-1] != '--' else None
NAME = 'assembly_rig_1'

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'model_meshopt.glb'))
sc = bpy.context.scene
bpy.context.view_layer.update()
src = [o for o in sc.objects if o.type == 'MESH'][0]
mw = src.matrix_world.copy()
src.parent = None
src.data.transform(mw)
src.matrix_world = Matrix()
for o in list(sc.objects):
    if o != src:
        bpy.data.objects.remove(o)

# --- 1. разрез: всё, что висит под талью, снимается с основной сетки (в исходных единицах Tripo)
AX, AY = -0.087, 0.002           # ось цепи
CUT_TOP, HOOK_TOP, CUT_BOT = 0.232, 0.088, -0.05


def hanging(co):
    return math.hypot(co.x - AX, co.y - AY) < 0.062 and CUT_BOT < co.z < CUT_TOP


bm = bmesh.new()
bm.from_mesh(src.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)


# ровные срезы: грани вокруг оси цепи режутся плоскостями, чтобы не оставалось зубцов
for z in (CUT_TOP, HOOK_TOP):
    faces = [f for f in bm.faces
             if math.hypot(f.calc_center_median().x - AX, f.calc_center_median().y - AY) < 0.075
             and abs(f.calc_center_median().z - z) < 0.05]
    geom = list({e for f in faces for e in f.edges}) + faces + list({v for f in faces for v in f.verts})
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-6)


def drop_crumbs(b, min_faces=40):
    """Убирает мелкие отколовшиеся островки."""
    seen, crumbs = set(), []
    for f in b.faces:
        if f in seen:
            continue
        isl, st = [], [f]
        seen.add(f)
        while st:
            x = st.pop()
            isl.append(x)
            for e in x.edges:
                for y in e.link_faces:
                    if y not in seen:
                        seen.add(y)
                        st.append(y)
        if len(isl) < min_faces:
            crumbs += isl
    bmesh.ops.delete(b, geom=crumbs, context='FACES')


def take(keep):
    b = bm.copy()
    bmesh.ops.delete(b, geom=[f for f in b.faces if not keep(f.calc_center_median())], context='FACES')
    drop_crumbs(b)
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
    return b


base_bm = take(lambda c: not hanging(c))
hook_bm = take(lambda c: hanging(c) and c.z < HOOK_TOP)
print('CUT base', len(base_bm.faces), 'hook', len(hook_bm.faces), 'all', len(bm.faces))

# --- 2. пропорции: 5,5 x 3,9 x 3,5 м, фасад (стол) на -Y, начало координат на земле
ZMIN = min(v.co.z for v in bm.verts)
Z_SRC = [0.0, 0.086, 0.288, 0.416, 0.640, 0.800]     # низ, верх настила, столешница, крышка ящика, низ тали, верх
Z_DST = [0.0, 0.25, 1.15, 1.70, 2.78, 3.50]
KL, KD = 5.5 / 1.0, 3.9 / 0.68


def remap(co):
    z = float(np.interp(co.z - ZMIN, Z_SRC, Z_DST))
    return Vector((co.y * KL, -co.x * KD, z))          # поворот на 90 градусов: фасад (стол) был на +X


for b in (base_bm, hook_bm):
    for v in b.verts:
        v.co = remap(v.co)
    b.normal_update()

mat = src.data.materials[0]

# --- 3. цвет дерева: рыжий приглушается
img = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
w, h = img.size
px = np.empty(w * h * 4, dtype=np.float32)
img.pixels.foreach_get(px)
a = px.reshape(-1, 4)
r, g, b_ = a[:, 0], a[:, 1], a[:, 2]
mx, mn = np.maximum(np.maximum(r, g), b_), np.minimum(np.minimum(r, g), b_)
d = np.maximum(mx - mn, 1e-6)
hue = np.where(mx == r, ((g - b_) / d) % 6, 9) * 60
wood = (hue > 14) & (hue < 36) & (mx > 0.3) & ((mx - mn) / np.maximum(mx, 1e-6) > 0.3)
lum = (0.3 * r + 0.6 * g + 0.1 * b_)
for i in range(3):
    a[wood, i] = (a[wood, i] * 0.78 + lum[wood] * 0.22) * 0.95
img.pixels.foreach_set(px)
img.pack()


def mesh_obj(name, b, parent=None, origin=None, material=mat):
    origin = origin or Vector()
    for v in b.verts:
        v.co -= origin
    me = bpy.data.meshes.new(name)
    b.to_mesh(me)
    me.materials.clear()
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    if parent:
        o.parent = parent
        o.location = origin - parent.matrix_world.translation
    else:
        o.location = origin
    bpy.context.view_layer.update()
    return o


def empty(name, pos, parent):
    o = bpy.data.objects.new(f'{NAME}.{name}', None)
    sc.collection.objects.link(o)
    o.empty_display_size = 0.15
    o.parent = parent
    o.location = Vector(pos) - parent.matrix_world.translation
    bpy.context.view_layer.update()
    return o


root = bpy.data.objects.new(NAME, None)
sc.collection.objects.link(root)
bpy.data.objects.remove(src)
base = mesh_obj(f'{NAME}.base', base_bm, root)

# ось цепи в метрах
top = remap(Vector((AX, AY, CUT_TOP)))
hook_eye = remap(Vector((AX, AY, HOOK_TOP)))
hoist = empty('hoist', top + Vector((0, 0, 0.2)), base)
chain = empty('chain', top, hoist)

# --- 4. звенья цепи
cm = bpy.data.materials.new('RigChain')
cm.use_nodes = True
bsdf = cm.node_tree.nodes['Principled BSDF']
bsdf.inputs['Base Color'].default_value = (0.075, 0.058, 0.050, 1)
bsdf.inputs['Roughness'].default_value = 0.6
bsdf.inputs['Metallic'].default_value = 0.0

LH, LW, WIRE = 0.28, 0.18, 0.036
PITCH = LH - 2 * WIRE - 0.012


def link_bm(turn):
    """Овальное звено: стадион в плоскости XZ, сечение 6 граней, 12 точек по контуру."""
    b = bmesh.new()
    R = LW / 2 - WIRE
    S = LH / 2 - WIRE - R
    path = []
    for k in range(6):
        t = math.pi * k / 5
        path.append((Vector((R * math.cos(t), 0, S + R * math.sin(t))), Vector((math.cos(t), 0, math.sin(t)))))
    for k in range(6):
        t = math.pi + math.pi * k / 5
        path.append((Vector((R * math.cos(t), 0, -S + R * math.sin(t))), Vector((math.cos(t), 0, math.sin(t)))))
    rings = []
    for p, n in path:
        rings.append([b.verts.new(p + n * (WIRE * math.cos(2 * math.pi * j / 6)) + Vector((0, WIRE * math.sin(2 * math.pi * j / 6), 0)))
                      for j in range(6)])
    for i in range(len(rings)):
        a_, c_ = rings[i], rings[(i + 1) % len(rings)]
        for j in range(6):
            b.faces.new((a_[j], a_[(j + 1) % 6], c_[(j + 1) % 6], c_[j]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.rotate(b, verts=b.verts, matrix=Matrix.Rotation(turn, 3, 'Z'))
    return b


UP, DOWN = 0.40, 0.60                        # ход крюка от позы покоя, м
rest_len = top.z - hook_eye.z
n_vis = max(2, round(rest_len / PITCH))
pitch = rest_len / n_vis
n_extra = math.ceil(DOWN / pitch) + 1        # звенья, спрятанные в тали, выходят при опускании
links = []
for i in range(-n_extra, n_vis):             # i<0 — внутри тали
    z = top.z - (i + 0.5) * pitch
    lo = mesh_obj(f'{NAME}.link_{i + n_extra:02d}', link_bm(math.pi / 4 + (math.pi / 2) * (i % 2)), chain,
                  Vector((0, 0, 0)), cm)
    lo.location = Vector((0, 0, z - top.z))
    links.append(lo)
bpy.context.view_layer.update()
hook = mesh_obj(f'{NAME}.hook', hook_bm, chain, hook_eye.copy())

# --- 5. точки по каталогу
empty('core_socket', (1.35, -1.18, 1.30), base)
empty('slot_1', (top.x, top.y, 0.25), base)
empty('fx_weld', (top.x, top.y, 1.45), base)
empty('use', (2.30, -2.40, 0.0), base)
empty('bubble', (top.x, top.y, 4.20), base)
empty('ready', (top.x, top.y - 0.75, 3.20), base)

# --- 6. анимация «идёт работа»: крюк вниз, пауза, вверх, обратно в покой
FPS = 12
sc.render.fps = FPS
KEYS = [(0, 0.0), (18, -DOWN), (26, -DOWN), (48, UP), (56, UP), (68, 0.0)]
sc.frame_start, sc.frame_end = 0, KEYS[-1][0]


def offset(f):
    fr, val = zip(*KEYS)
    return float(np.interp(f, fr, val))


rest_z = {o.name: o.location.z for o in links + [hook]}
for f in range(sc.frame_start, sc.frame_end + 1):
    dz = offset(f)
    for o in links:
        z = rest_z[o.name] + dz
        o.location.z = z
        o.scale = (1, 1, 1) if z < pitch * 0.25 else (0.001, 0.001, 0.001)   # ушло в таль
        o.keyframe_insert('location', frame=f)
        o.keyframe_insert('scale', frame=f)
    hook.location.z = rest_z[hook.name] + dz
    hook.keyframe_insert('location', frame=f)
sc.frame_set(0)
sc.name = 'work'          # имя клипа в glb

tris = sum(len(p.vertices) - 2 for o in sc.objects if o.type == 'MESH' for p in o.data.polygons)
vis = sum(len(p.vertices) - 2 for o in sc.objects if o.type == 'MESH' and o.scale.x > 0.5 for p in o.data.polygons)
print('TRIS', tris, 'visible', vis, 'links', len(links), 'hook_eye_z', round(hook_eye.z, 2), 'top_z', round(top.z, 2))

bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f'{NAME}_parts.glb'), export_format='GLB',
                          export_animations=True, export_animation_mode='SCENE', export_anim_scene_split_object=False,
                          export_image_format='AUTO',
                          export_yup=True)

# --- 7. кадры для проверки
if SHOTS:
    cam = bpy.data.cameras.new('c')
    cam.type = 'ORTHO'
    cam.ortho_scale = 7.2
    co = bpy.data.objects.new('c', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    sun = bpy.data.lights.new('s', 'SUN')
    sun.energy = 2.6
    sun.angle = math.radians(10)
    so = bpy.data.objects.new('s', sun)
    sc.collection.objects.link(so)
    world = bpy.data.worlds.new('w')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.55, 0.58, 0.65, 1)
    bg.inputs[1].default_value = 0.8
    sc.render.engine = 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'Standard'
    sc.render.film_transparent = True
    az, el = math.radians(30), math.radians(38)
    v = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    co.location = Vector((0, 0, 1.6)) + v * 20
    co.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()
    so.rotation_euler = (math.radians(48), 0, az - math.radians(30))
    sc.render.resolution_x = sc.render.resolution_y = 640
    for f in range(0, sc.frame_end + 1, 4):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(SHOTS, f'anim_{f:03d}.png')
        bpy.ops.render.render(write_still=True)

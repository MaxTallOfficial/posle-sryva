# Экспорт косилки в игру: запекание текстур и выгрузка в glTF (.glb).
#
# Запуск (после build_style_test.py, который сохраняет style-test.blend):
#   Blender -b art/source/style-test/style-test.blend --python art/source/style-test/export_mower.py
#
# Что делает:
#  1. копирует все детали косилки (с применёнными модификаторами) на те же места —
#     процедурные материалы считают узор в координатах объекта, поэтому печём по деталям;
#  2. делает общую развёртку на все детали и печёт в один атлас 1024:
#     цвет с износом (из входа Color тун-шейдера), контактное затенение, рельеф (карта нормалей),
#     свечение (лицо-экран и световое кольцо);
#  3. собирает две сетки — корпус и голову (голова поворачивается в игре) — с одним материалом;
#  4. выгружает art/export/mower.glb.
import bpy
import math
import os
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT_GLB = os.path.join(ROOT, 'art', 'export', 'mower.glb')
PREVIEW = os.environ.get('BAKE_PREVIEW_DIR')  # куда положить запечённые карты для проверки (необязательно)
SIZE = 1024
AO_MIX = 0.5          # как P_ao днём в тест-шейдере
AO_DIST = 0.3
EMIT_STRENGTH = 3.0   # сила свечения в игре (в тесте лицо 3.0, кольцо 2.2)

sc = bpy.context.scene
vl = bpy.context.view_layer
mower = bpy.data.objects['Mower']
head = bpy.data.objects['HeadPivot']


def descendants(o):
    for c in o.children:
        yield c
        yield from descendants(c)


parts = [o for o in descendants(mower) if o.type == 'MESH' and not o.hide_render]
head_set = set(descendants(head))
print('PARTS', len(parts))

# ---------- 1. копии деталей ----------
for o in bpy.data.objects:
    o.hide_render = True          # ничто, кроме копий, не участвует в запекании (затенение — только своё)
dg = bpy.context.evaluated_depsgraph_get()
bake_coll = bpy.data.collections.new('Bake')
sc.collection.children.link(bake_coll)
copies = []
for o in parts:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    c = bpy.data.objects.new(o.name + '_bake', me)
    bake_coll.objects.link(c)
    c.matrix_world = o.matrix_world.copy()
    c.hide_render = False
    c['is_head'] = o in head_set
    c['loose'] = o.pass_index == 0   # кусочки травы на земле: без контура, как в тесте
    copies.append(c)

# ---------- 2. общая развёртка ----------
for c in copies:
    me = c.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    uv = me.uv_layers.new(name='UVMap')
    me.uv_layers.active = uv
    uv.active_render = True

bpy.ops.object.select_all(action='DESELECT')
for c in copies:
    c.select_set(True)
vl.objects.active = copies[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, area_weight=0.0,
                         correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(rotate=True, margin=0.006)
bpy.ops.object.mode_set(mode='OBJECT')

# ---------- 3. запекание ----------
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 64
sc.render.bake.margin = 8
sc.render.bake.use_clear = True
if sc.world is None:
    sc.world = bpy.data.worlds.new('World')
sc.world.light_settings.distance = AO_DIST


def new_img(name, noncolor=False):
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=False, float_buffer=noncolor)
    img.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'
    return img


mats = []
for c in copies:
    for m in c.data.materials:
        if m and m not in mats:
            mats.append(m)
print('MATERIALS', [m.name for m in mats])


def toon_node(m):
    for n in m.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeGroup' and n.node_tree and n.node_tree.name.startswith('Toon'):
            return n
    return None


def feed(nt, src_input, dst_input):
    """Подать в dst то же, что приходит в src (связь или значение)."""
    if src_input.is_linked:
        nt.links.new(src_input.links[0].from_socket, dst_input)
    else:
        v = src_input.default_value
        try:
            dst_input.default_value = v
        except TypeError:
            dst_input.default_value = (v, v, v, 1.0)


def rewire(kind, target):
    """kind: color | emit | normal — что подаём на выход материала для запекания."""
    for m in mats:
        nt = m.node_tree
        out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
        g = toon_node(m)
        for n in [n for n in nt.nodes if n.name.startswith('BAKE_')]:
            nt.nodes.remove(n)
        if kind == 'normal':
            sh = nt.nodes.new('ShaderNodeBsdfDiffuse')
            if g is not None and g.inputs['Normal'].is_linked:
                nt.links.new(g.inputs['Normal'].links[0].from_socket, sh.inputs['Normal'])
        else:
            sh = nt.nodes.new('ShaderNodeEmission')
            if g is None:
                sh.inputs['Color'].default_value = (0.5, 0.5, 0.5, 1)
            elif kind == 'color':
                feed(nt, g.inputs['Color'], sh.inputs['Color'])
            else:  # emit: цвет свечения × маска «горит»
                feed(nt, g.inputs['Emit'], sh.inputs['Color'])
                if g.inputs['EmitStrength'].is_linked:
                    lit = nt.nodes.new('ShaderNodeMath')
                    lit.name = 'BAKE_lit'
                    lit.operation = 'GREATER_THAN'
                    lit.inputs[1].default_value = 0.05
                    nt.links.new(g.inputs['EmitStrength'].links[0].from_socket, lit.inputs[0])
                    nt.links.new(lit.outputs[0], sh.inputs['Strength'])
                else:
                    sh.inputs['Strength'].default_value = 1.0 if g.inputs['EmitStrength'].default_value > 0.05 else 0.0
        sh.name = 'BAKE_shader'
        nt.links.new(sh.outputs[0], out.inputs['Surface'])
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.name = 'BAKE_target'
        tex.image = target
        for n in nt.nodes:
            n.select = False
        tex.select = True
        nt.nodes.active = tex


def bake(kind, bake_type, img, samples):
    rewire(kind, img)
    sc.cycles.samples = samples
    if bake_type == 'NORMAL':
        sc.render.bake.normal_space = 'TANGENT'
    bpy.ops.object.bake(type=bake_type)
    print('BAKED', kind, bake_type)


img_col = new_img('mower_albedo')
img_ao = new_img('mower_ao', noncolor=True)
img_nrm = new_img('mower_normal', noncolor=True)
img_emit = new_img('mower_emissive')
bake('color', 'EMIT', img_col, 1)
bake('emit', 'EMIT', img_emit, 1)
bake('normal', 'NORMAL', img_nrm, 4)
bake('color', 'AO', img_ao, 96)

# цвет × контактное затенение (как в тест-шейдере: mix(1, ao, 0.5))
col = np.array(img_col.pixels[:]).reshape(-1, 4)
ao = np.array(img_ao.pixels[:]).reshape(-1, 4)[:, :1]
col[:, :3] *= (1.0 - AO_MIX) + AO_MIX * ao
img_col.pixels = col.ravel().tolist()
img_col.update()

# карта нормалей — в 8 бит без цветового преобразования
nrm8 = new_img('mower_normal8')
nrm8.colorspace_settings.name = 'Non-Color'
nrm8.pixels = img_nrm.pixels[:]
nrm8.update()

if PREVIEW:
    os.makedirs(PREVIEW, exist_ok=True)
    for im, nm in ((img_col, 'albedo'), (img_ao, 'ao'), (nrm8, 'normal'), (img_emit, 'emissive')):
        im.filepath_raw = os.path.join(PREVIEW, 'mower_%s.png' % nm)
        im.file_format = 'PNG'
        im.save()

for im in (img_col, nrm8, img_emit):
    im.pack()

# ---------- 4. итоговый материал и сборка ----------
M = bpy.data.materials.new('Mower')
M.use_backface_culling = True
nt = M.node_tree
nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial')
bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
nt.links.new(bsdf.outputs[0], out.inputs['Surface'])
t_col = nt.nodes.new('ShaderNodeTexImage'); t_col.image = img_col
t_nrm = nt.nodes.new('ShaderNodeTexImage'); t_nrm.image = nrm8
t_emi = nt.nodes.new('ShaderNodeTexImage'); t_emi.image = img_emit
nmap = nt.nodes.new('ShaderNodeNormalMap')
nt.links.new(t_col.outputs['Color'], bsdf.inputs['Base Color'])
nt.links.new(t_nrm.outputs['Color'], nmap.inputs['Color'])
nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
nt.links.new(t_emi.outputs['Color'], bsdf.inputs['Emission Color'])
bsdf.inputs['Emission Strength'].default_value = EMIT_STRENGTH
bsdf.inputs['Roughness'].default_value = 0.6
bsdf.inputs['Metallic'].default_value = 0.0

# корень косилки без масштаба: модель выгружается уже в игровом размере (×1.45)
root_m = Matrix.Translation(mower.matrix_world.to_translation()) @ mower.matrix_world.to_quaternion().to_matrix().to_4x4()
head_m = head.matrix_world.copy()
head_rot = Matrix.Translation(head_m.to_translation()) @ head_m.to_quaternion().to_matrix().to_4x4()


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    vl.objects.active = objs[0]
    bpy.ops.object.join()
    j = vl.objects.active
    j.name = name
    j.data.name = name
    j.data.materials.clear()
    j.data.materials.append(M)
    for p in j.data.polygons:
        p.material_index = 0
    return j


body_parts = [c for c in copies if not c['is_head'] and not c['loose']]
head_parts = [c for c in copies if c['is_head']]
loose_parts = [c for c in copies if c['loose'] and not c['is_head']]
body = join(body_parts, 'Body')
headm = join(head_parts, 'Head')
loose = join(loose_parts, 'Loose') if loose_parts else None

exp = bpy.data.collections.new('Export')
sc.collection.children.link(exp)
mower.name, head.name = 'Mower_src', 'HeadPivot_src'   # чтобы новые узлы получили чистые имена
e_root = bpy.data.objects.new('Mower', None)
e_head = bpy.data.objects.new('HeadPivot', None)
for o in (e_root, e_head):
    exp.objects.link(o)
e_head.parent = e_root
e_head.matrix_parent_inverse = Matrix.Identity(4)
e_head.matrix_basis = root_m.inverted() @ head_rot   # шарнир шеи в координатах косилки


def bake_into(ob, frame_world, parent):
    ob.data.transform(frame_world.inverted() @ ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    exp.objects.link(ob)
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)


bake_into(body, root_m, e_root)
bake_into(headm, head_rot, e_head)
if loose:
    bake_into(loose, root_m, e_root)
e_root.matrix_world = Matrix.Identity(4)
print('TRIS body', sum(len(p.vertices) - 2 for p in body.data.polygons),
      'head', sum(len(p.vertices) - 2 for p in headm.data.polygons))

bpy.ops.object.select_all(action='DESELECT')
for o in [e_root, e_head, body, headm] + ([loose] if loose else []):
    o.hide_render = False
    o.hide_set(False)
    o.select_set(True)
os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True,
                          export_yup=True, export_apply=False,
                          export_materials='EXPORT', export_image_format='AUTO')
print('EXPORTED', OUT_GLB, os.path.getsize(OUT_GLB))

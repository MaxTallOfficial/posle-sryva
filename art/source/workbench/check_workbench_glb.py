# Проверка выгрузки: открыть workbench_<N>.blend (сцена превью), спрятать процедурную модель, загрузить
# art/export/workbench_<N>.glb (и toolbox_old.glb) и отрендерить их тем же тун-шейдером с запечёнными картами —
# так видно, совпадает ли запечённое с рендером Blender.
#
# Запуск (после export_workbench.py):
#   "$B" -b art/source/workbench/workbench_1.blend --python art/source/workbench/check_workbench_glb.py --python-exit-code 1
import bpy, sys, os, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, preview as P

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BLEND = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
OUT = os.path.join(os.environ.get('WB_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/workbench'),
                   'state' + BLEND[-1])
sc = bpy.context.scene
P.ST['cam'] = bpy.data.objects['Cam']
P.ST['sun'] = bpy.data.lights['Sun']
P.ST['bg'] = sc.world.node_tree.nodes['Background']
P.ST['night_lights'] = [(bpy.data.lights['Lantern'], 0.0, 450.0), (bpy.data.lights['Aura'], 0.0, 55.0)]

tb_src = [o for o in bpy.data.objects if o.get('model_root') == 'tb'][0]
TB_M = tb_src.matrix_world.copy()
for o in bpy.data.objects:
    if o.type == 'MESH' and o.get('model') in ('wb', 'tb'):
        o.hide_render = True
coll = bpy.data.collections.get('Outlined')


def load(path, idx, place=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    print('IMPORTED', os.path.basename(path), sorted(o.name for o in new))
    for o in new:
        if o.type == 'MESH':
            o.pass_index = idx
            if not o.name.startswith('Details'):
                coll.objects.link(o)
    for m in list({s.material for o in new if o.type == 'MESH' for s in o.material_slots}):
        nt = m.node_tree
        b = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
        out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
        g = nt.nodes.new('ShaderNodeGroup')
        g.node_tree = toon.get_toon()
        for k in ('Raster', 'Gloss', 'Rim', 'EmitStrength'):
            g.inputs[k].default_value = 0.0
        bc = b.inputs['Base Color']
        if bc.is_linked:
            nt.links.new(bc.links[0].from_socket, g.inputs['Color'])
        if b.inputs['Normal'].is_linked:
            nt.links.new(b.inputs['Normal'].links[0].from_socket, g.inputs['Normal'])
        nt.links.new(g.outputs['Shader'], out.inputs['Surface'])
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        for i in (1, 2, 3):
            cm = nt.nodes.new('ShaderNodeMath'); cm.operation = 'COMPARE'
            nt.links.new(oi.outputs['Object Index'], cm.inputs[0]); cm.inputs[1].default_value = i
            cm.inputs[2].default_value = 0.1
            ao_ = nt.nodes.new('ShaderNodeOutputAOV'); ao_.aov_name = 'm%d' % i
            nt.links.new(cm.outputs[0], ao_.inputs['Value'])
    roots = [o for o in new if o.parent is None]
    if place is not None:
        for r in roots:
            r.matrix_world = place @ r.matrix_world
    return new


load(os.path.join(ROOT_DIR, 'art', 'export', BLEND + '.glb'), 1)
tb_new = load(os.path.join(ROOT_DIR, 'art', 'export', 'toolbox_old.glb'), 3, TB_M)
tb_lid = [o for o in tb_new if o.name.split('.')[0] == 'lid'][0]
P.set_mode(False)
P.frame(3.8, Vector((0.30, -0.25, 0.95)))
P.render(os.path.join(OUT, 'glb_01_closeup_day.png'))
P.frame(8.0, Vector((0.45, -0.05, 0.85)))
P.render(os.path.join(OUT, 'glb_03_8m_day.png'))
P.set_mode(True)
P.render(os.path.join(OUT, 'glb_04_8m_night.png'))
P.set_mode(False)
P.frame(1.9, TB_M.translation + Vector((0, 0, 0.22)))
P.render(os.path.join(OUT, 'glb_15_toolbox.png'))
# крышка по договору: поворот вокруг локальной X на −108° — внутренность из запечённого затенения
from mathutils import Quaternion
tb_lid.rotation_mode = 'QUATERNION'
tb_lid.rotation_quaternion = tb_lid.rotation_quaternion @ Quaternion((1, 0, 0), math.radians(-108))
bpy.context.view_layer.update()
P.render(os.path.join(OUT, 'glb_16_toolbox_open.png'))
P.frame(8.0, Vector((0.45, -0.05, 0.85)))
P.set_mode(True)
P.render(os.path.join(OUT, 'glb_04b_8m_night_open.png'))
P.set_mode(False)

# ур. 1: самодельные топор и кирка, положенные по договору на out_top и out_top_2 (центр рамки предмета — на точку,
# подъём на полтолщины по X предмета); проверка, что ни стружка, ни тиски их не протыкают
if BLEND.endswith('_1'):
    tb_lid.rotation_quaternion = Quaternion((1, 0, 0, 0))
    from mathutils import Matrix
    def place_item(pt, fn):
        path = os.path.join(ROOT_DIR, 'art', 'export', fn)
        if not os.path.exists(path):
            print('NO ITEM', fn)
            return []
        new = load(path, 2)
        root = [o for o in new if o.parent is None][0]
        root.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        inv = root.matrix_world.inverted()
        vs = [inv @ o.matrix_world @ v.co for o in new if o.type == 'MESH' for v in o.data.vertices]
        lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        c = (lo + hi) / 2
        off = Vector((-c.x + (hi.x - lo.x) / 2, -c.y, -c.z))
        emp = [o for o in bpy.data.objects if o.name.split('.')[0] == pt and o.type == 'EMPTY'][0]
        root.matrix_world = emp.matrix_world @ Matrix.Translation(off)
        bpy.context.view_layer.update()
        ws = [o.matrix_world @ v.co for o in new if o.type == 'MESH' for v in o.data.vertices]
        print('ITEM', fn, 'at', pt, 'size (x,y,z item, Blender) %.3f %.3f %.3f' % tuple(hi - lo),
              '| world x %.3f…%.3f  y %.3f…%.3f  z %.3f…%.3f' % (min(v.x for v in ws), max(v.x for v in ws),
                                                          min(v.y for v in ws), max(v.y for v in ws),
                                                          min(v.z for v in ws), max(v.z for v in ws)))
        return new

    # лопата одна в out_top: полотно (рабочий конец, справа) не должно уходить под тиски
    shovel = place_item('out_top', 'tool_shovel_wood.glb')
    P.set_mode(False)
    P.frame(2.6, Vector((0.10, -0.12, 0.92)))
    P.render(os.path.join(OUT, 'glb_22_shovel_closeup.png'))
    for o in shovel:
        bpy.data.objects.remove(o, do_unlink=True)
    for pt, fn in (('out_top', 'tool_axe_stone.glb'), ('out_top_2', 'tool_pick_stone.glb')):
        place_item(pt, fn)
    P.frame(2.6, Vector((-0.30, -0.12, 0.92)))
    P.render(os.path.join(OUT, 'glb_20_items_closeup.png'))
    P.frame(20.0, (0.6, 0.3, 0))
    p20 = os.path.join(OUT, 'glb_21_items_20m.png')
    P.render(p20)
    pts = [Vector((x, y, z)) for x in (-1.7, 3.0) for y in (-1.3, 1.3) for z in (0.0, 2.7)]
    px = [P.to_pixels(q) for q in pts]
    box = (max(0, min(q[0] for q in px) - 20), max(0, min(q[1] for q in px) - 20),
           min(1920, max(q[0] for q in px) + 20), min(1080, max(q[1] for q in px) + 20))
    P.crop(p20, os.path.join(OUT, 'glb_21_items_20m_crop_x3.png'), box, 3)
print('CHECK DONE')

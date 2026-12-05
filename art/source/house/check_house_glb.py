# Проверка выгрузки дома: открыть house_<N>.blend (сцена превью), спрятать процедурную модель, загрузить
# art/export/house_<N>.glb и отрендерить его тем же тун-шейдером с запечёнными картами — видно, совпадает ли
# запечённое с рендером Blender (кадры glb_*.png рядом с обычными, в HOUSE_RENDERS/state<N>).
#
# Запуск (после export_house.py):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/house/house_1.blend --python art/source/house/check_house_glb.py --python-exit-code 1
import bpy, sys, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, preview as P

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BLEND = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
LIVED = BLEND.endswith('1')
OUT = os.path.join(os.environ.get('HOUSE_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/house'),
                   'state' + BLEND[-1])
sc = bpy.context.scene
P.ST['cam'] = bpy.data.objects['Cam']
P.ST['sun'] = bpy.data.lights['Sun']
P.ST['bg'] = sc.world.node_tree.nodes['Background']
P.ST['night_lights'] = [(bpy.data.lights['Lantern'], 0.0, 450.0), (bpy.data.lights['Aura'], 0.0, 55.0)]
for o in bpy.data.objects:
    if o.type == 'MESH' and o.get('model') == 'house':
        o.hide_render = True
coll = bpy.data.collections.get('Outlined')
EMITS = []


def load(path, idx):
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
        else:
            g.inputs['Color'].default_value = bc.default_value
        if b.inputs['Normal'].is_linked:
            nt.links.new(b.inputs['Normal'].links[0].from_socket, g.inputs['Normal'])
        ec = b.inputs['Emission Color']
        if ec.is_linked:
            nt.links.new(ec.links[0].from_socket, g.inputs['Emit'])
            EMITS.append((m.name, g, b.inputs['Emission Strength'].default_value))
        nt.links.new(g.outputs['Shader'], out.inputs['Surface'])
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        for i in (1, 2, 3):
            cm = nt.nodes.new('ShaderNodeMath'); cm.operation = 'COMPARE'
            nt.links.new(oi.outputs['Object Index'], cm.inputs[0]); cm.inputs[1].default_value = i
            cm.inputs[2].default_value = 0.1
            ao_ = nt.nodes.new('ShaderNodeOutputAOV'); ao_.aov_name = 'm%d' % i
            nt.links.new(cm.outputs[0], ao_.inputs['Value'])
    return new


def mode(night):
    P.set_mode(night)
    for name, g, s in EMITS:
        # лампа мачты горит всегда, окна — только ночью (так будет решать игра)
        g.inputs['EmitStrength'].default_value = s if (name.startswith('HouseMastLight') or night) else 0.0


load(os.path.join(ROOT_DIR, 'art', 'export', BLEND + '.glb'), 1)
YS = -1.85
for night, nm, w, t in ((False, 'glb_01_closeup_day', 3.8, (0.35, YS - 1.0, 1.15)),
                        (False, 'glb_03_8m_day', 8.0, (0.0, YS - 0.4, 1.3)),
                        (True, 'glb_04_8m_night', 8.0, (0.0, YS - 0.4, 1.3)),
                        (False, 'glb_05_20m_day', 20.0, (0.0, 0.3, 2.2)),
                        (True, 'glb_06_20m_night', 20.0, (0.0, 0.3, 2.2)),
                        (False, 'glb_02_mast_day', 2.6, (2.2, 0.375, 6.65))):
    mode(night)
    P.frame(w, Vector(t))
    P.render(os.path.join(OUT, nm + '.png'))
print('CHECK DONE')

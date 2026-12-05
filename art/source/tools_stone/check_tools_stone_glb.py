# Проверка выгрузки трёх инструментов: открыть tools_stone.blend (сцена превью: топор в руках болванки,
# кирка и лопата лежат на траве), спрятать процедурные модели, загрузить контейнер art/export/tools_hero.glb один
# раз тем же тун-шейдером с запечёнными картами, взять корни инструментов по именам (tool_axe_stone …) и поставить
# их на места процедурных. Каждый кадр — пара «Blender | .glb» одной картинкой.
#
# Запуск (после export_tools_stone.py, из корня репозитория):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/tools_stone/tools_stone.blend --python art/source/tools_stone/check_tools_stone_glb.py --python-exit-code 1
#
# Кадры: <scratchpad>/tools_stone/glb/glb_01_close_ground, glb_02_axe_hands, glb_03_3.8m_day, glb_04_8m_day,
#        glb_05_8m_night (каждый — пара слева Blender, справа .glb).
import bpy, sys, os, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, preview as P

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(os.environ.get('TS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/tools_stone'),
                   'glb')
os.makedirs(OUT, exist_ok=True)
NAMES = {'axe': 'tool_axe_stone', 'pick': 'tool_pick_stone', 'shovel': 'tool_shovel_wood'}
sc = bpy.context.scene
P.ST['cam'] = bpy.data.objects['Cam']
P.ST['sun'] = bpy.data.lights['Sun']
P.ST['bg'] = sc.world.node_tree.nodes['Background']
P.ST['night_lights'] = [(bpy.data.lights['Lantern'], 0.0, 450.0), (bpy.data.lights['Aura'], 0.0, 55.0)]
coll = bpy.data.collections.get('Outlined')

proc = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('model') in NAMES]
roots = {o['model_root']: o for o in bpy.data.objects if o.get('model_root') in NAMES}


def load(path, place):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    print('IMPORTED', os.path.basename(path), sorted(o.name for o in new))
    for o in new:
        if o.type == 'MESH':
            o.pass_index = 1
            coll.objects.link(o)
    for m in list({s.material for o in new if o.type == 'MESH' for s in o.material_slots}):
        if m.get('toon_done'):
            continue
        m['toon_done'] = 1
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
    return new


# оси .glb = ITEM_R · оси сборки → на место процедурного корня M ставим корень из .glb с матрицей M · ITEM_R⁻¹
ITEM_R = Matrix.Rotation(math.pi, 4, 'Y')
imported = load(os.path.join(ROOT_DIR, 'art', 'export', 'tools_hero.glb'), None)
by_name = {o.name: o for o in imported}
for t, nm in NAMES.items():
    r = by_name[nm]                                   # корень инструмента — по имени
    kids = [o for o in imported if o.parent is r]
    assert kids and all(o.name.startswith(nm + '.') for o in kids), (nm, [o.name for o in kids])
    r.matrix_world = roots[t].matrix_world @ ITEM_R.inverted()
    print('ROOT', nm, len(kids), 'children')
imp_mesh = [o for o in imported if o.type == 'MESH']


def show(which):
    for o in proc:
        o.hide_render = which != 'proc'
    for o in imp_mesh:
        o.hide_render = which != 'glb'


def pair(name, width, target, night=False):
    P.set_mode(night)
    P.frame(width, Vector(target))
    # первый кадр после смены света EEVEE иногда освещает землю иначе — греем сцену пробным кадром
    P.render(os.path.join(OUT, '_warm.png'))
    os.remove(os.path.join(OUT, '_warm.png'))
    paths = []
    for which in ('proc', 'glb'):
        show(which)
        p = os.path.join(OUT, '_%s_%s.png' % (name, which))
        P.render(p)
        paths.append(p)
    P.montage(paths, 2, os.path.join(OUT, name + '.png'))
    for p in paths:
        os.remove(p)
    print('PAIR', os.path.join(OUT, name + '.png'))


ax = roots['axe'].matrix_world.to_translation()
pair('glb_01_close_ground', 1.9, (1.45, 0.42, 0.02))
pair('glb_02_axe_hands', 1.5, (ax.x, ax.y, ax.z + 0.05))
pair('glb_03_3.8m_day', 3.8, (0.7, 0.15, 0.6))
pair('glb_04_8m_day', 8.0, (0.7, 0.15, 0.5))
pair('glb_05_8m_night', 8.0, (0.7, 0.15, 0.5), night=True)
print('CHECK DONE')

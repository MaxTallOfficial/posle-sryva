"""Эталон «обычная батарея» (bat_lead) без ремешка, лёгкий — для вещей, на которых батарея стоит с снятым ремешком
(болгарка tool_cutter_1, фонарь tool_lantern и дальше по правилу «одинаковые вещи одинаковы»).

Геометрия — та же чистая батарея, что в battery_stack_build.py (корпус, крышка с фаской, две площадки, две медные
клеммы; замеры с bat_lead.glb), но без ремешка: ~110 треугольников. Цвет запечён с самой модели эталона (Cycles,
selected → active), текстура 512 px. Единицы — эталона: ширина 0,225 м, глубина 0,088 м, верх крышки 0,1725 м,
верх клемм 0,1925 м, низ по центру в начале координат, длинная сторона спереди (−Y).

Сборка (один раз): BAT_LEAD.glb — git show HEAD:art/concept/tripo/bat_lead/bat_lead.glb | git lfs smudge > /tmp/bat_lead.glb
  brun.sh bat_lead_low.py BAT_LEAD.glb   → art/source/tripo/bat_lead_low/bat_lead_low.glb (+ bat_lead_low.png)
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix

H = os.path.dirname(os.path.abspath(__file__)); D = H + '/bat_lead_low'; os.makedirs(D, exist_ok=True)
BAT = sys.argv[sys.argv.index('--') + 1:][0]
CASE = (0.1125, 0.044, 0.142); COVER_TOP = 0.1725; TERM_X = 0.082; TERM_TOP = 0.1925


def low_battery():
    B = bmesh.new()

    def rings(R):
        L = [[B.verts.new((sx * hx, sy * hy, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for hx, hy, z in R]
        for a_, b_ in zip(L, L[1:]):
            for k in range(4): B.faces.new((a_[k], a_[(k + 1) % 4], b_[(k + 1) % 4], b_[k]))
        B.faces.new(list(reversed(L[0]))); B.faces.new(L[-1])

    def at(dx, dy, R):
        n0 = set(B.verts); rings(R); bmesh.ops.translate(B, vec=(dx, dy, 0), verts=[v for v in B.verts if v not in n0])
    at(0, 0, [(0.1125, 0.044, 0.0), (0.1125, 0.044, 0.142)])                                     # корпус
    at(0, 0, [(0.1147, 0.045, 0.140), (0.1147, 0.045, 0.166), (0.109, 0.040, 0.1725)])           # крышка с фаской
    for sx in (-1, 1):
        at(sx * TERM_X, -0.003, [(0.0175, 0.018, 0.1715), (0.0175, 0.018, 0.1815)])            # площадка
        c = Vector((sx * TERM_X, -0.002, 0))
        lo_ = [B.verts.new(c + Vector((0.0125 * math.cos(k * math.pi / 4), 0.0125 * math.sin(k * math.pi / 4), 0.180))) for k in range(8)]
        hi_ = [B.verts.new(c + Vector((0.0115 * math.cos(k * math.pi / 4), 0.0115 * math.sin(k * math.pi / 4), TERM_TOP))) for k in range(8)]
        for k in range(8): B.faces.new((lo_[k], lo_[(k + 1) % 8], hi_[(k + 1) % 8], hi_[k]))
        B.faces.new(hi_)                                                                         # клемма
    bmesh.ops.recalc_face_normals(B, faces=B.faces)
    me = bpy.data.meshes.new('bat_lead_low'); B.to_mesh(me); B.free()
    o = bpy.data.objects.new('bat_lead_low', me); bpy.context.scene.collection.objects.link(o); return o


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=BAT)
    hi = [o for o in bpy.data.objects if o.type == 'MESH'][0]; hi.data.transform(hi.matrix_world); hi.matrix_world = Matrix()
    for o in list(bpy.data.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
    lo = low_battery()
    bpy.context.view_layer.objects.active = lo
    for o in bpy.data.objects: o.select_set(o == lo)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.03); bpy.ops.object.mode_set(mode='OBJECT')
    img = bpy.data.images.new('bat_lead_low', 512, 512); img.filepath_raw = D + '/bat_lead_low.png'; img.file_format = 'PNG'
    m = bpy.data.materials.new('bat_lead_low'); nt = m.node_tree; b = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.links.new(tn.outputs['Color'], b.inputs['Base Color']); nt.nodes.active = tn
    b.inputs['Metallic'].default_value = 0.0; b.inputs['Roughness'].default_value = 0.6
    lo.data.materials.append(m)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
    sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = 0.006; sc.render.bake.max_ray_distance = 0.03; sc.render.bake.margin = 6
    hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
    img.save(); bpy.data.objects.remove(hi)
    m.use_backface_culling = False
    print('BAT tris', sum(len(p.vertices) - 2 for p in lo.data.polygons))
    for o in bpy.data.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=D + '/bat_lead_low.glb', export_format='GLB', export_yup=True, export_image_format='AUTO')

# Запекание и выгрузка в игру (glTF .glb для Babylon.js).
# Порядок проверен на косилке:
#  1. копии деталей на своих местах (модификаторы применены) — процедурные узоры считаются в координатах,
#     поэтому печём детали как есть и соединяем уже после;
#  2. грани особых материалов (свечение, экран) — в отдельные копии, они в атлас не идут;
#  3. невидимые грани (днища, площадки под другими деталями) удаляются до развёртки;
#  4. общая развёртка: smart_project → average_islands_scale → вес плотности по детали → pack_islands;
#  5. запекание в один атлас: цвет с износом (EMIT из входа Color тун-шейдера), нормали (касательные),
#     затенение (AO), затем цвет × (0.5 + 0.5·AO);
#  6. сборка узлов с точками поворота и выгрузка.
import bpy, bmesh, math, os, json, struct
import numpy as np
from mathutils import Matrix, Vector, Quaternion


def descendants(o):
    for c in o.children:
        yield c
        yield from descendants(c)


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


# ---------- 1. копии ----------
def make_copies(objs, coll_name='Bake'):
    sc = bpy.context.scene
    for o in bpy.data.objects:
        o.hide_render = True
    dg = bpy.context.evaluated_depsgraph_get()
    coll = bpy.data.collections.new(coll_name)
    sc.collection.children.link(coll)
    copies = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        c = bpy.data.objects.new(o.name + '_bake', me)
        coll.objects.link(c)
        c.matrix_world = o.matrix_world.copy()
        c.hide_render = False
        for k in o.keys():
            c[k] = o[k]
        c['src'] = o.name
        copies.append(c)
    return copies


# ---------- 2. особые материалы — в отдельные копии ----------
def split_special(copies, key='export_as'):
    """Грани с материалом, у которого есть свойство key (например 'MowerLight'), уходят в отдельный объект."""
    out = []
    for c in copies:
        me = c.data
        special = {i for i, m in enumerate(me.materials) if m and m.get(key)}
        if not special:
            continue
        kinds = {me.materials[i][key] for i in special}
        for kind in kinds:
            idx = {i for i in special if me.materials[i][key] == kind}
            if all(p.material_index in idx for p in me.polygons):
                c[key] = kind
                continue
            nm = me.copy()
            bm = bmesh.new(); bm.from_mesh(nm)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in idx], context='FACES')
            bm.to_mesh(nm); bm.free()
            no = bpy.data.objects.new(c.name + '_' + kind, nm)
            for col in c.users_collection:
                col.objects.link(no)
            no.matrix_world = c.matrix_world.copy()
            for k in c.keys():
                no[k] = c[k]
            no[key] = kind
            out.append(no)
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in idx], context='FACES')
            bm.to_mesh(me); bm.free()
    return copies + out


# ---------- 3. невидимые грани ----------
def cull_hidden(c, down=-0.6):
    """Удалить грани 'cull' и (если у объекта нет keep_bottom) грани, смотрящие вниз (днища).
    shrink_down: днища не удалять, а пометить — им достанется мало места в атласе (детали отлетают и кувыркаются)."""
    me = c.data
    bm = bmesh.new(); bm.from_mesh(me)
    clay = bm.faces.layers.int.get('cull')
    dlay = bm.faces.layers.int.get('down') or bm.faces.layers.int.new('down')
    rot = c.matrix_world.to_3x3().inverted().transposed()
    dead = []
    for f in bm.faces:
        nz = (rot @ f.normal).normalized().z
        if clay and f[clay]:
            dead.append(f)
        elif nz < down:
            if c.get('keep_bottom'):
                continue
            if c.get('shrink_down'):
                f[dlay] = 1
            else:
                dead.append(f)
    n0 = len(bm.faces)
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(me); bm.free()
    return n0, len(me.polygons)


# ---------- 4. развёртка ----------
def _op_props(op, **kw):
    keys = op.get_rna_type().properties.keys()
    return {k: v for k, v in kw.items() if k in keys}


def unwrap_atlas(copies, margin=0.004, angle=60, shape='CONCAVE'):
    vl = bpy.context.view_layer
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
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    # вес плотности текселей по детали (лицо, дека — больше; резина, трубы, днища — меньше)
    for c in copies:
        w = float(c.get('uvw', 1.0))
        me = c.data
        uvl = me.uv_layers.active.data
        dl = me.attributes.get('down')
        down = [p for p in me.polygons if dl is not None and dl.data[p.index].value]
        dloops = {li for p in down for li in p.loop_indices}
        # днища сжимаются вместе, вокруг общего центра (иначе распадутся на сотни островков)
        cen = Vector((0, 0))
        for li in dloops:
            cen += uvl[li].uv
        if dloops:
            cen /= len(dloops)
        for i, l in enumerate(uvl):
            if i in dloops:
                l.uv = cen * w + (l.uv - cen) * (w * 0.2)
            elif w != 1.0:
                l.uv = l.uv * w
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(**_op_props(bpy.ops.uv.pack_islands, rotate=True, rotate_method='ANY', scale=True,
                                        margin_method='SCALED', margin=margin, shape_method=shape))
    bpy.ops.object.mode_set(mode='OBJECT')
    return uv_fill(copies)


def uv_fill(copies):
    tot = 0.0
    for c in copies:
        me = c.data
        uvl = me.uv_layers.active.data
        for p in me.polygons:
            li = list(p.loop_indices)
            a = uvl[li[0]].uv
            for i in range(1, len(li) - 1):
                b, d = uvl[li[i]].uv, uvl[li[i + 1]].uv
                tot += abs((b.x - a.x) * (d.y - a.y) - (d.x - a.x) * (b.y - a.y)) / 2
    return tot


def copy_uv_mirror(src, dst, axis=0):
    """Общая развёртка зеркальных деталей (левое и правое колесо): dst — зеркальная копия src по локальной оси
    axis. Каждой грани dst достаются UV совпадающей грани src (по зеркальному центру, затем по вершинам).
    Возвращает число граней, для которых пары не нашлось (0 — всё совпало)."""
    from mathutils.kdtree import KDTree
    ms, md = src.data, dst.data
    us = ms.uv_layers.active.data
    ud = (md.uv_layers.active or md.uv_layers.new(name='UVMap')).data
    flip = [1.0, 1.0, 1.0]
    flip[axis] = -1.0
    kd = KDTree(len(ms.polygons))
    for p in ms.polygons:
        kd.insert(p.center, p.index)
    kd.balance()
    miss = 0
    for p in md.polygons:
        co, idx, dist = kd.find(Vector([p.center[i] * flip[i] for i in range(3)]))
        if dist > 1e-3:
            miss += 1
            continue
        sp = ms.polygons[idx]
        sl = [(ms.vertices[ms.loops[li].vertex_index].co, li) for li in sp.loop_indices]
        for li in p.loop_indices:
            v = md.vertices[md.loops[li].vertex_index].co
            vm_ = Vector([v[i] * flip[i] for i in range(3)])
            best = min(sl, key=lambda t: (t[0] - vm_).length)
            ud[li].uv = us[best[1]].uv
    return miss


def texel_density(c, size):
    """Сколько пикселей атласа приходится на метр поверхности детали (среднее по площади)."""
    me = c.data
    uvl = me.uv_layers.active.data
    m = c.matrix_world
    a3 = a2 = 0.0
    for p in me.polygons:
        li = list(p.loop_indices)
        vs = [m @ me.vertices[me.loops[i].vertex_index].co for i in li]
        us = [uvl[i].uv for i in li]
        for i in range(1, len(li) - 1):
            a3 += ((vs[i] - vs[0]).cross(vs[i + 1] - vs[0])).length / 2
            a2 += abs((us[i].x - us[0].x) * (us[i + 1].y - us[0].y) - (us[i + 1].x - us[0].x) * (us[i].y - us[0].y)) / 2
    return math.sqrt(a2 / a3) * size if a3 > 0 else 0.0


# ---------- 5. запекание ----------
def _toon_node(m):
    for n in m.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeGroup' and n.node_tree and n.node_tree.name.startswith('Toon'):
            return n
    return None


def _feed(nt, src_input, dst_input):
    if src_input.is_linked:
        nt.links.new(src_input.links[0].from_socket, dst_input)
    else:
        v = src_input.default_value
        try:
            dst_input.default_value = v
        except TypeError:
            dst_input.default_value = (v, v, v, 1.0)


def _rewire(mats, kind, target):
    for m in mats:
        nt = m.node_tree
        out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
        g = _toon_node(m)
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
            else:
                _feed(nt, g.inputs['Color'], sh.inputs['Color'])
        sh.name = 'BAKE_shader'
        nt.links.new(sh.outputs[0], out.inputs['Surface'])
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.name = 'BAKE_target'
        tex.image = target
        for n in nt.nodes:
            n.select = False
        tex.select = True
        nt.nodes.active = tex


def new_img(name, size, noncolor=False, float_buffer=False):
    w, h = size if isinstance(size, (tuple, list)) else (size, size)
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=float_buffer)
    img.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'
    return img


def bake_atlas(copies, size, name, preview_dir=None, ao_mix=0.5, ao_dist=0.3, color_samples=16, ao_samples=96,
               normal_size=None):
    """normal_size — свой размер карты нормалей (например 512 при атласе 1024); по умолчанию = size.
    Печётся только copies; остальные видимые копии сцены (например, зеркальные колёса с общей развёрткой)
    участвуют лишь как заслоняющие для затенения."""
    nsize = normal_size or size
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.render.bake.margin = 8
    sc.render.bake.use_clear = True
    if sc.world is None:
        sc.world = bpy.data.worlds.new('World')
    sc.world.light_settings.distance = ao_dist
    mats = []
    for c in copies:
        for m in c.data.materials:
            if m and m not in mats:
                mats.append(m)
    bpy.ops.object.select_all(action='DESELECT')
    for c in copies:
        c.select_set(True)
    vl.objects.active = copies[0]
    img_col = new_img(name + '_albedo', size)
    img_ao = new_img(name + '_ao', size, noncolor=True, float_buffer=True)
    img_nrm = new_img(name + '_normal_f', nsize, noncolor=True, float_buffer=True)
    for kind, btype, img, smp in (('color', 'EMIT', img_col, color_samples), ('normal', 'NORMAL', img_nrm, 4),
                                  ('color', 'AO', img_ao, ao_samples)):
        _rewire(mats, kind, img)
        sc.cycles.samples = smp
        if btype == 'NORMAL':
            sc.render.bake.normal_space = 'TANGENT'
        bpy.ops.object.bake(type=btype)
        print('BAKED', kind, btype)
    col = np.empty(size * size * 4, dtype=np.float32); img_col.pixels.foreach_get(col)
    ao = np.empty(size * size * 4, dtype=np.float32); img_ao.pixels.foreach_get(ao)
    col = col.reshape(-1, 4); ao = ao.reshape(-1, 4)[:, :1]
    col[:, :3] *= (1.0 - ao_mix) + ao_mix * ao
    img_col.pixels.foreach_set(col.ravel())
    img_col.update()
    nrm8 = new_img(name + '_normal', nsize, noncolor=True)
    buf = np.empty(nsize * nsize * 4, dtype=np.float32); img_nrm.pixels.foreach_get(buf)
    nrm8.pixels.foreach_set(buf)
    nrm8.update()
    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        for im, nm in ((img_col, 'albedo'), (img_ao, 'ao'), (nrm8, 'normal')):
            save_png(im, os.path.join(preview_dir, '%s_%s.png' % (name.lower(), nm)))
    img_col.pack(); nrm8.pack()
    return img_col, nrm8


def save_png(img, path):
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    print('SAVED', path)


def image_from_array(name, arr, noncolor=False):
    """arr: (h, w, 4) float 0..1, строка 0 — верх картинки."""
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'
    img.pixels.foreach_set(np.ascontiguousarray(arr[::-1]).astype(np.float32).ravel())
    img.update()
    img.pack()
    return img


# ---------- итоговые материалы ----------
def _principled(name):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], out.inputs['Surface'])
    b.inputs['Roughness'].default_value = 0.6
    b.inputs['Metallic'].default_value = 0.0
    return m, nt, b


def atlas_material(name, img_col, img_nrm):
    m, nt, b = _principled(name)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img_col
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if img_nrm is not None:
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img_nrm
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def emissive_material(name, base, emit_img, strength, base_img=None, roughness=0.6):
    """base — цвет основы (RGBA, линейный) или картинка base_img; свечение — картинка emit_img × strength."""
    m, nt, b = _principled(name)
    b.inputs['Roughness'].default_value = roughness
    if base_img is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = base_img
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = base
    te = nt.nodes.new('ShaderNodeTexImage'); te.image = emit_img
    nt.links.new(te.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = strength
    return m


# ---------- 6. сборка узлов ----------
def join(objs, name, mat_for):
    """Соединить копии в одну сетку; mat_for(исходный материал) → итоговый материал."""
    vl = bpy.context.view_layer
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    vl.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    j = vl.objects.active
    j.name = name
    j.data.name = name
    me = j.data
    final = []
    remap = {}
    used = {p.material_index for p in me.polygons}
    for i, m in enumerate(me.materials):
        if i not in used:
            continue
        fm_ = mat_for(m)
        if fm_ not in final:
            final.append(fm_)
        remap[i] = final.index(fm_)
    idx = [remap.get(p.material_index, 0) for p in me.polygons]
    me.materials.clear()
    for m in final:
        me.materials.append(m)
    for p, k in zip(me.polygons, idx):
        p.material_index = k
    for a in [a for a in me.attributes if a.name in ('edge', 'cull', 'down')]:
        me.attributes.remove(a)
    return j


def frame_of(obj):
    """Кадр узла: положение и поворот объекта-шарнира без масштаба."""
    mw = obj.matrix_world
    return Matrix.Translation(mw.to_translation()) @ mw.to_quaternion().to_matrix().to_4x4()


def place(ob, frame, parent_frame, parent, coll):
    """Перенести сетку в кадр узла и повесить узел на родителя."""
    if ob.type == 'MESH':
        ob.data.transform(frame.inverted() @ ob.matrix_world)
    ob.parent = None
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = parent_frame.inverted() @ frame
    return ob


def export_glb(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.hide_render = False
        o.hide_set(False)
        o.select_set(True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
              export_materials='EXPORT', export_image_format='AUTO',   # AUTO: наши картинки уходят в PNG
              export_texcoords=True, export_normals=True, export_extras=False, export_animations=False)
    # Сжатие пока выключено (решение: PNG). Когда игра будет готова грузить KTX2 и meshopt без CDN:
    # kw.update(export_use_ktx_compression=True)            # текстуры в KTX2
    # kw.update(export_meshopt_compression_enable=True)     # сетки meshopt
    bpy.ops.export_scene.gltf(**_op_props(bpy.ops.export_scene.gltf, **kw))
    print('EXPORTED', path, os.path.getsize(path))


# ---------- проверка .glb без Blender ----------
def glb_info(path):
    with open(path, 'rb') as f:
        data = f.read()
    jlen = struct.unpack_from('<I', data, 12)[0]
    js = json.loads(data[20:20 + jlen])
    nodes = js['nodes']
    acc = js['accessors']
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i

    def local(n):
        t = Vector(n.get('translation', (0, 0, 0)))
        r = n.get('rotation', (0, 0, 0, 1))
        q = Quaternion((r[3], r[0], r[1], r[2]))
        s = n.get('scale', (1, 1, 1))
        return Matrix.Translation(t) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((s[0], s[1], s[2], 1))

    def world(i):
        m = local(nodes[i])
        while i in parent:
            i = parent[i]
            m = local(nodes[i]) @ m
        return m

    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    report = []
    for i, n in enumerate(nodes):
        depth = 0
        k = i
        while k in parent:
            k = parent[k]; depth += 1
        line = {'name': n.get('name'), 'depth': depth, 'translation': [round(v, 3) for v in n.get('translation', (0, 0, 0))],
                'rotation': [round(v, 4) for v in n.get('rotation', (0, 0, 0, 1))]}
        if 'mesh' in n:
            mesh = js['meshes'][n['mesh']]
            t = 0
            mats = []
            for p in mesh['primitives']:
                t += acc[p['indices']]['count'] // 3
                mats.append(js['materials'][p['material']]['name'] if 'material' in p else None)
                pa = acc[p['attributes']['POSITION']]
                W = world(i)
                for cx in (pa['min'][0], pa['max'][0]):
                    for cy in (pa['min'][1], pa['max'][1]):
                        for cz in (pa['min'][2], pa['max'][2]):
                            w = W @ Vector((cx, cy, cz))
                            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
            line['tris'] = t
            line['materials'] = mats
        report.append(line)
    mats = []
    for m in js.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {})
        mats.append({'name': m['name'], 'baseColorTexture': 'baseColorTexture' in pbr,
                     'baseColorFactor': pbr.get('baseColorFactor'), 'normalTexture': 'normalTexture' in m,
                     'emissiveTexture': 'emissiveTexture' in m, 'emissiveFactor': m.get('emissiveFactor'),
                     'emissive_strength': m.get('extensions', {}).get('KHR_materials_emissive_strength', {}).get('emissiveStrength'),
                     'doubleSided': m.get('doubleSided', False)})
    imgs = [(im.get('name'), im.get('mimeType')) for im in js.get('images', [])]
    texinfo = []
    for t in js.get('textures', []):
        texinfo.append(t.get('source'))
    size = hi - lo
    return {'nodes': report, 'materials': mats, 'images': imgs, 'bbox_gltf_min': list(lo), 'bbox_gltf_max': list(hi),
            'size_xyz_gltf': [round(v, 3) for v in size], 'bytes': len(data)}

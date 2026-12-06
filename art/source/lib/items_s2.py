# Общий набор для предметов героя потока 2 (батарея, ядро, топоры, кирка, лопата, труба, самопал, патроны, бинт,
# картофель, обрывки чертежа, записка): сетки, учёт деталей и пустышек, выгрузка группы в один контейнер .glb
# с общим атласом, кадры для ревью по готовому .glb (честный вид: запечённые карты + тун-шейдер, как в игре).
#
# Оси предмета (сборка = .glb, Blender; договор как у art/export/tools_hero.glb, шапка export_tools_stone.py):
#   начало — grip_r (хват правой руки);
#   инструменты и холодное: рабочий конец — −Z Blender (−Y glTF), конец рукояти — +Z; куда бьёт кромка — −Y
#     Blender (+Z glTF); ±X — плоские стороны;
#   огнестрел: ствол — −Y Blender (+Z glTF), верх — +Z Blender (+Y glTF);
#   мелочи: лежат дном на −Z Blender, «лицо» (крышка, надпись) — к −Y Blender.
import bpy, bmesh, math, os, json, random
import numpy as np
from mathutils import Vector, Matrix
from . import geo, toon, bake as BK, bake_clean as BC, preview as P
from .nodes import hx

rad = math.radians


# ======================================================================================================
# ---------- сетки ----------
def ring_pts(c, u, v, rx, ry, seg, phase=0.0, jit=None):
    out = []
    for k in range(seg):
        a = 2 * math.pi * (k + phase) / seg
        s = 1.0 + (jit[k] if jit else 0.0)
        out.append(c + (u * math.cos(a) * rx + v * math.sin(a) * ry) * s)
    return out


def bm_sweep(pts, rx, ry=None, seg=8, cap0=True, cap1=True, up=(0, 1, 0), phase=0.5, mats=None, jit=0.0, seed=0,
             edge_rings=(), cap_mat=0):
    """Трубка по ломаной pts с сечением-эллипсом rx[i] × ry[i] (u — поперёк, ближе к up; v = t × u).
    mats[i] — материал полосы i (между кольцами i и i+1); торцы — материал cap_mat.
    jit — неровность сечения (доля); edge_rings — индексы колец, у которых полосы помечены «кромкой»."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rx = rx if isinstance(rx, (list, tuple)) else [rx] * n
    ry = ry if ry is not None else rx
    ry = ry if isinstance(ry, (list, tuple)) else [ry] * n
    rings = []
    upv = Vector(up)
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = ((pts[i] - pts[i - 1]).normalized() + (pts[i + 1] - pts[i]).normalized()).normalized()
        u = upv - t * upv.dot(t)
        if u.length < 1e-6:
            u = Vector((1, 0, 0)) - t * t.x
        u.normalize()
        v = t.cross(u).normalized()
        j = [rnd.uniform(-jit, jit) for _ in range(seg)] if jit else None
        rings.append([bm.verts.new(q) for q in ring_pts(p, u, v, rx[i], ry[i], seg, phase, j)])
    for i in range(n - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(seg):
            kk = (k + 1) % seg
            f = bm.faces.new((a[k], a[kk], b[kk], b[k]))
            if mats:
                f.material_index = mats[i]
            if i in edge_rings or i + 1 in edge_rings:
                f[elay] = 1.0
    if cap0:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = cap_mat
    if cap1:
        f = bm.faces.new(rings[-1])
        f.material_index = cap_mat
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_slab(poly, t_out, inset, t_in, axis='X', edge_mat=None, side_mat=None):
    """Плоская деталь (полотно топора, лопаты, клюв кирки) из контура poly [(a, b)] в плоскости, перпендикулярной
    axis ('X': точки (y, z)). t_out — полутолщина у контура (число или список по точкам); inset — ширина
    полосы у края (фаска, полоса заточки); t_in(a, b) — полутолщина внутри (клин). Полоса у края — материал
    edge_mat (если задан), бока — side_mat."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    n = len(poly)
    to = t_out if isinstance(t_out, (list, tuple)) else [t_out] * n

    def P3(a, b, x):
        return Vector((x, a, b)) if axis == 'X' else (Vector((a, x, b)) if axis == 'Y' else Vector((a, b, x)))

    vs = [bm.verts.new(P3(a, b, 0.0)) for a, b in poly]
    f = bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=[f])
    nrm = f.normal.copy()
    ax_i = {'X': 0, 'Y': 1, 'Z': 2}[axis]
    if nrm[ax_i] < 0:
        f.normal_flip()
    res = bmesh.ops.inset_region(bm, faces=[f], thickness=inset, depth=0.0, use_even_offset=True)
    inner = [f]
    ring_faces = res['faces']
    bmesh.ops.triangulate(bm, faces=inner, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    outer_set = set(vs)
    for v in bm.verts:
        a, b = (v.co.y, v.co.z) if axis == 'X' else ((v.co.x, v.co.z) if axis == 'Y' else (v.co.x, v.co.y))
        if v in outer_set:
            h = to[vs.index(v)]
        else:
            h = t_in(a, b)
        co = list(v.co)
        co[ax_i] = h
        v.co = Vector(co)
    for fc in bm.faces:
        if fc in ring_faces:
            fc[elay] = 1.0
            if edge_mat is not None:
                fc.material_index = edge_mat
        elif side_mat is not None:
            fc.material_index = side_mat
    # нижняя половина — зеркало, бока между контурами
    top = list(bm.faces)
    dup = bmesh.ops.duplicate(bm, geom=top + list(bm.edges) + list(bm.verts))
    dv = [g for g in dup['geom'] if isinstance(g, bmesh.types.BMVert)]
    df = [g for g in dup['geom'] if isinstance(g, bmesh.types.BMFace)]
    vmap = dup['vert_map']
    for v in dv:
        co = list(v.co)
        co[ax_i] = -co[ax_i]
        v.co = Vector(co)
    for fc in df:
        fc.normal_flip()
    for i in range(n):
        a0, a1 = vs[i], vs[(i + 1) % n]
        b0, b1 = vmap[a0], vmap[a1]
        fc = bm.faces.new((a1, a0, b0, b1))
        fc[elay] = 1.0
        if edge_mat is not None:
            fc.material_index = edge_mat
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_box(size, r=0.0, seg=1, center=(0, 0, 0)):
    bm = geo.bm_roundbox(size, r, seg) if r > 0 else geo.bm_roundbox(size, 0.0, 1)
    geo.move(bm, Vector(center))
    return bm


def bm_helix(z0, z1, r, pitch, wr, seg=4, ppt=10, cx=0.0, cy=0.0, rfn=None, phase=0.0):
    """Витки проволоки вокруг оси Z: от z0 до z1, радиус оси витка r (или rfn(z)), шаг pitch, толщина wr."""
    turns = abs(z1 - z0) / pitch
    npts = max(2, int(turns * ppt) + 1)
    pts = []
    for i in range(npts):
        t = i / (npts - 1)
        z = z0 + (z1 - z0) * t
        a = 2 * math.pi * turns * t + phase
        rr = rfn(z) if rfn else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a), z))
    return bm_sweep(pts, wr, seg=seg, up=(0, 0, 1))


def merge(*bms):
    out = bmesh.new()
    geo.layers(out)
    for b in bms:
        me = bpy.data.meshes.new('_tmp')
        b.to_mesh(me)
        out.from_mesh(me)
        bpy.data.meshes.remove(me)
        b.free()
    return out


def xf(bm, M):
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts[:])
    return bm


# ======================================================================================================
# ---------- учёт: предметы, узлы, детали, пустышки ----------
class Item:
    """Предмет в сборке. Корень — пустышка с именем предмета; узлы (node) — пустышки-шарниры; детали — сетки
    со свойствами item / node; пустышки договора — свойство export_empty. Всё строится в осях предмета."""
    ALL = {}

    def __init__(self, name, offset=(0, 0, 0)):
        self.name = name
        self.root = geo.empty('pv.' + name, size=0.05, props={'item_root': name})
        self.root.location = offset
        self.nodes, self.parts, self.empties = {}, [], {}
        Item.ALL[name] = self

    def node(self, nd, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
        pv = geo.empty('pv.%s.%s' % (self.name, nd), self.nodes[parent] if parent else self.root, loc, rot, 0.03,
                       props={'export_node': nd, 'item': self.name, 'node_parent': parent or ''})
        self.nodes[nd] = pv
        return pv

    def part(self, nm, bm, mats, nd, uvw=1.0, smooth=True, wnormal=True, **props):
        """Сетка в осях предмета (без сдвига), вешается на узел nd с сохранением положения."""
        pv = self.nodes[nd]
        pr = {'item': self.name, 'node': nd, 'uvw': uvw}
        pr.update(props)
        ob = geo.mk_obj('%s.%s' % (self.name, nm), bm, mats, None, smooth=smooth, wnormal=wnormal, props=pr)
        ob.parent = self.root
        bpy.context.view_layer.update()
        # деталь — ребёнок узла, но координаты сетки — в осях предмета
        Mw = self.root.matrix_world.copy()
        ob.parent = pv
        ob.matrix_parent_inverse = pv.matrix_world.inverted() @ Mw
        self.parts.append(ob)
        return ob

    def empty(self, nm, loc, rot=(0, 0, 0)):
        e = geo.empty('pv.%s.%s' % (self.name, nm), self.root, loc, rot, 0.02,
                      props={'export_empty': nm, 'item': self.name})
        self.empties[nm] = e
        return e




# ======================================================================================================
# ---------- выгрузка группы ----------
def export_group(atlas, items, out_glb, preview_dir, size=1024, nsize=512, glow=None, emit_strength=3.0,
                 margin_px=3, keep_bottom=True, fast_pack=False, samples=(24, 48)):
    """Все предметы группы → один .glb: корни с именами предметов (в начале координат, лежат друг в друге),
    узлы «<предмет>.<узел>», пустышки «<предмет>.<пустышка>»; материал atlas (цвет × затенение, нормали);
    glow = {имя материала-источника: имя итогового материала} — светящиеся грани отдельным материалом: база — тот же
    атлас, свечение — запечённая карта <atlas>_emit (белое — горит; рисунок — вход Emit тун-шейдера источника),
    сила emit_strength; цвет и силу по состоянию задаёт игра."""
    vl = bpy.context.view_layer
    glow = glow or {}
    roots = {o['item_root']: o for o in bpy.data.objects if o.get('item_root') in items}
    # предметы раздвинуты (затенение не переходит с одного на другой)
    for k, it in enumerate(items):
        roots[it].matrix_world = Matrix.Translation((3.0 * k, 0.0, 0.0))
    vl.update()
    parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('item') in items and o.get('node')]
    pivots = {(o['item'], o['export_node']): o for o in bpy.data.objects
              if o.get('export_node') and o.get('item') in items}
    empties = {(o['item'], o['export_empty']): o for o in bpy.data.objects
               if o.get('export_empty') and o.get('item') in items}
    copies = BK.make_copies(parts, coll_name='Bake_' + atlas)
    for o in list(bpy.data.objects):
        if not o.name.endswith('_bake'):
            o.name = 'src.' + o.name
    for c in copies:
        if keep_bottom:
            c['keep_bottom'] = 1                           # предмет в руках крутится: днища видны
        BK.cull_hidden(c)
    # развёртка: несколько вариантов упаковки, берём самый плотный
    # fast_pack: постройки — сотни островков-граней брусьев; вогнутая упаковка на них идёт десятки минут
    fill = BK.unwrap_atlas(copies, margin=margin_px / size, angle=62, shape='AABB' if fast_pack else 'CONCAVE')
    best = (fill, [_uv_get(c) for c in copies])
    for shp, mm in ((('CONVEX', 'SCALED'),) if fast_pack else
                    (('CONVEX', 'SCALED'), ('CONCAVE', 'ADD'), ('CONCAVE', 'FRACTION'))):
        _select(copies)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(**BK._op_props(bpy.ops.uv.pack_islands, rotate=True, rotate_method='ANY',
                                               scale=True, margin_method=mm, margin=margin_px / size,
                                               shape_method=shp))
        bpy.ops.object.mode_set(mode='OBJECT')
        f = BK.uv_fill(copies)
        print('PACK', shp, mm, '%.1f%%' % (f * 100))
        if f > best[0]:
            best = (f, [_uv_get(c) for c in copies])
    for c, uv in zip(copies, best[1]):
        c.data.uv_layers.active.data.foreach_set('uv', uv)
    fill = best[0]
    print('ATLAS FILL %.1f%%' % (fill * 100))
    texel = {}
    for c in copies:
        texel.setdefault(c['item'], {})[c['src'].split('.', 2)[-1]] = round(BK.texel_density(c, size))
    img_col, img_nrm = BC.bake_atlas_clean(copies, size, atlas, preview_dir=preview_dir, normal_size=nsize,
                                           color_samples=samples[0], ao_samples=samples[1], margin_px=8)
    for nm in [atlas] + list(glow.values()):              # чистые имена для итоговых материалов
        m_old = bpy.data.materials.get(nm)
        if m_old is not None:
            m_old.name = 'src.' + nm
    m_atlas = BK.atlas_material(atlas, img_col, img_nrm)
    m_special = {}
    if glow:
        img_e = bake_emit(copies, size, atlas, set(glow), preview_dir)
        for src_name, out_name in glow.items():
            m = BK.emissive_material(out_name, None, img_e, emit_strength, base_img=img_col)
            tn = m.node_tree
            b = next(n for n in tn.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
            t = tn.nodes.new('ShaderNodeTexImage'); t.image = img_nrm
            nm = tn.nodes.new('ShaderNodeNormalMap')
            tn.links.new(t.outputs['Color'], nm.inputs['Color'])
            tn.links.new(nm.outputs['Normal'], b.inputs['Normal'])
            m_special[src_name] = m

    def mat_for(m):
        if m is not None:
            base = m.name[4:] if m.name.startswith('src.') else m.name
            base = base.split('.')[0]
            for k, v in m_special.items():
                if base == k:
                    return v
        return m_atlas

    by_item = {it: [c for c in copies if c['item'] == it] for it in items}
    I4 = Matrix.Identity(4)
    exp = bpy.data.collections.new('Export_' + atlas)
    bpy.context.scene.collection.children.link(exp)
    objs = []
    report = {'items': {}}
    g = lambda v: [round(v[0], 3), round(v[2], 3), round(-v[1], 3)]
    for k, it in enumerate(items):
        OFF = Matrix.Translation((3.0 * k, 0.0, 0.0))
        for c in by_item[it]:
            c.matrix_world = OFF.inverted() @ c.matrix_world
        e_root = bpy.data.objects.new(it, None)
        exp.objects.link(e_root)
        objs.append(e_root)
        tris = {}
        made = {}
        node_names = [nd for (i2, nd) in pivots if i2 == it]
        # родители раньше детей
        order = sorted(node_names, key=lambda nd: _depth(pivots, it, nd))
        groups = {nd: [c for c in by_item[it] if c['node'] == nd] for nd in order}   # до соединения
        for nd in order:
            grp = groups[nd]
            pv = pivots[(it, nd)]
            fr = OFF.inverted() @ BK.frame_of(pv)
            par = pv.get('node_parent') or ''
            pobj = made.get(par, e_root)
            pfr = (OFF.inverted() @ BK.frame_of(pivots[(it, par)])) if par else I4
            if grp:
                j = BK.join(grp, it + '.' + nd, mat_for)
                tris[nd] = BK.tris(j.data)
            else:
                j = bpy.data.objects.new(it + '.' + nd, None)
                exp.objects.link(j)
            BK.place(j, fr, pfr, pobj, exp)
            made[nd] = j
            objs.append(j)
        axes = {}
        for (i2, en), src in sorted(empties.items()):
            if i2 != it:
                continue
            e = bpy.data.objects.new(it + '.' + en, None)
            fr = OFF.inverted() @ BK.frame_of(src)
            BK.place(e, fr, I4, e_root, exp)
            objs.append(e)
            R3 = fr.to_3x3()
            axes[en] = {'pos': g(fr.to_translation()), '+X': g(R3 @ Vector((1, 0, 0))),
                        '+Y': g(R3 @ Vector((0, 0, 1))), '+Z': g(R3 @ Vector((0, -1, 0)))}
        lo = Vector((1e9,) * 3)
        hi = Vector((-1e9,) * 3)
        vl.update()
        for o in objs:
            if o.type == 'MESH' and o.name.startswith(it + '.'):
                for v in o.data.vertices:
                    w = o.matrix_world @ v.co
                    lo = Vector(map(min, lo, w))
                    hi = Vector(map(max, hi, w))
        report['items'][it] = {'tris': tris, 'tris_total': sum(tris.values()), 'empties_gltf': axes,
                               'size_xyz_gltf': [round(hi[0] - lo[0], 3), round(hi[2] - lo[2], 3),
                                                 round(hi[1] - lo[1], 3)],
                               'texel_px_per_m': texel.get(it, {})}
        print('TRIS', it, json.dumps(tris), 'TOTAL', sum(tris.values()), 'SIZE', report['items'][it]['size_xyz_gltf'])
    BK.export_glb(objs, out_glb)
    info = BK.glb_info(out_glb)
    info.update(report)
    info['atlas'] = {'size': size, 'normal_size': nsize, 'fill': round(fill * 100, 1)}
    with open(os.path.join(preview_dir, atlas + '_glb_report.json'), 'w') as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    for n in info['nodes']:
        print('NODE', '  ' * n['depth'] + str(n['name']), n.get('tris', ''), n.get('materials', ''))
    for m in info['materials']:
        print('MAT', m)
    print('BYTES', info['bytes'], 'FILL %.1f%%' % (fill * 100))
    print('EXPORT DONE')
    return info


def bake_emit(copies, size, atlas, glow_names, preview_dir):
    """Карта свечения: вход Emit тун-шейдера у материалов glow_names, остальное — чёрное."""
    sc = bpy.context.scene
    mats = []
    for c in copies:
        for m in c.data.materials:
            if m and m not in mats:
                mats.append(m)
    img = BK.new_img(atlas + '_emit', size)
    for m in mats:
        nt = m.node_tree
        out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
        g = BK._toon_node(m)
        for n in [n for n in nt.nodes if n.name.startswith('BAKE_')]:
            nt.nodes.remove(n)
        sh = nt.nodes.new('ShaderNodeEmission')
        sh.name = 'BAKE_shader'
        base = (m.name[4:] if m.name.startswith('src.') else m.name).split('.')[0]
        if base in glow_names and g is not None:
            BK._feed(nt, g.inputs['Emit'], sh.inputs['Color'])
        else:
            sh.inputs['Color'].default_value = (0, 0, 0, 1)
        nt.links.new(sh.outputs[0], out.inputs['Surface'])
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.name = 'BAKE_target'
        tex.image = img
        for n in nt.nodes:
            n.select = False
        tex.select = True
        nt.nodes.active = tex
    sc.render.bake.margin = 4
    sc.render.bake.use_clear = True
    sc.cycles.samples = 8
    _select(copies)
    bpy.ops.object.bake(type='EMIT')
    BK.save_png(img, os.path.join(preview_dir, atlas.lower() + '_emit.png'))
    img.pack()
    return img


def _depth(pivots, it, nd):
    d = 0
    p = pivots[(it, nd)].get('node_parent') or ''
    while p:
        d += 1
        p = pivots[(it, p)].get('node_parent') or ''
    return d


def _uv_get(c):
    a = [0.0] * (2 * len(c.data.loops))
    c.data.uv_layers.active.data.foreach_get('uv', a)
    return a


def _select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def emit_image(name, size, fn):
    """Карта свечения size² из функции fn(u, v) → 0..1 (массивы); белое — горит."""
    v, u = np.mgrid[0:size, 0:size].astype(np.float32)
    u = (u + 0.5) / size
    v = (v + 0.5) / size
    a = np.clip(fn(u, v), 0, 1)
    arr = np.stack([a, a, a, np.ones_like(a)], -1)
    img = bpy.data.images.new(name, size, size, alpha=False)
    img.colorspace_settings.name = 'sRGB'
    img.pixels.foreach_set(arr.ravel())
    img.update()
    img.pack()
    return img


# ======================================================================================================
# ---------- кадры по готовому .glb ----------
def toonify(mat):
    """Principled из .glb → тун-шейдер с теми же картами + маски контура m1..m3 по pass_index (как toon_mat)."""
    nt = mat.node_tree
    pb = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    if pb is None:
        return
    out = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial')
    g = nt.nodes.new('ShaderNodeGroup')
    g.node_tree = toon.get_toon()
    bc = pb.inputs['Base Color']
    if bc.is_linked:
        nt.links.new(bc.links[0].from_socket, g.inputs['Color'])
    else:
        g.inputs['Color'].default_value = bc.default_value
    nr = pb.inputs['Normal']
    if nr.is_linked:
        nt.links.new(nr.links[0].from_socket, g.inputs['Normal'])
    else:
        g.inputs['Normal'].default_value = (0, 0, 0)
    from .nodes import S
    ec, es = S(pb, 'Emission Color'), S(pb, 'Emission Strength')
    if ec.is_linked:
        nt.links.new(ec.links[0].from_socket, g.inputs['Emit'])
        g.inputs['EmitStrength'].default_value = es.default_value
    else:
        g.inputs['Emit'].default_value = (0, 0, 0, 1)
        g.inputs['EmitStrength'].default_value = 0.0
    for k in ('Raster', 'Gloss', 'Rim'):
        g.inputs[k].default_value = 0.0
    nt.links.new(g.outputs['Shader'], out.inputs['Surface'])
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    for i in (1, 2, 3):
        cm = nt.nodes.new('ShaderNodeMath')
        cm.operation = 'COMPARE'
        nt.links.new(oi.outputs['Object Index'], cm.inputs[0])
        cm.inputs[1].default_value = i
        cm.inputs[2].default_value = 0.1
        ao_ = nt.nodes.new('ShaderNodeOutputAOV')
        ao_.aov_name = 'm%d' % i
        nt.links.new(cm.outputs[0], ao_.inputs['Value'])


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for m in {s.material for o in new if o.type == 'MESH' for s in o.material_slots if s.material}:
        toonify(m)
    roots = {o.name: o for o in new if o.parent is None}
    return new, roots


def descendants(o):
    out = [o]
    for c in o.children:
        out += descendants(c)
    return out


# болванка героя (как в art/source/tools_stone/build_tools_stone.py, упрощённая): перёд — её −Y, правая
# сторона — −X; hand_r / hand_l — точки мира (центр кулака)
HERO = {}


def _ik(S_, H, L1, L2, pole):
    d = min((H - S_).length, L1 + L2 - 1e-3)
    u = (H - S_).normalized()
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
    hh = math.sqrt(max(L1 * L1 - a * a, 0.0))
    v = pole - u * pole.dot(u)
    v = v.normalized() if v.length > 1e-6 else Vector((0, 0, -1))
    return S_ + u * a + v * hh, S_ + u * d


def _seg(a, b, w, d, parent, mat, extra=0.0):
    from .shelter import beam_frame
    M, L = beam_frame(a, b)
    ob = geo.mk_obj('HeroPart', geo.bm_roundbox((L + extra, w, d), min(w, d) * 0.35), mat, parent)
    ob.matrix_basis = M
    return ob


def make_hero(loc, yaw_deg, hand_r=None, hand_l=None, lean=6.0, twist=0.0, crouch=0.0):
    mat = HERO.get('mat') or toon.toon_mat('HeroDummy', color=hx('#8D9196'), rim=1.0)
    HERO['mat'] = mat
    loc = Vector(loc)
    yaw = rad(yaw_deg)
    root = geo.empty('HeroDummy', loc=loc, rot=(0, 0, yaw))
    RW = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
    inv = RW.inverted()
    parts = []
    hz = 0.86 - crouch
    for sx in (-1, 1):
        parts.append(geo.mk_obj('HeroLeg', geo.bm_roundbox((0.155, 0.21, hz), 0.06), mat, root,
                                (sx * 0.088, 0, hz / 2)))
    HIPM = Matrix.Translation((0, 0, hz)) @ Matrix.Rotation(rad(twist), 4, 'Z') @ Matrix.Rotation(rad(lean), 4, 'X')
    hip = geo.empty('HeroHip', root)
    hip.matrix_basis = HIPM
    parts.append(geo.mk_obj('HeroPelvis', geo.bm_roundbox((0.36, 0.23, 0.16), 0.07), mat, hip, (0, 0, 0.02)))
    parts.append(geo.mk_obj('HeroTorso', geo.bm_roundbox((0.44, 0.26, 0.56), 0.10), mat, hip, (0, 0, 0.31)))
    parts.append(geo.mk_obj('HeroHead', geo.bm_ico(0.125, 3), mat, hip, (0, -0.02, 0.77), wnormal=False))
    parts.append(geo.mk_obj('HeroPack', geo.bm_roundbox((0.32, 0.16, 0.40), 0.05), mat, hip, (0, 0.2, 0.28)))
    for sx, H in ((-1, hand_r), (1, hand_l)):
        Sh = HIPM @ Vector((sx * 0.25, 0.0, 0.50))
        if H is None:
            Ht = Sh + Vector((sx * 0.07, 0.02, -0.56))
        else:
            Hc = inv @ Vector(H)
            Ht = Hc + (Sh - Hc).normalized() * 0.045
        E, Hh = _ik(Sh, Ht, 0.31, 0.30, Vector((sx * 0.8, 0.5, -1.0)))
        parts.append(_seg(Sh, E, 0.105, 0.105, root, mat, 0.06))
        parts.append(_seg(E, Hh, 0.09, 0.09, root, mat, 0.05))
        from .shelter import beam_frame
        M, _ = beam_frame(E, Hh)
        M.translation = Hh + (Hh - E).normalized() * 0.045
        ob = geo.mk_obj('HeroHand', geo.bm_roundbox((0.10, 0.085, 0.075), 0.03), mat, root)
        ob.matrix_basis = M
        parts.append(ob)
    for o in parts:
        o.pass_index = 2
    HERO.setdefault('all', []).append((root, parts))
    return root, parts, RW


def kill_heroes():
    for root, parts in HERO.get('all', []):
        for o in descendants(root):
            bpy.data.objects.remove(o, do_unlink=True)
    HERO['all'] = []


def pose_item(root, grip_r_world, axis_item, dir_world, up_item, up_world):
    """Корень предмета так, что его начало (grip_r) — в точке мира, ось предмета axis_item смотрит в dir_world,
    up_item — как можно ближе к up_world."""
    ai = Vector(axis_item).normalized()
    ui = Vector(up_item)
    ui = (ui - ai * ui.dot(ai)).normalized()
    aw = Vector(dir_world).normalized()
    uw = Vector(up_world)
    uw = (uw - aw * uw.dot(aw)).normalized()
    Bi = Matrix((ai, ui, ai.cross(ui))).transposed()
    Bw = Matrix((aw, uw, aw.cross(uw))).transposed()
    R = (Bw @ Bi.transposed()).to_4x4()
    root.matrix_world = Matrix.Translation(Vector(grip_r_world)) @ R
    bpy.context.view_layer.update()
    return root.matrix_world


def world_bbox(objs):
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for o in objs:
        if o.type != 'MESH' or o.hide_render:
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


# ======================================================================================================
# ---------- рисунки в текстуре (наклейки, штампы, рожицы) ----------
class Canvas:
    """Простая растровая картинка для наклеек: координаты в долях (0..1), v — снизу вверх; RGBA, линейный цвет
    не нужен — пишем sRGB (картинка помечается sRGB)."""

    def __init__(self, w, h, bg=(0, 0, 0, 0)):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.float32)
        self.a[:] = bg
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.u = (xx + 0.5) / w
        self.v = (yy + 0.5) / h

    def _put(self, m, col):
        col = np.array(_rgba(col), np.float32)
        m = np.clip(m, 0, 1)[..., None]
        self.a[..., :3] = self.a[..., :3] * (1 - m * col[3]) + col[:3] * m * col[3]
        self.a[..., 3:] = np.maximum(self.a[..., 3:], m * col[3])

    def _aa(self, d):
        px = 1.0 / max(self.w, self.h)
        return np.clip(0.5 - d / px, 0, 1)

    def rect(self, u0, v0, u1, v1, col, r=0.0):
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        hu, hv = (u1 - u0) / 2 - r, (v1 - v0) / 2 - r
        du = np.maximum(np.abs(self.u - cu) - hu, 0)
        dv = np.maximum(np.abs(self.v - cv) - hv, 0)
        self._put(self._aa(np.sqrt(du * du + dv * dv) - r), col)

    def circle(self, cu, cv, r, col, ring=None):
        d = np.sqrt((self.u - cu) ** 2 + ((self.v - cv) * self.h / self.w) ** 2)
        if ring:
            self._put(self._aa(np.abs(d - r) - ring / 2), col)
        else:
            self._put(self._aa(d - r), col)

    def line(self, pts, w, col):
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            pu, pv = self.u - u0, self.v - v0
            du, dv = u1 - u0, v1 - v0
            L2 = du * du + dv * dv + 1e-12
            t = np.clip((pu * du + pv * dv) / L2, 0, 1)
            d = np.sqrt((pu - t * du) ** 2 + (pv - t * dv) ** 2)
            self._put(self._aa(d - w / 2), col)

    def noise_mask(self, scale, seed, thr, soft=0.05):
        rng = np.random.default_rng(seed)
        g = rng.random((int(scale) + 2, int(scale) + 2)).astype(np.float32)
        x = self.u * scale
        y = self.v * scale
        x0, y0 = x.astype(int), y.astype(int)
        fx, fy = x - x0, y - y0
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        n = (g[y0, x0] * (1 - fx) * (1 - fy) + g[y0, x0 + 1] * fx * (1 - fy) + g[y0 + 1, x0] * (1 - fx) * fy +
             g[y0 + 1, x0 + 1] * fx * fy)
        return np.clip((n - thr) / soft, 0, 1)

    def image(self, name):
        img = bpy.data.images.new(name, self.w, self.h, alpha=True)
        img.colorspace_settings.name = 'sRGB'
        img.pixels.foreach_set(self.a.ravel())
        img.update()
        img.pack()
        return img


def _rgba(c):
    if isinstance(c, str):
        h = c.lstrip('#')
        c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(c) + ((1.0,) if len(c) == 3 else ())


def decal(nt, c, img, p, origin, au, av, w, h, normal_axis=None, facing=0.3):
    """Наложить картинку img на цвет c по координатам объекта p: начало origin (низ-лево), оси au / av
    (единичные векторы), размер w × h м. normal_axis — (ось, знак): только на гранях, смотрящих туда."""
    from .nodes import vm, fm, sepxyz, combxyz, mixc, maprange, texco
    d = vm(nt, 'SUBTRACT', p, tuple(origin))
    u = fm(nt, 'DIVIDE', vm(nt, 'DOT_PRODUCT', d, tuple(au)), w)
    v = fm(nt, 'DIVIDE', vm(nt, 'DOT_PRODUCT', d, tuple(av)), h)
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    t.interpolation = 'Linear'
    t.extension = 'CLIP'
    nt.links.new(combxyz(nt, u, v, 0.0), t.inputs['Vector'])
    a = t.outputs['Alpha']
    if normal_axis is not None:
        ax, sg = normal_axis
        n = sepxyz(nt, texco(nt, None).outputs['Normal'])[ax]
        a = fm(nt, 'MULTIPLY', a, maprange(nt, fm(nt, 'MULTIPLY', n, sg), facing, facing + 0.2, 0.0, 1.0))
    return mixc(nt, a, c, t.outputs['Color'])


def bm_cbox(size, r, center=(0, 0, 0)):
    """Коробка с фаской r на всех рёбрах: 26 граней, 44 треугольника; фаска помечена 'edge'."""
    bm = bmesh.new()
    elay, clay = geo.layers(bm)
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(center)
    res = bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=r, segments=1, affect='EDGES',
                          profile=0.5, clamp_overlap=True)
    for f in res['faces']:
        f[elay] = 1.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

"""Общее для рабочих 2 уровня (worker_{chemist_1,chemist_2,mason_2,medic_2,oreminer_2,scrapper_2}_fix.py).

start(ident): finish.py из raw.glb (правка повторяема), затем сетка одной замкнутой оболочкой.
recess(): ниша гнезда батареи булевым вырезом, внутри тёмный металл. rim(): стальная рамка вокруг проёма.
limb(): часть отрезается плоскостью у шарнира и берётся заливкой от дальней точки. done(): бюджет 10 000,
выгрузка в art/export/<ident>.glb и такая же копия в art/concept/tripo/<ident>/<ident>.glb.
Подключение: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from worker2_kit import *
"""
import bpy, bmesh, math, os, sys, runpy, shutil
from mathutils import Vector, Matrix

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
ART = os.path.abspath(H + '/../..'); TRIPO = ART + '/concept/tripo'
from split_kit import load, cut, take, flood, on_plane, cap, node, empty, set_body, check_open, UVSource
from worker_kit import boxpart, bbox, report_open, strays, glass_mat, tex_sampler, empty_like, merge_into, new_wheel
from fix_kit import box, finish, tex_mat

V = lambda *a: Vector(a)


def start(ident):
    argv = sys.argv; sys.argv = ['blender', '--', ident]
    runpy.run_path(f'{H}/finish.py', run_name='__main__'); sys.argv = argv
    root, body, bm = load(f'{TRIPO}/{ident}/{ident}.glb', ident)
    return root, body, bm, body.data.materials[0], UVSource(bm)


def flat_mat(name, rgb, rough=0.55, metal=0.6):
    m = bpy.data.materials.new(name); m.use_backface_culling = False
    b = next(n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def dark_mat():
    return bpy.data.materials.get('slot_dark') or flat_mat('slot_dark', (0.022, 0.019, 0.017))


def boolean_cut(bm, mats, c, op='DIFFERENCE'):
    """из замкнутой сетки bm вычитается замкнутый bmesh c (material_index 0 — металл модели, 1 — тёмное)"""
    bmesh.ops.recalc_face_normals(c, faces=c.faces[:])
    sc = bpy.context.scene.collection
    me = bpy.data.meshes.new('_b'); ib = [f.material_index for f in bm.faces]
    cm = bpy.data.meshes.new('_c'); ic = [f.material_index for f in c.faces]
    for x, src, idx in ((me, bm, ib), (cm, c, ic)):
        src.to_mesh(x); x.materials.clear()
        for m in mats: x.materials.append(m)
        x.polygons.foreach_set('material_index', idx)
    c.free()
    ob = bpy.data.objects.new('_b', me); sc.objects.link(ob); cu = bpy.data.objects.new('_c', cm); sc.objects.link(cu)
    md = ob.modifiers.new('b', 'BOOLEAN'); md.operation = op; md.object = cu; md.solver = 'EXACT'
    md.material_mode = 'TRANSFER'
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(object=ob, active_object=ob): bpy.ops.object.modifier_apply(modifier='b')
    names = [m.name for m in ob.data.materials]
    assert len(ob.data.polygons) > (0.5 * len(ib) if op == 'DIFFERENCE' else 5), 'булев вырез дал пустую сетку'
    remap = [next(i for i, m in enumerate(mats) if m.name == n) for n in names]
    keep = [p.material_index for p in ob.data.polygons]
    bm.clear(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
    for f, i in zip(bm.faces, keep): f.material_index = remap[i]
    bpy.data.objects.remove(ob); bpy.data.objects.remove(cu)


def cutter(bm):
    c = bmesh.new(); c.loops.layers.uv.new(bm.loops.layers.uv.active.name); return c


def prism(c, pts, z0, z1, uv, mi=0):
    """замкнутая призма по многоугольнику pts (x, y) от z0 до z1 в bmesh c"""
    A = [c.verts.new((x, y, z0)) for x, y in pts]; B = [c.verts.new((x, y, z1)) for x, y in pts]; n = len(pts)
    F = [c.faces.new(A[::-1]), c.faces.new(B)] + [c.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i])) for i in range(n)]
    uvl = c.loops.layers.uv.active
    for f in F:
        f.material_index = mi
        for l in f.loops: l[uvl].uv = uv
    return F


def recess(bm, mats, lo, hi):
    """ниша: из сетки вычитается коробка lo…hi, стенки ниши — тёмный металл (mats[1])"""
    c = cutter(bm)
    prism(c, ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])), lo[2], hi[2], (0.5, 0.5), 1)
    boolean_cut(bm, mats, c)
    n = sum(1 for f in bm.faces if f.material_index == 1)
    print('RECESS faces dark', n); assert n >= 5, 'ниша не вырезалась'


def paint(bm, faces, uv, mi=0):
    uvl = bm.loops.layers.uv.active
    for f in faces:
        f.material_index = mi; f.smooth = False
        for l in f.loops: l[uvl].uv = uv


def add_box(bm, lo, hi, uv, mi=0):
    fs = box(bm, Vector(lo), Vector(hi)); bmesh.ops.recalc_face_normals(bm, faces=fs); paint(bm, fs, uv, mi); return fs


def add_cyl(bm, center, axis, r, length, uv, segs=8, mi=0):
    """цилиндр вдоль оси axis ('x', 'y', 'z'); возвращает грани"""
    R = {'x': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'y': Matrix.Rotation(math.pi / 2, 4, 'X'), 'z': Matrix()}[axis]
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=length,
                              matrix=Matrix.Translation(Vector(center)) @ R)
    fs = list({f for v in g['verts'] for f in v.link_faces}); paint(bm, fs, uv, mi)
    return fs


def rim(bm, x0, x1, z0, z1, w, y0, y1, uv, uv_rivet):
    """рамка гнезда на стенке, смотрящей в +Y: проём x0…x1, z0…z1, ширина планки w, глубина y0…y1, заклёпки по углам"""
    add_box(bm, (x0 - w, y0, z1), (x1 + w, y1, z1 + w), uv)
    add_box(bm, (x0 - w, y0, z0 - w), (x1 + w, y1, z0), uv)
    add_box(bm, (x0 - w, y0, z0), (x0, y1, z1), uv)
    add_box(bm, (x1, y0, z0), (x1 + w, y1, z1), uv)
    for x in (x0 - w / 2, x1 + w / 2):
        for z in (z0 - w / 2, z1 + w / 2): add_cyl(bm, (x, y1, z), 'y', w * 0.28, 0.01, uv_rivet)


def ring_center(b, co, no):
    """середина вершин на плоскости реза (по габариту — не зависит от густоты вершин)"""
    co, no = Vector(co), Vector(no).normalized()
    P = [v.co for v in b.verts if abs((v.co - co).dot(no)) < 2e-5]
    assert P, 'нет вершин на плоскости'
    return Vector([(min(p[i] for p in P) + max(p[i] for p in P)) / 2 for i in range(3)])


def limb(bm, co, no, radius, seed, name, maxf=4000):
    """рез плоскостью (co, no) в радиусе radius и всё, что связано с гранью у seed по ту сторону"""
    co, no = Vector(co), Vector(no).normalized()
    cut(bm, co, no, lambda c: (c - co).length < radius)
    pl = on_plane(co, no)
    ids = flood(bm, seed, lambda e: pl(e) and (e.verts[0].co - co).length < radius * 1.2)
    print('LIMB', name, 'faces', len(ids), 'of', len(bm.faces))
    assert 20 < len(ids) < maxf, f'{name} не отделилась'
    return take(bm, lambda c, f: f.index in ids)


def split(part, co, no):
    """часть режется плоскостью; возвращает кусок по сторону нормали (из part удаляется)"""
    co, no = Vector(co), Vector(no).normalized()
    cut(part, co, no)
    return take(part, lambda c, f: (c - co).dot(no) > 0)


def done(ident, root, body, bm, mats, budget=10000):
    body.data.materials.clear()
    for m in mats: body.data.materials.append(m)
    set_body(body, bm)
    bpy.context.view_layer.update()
    ms = [o for o in bpy.data.objects if o.type == 'MESH']
    tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    total = sum(tri(o) for o in ms)
    if total > budget:
        big = [o for o in ms if tri(o) >= 400]; small = total - sum(tri(o) for o in big)
        ratio = (budget - 20 - small) / (total - small)
        for o in big:
            md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = ratio; md.use_collapse_triangulate = True
            bpy.context.view_layer.objects.active = o
            with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier='dec')
        print('DECIMATE', total, '->', sum(tri(o) for o in ms))
    for o in ms:
        used = {p.material_index for p in o.data.polygons}
        for i in range(len(o.data.materials) - 1, -1, -1):
            if i not in used: o.data.materials.pop(index=i)
    lo = Vector((9, 9, 9)); hi = -lo
    for o in ms:
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            for i in range(3): lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
    print('SIZE', ident, [round(x, 3) for x in hi - lo], 'zmin', round(lo.z, 3))
    out = f'{ART}/export/{ident}.glb'
    finish(out)
    shutil.copyfile(out, f'{TRIPO}/{ident}/{ident}.glb')
    print('DONE', ident)


def front_patch(ob, x0, x1, z0, z1, name, px=1000):
    """вырезка текстуры с самой модели: прямоугольник x0…x1 × z0…z1 спереди (без света) → материал с этой картинкой"""
    import tempfile
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('_p'); cam.type = 'ORTHO'; cam.ortho_scale = max(x1 - x0, z1 - z0)
    co = bpy.data.objects.new('_p', cam); sc.collection.objects.link(co); sc.camera = co
    co.location = ((x0 + x1) / 2, -6, (z0 + z1) / 2); co.rotation_euler = (math.pi / 2, 0, 0)
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'TEXTURE'
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x = round((x1 - x0) * px); sc.render.resolution_y = round((z1 - z0) * px)
    path = os.path.join(tempfile.mkdtemp(), name + '.png'); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    m = tex_mat(name, path, rough=0.65, metal=0.2)
    img = next(n.image for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'); img.pack()
    os.remove(path); os.rmdir(os.path.dirname(path))
    bpy.data.objects.remove(co); bpy.data.cameras.remove(cam)
    return m


def slab(bm, x0, x1, levels, mi, turn=False, back=None):
    """накладка на заднюю стенку: по уровням z повторяет поверхность (луч с +Y) или лежит на y = back.
    Лицевая грань получает картинку материала mi целиком (turn — повёрнутую на 90°)."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromBMesh(bm)
    def surf(x, z):
        if back is not None: return back
        p = tree.ray_cast(Vector((x, 1.5, z)), Vector((0, -1, 0)))[0]; assert p is not None, (x, z)
        return p.y
    R = []
    for z in levels:
        a, b = surf(x0, z), surf(x1, z)
        R.append([bm.verts.new(p) for p in ((x0, a - 0.008, z), (x1, b - 0.008, z), (x1, b + 0.011, z), (x0, a + 0.011, z))])
    F = []
    for A, B in zip(R, R[1:]): F += [bm.faces.new((A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i])) for i in range(4)]
    F += [bm.faces.new(R[0][::-1]), bm.faces.new(R[-1])]
    bmesh.ops.recalc_face_normals(bm, faces=F)
    uvl = bm.loops.layers.uv.active; z0, z1 = levels[0], levels[-1]
    for f in F:
        f.material_index = mi; f.smooth = False; f.normal_update()
        front = f.normal.y > 0.5
        for l in f.loops:
            u = (l.vert.co.x - x0) / (x1 - x0); v = (l.vert.co.z - z0) / (z1 - z0)
            if turn: u, v = v, u
            l[uvl].uv = (u, v) if front else (0.04 + 0.02 * u, 0.5)


# ---------------------------------------------------------------- химики (общее для уровня 1 и 2)
def flask_glass(bm, col, mi):
    """колбы: шар r ≈ 0,107 и горлышко на оси (±0,29; −0,455) — грани стекла получают материал mi (пальцы темнее)"""
    n = 0
    for f in bm.faces:
        c = f.calc_center_median()
        for sx in (-1, 1):
            d = math.hypot(c.x - sx * 0.29, c.y + 0.455)
            if not (1.075 < c.z < 1.45 and d < (0.06 if c.z > 1.31 else 0.118)): continue
            if (d < 0.095 and c.z > 1.115) or sum(col(f)) / 3 > 0.45 or c.z > 1.31: f.material_index = mi; n += 1
    print('GLASS faces', n); assert n > 200


def chemist_parts(ident, root, body, bm, mats, extra=None, arm_cut=(0.17, 1.30), arm_pivot=(0.26, 1.36)):
    """узлы Arm_L/R (плечо), Leg_L/R → Knee_L/R, HeadPivot; точка SteamOut по верху трубы; всё остальное — Body.
    Колбы — стекло (mats[2]). Вызывать после ниши и правок корпуса; потом done()."""
    col = tex_sampler(mats[0], bm)
    flask_glass(bm, col, 2)
    top = [v.co.copy() for v in bm.verts if v.co.z > 1.77 and abs(v.co.x) > 0.24]
    zt = max(p.z for p in top); ring = [p for p in top if p.z > zt - 0.04]
    steam = Vector(((min(p.x for p in ring) + max(p.x for p in ring)) / 2,
                    (min(p.y for p in ring) + max(p.y for p in ring)) / 2, zt))
    head = boxpart(bm, (-0.175, -0.06, 1.555), (0.175, 0.43, 1.97), 'z', 'HeadPivot', docap=False)
    P = {'body': bm, 'HeadPivot': head}; J = {}
    for S, sx in (('L', -1), ('R', 1)):
        arm = limb(bm, (sx * 0.39, *arm_cut), (0, -0.33, -0.19), 0.17, (sx * 0.29, -0.53, 1.09), f'Arm_{S}', 3500)
        leg = limb(bm, (sx * 0.2, 0.23, 0.632), (0, 0, -1), 0.3, (sx * 0.21, 0.12, 0.02), f'Leg_{S}', 2500)
        hip = ring_center(leg, (0, 0, 0.632), (0, 0, 1))
        shin = split(leg, (0, 0, 0.34), (0, 0, -1))
        kn = ring_center(shin, (0, 0, 0.34), (0, 0, 1))
        J[S] = dict(hip=hip, knee=Vector((kn.x, 0.09, 0.40)), sh=Vector((sx * 0.39, *arm_pivot)))
        P.update({f'Arm_{S}': arm, f'Leg_{S}': leg, f'Knee_{S}': shin})
    strays(P)
    for n, b in P.items(): cap(b, name=n)
    for n, fn in (extra or {}).items(): fn(P[n])
    l, h = bbox(head)
    for S in 'LR':
        node(P[f'Arm_{S}'], f'Arm_{S}', mats, root, J[S]['sh'])
        leg = node(P[f'Leg_{S}'], f'Leg_{S}', mats, root, J[S]['hip'])
        node(P[f'Knee_{S}'], f'Knee_{S}', mats, leg, J[S]['knee'])
        print('JOINTS', S, {k: [round(x, 3) for x in v] for k, v in J[S].items()})
    node(head, 'HeadPivot', mats, root, ((l.x + h.x) / 2, (l.y + h.y) / 2, 1.555))
    empty('SteamOut', root, steam)
    check_open('body', bm)


def plate(bm, lo, hi, face, mi):
    """накладка-коробка lo…hi; на грань face ('+x', '-x', '+y') картинка материала mi целиком, бока — её край"""
    a = 'xyz'.index(face[1]); s = 1 if face[0] == '+' else -1
    u_ax = 1 if a == 0 else 0
    fs = box(bm, Vector(lo), Vector(hi)); bmesh.ops.recalc_face_normals(bm, faces=fs); uvl = bm.loops.layers.uv.active
    for f in fs:
        f.material_index = mi; f.smooth = False; f.normal_update()
        front = f.normal[a] * s > 0.9
        for l in f.loops:
            u = (l.vert.co[u_ax] - lo[u_ax]) / (hi[u_ax] - lo[u_ax]); v = (l.vert.co.z - lo[2]) / (hi[2] - lo[2])
            if face == '-x' or face == '+y': u = 1 - u
            l[uvl].uv = (u, v) if front else (0.03 + 0.02 * u, 0.5)
    return fs

# Герои, шаг 1: сырая модель Tripo, починенная в import_master → игровая сетка 17 900 треугольников по частям,
# развёртка, запекание с мастера: цвет × затенение 2048², нормали 1024². Итог — hero_female.blend / hero_male.blend
# (коллекции Master и Game) и карты в maps/. Шаг 2 — export_hero.py (скелет, гнёзда, анимации, .glb).
#   art/source/lib/brun.sh art/source/hero/build_hero.py female male
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_common import *
import hero_parts as H, hero_qem as Q
from hero_data import JOINTS
TARGET, SIZE, NSIZE = 17900, 2048, 1024
MAPS = os.path.join(HERE, 'maps')
DENS = {'body_head': 2.3, 'hair': .95, 'body_hands': 1.25, 'body_feet': .9, 'cloth_top': 1.05, 'cloth_bottom': .95}


def img_np(im):
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)


def tris(me):
    I = np.empty(len(me.polygons) * 3, np.int32); me.loops.foreach_get('vertex_index', I); return I.reshape(-1, 3)


def node_img(m, kind):
    for l in m.node_tree.links:
        if l.to_socket.name == kind and l.from_node.bl_idname in ('ShaderNodeTexImage', 'ShaderNodeNormalMap'):
            n = l.from_node
            return n if n.bl_idname == 'ShaderNodeTexImage' else n.inputs['Color'].links[0].from_node


def low_mesh(who, hi, J):
    me = hi.data; P, I = verts_np(me), tris(me)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2)
    im = node_img(me.materials[0], 'Base Color').image; T = img_np(im)[::-1, :, :3][::2, ::2]
    L = H.parts(P, I, uv, T, J)
    a = me.attributes.new('part', 'INT', 'FACE'); a.data.foreach_set('value', L.astype(np.int32))
    for nm, k in (('is_top', H.TOP), ('is_bottom', H.BOTTOM)):
        f = me.attributes.new(nm, 'FLOAT', 'FACE'); f.data.foreach_set('value', (L == k).astype(np.float32))
    c = f'{TMP}/{who}_low_{TARGET}.npz'
    if os.path.exists(c): z = np.load(c); P2, I2, L2 = z['P'], z['I'], z['L']
    else: P2, I2, L2 = Q.simplify(P, I, L, H.importance(P, I, L, J), TARGET); np.savez(c, P=P2, I=I2, L=L2)
    m = bpy.data.meshes.new(WHO[who]); m.from_pydata(P2.tolist(), [], I2.tolist()); m.update()
    m.attributes.new('part', 'INT', 'FACE').data.foreach_set('value', L2.astype(np.int32))
    m.polygons.foreach_set('use_smooth', np.ones(len(I2), bool))
    print('LOW', who, len(I2), dict(zip(H.NAMES, np.bincount(L2, minlength=H.N).tolist())))
    return m, P2, I2, L2


def active(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o


def unwrap(ob, P, I, L, J):
    me = ob.data; ch, u = H.charts(P, I, L, J); part = u // 8
    uvl = me.uv_layers.new(name='UVMap'); active(ob)
    fe = {}
    for p in me.polygons:
        for k in p.edge_keys: fe.setdefault(k, []).append(p.index)
    for e in me.edges:
        f = fe[e.key]; e.use_seam = bool(len(f) < 2 or ch[f[0]] != ch[f[1]])
    def sel(mask):
        bpy.ops.object.mode_set(mode='OBJECT')
        me.vertices.foreach_set('select', np.zeros(len(me.vertices), bool)); me.edges.foreach_set('select', np.zeros(len(me.edges), bool))
        me.polygons.foreach_set('select', mask); bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    def get():
        bpy.ops.object.mode_set(mode='OBJECT'); x = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', x); bpy.ops.object.mode_set(mode='EDIT'); return x.reshape(-1, 3, 2)
    na, nb = H.neighbors(I); X = P[I]; area = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1) / 2; isl = np.full(len(I), -1)
    for c in range(len(u)): k = H.components(ch == c, na, nb); isl = np.where(k >= 0, k, isl)
    def bad(x):
        """куски, где развёртка не решилась: схлопнулась, вывернулась или сильно растянута"""
        d1, d2 = x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]; s = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / 2; out = np.zeros(len(I), bool)
        for i in np.unique(isl):
            m = isl == i; A, S = area[m], s[m]; tot = S.sum()
            if tot <= 0 or not np.isfinite(tot): out |= m; continue
            r = np.abs(S) / tot / (A / A.sum()); q = np.average((r < .12) | (r > 8) | (S < 0), weights=A)
            if q > .06: out |= m
        return out
    todo = np.ones(len(I), bool)
    for how in ('MINIMUM_STRETCH', 'ANGLE_BASED', 'CONFORMAL', 'smart'):
        sel(todo)
        if how == 'smart': bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002)
        elif how == 'MINIMUM_STRETCH': bpy.ops.uv.unwrap(method=how, margin=.002, iterations=40)
        else: bpy.ops.uv.unwrap(method=how, margin=.002)
        print('UNWRAP', how, 'кусков', len(np.unique(isl[todo])), end=' ')
        if how != 'smart': todo = bad(get()) & todo
        print('осталось', {H.NAMES[L[isl == i][0]]: int((isl == i).sum()) for i in np.unique(isl[todo])})
        if not todo.any(): break
    sel(np.ones(len(I), bool)); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    uvs = np.empty(len(me.loops) * 2, np.float32); uvl = me.uv_layers.active; uvl.data.foreach_get('uv', uvs); uvs = uvs.reshape(-1, 3, 2)
    w = np.array([DENS.get(H.NAMES[k], 1.0) for k in range(H.N)])[L]; sole = (u[ch] // 8 == H.FEET) & (u[ch] % 8 % 3 == 2); w[sole] *= .6
    uvl.data.foreach_set('uv', (uvs * w[:, None, None]).ravel())
    sel(np.ones(len(I), bool)); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=5 / SIZE, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    uvl = me.uv_layers.active; uvs = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get('uv', uvs); uvs = uvs.reshape(-1, 3, 2)
    d1, d2 = uvs[:, 1] - uvs[:, 0], uvs[:, 2] - uvs[:, 0]; s = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / 2
    X = P[I]; ar = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1) / 2
    print('UV fill', round(float(abs(s).sum()), 3), 'flipped', int((s < 0).sum()), 'bounds', uvs.min().round(3), uvs.max().round(3))
    for k in range(H.N): print('UV px/m', H.NAMES[k], int(SIZE * math.sqrt(abs(s[L == k]).sum() / ar[L == k].sum())))


def lift(hi):
    """цвет мастера в любой точке поверхности"""
    from mathutils.bvhtree import BVHTree
    me = hi.data; P, I = verts_np(me).astype(float), tris(me); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2); T = img_np(node_img(me.materials[0], 'Base Color').image)[::-1, :, :3]; B = BVHTree.FromPolygons(P.tolist(), I.tolist())
    def f(q):
        co, _, i, _ = B.find_nearest(Vector(q)); a, b, c = P[I[i]]; v0, v1, v2 = b - a, c - a, np.array(co) - a; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; k = max(d00 * d11 - d01 * d01, 1e-20); v, w = (d11 * d20 - d01 * d21) / k, (d00 * d21 - d01 * d20) / k
        return H.sample(T, (uv[i] * np.array([1 - v - w, v, w])[:, None]).sum(0))
    return f


FACE = {'female': dict(mirror=((.049, 1.575), (.031, .0175), (.0026, .0043)), freckles=34), 'male': dict(clean=(-.078, 1.400, .026))}      # левый глаз: центр (x, z), полуоси, сдвиг от зеркала правого; clean — пятно на коже


def fingers(who, X, L):
    """0…1 — пальцы ниже костяшек: там перенос с мастера цепляет соседний палец, поэтому цвет ровный, без карты нормалей и затенения"""
    J = JOINTS[who]; z = J['middle0'][2]; a = np.clip((z + .004 - X[..., 2]) / .022, 0, 1); return np.where(np.isfinite(X[..., 0]) & (L == H.HANDS), np.nan_to_num(a * a * (3 - 2 * a)), 0)[..., None]


def retouch(who, C, X, L, hi):
    """правка цвета по месту на теле: полосы между пальцами, смазанный глаз, веснушки. C — цвет атласа, X — точка тела (nan — пусто), L — часть"""
    C = C.copy(); ok = np.isfinite(X[..., 0]); hd = ok & (L == H.HANDS); lw = np.array([.3, .59, .11])
    for k in (1, -1):
        m = hd & (X[..., 0] * k > 0); p, c = X[m], C[m]; l = c @ lw; good = l > np.percentile(l, 45); gp, gc = p[good][::37], c[good][::37]; ref = np.empty_like(c)
        for i in range(0, len(p), 4000): w = np.exp(-((p[i:i + 4000, None] - gp[None]) ** 2).sum(2) / (2 * .022 ** 2)) + 1e-9; ref[i:i + 4000] = w @ gc / w.sum(1, keepdims=True)
        g = fingers(who, X, L)[m]; new = ref * (np.clip(l / (ref @ lw), .89, 1.04)[:, None] * (1 - g) + g); w, n = np.array(JOINTS[who]['wrist']), np.array(JOINTS[who]['middle0']); n = (n - w) / np.linalg.norm(n - w); a = np.clip(((p * np.array([k, 1, 1]) - w) @ n - .006) / .045, 0, 1)[:, None]; C[m] = c * (1 - a) + new * a      # у запястья — цвет мастера, без границы с предплечьем
    F = FACE.get(who, {})
    if 'clean' in F:
        x, z, r = F['clean']; d = np.hypot(X[..., 0] - x, X[..., 2] - z) / r; m = ok & (L == H.TORSO) & (X[..., 1] < .06) & (d < 1); c = C[m]; l = c @ lw; ref = np.median(c[l > np.percentile(l, 40)], 0); a = np.clip((1 - d[m]) / .3, 0, 1)[:, None]; C[m] = c * (1 - a) + ref * np.clip(l / (ref @ lw), .97, 1.03)[:, None] * a; print('CLEAN', int(m.sum()))
    if 'mirror' in F:
        (cx, cz), (rx, rz), (ox, oz) = F['mirror']; e = ((X[..., 0] - cx) / rx) ** 2 + ((X[..., 2] - cz) / rz) ** 2; m = ok & (L == H.HEAD) & (X[..., 1] < -.03) & (e < 1); f = lift(hi); g = np.array([f((ox - q[0], q[1], q[2] + oz)) for q in X[m].astype(float)]); a = np.clip((1 - e[m]) / .25, 0, 1)[:, None]; C[m] = C[m] * (1 - a) + g * a; print('EYE', int(m.sum()))
        rng = np.random.RandomState(7); h = ok & (L == H.HEAD) & (X[..., 1] < -.05); P, n = X[h], 0; mul = np.ones(len(P))
        while n < F['freckles']:
            x, z = rng.normal(0, .034), rng.normal(1.553, .0085)
            if abs(x) > .062 or (abs(x) < .012 and z < 1.548): continue
            r, a = rng.uniform(.0010, .0017), rng.uniform(.07, .15); d = np.hypot(P[:, 0] - x, P[:, 2] - z) / r; mul *= 1 - a * np.clip(1.5 - d, 0, 1); n += 1
        C[h] *= 1 - (1 - mul[:, None]) * np.array([.75, 1, 1.15])
    return C


def bake(who, hi, lo):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False
    w = bpy.data.worlds.new('bake'); sc.world = w; w.light_settings.distance = .10
    hm = hi.data.materials[0]; nt = hm.node_tree; N, K = nt.nodes, nt.links
    out = next(n for n in N if n.bl_idname == 'ShaderNodeOutputMaterial'); bsdf = next(n for n in N if n.bl_idname == 'ShaderNodeBsdfPrincipled')
    for s in ('Metallic', 'Alpha'):
        for l in list(bsdf.inputs[s].links): K.remove(l)
    em = N.new('ShaderNodeEmission'); col = node_img(hm, 'Base Color'); K.new(col.outputs['Color'], em.inputs[0])
    m = bpy.data.materials.new('bake_target'); lo.data.materials.clear(); lo.data.materials.append(m)
    tn = m.node_tree.nodes.new('ShaderNodeTexImage'); m.node_tree.nodes.active = tn; tn.select = True
    bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
    res = {}
    for kind, size, samples in (('EMIT', SIZE, 8), ('NORMAL', SIZE, 8), ('AO', SIZE, 48)):
        t = time.time(); im = bpy.data.images.new(f'{who}_{kind}', size, size, alpha=False, float_buffer=kind != 'EMIT', is_data=kind != 'EMIT'); tn.image = im
        if kind == 'EMIT': K.new(em.outputs[0], out.inputs['Surface'])
        else: K.new(bsdf.outputs[0], out.inputs['Surface'])
        sc.cycles.samples = samples
        kw = dict(normal_space='TANGENT') if kind == 'NORMAL' else {}
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=.0035, max_ray_distance=.008, margin=10, margin_type='EXTEND', **kw)
        res[kind] = img_np(im).copy(); print('BAKED', who, kind, round(time.time() - t, 1), 's', res[kind][..., :3].mean((0, 1)).round(3)); bpy.data.images.remove(im)
    K.new(bsdf.outputs[0], out.inputs['Surface'])
    # сила затенения: там, где части расходятся в движении (пальцы, подмышки, пах), мастер-поза не должна оставлять грязь
    L = np.empty(len(lo.data.polygons), np.int32); lo.data.attributes['part'].data.foreach_get('value', L); f = np.ones(len(L)); f[L == H.HANDS] = .3; f[np.isin(L, [H.ARMS, H.FOREARMS, H.LEGS])] = .55; f[L == H.BOTTOM] = .75
    lo.data.attributes.new('aok', 'FLOAT', 'FACE').data.foreach_set('value', f.astype(np.float32)); N2, K2 = m.node_tree.nodes, m.node_tree.links
    at = N2.new('ShaderNodeAttribute'); at.attribute_name = 'aok'; e2 = N2.new('ShaderNodeEmission'); K2.new(at.outputs['Fac'], e2.inputs['Strength']); K2.new(e2.outputs[0], next(x for x in N2 if x.bl_idname == 'ShaderNodeOutputMaterial').inputs['Surface'])
    im = bpy.data.images.new('aok', SIZE, SIZE, float_buffer=True, is_data=True); tn.image = im; N2.active = tn; hi.select_set(False); sc.cycles.samples = 1
    bpy.ops.object.bake(type='EMIT', use_selected_to_active=False, margin=10, margin_type='EXTEND'); res['K'] = img_np(im)[..., :1].copy(); bpy.data.images.remove(im); lo.data.attributes.remove(lo.data.attributes['aok'])
    # точка тела и часть под каждым пикселем атласа
    lo.data.attributes.new('prt', 'FLOAT', 'FACE').data.foreach_set('value', L.astype(np.float32)); at.attribute_name = 'prt'; ge = N2.new('ShaderNodeNewGeometry'); ad = N2.new('ShaderNodeVectorMath'); ad.inputs[1].default_value = (2, 2, 2); K2.new(ge.outputs['Position'], ad.inputs[0])
    for nm in ('L', 'X'):
        im = bpy.data.images.new(nm, SIZE, SIZE, float_buffer=True, is_data=True); tn.image = im; im.pixels.foreach_set(np.zeros(SIZE * SIZE * 4, np.float32)); N2.active = tn
        if nm == 'X': K2.remove(e2.inputs['Strength'].links[0]); e2.inputs['Strength'].default_value = 1; K2.new(ad.outputs[0], e2.inputs[0])
        bpy.ops.object.bake(type='EMIT', use_selected_to_active=False, margin=10, margin_type='EXTEND'); res[nm] = img_np(im)[..., :3].copy(); bpy.data.images.remove(im)
    res['L'] = np.rint(res['L'][..., 0]).astype(int); res['X'] = np.where(res['X'].max(-1, keepdims=True) > .5, res['X'] - 2, np.nan); lo.data.attributes.remove(lo.data.attributes['prt'])
    return res


def save(arr, name, data=False):
    h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False, is_data=data)
    a = np.ones((h, w, 4), np.float32); a[..., :3] = np.clip(arr[..., :3], 0, 1); im.pixels.foreach_set(a.ravel()); im.update()
    p = os.path.join(MAPS, name + '.png'); im.filepath_raw = p; im.file_format = 'PNG'; im.save(); print('MAP', p, os.path.getsize(p)); bpy.data.images.remove(im)
    im = bpy.data.images.load(p); im.name = name; im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; im.pack(); return im


def game_mat(who, c, n):
    m = bpy.data.materials.new(WHO[who]); nt = m.node_tree; N, K = nt.nodes, nt.links; b = next(x for x in N if x.bl_idname == 'ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = .8; b.inputs['Metallic'].default_value = 0
    t = N.new('ShaderNodeTexImage'); t.image = c; K.new(t.outputs[0], b.inputs['Base Color'])
    t2 = N.new('ShaderNodeTexImage'); t2.image = n; nm = N.new('ShaderNodeNormalMap'); K.new(t2.outputs[0], nm.inputs['Color']); K.new(nm.outputs[0], b.inputs['Normal'])
    m.use_backface_culling = True; return m


for who in args():
    t0 = time.time(); wipe(); sc = bpy.context.scene; J = JOINTS[who]
    hi = import_master(who); me, P, I, L = low_mesh(who, hi, J)
    lo = bpy.data.objects.new(WHO[who], me); sc.collection.objects.link(lo)
    unwrap(lo, P, I, L, J); r = bake(who, hi, lo)
    ao = 1 - (1 - np.clip(r['AO'][..., :1], 0, 1)) * np.clip(r['K'], 0, 1) * (1 - fingers(who, r['X'], r['L'])); print('AO', np.percentile(ao, [1, 10, 50]).round(2))
    c = save(retouch(who, r['EMIT'][..., :3], r['X'], r['L'], hi) * (.5 + .5 * ao), WHO[who] + '_color')
    n = r['NORMAL'][..., :3] * 2 - 1; g = fingers(who, r['X'], r['L']); n = n * (1 - g) + np.array([0, 0, 1]) * g; n = (n[::2, ::2] + n[1::2, ::2] + n[::2, 1::2] + n[1::2, 1::2]) / 4; n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    nm = save(n * .5 + .5, WHO[who] + '_normal', True)
    lo.data.materials.clear(); lo.data.materials.append(game_mat(who, c, nm)); bpy.data.materials.remove(bpy.data.materials['bake_target'])
    for nme, o in (('Master', hi), ('Game', lo)):
        k = bpy.data.collections.new(nme); sc.collection.children.link(k); sc.collection.objects.unlink(o); k.objects.link(o)
    bpy.ops.file.pack_all(); bpy.ops.outliner.orphans_purge(do_recursive=True)
    sc.render.engine = 'BLENDER_EEVEE'; bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, WHO[who] + '.blend'), compress=True)
    cam = simple_stage((600, 780)); T = f'{TMP}/b_{who}_'; out = []
    for tag, o, x in (('m', hi, lo), ('g', lo, hi)):
        o.hide_render = False; x.hide_render = True
        for i, (d, t, s) in enumerate([((0, -1, 0), (0, 0, .875), 1.9), ((1, .8, .5), (0, 0, .875), 1.9), ((.25, -1, .1), (0, 0, 1.58), .45), ((1, -.3, .2), (.35, 0, .78), .4)]):
            out.append(shot(cam, f'{T}{tag}{i}.png', d, t, s))
    montage(out, 4, T + 'cmp.png'); print('READY', who, round(time.time() - t0), 's')

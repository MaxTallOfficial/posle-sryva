# Проверка art/export/yard_sources.glb — рендер запечённого тем же тун-шейдером, что и сборки.
#
# Запуск (из корня репозитория, после export_yard_sources.py):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   двор — все пять вариантов рядом на земле убежища (кадры сверки 1 и 2, стадии, ночь):
#   "$B" -b --factory-startup --python art/source/yard_sources/check_yard_sources.py --python-exit-code 1
#   сверка с Blender по одной модели (открыть её .blend; .glb встаёт на места вариантов, кадр Blender | .glb):
#   "$B" -b art/source/deadwood/deadwood.blend --python art/source/yard_sources/check_yard_sources.py --python-exit-code 1
#   (то же для fence_old/fence_old.blend и pallets/pallets.blend)
#
# Затенение: в запечённом цвете оно уже есть (× (0,5 + 0,5 · AO)); игра его не добавляет. Тун-шейдер превью
# добавляет своё (P_ao) — для запечённых материалов здесь копия группы ToonBaked с P_ao = 0, иначе .glb в рендере
# темнее Blender на 5–7 % (затенение дважды). Остальные числа дня и ночи — те же, что у Toon.
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..')
sys.path.insert(0, SRC)
from lib import toon, preview as P, shelter as SH

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
GLB = os.path.join(ROOT_DIR, 'art', 'export', 'yard_sources.glb')
RENDERS = os.environ.get('YARD_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/props_yard')
VARIANTS = {'deadwood_a': 'deadwood', 'deadwood_b': 'deadwood', 'fence_old_a': 'fence_old',
            'fence_old_b': 'fence_old', 'pallets': 'pallets'}
INNER = {'Body', 'board_pull', 'pallet_bottom', 'pallet_top', 'board_bottom', 'board_top'}
OUTER = {'Details', 'wire_coil'}
rad = math.radians
BLEND = os.path.splitext(os.path.basename(bpy.data.filepath))[0] if bpy.data.filepath else ''
MODE = 'compare' if BLEND in ('deadwood', 'fence_old', 'pallets') else 'yard'


def nn(o):
    return o.name.split('.')[0]


def desc(o):
    for c in o.children:
        yield c
        yield from desc(c)


def toon_baked():
    g = bpy.data.node_groups.get('ToonBaked')
    if g is None:
        g = toon.get_toon().copy()
        g.name = 'ToonBaked'
    return g


def set_mode(night):
    P.set_mode(night)
    src, dst = toon.get_toon(), toon_baked()
    for n in src.nodes:
        if n.name.startswith('P_') and n.name in dst.nodes:
            dst.nodes[n.name].outputs[0].default_value = n.outputs[0].default_value
    dst.nodes['P_ao'].outputs[0].default_value = 0.0


def toonify(new):
    for o in new:
        if o.type == 'MESH' and nn(o) == 'decal':
            o.visible_shadow = False
    for m in list({s.material for o in new if o.type == 'MESH' for s in o.material_slots}):
        nt = m.node_tree
        b = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
        out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
        g = nt.nodes.new('ShaderNodeGroup')
        g.node_tree = toon_baked()
        for k in ('Raster', 'Gloss', 'Rim', 'EmitStrength'):
            g.inputs[k].default_value = 0.0
        bc = b.inputs['Base Color']
        if bc.is_linked:
            nt.links.new(bc.links[0].from_socket, g.inputs['Color'])
        if b.inputs['Normal'].is_linked:
            nt.links.new(b.inputs['Normal'].links[0].from_socket, g.inputs['Normal'])
        sh = g.outputs['Shader']
        if b.inputs['Alpha'].is_linked:                  # декаль: прозрачность из альфы картинки
            tr = nt.nodes.new('ShaderNodeBsdfTransparent')
            mx = nt.nodes.new('ShaderNodeMixShader')
            nt.links.new(b.inputs['Alpha'].links[0].from_socket, mx.inputs[0])
            nt.links.new(tr.outputs[0], mx.inputs[1])
            nt.links.new(sh, mx.inputs[2])
            sh = mx.outputs[0]
            m.surface_render_method = 'BLENDED'
        nt.links.new(sh, out.inputs['Surface'])
        oi = nt.nodes.new('ShaderNodeObjectInfo')
        for i in (1, 2, 3):
            cm = nt.nodes.new('ShaderNodeMath'); cm.operation = 'COMPARE'
            nt.links.new(oi.outputs['Object Index'], cm.inputs[0]); cm.inputs[1].default_value = i
            cm.inputs[2].default_value = 0.1
            ao_ = nt.nodes.new('ShaderNodeOutputAOV'); ao_.aov_name = 'm%d' % i
            nt.links.new(cm.outputs[0], ao_.inputs['Value'])


def import_glb():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    new = [o for o in bpy.data.objects if o not in before]
    roots = {nn(o): o for o in new if o.parent is None}
    print('IMPORTED roots', sorted(roots))
    assert set(roots) == set(VARIANTS), roots
    toonify(new)
    nodes = {v: {nn(o): o for o in desc(r)} for v, r in roots.items()}
    return new, roots, nodes


def outline(roots, nodes, idx_of):
    coll = bpy.data.collections.get('Outlined') or bpy.data.collections.new('Outlined')
    if coll.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    for v in roots:
        for name, o in nodes[v].items():
            if o.type != 'MESH':
                continue
            o.pass_index = idx_of(v) if name in INNER | OUTER else 0
            if name in INNER and o.name not in coll.objects:
                coll.objects.link(o)


def meshes(nodes, v, names=None):
    return [o for k, o in nodes[v].items() if o.type == 'MESH' and k != 'decal' and (names is None or k in names)]


def stage(nodes, v, body, decal):
    for k, o in nodes[v].items():
        if o.type != 'MESH':
            continue
        o.hide_render = (not decal) if k == 'decal' else (not body)


def bbox(objs):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def box_blur(a, r):
    k = 2 * r + 1
    for ax in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[ax] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax)
        a = (np.take(c, range(k, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - k), axis=ax)) / k
    return a


def erode(m, n):
    for _ in range(n):
        m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    return m


def px_box(objs, pad=4):
    lo, hi = bbox(objs)
    pts = [P.to_pixels(Vector((x, y, z))) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    W, H = bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y
    x0 = max(0, min(p[0] for p in pts) - pad); x1 = min(W, max(p[0] for p in pts) + pad)
    y0 = max(0, min(p[1] for p in pts) - pad); y1 = min(H, max(p[1] for p in pts) + pad)
    return x0, y0, x1, y1


def gray(a):
    rgba = np.ones(a.shape + (4,), np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = np.clip(a, 0, 1)
    return rgba


def hero_setup():
    P.ST['cam'] = bpy.data.objects['Cam']
    P.ST['sun'] = bpy.data.lights['Sun']
    P.ST['bg'] = bpy.context.scene.world.node_tree.nodes['Background']
    P.ST['night_lights'] = [(bpy.data.lights[n], 0.0, e) for n, e in (('Lantern', 450.0), ('Aura', 55.0))
                            if n in bpy.data.lights]


# ======================================================================================================
if MODE == 'yard':
    OUT = os.path.join(RENDERS, 'yard_sources')
    os.makedirs(OUT, exist_ok=True)
    path = lambda n: os.path.join(OUT, n + '.png')
    sc = P.setup_scene((1920, 1080), 32)
    SH.make_shelter_ground()
    new, roots, nodes = import_glb()
    LAYOUT = {'deadwood_b': (-5.5, 0.35), 'deadwood_a': (-2.75, 0.0), 'fence_old_a': (0.0, 0.40),
              'fence_old_b': (3.0, 0.40), 'pallets': (5.7, 0.0)}
    for v, (x, y) in LAYOUT.items():
        roots[v].location = (x, y, 0.0)
    bpy.context.view_layer.update()
    CENTER = Vector((0.1, 0.25, 0.25))

    # рывок: доска board_pull а на рабочем угле, руки героя — у её верхнего конца
    bp = nodes['fence_old_a']['board_pull']
    BP0 = bp.matrix_basis.copy()

    def pull(deg):
        bp.matrix_basis = BP0 @ Matrix.Rotation(rad(deg), 4, 'X')
        bpy.context.view_layer.update()

    def use_of(v):
        u = nodes[v]['use']
        loc = u.matrix_world.translation.copy()
        fwd = u.matrix_world.to_3x3() @ Vector((0, -1, 0))
        return loc, fwd

    pull(65)
    vs = [bp.matrix_world @ p.co for p in bp.data.vertices]
    top = min(vs, key=lambda p: p.y)                     # верхний конец доски — ближе всех к герою
    la, fa = use_of('fence_old_a')
    HERO_A = SH.make_hero_posed(la, la + fa, hands=top + Vector((0.03, -0.04, 0.02)), lean_deg=14)
    pull(0)
    lb, fb = use_of('fence_old_b')
    hb, _ = bbox([nodes['fence_old_b']['board_pull']])
    HERO_B = SH.make_hero_posed(lb, lb + fb, hands=(hb + _) / 2 + Vector((0, -0.05, 0)), lean_deg=10)
    HEROES = {'a': HERO_A, 'b': HERO_B}
    HZ = {k: h.location.z for k, h in HEROES.items()}

    def heroes(*show):
        for k, h in HEROES.items():
            h.location.z = HZ[k] if k in show else -50
        bpy.context.view_layer.update()

    idx = {v: (1 if i % 2 == 0 else 3) for i, v in enumerate(LAYOUT)}
    P.setup_outline([])                                  # Freestyle: внутренние линии только у коллекции Outlined
    outline(roots, nodes, lambda v: idx[v])
    hero_objs = [HERO_A] + list(desc(HERO_A)) + [HERO_B] + list(desc(HERO_B))
    for o in hero_objs:
        if o.type == 'MESH':
            o.pass_index = 2
            if o.name not in bpy.data.collections['Outlined'].objects:
                bpy.data.collections['Outlined'].objects.link(o)
    PASS = {o.name: o.pass_index for o in bpy.data.objects if o.type == 'MESH'}

    def contour(on):
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.pass_index = PASS.get(o.name, 0) if on else 0
        sc.render.use_freestyle = on

    def all_stage(body=True, decal=False):
        for v in LAYOUT:
            stage(nodes, v, body, decal)
        pull(0)

    # ---------- кадр сверки 1: 20 м, игровая камера, без контура; ч/б и размытая копия, замер по вариантам ----------
    all_stage()
    heroes()
    set_mode(False)
    contour(False)
    P.frame(20.0, CENTER)
    P.render(path('01_yard20_noline'))
    ALLM = [o for v in LAYOUT for o in meshes(nodes, v)]
    P.silhouette(True, keep=ALLM)
    P.render(path('_sil'))
    P.silhouette(False)
    set_mode(False)
    contour(False)
    img = P._load(path('01_yard20_noline'))[:, :, :3]
    sil = P._load(path('_sil'))[:, :, :3].mean(axis=2) < 0.5
    os.remove(path('_sil'))
    Y = luma(img)
    Yb = box_blur(Y, 6)
    P._save(gray(Y), path('01_yard20_noline_bw'))
    P._save(gray(Yb), path('01_yard20_noline_bw_blur'))
    print('BW 20 m без контура, .glb (Rec.709 по sRGB; трава — перед вещью на солнце, медиана)')
    rows = []
    for v in LAYOUT:
        x0, y0, x1, y1 = px_box(meshes(nodes, v))
        m = np.zeros_like(sil)
        m[y0:y1, x0:x1] = sil[y0:y1, x0:x1]
        lo, hi = bbox(meshes(nodes, v))
        # трава: полоса перед вещью (к камере), в стороне от её тени
        g0 = P.to_pixels(Vector((lo.x, lo.y - 1.6, 0)))
        g1 = P.to_pixels(Vector((hi.x, lo.y - 0.5, 0)))
        gx0, gx1 = sorted((g0[0], g1[0]))
        gy0, gy1 = sorted((g0[1], g1[1]))
        gm = np.zeros_like(sil)
        gm[gy0:gy1, gx0:gx1] = True
        gm &= ~sil
        g, gb = float(np.median(Y[gm])), float(np.median(Yb[gm]))
        o_med = float(np.median(Y[m]))
        me = erode(m, 4)
        ob_med = float(np.median(Yb[me])) if me.any() else float('nan')
        rows.append((v, o_med, g, ob_med, gb))
        print('BW_GLB %-12s obj median %5.1f p25 %5.1f | grass %5.1f | contrast %+5.1f%% | blurred obj %5.1f grass '
              '%5.1f contrast %+5.1f%%' % (v, o_med * 255, np.percentile(Y[m], 25) * 255, g * 255,
                                           (o_med / g - 1) * 100, ob_med * 255, gb * 255, (ob_med / gb - 1) * 100))
    # крупно: полоса с вещами, цвет / ч/б / размытая, ×2
    x0, y0, x1, y1 = px_box(ALLM, pad=30)
    strip = [img[y0:y1, x0:x1], np.repeat(Y[y0:y1, x0:x1, None], 3, 2), np.repeat(Yb[y0:y1, x0:x1, None], 3, 2)]
    sep = np.ones((8, x1 - x0, 3), np.float32)
    st = np.concatenate([strip[0], sep, strip[1], sep, strip[2]], axis=0)
    st = np.repeat(np.repeat(st, 2, axis=0), 2, axis=1)
    P._save(np.concatenate([st, np.ones(st.shape[:2] + (1,), np.float32)], axis=2), path('01_yard20_noline_crop_x2'))

    # ---------- кадр сверки 2: забор а из .glb, 8 м — герой у use, доска на 65°, скрутка у руки; б — тот же кадр ----------
    contour(True)
    tiles = []
    for v, k in (('fence_old_a', 'a'), ('fence_old_b', 'b')):
        all_stage()
        if v == 'fence_old_a':
            pull(65)
        heroes(k)
        P.frame(8.0, roots[v].location + Vector((0.3, -0.2, 0.5)))
        P.render(path('_pull_' + k))
        tiles.append(path('_pull_' + k))
        cb = px_box([nodes[v]['board_pull'], nodes[v]['wire_coil']] + [o for o in hero_objs if o.type == 'MESH'
                    and o.location.z > -40 and o.hide_render is False], pad=60)
        P.crop(path('_pull_' + k), path('_pullc_' + k), cb, 2)
    P.montage(tiles, 2, path('02_fence_pull_8m_a65_b'))
    P.montage([path('_pullc_a'), path('_pullc_b')], 2, path('02_fence_pull_8m_crop_x2'))
    for f_ in os.listdir(OUT):
        if f_.startswith('_pull'):
            os.remove(os.path.join(OUT, f_))
    # то же без контура (в игре контур — только при наведении)
    all_stage()
    pull(65)
    heroes('a')
    contour(False)
    P.frame(8.0, roots['fence_old_a'].location + Vector((0.3, -0.2, 0.5)))
    P.render(path('02c_fence_pull_8m_a65_noline'))
    contour(True)

    # ---------- двор 14 м днём с контуром, стадии, ночь ----------
    all_stage()
    heroes()
    P.frame(14.0, CENTER)
    P.render(path('03_yard14_day'))
    stage_tiles = [path('03_yard14_day')]
    all_stage()                                          # промежуточная: поддонов один, доски забора сорваны
    for k_ in ('pallet_top',):
        nodes['pallets'][k_].hide_render = True
        for o in desc(nodes['pallets'][k_]):
            o.hide_render = True
    for v in ('fence_old_a', 'fence_old_b'):
        nodes[v]['board_pull'].hide_render = True
    P.render(path('_st1'))
    stage_tiles.append(path('_st1'))
    all_stage(body=False, decal=True)
    P.render(path('_st0'))
    stage_tiles.append(path('_st0'))
    P.montage(stage_tiles, 1, path('04_yard14_stages_full_mid_end'))
    for f_ in ('_st1', '_st0'):
        os.remove(path(f_))
    all_stage()
    heroes('a')
    set_mode(True)
    P.frame(20.0, CENTER)
    P.render(path('05_yard20_night'))
    set_mode(False)
    print('CHECK YARD DONE')

# ======================================================================================================
else:
    MODEL = BLEND
    OUT = os.path.join(RENDERS, MODEL)
    path = lambda n: os.path.join(OUT, n + '.png')
    sc = bpy.context.scene
    hero_setup()
    own = [v for v, m in VARIANTS.items() if m == MODEL]
    src_roots = {o['variant_root']: o for o in bpy.data.objects if o.get('variant_root') and o.get('model') == MODEL}
    SRC_MESH = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('model') == MODEL and not o.get('decal')]
    SRC_DEC = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('model') == MODEL and o.get('decal')]
    new, roots, nodes = import_glb()
    for v in list(roots):
        if v not in own:
            for o in [roots[v]] + list(desc(roots[v])):
                bpy.data.objects.remove(o, do_unlink=True)
            del roots[v], nodes[v]
    for v in own:
        roots[v].matrix_world = src_roots[v].matrix_world @ roots[v].matrix_world
    bpy.context.view_layer.update()
    outline(roots, nodes, lambda v: 1 + 2 * own.index(v))
    hero = bpy.data.objects['HeroDummy']
    hz = hero.location.z
    GLBM = [o for v in own for o in meshes(nodes, v)]

    def show(which):
        for o in SRC_MESH:
            o.hide_render = which != 'blender'
        for o in SRC_DEC:
            o.hide_render = True
        for v in own:
            stage(nodes, v, which == 'glb', False)
        bpy.context.view_layer.update()

    def compare(tag, width, target, night=False):
        """Кадр Blender и кадр .glb; по маске вещи (сужена на 3 px) — медиана отношения яркостей .glb / Blender
        и медиана яркости светлой половины (дерево) в обоих."""
        set_mode(night)
        P.frame(width, target)
        show('blender')
        P.render(path('_cmp_bl'))
        show('glb')
        P.render(path('glb_' + tag))
        P.silhouette(True, keep=GLBM)
        P.render(path('_cmp_sil'))
        P.silhouette(False)
        set_mode(night)
        a = luma(P._load(path('_cmp_bl'))[:, :, :3])
        b = luma(P._load(path('glb_' + tag))[:, :, :3])
        m = erode(P._load(path('_cmp_sil'))[:, :, :3].mean(axis=2) < 0.5, 3)
        ratio = np.median(b[m] / np.maximum(a[m], 1e-3))
        lt = a[m] >= np.median(a[m])
        print('CMP %s %-22s .glb/Blender median ratio %.3f (%+.1f%%) | light half: Blender %.1f .glb %.1f (%+.1f%%)' % (
            MODEL, tag, ratio, (ratio - 1) * 100, np.median(a[m][lt]) * 255, np.median(b[m][lt]) * 255,
            (np.median(b[m][lt]) / np.median(a[m][lt]) - 1) * 100))
        P.montage([path('_cmp_bl'), path('glb_' + tag)], 2, path('cmp_blender_glb_' + tag))
        for f_ in ('_cmp_bl', '_cmp_sil'):
            os.remove(path(f_))

    hero.location.z = -50
    for v in own:
        lo, hi = bbox(meshes(nodes, v))
        c = (lo + hi) / 2
        compare('closeup_' + v[-1] if len(own) > 1 else 'closeup', max(hi.x - lo.x, hi.y - lo.y) + 0.9,
                Vector((c.x, c.y, (lo.z + hi.z) / 2)))
    lo, hi = bbox(GLBM)
    C = (lo + hi) / 2
    compare('8m_day', 8.0, Vector((C.x, C.y, 0.3)))
    compare('20m_night', 20.0, Vector((C.x, C.y, 0.2)), night=True)
    set_mode(False)
    hero.location.z = hz
    print('CHECK COMPARE DONE', MODEL)

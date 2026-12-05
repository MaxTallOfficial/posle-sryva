# Ресурсы двора убежища одним контейнером: валежник (deadwood_a, deadwood_b), старый забор (fence_old_a,
# fence_old_b), стопка поддонов (pallets) — общий атлас и общий лист декалей, один файл art/export/yard_sources.glb.
#
# Запуск (из корня репозитория; сначала три сборки — они сохраняют .blend):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b --factory-startup --python art/source/deadwood/build_deadwood.py --python-exit-code 1
#   "$B" -b --factory-startup --python art/source/fence_old/build_fence_old.py --python-exit-code 1
#   "$B" -b --factory-startup --python art/source/pallets/build_pallets.py --python-exit-code 1
#   "$B" -b --factory-startup --python art/source/yard_sources/export_yard_sources.py --python-exit-code 1
#   "$B" -b --factory-startup --python art/source/yard_sources/check_yard_sources.py --python-exit-code 1
# Превью карт и отчёт о .glb — в YARD_RENDERS/yard_sources/maps (по умолчанию временная папка сборщика).
#
# Как печём. Объекты трёх моделей подгружаются из их .blend; каждая модель вместе со своими пустышками узора
# (pv.space, у поддонов ещё pv.space_top) разносится на 30 м от соседей — затенение не переходит с вещи на вещь,
# узор не меняется. Верхний поддон на время запекания уезжает ещё на 40 м (на стадии 1 настил нижнего не тёмный).
# Развёртка: ветки валежника и проволока — по топологии (до удаления днищ), доски и брусья — лентой
# (lib/unwrap_strips), остальное — smart project; общий масштаб островов, вес 'uvw', упаковка в один атлас 1024.
# Запекание — lib/bake_clean.py: цвет × (0,5 + 0,5 · затенение) в 1024, нормали 512.
#
# ---------------------------------------------------------------------------------------------------------------
# Договор с игрой (Babylon.js). Оси glTF: +Y вверх, перёд (сторона к камере, юг) — +Z (в Blender −Y).
# В файле пять корневых узлов, все в начале координат, без поворота, игровой масштаб; корень — на земле в центре
# вещи. Корень — прототип: игра клонирует его (instantiateHierarchy) и ставит клон куда нужно.
# Имена корней уникальны; имена узлов и пустышек внутри — одинаковые у разных вариантов (Body, use …).
# Как найти узел варианта: сначала корень по имени, потом потомка по имени только внутри него:
#   const root = container.rootNodes[0].getChildren(n => n.name === 'fence_old_a')[0]   // под __root__ загрузчика
#   const use  = root.getDescendants(false, n => n.name === 'use')[0]
# (не scene.getNodeByName('use') — он вернёт первый попавшийся вариант).
# Материалы: yard_sources — все сетки всех вариантов (атлас 1024: цвет × затенение; нормали 512);
#            yard_decals — все узлы decal (лист 1024 × 512 с альфой, alphaMode BLEND, без теней).
#   deadwood_a  — охапка сухих веток у корней, 1,6 × 0,4 × 0,9 м; deadwood_b — жердь с сучьями, 2,5 × 0,3 × 0,5 м.
#                 Body; Details (общий внешний контур с Body, без внутренних линий); decal — «собран» (1,6 × 0,9 /
#                 2,6 × 0,65 м); use. Проходим, столкновений нет. Сбор — общий «сбор руками».
#   fence_old_a — ровная секция; fence_old_b — покосившаяся. 2 × 1,1 × 0,15 м, ставятся вплотную через 2 м.
#                 Body; board_pull — доска у правого (восточного) столбика: шарнир на верхнем заднем ребре верхней
#                 прожилины, рывок — поворот вокруг локальной X на +θ, рабочий угол 60–70° (у б — висящая доска,
#                 шарнир в петле проволоки, качать вокруг локальной Z); wire_coil — скрутка с хвостом на правом
#                 столбике, шарнир на оси столбика (размотать — вращать вокруг локальной Y glTF, это ось столбика);
#                 Details — проволока; decal — «разобрана» (2 × 0,5 м); use; fx_dust.
#   pallets     — стопка из двух поддонов 1,2 × 0,8 × 0,30 м. pallet_bottom → board_bottom; pallet_top → board_top
#                 (доски — дети своих поддонов; шарнир на северной лаге, оторвать — локальная X на −θ);
#                 decal — «нет» (1,5 × 1,125 м); use; step_top; step_bottom.
# Пустышка use: где стоят ступни героя; его перёд — ось +Z пустышки в glTF.
# Подробно (положения, стадии) — в отчёте yard_sources_glb_report.json и в заголовках сборок моделей.
import bpy, bmesh, os, sys, json, math, struct
import numpy as np
from mathutils import Matrix, Vector

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'faces', 'check_mower')]:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..')
sys.path.insert(0, SRC)
from lib import bake as BK, unwrap_strips as US, bake_clean as BC

NAME = 'yard_sources'
ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PREVIEW = os.path.join(os.environ.get('YARD_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/props_yard'),
                       NAME, 'maps')
OUT_GLB = os.path.join(ROOT_DIR, 'art', 'export', NAME + '.glb')
SIZE, NSIZE = 1024, 512
os.makedirs(PREVIEW, exist_ok=True)
vl = bpy.context.view_layer
sc = bpy.context.scene

MODELS = {   # модель: (варианты, узлы по порядку — родители раньше детей, родители узлов, сдвиг на время запекания)
    'deadwood': (('deadwood_a', 'deadwood_b'), ['Body', 'Details'], {}, Vector((0.0, 0.0, 0.0))),
    'fence_old': (('fence_old_a', 'fence_old_b'), ['Body', 'board_pull', 'wire_coil', 'Details'], {},
                  Vector((0.0, 30.0, 0.0))),
    'pallets': (('pallets',), ['pallet_bottom', 'pallet_top', 'board_bottom', 'board_top'],
                {'board_bottom': 'pallet_bottom', 'board_top': 'pallet_top'}, Vector((0.0, 60.0, 0.0))),
}
# лист декалей 1024 × 512 (строки сверху): слева валежник (512 × 384, а — строки 0–256, б — 256–384) и забор
# (512 × 128 снизу), справа поддоны (512 × 384); правый нижний угол 512 × 128 свободен
DEC_W, DEC_H = 1024, 512
DEC_PLACE = {'deadwood': ('deadwood_decal', 0, 0), 'fence_old': ('fence_old_decal', 0, 384),
             'pallets': ('pallets_decal', 512, 0)}

# ---------- 1. подгрузить три модели ----------
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
LOADED = {}
for model in MODELS:
    path = os.path.join(SRC, model, model + '.blend')
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    new = [o for o in bpy.data.objects if o not in before]
    coll = bpy.data.collections.new('Src_' + model)
    sc.collection.children.link(coll)
    keep = [o for o in new if o.get('model') == model or o.name.startswith('pv.space')]
    for o in keep:
        coll.objects.link(o)
    for o in new:
        if o not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
    spaces = [o for o in keep if o.name.startswith('pv.space')]
    LOADED[model] = dict(objs=keep, spaces=spaces)
    for o in keep:
        o.name = 'src.%s.%s' % (model, o.name)
    print('LOADED', model, len(keep), 'objects; spaces', [o.name for o in spaces])
vl.update()

# разнести модели (корни вариантов и пустышки узора двигаются вместе)
for model, (variants, tree, parent, off) in MODELS.items():
    T = Matrix.Translation(off)
    for o in LOADED[model]['objs']:
        if o.parent is None and (o.get('variant_root') or o in LOADED[model]['spaces']):
            o.matrix_world = T @ o.matrix_world
vl.update()


def by_variant(v, key):
    return [o for o in bpy.data.objects if o.get('variant') == v and o.get(key)]


PARTS, PIVOTS, EMPTIES, DECALS, ROOTS, VMODEL = {}, {}, {}, {}, {}, {}
ALL_PARTS = []
for model, (variants, tree, parent, off) in MODELS.items():
    for v in variants:
        VMODEL[v] = model
        ROOTS[v] = [o for o in bpy.data.objects if o.get('variant_root') == v][0]
        PARTS[v] = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('variant') == v and o.get('node') in tree]
        DECALS[v] = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('variant') == v and o.get('decal')][0]
        PIVOTS[v] = {o['export_node']: o for o in by_variant(v, 'export_node')}
        EMPTIES[v] = {o['export_empty']: o for o in by_variant(v, 'export_empty')}
        stray = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('variant') == v and not o.get('decal')
                 and o.get('node') not in tree]
        assert not stray, (v, [o.name for o in stray])
        ALL_PARTS += PARTS[v]
        print('VARIANT', v, 'PARTS', len(PARTS[v]), 'PIVOTS', sorted(PIVOTS[v]), 'EMPTIES', sorted(EMPTIES[v]))


# ---------- 2. развёртка ----------
def uv_branch(obj, max_len=0.22):
    """Ветка по её топологии (rings + 1 колец по sides вершин, потом центры изломов): бок — прямоугольные куски до
    max_len (u — вдоль оси, v — по окружности от самой нижней образующей, её с камеры не видно; днища потом
    удаляются с краёв прямоугольника, остров остаётся целым), торцы — проекция поперёк оси."""
    S_, R_ = int(obj['sides']), int(obj['rings'])
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    nring = (R_ + 1) * S_
    ring = [[bm.verts[i * S_ + k].co.copy() for k in range(S_)] for i in range(R_ + 1)]
    cen = [sum(r, Vector()) / S_ for r in ring]
    mw = obj.matrix_world.to_3x3()
    low = [sum((mw @ (ring[i][k] - cen[i])).z for i in range(R_ + 1)) for k in range(S_)]
    ks = min(range(S_), key=lambda k: low[k])
    L = sum((cen[i + 1] - cen[i]).length for i in range(R_))
    n = max(1, int(math.ceil(L / max_len)))
    cut = sorted({0, R_} | {int(round(R_ * j / n)) for j in range(1, n)})
    chunk = {}
    for a_, b_ in zip(cut, cut[1:]):
        circ = sum(sum((ring[i][(k + 1) % S_] - ring[i][k]).length for k in range(S_)) for i in range(a_, b_ + 1))
        circ /= (b_ - a_ + 1)
        u = [0.0]
        for i in range(a_, b_):
            u.append(u[-1] + (cen[i + 1] - cen[i]).length)
        for i in range(a_, b_):
            chunk[i] = (a_, u, circ)
    for f in bm.faces:
        idx = [v.index for v in f.verts]
        if all(i < nring for i in idx) and len(idx) == 4 and len({i // S_ for i in idx}) == 2:
            a_, u, circ = chunk[min(i // S_ for i in idx)]
            rel = [(i % S_ - ks) % S_ for i in idx]
            wrap = max(rel) == S_ - 1 and 0 in rel
            for l in f.loops:
                vi = l.vert.index
                r_ = (vi % S_ - ks) % S_
                if wrap and r_ == 0:
                    r_ = S_
                l[uvl].uv = (u[vi // S_ - a_], circ * r_ / S_)
        else:
            for l in f.loops:
                l[uvl].uv = (l.vert.co.y, l.vert.co.z)
    bm.to_mesh(me)
    bm.free()


def uv_tube(obj, max_len=0.45):
    """Проволока по топологии geo.bm_tube: бок — прямоугольные куски до max_len, торцы — плоская проекция."""
    S_, R_ = int(obj['sides']), int(obj['rings'])
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    nring = (R_ + 1) * S_
    ring = [[bm.verts[i * S_ + k].co.copy() for k in range(S_)] for i in range(R_ + 1)]
    cen = [sum(r, Vector()) / S_ for r in ring]
    circ = sum((ring[0][(k + 1) % S_] - ring[0][k]).length for k in range(S_))
    L = sum((cen[i + 1] - cen[i]).length for i in range(R_))
    n = max(1, int(math.ceil(L / max_len)))
    cut = sorted({0, R_} | {int(round(R_ * j / n)) for j in range(1, n)})
    chunk = {}
    for a_, b_ in zip(cut, cut[1:]):
        u = [0.0]
        for i in range(a_, b_):
            u.append(u[-1] + (cen[i + 1] - cen[i]).length)
        for i in range(a_, b_):
            chunk[i] = (a_, u)
    for f in bm.faces:
        idx = [v.index for v in f.verts]
        if all(i < nring for i in idx) and len(idx) == 4 and len({i // S_ for i in idx}) == 2:
            a_, u = chunk[min(i // S_ for i in idx)]
            rel = [i % S_ for i in idx]
            wrap = max(rel) == S_ - 1 and 0 in rel
            for l in f.loops:
                vi = l.vert.index
                r_ = vi % S_
                if wrap and r_ == 0:
                    r_ = S_
                l[uvl].uv = (u[vi // S_ - a_], circ * r_ / S_)
        else:
            nrm = f.normal
            ax = Vector((1, 0, 0)) if abs(nrm.x) < 0.9 else Vector((0, 1, 0))
            e1 = nrm.cross(ax).normalized()
            e2 = nrm.cross(e1)
            for l in f.loops:
                l[uvl].uv = (l.vert.co.dot(e1), l.vert.co.dot(e2))
    bm.to_mesh(obj.data)
    bm.free()


def unwrap_all(copies, margin):
    topo = []
    for c in copies:
        me = c.data
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        uv = me.uv_layers.new(name='UVMap')
        me.uv_layers.active = uv
        uv.active_render = True
        if c.get('tube'):
            uv_tube(c)
            topo.append(c)
        elif c.get('beam') and c['model'] == 'deadwood':
            uv_branch(c)
            topo.append(c)
    before = after = 0
    for c in copies:                                     # днища и грани 'cull' — после развёртки по топологии
        a, b = BK.cull_hidden(c)
        before += a; after += b
    print('CULL faces', before, '->', after)
    beams = [c for c in copies if c.get('beam') and c not in topo]
    others = [c for c in copies if not c.get('beam') and c not in topo]
    for c in beams:
        US.mark_strip_seams(c)
    for group, how in ((beams, 'unwrap'), (others, 'smart')):
        if not group:
            continue
        US._select(group)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        if how == 'unwrap':
            bpy.ops.uv.unwrap(method='CONFORMAL', margin=0.0)
        else:
            bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0,
                                     correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    US._select(copies)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    US._apply_weights(copies, 0.2)
    US._select(copies)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(**BK._op_props(bpy.ops.uv.pack_islands, rotate=True, rotate_method='ANY', scale=True,
                                           margin_method='ADD', margin=margin, shape_method='CONCAVE'))
    bpy.ops.object.mode_set(mode='OBJECT')
    for c in copies:
        for e in c.data.edges:
            e.use_seam = False
    return BK.uv_fill(copies)


copies = BK.make_copies(ALL_PARTS, coll_name='Bake_' + NAME)
fill = unwrap_all(copies, margin=0.0025)
print('ATLAS FILL %.1f%%' % (fill * 100))
dens = {}
for c in copies:
    key = '%s/%s' % (c['variant'], c['node'])
    dens.setdefault(key, {}).setdefault(c['src'].split('.')[2], []).append(BK.texel_density(c, SIZE))
TEXEL = {n: {k: int(sum(v) / len(v)) for k, v in d.items()} for n, d in dens.items()}
print('TEXEL px/m', json.dumps(TEXEL, ensure_ascii=False))

# ---------- 3. запекание ----------
space_top = [o for o in bpy.data.objects if o.get('space_for') == 'pallet_top'][0]
away = Matrix.Translation((40.0, 0.0, 0.0))
tops = [c for c in copies if c['node'] in ('pallet_top', 'board_top')]
for o in tops + [space_top]:
    o.matrix_world = away @ o.matrix_world
vl.update()
img_col, img_nrm = BC.bake_atlas_clean(copies, SIZE, NAME, preview_dir=PREVIEW, normal_size=NSIZE, ao_dist=0.22)
for o in tops + [space_top]:
    o.matrix_world = away.inverted() @ o.matrix_world
vl.update()


def soften_ao(copies, mixes):
    """Затенение тонких деталей слабее: проволока в 7 мм от доски и тонкие сучья в охапке по запечённому AO темнели
    на 30–40 % (в Blender их почти не затеняет), проволока на 8 м выходила чёрной. Для островов этих копий цвет
    пересчитывается: основа = цвет / (0,5 + 0,5·AO), итог = основа × (1 − mix + mix·AO). mixes — {копия: mix}."""
    ao_img = bpy.data.images[NAME + '_ao']
    w, h = img_col.size
    col = np.empty(w * h * 4, np.float32); img_col.pixels.foreach_get(col); col = col.reshape(h, w, 4)
    ao = np.empty(w * h * 4, np.float32); ao_img.pixels.foreach_get(ao); ao = ao.reshape(h, w, 4)[..., 0]
    mix = np.full((h, w), 0.5, np.float32)
    for c, mx in mixes.items():
        me = c.data
        me.calc_loop_triangles()
        uvl = me.uv_layers.active.data
        m = np.zeros((h, w), bool)
        for t in me.loop_triangles:
            P_ = np.array([uvl[li].uv[:] for li in t.loops]) * (w, h)
            x0, y0 = np.floor(P_.min(0)).astype(int) - 1
            x1, y1 = np.ceil(P_.max(0)).astype(int) + 1
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
            if x1 <= x0 or y1 <= y0:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
            (ax, ay), (bx, by), (cx, cy) = P_
            d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(d) < 1e-9:
                continue
            l1 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / d
            l2 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / d
            l3 = 1 - l1 - l2
            e = 1.0 / max(abs(d), 1.0) ** 0.5                 # полпикселя запаса по краю
            m[y0:y1, x0:x1] |= (l1 >= -e) & (l2 >= -e) & (l3 >= -e)
        for _ in range(8):                                   # поле запекания
            m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
        mix[m] = np.minimum(mix[m], mx)
    sel = mix < 0.5
    base = col[..., :3] / (0.5 + 0.5 * np.clip(ao, 0, 1))[..., None]
    new = base * ((1 - mix) + mix * np.clip(ao, 0, 1))[..., None]
    col[..., :3] = np.where(sel[..., None], np.clip(new, 0, 1), col[..., :3])
    img_col.pixels.foreach_set(col.ravel())
    img_col.update()
    BK.save_png(img_col, os.path.join(PREVIEW, NAME.lower() + '_albedo.png'))
    img_col.pack()
    print('SOFT AO pixels %.1f%% of atlas' % (sel.mean() * 100))


soften_ao(copies, {**{c: 0.2 for c in copies if c.get('tube')},
                   **{c: 0.3 for c in copies if c['model'] == 'deadwood' and c['node'] == 'Details'}})
M_ATLAS = BK.atlas_material(NAME, img_col, img_nrm)


# ---------- 4. общий лист декалей ----------
def img_arr(img):
    w, h = img.size
    buf = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape(h, w, 4)[::-1]                    # строка 0 — верх


sheet = np.zeros((DEC_H, DEC_W, 4), np.float32)
DEC_UV = {}
for model, (iname, x0, y0) in DEC_PLACE.items():
    a = img_arr(bpy.data.images[iname])
    h, w = a.shape[:2]
    sheet[y0:y0 + h, x0:x0 + w] = a
    # uv картинки модели (0..1) → uv листа: u' = ou + u·su, v' = ov + v·sv (v снизу вверх)
    DEC_UV[model] = (x0 / DEC_W, w / DEC_W, 1 - (y0 + h) / DEC_H, h / DEC_H)
    print('DECAL', model, iname, (w, h), 'at', (x0, y0))
dimg = bpy.data.images.new('yard_decals', DEC_W, DEC_H, alpha=True)
dimg.colorspace_settings.name = 'sRGB'
dimg.pixels.foreach_set(np.ascontiguousarray(sheet[::-1]).ravel())
dimg.update()
BK.save_png(dimg, os.path.join(PREVIEW, 'yard_decals.png'))
dimg.pack()
m_dec, nt, b = BK._principled('yard_decals')
t = nt.nodes.new('ShaderNodeTexImage')
t.image = dimg
nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
b.inputs['Roughness'].default_value = 1.0
m_dec.surface_render_method = 'BLENDED'

# ---------- 5. узлы ----------
exp = bpy.data.collections.new('Export_' + NAME)
sc.collection.children.link(exp)
EXPORT = []
GROUPS = {}                                              # до соединения: join удаляет присоединённые копии
for c in copies:
    GROUPS.setdefault((c['variant'], c['node']), []).append(c)
for model, (variants, tree, parent, off) in MODELS.items():
    for v in variants:
        RW = BK.frame_of(ROOTS[v])
        e_root = bpy.data.objects.new(v, None)
        exp.objects.link(e_root)
        EXPORT.append(e_root)
        objs = {}
        for node in tree:
            group = GROUPS.get((v, node), [])
            assert group, (v, node)
            j = BK.join(group, '%s|%s' % (v, node), lambda m: M_ATLAS)
            par = parent.get(node)
            if par:
                BK.place(j, BK.frame_of(PIVOTS[v][node]), BK.frame_of(PIVOTS[v][par]), objs[par], exp)
            else:
                BK.place(j, BK.frame_of(PIVOTS[v][node]), RW, e_root, exp)
            objs[node] = j
            EXPORT.append(j)
        d_src = DECALS[v]
        d_me = bpy.data.meshes.new_from_object(d_src)
        d_me.name = '%s|decal' % v
        ou, su, ov, sv = DEC_UV[model]
        for l in d_me.uv_layers.active.data:
            l.uv = (ou + l.uv.x * su, ov + l.uv.y * sv)
        d_me.materials.clear()
        d_me.materials.append(m_dec)
        for a in [a for a in d_me.attributes if a.name in ('edge', 'cull', 'down')]:
            d_me.attributes.remove(a)
        d_ob = bpy.data.objects.new('%s|decal' % v, d_me)
        exp.objects.link(d_ob)
        d_ob.matrix_world = d_src.matrix_world.copy()
        BK.place(d_ob, BK.frame_of(PIVOTS[v]['decal']), RW, e_root, exp)
        d_ob.visible_shadow = False
        EXPORT.append(d_ob)
        for name, src in EMPTIES[v].items():
            e = bpy.data.objects.new('%s|%s' % (v, name), None)
            BK.place(e, BK.frame_of(src), RW, e_root, exp)
            EXPORT.append(e)

# ---------- 6. выгрузка и чистые имена ----------
BK.export_glb(EXPORT, OUT_GLB)


def strip_prefixes(path):
    """В Blender имена объектов уникальны, поэтому узлы назывались '<вариант>|<узел>'; в .glb оставляем '<узел>'
    (у каждого варианта свои Body, use …) — правим JSON-часть файла, двоичная часть не меняется."""
    with open(path, 'rb') as f:
        data = f.read()
    magic, ver, _ = struct.unpack_from('<III', data, 0)
    jlen, jtype = struct.unpack_from('<II', data, 12)
    js = json.loads(data[20:20 + jlen])
    rest = data[20 + jlen:]
    for key in ('nodes', 'meshes'):
        for n in js.get(key, []):
            if '|' in n.get('name', ''):
                n['name'] = n['name'].split('|', 1)[1]
    jb = json.dumps(js, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    jb += b' ' * ((4 - len(jb) % 4) % 4)
    out = struct.pack('<III', magic, ver, 12 + 8 + len(jb) + len(rest)) + struct.pack('<II', len(jb), jtype) + jb + rest
    with open(path, 'wb') as f:
        f.write(out)
    return js


js = strip_prefixes(OUT_GLB)
info = BK.glb_info(OUT_GLB)

# треугольники по вариантам (без декали) и размеры по корням
nodes = js['nodes']
par = {}
for i, n in enumerate(nodes):
    for c in n.get('children', []):
        par[c] = i


def root_of(i):
    while i in par:
        i = par[i]
    return nodes[i]['name']


per = {}
for i, n in enumerate(nodes):
    if 'mesh' not in n:
        continue
    t = sum(js['accessors'][p['indices']]['count'] // 3 for p in js['meshes'][n['mesh']]['primitives'])
    per.setdefault(root_of(i), {})[n['name']] = t
TOTALS = {r: sum(v for k, v in d.items() if k != 'decal') for r, d in per.items()}
for r in per:
    print('TRIS', r, json.dumps(per[r]), 'TOTAL (без декали)', TOTALS[r])
print('TRIS ALL (без декалей)', sum(TOTALS.values()))
# размеры вариантов в glTF (x, y-вверх, z-вперёд), без декали
SIZES = {}
for v in ROOTS:
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in EXPORT:
        if o.type != 'MESH' or not o.name.startswith(v + '|') or o.name.endswith('|decal'):
            continue
        for p in o.data.vertices:
            w = o.matrix_world @ p.co
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    s = hi - lo
    SIZES[v] = [round(s.x, 3), round(s.z, 3), round(s.y, 3)]
    print('SIZE', v, 'glTF x, y-вверх, z', SIZES[v])
EMP = {}
for v in ROOTS:
    RW = BK.frame_of(ROOTS[v])
    for name, src in EMPTIES[v].items():
        p = RW.inverted() @ src.matrix_world.translation
        EMP['%s/%s' % (v, name)] = [round(p.x, 3), round(p.z, 3), round(-p.y, 3)]
    for name, src in PIVOTS[v].items():
        p = RW.inverted() @ src.matrix_world.translation
        EMP['%s/%s (шарнир)' % (v, name)] = [round(p.x, 3), round(p.z, 3), round(-p.y, 3)]
for k, p in EMP.items():
    print('POINT', k, 'glTF', p)
info.update(tris_per_variant=per, tris_totals=TOTALS, sizes_gltf=SIZES, points_gltf=EMP, texel_px_per_m=TEXEL,
            atlas_fill=round(fill * 100, 1), atlas_size=SIZE, normal_size=NSIZE, decal_sheet=[DEC_W, DEC_H])
with open(os.path.join(PREVIEW, NAME + '_glb_report.json'), 'w') as f:
    json.dump(info, f, ensure_ascii=False, indent=1)
for n in info['nodes']:
    print('NODE', '  ' * n['depth'] + str(n['name']), n.get('tris', ''), n.get('materials', ''), n['translation'],
          n['rotation'])
for m in info['materials']:
    print('MAT', m)
print('IMAGES', info['images'])
print('BYTES', info['bytes'])
print('EXPORT DONE')

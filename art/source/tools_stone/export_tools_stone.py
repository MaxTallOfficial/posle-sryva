# Выгрузка самодельных инструментов тира 0 в игру — один контейнер инструментов героя art/export/tools_hero.glb
# (три корневых узла: tool_axe_stone, tool_pick_stone, tool_shovel_wood), один материал tools_hero с общим
# атласом 2048² (цвет × затенение) и нормалями 1024², маска износа прочности art/export/tools_hero_wear.png (512²,
# та же развёртка UV0). Каталог 1.5, ТЗ 9.1.
#
# Запуск (после build_tools_stone.py, который сохраняет tools_stone.blend):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/tools_stone/tools_stone.blend --python art/source/tools_stone/export_tools_stone.py --python-exit-code 1
# Значки (обрезанный кадр длинных вещей):
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/tools_hero.glb crop=auto
# Превью запечённых карт, раскладка атласа с отметкой занятой части (tools_hero_layout.png) и отчёт о .glb
# (tools_hero_glb_report.json) — в TS_RENDERS/maps (по умолчанию временная папка сборщика).
# Отладка развёртки: UV_ONLY=<файл.png> — только раскладка островов (цвет по детали) и площади, без запекания.
#
# ===== Договор с игрой (Babylon.js) =====
# Контейнер. В tools_hero.glb под корнем сцены три корневых узла инструментов, все в начале координат (лежат друг
#   в друге — это склад, не сцена). Начало каждого корня — его хват grip_r; корень и узлы без поворота, игровой
#   масштаб. Имена всех узлов в файле уникальны: «<инструмент>.<узел>», например tool_axe_stone.haft_b,
#   tool_axe_stone.grip_r, tool_shovel_wood.step. Игра берёт инструмент так: LoadAssetContainerAsync один раз
#   на сцену → instantiateModelsToScene(n => n, false, { doNotInstantiate: true }) → в копии __root__ оставить
#   ребёнка с нужным именем (tool_pick_stone), двух других dispose(); __root__ не трогать (в нём разворот из
#   правой системы координат в левую), вешать его на свой держатель. Детей искать по полному имени
#   (root.getChildTransformNodes / getChildMeshes, name === 'tool_pick_stone.tip') — так поиск не спутает
#   одноимённые узлы трёх инструментов.
# Оси glTF инструмента: −Y — вдоль рукояти к рабочему концу (камню, полотну), +Y — к концу рукояти; +Z — куда бьёт
#   рабочая кромка (лезвие топора, остриё кирки; у лопаты это ребро полотна, копает она в −Y); ±X — плоские стороны
#   полотна и головы. (В сборке оси другие: .glb = ITEM_R · сборка, 180° вокруг Y Blender.)
# Гнёзда героя (предположение для модели героя — её ещё нет; оси в glTF, правая система):
#   hand_r — начало в центре сжатого кулака, на оси канала хвата; −Y — вдоль канала к большому пальцу,
#     +Y — к мизинцу; +Z — куда смотрит ударная плоскость кулака (основные фаланги пальцев); +X = Y × Z (у правой
#     руки — тыльная сторона кисти). Топор и кирка: корень инструмента совмещается с hand_r без поворота (голова над
#     большим пальцем, лезвие/остриё — в сторону удара). Лопата: корень повёрнут на −90° вокруг X гнезда
#     (−Y лопаты → +Z гнезда: черенок выходит из кулака между пальцами; +Z лопаты, вдоль Т-ручки, → +Y гнезда).
#   hand_l — та же схема; от неё нужна только точка: игра тянет левую кисть к пустышке grip_l (IK), поворот кисти
#     задаёт рукоять.
#   back_tool — начало на поверхности рюкзака в центре спины; +Z — вперёд героя (в спину), +Y — вверх по диагонали
#     спины от левого бедра к правому плечу. Игра совмещает пустышку stow с back_tool целиком (положение и
#     поворот): предмет висит рабочим концом вверх у правого плеча, плашмя к спине (−X предмета к спине).
# На верстаке: игра кладёт предмет в осях out_top / out_top_2 (повёрнуты на +90° вокруг Z glTF: +Y предмета →
#   −X мира, +X предмета → вверх), центром рамки на точку, поднимает на полтолщины по X предмета — предмет ложится
#   рукоятью влево, плашмя, лезвием к камере; рабочий конец справа, у тисков. Лопата 1,21 м — только в out_top
#   (до 1,3 м); топор 0,72 и кирка 0,81 — в любое место (до 0,95 м).
# В руках: grip_r — в кисть hand_r, grip_l — в кисть hand_l (у топора и кирки левая у конца рукояти, правая
#   на середине; у лопаты правая на Т-ручке, левая на середине черенка). Хваты без поворота.
# Местные оси пустышек (glTF, в осях предмета) — в отчёте tools_hero_glb_report.json, поле empty_axes_gltf:
#   blade (топор), tip (кирка): +Z = +Z предмета — направление удара; +Y = −Y предмета (наружу вдоль рукояти)
#   blade (лопата): середина нижней кромки; +Z = −Y предмета — куда входит в землю; +Y = −Z предмета
#   step (лопата): куда ставится подошва — верхняя кромка полотна сбоку от черенка; +Y = +Y предмета (вверх, к
#                  Т-ручке; нажим ногой — в −Y), +Z = +X предмета — куда смотрит носок (от героя сквозь полотно)
#   stow: +Y = −Y предмета (рабочий конец), +Z = −X предмета (в спину), +X = −Z предмета
# Узлы (у каждого имени впереди «<инструмент>.»):
#   tool_axe_stone
#     haft_b — палка с сучком (неподвижная часть; точка — grip_r)
#     haft_a — обмотка: ржавая проволока под камнем и над ним, жёлтая бечёвка поверх (точка — центр камня на оси)
#     head   — камень (точка — центр камня в расщепе); на нуле прочности камень вылетает из обмотки вперёд-вверх
#     пустышки: grip_r, grip_l, blade (середина лезвия), stow
#   tool_pick_stone
#     haft_b — палка с синей изолентой на хвате; haft_a — проволока: две обмотки и две петли крест-накрест
#     head   — длинный острый камень (точка — его середина); head_b — тупой камень-клин сзади, противовес (точка —
#              у палки); на нуле прочности оба выпадают из обмотки
#     пустышки: grip_r, grip_l, tip (остриё), stow
#   tool_shovel_wood
#     haft_b — черенок со щеками расщепа и Т-ручкой (Т-ручка на проволоке крест-накрест — часть узла)
#     haft_a — два проволочных бандажа вокруг доски и щёк
#     head_a — доска-полотно (точка — верхняя кромка на оси черенка)
#     head_b — полоса доски, по которой полотно трескается вдоль (точка — её верхний край): на нуле прочности
#              игра отводит её вбок и роняет
#     пустышки: grip_r, grip_l, blade, step, stow
# Материал у всех сеток — один, tools_hero: картинки tools_hero_albedo (цвет × затенение) и tools_hero_normal.
#   Свечения нет. Узла Details нет: мелочи (скрутки проволоки, гвозди, штамп) — в текстуре.
# Атлас 2048² (стиль «фактуры», 2026-12-06; числа в пикселях ниже — для прежних 512², умножай на 4): тир 0 занимает
#   левый нижний квадрат 0,67 × 0,67 (UV Blender u 0–0,67, v 0–0,67; в PNG — левые 343 столбца × нижние 343 строки) = 44,9 % атласа. Свободно 55 %: правая полоса u 0,67–1 во всю высоту
#   (169 × 512 px в PNG справа) и верхняя полоса v 0,67–1 над тиром 0 (343 × 169 px в PNG сверху слева) — резерв
#   под ржавый топор и тир 1; там ровный средний цвет, плоская нормаль и нулевой износ.
# Маска износа tools_hero_wear.png (256², та же раскладка): значение пикселя — порог прочности, ниже которого
#   пятно проявляется (0,5 — ниже 50 %: выщербины на кромке камня, разошедшиеся витки проволоки, бахрома края
#   лопаты, отклеившаяся изолента; 0,25 — ниже 25 %: трещина вдоль расщепа палки, трещина вдоль полотна лопаты;
#   0 — никогда). Проявившееся пятно — цвет × 0,55. Ниже 50 % игра может покачивать узел head («камень шатается»).
import bpy, bmesh, os, sys, json, math
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import bake as BK, bake_clean as BC

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT_ROOT = os.environ.get('TS_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/tools_stone')
PREVIEW = os.path.join(OUT_ROOT, 'maps')
os.makedirs(PREVIEW, exist_ok=True)
vl = bpy.context.view_layer
I4 = Matrix.Identity(4)
TOOLS = ('axe', 'pick', 'shovel')
NAMES = {'axe': 'tool_axe_stone', 'pick': 'tool_pick_stone', 'shovel': 'tool_shovel_wood'}
SIZE, NSIZE, WSIZE = 2048, 1024, 512        # стиль «фактуры»: ≈ 900 px/м у тира 0
ATLAS = 'tools_hero'
REGION = 0.67                                   # тир 0 — левый нижний квадрат REGION² атласа (44,9 %)
TREES = {
    'axe': [('haft_b', 'haft_b'), ('haft_a', 'haft_a'), ('head', 'head')],
    'pick': [('haft_b', 'haft_b'), ('haft_a', 'haft_a'), ('head', 'head'), ('head_b', 'head_b')],
    'shovel': [('haft_b', 'haft_b'), ('haft_a', 'haft_a'), ('head_a', 'head_a'), ('head_b', 'head_b')],
}
OFFS = {t: Matrix.Translation((2.0 * k, 0.0, 0.0)) for k, t in enumerate(TOOLS)}   # раздвинуты для затенения
ITEM_R = Matrix.Rotation(math.pi, 4, 'Y')       # оси .glb = ITEM_R · оси сборки (см. build_tools_stone.py)

roots = {o['model_root']: o for o in bpy.data.objects if o.get('model_root') in TOOLS}
for t in TOOLS:
    roots[t].parent = None
    roots[t].matrix_world = OFFS[t]
# позы поломки — в покое (в .blend они не сохраняются, но на всякий случай)
vl.update()
parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('node') and o.get('model') in TOOLS]
pivots = {(o['model'], o['export_node']): o for o in bpy.data.objects if o.get('export_node') and o.get('model') in TOOLS}
empties = {(o['model'], o['export_empty']): o for o in bpy.data.objects if o.get('export_empty') and o.get('model') in TOOLS}
print('PARTS', len(parts), 'PIVOTS', sorted(pivots), 'EMPTIES', sorted(empties))

copies = BK.make_copies(parts, coll_name='Bake_tools')
for o in list(bpy.data.objects):                     # освободить чистые имена для узлов .glb
    if not o.name.endswith('_bake') and not o.name.startswith('src.'):
        o.name = 'src.' + o.name
before = after = 0
for c in copies:
    a, b = BK.cull_hidden(c)
    before += a; after += b
print('CULL faces', before, '->', after)


# ---------- развёртка: палки и обмотки — одной лентой (шов по одной образующей), остальное — smart_project ----------
def mark_seams(c):
    me = c.data
    bm = bmesh.new()
    bm.from_mesh(me)
    sl = bm.verts.layers.float.get('seam')
    for e in bm.edges:
        e.seam = False
        fs = e.link_faces
        if len(fs) == 2 and fs[0].material_index != fs[1].material_index:
            e.seam = True                                     # граница торца
        elif sl is not None and e.verts[0][sl] > 0.5 and e.verts[1][sl] > 0.5:
            e.seam = True                                     # продольный шов
    bm.to_mesh(me)
    bm.free()


def select(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    vl.objects.active = objs[0]


for c in copies:
    me = c.data
    if c.get('uv_pre') and me.uv_layers.get('UVMap'):       # петли проволоки: развёртка готова из сборки
        for u in [u for u in me.uv_layers if u.name != 'UVMap']:
            me.uv_layers.remove(u)
        uv = me.uv_layers['UVMap']
        me.uv_layers.active = uv
        uv.active_render = True
        continue
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    uv = me.uv_layers.new(name='UVMap')
    me.uv_layers.active = uv
    uv.active_render = True
    if c.get('strip_axis'):
        mark_seams(c)
pre = [c for c in copies if c.get('uv_pre')]
strips = [c for c in copies if c.get('strip_axis') and not c.get('uv_pre')]
others = [c for c in copies if not c.get('strip_axis') and not c.get('uv_pre')]
print('UV PRE', [c['src'] for c in pre], [len(c.data.uv_layers) for c in pre])
for group, how in ((strips, 'unwrap'), (others, 'smart')):
    if not group:
        continue
    select(group)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    if how == 'unwrap':
        bpy.ops.uv.unwrap(method='CONFORMAL', margin=0.0)
    else:
        bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=0.0, area_weight=0.0,
                                 correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
select(copies)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode='OBJECT')
for c in copies:                                              # вес плотности по детали: камень, доска со штампом —
    w = float(c.get('uvw', 1.0))                              # больше; петли проволоки — меньше
    if w != 1.0:
        for l in c.data.uv_layers.active.data:
            l.uv = l.uv * w
def uv_get():
    out = {}
    for c in copies:
        a = [0.0] * (2 * len(c.data.loops))
        c.data.uv_layers.active.data.foreach_get('uv', a)
        out[c.name] = a
    return out


def uv_set(d):
    for c in copies:
        c.data.uv_layers.active.data.foreach_set('uv', d[c.name])
        c.data.update()


# упаковка: несколько вариантов поворотов и вид отступа — берём самый плотный. Пакуем в единичный квадрат,
# потом сжимаем всё в квадрат REGION² у начала UV (отступ 0,0045 → 1,5 px атласа 512 после сжатия)
raw = uv_get()
best = None
MG = 4.0 / (SIZE * REGION)
for rot, mm, mg, shp in (('ANY', 'ADD', MG, 'CONCAVE'), ('ANY', 'SCALED', MG, 'CONCAVE'),
                         ('CARDINAL', 'ADD', MG, 'CONCAVE'), ('AXIS_ALIGNED', 'ADD', MG, 'CONCAVE'),
                         ('ANY', 'FRACTION', MG, 'CONCAVE'), ('ANY', 'SCALED', MG, 'CONVEX'),
                         ('CARDINAL', 'SCALED', MG, 'CONCAVE'), ('AXIS_ALIGNED_Y', 'SCALED', MG, 'CONCAVE'),
                         ('AXIS_ALIGNED_X', 'SCALED', MG, 'CONCAVE')):
    uv_set(raw)
    select(copies)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(**BK._op_props(bpy.ops.uv.pack_islands, rotate=True, rotate_method=rot, scale=True,
                                           margin_method=mm, margin=mg, shape_method=shp))
    bpy.ops.object.mode_set(mode='OBJECT')
    f = BK.uv_fill(copies)
    print('PACK', rot, mm, shp, '%.1f%%' % (f * 100))
    if best is None or f > best[0]:
        best = (f, uv_get())
uv_set(best[1])
# упаковщик оставляет полосу пустого места по одной оси — растягиваем раскладку до краёв атласа
# (неравномерно, не больше чем на 8 %: плотность по осям расходится незаметно)
lo = [1e9, 1e9]
hi = [-1e9, -1e9]
for c in copies:
    for l in c.data.uv_layers.active.data:
        for k in (0, 1):
            lo[k] = min(lo[k], l.uv[k])
            hi[k] = max(hi[k], l.uv[k])
pad = 4.0 / (SIZE * REGION)
sx = min((1 - 2 * pad) / (hi[0] - lo[0]), 1.08 * (1 - 2 * pad) / max(hi[0] - lo[0], hi[1] - lo[1]))
sy = min((1 - 2 * pad) / (hi[1] - lo[1]), 1.08 * (1 - 2 * pad) / max(hi[0] - lo[0], hi[1] - lo[1]))
print('UV BBOX', [round(v, 3) for v in lo + hi], 'stretch', round(sx, 3), round(sy, 3))
for c in copies:
    for l in c.data.uv_layers.active.data:
        l.uv = (((l.uv[0] - lo[0]) * sx + pad) * REGION, ((l.uv[1] - lo[1]) * sy + pad) * REGION)
for c in copies:
    for e in c.data.edges:
        e.use_seam = False
fill = BK.uv_fill(copies)                                     # доля всего атласа под островами
print('ATLAS FILL %.1f%% of atlas, %.1f%% of tier-0 region (%.1f%% of atlas)' % (
    fill * 100, fill / REGION ** 2 * 100, REGION ** 2 * 100))
if os.environ.get('UV_ONLY'):                                 # отладка: только раскладка
    R = 512
    img = np.zeros((R, R, 4), np.float32)
    img[..., 3] = 1
    ys, xs = np.mgrid[0:R, 0:R]
    pts = np.stack([(xs + 0.5) / R, (ys + 0.5) / R], -1)
    rng = np.random.default_rng(1)
    for c in copies:
        col = rng.uniform(0.3, 1.0, 3)
        uvl = c.data.uv_layers.active.data
        for p_ in c.data.polygons:
            li = list(p_.loop_indices)
            A = np.array(uvl[li[0]].uv)
            for i in range(1, len(li) - 1):
                Bv, Cv = np.array(uvl[li[i]].uv), np.array(uvl[li[i + 1]].uv)
                x0, y0 = np.floor(np.minimum(np.minimum(A, Bv), Cv) * R).astype(int).clip(0, R - 1)
                x1, y1 = np.ceil(np.maximum(np.maximum(A, Bv), Cv) * R).astype(int).clip(0, R - 1)
                P = pts[y0:y1 + 1, x0:x1 + 1]
                def ed(u, v):
                    return (v[0] - u[0]) * (P[..., 1] - u[1]) - (v[1] - u[1]) * (P[..., 0] - u[0])
                e0, e1, e2 = ed(A, Bv), ed(Bv, Cv), ed(Cv, A)
                m = ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0))
                img[y0:y1 + 1, x0:x1 + 1][m, :3] = col
    im = bpy.data.images.new('uvdbg', R, R)
    im.pixels.foreach_set(img.ravel())
    im.filepath_raw = os.environ['UV_ONLY']
    im.file_format = 'PNG'
    im.save()
    for c in copies:
        us = [l.uv[0] for l in c.data.uv_layers.active.data]
        vs = [l.uv[1] for l in c.data.uv_layers.active.data]
        print('UVAREA', c['src'], round(BK.uv_fill([c]) * 100, 2), 'bbox %.2f-%.2f %.2f-%.2f' % (min(us), max(us), min(vs), max(vs)))
    raise SystemExit(0)
dens = {}
for c in copies:
    dens.setdefault((c['model'], c['node']), []).append((c['src'], round(BK.texel_density(c, SIZE))))
texel = {}
for (m, n), lst in dens.items():
    texel.setdefault(NAMES[m], {})[n] = {s.split('.', 1)[1] if s.startswith('src.') else s: d for s, d in lst}
print('TEXEL px/m', json.dumps(texel, ensure_ascii=False))

# ---------- запекание: цвет × затенение и нормали (поле по общей маске — острова не затирают друг друга) ----------
img_col, img_nrm = BC.bake_atlas_clean(copies, SIZE, ATLAS, preview_dir=PREVIEW, normal_size=NSIZE, color_samples=8,
                                       ao_samples=32)


# ---------- свободная часть атласа (резерв под ржавый топор и тир 1): ровный цвет, плоская нормаль ----------
def free_mask(n, extra_px=4):
    """Маска свободной части картинки n×n (строка 0 — низ, v = 0). extra_px (в пикселях атласа 512) — сколько
    поля островов тира 0 оставить за границей квадрата REGION²."""
    e = int(math.ceil(REGION * n)) + int(round(extra_px * n / SIZE))
    yy, xx = np.mgrid[0:n, 0:n]
    return (xx >= e) | (yy >= e)


def clear_free(img, value):
    a = BC._get(img).copy()
    m = free_mask(a.shape[0])
    a[m, :3] = value
    a[..., 3] = 1.0
    BC._set(img, a)
    img.pack()


_a = BC._get(img_col)
MEAN_COL = _a[~free_mask(SIZE, 0), :3].mean(axis=0)
clear_free(img_col, MEAN_COL)
clear_free(img_nrm, (0.5, 0.5, 1.0))
BK.save_png(img_col, os.path.join(PREVIEW, ATLAS + '_albedo.png'))
BK.save_png(img_nrm, os.path.join(PREVIEW, ATLAS + '_normal.png'))
img_col.pack()
img_nrm.pack()


def layout_preview(path):
    """Превью раскладки: атлас ×2, свободная часть заштрихована, граница тира 0 — красной линией."""
    a = BC._get(img_col)[..., :3].copy()
    n = a.shape[0]
    e = REGION * n
    yy, xx = np.mgrid[0:n, 0:n]
    free = (xx >= e) | (yy >= e)
    hatch = ((xx + yy) // 8) % 2 == 0
    a[free] = a[free] * 0.35 + 0.65
    a[free & hatch] = (0.80, 0.80, 0.86)
    edge = ((np.abs(xx - e) < 1.5) & (yy <= e + 1)) | ((np.abs(yy - e) < 1.5) & (xx <= e + 1))
    a[edge] = (0.85, 0.08, 0.08)
    a = np.repeat(np.repeat(a, 2, axis=0), 2, axis=1)
    rgba = np.concatenate([a, np.ones(a.shape[:2] + (1,), np.float32)], axis=2)
    im = BK.image_from_array(ATLAS + '_layout', rgba[::-1])
    BK.save_png(im, path)


layout_preview(os.path.join(PREVIEW, ATLAS + '_layout.png'))


# ---------- маска износа прочности: узел WEAR материалов → серая карта 256² (поле — по маске испечённого) ----------
def bake_wear():
    sc = bpy.context.scene
    mats = []
    for c in copies:
        for m in c.data.materials:
            if m and m not in mats:
                mats.append(m)
    img = BK.new_img(ATLAS + '_wear_f', WSIZE, noncolor=True, float_buffer=True)
    img.pixels.foreach_set(np.full(WSIZE * WSIZE * 4, -1.0, dtype=np.float32))
    img.update()
    for m in mats:
        nt = m.node_tree
        out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
        for n in [n for n in nt.nodes if n.name.startswith('BAKE_')]:
            nt.nodes.remove(n)
        em = nt.nodes.new('ShaderNodeEmission')
        em.name = 'BAKE_shader'
        w = nt.nodes.get('WEAR')
        if w is not None:
            nt.links.new(w.outputs[0], em.inputs['Color'])
        else:
            em.inputs['Color'].default_value = (0, 0, 0, 1)
        nt.links.new(em.outputs[0], out.inputs['Surface'])
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.name = 'BAKE_target'
        tex.image = img
        for n in nt.nodes:
            n.select = False
        tex.select = True
        nt.nodes.active = tex
    sc.render.bake.margin = 0
    sc.render.bake.use_clear = False
    sc.cycles.samples = 4
    select(copies)
    bpy.ops.object.bake(type='EMIT')
    a = np.empty(WSIZE * WSIZE * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(WSIZE, WSIZE, 4)
    m_ = a[..., 0] > -0.5
    v, m2 = BC.dilate(a[..., :1], m_, 4)
    v[~m2] = 0.0
    v[free_mask(WSIZE)] = 0.0                                 # свободная часть атласа — без износа
    v = np.clip(v, 0.0, 1.0)
    out = BK.new_img(ATLAS + '_wear', WSIZE, noncolor=True)
    rgba = np.concatenate([np.repeat(v, 3, axis=2), np.ones((WSIZE, WSIZE, 1), np.float32)], axis=2)
    out.pixels.foreach_set(rgba.ravel())
    out.update()
    path = os.path.join(ROOT_DIR, 'art', 'export', ATLAS + '_wear.png')
    BK.save_png(out, path)
    BK.save_png(out, os.path.join(PREVIEW, ATLAS.lower() + '_wear.png'))
    print('WEAR coverage %.1f%% marked %.2f%%' % (m_.mean() * 100, (v[..., 0] > 0.1).mean() * 100))


bake_wear()

for m in bpy.data.materials:
    if m.name == ATLAS:
        m.name = 'src.' + m.name
m_atlas = BK.atlas_material(ATLAS, img_col, img_nrm)

# ---------- сборка контейнера: три корня в начале координат, у каждого — свой предмет в осях .glb ----------
BY_TOOL = {t: [c for c in copies if c['model'] == t] for t in TOOLS}      # до соединения: join удаляет копии
for t in TOOLS:
    roots[t].matrix_world = ITEM_R                    # предмет в осях .glb (корни лежат друг в друге)
vl.update()
for t in TOOLS:
    for c in BY_TOOL[t]:
        c.matrix_world = ITEM_R @ OFFS[t].inverted() @ c.matrix_world
exp = bpy.data.collections.new('Export_' + ATLAS)
bpy.context.scene.collection.children.link(exp)
objs = []
report = {'tools': {}}
g = lambda v: [round(v[0], 3), round(v[2], 3), round(-v[1], 3)]     # Blender → glTF
for t in TOOLS:
    nm = NAMES[t]
    e_root = bpy.data.objects.new(nm, None)
    exp.objects.link(e_root)
    objs.append(e_root)
    tris = {}
    groups = {n: [c for c in BY_TOOL[t] if c['node'] == n] for n, _ in TREES[t]}
    for n, pv in TREES[t]:
        j = BK.join(groups[n], nm + '.' + n, lambda m: m_atlas)
        fr = BK.frame_of(pivots[(t, pv)])
        BK.place(j, Matrix.Translation(fr.to_translation()), I4, e_root, exp)     # узлы без поворота
        objs.append(j)
        tris[n] = BK.tris(j.data)
    axes = {}
    for (m, en), src in sorted(empties.items()):
        if m != t:
            continue
        e = bpy.data.objects.new(nm + '.' + en, None)
        fr = BK.frame_of(src)
        # пустышки без поворота там, где он не нужен (хваты); у остальных — оси жёстко с предметом
        if en in ('grip_r', 'grip_l'):
            fr = Matrix.Translation(fr.to_translation())
        BK.place(e, fr, I4, e_root, exp)
        objs.append(e)
        R3 = fr.to_3x3()
        # куда смотрят местные оси пустышки glTF (+X, +Y, +Z) в осях предмета glTF
        axes[en] = {'pos': g(fr.to_translation()), '+X': g(R3 @ Vector((1, 0, 0))), '+Y': g(R3 @ Vector((0, 0, 1))),
                    '+Z': g(R3 @ Vector((0, -1, 0)))}
        print('EMPTY', nm, en, json.dumps(axes[en]))
    print('TRIS', nm, json.dumps(tris), 'TOTAL', sum(tris.values()))
    report['tools'][nm] = {'tris': tris, 'tris_total': sum(tris.values()), 'empty_axes_gltf': axes,
                           'texel_px_per_m': texel[nm]}
path = os.path.join(ROOT_DIR, 'art', 'export', ATLAS + '.glb')
BK.export_glb(objs, path)
info = BK.glb_info(path)
# размеры каждого инструмента — по узлам его корня (корни лежат друг в друге, общий размер ничего не говорит)
with open(path, 'rb') as f:
    _d = f.read()
_js = json.loads(_d[20:20 + int.from_bytes(_d[12:16], 'little')])
vl.update()
for t in TOOLS:
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for o in objs:
        if o.type == 'MESH' and o.name.startswith(NAMES[t] + '.'):
            for v in o.data.vertices:
                w = o.matrix_world @ v.co
                lo = Vector(map(min, lo, w))
                hi = Vector(map(max, hi, w))
    report['tools'][NAMES[t]]['size_xyz_gltf'] = [round(hi[0] - lo[0], 3), round(hi[2] - lo[2], 3),
                                                  round(hi[1] - lo[1], 3)]
info.update(report)
info['atlas'] = {'size': SIZE, 'normal_size': NSIZE, 'wear_size': WSIZE,
                 'tier0_region_uv_blender': [0.0, 0.0, REGION, REGION],
                 'tier0_region_share': round(REGION ** 2 * 100, 1),
                 'islands_share_of_atlas': round(fill * 100, 1),
                 'islands_share_of_region': round(fill / REGION ** 2 * 100, 1),
                 'free_share': round((1 - REGION ** 2) * 100, 1)}
info['root_children'] = [n['name'] for n in _js['nodes'] if n.get('name') in NAMES.values()]
with open(os.path.join(PREVIEW, ATLAS + '_glb_report.json'), 'w') as f:
    json.dump(info, f, ensure_ascii=False, indent=1)
for n in info['nodes']:
    print('NODE', '  ' * n['depth'] + str(n['name']), n.get('tris', ''), n.get('materials', ''), n['translation'],
          n['rotation'])
for m in info['materials']:
    print('MAT', m)
print('IMAGES', info['images'])
for t in TOOLS:
    print('SIZE', NAMES[t], 'glTF (x, y-вверх, z-вперёд)', report['tools'][NAMES[t]]['size_xyz_gltf'])
print('BYTES', info['bytes'])
print('EXPORT DONE')

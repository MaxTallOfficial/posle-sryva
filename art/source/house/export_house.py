# Выгрузка дома в игру: запекание атласа и art/export/house_<N>.glb (N = 0 — заколочен, 1 — обжит).
#
# Запуск (после build_house.py, который сохраняет house_<N>.blend):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/house/house_0.blend --python art/source/house/export_house.py --python-exit-code 1
#   "$B" -b art/source/house/house_1.blend --python art/source/house/export_house.py --python-exit-code 1
# Размер атласа: переменная HOUSE_ATLAS (по умолчанию 1024). Превью запечённых карт и отчёт о .glb — в
# HOUSE_RENDERS/maps (по умолчанию временная папка сборщика).
#
# Договор с игрой (Babylon.js). Оси glTF: +Y вверх, фасад и крыльцо смотрят в +Z (в Blender −Y, к камере);
# корень house_<N> — на земле в центре площадки 9 × 7 м (ТЗ: (48; 36,5)), без поворота, игровой масштаб.
#   Body       — сруб, цоколь, фронтоны, потолок (виден, когда крыша прозрачна), окна (рамы, переплёты, наличники),
#                коробка двери и сени за ней, крыльцо, полка под радио, козырёк, приямок погреба, доска под щиток;
#                у обжитого — стопка снятых досок под правым окном
#   roof       — профлист, конёк, лобовые и ветровые доски, знак-заплата, труба (у обжитого — с дымником), мачта,
#                солнечная панель, бокс Опекуна; отдельно, чтобы игра могла сделать крышу прозрачной, когда герой
#                за домом (Стиль 2.4)
#   Details    — гвозди, ножки дымника, растяжки и диполь мачты, кабель от мачты к щитку; у заколоченного —
#                берёзка в трубе; у обжитого — ведро, метла, половик. Общий внешний контур, без внутренних линий
#   door       — полотно двери с петлями и ручкой; шарнир — левый край (ось петель), открыть — поворот вокруг
#                локальной оси Y glTF на −100° (наружу, к крыльцу)
#   cellar     — крышка люка погреба (кладовка); шарнир — верхний край у цоколя; в покое лежит на наклонном приямке,
#                открыть — поворот вокруг локальной оси X на −110° от покоя (крышка встаёт к стене и остаётся)
#   boards     — только house_0: доски крест-накрест на всех окнах и подпорка двери (с гвоздями); игра снимает узел
#                под облаком пыли (fx_dust) и подменяет модель на house_1
#   window_l, window_r — стёкла окон фасада, материал HouseWindow (UV 0–1 на проём): днём видны занавески и цветок,
#                свечение — тёплый свет окна. У house_0 свечение чёрное и сила 0: окна заколочены, не включать
#   mast_light — янтарный колпак лампы на мачте и дуга Опекуна на боксе, материал HouseMastLight: игра заставляет его
#                «дышать» (цикл 3–4 с) и рисует ореол; горит в обоих состояниях
#   пустышки: use (герой у нижней ступени лицом к двери; перёд героя — +Z пустышки в glTF), bubble, smoke (дым из
#             трубы у обжитого), radio_src (середина дна радио на полке справа от двери, перёд радио — +Z; ассет
#             radio 0,5 × 0,3 × 0,3 м ставится на шаге 10), panel (сюда ставится wall_panel задней стенкой, лицом в +Z
#             glTF), use_panel, use_cellar (присед у люка), pile (центр кучи добычи 1,2 × 0,8 м на земле справа от
#             крыльца, до постройки склада), fx_dust
#   материалы: house_<N> (атлас 1024: цвет × затенение; нормали 512), HouseWindow (база и свечение 256 × 320,
#              KHR_materials_emissive_strength 1), HouseMastLight (янтарь #FFB547, сила 1)
import bpy, os, sys, json, math
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import bake as BK, unwrap_strips as US, bake_clean as BC
from lib.nodes import hx

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BLEND = os.path.splitext(os.path.basename(bpy.data.filepath))[0]       # house_0 / house_1
STATE = int(BLEND[-1])
LIVED = STATE == 1
PREVIEW = os.path.join(os.environ.get('HOUSE_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/house'), 'maps')
SIZE = int(os.environ.get('HOUSE_ATLAS', '1024'))
NORMAL_SIZE = SIZE // 2                # нормали 512: тун-свет, крупные формы — геометрией
EMIT = 1.0                             # сила свечения окон и лампы: игра берёт текстуру с уровнем ≤ 1
CAP_PX = 150                           # торцы бревна («пятаки») — не меньше 150 px/м
os.makedirs(PREVIEW, exist_ok=True)
vl = bpy.context.view_layer
I4 = Matrix.Identity(4)

parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('node') and o.get('model') == 'house']
pivots = {o['export_node']: o for o in bpy.data.objects if o.get('export_node') and o.get('model') == 'house'}
fx = {o['export_empty']: o for o in bpy.data.objects if o.get('export_empty') and o.get('model') == 'house'}
root_src = [o for o in bpy.data.objects if o.get('model_root') == 'house'][0]
assert root_src.matrix_world == I4, 'корень в .blend должен стоять в нуле'
# в игру: дверь закрыта, крышка погреба лежит на приямке (открывает игра)
pivots['door'].rotation_euler = (0, 0, 0)
pivots['cellar'].rotation_euler = (pivots['cellar']['rest_x'], 0, 0)
vl.update()
print('MODEL', BLEND, 'PARTS', len(parts), 'PIVOTS', sorted(pivots), 'EMPTIES', sorted(fx))

def _face_px(me, uvl, p):
    li = list(p.loop_indices)
    a = uvl[li[0]].uv
    ar = 0.0
    for i in range(1, len(li) - 1):
        b, d = uvl[li[i]].uv, uvl[li[i + 1]].uv
        ar += abs((b.x - a.x) * (d.y - a.y) - (d.x - a.x) * (b.y - a.y)) / 2
    return math.sqrt(ar * SIZE * SIZE / max(p.area, 1e-9))


def _caps(c):
    me = c.data
    ids = {i for i, m in enumerate(me.materials) if m and m.name.startswith('LogEnd')}
    return [p for p in me.polygons if p.material_index in ids]


def _pack(copies, margin, shape='CONCAVE', rot='ANY'):
    US._select(copies)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(**BK._op_props(bpy.ops.uv.pack_islands, rotate=True, rotate_method=rot, scale=True,
                                           margin_method='ADD', margin=margin, shape_method=shape))
    bpy.ops.object.mode_set(mode='OBJECT')


def _cap_variants(copies):
    """Торцы бревна → группы одинаковых «пятаков»: форма (целый венец или полвенца), пояс по высоте (низ — с грязью,
    верх — под карнизом, середина) и два варианта узора. Торцы одной группы делят один остров атласа."""
    caps = []
    for c in copies:
        me = c.data
        for p in _caps(c):
            zs = [me.vertices[v].co.z for v in p.vertices]
            cw = c.matrix_world @ p.center
            caps.append((c, p.index, round(max(zs) - min(zs), 2), cw.z))   # индекс: ссылки на грани живут до смены режима
    if not caps:
        return []
    z0, z1 = min(t[3] for t in caps), max(t[3] for t in caps)
    out = []
    for c, p, hh, zw in caps:
        band = 0 if zw < z0 + 0.8 else 2 if zw > z1 - 0.2 else 1
        alt = sum(map(ord, c['src'])) % 2
        out.append((c, p, (hh, band, alt)))
    return out


def _cap_pre_uv(c, pi, cell, scale):
    """Плоская проекция торца в своей плоскости: локальные (y, z) бревна, торец −X зеркально — все торцы одной формы
    дают одинаковый рисунок UV."""
    me = c.data
    p = me.polygons[pi]
    sg = 1.0 if p.normal.x >= 0 else -1.0
    return [(cell[0] + sg * me.vertices[v].co.y * scale, cell[1] + me.vertices[v].co.z * scale) for v in p.vertices]


def _real_fill(copies, caps):
    """Заполнение атласа: торцы одной группы лежат друг на друге — считаются по одному."""
    tot = BK.uv_fill(copies)
    seen = set()
    for c, pi, k in caps:
        uvl = c.data.uv_layers.active.data
        li = list(c.data.polygons[pi].loop_indices)
        a = uvl[li[0]].uv
        ar = sum(abs((uvl[li[i]].uv.x - a.x) * (uvl[li[i + 1]].uv.y - a.y) -
                     (uvl[li[i + 1]].uv.x - a.x) * (uvl[li[i]].uv.y - a.y)) / 2 for i in range(1, len(li) - 1))
        if k in seen:
            tot -= ar
        seen.add(k)
    return tot


def _fit_affine(src, dst):
    """2D-аффинное преобразование (упаковка: поворот + масштаб + сдвиг) по парам точек, МНК."""
    A = np.array([[x, y, 1.0] for x, y in src])
    B = np.array(dst)
    M, *_ = np.linalg.lstsq(A, B, rcond=None)
    return M                                   # (3, 2): [x y 1] @ M


def unwrap_house(copies, margin):
    """Копия lib/unwrap_strips.unwrap_atlas_strips (lib не меняем) с добавлением: торцы бревна (материал LogEnd) не
    получают каждый свой остров, а делят до 12 общих «пятаков» по CAP_PX px/м: в упаковке участвует один торец группы,
    остальные потом ложатся на него стопкой.
    Иначе на торцах стен с малым весом (35 px/м) кольца сливались в бледную полосу, а 100 отдельных торцов по
    150 px/м съели бы 11 % атласа."""
    for c in copies:
        me = c.data
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        uv = me.uv_layers.new(name='UVMap')
        me.uv_layers.active = uv
        uv.active_render = True
        if c.get('beam'):
            US.mark_strip_seams(c)
    beams = [c for c in copies if c.get('beam')]
    others = [c for c in copies if not c.get('beam')]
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
    caps = _cap_variants(copies)
    groups = {}
    for c, pi, k in caps:
        groups.setdefault(k, []).append((c, pi))
    keys = sorted(groups)
    cells = {k: (2.0 + 0.5 * i, 2.0) for i, k in enumerate(keys)}

    def collapse():
        # в упаковке участвует один торец группы, остальные стянуты в точку
        for k in keys:
            for j, (c, pi) in enumerate(groups[k][1:], 1):
                uvl = c.data.uv_layers.active.data
                for l in c.data.polygons[pi].loop_indices:
                    uvl[l].uv = (5.0 + 0.01 * j, 5.0)

    def overlay(scale):
        # остальные торцы ложатся на представителя тем же преобразованием, что упаковка применила к нему
        for k in keys:
            c0, p0 = groups[k][0]
            uvl0 = c0.data.uv_layers.active.data
            post = [tuple(uvl0[l].uv) for l in c0.data.polygons[p0].loop_indices]
            M = _fit_affine(_cap_pre_uv(c0, p0, cells[k], scale), post)
            for c, pi in groups[k][1:]:
                uvl = c.data.uv_layers.active.data
                for l, (x, y) in zip(c.data.polygons[pi].loop_indices, _cap_pre_uv(c, pi, cells[k], scale)):
                    uvl[l].uv = tuple(np.array([x, y, 1.0]) @ M)

    def cap_px():
        return min(_face_px(c.data, c.data.uv_layers.active.data, c.data.polygons[pi]) for c, pi, _ in caps) if caps else 1e9

    scale = 0.05                                # UV на метр до упаковки; подбирается, чтобы после вышло CAP_PX
    for it in range(6):
        for k in keys:
            c0, p0 = groups[k][0]
            uvl0 = c0.data.uv_layers.active.data
            for l, uv in zip(c0.data.polygons[p0].loop_indices, _cap_pre_uv(c0, p0, cells[k], scale)):
                uvl0[l].uv = uv
        collapse()
        _pack(copies, margin)
        overlay(scale)
        d = cap_px()
        print('CAPS pass', it, 'groups', len(keys), 'min px/m %.0f' % d)
        if CAP_PX <= d <= CAP_PX * 1.05:
            break
        scale *= CAP_PX * 1.025 / d
    for c in copies:
        for e in c.data.edges:
            e.use_seam = False
    return _real_fill(copies, caps)


copies = BK.make_copies(parts)
for o in list(bpy.data.objects):                     # освободить чистые имена для узлов .glb
    if not o.name.endswith('_bake') and not o.name.startswith('src.'):
        o.name = 'src.' + o.name
for me in bpy.data.meshes:                           # и для сеток (иначе в .glb «Body.002», «roof.001»)
    me.name = 'm.' + me.name
copies = BK.split_special(copies)
atlas = [c for c in copies if not c.get('export_as')]
special = [c for c in copies if c.get('export_as')]
before = after = 0
for c in atlas:
    a, b = BK.cull_hidden(c)
    before += a; after += b
print('CULL faces', before, '->', after)
# Брёвна, доски, брусья, рейки (вытянуты вдоль локальной X) — одной лентой, остальное — smart_project; поле между
# островами — 1,8 px при 1024 (ADD; пустые пиксели между ними достраивает bake_clean от ближайшего острова). Обычный bake.unwrap_atlas режет каждое бревно на полосы, и поля съедали 60 % атласа.
nbeam = 0
for c in atlas:
    vs = [v.co for v in c.data.vertices]
    ext = [max(v[i] for v in vs) - min(v[i] for v in vs) for i in range(3)] if vs else [0, 0, 0]
    if ext[0] > 3 * max(ext[1], ext[2], 1e-4):
        c['beam'] = 1
        nbeam += 1
fill = unwrap_house(atlas, margin=0.0018 * 1024 / SIZE)
print('BEAMS', nbeam, 'OF', len(atlas))
print('ATLAS FILL %.1f%%' % (fill * 100))
dens = {}
for c in atlas:
    nm = c['src'].split('.')[1] if c['src'].startswith('src.') else c['src']
    key = ''.join(ch for ch in nm.split('.')[0] if not ch.isdigit()).rstrip('_')
    dens.setdefault(c['node'], {}).setdefault(key, []).append(BK.texel_density(c, SIZE))
summary = {n: {k: int(sum(v) / len(v)) for k, v in d.items()} for n, d in dens.items()}
capd = [_face_px(c.data, c.data.uv_layers.active.data, p) for c in atlas for p in _caps(c)]
summary['LogEnd_caps'] = {'n': len(capd), 'min': int(min(capd)), 'mean': int(sum(capd) / len(capd))} if capd else {}
print('TEXEL px/m', json.dumps(summary, ensure_ascii=False))
# поле достраивается одним разом по общей маске (lib/bake_clean.py): острова соседних деталей не затирают друг друга
img_col, img_nrm = BC.bake_atlas_clean(atlas, SIZE, BLEND, preview_dir=PREVIEW, normal_size=NORMAL_SIZE)

# ---------- итоговые материалы ----------
for m in bpy.data.materials:
    if m.name in (BLEND, 'HouseWindow', 'HouseMastLight'):
        m.name = 'src.' + m.name
M_ATLAS = BK.atlas_material(BLEND, img_col, img_nrm)
win_base = bpy.data.images['house_window_base']
win_emit = bpy.data.images['house_window_emit']
win_base.name = 'house_window_base_%d' % STATE
win_emit.name = 'house_window_emit_%d' % STATE
BK.save_png(win_base, os.path.join(PREVIEW, '%s_window_base.png' % BLEND))
BK.save_png(win_emit, os.path.join(PREVIEW, '%s_window_emit.png' % BLEND))
M_WIN = BK.emissive_material('HouseWindow', None, win_emit, EMIT if LIVED else 0.0, base_img=win_base, roughness=0.3)
amber = np.ones((4, 4, 4), dtype=np.float32)
amber[..., :3] = [int('FFB547'[i:i + 2], 16) / 255 for i in (0, 2, 4)]
img_amber = BK.image_from_array('house_mast_amber', amber)
M_LAMP = BK.emissive_material('HouseMastLight', hx('#F4BE6A'), img_amber, EMIT)
for c in special:
    if c['export_as'] == 'HouseMastLight':
        me = c.data
        uv = me.uv_layers.active or me.uv_layers.new(name='UVMap')
        for l in uv.data:
            l.uv = (0.5, 0.5)


def mat_for(m):
    k = m.get('export_as') if m else None
    return {'HouseWindow': M_WIN, 'HouseMastLight': M_LAMP}.get(k, M_ATLAS)


# ---------- узлы ----------
exp = bpy.data.collections.new('Export')
bpy.context.scene.collection.children.link(exp)
e_root = bpy.data.objects.new(BLEND, None)
exp.objects.link(e_root)
frames = {BLEND: I4.copy()}
objs = {BLEND: e_root}
TREE = [('Body', BLEND, 'Body'), ('roof', BLEND, 'roof'), ('Details', BLEND, 'Details'), ('door', BLEND, 'door'),
        ('cellar', BLEND, 'cellar'), ('window_l', BLEND, 'window_l'), ('window_r', BLEND, 'window_r'),
        ('mast_light', BLEND, 'mast_light')]
if not LIVED:
    TREE.append(('boards', BLEND, 'boards'))
groups = {name: [c for c in copies if c['node'] == name] for name, _, _ in TREE}   # до соединения
left = [c['src'] for c in copies if c['node'] not in groups]
assert not left, 'детали без узла: %s' % left
tris = {}
for name, parent, pv in TREE:
    group = groups[name]
    assert group, name
    j = BK.join(group, name, mat_for)
    fr = BK.frame_of(pivots[pv])
    BK.place(j, fr, frames[parent], objs[parent], exp)
    frames[name] = fr
    objs[name] = j
    tris[name] = BK.tris(j.data)
for name, src in fx.items():
    e = bpy.data.objects.new(name, None)
    BK.place(e, BK.frame_of(src), I4, e_root, exp)
    objs[name] = e
print('TRIS', BLEND, json.dumps(tris), 'TOTAL', sum(tris.values()))

path = os.path.join(ROOT_DIR, 'art', 'export', BLEND + '.glb')
BK.export_glb(list(objs.values()), path)
info = BK.glb_info(path)
info['tris'] = tris
info['tris_total'] = sum(tris.values())
info['texel_px_per_m'] = summary
info['atlas_fill'] = round(fill * 100, 1)
info['atlas_size'] = SIZE
with open(os.path.join(PREVIEW, BLEND + '_glb_report.json'), 'w') as f:
    json.dump(info, f, ensure_ascii=False, indent=1)
for n in info['nodes']:
    print('NODE', '  ' * n['depth'] + str(n['name']), n.get('tris', ''), n.get('materials', ''), n['translation'],
          n['rotation'] if n['rotation'] != [0, 0, 0, 1] else '')
for m in info['materials']:
    print('MAT', m)
print('IMAGES', info['images'])
print('SIZE glTF (x, y-вверх, z-вперёд)', info['size_xyz_gltf'], 'BYTES', info['bytes'])
print('EXPORT DONE')

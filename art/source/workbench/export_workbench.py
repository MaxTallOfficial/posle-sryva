# Выгрузка верстака в игру: запекание атласа и art/export/workbench_<N>.glb; из workbench_0.blend — ещё
# art/export/toolbox_old.glb (ящик прежнего хозяина, крышка закрыта).
#
# Запуск (после build_workbench.py, который сохраняет workbench_<N>.blend):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/workbench/workbench_1.blend --python art/source/workbench/export_workbench.py --python-exit-code 1
#   "$B" -b art/source/workbench/workbench_0.blend --python art/source/workbench/export_workbench.py --python-exit-code 1
#   (только ящик: WB_ONLY=tb "$B" -b art/source/workbench/workbench_0.blend --python ... — то же)
# Превью запечённых карт и отчёт о .glb — в WB_RENDERS/maps (по умолчанию временная папка сборщика).
# Развёртка — lib/unwrap_strips.py (брусья лентой, заполнение ≥ 75 %), запекание — lib/bake_clean.py (поле
# достраивается по общей маске: при плотной упаковке острова разных деталей не затирают друг друга).
#
# Договор с игрой (Babylon.js). Оси glTF: +Y вверх, фасад смотрит в +Z (в Blender −Y, к камере); корень — на земле
# в центре площадки 3 × 2,5 м, без поворота, игровой масштаб.
#   workbench_0 / workbench_1
#     Body        — стол, ножки, щит, столбы, прогон, стропила, подкосы, камни (неподвижное); гвозди щита и болты
#                   тисков нарисованы в цвете и нормалях
#     roof        — профлист навеса (и заплата у ур. 1); шарнир — верх правого столба (в обоих файлах одна точка);
#                   материал workbench_<N>_roof — те же карты, двусторонний (doubleSided): лист одинарный
#     vise_jaw    — подвижная губка тисков: ездит вдоль своей локальной оси Z glTF (в Blender — Y); открыть — к фасаду,
#                   в +Z glTF (−Y Blender), ход до 0,1 м
#       vise_screw — винт с рукояткой: вращается вокруг своей локальной оси Z glTF (в Blender — Y)
#     workpiece   — только ур. 1: железная полоса в тисках; игра показывает её, пока идёт крафт, иначе прячет
#     Details     — только ур. 1: инструменты на щите, проволока на пне, 3 завитка стружки в заднем левом углу столешницы (до 3 см; общий контур,
#                   без внутренних линий); у ур. 0 узла нет — мелочи у него только в текстуре
#     пустышки: use (стоит герой; его перёд — ось +Z пустышки в glTF = −Y в Blender), bubble, vise, fx_work,
#               out_top и (только ур. 1) out_top_2 — места готовых предметов на столешнице: повёрнуты на +90°
#               вокруг Z glTF (+Y предмета → −X, +X предмета → вверх, +Z → к камере): предмет, положенный в осях
#               пустышки, ложится рукоятью (+Y предмета) влево, плашмя, лезвием к камере; рабочий конец — справа,
#               к тискам. Игра кладёт предмет центром его рамки на точку и поднимает на полтолщины (по X предмета).
#               Ур. 1: out_top (0,19; 0,90; 0,05) — вещи до 1,3 м (лопата 1,21: x −0,41…0,79, полотно справа
#               целиком выходит из-за задней губки тисков), out_top_2 (−0,62; 0,90; 0,10) — до 0,95 м; первая вещь —
#               в out_top, вторая — в out_top_2 (топор 0,72: x −0,17…0,55 и кирка 0,81: x −1,02…−0,22 ложатся
#               с зазором ≈ 0,05 м). У лопаты к тискам обращён рабочий конец — полотно, рукоять
#               слева. Стружка (Details) лежит в заднем левом углу, вне мест для предметов.
#               fx_dust (центр облака пыли при 0 → 1)
#     материалы: workbench_<N> (атлас: цвет 1024 × затенение, нормали 512) и workbench_<N>_roof (те же карты,
#                doubleSided); свечения нет
#   toolbox_old (отдельный объект мира вне площадки, справа от верстака)
#     Body (корпус, полозья, ручки, защёлки, уступы под лоток), lid (крышка «домиком»; шарнир — задний верхний край;
#     открыть — поворот вокруг локальной X на −108°), tray (съёмный лоток; точка — середина его дна; игра может
#     приподнять его при обыске, по умолчанию стоит на уступах)
#     пустышки: use (−0,55; 0; 0,55), поворот +135° вокруг Y — герой подходит с левого переднего угла под 45°
#               и приседает лицом к центру ящика; перёд героя — ось +Z пустышки в glTF; loot (откуда вылетают
#               доски и железо)
#     материал: toolbox_old (атлас 512: цвет и нормали)
import bpy, os, sys, json, math
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import bake as BK, unwrap_strips as US, bake_clean as BC

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BLEND = os.path.splitext(os.path.basename(bpy.data.filepath))[0]       # workbench_0 / workbench_1
STATE = int(BLEND[-1])
PREVIEW = os.path.join(os.environ.get('WB_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/workbench'), 'maps')
os.makedirs(PREVIEW, exist_ok=True)
vl = bpy.context.view_layer
I4 = Matrix.Identity(4)


def export_model(model, out_name, size, tree, normal_size=None, double_sided=(), before_bake=None, after_bake=None):
    """before_bake(copies) / after_bake(copies) — вызываются вокруг запекания, после чистки и развёртки
    (ящик: крышка открывается только на время запекания — затенение внутри как у открытого ящика, а чистка
    днищ и .glb — при закрытой крышке)."""
    parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('node') and o.get('model') == model]
    pivots = {o['export_node']: o for o in bpy.data.objects if o.get('export_node') and o.get('model') == model}
    fx = {o['export_empty']: o for o in bpy.data.objects if o.get('export_empty') and o.get('model') == model}
    root_src = [o for o in bpy.data.objects if o.get('model_root') == model][0]
    root_src.parent = None
    root_src.matrix_basis = I4.copy()                    # корень модели — в ноль (ящик в сцене стоит у верстака)
    vl.update()
    print('MODEL', model, 'PARTS', len(parts), 'PIVOTS', sorted(pivots), 'EMPTIES', sorted(fx))

    copies = BK.make_copies(parts, coll_name='Bake_' + model)
    for o in list(bpy.data.objects):                     # освободить чистые имена для узлов .glb
        if not o.name.endswith('_bake') and not o.name.startswith('src.'):
            o.name = 'src.' + o.name
    before = after = 0
    for c in copies:
        a, b = BK.cull_hidden(c)
        before += a; after += b
    print('CULL faces', before, '->', after)
    fill = US.unwrap_atlas_strips(copies, margin=0.0025 * 1024 / size)   # брусья лентой, между деталями ≥ 3 px
    print('ATLAS FILL %.1f%%' % (fill * 100))
    dens = {}
    for c in copies:
        dens.setdefault(c['node'], []).append((c['src'], round(BK.texel_density(c, size))))
    summary = {}
    for node, lst in dens.items():
        by = {}
        for src, d in lst:
            by.setdefault(src.split('.')[1] if src.startswith('src.') else src.split('.')[0], []).append(d)
        summary[node] = {k: int(sum(v) / len(v)) for k, v in by.items()}
    print('TEXEL px/m', json.dumps(summary, ensure_ascii=False))
    if before_bake:
        before_bake(copies)
    # поле достраивается по общей маске: острова разных деталей не затирают друг друга (см. lib/bake_clean.py)
    img_col, img_nrm = BC.bake_atlas_clean(copies, size, out_name, preview_dir=PREVIEW, normal_size=normal_size,
                                           color_samples=24, ao_samples=48)
    if after_bake:
        after_bake(copies)

    for m in bpy.data.materials:
        if m.name == out_name:
            m.name = 'src.' + m.name
    m_atlas = BK.atlas_material(out_name, img_col, img_nrm)
    # узлы с двусторонней отрисовкой (навес — одинарный лист): свой материал на тех же картах, doubleSided
    mats_ds = {}
    for node in double_sided:
        m2 = BK.atlas_material(out_name + '_' + node, img_col, img_nrm)
        m2.use_backface_culling = False
        mats_ds[node] = m2

    exp = bpy.data.collections.new('Export_' + model)
    bpy.context.scene.collection.children.link(exp)
    e_root = bpy.data.objects.new(out_name, None)
    exp.objects.link(e_root)
    frames = {out_name: I4.copy()}
    objs = {out_name: e_root}
    tris = {}
    groups = {name: [c for c in copies if c['node'] == name] for name, _, _ in tree}   # до соединения
    for name, parent, pv in tree:
        group = groups[name]
        if not group:
            print('SKIP empty node', name)
            continue
        mat = mats_ds.get(name, m_atlas)
        j = BK.join(group, name, lambda m, mat=mat: mat)
        fr = BK.frame_of(pivots[pv])
        BK.place(j, fr, frames[parent], objs[parent], exp)
        frames[name] = fr
        objs[name] = j
        tris[name] = BK.tris(j.data)
    for name, src in fx.items():
        e = bpy.data.objects.new(name, None)
        BK.place(e, BK.frame_of(src), I4, e_root, exp)
        objs[name] = e
    print('TRIS', out_name, json.dumps(tris), 'TOTAL', sum(tris.values()))
    path = os.path.join(ROOT_DIR, 'art', 'export', out_name + '.glb')
    BK.export_glb(list(objs.values()), path)
    info = BK.glb_info(path)
    info['tris'] = tris
    info['texel_px_per_m'] = summary
    info['atlas_fill'] = round(fill * 100, 1)
    info['atlas_size'] = size
    with open(os.path.join(PREVIEW, out_name + '_glb_report.json'), 'w') as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    for n in info['nodes']:
        print('NODE', '  ' * n['depth'] + str(n['name']), n.get('tris', ''), n.get('materials', ''), n['translation'],
              n['rotation'])
    for m in info['materials']:
        print('MAT', m)
    print('IMAGES', info['images'])
    print('SIZE glTF (x, y-вверх, z-вперёд)', info['size_xyz_gltf'], 'BYTES', info['bytes'])
    for o in objs.values():                               # чтобы следующая модель не задела эту
        o.hide_render = True
    return info


WB_TREE = [('Body', BLEND, 'Body'), ('Details', BLEND, 'Details'), ('roof', BLEND, 'roof'),
           ('vise_jaw', BLEND, 'vise_jaw'), ('vise_screw', 'vise_jaw', 'vise_screw')]
if STATE == 1:
    WB_TREE.append(('workpiece', BLEND, 'workpiece'))
ONLY = os.environ.get('WB_ONLY', '')                    # WB_ONLY=tb — выгрузить только ящик (из workbench_0.blend)
if ONLY != 'tb':
    export_model('wb', BLEND, 2048, WB_TREE, normal_size=1024, double_sided=('roof',))

if STATE == 0 and ONLY != 'wb':                      # WB_ONLY=wb — только верстак
    # Ящик печётся с ОТКРЫТОЙ крышкой (угол как build_workbench.LID_OPEN): внутри — затенение открытого ящика,
    # тёмное только в углах; закрытая крышка заперла бы внутренность в темноту. Чистка днищ и выгрузка — при
    # закрытой крышке: копии крышки поворачиваются только на время запекания. В игру ящик уходит закрытым.
    LID_OPEN = math.radians(-108)
    lid = [o for o in bpy.data.objects if o.get('export_node') == 'lid' and o.get('model') == 'tb'][0]
    lid.rotation_euler = (0, 0, 0)
    vl.update()

    def lid_turn(copies, opening):
        lid.rotation_euler = (0, 0, 0); vl.update()
        m_close = lid.matrix_world.copy()
        lid.rotation_euler = (LID_OPEN, 0, 0); vl.update()
        m_open = lid.matrix_world.copy()
        # сама точка крышки тоже открывается на время запекания: краска крышки задана в её координатах
        # (build_workbench.M_TB_LID, space = точка крышки) и должна ехать вместе с копиями
        lid.rotation_euler = (LID_OPEN if opening else 0.0, 0, 0); vl.update()
        m = m_open @ m_close.inverted() if opening else m_close @ m_open.inverted()
        n = 0
        for c in copies:
            if c['node'] == 'lid':
                c.matrix_world = m @ c.matrix_world
                n += 1
        vl.update()
        print('LID', 'opened for bake' if opening else 'closed after bake', 'parts', n)

    export_model('tb', 'toolbox_old', 2048,
                 [('Body', 'toolbox_old', 'Body'), ('lid', 'toolbox_old', 'lid'), ('tray', 'toolbox_old', 'tray')],
                 normal_size=1024, before_bake=lambda cs: lid_turn(cs, True), after_bake=lambda cs: lid_turn(cs, False))
print('EXPORT DONE')

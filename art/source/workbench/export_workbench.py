# Выгрузка верстака в игру: запекание атласа и art/export/workbench_<N>.glb; из workbench_0.blend — ещё
# art/export/toolbox_old.glb (ящик прежнего хозяина, крышка закрыта).
#
# Запуск (после build_workbench.py, который сохраняет workbench_<N>.blend):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/workbench/workbench_1.blend --python art/source/workbench/export_workbench.py --python-exit-code 1
#   "$B" -b art/source/workbench/workbench_0.blend --python art/source/workbench/export_workbench.py --python-exit-code 1
# Превью запечённых карт и отчёт о .glb — в WB_RENDERS/maps (по умолчанию временная папка сборщика).
#
# Договор с игрой (Babylon.js). Оси glTF: +Y вверх, фасад смотрит в +Z (в Blender −Y, к камере); корень — на земле
# в центре площадки 3 × 2,5 м, без поворота, игровой масштаб.
#   workbench_0 / workbench_1
#     Body        — стол, ножки, щит, столбы, прогон, стропила, подкосы, камни (неподвижное)
#     roof        — профлист навеса (и заплата у ур. 1); отдельно, чтобы игра могла сделать его прозрачным,
#                   когда герой под навесом (Стиль 2.4); шарнир — верх правого столба
#     vise_jaw    — подвижная губка тисков: ездит вдоль своей локальной оси Z glTF (в Blender — Y); открыть — к фасаду,
#                   в +Z glTF (−Y Blender), ход до 0,1 м
#       vise_screw — винт с рукояткой: вращается вокруг своей локальной оси Z glTF (в Blender — Y)
#     workpiece   — только ур. 1: железная полоса в тисках; игра показывает её, пока идёт крафт, иначе прячет
#     Details     — гвозди, болты, инструменты на щите, стружка, проволока: общий внешний контур, без внутренних линий
#     пустышки: use (стоит герой; его перёд — ось +Z пустышки в glTF = −Y в Blender), bubble, vise, fx_work,
#               out_top (готовый предмет на столешнице), fx_dust (центр облака пыли при переходе 0 → 1)
#     материал: workbench_<N> (атлас 1024: цвет × затенение, нормали); свечения нет
#   toolbox_old
#     Body, lid (шарнир — задний верхний край; открыть — поворот вокруг локальной X на −108°), Details
#     пустышки: use (герой приседает лицом к ящику; перёд героя — ось +Z пустышки в glTF), loot (откуда вылетают
#               доски и железо)
#     материал: toolbox_old (атлас 512)
import bpy, os, sys, json
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import bake as BK

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BLEND = os.path.splitext(os.path.basename(bpy.data.filepath))[0]       # workbench_0 / workbench_1
STATE = int(BLEND[-1])
PREVIEW = os.path.join(os.environ.get('WB_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/workbench'), 'maps')
os.makedirs(PREVIEW, exist_ok=True)
vl = bpy.context.view_layer
I4 = Matrix.Identity(4)


def export_model(model, out_name, size, tree):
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
    fill = BK.unwrap_atlas(copies, margin=0.004)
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
    img_col, img_nrm = BK.bake_atlas(copies, size, out_name, preview_dir=PREVIEW)

    for m in bpy.data.materials:
        if m.name == out_name:
            m.name = 'src.' + m.name
    m_atlas = BK.atlas_material(out_name, img_col, img_nrm)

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
        j = BK.join(group, name, lambda m: m_atlas)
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
export_model('wb', BLEND, 1024, WB_TREE)

if STATE == 0:
    lid = [o for o in bpy.data.objects if o.get('export_node') == 'lid' and o.get('model') == 'tb'][0]
    lid.rotation_euler = (0, 0, 0)                       # в игру ящик уходит закрытым, открывает игра
    vl.update()
    export_model('tb', 'toolbox_old', 512,
                 [('Body', 'toolbox_old', 'Body'), ('Details', 'toolbox_old', 'Details'), ('lid', 'toolbox_old', 'lid')])
print('EXPORT DONE')

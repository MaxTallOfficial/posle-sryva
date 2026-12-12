# Выгрузка газонокосильщика в игру: запекание атласа и art/export/mower.glb, картинки рожиц art/export/mower-faces/.
# Из mower_wreck.blend (собран с флагом wreck) — остов для убежища art/export/mower_wreck.glb.
#
# Запуск (после build_mower.py, который сохраняет .blend):
#   B="/Users/maxtall/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
#   "$B" -b art/source/mower/mower.blend --python art/source/mower/export_mower.py --python-exit-code 1
#   "$B" -b art/source/mower/mower_wreck.blend --python art/source/mower/export_mower.py --python-exit-code 1
# Превью запечённых карт и отчёт о .glb — в MOWER_RENDERS/maps (по умолчанию временная папка сборщика).
#
# Договор с игрой (Babylon.js), mower.glb:
#   Mower (корень на земле под центром деки, без поворота, игровой масштаб; перёд — +Z glTF)
#     Body, Details, Wheel_FL/FR/RL/RR (ось — локальная X), Blades (вертикаль), MotorCover, Bag,
#     HeadPivot → Head, Face, Antenna;
#     пустышки RearAxle, Sparks, Smoke, ChuteOut, WeakSpot, SearchPoint, SearchStand_L, SearchStand_R
#   материалы: Mower (атлас: цвет×затенение, нормали), MowerFace (экран, UV 0–1 на матрицу 12×6, стекло в трещинах),
#              MowerLight (полоса по плечу деки и кольцо регулятора: основа тёмная, свечение белое — цвет задаёт игра;
#                          UV полосы: U 0→1 по периметру от середины передней кромки через левый борт, V поперёк;
#                          UV кольца: U 0→1 по кругу, V поперёк),
#              MowerVent (горячая решётка — слабое место: основа тёмная, свечение белое — цвет задаёт игра)
# mower_wreck.glb:
#   MowerWreck → Body, Details, MotorCover (снимается на 50%), HeadPivot → Head, Face,
#     Loose (высокая трава на земле вокруг остова; без перекоса, игра не обводит её контуром);
#     пустышки Hit, Sparks, SearchPoint, SearchStand_L, SearchStand_R
#   материалы: Mower (атлас остова), MowerFace (тёмное стекло в трещинах; свечение — сбойная рожица, сила 0:
#              игра коротко зажигает его на последнем ударе)
import bpy, os, sys, json, math
import numpy as np

for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'faces', 'check_mower')]:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import bake as BK
import faces as F

WRECK = bpy.context.scene.get('variant') == 'wreck'
ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT_GLB = os.path.join(ROOT_DIR, 'art', 'export', 'mower_wreck.glb' if WRECK else 'mower.glb')
FACES_DIR = os.path.join(ROOT_DIR, 'art', 'export', 'mower-faces')
PREVIEW = os.path.join(os.environ.get('MOWER_RENDERS', '/private/tmp/claude-501/s/085864068538/scratchpad/mower-v3'),
                       'maps_wreck' if WRECK else 'maps')
SIZE, NORMAL_SIZE = 1024, 512
EMIT_STRENGTH = 3.0
os.makedirs(PREVIEW, exist_ok=True)


def matrix(rows):
    return np.array([[1.0 if ch == '#' else 0.0 for ch in r] for r in rows], dtype=np.float32)


def dots(mat, px=32, r=0.36, on=(1, 1, 1), off=(0, 0, 0), bg=(0, 0, 0)):
    """Матрица → картинка с круглыми точками (сглаженные края). Значения — уже в sRGB."""
    h, w = mat.shape
    yy, xx = np.mgrid[0:h * px, 0:w * px].astype(np.float32) + 0.5
    cx = (xx % px) / px - 0.5
    cy = (yy % px) / px - 0.5
    d = np.sqrt(cx * cx + cy * cy)
    a = np.clip((r - d) * px + 0.5, 0, 1)
    lit = np.kron(mat, np.ones((px, px), dtype=np.float32))
    out = np.zeros((h * px, w * px, 4), dtype=np.float32)
    for c in range(3):
        dotc = off[c] + (on[c] - off[c]) * lit
        out[..., c] = bg[c] * (1 - a) + dotc * a
    out[..., 3] = 1
    return out


def srgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lin(h):
    return tuple(((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in srgb(h)) + (1.0,)


GLASS, UNLIT, CRACK = srgb('#121418'), srgb('#262B30'), srgb('#AEB6C0' if WRECK else '#5A626C')   # остов: трещины видны

# ---------- рожицы: 12×6, 1 пиксель = 1 точка, белое — горит (общие для косилки и остова) ----------
if not WRECK:
    os.makedirs(FACES_DIR, exist_ok=True)
    for name, rows in F.FACES.items():
        m = matrix(rows)
        arr = np.ones((F.ROWS, F.COLS, 4), dtype=np.float32)
        arr[..., 0] = arr[..., 1] = arr[..., 2] = m
        img = bpy.data.images.new('face_png_' + name, F.COLS, F.ROWS, alpha=False)
        img.colorspace_settings.name = 'sRGB'
        img.pixels.foreach_set(np.ascontiguousarray(arr[::-1]).ravel())
        BK.save_png(img, os.path.join(FACES_DIR, name + '.png'))
    # превью рожиц для проверки: сверху — сами PNG крупно, снизу — как выглядят на стекле с трещинами
    crk = F.crack_mask(F.COLS * 24, F.ROWS * 24, F.CRACKS, 1.4)[..., None]
    tiles_top, tiles_bot = [], []
    for name, rows in F.FACES.items():
        m = matrix(rows)
        big = np.kron(m, np.ones((24, 24), dtype=np.float32))
        t = np.ones(big.shape + (4,), dtype=np.float32)
        t[..., 0] = t[..., 1] = t[..., 2] = big * 0.92 + 0.04
        tiles_top.append(t)
        b = dots(m, 24, on=srgb('#9CF2FF'), off=UNLIT, bg=GLASS)
        lit = np.kron(m, np.ones((24, 24), dtype=np.float32))[..., None] > 0
        b[..., :3] = np.where(lit, b[..., :3], b[..., :3] * (1 - crk * 0.85) + np.array(CRACK) * crk * 0.85)
        tiles_bot.append(b)
    gap = 12
    H, W = tiles_top[0].shape[:2]
    sheet = np.ones((2 * H + 3 * gap, len(tiles_top) * (W + gap) + gap, 4), dtype=np.float32) * 0.85
    for i, (a, b) in enumerate(zip(tiles_top, tiles_bot)):
        x = gap + i * (W + gap)
        sheet[gap:gap + H, x:x + W] = a
        sheet[2 * gap + H:2 * gap + 2 * H, x:x + W] = b
    sh_img = BK.image_from_array('faces_sheet', sheet)
    BK.save_png(sh_img, os.path.join(PREVIEW, 'faces_preview.png'))
    BK.save_png(sh_img, os.path.join(FACES_DIR, 'preview.png'))  # обзор для людей, игре не нужен
    print('FACES ORDER', list(F.FACES.keys()))

# ---------- детали модели ----------
parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('node')]
pivots = {o['export_node']: o for o in bpy.data.objects if o.get('export_node')}
fx = {o['export_empty']: o for o in bpy.data.objects if o.get('export_empty')}
root_src = bpy.data.objects['pv.Mower']
assert root_src.matrix_world == root_src.matrix_world.Identity(4), 'корень в .blend должен стоять в нуле'
print('VARIANT', 'wreck' if WRECK else 'mower', 'PARTS', len(parts), 'PIVOTS', sorted(pivots), 'EMPTIES', sorted(fx))

copies = BK.make_copies(parts)
for o in list(bpy.data.objects):          # освободить чистые имена для узлов .glb
    if not o.name.endswith('_bake') and not o.name.startswith('src.'):
        o.name = 'src.' + o.name
copies = BK.split_special(copies)
atlas = [c for c in copies if not c.get('export_as')]
special = [c for c in copies if c.get('export_as')]
before = after = 0
for c in atlas:
    a, b = BK.cull_hidden(c)
    before += a; after += b
print('CULL faces', before, '->', after)

# правое колесо — зеркало левого: общая развёртка, в атласе одни острова на пару
mirror = {c['src']: c for c in atlas}
shared = [c for c in atlas if c.get('uv_mirror_of') and c['uv_mirror_of'] in mirror]
own = [c for c in atlas if c not in shared]
fill = BK.unwrap_atlas(own, margin=0.004)
for c in shared:
    for uv in list(c.data.uv_layers):
        c.data.uv_layers.remove(uv)
    c.data.uv_layers.new(name='UVMap')
    miss = BK.copy_uv_mirror(mirror[c['uv_mirror_of']], c, axis=0)
    print('UV MIRROR', c['src'], '<-', c['uv_mirror_of'], 'unmatched faces', miss)
    assert miss == 0, c['src']
print('ATLAS FILL %.1f%%' % (fill * 100))
dens = {}
for c in atlas:
    dens.setdefault(c['node'], []).append((c['src'], round(BK.texel_density(c, SIZE))))
print('TEXEL px/m', json.dumps(dens, ensure_ascii=False))
img_col, img_nrm = BK.bake_atlas(own, SIZE, 'mower', preview_dir=PREVIEW, normal_size=NORMAL_SIZE)

# ---------- итоговые материалы ----------
for m in bpy.data.materials:              # имена материалов превью освобождаем для итоговых
    if m.name in ('Mower', 'MowerFace', 'MowerLight', 'MowerVent'):
        m.name = 'src.' + m.name
M_ATLAS = BK.atlas_material('Mower', img_col, img_nrm)
crk = F.crack_mask(384, 192, F.CRACKS_WRECK if WRECK else F.CRACKS, 3.4 if WRECK else 1.6)[..., None]
glass = dots(np.zeros((F.ROWS, F.COLS), dtype=np.float32), 32, off=GLASS if WRECK else UNLIT, bg=GLASS)   # остов: экран чёрный, без точек
glass[..., :3] = glass[..., :3] * (1 - crk * 0.85) + np.array(CRACK) * crk * 0.85
face_base = BK.image_from_array('mower_face_glass', glass)
BK.save_png(face_base, os.path.join(PREVIEW, 'mower_face_glass.png'))
face_emit = BK.image_from_array('mower_face_emp' if WRECK else 'mower_face_idle',
                                dots(matrix(F.FACES['emp' if WRECK else 'idle']), 32, on=(0, 0, 0) if WRECK else (1, 1, 1), off=(0, 0, 0), bg=(0, 0, 0)))
M_FACE = BK.emissive_material('MowerFace', None, face_emit, 0.0 if WRECK else EMIT_STRENGTH, base_img=face_base,
                              roughness=0.3)
white = BK.image_from_array('mower_light_white', np.ones((4, 4, 4), dtype=np.float32))
DARK = lin('#3A3E44')                     # рассеиватель без питания тёмный; цвет и свечение задаёт игра
M_LIGHT = BK.emissive_material('MowerLight', DARK, white, EMIT_STRENGTH)
M_VENT = BK.emissive_material('MowerVent', DARK, white, EMIT_STRENGTH)
for c in special:
    if c['export_as'] in ('MowerLight', 'MowerVent') and not c.get('keep_uv'):
        me = c.data
        uv = me.uv_layers.active or me.uv_layers.new(name='UVMap')
        for l in uv.data:
            l.uv = (0.5, 0.5)


def mat_for(m):
    k = m.get('export_as') if m else None
    return {'MowerLight': M_LIGHT, 'MowerVent': M_VENT, 'MowerFace': M_FACE}.get(k, M_ATLAS)


# ---------- узлы ----------
exp = bpy.data.collections.new('Export')
bpy.context.scene.collection.children.link(exp)
e_root = bpy.data.objects.new('MowerWreck' if WRECK else 'Mower', None)
exp.objects.link(e_root)
I4 = e_root.matrix_world.copy()
frames = {'Mower': I4}
objs = {'Mower': e_root}
e_head = bpy.data.objects.new('HeadPivot', None)
BK.place(e_head, BK.frame_of(pivots['HeadPivot']), I4, e_root, exp)
frames['HeadPivot'] = BK.frame_of(pivots['HeadPivot'])
objs['HeadPivot'] = e_head
if WRECK:
    TREE = [('Body', 'Mower', 'Body'), ('Details', 'Mower', 'Details'), ('MotorCover', 'Mower', 'MotorCover'),
            ('Head', 'HeadPivot', 'HeadPivot'), ('Face', 'HeadPivot', 'HeadPivot'), ('Loose', 'Mower', 'Loose')]
else:
    TREE = [('Body', 'Mower', 'Body'), ('Details', 'Mower', 'Details'),
            ('Wheel_FL', 'Mower', 'Wheel_FL'), ('Wheel_FR', 'Mower', 'Wheel_FR'),
            ('Wheel_RL', 'Mower', 'Wheel_RL'), ('Wheel_RR', 'Mower', 'Wheel_RR'),
            ('Blades', 'Mower', 'Blades'), ('MotorCover', 'Mower', 'MotorCover'), ('Bag', 'Mower', 'Bag'),
            ('Head', 'HeadPivot', 'HeadPivot'), ('Face', 'HeadPivot', 'HeadPivot'), ('Antenna', 'HeadPivot', 'Antenna')]
tris = {}
groups = {name: [c for c in copies if c['node'] == name] for name, _, _ in TREE}   # до соединения: потом копии удаляются
left = [c['src'] for c in copies if c['node'] not in groups]
assert not left, 'детали без узла: %s' % left
for name, parent, pv in TREE:
    group = groups[name]
    if WRECK and name == 'Loose' and not group:                # травы у остова нет (приёмка 2026-12-12): узел остаётся пустым
        e = bpy.data.objects.new(name, None)
        BK.place(e, BK.frame_of(pivots[pv]), frames[parent], objs[parent], exp)
        objs[name], tris[name] = e, 0
        continue
    assert group, name
    j = BK.join(group, name, mat_for)
    fr = BK.frame_of(pivots[pv])
    BK.place(j, fr, frames[parent], objs[parent], exp)
    objs[name] = j
    tris[name] = BK.tris(j.data)
for name, src in fx.items():
    e = bpy.data.objects.new(name, None)
    BK.place(e, BK.frame_of(src), I4, e_root, exp)
    objs[name] = e
print('TRIS', json.dumps(tris), 'TOTAL', sum(tris.values()))

BK.export_glb(list(objs.values()), OUT_GLB)
info = BK.glb_info(OUT_GLB)
with open(os.path.join(PREVIEW, 'glb_report.json'), 'w') as f:
    json.dump(info, f, ensure_ascii=False, indent=1)
for n in info['nodes']:
    print('NODE', '  ' * n['depth'] + str(n['name']), n.get('tris', ''), n.get('materials', ''), n['translation'],
          n['rotation'] if n['rotation'] != [0, 0, 0, 1] else '')
for m in info['materials']:
    print('MAT', m)
print('IMAGES', info['images'])
print('SIZE glTF (x, y-вверх, z-вперёд)', info['size_xyz_gltf'], 'BYTES', info['bytes'])

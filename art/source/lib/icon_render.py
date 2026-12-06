# Значок предмета для интерфейса — общий скрипт обоих потоков (правило пользователя 2026-12-06: значок делается
# вместе с каждой моделью; .claude/agents/model-builder.md, пункт 2а).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/tools_hero.glb
#   python3 art/source/lib/blender_run.py art/source/lib/icon_render.py -- art/export/toolbox_old.glb
#   … -- файл.glb roots=tool_axe_stone,tool_pick_stone   — только эти корни
#   … -- файл.blend roots=Имя                              — объект из .blend (материалы — как в .blend)
# Пресеты kind=building|item|resource (по умолчанию: building, если в модели есть пустышка use, иначе item):
#   building — ровно ракурс игровой камеры (lib/camera_iso.json: орто, наклон 45°, азимут 45° — с юго-востока),
#              модель стоит как в игре, без поворотов;
#   item, resource — вещь лежит, как в инвентаре: плоские и длинные кладутся плашмя (самая тонкая ось — вверх),
#              вид сверху-спереди под 57° от горизонта, длинные — по диагонали, рабочий конец вверху справа;
#              под вещью мягкая тень.
# Необязательно: out=папка (по умолчанию art/export/icons), name=имя (если корень один), hide=decal,fx_
#   (подстроки имён узлов, которые не рисуем; по умолчанию decal), size=256, pad=0.08, check=папка (лист проверки:
#   значки 256 / 128 / 48 на светлом и тёмном фоне).
#
# Что делает:
#   - грузит .glb; каждый корень (узел без родителя; у контейнеров вроде tools_hero.glb их несколько) — свой значок
#     <корень>.png (256 × 256) и <корень>_128.png в art/export/icons/;
#   - материалы .glb (Principled с запечённым цветом, нормалями, свечением) заменяются тун-шейдером из lib/toon.py
#     с теми же картами: тот же свет, что в игре и в превью (две мягкие ступени look.TOON_DAY, холодная тень);
#   - ракурс единый: 3/4 сверху-спереди-слева (камера с −X −Y +Z, сверху 35°, Каталог 1.7), ортографическая камера;
#     если в модели есть пустышка icon_view (у предмета — внутри его корня), камера берёт её поворот: смотрит вдоль
#     её −Z, верх кадра — её +Y (как камера Blender);
#   - солнце — как в игре, спереди-слева сверху (preview.make_sun);
#   - фон прозрачный; контур — тонкая тёмная линия по внешнему силуэту (~1,5 px на любом размере), тон — тёмный
#     тон самой вещи у края (как контур в игре, look.OUTLINE);
#   - предмет вписан в квадрат с полями pad (8 %) по большей стороне, по центру.
import bpy, os, sys, math
import numpy as np
from mathutils import Vector, Matrix

for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:  # постоянный Blender: свежие модули
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import toon, preview as P, look
from lib.nodes import put, S

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SRC = [a for a in args if '=' not in a][0]
OPT = dict(a.split('=', 1) for a in args if '=' in a)
SRC = SRC if os.path.isabs(SRC) else os.path.join(ROOT_DIR, SRC)
OUT = OPT.get('out', os.path.join(ROOT_DIR, 'art', 'export', 'icons'))
OUT = OUT if os.path.isabs(OUT) else os.path.join(ROOT_DIR, OUT)
SIZE = int(OPT.get('size', 256))
PAD = float(OPT.get('pad', 0.08))
HIDE = [h for h in OPT.get('hide', 'decal').split(',') if h]
WANT = [r for r in OPT.get('roots', '').split(',') if r]
CHECK = OPT.get('check')
REND = 4 * SIZE          # рендер вчетверо крупнее: значки 256 и 128 — уменьшением, без лесенок
os.makedirs(OUT, exist_ok=True)

sc = P.setup_scene((REND, REND), 64)
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.use_compositing = False         # контур рисуем сами по альфе (поверх прозрачного фона)
toon.set_toon_mode(False)

# ---------- загрузка ----------
before = set(bpy.data.objects)
if SRC.endswith('.glb') or SRC.endswith('.gltf'):
    bpy.ops.import_scene.gltf(filepath=SRC)
    FROM_GLB = True
else:
    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        if o is not None and o.type in ('MESH', 'EMPTY', 'CURVE'):
            sc.collection.objects.link(o)
    FROM_GLB = False
new = [o for o in bpy.data.objects if o not in before]
for o in new:
    if o.type not in ('MESH', 'EMPTY'):
        bpy.data.objects.remove(o, do_unlink=True)
new = [o for o in bpy.data.objects if o not in before]
bpy.context.view_layer.update()


def toonify(mat):
    """Principled из .glb → тун-шейдер с теми же картами (цвет, нормали, свечение)."""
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
    ec = S(pb, 'Emission Color')
    es = S(pb, 'Emission Strength')
    if ec.is_linked:
        nt.links.new(ec.links[0].from_socket, g.inputs['Emit'])
        g.inputs['EmitStrength'].default_value = es.default_value
    else:
        g.inputs['Emit'].default_value = ec.default_value
        g.inputs['EmitStrength'].default_value = es.default_value if max(ec.default_value[:3]) > 0.01 else 0.0
    for k in ('Raster', 'Gloss', 'Rim'):
        g.inputs[k].default_value = 0.0
    nt.links.new(g.outputs['Shader'], out.inputs['Surface'])
    # альфа (листья, декали): смешать с прозрачным
    al = pb.inputs['Alpha']
    if al.is_linked:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(al.links[0].from_socket, mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(g.outputs['Shader'], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs['Surface'])


if FROM_GLB:
    for m in {s.material for o in new if o.type == 'MESH' for s in o.material_slots if s.material}:
        toonify(m)

roots = [o for o in new if o.parent is None]
# у .glb с одним общим корнем-обёрткой (без сеток) берём его детей
if len(roots) == 1 and roots[0].type == 'EMPTY' and not WANT and len(roots[0].children) > 1 and \
        all(c.type == 'EMPTY' for c in roots[0].children):
    roots = list(roots[0].children)
if WANT:
    allr = {o.name: o for o in new}
    roots = [allr[r] for r in WANT]


def desc(o):
    out = [o]
    for c in o.children:
        out += desc(c)
    return out


def hidden(o):
    x = o
    while x is not None:
        if any(h in x.name for h in HIDE):
            return True
        x = x.parent
    return False


# ---------- камера ----------
cam = P.ST['cam']
cam.data.type = 'ORTHO'
DEF_DIR = Vector((-1.0, -1.25, 0.0)).normalized()        # спереди-слева
DEF_DIR = (DEF_DIR * math.cos(math.radians(35)) + Vector((0, 0, math.sin(math.radians(35))))).normalized()


KIND = 'legacy'
WORK = []      # узлы рабочего конца предмета (ставит цикл рендера)
import json
ISO = json.load(open(os.path.join(HERE, 'camera_iso.json')))


def view_dir(elev_deg, az_deg):
    """направление от цели к камере: az 0 — камера на юге (−Y), плюс — к востоку"""
    e, a = math.radians(elev_deg), math.radians(az_deg)
    return Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))


ITEM_ELEV = 57.0


def mesh_pts(meshes):
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        me = o.evaluated_get(dg).to_mesh()
        pts += [o.matrix_world @ v.co for v in me.vertices]
        o.evaluated_get(dg).to_mesh_clear()
    return pts


def lay_item(root, meshes):
    """вещь лежит: если она плоская или длинная (самая тонкая ось < 0,5 средней), тонкая ось — вверх; потом
    поворот вокруг вертикали: длинная ось — по диагонали кадра, рабочий конец вверху справа"""
    bpy.context.view_layer.update()
    root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    P3 = np.array([tuple(p) for p in mesh_pts(meshes)])
    dims = P3.max(0) - P3.min(0)
    order = np.argsort(dims)
    R = Matrix.Identity(3)
    # ресурсы уже лежат кучкой как на земле — их не переворачиваем
    if KIND == 'item' and order[0] != 2 and (dims[order[0]] < 0.5 * dims[order[1]] or order[2] == 2):
        R = Matrix.Rotation(math.radians(90), 3, 'Y' if order[0] == 0 else 'X')
    root.matrix_world = R.to_4x4()
    bpy.context.view_layer.update()
    vd = view_dir(ITEM_ELEV, 0)
    C = (-vd).to_track_quat('-Z', 'Y').to_matrix().transposed()
    pts = mesh_pts(meshes)
    a = np.array([tuple(p) for p in pts])
    xy = a[:, :2] - a[:, :2].mean(0)
    w, v = np.linalg.eigh(xy.T @ xy)
    long_ = w[1] > 4.0 * max(w[0], 1e-9)
    work = [o.matrix_world.translation for o in WORK]
    if work:          # предмет по договору: рабочий конец по −Z предмета — эта ось и есть длинная
        ax = R @ Vector((0, 0, -1))
        if abs(ax.z) < 0.7:
            v = np.array([[0.0, ax.x], [0.0, ax.y]])
            long_ = True
    best = None
    for k in range(72):
        yaw = math.radians(5 * k)
        Rz = Matrix.Rotation(yaw, 3, 'Z')
        if long_:
            d3 = Rz @ Vector((v[0, 1], v[1, 1], 0))
            if work:
                wc = Rz @ (sum(work, Vector()) / len(work) - Vector(tuple(a.mean(0))))
                if wc.dot(d3) < 0:
                    d3 = -d3
            q = C @ d3
            err = abs(math.atan2(q.y, q.x) - math.radians(40))
        else:
            err = 0.0 if k == 0 else 1.0
        if best is None or err < best[0]:
            best = (err, Rz)
    root.matrix_world = (best[1] @ R).to_4x4()
    bpy.context.view_layer.update()


def place_camera(meshes, view):
    if view is not None:
        R = view.matrix_world.to_quaternion().to_matrix()
    elif KIND == 'building':
        R = (-view_dir(ISO['elevation_deg'], ISO['azimuth_deg'])).to_track_quat('-Z', 'Y').to_matrix()
    elif KIND in ('item', 'resource'):
        R = (-view_dir(ITEM_ELEV, 0)).to_track_quat('-Z', 'Y').to_matrix()
    else:
        fwd = -DEF_DIR                                    # куда смотрит камера
        R = fwd.to_track_quat('-Z', 'Y').to_matrix()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    # точнее, чем по коробкам: по вершинам
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        me = o.evaluated_get(dg).to_mesh()
        Mw = o.matrix_world
        pts += [Mw @ v.co for v in me.vertices]
        o.evaluated_get(dg).to_mesh_clear()
    Ri = R.transposed()
    loc = [Ri @ p for p in pts]
    if view is None and KIND == 'legacy' and OPT.get('roll', '1') != '0':
        # длинная вещь (инструмент, ствол) — по диагонали кадра, как принято у значков: длинная ось из левого
        # нижнего угла в правый верхний, широкий конец (голова, полотно) — вверху справа
        a = np.array([(p.x, p.y) for p in loc])
        c = a - a.mean(0)
        w, v = np.linalg.eigh(c.T @ c)
        ax = v[:, 1]
        P3 = np.array([tuple(p) for p in pts])
        dims = np.sort(P3.max(0) - P3.min(0))
        # длинная вещь: втрое длиннее ширины или вдвое длиннее и плоская (топор, кирка: 0,7 × 0,35 × 0,1)
        if dims[2] >= 3.0 * dims[1] or (dims[2] >= 1.8 * dims[1] and dims[0] <= 0.45 * dims[1]):
            t = c @ ax
            perp = np.abs(c @ v[:, 0])
            hi, lo = t > np.percentile(t, 80), t < np.percentile(t, 20)
            # рабочий конец: по узлам head / blade / tip / muzzle, если они есть, иначе — где вещь шире
            work = [o.matrix_world.translation for o in WORK]
            if work:
                wc = sum(work, Vector()) / len(work)
                q = Ri @ wc
                if (np.array((q.x, q.y)) - a.mean(0)) @ ax < 0:
                    ax = -ax
            elif perp[hi].max() + perp[hi].mean() < perp[lo].max() + perp[lo].mean():
                ax = -ax
            ang = math.atan2(ax[1], ax[0]) - math.radians(45)
            R = R @ Matrix.Rotation(ang, 3, 'Z')
            Ri = R.transposed()
            loc = [Ri @ p for p in pts]
    xs, ys, zs = [p.x for p in loc], [p.y for p in loc], [p.z for p in loc]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    ext = max(max(xs) - min(xs), max(ys) - min(ys))
    cam.data.ortho_scale = ext / (1 - 2 * PAD)
    cam.data.clip_start = 0.01
    cam.data.clip_end = 1000
    zc = max(zs) + 5.0
    cam.matrix_world = Matrix.Translation(R @ Vector((cx, cy, zc))) @ R.to_4x4()


# ---------- обработка картинки ----------
def down(a, f):
    """уменьшение в f раз усреднением (с умножением на альфу — без тёмной каймы)"""
    h, w = a.shape[:2]
    pm = a.copy()
    pm[..., :3] *= pm[..., 3:4]
    pm = pm.reshape(h // f, f, w // f, f, 4).mean((1, 3))
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-4, pm[..., :3] / np.maximum(al, 1e-4), 0.0)
    return pm


def blur(m, r):
    """размытие квадратом радиуса r (дважды — почти гаусс)"""
    for _ in range(2):
        k = 2 * r + 1
        p = np.pad(m, ((r, r), (r, r)) + ((0, 0),) * (m.ndim - 2), mode='edge')
        c = np.cumsum(np.cumsum(p, 0), 1)
        c = np.pad(c, ((1, 0), (1, 0)) + ((0, 0),) * (m.ndim - 2))
        m = (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
    return m


def outline(a, width_px):
    """контур по внешнему силуэту: кольцо шириной width_px вокруг альфы, цвет — тёмный тон вещи у края"""
    al = a[..., 3]
    r = max(1, int(round(width_px)))
    grow = np.clip(blur(al, r) * 3.0, 0, 1)
    grow = np.maximum(grow, al)
    pm = a[..., :3] * al[..., None]
    avg = blur(pm, 3 * r) / np.maximum(blur(al, 3 * r), 1e-3)[..., None]
    col = avg * 0.36
    ring = np.clip(grow - al, 0, 1)
    out = np.zeros_like(a)
    out[..., :3] = a[..., :3] * al[..., None] + col * ring[..., None]
    out[..., 3] = np.clip(al + ring, 0, 1)
    out[..., :3] /= np.maximum(out[..., 3:4], 1e-4)
    return out


def make_icon(src, size):
    """render (REND²) → 2·size с контуром ~3 px → size (контур ~1,5 px)"""
    a = down(src, REND // (2 * size))
    a = outline(a, 3)
    if KIND in ('item', 'resource'):
        a = drop_shadow(a, 2 * size)
    return down(a, 2)


def drop_shadow(a, n):
    """мягкая тень под вещью: альфа, сплющенная по вертикали и сдвинутая вниз-вправо (солнце спереди-слева),
    размытая, тёмная полупрозрачная — под вещью"""
    al = a[..., 3]
    sh = np.zeros_like(al)
    dy, dx = int(0.025 * n), int(0.02 * n)
    sh[dy:, dx:] = al[:-dy or None, :-dx or None]
    sh = np.clip(blur(sh, max(2, int(0.02 * n))) * 0.45, 0, 1)
    out = a.copy()
    k = sh * (1 - al)
    tot = al + k
    out[..., :3] = (a[..., :3] * al[..., None] + np.array([0.10, 0.09, 0.08]) * k[..., None]) / np.maximum(tot, 1e-4)[..., None]
    out[..., 3] = np.clip(tot, 0, 1)
    return out


def sheet(icons, path):
    """лист проверки: 256, 128 и 48 px на светлом и тёмном фоне"""
    rows = []
    for bg in ((0.86, 0.84, 0.80), (0.20, 0.21, 0.23)):
        tiles = []
        for name, a256, a128 in icons:
            a48 = make_small(a256, 48)
            row = np.zeros((256, 256 + 128 + 48 + 24, 4), np.float32)
            for img, x in ((a256, 0), (a128, 264), (a48, 264 + 136)):
                h, w = img.shape[:2]
                row[:h, x:x + w] = img
            comp = row.copy()
            comp[..., :3] = row[..., :3] * row[..., 3:4] + np.array(bg) * (1 - row[..., 3:4])
            comp[..., 3] = 1.0
            tiles.append(comp)
        rows.append(np.concatenate(tiles, 0))
    P._save(np.concatenate(rows, 1), path)


def make_small(a256, n):
    """уменьшение до n px площадным ресэмплом (для проверки читаемости на 48 px)"""
    H = a256.shape[0]
    pm = a256.copy()
    pm[..., :3] *= pm[..., 3:4]
    edges = np.linspace(0, H, n + 1)
    out = np.zeros((n, n, 4), np.float32)
    ci = np.cumsum(np.cumsum(np.pad(pm, ((1, 0), (1, 0), (0, 0))), 0), 1)

    def area(y0, y1, x0, x1):
        return ci[y1, x1] - ci[y0, x1] - ci[y1, x0] + ci[y0, x0]
    e = np.round(edges).astype(int)
    for i in range(n):
        for j in range(n):
            s = area(e[i], e[i + 1], e[j], e[j + 1])
            out[i, j] = s / max(1, (e[i + 1] - e[i]) * (e[j + 1] - e[j]))
    al = out[..., 3:4]
    out[..., :3] = np.where(al > 1e-4, out[..., :3] / np.maximum(al, 1e-4), 0)
    return out


# ---------- рендер ----------
icons = []
tmp = os.path.join(bpy.app.tempdir or '/tmp', 'icon_render_tmp.png')
for root in roots:
    mine = set(desc(root))
    meshes = [o for o in mine if o.type == 'MESH' and not hidden(o)]
    if not meshes:
        print('SKIP (нет сеток)', root.name)
        continue
    for o in new:
        hide = o not in mine or hidden(o)
        o.hide_render = hide
    view = next((o for o in mine if o.name.split('.')[0] in ('icon_view',) or o.name.endswith('icon_view')), None)
    WORK[:] = [o for o in mine if o.name.split('.')[-1].split('_')[0] in ('head', 'blade', 'tip', 'muzzle')]
    KIND = OPT.get('kind') or ('building' if any(o.name.split('.')[-1] == 'use' for o in mine) else 'item')
    if KIND in ('item', 'resource') and view is None:
        lay_item(root, meshes)
    place_camera(meshes, view)
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    src = P._load(tmp)
    name = OPT.get('name') if (OPT.get('name') and len(roots) == 1) else root.name
    a256 = make_icon(src, SIZE)
    a128 = make_icon(src, SIZE // 2)
    P._save(a256, os.path.join(OUT, name + '.png'))
    P._save(a128, os.path.join(OUT, name + '_128.png'))
    icons.append((name, a256, a128))
    print('ICON', name, KIND, 'meshes', len(meshes))
if CHECK:
    CHECK = CHECK if os.path.isabs(CHECK) else os.path.join(ROOT_DIR, CHECK)
    os.makedirs(CHECK, exist_ok=True)
    base = os.path.splitext(os.path.basename(SRC))[0]
    sheet(icons, os.path.join(CHECK, 'icons_%s_check.png' % base))

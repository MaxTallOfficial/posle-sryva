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
# Обрезанный кадр длинных вещей (решение пользователя 2026-12-06, «как у майнкрафта»): crop=auto (по умолчанию off —
#   без него всё как раньше, байт в байт; на здания и kind=resource не действует). Длинная вещь (длина ≥ 6 толщин
#   тела) лежит точно по диагонали из левого нижнего угла в правый верхний (ось — −Z предмета по договору, иначе
#   главная ось силуэта), узнаваемая часть — целиком в кадре с полем вверху справа, обрезанный конец уходит за край
#   только в левом нижнем углу (без контура вдоль края, тень продолжается за край). Что считается узнаваемой частью:
#   - ствол (есть muzzle): дуло, коробка, рукоять до узла grip_r и магазин (узел mag*) целиком, режется приклад;
#   - клинок (blade, а широкое полотно — больше 40 % длины): полотно, гарда и рукоять до grip_r, режется навершие;
#   - остальное (топор, кирка, лопата, лом, удочка): широкие места подряд от конца (голова, полотно, катушка);
#     масштаб — тело вещи ~crop_px px на значке 256 (по умолчанию 22), видно crop_min…crop_max длины (0,45…0,70),
#     но голова — всегда целиком.
#   Если в кадр всё равно попадает ≥ 92 % длины — кадр обычный. Какой конец вверху справа: пустышка icon_focus
#   (если есть) > focus=корень:butt|work|<узел>,… (butt — конец без рабочих узлов; <узел> — например nozzle) >
#   рабочие узлы head / blade / tip / muzzle > более широкий конец. Удочки: focus=<удочка>:butt crop_min=0.3 —
#   хват с катушкой и часть бланка. crop_debug=1 — печать замеров.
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
CROP = OPT.get('crop', 'off') == 'auto'
CROP_PX = float(OPT.get('crop_px', 22))
CROP_MIN, CROP_MAX = float(OPT.get('crop_min', 0.45)), float(OPT.get('crop_max', 0.70))
FOCUS = dict(x.split(':', 1) for x in OPT.get('focus', '').split(',') if ':' in x)
CUR = dict(root='', focus=None, crop=False)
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
        # у стволов из Tripo дуло смотрит по −Y: длинной берём самую длинную ось, знак поправит рабочий конец
        ax = R @ (Vector((0, 0, -1)) if order[2] == 2 else Vector((order[2] == 0, order[2] == 1, 0)))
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


def width_profile(t, s, nb=48):
    edges = np.linspace(t.min(), t.max(), nb + 1)
    idx = np.clip(np.digitize(t, edges) - 1, 0, nb - 1)
    wid, mid = np.zeros(nb), np.zeros(nb)
    for i in range(nb):
        si = s[idx == i]
        if si.size:
            wid[i], mid[i] = si.max() - si.min(), (si.max() + si.min()) / 2
    return edges, wid, mid


def edge_pts(meshes, n_long=400):
    """точки по рёбрам сеток с шагом ~1/n_long длины вещи: у длинного черенка вершины только на концах,
    а профиль ширины нужен по всей длине"""
    dg = bpy.context.evaluated_depsgraph_get()
    V, E = [], []
    off = 0
    for o in meshes:
        me = o.evaluated_get(dg).to_mesh()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        M = np.array(o.matrix_world)
        co = co @ M[:3, :3].T + M[:3, 3]
        ed = np.empty(len(me.edges) * 2, np.int64)
        me.edges.foreach_get('vertices', ed)
        V.append(co)
        E.append(ed.reshape(-1, 2) + off)
        off += len(co)
        o.evaluated_get(dg).to_mesh_clear()
    V, E = np.concatenate(V), np.concatenate(E)
    step = max(1e-4, np.ptp(V, 0).max() / n_long)
    a, b = V[E[:, 0]], V[E[:, 1]]
    n = np.maximum(1, np.ceil(np.linalg.norm(b - a, axis=1) / step).astype(int))
    k = np.repeat(np.arange(len(E)), n)
    f = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)) / np.repeat(n, n)
    return np.concatenate([V, a[k] + (b[k] - a[k]) * f[:, None]])


def crop_camera(R, meshes):
    """обрезанный кадр длинной вещи (crop=auto): (R2, центр кадра в осях камеры, сторона кадра) или None"""
    P = edge_pts(meshes)
    root = bpy.data.objects[CUR['root']]
    nodes = desc(root)
    Ri = R.transposed()
    a = P @ np.array(Ri)[:2].T
    m0 = a.mean(0)
    c = a - m0
    w, v = np.linalg.eigh(c.T @ c)
    ax = v[:, 1]
    work = [o.matrix_world.translation for o in WORK]
    if work:
        # по договору рабочий конец — по −Z предмета: это и есть ось (точнее главной оси, которую
        # уводят в сторону магазин, приклад, головка кирки)
        z = Ri @ (root.matrix_world.to_3x3() @ Vector((0, 0, -1)))
        zz = np.array((z.x, z.y))
        n = np.linalg.norm(zz)
        if n > 0.5 and abs(zz @ ax) / n > math.cos(math.radians(30)):
            ax = zz / n
    pp = np.array((-ax[1], ax[0]))
    t, s = c @ ax, c @ pp
    L = t.max() - t.min()
    edges, wid, mid = width_profile(t, s)
    body = np.percentile(wid[wid > 0], 60)
    if L < 6.0 * body:                                        # не длинная — обычный кадр
        return None
    k = 8
    w_hi, w_lo = wid[-k:].max(), wid[:k].max()
    sign = 1.0 if w_hi >= w_lo else -1.0                     # по умолчанию — более широкий конец

    def side(pos):
        q = Ri @ pos
        return 1.0 if (np.array((q.x, q.y)) - m0) @ ax >= 0 else -1.0
    # какой конец вверху справа: пустышка icon_focus > focus=имя:butt|work|<узел> > рабочие узлы
    # (head / blade / tip / muzzle) > более широкий конец
    mode = FOCUS.get(CUR['root'])
    named = [o for o in nodes if mode and o.name.split('.')[-1] == mode]
    if CUR['focus'] is not None:
        sign = side(CUR['focus'].matrix_world.translation)
    elif named:
        sign = side(named[0].matrix_world.translation)
    elif mode in ('butt', 'work') and work:
        ws = side(sum(work, Vector()) / len(work))
        sign = ws if mode == 'work' else -ws
    elif work:
        sign = side(sum(work, Vector()) / len(work))
    ax = ax * sign
    # поворот камеры вокруг взгляда: ось вещи — точно по диагонали кадра, выбранный конец — вверху справа
    R2 = R @ Matrix.Rotation(math.atan2(ax[1], ax[0]) - math.radians(45), 3, 'Z')
    R2i = R2.transposed()
    M2 = np.array(R2i)[:2]
    xy = P @ M2.T
    x, y = xy[:, 0], xy[:, 1]
    r2 = math.sqrt(2.0)
    t, s = (x + y) / r2, (y - x) / r2

    def tt(pos):
        q = M2 @ np.array(tuple(pos))
        return (q[0] + q[1]) / r2
    edges, wid, mid = width_profile(t, s)
    tmax, tmin = t.max(), t.min()
    nb = len(wid)
    gun = any('muzzle' in o.name.split('.')[-1] for o in WORK) and mode != 'butt'
    # клинок (мачете, меч): широкое полотно на большей части длины — без гарды и рукояти это доска
    blade = (any(o.name.split('.')[-1].startswith('blade') for o in WORK) and mode != 'butt'
             and (wid >= 0.6 * wid.max()).mean() > 0.4)
    if gun or blade:
        # ствол: в кадре дуло, коробка, рукоять со спуском и магазин целиком, обрезается приклад;
        # клинок: полотно, гарда и рукоять до кисти, обрезается навершие
        head_t = tmax - 0.5 * L
        for o in nodes:
            nm = o.name.split('.')[-1]
            if nm == 'grip_r':
                head_t = min(head_t, tt(o.matrix_world.translation) - 0.02 * L)
            elif o.type == 'MESH' and nm.split('_')[0] in ('mag', 'magazine', 'drum'):
                q = edge_pts([o]) @ M2.T
                head_t = min(head_t, ((q[:, 0] + q[:, 1]) / r2).min() - 0.02 * L)
        V = tmax - head_t + 0.03 * L
    else:
        # узнаваемая часть: от выбранного конца — широкие места подряд (с разрывами до 8 %) в верхних 70 % длины
        head_t = tmax - 0.12 * L
        for i in range(nb - 1, -1, -1):
            if edges[i + 1] < tmax - 0.70 * L or head_t - edges[i + 1] > 0.08 * L:
                break                                          # широкое — только подряд от конца
            if wid[i] >= 1.4 * body:
                head_t = min(head_t, edges[i])
        head_len = tmax - head_t + 0.04 * L
        Vw = r2 * (body * 256.0 / CROP_PX) * (1 - PAD)       # сколько длины влезет при теле в crop_px
        V = max(min(max(Vw, CROP_MIN * L), CROP_MAX * L), head_len)
    if OPT.get('crop_debug'):
        print('CROPDBG', CUR['root'], 'gun' if gun else ('blade' if blade else ''), 'sign %d L %.3f body %.3f head %.0f%% V %.0f%%' % (
            sign, L, body, 100 * (tmax - head_t) / L, 100 * V / L))
    if V >= 0.9 * L:
        return None
    tcut = tmax - V
    near = (edges[1:] >= tcut - 0.04 * L) & (edges[:-1] <= tcut + 0.10 * L) & (wid > 0)
    sc = float(np.median(mid[near])) if near.any() else 0.0
    vis = t >= tcut
    keep = (t >= tcut + 0.35 * V) | (t >= head_t)            # это должно влезть целиком, с полем
    F = V / (r2 * (1 - PAD))
    for _ in range(40):
        h, mg = F / 2, PAD * F
        tc = max(np.max(r2 * (x[vis] - h + mg) + sc), np.max(r2 * (y[vis] - h + mg) - sc))
        xc, yc = (tc - sc) / r2, (tc + sc) / r2
        okx = np.all(x[keep] >= xc - h + mg * 0.35)
        oky = np.all(y[keep] >= yc - h + mg * 0.35)
        if okx and oky:
            break
        F *= 1.04
    vf = min(1.0, (tmax - (tc - r2 * F / 2)) / L)
    if vf >= 0.92:
        return None
    print('CROP %s visible %.0f%% of %.2f m, body %.3f m = %.0f px, frame %.3f m' % (
        CUR['root'], 100 * vf, L, body, body / F * 256, F))
    return R2, (xc, yc), F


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
    if CROP and KIND in ('item', 'legacy'):
        res = crop_camera(R, meshes)
        if res is not None:
            R2, (cx, cy), F = res
            zc = max((R2.transposed() @ p).z for p in pts) + 5.0
            cam.data.ortho_scale = F
            cam.data.clip_start = 0.01
            cam.data.clip_end = 1000
            cam.matrix_world = Matrix.Translation(R2 @ Vector((cx, cy, zc))) @ R2.to_4x4()
            CUR['crop'] = True
            return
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
    if CUR['crop']:            # обрезанный кадр: за краем вещь продолжается — тень тоже (без выреза у края)
        sh = np.pad(al, ((dy, 0), (dx, 0)), mode='edge')[:al.shape[0], :al.shape[1]]
    else:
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
    CUR.update(root=root.name, crop=False,
               focus=next((o for o in mine if o.name.split('.')[-1].startswith('icon_focus')), None))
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

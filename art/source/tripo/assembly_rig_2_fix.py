"""Сборочный стенд 2 (assembly_rig_2): таль на тележке — узлами, яма с дном, крыша до стен, угол помоста, точки.

Что было не так (2026-12-10, сразу после Tripo и finish.py):
- смотровая яма без дна — сквозь неё видно землю под стендом;
- крыша — отдельный остров, не доходит ни до задней стены (щель 0,6 м), ни до краёв помоста; верх левой и
  задней стен ниже крыши на 0,15–0,45 м — сверху видна щель;
- задний правый угол помоста срезан наискось, задняя стена до угла не доходит (по записи — во всю ширину);
- таль, тележка, цепь и крюк срослись с балкой; у тележки только два колеса (в записи четыре);
- два обрывка по 4 грани; точек нет.
Что сделано:
- дно ямы — плоскость на 5,5 см над землёй во всю яму (уходит под стенки), цвет — тёмный бетон стенки ямы;
- крыша растянута назад до задней стены и в стороны до краёв помоста; верх левой и задней стен поднят до низа
  крыши (только участок выше 3 м);
- угол помоста и конец задней стены достроены; доски, бордюр и стена — UV по аффинной карте с цельного
  участка той же сетки (текстура Tripo, без новой карты), скошенный бордюр по диагонали снят;
- узлы: trolley (тележка, повернута вдоль балки — у Tripo балка косая в плане на 6,6°, ход тележки = локальная X)
  → hoist (корпус, колесо, ручная цепь) → chain (грузовая цепь, шарнир сверху) и hook (шарнир сверху);
  задние колёса тележки — зеркало передних за стенку балки; срезы закрыты;
- точки: core_socket (в ящике с подложкой на правом конце стола), use (за столом, лицом к зрителю: стол стоит
  у самого края помоста), slot_1 и fx_weld (на крюке — там висит корпус работника), ready (передний левый
  угол помоста, не под крышей), bubble (над крышей).
Не сделано: балку и стойки не выпрямлял (сдвиг тянет за собой крышу и столбы на 0,24 м).
2026-12-11: глубина 5,17 → 3,9 м — вырезаны поперечные полосы (пустой помост за ямой, два куска ямы по бокам
лестницы), всё за полосой сдвинуто вперёд, края сшиты; крыша сжата по Y равномерно; начало — снова в центре следа;
Body упрощён до бюджета 10000 тр. (до выгрузки). Балка, стойки, таль, стол, лестница — без изменений.
brun.sh assembly_rig_2_fix.py IN.glb OUT.glb [debug]
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import *

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; DEBUG = len(a) > 2

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['assembly_rig_2']; body = bpy.data.objects['Body']; me = body.data; orig = me.materials[0]
tex = [n for n in orig.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
TW, TH = tex.size; px = np.array(tex.pixels[:], dtype=np.float32).reshape(TH, TW, 4)
bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.faces.ensure_lookup_table()
def col(f):
    u = np.mean([l[uvl].uv[:] for l in f.loops], axis=0)
    return px[min(int(u[1] % 1 * TH), TH - 1), min(int(u[0] % 1 * TW), TW - 1), :3]
C = {f: col(f) for f in bm.faces}; M = {f: f.calc_center_median() for f in bm.faces}
inb = lambda c, x0, x1, y0, y1, z0, z1: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1
yellow = lambda c: c[0] > 0.45 and c[1] > 0.3 and c[0] - c[2] > 0.3 and c[1] - c[2] > 0.15

# --- острова: крыша отдельно, крошки
seen = set(); isl = []
for f in bm.faces:
    if f in seen: continue
    st = [f]; seen.add(f); F = []
    while st:
        x = st.pop(); F.append(x)
        for e in x.edges:
            for g in e.link_faces:
                if g not in seen: seen.add(g); st.append(g)
    isl.append(F)
isl.sort(key=len, reverse=True); MAIN, ROOF = set(isl[0]), set(isl[1]); SPECK = [f for F in isl[2:] for f in F]

HX0, HX1, HY0, HY1 = -0.35, 0.95, -1.5, -0.4
reg = [f for f in isl[0] if inb(M[f], HX0, HX1, HY0, HY1, 1.5, 3.7)]
yel = [f for f in reg if yellow(C[f])]
Q = np.array([M[f][:] for f in yel]); print('YELLOW', len(yel), Q.min(0).round(3), Q.max(0).round(3))
other = [f for f in reg if not yellow(C[f])]
for z in np.arange(1.5, 3.7, 0.1):
    zz = [M[f] for f in other if z <= M[f].z < z + 0.1]
    if zz:
        q = np.array([c[:] for c in zz]); print('  z %.1f n %4d x %.2f..%.2f y %.2f..%.2f' % (z, len(zz), q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()))

ZB = 3.12                                    # низ балки
KB = 0.116                                   # балка у Tripo косая в плане: стенка y = WF(x)…WF(x)+0,075
WF = lambda x: -1.208 + KB * (x + 1.0)
trolley = [f for f in reg if inb(M[f], -0.25, 0.7, -9, 9, ZB, 3.62) and (
    yellow(C[f]) and M[f].z < 3.5 or M[f].z > 3.22 and (M[f].y < WF(M[f].x) - 0.16 or M[f].y > WF(M[f].x) + 0.075 + 0.16))]
hoist = [f for f in reg if inb(M[f], -0.2, 0.62, -9, 9, 2.62, ZB) or (M[f].x > 0.33 and inb(M[f], 0.33, 0.62, -9, 9, 1.85, ZB))]
hs = set(hoist)
chain = [f for f in reg if f not in hs and inb(M[f], -0.1, 0.33, -9, 9, 1.93, 2.62)]
hook = [f for f in reg if f not in hs and inb(M[f], -0.1, 0.4, -9, 9, 1.5, 1.93)]
for nm, F in (('trolley', trolley), ('hoist', hoist), ('chain', chain), ('hook', hook)):
    Q = np.array([M[f][:] for f in F]); print(nm.upper(), len(F), Q.min(0).round(3), Q.max(0).round(3))
if DEBUG:
    for i, (nm, F) in enumerate((('trolley', trolley), ('hoist', hoist), ('chain', chain), ('hook', hook))):
        m2 = orig.copy(); m2.name = 'DBG_' + nm; me.materials.append(m2)
        for f in F: f.material_index = i + 1
    bm.to_mesh(me); finish(OUT); sys.exit(0)

# ====================================================================================================================
# 1. крошки (два 4-гранных обрывка) — убрать
bmesh.ops.delete(bm, geom=SPECK, context='FACES')

# 2. крыша: задний край — до задней стены (y 2,58), боковые — до краёв помоста (±2,72)
RX0, RX1, RY1 = -2.541, 2.372, 1.965
def stretch(v):
    x, y = v.co.x, v.co.y
    if y > 0.5: v.co.y = 0.5 + (y - 0.5) * (2.58 - 0.5) / (RY1 - 0.5)
    if x < -1.5: v.co.x = -1.5 + (x + 1.5) * (2.72 - 1.5) / (-1.5 - RX0)
    if x > 1.5: v.co.x = 1.5 + (x - 1.5) * (2.72 - 1.5) / (RX1 - 1.5)
for v in {v for f in ROOF for v in f.verts}: stretch(v)
rb = bmesh.new(); rme = bpy.data.meshes.new('r')
tmp = bm.copy(); tmp.faces.ensure_lookup_table(); ridx = {f.index for f in ROOF}
bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if f.index not in ridx], context='FACES')
rtree = BVHTree.FromBMesh(tmp)
def under(x, y):
    x = min(max(x, -2.70), 2.70); y = min(max(y, -0.9), 2.56)
    h = rtree.ray_cast(Vector((x, y, 2.6)), Vector((0, 0, 1)), 3.0)
    return h[0].z - 0.01 if h[0] else None

# 3. левая и задняя стены — верх до низа крыши (было: щель 0,15–0,45 м)
W = [v for v in {v for f in MAIN for v in f.verts} if v.co.z > 3.0 and (v.co.x < -2.3 or v.co.y > 2.25)]
WP = np.array([v.co[:] for v in W])
lifted = 0
for v in W:
    near = WP[(np.abs(WP[:, 0] - v.co.x) < 0.15) & (np.abs(WP[:, 1] - v.co.y) < 0.15)]
    top = near[:, 2].max(); u = under(v.co.x, v.co.y)
    if u is None or u <= top: continue
    v.co.z = 3.0 + (v.co.z - 3.0) * (u - 3.0) / (top - 3.0); lifted += 1
print('WALL verts lifted', lifted)

# --- источник развёртки для новых кусков: ближайшая точка старой сетки (её же текстура, без новых карт)
bm.faces.ensure_lookup_table(); bm.faces.index_update()
src = BVHTree.FromBMesh(bm); FL = list(bm.faces)
def uv_at(p):
    loc, n, i, d = src.find_nearest(p)
    f = FL[i]; w = poly_3d_calc([v.co for v in f.verts], loc)
    return sum((l[uvl].uv * wk for l, wk in zip(f.loops, w)), Vector((0, 0)))
NEW = []
def grid(p0, du, dv, nu, nv, srcfn, keep=lambda c: True):
    V = [[bm.verts.new(p0 + du * (i / nu) + dv * (j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            q = (V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]); c = sum((v.co for v in q), Vector()) / 4
            if not keep(c): continue
            f = bm.faces.new(q); NEW.append(f)
            if srcfn:
                for l in f.loops: l[uvl].uv = uv_at(srcfn(l.vert.co))
    return V

def fit(F, ax):
    """аффинная развёртка участка старой сетки: (две координаты) → UV; по ней кладём новые грани кусками"""
    P, U = [], []
    for f in F:
        for l in f.loops: P.append([l.vert.co[ax[0]], l.vert.co[ax[1]], 1.0]); U.append(l[uvl].uv[:])
    P, U = np.array(P), np.array(U); A, res, *_ = np.linalg.lstsq(P, U, rcond=None)
    err = float(np.abs(P @ A - U).max()); return A, err
def patch(faces, ax, A, box):
    """каждая грань — UV по аффинной карте из прямоугольника box старой сетки (центр грани заворачивается в box)"""
    (u0, u1), (v0, v1) = box
    for f in faces:
        c = f.calc_center_median(); cu = u0 + (c[ax[0]] - u0) % (u1 - u0); cv = v0 + (c[ax[1]] - v0) % (v1 - v0)
        for l in f.loops:
            p = l.vert.co; l[uvl].uv = tuple(np.array([cu + p[ax[0]] - c[ax[0]], cv + p[ax[1]] - c[ax[1]], 1.0]) @ A)

# 4. яма: дно (сквозь яму было видно землю под стендом) — тёмный бетон: одна точка текстуры со стенки ямы
pit_wall = [f for f in MAIN if inb(M[f], -1.6, 0.8, -0.95, 0.75, 0.08, 0.38) and abs(f.normal.y) > 0.7]
dark = min(pit_wall, key=lambda f: C[f].mean()); duv = dark.loops[0][uvl].uv.copy(); print('PIT wall', len(pit_wall), C[dark].round(3))
PX0, PX1, PY0, PY1, PZ = -1.98, 1.16, -0.86, 0.68, 0.055
grid(Vector((PX0, PY1, PZ)), Vector((PX1 - PX0, 0, 0)), Vector((0, PY0 - PY1, 0)), 4, 2, lambda p: dark.calc_center_median())
for f in NEW:
    for l in f.loops: l[uvl].uv = duv

# 5. задний правый угол: помост срезан наискось, задняя стена не доходит до угла — достроить
ZD = 0.435; ZW = under(2.1, 2.46) or 3.45
tri_in = lambda c: c.y - 0.35 >= (2.72 - c.x) * (2.58 - 0.35) / (2.72 - 1.55) - 0.36
def best_fit(sel, ax, r0, r1, w, v):
    """лучший (по невязке) кусок старой сетки шириной w вдоль ax[0] в диапазоне r0…r1, высотой v=(v0, v1) по ax[1]"""
    best = None
    for u0 in np.arange(r0, r1 - w, 0.05):
        F = [f for f in MAIN if sel(f) and u0 <= M[f][ax[0]] <= u0 + w and v[0] <= M[f][ax[1]] <= v[1]]
        if len(F) < 4: continue
        A, err = fit(F, ax)
        if best is None or err < best[1]: best = (A, err, ((u0, u0 + w), v))
    print('FIT', ax, round(best[1], 4), [tuple(round(float(t), 2) for t in q) for q in best[2]]); return best[0], best[2]
# старая скошенная кромка помоста (бетонный бордюр по диагонали) — снять, новый угол ложится поверх
dist = lambda c: ((c.x - 2.72) * (2.58 - 0.35) - (c.y - 0.35) * (1.55 - 2.72)) / math.hypot(2.23, 1.17)
edge = [f for f in MAIN if f.is_valid and M[f].x > 1.4 and M[f].y > 0.3 and M[f].z < 0.75 and M[f].z > 0.05 and abs(dist(M[f])) < 0.15]
print('CHAMFER edge faces', len(edge)); bmesh.ops.delete(bm, geom=edge, context='FACES'); MAIN -= set(edge)
# доски: аффинная карта с куска помоста справа от ямы, где он цельный
best = None
for x0 in np.arange(1.2, 2.0, 0.1):
    for y0 in np.arange(0.6, 1.6, 0.1):
        F = [f for f in MAIN if inb(M[f], x0, x0 + 0.45, y0, y0 + 0.45, 0.38, 0.47) and f.normal.z > 0.9]
        if len(F) < 4: continue
        A, err = fit(F, (0, 1))
        if best is None or err < best[1]: best = (A, err, x0, y0)
A_d, err, bx, by = best; print('DECK fit err', round(err, 4), 'at', round(bx, 2), round(by, 2))
n0 = len(NEW)
grid(Vector((1.55, 0.35, ZD)), Vector((1.17, 0, 0)), Vector((0, 2.23, 0)), 8, 15, None, tri_in)
patch(NEW[n0:], (0, 1), A_d, ((bx, bx + 0.45), (by, by + 0.45)))
# бока помоста: бетонный бордюр — карта с правого бока спереди и с заднего бока слева
A_r, B_r = best_fit(lambda f: f.normal.x > 0.85 and M[f].x > 2.55, (1, 2), -2.3, 0.3, 0.6, (0.0, 0.45))
n0 = len(NEW); grid(Vector((2.72, 0.35, 0.02)), Vector((0, 2.23, 0)), Vector((0, 0, ZD - 0.02)), 8, 1, None)
patch(NEW[n0:], (1, 2), A_r, B_r)
A_b, B_b = best_fit(lambda f: f.normal.y > 0.85 and M[f].y > 2.45, (0, 2), -2.3, 1.4, 0.6, (0.0, 0.45))
n0 = len(NEW); grid(Vector((2.72, 2.58, 0.02)), Vector((-1.17, 0, 0)), Vector((0, 0, ZD - 0.02)), 4, 1, None)
patch(NEW[n0:], (0, 2), A_b, B_b)
# стена: лицо, тыл, торец, верх — те же доски и бетонный цоколь, что у задней стены левее (карта во всю высоту)
WY0, WY1, WX0 = 2.36, 2.57, 1.45
A_wf, B_wf = best_fit(lambda f: f.normal.y < -0.85 and 2.2 < M[f].y < 2.5, (0, 2), -1.5, 1.4, 0.5, (ZD, ZW))
A_wb, B_wb = best_fit(lambda f: f.normal.y > 0.85 and M[f].y > 2.45 and M[f].z > 0.5, (0, 2), -2.3, 1.4, 0.5, (ZD, ZW))
n0 = len(NEW); grid(Vector((WX0, WY0, ZD)), Vector((2.72 - WX0, 0, 0)), Vector((0, 0, ZW - ZD)), 4, 4, None)
patch(NEW[n0:], (0, 2), A_wf, B_wf)
n0 = len(NEW); grid(Vector((2.72, WY1, ZD)), Vector((WX0 - 2.72, 0, 0)), Vector((0, 0, ZW - ZD)), 4, 4, None)
patch(NEW[n0:], (0, 2), A_wb, B_wb)
n0 = len(NEW); grid(Vector((2.72, WY0, ZD)), Vector((0, WY1 - WY0, 0)), Vector((0, 0, ZW - ZD)), 1, 4, None)
patch(NEW[n0:], (1, 2), A_wf, ((B_wf[0][0], B_wf[0][0] + 0.2), B_wf[1]))
n0 = len(NEW); grid(Vector((WX0, WY1, ZW)), Vector((2.72 - WX0, 0, 0)), Vector((0, WY0 - WY1, 0)), 4, 1, None)
patch(NEW[n0:], (0, 1), A_d, ((bx, bx + 0.45), (by, by + 0.45)))
bmesh.ops.recalc_face_normals(bm, faces=NEW)
print('NEW faces', len(NEW))

# 6. таль: тележка → таль (с ручной цепью и колесом) → грузовая цепь и крюк; отдельные объекты
# у тележки Tripo только два передних колеса — задние зеркалим за стенку балки (в записи тележка четырёхколёсная)
ANG = math.atan(KB)                          # тележка повёрнута вдоль косой балки: её локальная X — ход по балке
def part(F, name, parent, pivot, rot=0.0, mirror_wheels=False):
    idx = {f.index for f in F}; nb = bm.copy(); nb.faces.ensure_lookup_table()
    bmesh.ops.delete(nb, geom=[f for f in nb.faces if f.index not in idx], context='FACES')
    bmesh.ops.delete(nb, geom=[v for v in nb.verts if not v.link_faces], context='VERTS')
    if mirror_wheels:
        wf = [f for f in nb.faces if f.calc_center_median().y < WF(f.calc_center_median().x) - 0.16 and f.calc_center_median().z > 3.22]
        d = bmesh.ops.duplicate(nb, geom=wf); nv = [g for g in d['geom'] if isinstance(g, bmesh.types.BMVert)]
        for v in nv: v.co.y = 2 * (WF(v.co.x) + 0.0375) - v.co.y
        bmesh.ops.reverse_faces(nb, faces=[g for g in d['geom'] if isinstance(g, bmesh.types.BMFace)])
    loops = [l for l in open_loops(nb) if len(l) <= 60]; cap_loops(nb, loops)
    bmesh.ops.translate(nb, vec=-pivot, verts=nb.verts)
    if rot: bmesh.ops.rotate(nb, verts=nb.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-rot, 3, 'Z'))
    pm = parent.matrix_world.inverted() if parent is not root else Matrix()
    m2 = bpy.data.meshes.new(name); nb.to_mesh(m2); nb.free(); m2.materials.append(orig)
    o = bpy.data.objects.new(name, m2); bpy.context.scene.collection.objects.link(o); o.parent = parent
    o.matrix_world = Matrix.Translation(pivot) @ Matrix.Rotation(rot, 4, 'Z')
    return o
bm.faces.index_update()
cen = lambda F: Vector(np.array([M[f][:] for f in F]).mean(0))
tc = cen(trolley); p_tr = Vector((tc.x, WF(tc.x) + 0.0375, ZB))
hc = cen(hoist); p_ho = Vector((hc.x, hc.y, ZB))
cc = cen(chain); p_ch = Vector((cc.x, cc.y, 2.62))
kc = cen(hook); p_hk = Vector((kc.x, kc.y, 1.93))
o_tr = part(trolley, 'trolley', root, p_tr, ANG, True)
bpy.context.view_layer.update()
o_ho = part(hoist, 'hoist', o_tr, p_ho); bpy.context.view_layer.update()
o_ch = part(chain, 'chain', o_ho, p_ch)
o_hk = part(hook, 'hook', o_ho, p_hk)
cut = set(trolley) | set(hoist) | set(chain) | set(hook)
bmesh.ops.delete(bm, geom=list(cut), context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
loops = open_loops(bm); NEWV = {v for f in NEW for v in f.verts}
old_loops = [l for l in loops if not (set(l) & NEWV)]
print('CUT loops', sorted(len(l) for l in old_loops)[-6:], len(old_loops))
for l in old_loops:
    if len(l) > 40: print('  big cut loop', len(l), [round(x, 2) for x in sum((v.co for v in l), Vector()) / len(l)])
cap_loops(bm, [l for l in old_loops if len(l) <= 80])

# 8. глубина 5,17 → 3,9 м (2026-12-11). Лишнее у Tripo — за балкой: яма 1,54 м (в записи 1,0) и пустой помост за ней.
# Не растяжка: поперечные полосы схлопываются целиком (доски помоста идут вдоль X, доски левой стены стоят — шов ложится
# по доскам), всё, что за полосой, сдвигается вперёд; сетка остаётся сшитой. Балка, стойки, таль с тележкой, стол и
# лестница в яме не тронуты (лестница — между полосами). Крыша (отдельный лист) — равномерно по Y от переднего края.
DEPTH = 3.9
BANDS = [(1.05, 1.728), (0.42, 0.62), (-0.55, -0.16)]    # сзади вперёд: пустой помост за ямой, яма за лестницей, яма перед ней
bm.verts.ensure_lookup_table()
RV = {v for f in ROOF if f.is_valid for v in f.verts}
ry0 = min(v.co.y for v in RV); ry1 = max(v.co.y for v in RV)
ylo = min(v.co.y for v in bm.verts); yhi = max(v.co.y for v in bm.verts); CUT = (yhi - ylo) - DEPTH
assert abs(sum(b - a for a, b in BANDS) - CUT) < 0.01, (CUT, sum(b - a for a, b in BANDS))
body_geom = lambda: [x for x in list(bm.verts) + list(bm.edges) + list(bm.faces) if not (
    (x in RV) if isinstance(x, bmesh.types.BMVert) else all(v in RV for v in x.verts))]
for a, b in BANDS:
    for y in (a, b): bmesh.ops.bisect_plane(bm, geom=body_geom(), plane_co=(0, y, 0), plane_no=(0, 1, 0), dist=1e-4)
# полоса схлопывается в плоскость своего переднего края, всё за ней едет вперёд: сетка не рвётся (те же рёбра),
# грани полосы становятся вырожденными и растворяются
fy = lambda y: y - sum(min(max(y - a, 0.0), b - a) for a, b in BANDS)
for v in bm.verts:
    if v not in RV: v.co.y = fy(v.co.y)
n0 = len(bm.faces)
bmesh.ops.dissolve_degenerate(bm, edges=[e for e in bm.edges if not all(v in RV for v in e.verts)], dist=2e-4)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
print('BANDS faces', n0, '->', len(bm.faces))
k = (ry1 - CUT - ry0) / (ry1 - ry0)
for v in RV: v.co.y = ry0 + (v.co.y - ry0) * k
print('ROOF y', round(ry0, 3), round(ry1, 3), '->', round(ry1 - CUT, 3), 'k', round(k, 3))
DY = -(ylo + yhi - CUT) / 2                               # начало — снова в середине следа
bmesh.ops.translate(bm, vec=(0, DY, 0), verts=bm.verts)
bm.to_mesh(me); bm.free()
for o in (o_tr,): o.location.y += DY                       # таль едет с тележкой (дети — в её координатах)

# 7. точки
bpy.context.view_layer.update()
dep = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(body, dep)
def hit(x, y, z0=2.9):
    h = tree.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)), 5.0); return h[0].z if h[0] else None
G = []
for x in np.arange(0.4, 2.6, 0.04):
    for y in np.arange(-2.5, -1.2, 0.04):
        z = hit(x, y)
        if z is not None and 0.9 < z < 1.7: G.append((x, y, z))
G = np.array(G); ztab = float(np.median(G[:, 2])); print('TABLE top', round(ztab, 3), 'x', G[:, 0].min().round(2), G[:, 0].max().round(2), 'y', G[:, 1].min().round(2), G[:, 1].max().round(2))
hi = G[G[:, 2] > ztab + 0.05]
xr = hi[hi[:, 0] > np.median(hi[:, 0])]
box_c = xr[:, :2].mean(0); zin = float(np.percentile(xr[:, 2], 10)); print('BOX', box_c.round(3), 'inner z', round(zin, 3))
TY0 = float(G[:, 1].min())
point('core_socket', root, (float(box_c[0]), float(box_c[1]), zin + 0.03))
TY1 = float(G[:, 1].max())                    # стол у самого переднего края — герой стоит за ним, лицом к зрителю
point('use', root, (float(G[:, 0].mean()), TY1 + 0.4, hit(float(G[:, 0].mean()), TY1 + 0.4, 1.0) or 0.44))
hk = o_hk.matrix_world.translation
point('slot_1', o_hk, (0, 0, -0.30))           # корпус работника висит на крюке
point('fx_weld', o_hk, (0, -0.25, -0.75))      # искры по корпусу, со стороны зрителя
point('ready', root, (-1.2, -1.95 + DY, hit(-1.2, -1.95 + DY, 1.0) or 0.44))
point('bubble', root, (0.0, 0.0, 4.4))
# бюджет «здание» 10000 тр.: упрощаем только Body и до выгрузки (сетка сварена — швы UV не рвутся, как у decimate.py)
trc = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
rest = sum(trc(o) for o in bpy.data.objects if o.type == 'MESH' and o is not body); nb = trc(body)
if nb + rest > 10000:
    md = body.modifiers.new('dec', 'DECIMATE'); md.ratio = (10000 - rest) / nb * 0.99; md.use_collapse_triangulate = True
    with bpy.context.temp_override(object=body, active_object=body): bpy.ops.object.modifier_apply(modifier='dec')
    print('DECIMATE Body', nb, '->', trc(body))
finish(OUT)

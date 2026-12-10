"""Охранный дрон посёлка (security_drone): узлы Prop_FL/FR/RL/RR, Gun (шаровая турель со стволом), Eye (прожектор).

Что было не так (2026-12-11, после Tripo и finish.py; перёд = −Y, правое = +X):
- сетка цельная (одна оболочка): ни винты, ни турель со стволом, ни прожектор не отделены — анимировать нечем;
- ствол задран вверх на 13° и короче записи (кончик в 0,57 м от центра турели), турель — шар 0,28–0,30 м вместо 0,2;
- винты на разной высоте (Tripo «запёк» изометрию: задние выше передних на 0,08–0,15 м), диски 0,54 м вместо 0,45;
- глубина 1,88 м из-за ствола (по записи 1,6 вместе с винтами).
Что сделано:
- винты срезаны по валу над мотором (у каждого свой уровень вала), каждый — узел Prop_* с началом на оси вала,
  вращение вокруг Z; диски сжаты в плане до 0,45 м; моторы с винтами выровнены на одну высоту вала (z 0,54),
  лучи плавно изогнуты к моторам (только наружные концы, корпус не тронут);
- турель построена заново: шар 0,2 м (развёртка — проекция на старый шар, та же текстура), под передней половиной
  корпуса, на 3 см утоплен в днище; дыра в днище закрыта графитом;
- ствол Tripo вырезан у муфты, повёрнут горизонтально вперёд по оси дрона и вытянут: кончик в 0,6 м от центра турели;
  ствол с муфтой и шар — один узел Gun с началом в центре шара (поворот вокруг Z ±60°, наклон вниз вокруг X до 70°);
- прожектор: стекло Tripo срезано ровно по окружности 0,104 (24 касательные плоскости) и плоскости за кольцом,
  поверх края — новое стальное кольцо (тор 0,116, UV с кожуха); кожух с цапфами остаётся на корпусе;
  узел Eye, начало на оси боковых цапф (ось X, z 0,505 до выравнивания низа);
  стекло прожектора — отдельный материал DroneLight (цвет свету задаёт игра, «Стиль» 4.4);
- точки: muzzle (кончик ствола, в узле Gun), beam (центр стекла, в узле Eye).
brun.sh finish.py security_drone → brun.sh security_drone_fix.py IN.glb OUT.glb [debug]
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, cap, node, empty, set_body, check_open, UVSource, flood, on_plane
from worker_kit import report_open, tex_sampler
from tools8a_kit import decimate_to
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; DEBUG = len(a) > 2
ID = 'security_drone'
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
src = UVSource(bm)                                    # исходная поверхность — для развёртки нового шара
uvl = bm.loops.layers.uv.active
hyp = math.hypot


def section_centre(b, z, x, y, r):
    """середина сечения на высоте z в круге r вокруг (x, y)"""
    P = []
    for e in b.edges:
        p, q = e.verts[0].co, e.verts[1].co
        if (p.z - z) * (q.z - z) < 0:
            s = p.lerp(q, (z - p.z) / (q.z - p.z))
            if hyp(s.x - x, s.y - y) < r: P.append(s)
    xs = [p.x for p in P]; ys = [p.y for p in P]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (max(xs) - min(xs)) / 2


def polycut(b, C, R, ns=24, extra=lambda c: True):
    """рез по окружности радиуса R вокруг оси Y через C (x, z): ns плоскостей, касательных к окружности,
    каждая режет только грани своего сектора у окружности — край части ровный, без «пилы» по граням"""
    for i in range(ns):
        an = 2 * math.pi * (i + 0.5) / ns; nrm = Vector((math.cos(an), 0, math.sin(an)))
        co = Vector((C.x, 0, C.z)) + nrm * R * math.cos(math.pi / ns)
        def sel(c, an=an):
            d = Vector((c.x - C.x, 0, c.z - C.z)); r = d.length
            if abs(r - R) > 0.03 or r < 1e-6 or not extra(c): return False
            da = (math.atan2(d.z, d.x) - an + math.pi) % (2 * math.pi) - math.pi
            return abs(da) < math.pi / ns * 1.6
        cut(b, co, nrm, sel)

# ---------------------------------------------------------------- винты: срез по валу над мотором
# уровень вала (самое узкое сечение между мотором и ступицей) найден по сечениям через 1 см
SHAFT = {'FL': (-0.528, -0.212, 0.505), 'FR': (0.584, -0.187, 0.475), 'RL': (-0.507, 0.616, 0.630), 'RR': (0.452, 0.664, 0.565)}
ZS = 0.54                                             # общая высота вала после выравнивания
RP = 0.225                                            # радиус диска винта (0,45 м)
# новые оси — симметрично; задние винты отодвинуты наружу, чтобы диск не задевал заднюю решётку
NEWAX = {'FL': (-0.555, -0.20), 'FR': (0.555, -0.20), 'RL': (-0.52, 0.64), 'RR': (0.52, 0.64)}
PROPS = {}; AXIS = {}
for k, (x, y, z) in SHAFT.items():
    cx, cy, rs = section_centre(bm, z, x, y, 0.08)
    print('SHAFT', k, 'centre', round(cx, 3), round(cy, 3), 'r', round(rs, 3))
    cut(bm, (0, 0, z), (0, 0, 1), lambda c, cx=cx, cy=cy, z=z: hyp(c.x - cx, c.y - cy) < 0.36 and abs(c.z - z) < 0.06)
    bar = on_plane((0, 0, z), (0, 0, 1))
    ids = flood(bm, (cx, cy, z + 0.02), lambda e, bar=bar: bar(e))
    bm.faces.ensure_lookup_table()
    ids = {i for i in ids if hyp(bm.faces[i].calc_center_median().x - cx, bm.faces[i].calc_center_median().y - cy) < 0.36
           and bm.faces[i].calc_center_median().z > z}
    P = take(bm, lambda c, f, ids=ids: f.index in ids)
    print('PROP', k, 'faces', len(P.faces))
    assert 50 < len(P.faces) < 2500, 'винт не отделился'
    cap(P, name='prop_' + k)
    dz = ZS - z; nx, ny = NEWAX[k]; dx, dy = nx - cx, ny - cy
    kp = RP / max(hyp(v.co.x - cx, v.co.y - cy) for v in P.verts); print('PROP', k, 'scale', round(kp, 3))
    for v in P.verts:
        v.co.x = nx + (v.co.x - cx) * kp; v.co.y = ny + (v.co.y - cy) * kp; v.co.z += dz
    PROPS[k] = P; AXIS[k] = Vector((nx, ny, ZS))
    # мотор и конец луча — на ту же высоту: полный сдвиг у оси (r < 0,115), к корпусу плавно до нуля (r 0,25)
    for v in bm.verts:
        r = hyp(v.co.x - cx, v.co.y - cy)
        if r < 0.25 and abs(v.co.x) > 0.30 and v.co.z > 0.15:
            w = 1.0 if r < 0.115 else max(0.0, 1 - (r - 0.115) / 0.135)
            w = w * w * (3 - 2 * w)
            v.co += Vector((dx, dy, dz)) * w

# ---------------------------------------------------------------- прожектор: стекло + новое кольцо
# неподвижный кожух с цапфами остаётся на корпусе; узел Eye — стекло Tripo (ровный край по окружности) и новое
# стальное кольцо поверх края стекла (кольцо Tripo смято и вросло в кожух — отделить ровно нельзя)
V = [v.co for v in bm.verts if v.co.z > 0.3 and v.co.y < -0.35 and abs(v.co.x) < 0.3]
FY = min(p.y for p in V)
EC = Vector((0.008, 0, 0.49))                        # центр кольца по виду спереди (кольцо 0,135, стекло 0,105)
YE = -0.545                                           # плоскость за стеклом
GR = 0.104                                            # радиус стекла (внутренний край кольца)
print('EYE centre', [round(t, 3) for t in EC], 'front', round(FY, 3))
ing = lambda c, R: hyp(c.x - EC.x, c.z - EC.z) < R
cut(bm, (0, YE, 0), (0, 1, 0), lambda c: ing(c, GR + 0.03) and abs(c.y - YE) < 0.05)
polycut(bm, EC, GR, extra=lambda c: YE - 0.15 < c.y < YE + 0.01)
EYE = take(bm, lambda c, f: ing(c, GR - 0.002) and YE - 0.15 < c.y < YE)
for f in EYE.faces: f.material_index = 1
YR = float(np.median([v.co.y for v in EYE.verts if not ing(v.co, GR - 0.006)]))
print('EYE glass faces', len(EYE.faces), 'edge y', round(YR, 3))
cap(EYE, name='eye')
# кольцо: тор R 0,118, сечение 0,022 × 0,03 (по Y), UV — с кожуха Tripo в том же месте
T = EYE.loops.layers.uv.active; NR, NS_ = 40, 8; RR_, rr_ = GR + 0.012, 0.021
ring = [[EYE.verts.new((EC.x + (RR_ + rr_ * math.cos(b)) * math.cos(t), YR - 0.004 + rr_ * 1.3 * math.sin(b),
                        EC.z + (RR_ + rr_ * math.cos(b)) * math.sin(t)))
         for b in [2 * math.pi * j / NS_ for j in range(NS_)]] for t in [2 * math.pi * i / NR for i in range(NR)]]
for i in range(NR):
    for j in range(NS_):
        a_, b_, c_, d_ = ring[i][j], ring[(i + 1) % NR][j], ring[(i + 1) % NR][(j + 1) % NS_], ring[i][(j + 1) % NS_]
        f = EYE.faces.new((a_, b_, c_, d_)); f.smooth = True
        cen = (a_.co + b_.co + c_.co + d_.co) / 4
        q = Vector((cen.x, YR + 0.03, cen.z)); uv = src.at(q)
        for l in f.loops: l[T].uv = uv
bmesh.ops.recalc_face_normals(EYE, faces=EYE.faces[:])
# ось шарниров: цапфы по бокам кожуха (вид сбоку: центр цапфы y −0,527, z 0,515)
PV = [v.co for v in bm.verts if 0.15 < abs(v.co.x - EC.x) < 0.23 and abs(v.co.z - EC.z) < 0.04 and -0.6 < v.co.y < -0.45]
EPIV = Vector((EC.x, float(np.median([p.y for p in PV])) if PV else YE, 0.505)); print('EYE pivot', [round(t, 3) for t in EPIV], len(PV))

# ---------------------------------------------------------------- турель: шар Tripo и ствол
VB = np.array([v.co[:] for v in bm.verts if hyp(v.co.x - 0.01, v.co.y + 0.39) < 0.16 and v.co.z < 0.12 and v.co.y > -0.5])
A_ = np.c_[2 * VB, np.ones(len(VB))]; sol = np.linalg.lstsq(A_, (VB ** 2).sum(1), rcond=None)[0]   # шар по точкам низа
B0 = Vector(sol[:3]); RB0 = math.sqrt(sol[3] + B0.length_squared)
print('OLD ball centre', [round(t, 3) for t in B0], 'r', round(RB0, 3), 'pts', len(VB))
VA = np.array([v.co[:] for v in bm.verts if abs(v.co.x) < 0.07 and v.co.y < -0.62 and v.co.z < 0.35])
cA = VA.mean(0); _, _, vt = np.linalg.svd(VA - cA); AX0 = Vector(vt[0]); AX0 = AX0 if AX0.y < 0 else -AX0
print('BARREL axis', [round(t, 3) for t in AX0], 'up', round(math.degrees(math.asin(AX0.z)), 1))
# ствол с муфтой: от плоскости, перпендикулярной оси, у задней кромки муфты (s 0,13 от центра шара вдоль оси)
P0 = Vector(cA); s_ball = (B0 - P0).dot(AX0); S0 = s_ball + 0.135
PB = P0 + AX0 * (S0 - (P0 - P0).dot(AX0))
nearax = lambda c: ((c - P0) - AX0 * (c - P0).dot(AX0)).length < 0.088 and (c - P0).dot(AX0) > S0 - 0.06
cut(bm, P0 + AX0 * (S0 - 0.0), AX0, lambda c: nearax(c))
BAR = take(bm, lambda c, f: ((c - P0) - AX0 * (c - P0).dot(AX0)).length < 0.088 and (c - P0).dot(AX0) > S0 and c.z < 0.34)
print('BARREL faces', len(BAR.faces))
# шар: всё ниже днища в круге шара
ZC = B0.z + RB0 * 0.75                               # верх шара слит с днищем: новый шар утоплен до этой высоты
OLD = take(bm, lambda c, f: (c - B0).length < RB0 + 0.012 and c.z < ZC + 0.02)
print('OLD ball faces', len(OLD.faces)); OLD.free()

# новый шар 0,2 м: центр под передней половиной корпуса, верх на 3 см выше среза (утоплен в днище)
RB = 0.10; BC = Vector((B0.x, B0.y, ZC + 0.03 - RB))
G = bmesh.new(); gl = G.loops.layers.uv.new('UVMap')
bmesh.ops.create_uvsphere(G, u_segments=20, v_segments=12, radius=RB, matrix=Matrix.Translation(BC))
def old_ball_uv(p):
    d = (p - BC).normalized(); q = B0 + d * RB0
    if q.z > ZC - 0.01: q.z = B0.z - (q.z - B0.z)                 # верх шара Tripo слит с днищем — берём низ
    if d.y < -0.6: q = B0 + Vector((d.x, -d.y, d.z)).normalized() * RB0   # перёд — под стволом муфта, берём зад
    return Vector(src.at(q))
for f in G.faces:
    U = [old_ball_uv(l.vert.co) for l in f.loops]
    if max((u - U[0]).length for u in U) > 0.03:                 # грань легла на шов развёртки — одним цветом
        c = old_ball_uv(f.calc_center_median()); U = [c] * len(U)
    for l, u in zip(f.loops, U): l[gl].uv = u
    f.smooth = True

# ствол: горизонтально вперёд, кончик в 0,6 м от центра шара
cap(BAR, name='barrel')
S = [(v.co - P0).dot(AX0) for v in BAR.verts]; SMAX = max(S); SC = S0 + 0.07   # муфта не тянется
d0 = RB * 0.55                                        # задний срез муфты — внутри шара
A1 = Vector((0, -1, 0)); RQ = AX0.rotation_difference(A1)
k_str = (0.6 - d0 - (SC - S0)) / (SMAX - SC); print('BARREL length old', round(SMAX - s_ball, 3), 'stretch', round(k_str, 3))
for v, s in zip(BAR.verts, S):
    rad = (v.co - P0) - AX0 * s
    sn = d0 + (s - S0) if s < SC else d0 + (SC - S0) + (s - SC) * k_str
    v.co = BC + A1 * sn + RQ @ rad
me_ = bpy.data.meshes.new('_b'); BAR.to_mesh(me_); G.from_mesh(me_); BAR.free()
GUN = G

# ---------------------------------------------------------------- заплаты корпуса, стекло прожектора
from tools8a_kit import islands
for F in islands(bm):                                 # обрывки муфты у старого шара
    if len(F) < 40:
        c = sum((f.calc_center_median() for f in F), Vector()) / len(F); print('ISLAND', len(F), [round(t, 3) for t in c])
        bmesh.ops.delete(bm, geom=F, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
cap(bm, name='body')
check_open('body', bm); report_open(bm, 'body')
for n, b in list(PROPS.items()) + [('eye', EYE), ('gun', GUN)]: check_open(n, b)

light = mat.copy(); light.name = 'DroneLight'

# ---------------------------------------------------------------- объекты
set_body(body, bm)
O = {}
for k in ('FL', 'FR', 'RL', 'RR'):
    O['Prop_' + k] = node(PROPS[k], 'Prop_' + k, [mat], root, AXIS[k])
O['Gun'] = node(GUN, 'Gun', [mat], root, BC)
O['Eye'] = node(EYE, 'Eye', [mat, light], root, EPIV)
empty('muzzle', O['Gun'], BC + Vector((0, -0.6, 0)))
empty('beam', O['Eye'], Vector((EC.x, FY, EC.z)))
if DEBUG:
    for i, n in enumerate(O):
        m2 = bpy.data.materials.new('DBG_' + n); c = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1)][i]
        next(x for x in m2.node_tree.nodes if x.bl_idname == 'ShaderNodeBsdfPrincipled').inputs['Base Color'].default_value = (*c, 1)
        O[n].data.materials[0] = m2
    mw = bpy.data.materials.new('DBG_light'); next(x for x in mw.node_tree.nodes if x.bl_idname == 'ShaderNodeBsdfPrincipled').inputs['Base Color'].default_value = (1, 1, 1, 1)
    O['Eye'].data.materials[1] = mw

# зазор винтов: вершины корпуса в круге винта на высоте лопастей
dep = bpy.context.evaluated_depsgraph_get()
for k in ('FL', 'FR', 'RL', 'RR'):
    o = O['Prop_' + k]; R = max(hyp(v.co.x, v.co.y) for v in o.data.vertices); zl = min(v.co.z for v in o.data.vertices if hyp(v.co.x, v.co.y) > 0.08)
    ax = AXIS[k]; hit = [v.co for v in body.data.vertices if hyp(v.co.x - ax.x, v.co.y - ax.y) < R + 0.01 and v.co.z > ax.z + zl - 0.01
                         and hyp(v.co.x - ax.x, v.co.y - ax.y) > 0.07]
    print('PROP', k, 'R', round(R, 3), 'blade low', round(zl, 3), 'body verts in disc', len(hit), (max(p.z for p in hit) if hit else ''))

# весь дрон: низ шара — на z = 0
bpy.context.view_layer.update()
zmin = min((o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices)
for o in bpy.data.objects:
    if o.parent is root: o.location.z -= zmin
print('SHIFT z', round(zmin, 3))

decimate_to(15000)
finish(OUT)

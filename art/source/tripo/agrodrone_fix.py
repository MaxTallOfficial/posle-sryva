"""Агродрон-опрыскиватель (agrodrone): рама собрана заново, подвижные узлы Prop_FL/FR/RL/RR и Nozzle.

Что было не так (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- сетка цельная (одна замкнутая оболочка, дыр нет), ни винты, ни сопло не отделены — анимировать нечем;
- рама кривая: четыре луча разной длины и под разными углами (вертушкой), моторы на разной высоте — задние винты на
  0,2–0,4 м выше передних (Tripo «запекла» изометрию в геометрию); диски винтов при вращении заходили бы в бак
  (по записи — «clear gaps … to the tank»);
- задние стойки полозьев обрываются на высоте 0,37 м и ни к чему не крепятся (просвет ~0,1 м до бака);
- бак и полозья сдвинуты на 2,5 см вправо от середины.
Что сделано:
- мотор с винтом переднего правого луча (самый чистый) вырезан образцом: горизонтальный рез под фланцем мотора и
  вертикальный — по лучу у фланца; винт отрезан от мотора по валу;
- старые лучи, моторы, винты и все стойки срезаны (плоскостями по стенкам бака и над полозьями) и удалены; срезы на
  стенках бака закрыты заплатами цвета бака, на полозьях — графитом;
- новая рама: четыре прямых графитовых луча одной высоты (z 0,46–0,62) от боков бака к углам, моторы-образцы на
  концах (каждый повёрнут срезом фланца к лучу), винты ×0,72 по радиусу — диски не задевают бак и друг друга;
  стойки: по две на полоз, вертикальные, под лучами — там, где луч проходит над полозом;
- сопло отрезано на шарнире (плоскость за шаровой опорой), узел Nozzle — центр шарнира;
- всё сдвинуто к середине по X.
Подвижные узлы: Prop_* — вращение вокруг Z узла; Nozzle — вокруг X (наклон) и Z (поворот).
brun.sh agrodrone_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import *
from fix_kit import cbox, finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'agrodrone'); mat = body.data.materials[0]
src = UVSource(bm)
inbox = lambda c, x0, x1, y0, y1, z0, z1: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1
X0 = 0.0245                                       # середина бака по X (сдвинута)
UARM = src.at((0.55, -0.34, 0.565))               # графит: верх старого луча
USTR = src.at((0.66, -0.47, 0.30))                # графит: бок старой стойки
UTR = src.at((0.395, -0.10, 0.72)); UTL = src.at((-0.35, -0.10, 0.72))   # стенки бака (белый пластик)
barriers = []
def plane_cut(co, no, sel):
    cut(bm, co, no, sel); barriers.append(on_plane(co, no))
def bar(e): return any(b(e) for b in barriers)

# ---------------------------------------------------------------- образец мотора с винтом (передний правый)
AX = Vector((0.805, -0.365, 0))
rr = lambda c, r: (c.x - AX.x) ** 2 + (c.y - AX.y) ** 2 < r * r
plane_cut((0, 0, 0.50), (0, 0, 1), lambda c: rr(c, 0.17) and 0.44 < c.z < 0.56)
plane_cut((0.675, 0, 0), (1, 0, 0), lambda c: inbox(c, 0.6, 0.75, -0.52, -0.2, 0.47, 0.64))
ids = flood(bm, (AX.x, AX.y, 0.86), bar); print('MOTOR faces', len(ids))
assert len(ids) < 3000, 'мотор-образец не отделился'
M = take(bm, lambda c, f: f.index in ids)
cut(M, (0, 0, 0.75), (0, 0, 1), lambda c: rr(c, 0.09) and 0.72 < c.z < 0.78)
P = take(M, lambda c, f: c.z > 0.75 and rr(c, 0.6))
cap(M, name='motor'); cap(P, name='prop')
print('PROP faces', len(P.faces), 'MOTOR faces', len(M.faces))

# ---------------------------------------------------------------- срезы: стойки, стенки бака, корни лучей
plane_cut((0, 0, 0.125), (0, 0, 1), lambda c: abs(c.x - X0) > 0.36 and 0.08 < c.z < 0.2)
plane_cut((0.40, 0, 0), (1, 0, 0), lambda c: 0.33 < c.x < 0.48 and -0.6 < c.y < 0.55 and c.z > 0.125)
plane_cut((-0.375, 0, 0), (1, 0, 0), lambda c: -0.45 < c.x < -0.30 and -0.6 < c.y < 0.55 and c.z > 0.125)
NFL = Vector((-0.88, -0.47, 0)).normalized()
plane_cut((-0.33, -0.47, 0), NFL, lambda c: inbox(c, -0.45, -0.2, -0.62, -0.25, 0.42, 0.8))
plane_cut((-0.33, 0, 0), (1, 0, 0), lambda c: inbox(c, -0.37, -0.29, -0.02, 0.32, 0.68, 1.02))
# задний правый луч прилегает к боковой панели решётки (её грань x ≈ 0,34) — режем по зазору и поперёк у кабелей
plane_cut((0.345, 0, 0), (1, 0, 0), lambda c: inbox(c, 0.3, 0.45, 0.255, 0.5, 0.55, 0.95))
plane_cut((0, 0.255, 0), (0, 1, 0), lambda c: inbox(c, 0.345, 0.47, 0.2, 0.32, 0.55, 0.95))
plane_cut((0, 0.465, 0), (0, 1, 0), lambda c: inbox(c, 0.25, 0.5, 0.38, 0.58, 0.6, 0.9))   # корень луча у заднего угла решётки
seeds = [(0.55, -0.35, 0.56), (-0.595, -0.573, 0.88), (-0.728, 0.309, 1.2), (0.463, 0.695, 1.1),
         (0.66, -0.47, 0.30), (0.52, 0.28, 0.30), (-0.42, 0.26, 0.30), (-0.50, -0.47, 0.30)]
gone = set()
for s in seeds:
    bm.faces.ensure_lookup_table()
    f0 = min(bm.faces, key=lambda f: (f.calc_center_median() - Vector(s)).length)
    if f0.index in gone: continue
    ids = flood(bm, s, bar); print('REMOVE seed', s, 'faces', len(ids))
    assert len(ids) < 4000, f'часть у {s} не отделилась'
    gone |= ids
# корень заднего правого луча вдоль панели (x > 0,345 между плоскостями y = 0,255 и 0,465) — тоже прочь
take(bm, lambda c, f: f.index in gone or inbox(c, 0.345, 0.5, 0.255, 0.465, 0.55, 0.95)).free()
# обрывки после срезов (островки меньше 60 граней) — прочь
bm.faces.ensure_lookup_table(); seen = set(); small = set()
for f0 in bm.faces:
    if f0.index in seen: continue
    isl = {f0.index}; q = [f0]
    while q:
        f = q.pop()
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in isl: isl.add(g.index); q.append(g)
    seen |= isl
    if len(isl) < 60: small |= isl
print('SCRAPS faces', len(small))
take(bm, lambda c, f: f.index in small).free()

# ---------------------------------------------------------------- сопло
plane_cut((0, -0.555, 0), (0, 1, 0), lambda c: inbox(c, X0 - 0.16, X0 + 0.16, -0.62, -0.5, 0.08, 0.46))
ids = flood(bm, (0.075, -0.78, 0.2), bar); print('NOZZLE faces', len(ids))
assert len(ids) < 1500, 'сопло не отделилось'
N = take(bm, lambda c, f: f.index in ids)
cap(N, name='nozzle')
ring = [v.co for v in N.verts if abs(v.co.y + 0.555) < 1e-4]
NP = Vector(((min(p.x for p in ring) + max(p.x for p in ring)) / 2, -0.555, (min(p.z for p in ring) + max(p.z for p in ring)) / 2))

# ---------------------------------------------------------------- заплаты корпуса
capped = cap(bm, name='body'); check_open('body', bm)
uvl = bm.loops.layers.uv.active
for f in capped:
    c = f.calc_center_median()
    if c.z > 0.3 and abs(c.x - X0) < 0.4:
        uv = UTR if c.x > X0 else UTL
        for l in f.loops: l[uvl].uv = uv

# ---------------------------------------------------------------- новая рама
HX, HYF, HYR = 0.74, -0.64, 0.58                  # моторы: ±0,74 от середины; спереди −0,64, сзади 0,58
ZA0, ZA1 = 0.46, 0.62                             # лучи
SKID = {1: 0.565, -1: -0.48}                      # середины полозьев по X
TANKX = 0.36
def paint(F, uv):
    for f in F:
        for l in f.loops: l[uvl].uv = uv
corners = {}
for nm, sx, hy, ry in (('FL', -1, HYF, -0.36), ('FR', 1, HYF, -0.36), ('RL', -1, HYR, 0.12), ('RR', 1, HYR, 0.12)):
    H = Vector((X0 + sx * HX, hy, 0)); R = Vector((X0 + sx * (TANKX - 0.05), ry, 0))
    d = (H - R); L = d.length + 0.07; ang = math.atan2(d.y, d.x)
    F = cbox(bm, (0, -0.055, ZA0), (L, 0.055, ZA1), 0.02); vs = {v for f in F for v in f.verts}
    bmesh.ops.transform(bm, matrix=Matrix.Translation(R) @ Matrix.Rotation(ang, 4, 'Z'), verts=list(vs)); paint(F, UARM)
    # стойка там, где луч проходит над полозом
    xs = SKID[sx]; t = (xs - R.x) / d.x; ys = R.y + t * d.y
    F = cbox(bm, (xs - 0.045, ys - 0.05, 0.10), (xs + 0.045, ys + 0.05, ZA0 + 0.02), 0.012); paint(F, USTR)
    corners[nm] = (H, ang)
    print('ARM', nm, 'hub', [round(x, 3) for x in H], 'strut', round(xs, 3), round(ys, 3))

# моторы: образец (его срез фланца смотрит в −X) поворачиваем срезом к лучу, ставим на луч
ZB = ZA1 - 0.02; KM = 0.9
def decimated(B, ratio):
    me = bpy.data.meshes.new('d'); B.to_mesh(me); B.free()
    o = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get(); out = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o); return out
mme = decimated(M, 0.75); pme = decimated(P, 0.6)       # четыре копии — в бюджет 10 000
print('TEMPLATE tris motor', sum(len(p.vertices) - 2 for p in mme.polygons), 'prop', sum(len(p.vertices) - 2 for p in pme.polygons))
props = {}
for nm, (H, ang) in corners.items():
    rot = Matrix.Rotation(ang, 4, 'Z')                            # (−X) повёрнутый на ang смотрит в ang+π — к баку
    T = Matrix.Translation(Vector((H.x, H.y, ZB))) @ rot @ Matrix.Scale(KM, 4) @ Matrix.Translation(Vector((-AX.x, -AX.y, -0.50)))
    C = bmesh.new(); C.from_mesh(mme); C.transform(T); cme = bpy.data.meshes.new('c'); C.to_mesh(cme); C.free(); bm.from_mesh(cme)
    Q = bmesh.new(); Q.from_mesh(pme)
    S = Matrix.Diagonal((0.72, 0.72, KM, 1))
    Q.transform(Matrix.Translation(Vector((H.x, H.y, ZB))) @ rot @ S @ Matrix.Translation(Vector((-AX.x, -AX.y, -0.50))))
    pz = min(v.co.z for v in Q.verts)
    props[nm] = (Q, Vector((H.x, H.y, pz)))
check_open('body+frame', bm)

# ---------------------------------------------------------------- середина по X, узлы
SH = Matrix.Translation(Vector((-X0, 0, 0)))
bm.transform(SH)
set_body(body, bm)
for nm, (Q, pv) in props.items():
    Q.transform(SH); node(Q, 'Prop_' + nm, [mat], root, pv - Vector((X0, 0, 0)))
    print('PROP', nm, [round(x, 3) for x in pv - Vector((X0, 0, 0))])
N.transform(SH); tip = min((v.co.copy() for v in N.verts), key=lambda p: p.y); node(N, 'Nozzle', [mat], root, NP - Vector((X0, 0, 0)))
print('NOZZLE pivot', [round(x, 3) for x in NP - Vector((X0, 0, 0))])
# точка струи — у торца сопла (самая передняя точка), дочерняя к соплу
empty('Spray', root, Vector(tip))
finish(OUT)

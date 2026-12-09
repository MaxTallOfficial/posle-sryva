"""Камнерезка 2: дыра в верхней грани верхней балки (заявка пользователя 2026-12-09 «убрать дыры в полигонах. Сейчас сверху дырка»).
art/source/lib/brun.sh art/source/tripo/stonecutter2_fix.py ВХОД ВЫХОД
Верх балки (z 2,468; x −1,26…0,55; y −0,372…0,046) снят целиком и положен заново сеткой 24 × 4;
UV — внутри самого крупного целого треугольника старого верха (однородный металл), повтор «пилой» по 0,35 м; текстура родная."""
import bpy, bmesh, sys
from mathutils import Vector
from mathutils.kdtree import KDTree
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]; M = ob.matrix_world; Mi = M.inverted(); N3 = M.to_3x3()
bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active
X0, X1, Y0, Y1, ZT = -1.26, 0.55, -0.372, 0.046, 2.468
HOLE = (-0.75, -0.05)
def top(f):
    c = M @ f.calc_center_median(); n = (N3 @ f.normal).normalized()
    return n.z > 0.85 and abs(c.z - ZT) < 0.015 and X0 - 0.01 < c.x < X1 + 0.01 and Y0 - 0.01 < c.y < Y1 + 0.01
tops = [f for f in bm.faces if top(f)]
from mathutils.geometry import barycentric_transform, intersect_point_tri_2d
tris = []   # целые треугольники старого верха: точки (x, y) и их UV
for f in tops:
    if HOLE[0] < (M @ f.calc_center_median()).x < HOLE[1]: continue
    ls = f.loops
    for k in range(1, len(ls) - 1):
        t = [ls[0], ls[k], ls[k + 1]]
        tris.append(([Vector(((M @ l.vert.co).x, (M @ l.vert.co).y, 0)) for l in t], [Vector((*l[uvl].uv, 0)) for l in t]))
# у старого верха треугольники разбросаны по атласу, интерполяция тянет границы островов — вся новая грань
# кладётся внутрь самого крупного целого треугольника (однородный ржавый металл): квадрат во вписанной окружности, повтор «пилой»
def area(T): return ((T[0][1] - T[0][0]).cross(T[0][2] - T[0][0])).length
P, U = max(tris, key=area)
ua, ub, uc = [u.xy for u in U]
la, lb, lc = (ub - uc).length, (uc - ua).length, (ua - ub).length
inc = (ua * la + ub * lb + uc * lc) / (la + lb + lc)
r_in = abs((ub - ua).x * (uc - ua).y - (ub - ua).y * (uc - ua).x) / (la + lb + lc)
half = r_in * 0.6
def saw(t): t = t % 2; return t if t < 1 else 2 - t
def uv_at(q):
    s_ = saw((q.x - X0) / 0.35); t_ = saw((q.y - Y0) / 0.35)
    return inc + Vector(((s_ - 0.5) * 2 * half, (t_ - 0.5) * 2 * half))
mat = tops[0].material_index
bmesh.ops.delete(bm, geom=tops, context='FACES')
NX, NY = 24, 4; g = []
for i in range(NX + 1):
    g.append([bm.verts.new(Mi @ Vector((X0 - 0.006 + (X1 - X0 + 0.012) * i / NX, Y0 - 0.006 + (Y1 - Y0 + 0.012) * j / NY, ZT + 0.001))) for j in range(NY + 1)])   # на 6 мм шире старого верха: без щелей по рёбрам
for i in range(NX):
    for j in range(NY):
        f = bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1])); f.material_index = mat; f.smooth = False
        if (N3 @ f.normal).z < 0: f.normal_flip()
        for l in f.loops:
            p = M @ l.vert.co; q = Vector((p.x, p.y, 0))
            if HOLE[0] - 0.02 < p.x < HOLE[1] + 0.02: q.x += 0.8   # над дырой — UV с целого куска правее
            l[uvl].uv = uv_at(Vector((min(max(q.x, X0 + 0.005), X1 - 0.005), min(max(q.y, Y0 + 0.005), Y1 - 0.005), 0)))
# полоски вниз вдоль длинных рёбер: вместе с верхом снялись грани скоса, иначе под ребром видны щели
for j, side in ((0, -1), (NY, 1)):
    low = [bm.verts.new(Mi @ ((M @ g[i][j].co) + Vector((0, 0.002 * side, -0.022)))) for i in range(NX + 1)]
    for i in range(NX):
        f = bm.faces.new((g[i][j], g[i + 1][j], low[i + 1], low[i])); f.material_index = mat
        if (N3 @ f.normal).y * side < 0: f.normal_flip()
        for l in f.loops:
            p_ = M @ l.vert.co; l[uvl].uv = uv_at(Vector((p_.x, Y0 + (0.02 if j == 0 else 0.3), 0)))
print('TOP faces replaced', len(tops), 'with', NX * NY, 'uv tris', len(tris))
bm.to_mesh(ob.data); ob.data.update()
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

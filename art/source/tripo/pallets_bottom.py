"""Поддоны: низ — тёмная мятая крышка с осколками (заявка пользователя 2026-12-09 «Переделать в блендере вид снизу, там много артефактов»).
art/source/lib/brun.sh art/source/tripo/pallets_bottom.py ВХОД ВЫХОД
Все грани, смотрящие вниз у земли (z < 0,03), сняты; вместо них — ровный настил досок:
пять досок с зазорами по тёмной подложке, UV досок — с чистого дерева верхнего настила."""
import bpy, bmesh, sys
from mathutils import Vector
from mathutils.geometry import barycentric_transform, intersect_point_tri_2d
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]; M = ob.matrix_world; Mi = M.inverted(); N3 = M.to_3x3()
bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active
def cn(f): return M @ f.calc_center_median(), (N3 @ f.normal).normalized()
kill = [f for f in bm.faces if (lambda c, n: c.z < 0.03 and n.z < -0.5)(*cn(f))]
top = [f for f in bm.faces if (lambda c, n: c.z > 0.49 and n.z > 0.8)(*cn(f))]
tris = []
for f in top:
    ls = f.loops
    for k in range(1, len(ls) - 1):
        t = [ls[0], ls[k], ls[k + 1]]
        tris.append(([Vector(((M @ l.vert.co).x, (M @ l.vert.co).y, 0)) for l in t], [Vector((*l[uvl].uv, 0)) for l in t]))
mat = top[0].material_index
kill_uv = kill[0].loops[0][uvl].uv.copy()   # тёмный цвет старой крышки — для подложки
bmesh.ops.delete(bm, geom=kill, context='FACES')
# доски: UV — внутри крупного целого треугольника верхнего настила (чистое дерево), повтор «пилой» вдоль доски;
# под досками тёмная подложка (цвет щели), чтобы в зазорах не было видно осколков
def area(T): return ((T[0][1] - T[0][0]).cross(T[0][2] - T[0][0])).length
big = sorted(tris, key=area, reverse=True)[:3]
def square(T):
    ua, ub, uc = [u.xy for u in T[1]]
    la, lb, lc = (ub - uc).length, (uc - ua).length, (ua - ub).length
    inc = (ua * la + ub * lb + uc * lc) / (la + lb + lc)
    r = abs((ub - ua).x * (uc - ua).y - (ub - ua).y * (uc - ua).x) / (la + lb + lc)
    return inc, r * 0.65
def saw(t): t = t % 2; return t if t < 1 else 2 - t
X0, X1, Y0, Y1, Z = -0.603, 0.603, -0.603, 0.603, -0.001
dark = kill_uv
def quad(ps, uvs):
    vs = [bm.verts.new(Mi @ p) for p in ps]; f = bm.faces.new(vs); f.material_index = mat
    if (N3 @ f.normal).z > 0: f.normal_flip(); uvs = uvs[::-1] if False else uvs
    for l in f.loops:
        l[uvl].uv = uvs[vs.index(l.vert)]
    return f
quad([Vector((X0, Y0, Z + 0.006)), Vector((X1, Y0, Z + 0.006)), Vector((X1, Y1, Z + 0.006)), Vector((X0, Y1, Z + 0.006))], [dark] * 4)
NB, GAP = 5, 0.018; W = (Y1 - Y0 - GAP * (NB - 1)) / NB; SEG = 12
for b in range(NB):
    inc, h = square(big[b % len(big)]); y0 = Y0 + b * (W + GAP); y1 = y0 + W
    for k in range(SEG):
        xa = X0 + (X1 - X0) * k / SEG; xb = X0 + (X1 - X0) * (k + 1) / SEG
        ua = (saw((xa - X0) / 0.3) - .5) * 2 * h; ub = (saw((xb - X0) / 0.3) - .5) * 2 * h
        quad([Vector((xa, y0, Z)), Vector((xb, y0, Z)), Vector((xb, y1, Z)), Vector((xa, y1, Z))],
             [inc + Vector((ua, -h)), inc + Vector((ub, -h)), inc + Vector((ub, h)), inc + Vector((ua, h))])
N = SEG * NB
print('BOTTOM removed', len(kill), 'top tris', len(tris), 'new', N * N)
bm.to_mesh(ob.data); ob.data.update()
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

"""convoy_hauler: платформа выпрямлена (была трапецией), 6 колёс построены заново (диаметр 0,9 м, протектор, диск, болты) на
три оси, рама под палубой сжата по высоте (всего 1,8 м), камера собрана заново (прут, короб 0,17 м, тёмный объектив),
4-й фиксатор на передний правый угол, рулевые тяги спереди и сзади. Узлы Wheels / SteerFront / SteerRear и точки осей.
art/source/lib/brun.sh art/source/tripo/convoy_hauler_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
import bmesh
from b4_kit import *
from fix56_kit import remember, restore_normals
from split_kit import cap, open_loops

ID = 'convoy_hauler'
AXLE = {'front': -2.25, 'mid': 0.0, 'rear': 2.25}
R, X_IN, X_OUT, ZA = 0.45, 0.84, 1.26, 0.45
root, body = load(ID)


def square(Q):                       # трапеция → прямоугольник 2,6 м
    left = -1.24 - 0.065 * np.clip(Q[:, 1], -3, 3)
    Q[:, 0] = -1.3 + (Q[:, 0] - left) * 2.6 / (1.365 - left)
    return Q


remap(body, square)
remember(body)
mat = body.data.materials[0]
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)

uvw = bm.loops.layers.uv.active
dark = min(bm.verts, key=lambda v: v.co.z).link_loops[0][uvw].uv.copy()
# всё под палубой (колёса, рама, тяги) — долой, раму строим заново; фара остаётся
under = lambda co: co.z - (1.335 + 0.02 * co.y)
bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), dist=1e-6, plane_co=(0, 0, 1.335),
                       plane_no=Vector((0, -0.02, 1)).normalized())


def lamp(c):
    return c.y < -2.72 and abs(c.x) < 0.36 and c.z > 1.1


gone = [f for f in bm.faces if under(f.calc_center_median()) < 0 and not lamp(f.calc_center_median())]
# камера: всё выше накладки на правом переднем углу
gone += [f for f in bm.faces if f.calc_center_median().x > 0.45 and f.calc_center_median().y < -2.0 and f.calc_center_median().z > 1.69]
print('DELETE', len(set(gone)))
bmesh.ops.delete(bm, geom=list(set(gone)), context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# 4-й фиксатор: зеркальная копия переднего левого
fx = bm.copy()
bmesh.ops.delete(fx, geom=[f for f in fx.faces if not all(v.co.x < -0.4 and v.co.y < -1.9 and v.co.z > 1.66 for v in f.verts)],
                 context='FACES')
bmesh.ops.delete(fx, geom=[v for v in fx.verts if not v.link_faces], context='VERTS')
print('PART fixator faces', len(fx.faces))

# цвет заплат снизу палубы — тёмная резина (точка старой покрышки, взята до удаления)
new = cap(bm, name='body')
uvl = bm.loops.layers.uv.active
for f in new:
    if f.calc_center_median().z < 1.45:
        for l in f.loops:
            l[uvl].uv = dark
bm.to_mesh(body.data); bm.free()


def mesh_obj(b, name, parent):
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    return o


fbm = bmesh.new(); fbm.from_mesh(body.data)
fx.verts.ensure_lookup_table()
bmesh.ops.scale(fx, vec=(-1, 1, 1), verts=fx.verts)
bmesh.ops.reverse_faces(fx, faces=fx.faces[:])
xs = [v.co.x for v in fx.verts]
bmesh.ops.translate(fx, vec=(0.98 - (min(xs) + max(xs)) / 2, 0, -0.035), verts=fx.verts)
fixator = mesh_obj(fx, 'fixator', root)
fbm.free()
restore_normals()


def squash(Q):                       # палуба и всё на ней опущены без искажения: рама под ней стала ниже
    Q[:, 2] -= 0.39 + 0.021 * np.clip(Q[:, 1], -3, 3)          # палуба была наклонена назад-вверх — выровнена
    return Q


remap(body, squash); remap(fixator, squash)
join(body, [fixator])

# металл и резина с концепта (рисунок приглушён, чтобы не рябил)
def calm(quad, keep=0.3, gain=1.0):
    A = sample(ID, quad)
    A = (1 - keep) * A.mean((0, 1), keepdims=True) + keep * A
    A[..., :3] *= gain; A[..., 3] = 1
    A = np.concatenate([A, A[:, ::-1]], 1)
    return np.concatenate([A, A[::-1]], 0)


MQ = [(70 / 800, 368 / 800), (108 / 800, 362 / 800), (112 / 800, 382 / 800), (74 / 800, 388 / 800)]
M = calm(MQ)
metal = image_mat('hauler_metal', M)
steel = image_mat('hauler_frame', M * np.array([0.6, 0.6, 0.62, 1.0], np.float32))
rubber = image_mat('hauler_rubber', M * np.array([0.5, 0.52, 0.55, 1.0], np.float32), rough=0.95)


def make_wheel():
    """колесо радиуса R с осью X, наружная сторона по +X: покрышка с ёлочкой протектора, диск, ступица, болты"""
    b = Builder([rubber, metal, steel], 1.5)
    n, w = 20, (X_OUT - X_IN) / 2 - 0.01
    prof = [(-w + 0.02, 0.25), (-w, 0.36), (-w + 0.055, R - 0.035), (w - 0.055, R - 0.035), (w, 0.36), (w - 0.02, 0.25)]
    pt = lambda x, r, a: (x, r * math.cos(a), r * math.sin(a))
    rings = [[b.bm.verts.new(pt(x, r, 2 * math.pi * k / n)) for k in range(n)] for x, r in prof]
    faces = []
    for p, q in zip(rings, rings[1:]):
        faces += [b.bm.faces.new((p[k], q[k], q[(k + 1) % n], p[(k + 1) % n])) for k in range(n)]
    bmesh.ops.recalc_face_normals(b.bm, faces=faces)
    b._uv(faces, 0, smooth=True)
    for i in range(14):                                        # блоки протектора ёлочкой
        a0 = -math.pi / 2 + 2 * math.pi * i / 14
        for sx in (-1, 1):
            x0, x1 = sx * 0.004, sx * (w - 0.015)
            a1 = a0 + 0.17
            cor = [(x0, a0 - 0.085), (x1, a1 - 0.085), (x1, a1 + 0.085), (x0, a0 + 0.085)]
            if sx < 0:
                cor.reverse()
            b.hexa([pt(x, R - 0.05, a) for x, a in cor] + [pt(x, R, a) for x, a in cor], 0)
    b.cyl((w - 0.075, 0, 0), (w - 0.015, 0, 0), 0.265, sides=16, mat=2)          # диск
    b.cyl((w - 0.02, 0, 0), (w + 0.002, 0, 0), 0.235, sides=16, mat=1)
    b.cyl((w, 0, 0), (w + 0.028, 0, 0), 0.115, sides=12, mat=2)
    b.cyl((w + 0.026, 0, 0), (w + 0.05, 0, 0), 0.07, sides=10, mat=1)
    for k in range(6):
        b.ball(pt(w + 0.006, 0.17, 2 * math.pi * k / 6 + 0.3), 0.025, mat=2)
    b.cyl((-w + 0.005, 0, 0), (-w + 0.05, 0, 0), 0.26, sides=16, mat=2)          # задняя стенка
    return b.object('wheel_src', root)


wheel = make_wheel()


def empty_at(name, parent, pos):
    o = bpy.data.objects.get(name) or bpy.data.objects.new(name, None)
    if o.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(o)
    o.parent = None
    bpy.context.view_layer.update()
    o.parent = parent
    o.matrix_parent_inverse.identity()
    o.location = Vector(pos) - (parent.matrix_world.translation if parent else Vector())
    bpy.context.view_layer.update()
    return o


wheels = empty_at('Wheels', root, (0, 0, ZA))
steer = {'front': empty_at('SteerFront', wheels, (0, AXLE['front'], ZA)), 'rear': empty_at('SteerRear', wheels, (0, AXLE['rear'], ZA))}
mx = (X_IN + X_OUT) / 2
for key, y in AXLE.items():
    for side, sx in (('l', -1), ('r', 1)):
        par = wheels if key == 'mid' else empty_at(f'steer_{key[0]}{side}', steer[key], (sx * mx, y, ZA))
        o = wheel.copy(); o.data = wheel.data.copy(); o.name = o.data.name = f'wheel_{key[0]}{side}'
        bpy.context.scene.collection.objects.link(o)
        if sx < 0:
            o.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))
        o.parent = par; o.matrix_parent_inverse.identity()
        o.location = Vector((sx * mx, y, ZA)) - par.matrix_world.translation
        bpy.context.view_layer.update()
bpy.data.objects.remove(wheel)

black = image_mat('hauler_lens', np.tile(np.array([0.035, 0.045, 0.06, 1.0], np.float32), (16, 16, 1)), rough=0.3)
b = Builder([steel, metal], 1.5)
for sx in (-1, 1):
    b.box((sx * 0.55 - 0.07, -2.78, 0.62), (sx * 0.55 + 0.07, 2.78, 0.95), 0, bevel=0.015)          # лонжероны
    b.box((sx * 0.63 - 0.02, -2.78, 0.62), (sx * 0.63 + 0.02, 2.78, 0.68), 1)
    for y in (-1.12, 1.12):                                                                    # стойки между колёсами
        b.box((sx * 0.7 - 0.06, y - 0.11, 0.36), (sx * 0.7 + 0.06, y + 0.11, 0.95), 1, bevel=0.022)
        for z in (0.45, 0.83):
            b.ball((sx * 0.765, y, z), 0.035, 1)
    for y in AXLE.values():                                                                    # подвес и ступицы
        b.box((sx * 0.55 - 0.08, y - 0.09, 0.36), (sx * 0.55 + 0.08, y + 0.09, 0.66), 0, bevel=0.015)
        b.cyl((sx * 0.6, y, ZA), (sx * (X_IN + 0.03), y, ZA), 0.1, sides=8, mat=1)
        b.cyl((sx * 0.74, y, ZA), (sx * 0.83, y, ZA), 0.17, sides=10, mat=0)
    for y0, y1 in ((-1.72, -0.55), (0.55, 1.72)):                                              # боковые тяги с муфтой
        b.cyl((sx * 0.74, y0, 0.45), (sx * 0.74, y1, 0.45), 0.04, sides=8, mat=1)
        ym = (y0 + y1) / 2
        b.cyl((sx * 0.74, ym - 0.2, 0.45), (sx * 0.74, ym + 0.2, 0.45), 0.085, sides=10, mat=1)
for y in (-2.72, -1.12, 1.12, 2.72):                                                           # поперечины
    b.box((-0.55, y - 0.08, 0.68), (0.55, y + 0.08, 0.9), 0, bevel=0.012)
for y in AXLE.values():                                                                        # мосты
    b.cyl((-0.66, y, ZA), (0.66, y, ZA), 0.075, sides=8)
    b.box((-0.17, y - 0.16, ZA - 0.14), (0.17, y + 0.16, ZA + 0.14), 1, bevel=0.06)
b.cyl((0, AXLE['front'], ZA), (0, AXLE['rear'], ZA), 0.055, sides=8, mat=1)                  # вал на три оси
b.box((-0.4, 1.3, 0.38), (0.4, 1.95, 0.92), 1, bevel=0.05)                                    # двигатель под решёткой
for y in (1.42, 1.57, 1.72, 1.87):
    b.box((-0.44, y - 0.035, 0.5), (0.44, y + 0.035, 0.82), 0, bevel=0.01)
frame = b.object('axles', root)
for key, sy in (('front', -1), ('rear', 1)):
    y = AXLE[key]; yr = y + sy * 0.43
    b = Builder([metal], 1.5)
    b.cyl((-0.72, yr, 0.36), (0.72, yr, 0.36), 0.038, sides=8)
    for sx in (-1, 1):
        b.cyl((sx * 0.72, yr, 0.3), (sx * 0.72, yr, 0.43), 0.065, sides=8)
        b.cyl((sx * 0.72, yr, 0.37), (sx * 0.86, y + sy * 0.05, ZA), 0.035, sides=6)
    rod = b.object('tie_' + key[0], root, origin=(0, y, ZA))
    rod.parent = steer[key]; rod.matrix_parent_inverse.identity(); rod.location = (0, 0, 0)
join(body, [frame])

# камера на переднем правом углу, рядом с фиксатором
bpy.context.view_layer.update()
CX, CY = 0.6, -2.55
hit = body.ray_cast(Vector((CX, CY, 3)) - body.location, Vector((0, 0, -1)))
deck = (hit[1] + body.location).z
print('POINT deck у камеры', round(deck, 3))
b = Builder([metal, black], 1.5)
b.box((CX - 0.11, CY - 0.11, deck - 0.01), (CX + 0.11, CY + 0.11, deck + 0.035), 0, bevel=0.008)
for dx in (-0.075, 0.075):
    for dy in (-0.075, 0.075):
        b.ball((CX + dx, CY + dy, deck + 0.037), 0.016, 0)
top = 1.8
b.tube([(CX, CY, deck + 0.02), (CX, CY, top - 0.29), (CX, CY - 0.025, top - 0.22), (CX, CY - 0.09, top - 0.15)], 0.033, sides=8)
b.box((CX - 0.085, CY - 0.2, top - 0.155), (CX + 0.085, CY + 0.02, top - 0.005), 0, bevel=0.014)
b.box((CX - 0.095, CY - 0.225, top - 0.03), (CX + 0.095, CY + 0.0, top), 0, bevel=0.006)        # козырёк
b.cyl((CX, CY - 0.225, top - 0.085), (CX, CY - 0.195, top - 0.085), 0.06, sides=12)
b.cyl((CX, CY - 0.235, top - 0.085), (CX, CY - 0.222, top - 0.085), 0.042, sides=12, mat=1)
cam = b.object('camera', root)
join(body, [cam])

for key, y in AXLE.items():
    empty_at('axle_' + key, root, (0, y, ZA))
for key in ('front', 'rear'):
    empty_at('steer_' + key, root, (0, AXLE[key], ZA))
export(ID)

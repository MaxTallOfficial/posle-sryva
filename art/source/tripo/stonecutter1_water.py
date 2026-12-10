"""Камнерезка 1: вода из бочки к диску (замечание: «вода из бочки не идёт к диску: кран и шланг к диску»).
art/source/lib/brun.sh art/source/tripo/stonecutter1_water.py ВХОД ВЫХОД
ВХОД — stonecutter_1.glb. Перед −y. Бочка: центр (−1,52; 0,72), радиус ~0,40, дно на 1,27 м (на подставке).
Диск: плоскость y ≈ −0,41, центр x ≈ −0,49, верх ~1,75 м; стол ~1,27 м.

1. Кран у дна бочки (крупнее настоящего, как все детали в стиле) на стороне к диску: латунный корпус, носик, рукоять-барашек.
2. Шланг (чёрная резина, провис между бочкой и столом) от крана через стол к стойке-держателю у диска;
   держатель — тёмный железный пруток от стола, на нём сопло над верхом диска, вода капает на кромку.
3. Точки: `fx_water` — конец сопла (капли), `fx_dust` — кромка диска над столом спереди, `disc_center` — ось диска.
Сетку модели не трогаем, всё — отдельный узел `water` со своими материалами.
"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
ob = bpy.data.objects['Body']; root = ob.parent

def mat(name, rgb, metal, rough):
    m = bpy.data.materials.new(name); b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    return m
bm = bmesh.new()

def catmull(pts, n):
    P = [Vector(p) for p in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out

def tube(path, r, sides, mi, caps=True):
    rings = []; up = Vector((0, 0, 1))
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        a1 = d.cross(up if abs(d.dot(up)) < 0.9 else Vector((1, 0, 0))).normalized(); a2 = d.cross(a1)
        rings.append([bm.verts.new(p + (a1 * math.cos(2 * math.pi * k / sides) + a2 * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
    for i in range(len(rings) - 1):
        for k in range(sides):
            j = (k + 1) % sides; bm.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k])).material_index = mi
    if caps:
        bm.faces.new(list(reversed(rings[0]))).material_index = mi; bm.faces.new(rings[-1]).material_index = mi

def box(lo, hi, mi):
    lo, hi = Vector(lo), Vector(hi); r = bmesh.ops.create_cube(bm, size=1); vv = r['verts']
    bmesh.ops.scale(bm, vec=hi - lo, verts=vv); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=vv)
    for f in {f for v in vv for f in v.link_faces}: f.material_index = mi

BC, BR, BZ = Vector((-1.52, 0.72, 0)), 0.40, 1.27
DX, DY, DTOP = -0.49, -0.41, 1.75
d = (Vector((DX, DY, 0)) - BC); d.z = 0; d.normalize()
tap0 = BC + d * (BR - 0.02); tap0.z = BZ + 0.09            # корпус крана у дна бочки
tap1 = tap0 + d * 0.14                                       # конец носика
tube([tap0, tap0 + d * 0.08], 0.048, 10, 0)                  # корпус
tube([tap0 + d * 0.07, tap1, tap1 + Vector((0, 0, -0.06))], 0.026, 8, 0)   # носик вниз
stem = tap0 + d * 0.03
tube([stem, stem + Vector((0, 0, 0.09))], 0.012, 6, 0)       # шток
side = Vector((-d.y, d.x, 0))
tube([stem + Vector((0, 0, 0.095)) - side * 0.08, stem + Vector((0, 0, 0.095)) + side * 0.08], 0.016, 6, 2)   # барашек (красный)
# держатель сопла: пруток от стола сзади диска вверх и над диском
HB = Vector((DX + 0.30, DY + 0.18, 1.27))
hold = [HB, HB + Vector((0, 0, 0.55)), Vector((DX + 0.06, DY + 0.10, DTOP + 0.12)), Vector((DX, DY + 0.02, DTOP + 0.10))]
tube(catmull(hold, 6), 0.014, 6, 3)
box(HB - Vector((0.05, 0.05, 0.01)), HB + Vector((0.05, 0.05, 0.01)), 3)   # лапка на столе
noz = Vector((DX, DY + 0.02, DTOP + 0.07))
tube([noz + Vector((0, 0, 0.05)), noz], 0.014, 8, 0)          # сопло вниз, на кромку
# шланг: от носика провисает к краю стола и идёт по пруту к соплу
tip = tap1 + Vector((0, 0, -0.06))
hose = [tip, tip + Vector((0.10, -0.12, -0.12)), Vector((-0.95, 0.20, 1.17)), Vector((-0.62, 0.0, 1.30)),
        HB + Vector((0.02, 0.02, 0.25)), HB + Vector((0.02, 0.02, 0.52)), Vector((DX + 0.06, DY + 0.12, DTOP + 0.16)),
        noz + Vector((0.01, 0.0, 0.07))]
tube(catmull(hose, 8), 0.026, 8, 1)
for z in (0.18, 0.42):                                          # хомуты на пруте
    tube([HB + Vector((0, 0, z - 0.015)), HB + Vector((0, 0, z + 0.015))], 0.040, 8, 3)

me = bpy.data.meshes.new('water'); bm.to_mesh(me); bm.free()
w = bpy.data.objects.new('water', me); bpy.context.scene.collection.objects.link(w); w.parent = root
for m in (mat('brass_tap', (0.55, 0.40, 0.16), 0.7, 0.4), mat('hose_rubber', (0.05, 0.05, 0.055), 0.0, 0.7), mat('tap_red', (0.55, 0.07, 0.05), 0.2, 0.5), mat('iron_rod', (0.12, 0.11, 0.10), 0.6, 0.6)):
    me.materials.append(m)
for p in me.polygons: p.use_smooth = True
for n, loc in (('fx_water', noz), ('fx_dust', (DX, DY - 0.05, 1.30)), ('disc_center', (DX, DY, 1.25))):
    e = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = loc
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
print('SC1 tris body', tri(ob), 'water', tri(w), 'tap', [round(x, 2) for x in tap0])

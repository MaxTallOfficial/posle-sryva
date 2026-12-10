"""Камнерезка 2: стальной паз под диском и шланг от низа бочки к головке
(замечание: «диск пилит дощатый стол: стальной паз; шланг — от низа бочки вниз к головке»).
art/source/lib/brun.sh art/source/tripo/stonecutter2_water.py ВХОД ВЫХОД
ВХОД — stonecutter_2.glb (после stonecutter2_fix.py). Перед −y. Стол 0,89 м, диск: плоскость y −0,43…−0,36 (слой −0,69…−0,63 — гайка и кожух), центр x −0,24,
низ 0,91 м. Бочка на табурете: центр (−1,47; 0,745), радиус ~0,30, крышка 1,94 м, штуцер (−1,44; 0,78), дно 1,20 м.

1. Старые шланги с крышки бочки (к балке и к верху головки) сняты, огрызок у головки — тоже (косые грани).
2. Стальной лист на столе под диском с тёмной прорезью вдоль диска — диск идёт в паз, а не в доски.
3. Кран у дна бочки со стороны головки, шланг провисает вниз и подходит к левому боку головки снизу, к штуцеру у диска
   (самотёком: вход ниже дна бочки). Узел `water`; точки `fx_water` — у кромки диска над пазом, `fx_dust` — рез спереди.
"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
ob = bpy.data.objects['Body']; root = ob.parent
bo = bmesh.new(); bo.from_mesh(ob.data)
def old_hose(f):
    c = f.calc_center_median(); n = f.normal; axis = max(abs(n.x), abs(n.y), abs(n.z)) > 0.97
    return ((math.hypot(c.x + 1.44, c.y - 0.78) < 0.10 and 1.97 < c.z < 2.42) or
            (-1.40 < c.x < -1.25 and 0.45 < c.y < 0.95 and 2.00 < c.z < 2.42) or   # шланг над крышкой до края   # верх рваного штуцера на крышке — ставится колпачок
            (-1.25 <= c.x < -0.80 and 0.25 < c.y < 0.85 and 1.75 < c.z < 2.42) or
            (-1.45 < c.x < -1.2 and 0.15 < c.y < 0.5 and 2.02 < c.z < 2.42) or
            (-0.95 < c.x < -0.835 and 0.15 < c.y < 0.80 and 1.70 < c.z < 2.15) or
            (-0.835 <= c.x < -0.62 and 0.35 < c.y < 0.90 and 1.70 < c.z < 2.32 and not axis))   # огрызок торчит левее боковой плиты головки
k = [f for f in bo.faces if old_hose(f)]; bmesh.ops.delete(bo, geom=k, context='FACES')
bmesh.ops.delete(bo, geom=[v for v in bo.verts if not v.link_faces], context='VERTS'); bo.to_mesh(ob.data); bo.free()
print('old hose faces', len(k))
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


DX, DY0, DY1, TZ = -0.24, -0.43, -0.36, 0.89
# паз
box((DX - 0.66, DY0 - 0.11, TZ - 0.01), (DX + 0.66, DY1 + 0.11, TZ + 0.012), 3)          # стальной лист
box((DX - 0.56, DY0 - 0.012, TZ + 0.012), (DX + 0.56, DY1 + 0.012, TZ + 0.016), 1)        # тёмная прорезь
for sx in (-1, 1):
    for sy in (DY0 - 0.08, DY1 + 0.08):                                                    # болты листа
        tube([Vector((DX + sx * 0.60, sy, TZ + 0.012)), Vector((DX + sx * 0.60, sy, TZ + 0.03))], 0.016, 6, 3)
# кран у дна бочки, к головке
BC, BR, BZ = Vector((-1.47, 0.745, 0)), 0.30, 1.20
d = Vector((1, -0.35, 0)).normalized()
tap0 = BC + d * (BR - 0.02); tap0.z = BZ + 0.08
tap1 = tap0 + d * 0.14
tube([tap0, tap0 + d * 0.08], 0.048, 10, 0)
tube([tap0 + d * 0.07, tap1, tap1 + Vector((0, 0, -0.06))], 0.026, 8, 0)
stem = tap0 + d * 0.03; side = Vector((-d.y, d.x, 0))
tube([stem, stem + Vector((0, 0, 0.09))], 0.012, 6, 0)
tube([stem + Vector((0, 0, 0.095)) - side * 0.08, stem + Vector((0, 0, 0.095)) + side * 0.08], 0.016, 6, 2)
# штуцер на левом боку головки снизу и шланг
inlet = Vector((-0.80, 0.46, 1.08))
tube([inlet + Vector((-0.10, 0, 0)), inlet + Vector((0.02, 0, 0))], 0.034, 8, 0)
tip = tap1 + Vector((0, 0, -0.06))
hose = [tip, tip + Vector((0.02, -0.04, -0.12)), Vector((-1.12, 0.42, 1.00)), Vector((-1.02, 0.32, 0.96)),
        Vector((-0.93, 0.36, 1.00)), inlet + Vector((-0.20, -0.02, -0.02)), inlet + Vector((-0.09, 0, 0))]   # перед щитом, видно спереди-слева
tube(catmull(hose, 8), 0.026, 8, 1)
# пробка бочки: чистый колпачок на месте рваного штуцера
BUNG = Vector((-1.44, 0.78, 1.93))
tube([BUNG, BUNG + Vector((0, 0, 0.08))], 0.075, 12, 4)
tube([BUNG + Vector((0, 0, 0.08)), BUNG + Vector((0, 0, 0.10))], 0.045, 6, 4)
me = bpy.data.meshes.new('water'); bm.to_mesh(me); bm.free()
w = bpy.data.objects.new('water', me); bpy.context.scene.collection.objects.link(w); w.parent = root
for m in (mat('brass_tap', (0.55, 0.40, 0.16), 0.7, 0.4), mat('hose_rubber', (0.05, 0.05, 0.055), 0.0, 0.7),
          mat('tap_red', (0.55, 0.07, 0.05), 0.2, 0.5), mat('steel_plate', (0.42, 0.43, 0.45), 0.8, 0.35), mat('barrel_cap', (0.07, 0.16, 0.42), 0.0, 0.6)):
    me.materials.append(m)
for p in me.polygons: p.use_smooth = True
for n, loc in (('fx_water', (DX - 0.30, (DY0 + DY1) / 2, TZ + 0.05)), ('fx_dust', (DX, DY0 - 0.06, TZ + 0.03))):
    if n in bpy.data.objects: continue
    e = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = loc
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
print('SC2 tris body', tri(ob), 'water', tri(w))

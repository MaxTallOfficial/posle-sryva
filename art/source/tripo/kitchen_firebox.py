"""Кухня: чугунные дверцы топки и поддувала на фасаде плиты под чайником (замечание: «у плиты нет топки»).
art/source/lib/brun.sh art/source/tripo/kitchen_firebox.py ВХОД ВЫХОД
ВХОД — kitchen.glb после kitchen_fix.py. Перед −y, плита x −2…0,3, чайник над x ≈ −1,33.

1. Топка: чугунная рамка 0,50 × 0,40 м и дверца с засовом справа и двумя петлями слева, низ на 0,52 м.
2. Поддувало под ней: рамка 0,34 × 0,18 и дверца с задвижкой-щелью.
3. Дверца топки — отдельный узел `firebox_door` (точка поворота на петлях), рамы и поддувало — `firebox`.
4. Точка `fire` — центр топки за дверцей (свет и отблеск огня).
0. Сначала разворачиваются вывернутые грани Tripo (~1200, в основном фасад плиты): в игре задние грани отсекаются,
   и на их месте были дыры. Признак: луч по нормали упирается в сетку, а против нормали уходит в пустоту.
Обе части — свой материал «чугун», текстуру плиты не трогают. Сетку плиты не режем: рамка стоит поверх кирпича
и уходит в него на 3 см, так что щелей нет.
"""
import bpy, bmesh, sys
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
ob.data.transform(ob.matrix_world); ob.parent = None; ob.matrix_world = Matrix()
for o in list(bpy.context.scene.objects):
    if o is not ob: bpy.data.objects.remove(o)

from mathutils.bvhtree import BVHTree
me = ob.data; T = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
def is_inward(f):
    c = f.calc_center_median(); h1 = T.ray_cast(c + f.normal * 1e-3, f.normal, 50); h2 = T.ray_cast(c - f.normal * 1e-3, -f.normal, 50)
    if h1[0] is None: return False
    if h2[0] is None: return True
    return h1[3] < 0.25 * h2[3] and h1[3] < 0.15     # своя стенка близко по нормали, а против нормали — далеко
inward = [f for f in bm.faces if is_inward(f)]
for f in inward: f.normal_flip()
bm.to_mesh(me); bm.free(); print('flipped', len(inward))

CX = -1.33                                   # под чайником
FZ0, FZ1, FW = 0.52, 0.92, 0.50             # топка: низ, верх, ширина рамки
AZ0, AZ1, AW = 0.22, 0.40, 0.34             # поддувало
# фасад: самая выступающая точка кирпича в зоне дверец
yf = min((f.center.y for f in ob.data.polygons
          if f.normal.y < -0.5 and CX - 0.32 < f.center.x < CX + 0.32 and 0.15 < f.center.z < 1.0), default=-0.68)
print('facade y', round(yf, 3))

def mat(name, rgb, metal, rough):
    m = bpy.data.materials.new(name); b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    return m
M_IRON = mat('cast_iron', (0.055, 0.05, 0.05), 0.55, 0.65)
M_RUST = mat('cast_iron_rust', (0.12, 0.065, 0.045), 0.35, 0.8)

def box(bm, lo, hi, mi=0):
    lo, hi = Vector(lo), Vector(hi)
    r = bmesh.ops.create_cube(bm, size=1); vv = r['verts']
    bmesh.ops.scale(bm, vec=hi - lo, verts=vv); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=vv)
    for f in {f for v in vv for f in v.link_faces}: f.material_index = mi

def frame(bm, x0, x1, z0, z1, w, y0, y1):
    """рамка из четырёх брусков шириной w, по y от y0 (вперёд) до y1 (в кирпич)"""
    box(bm, (x0, y0, z0), (x1, y1, z0 + w)); box(bm, (x0, y0, z1 - w), (x1, y1, z1))
    box(bm, (x0, y0, z0 + w), (x0 + w, y1, z1 - w)); box(bm, (x1 - w, y0, z0 + w), (x1, y1, z1 - w))

# неподвижное: рамки, тёмная пасть за дверцей, поддувало
fb = bmesh.new()
YF0, YF1 = yf - 0.035, yf + 0.03              # рамка выступает на 3,5 см и сидит в кирпиче на 3
frame(fb, CX - FW / 2, CX + FW / 2, FZ0, FZ1, 0.05, YF0, YF1)
box(fb, (CX - FW / 2 + 0.05, yf - 0.005, FZ0 + 0.05), (CX + FW / 2 - 0.05, YF1, FZ1 - 0.05), 1)   # закопчённая пасть
frame(fb, CX - AW / 2, CX + AW / 2, AZ0, AZ1, 0.04, YF0, YF1)
box(fb, (CX - AW / 2 + 0.03, yf - 0.05, AZ0 + 0.03), (CX + AW / 2 - 0.03, YF0, AZ1 - 0.03))      # дверца поддувала
box(fb, (CX - 0.10, yf - 0.062, (AZ0 + AZ1) / 2 - 0.012), (CX + 0.10, yf - 0.05, (AZ0 + AZ1) / 2 + 0.012), 1)  # задвижка
box(fb, (CX + 0.07, yf - 0.08, (AZ0 + AZ1) / 2 - 0.015), (CX + 0.10, yf - 0.062, (AZ0 + AZ1) / 2 + 0.015))   # её ручка
for dz in (0.03, AZ1 - AZ0 - 0.06):          # петли поддувала
    box(fb, (CX - AW / 2 - 0.01, yf - 0.06, AZ0 + dz), (CX - AW / 2 + 0.03, YF0, AZ0 + dz + 0.03))
fm = bpy.data.meshes.new('firebox'); fb.to_mesh(fm); fb.free()
fire = bpy.data.objects.new('firebox', fm); bpy.context.scene.collection.objects.link(fire)
fm.materials.append(M_IRON); fm.materials.append(M_RUST)

# дверца топки: точка поворота на петлях (левый край)
HX = CX - FW / 2 + 0.03; HY = YF0 - 0.01
db = bmesh.new()
DX0, DX1, DZ0, DZ1 = CX - FW / 2 + 0.03, CX + FW / 2 - 0.03, FZ0 + 0.03, FZ1 - 0.03
box(db, (DX0, YF0 - 0.03, DZ0), (DX1, YF0, DZ1))                               # плита дверцы
box(db, (DX0 + 0.045, YF0 - 0.045, DZ0 + 0.045), (DX1 - 0.045, YF0 - 0.03, DZ1 - 0.045))   # выпуклая середина
box(db, (DX0 + 0.075, YF0 - 0.05, DZ0 + 0.075), (DX1 - 0.075, YF0 - 0.045, DZ1 - 0.075), 1)  # ржавое поле
zm = (DZ0 + DZ1) / 2
box(db, (DX1 - 0.13, YF0 - 0.075, zm - 0.016), (DX1 + 0.04, YF0 - 0.05, zm + 0.016))   # засов, заходит за рамку
box(db, (DX1 - 0.10, YF0 - 0.11, zm - 0.022), (DX1 - 0.07, YF0 - 0.075, zm + 0.022))   # рукоять засова
for z in (DZ0 + 0.05, DZ1 - 0.09):            # петли
    box(db, (DX0 - 0.035, YF0 - 0.045, z), (DX0 + 0.06, YF0 - 0.02, z + 0.04))
bmesh.ops.translate(db, vec=(-HX, -HY, -zm), verts=db.verts)
dm = bpy.data.meshes.new('firebox_door'); db.to_mesh(dm); db.free()
door = bpy.data.objects.new('firebox_door', dm); bpy.context.scene.collection.objects.link(door)
dm.materials.append(M_IRON); dm.materials.append(M_RUST); door.location = (HX, HY, zm)
for m in (fm, dm):
    for p in m.polygons: p.use_smooth = False

root = bpy.data.objects.new('kitchen', None); bpy.context.scene.collection.objects.link(root)
for o in (ob, fire, door): o.parent = root
ob.name = ob.data.name = 'Body'
e = bpy.data.objects.new('fire', None); bpy.context.scene.collection.objects.link(e); e.parent = root
e.location = (CX, yf + 0.15, (FZ0 + FZ1) / 2)
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
print('KITCHEN tris body', tri(ob), 'firebox', tri(fire), 'door', tri(door), 'total', tri(ob) + tri(fire) + tri(door))

"""Костёр (campfire): сырая модель Tripo → игровая. Правки по art/concept/tripo/campfire/blender.md.
art/source/lib/brun.sh art/source/tripo/campfire_fix.py ВХОД(raw.glb) ВЫХОД(campfire.glb)

1. Ширина 1,4 м, кольцо камней доведено до круга 1,4 × 1,4 м.
2. Камни и обод по высоте × 0,8: камни ~0,2 м. Обод по ширине не сужен: сетка Tripo порезана на ~110 кусков поперёк камней,
   любой сдвиг по горизонтали рвёт швы. Зазор под стойки между ободом и камнями и так есть.
3. Чайник × 0,7, висит на ручке. Его дно в 4 см над дном обода (на сырой модели стояло почти на дне).
   Перекладина опущена вслед за чайником, стойки укорочены сверху. Целиком модель не сжимается.
   До 0,40 м по ТЗ не дотянуть, иначе чайник станет вдвое меньше: высота выходит ~0,5 м.
4. Перекладина слева направо, носик вправо (поворот −90°).
5. Треугольников ≤ 4000 (decimate), точки `fire` — дно обода, `light` — над ним.
"""
import bpy, bmesh, sys, math
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
ob.data.transform(ob.matrix_world); ob.parent = None; ob.matrix_world = Matrix()
for o in list(bpy.context.scene.objects):
    if o is not ob: bpy.data.objects.remove(o)
P = [v.co for v in ob.data.vertices]
lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
ob.data.transform(Matrix.Scale(1.4 / (hi.x - lo.x), 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
# здесь перекладина идёт по Y, стойки при |y| ≈ 0,47; низ перекладины 0,57, верх 0,66; чайник 0,19–0,59; дно обода 0,136

S_K = 0.7                       # чайник
FLOOR = 0.136 * 0.8             # дно обода после сжатия
K_BOT = FLOOR + 0.04            # дно чайника
A = 0.57                        # точка подвеса: низ перекладины
SHIFT = K_BOT + (A - 0.19) * S_K - A   # сдвиг перекладины по высоте
TOP = 0.555                     # выше — перекладина

bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()

def frame_end(c): return abs(c.y) > 0.38 and abs(c.x) < 0.12
def is_kettle(c): return not frame_end(c) and math.hypot(c.x, c.y) < 0.33 and 0.185 < c.z < TOP

for v in bm.verts:
    c = v.co.copy()
    if c.z > TOP:                                   # перекладина целиком, концы и середина
        v.co.z = c.z + SHIFT
    elif is_kettle(c):
        v.co = Vector((c.x * S_K, c.y * S_K, A + SHIFT + (c.z - A) * S_K))
    elif frame_end(c) and c.z > 0.25:               # стойки: укоротить между камнями и перекладиной
        t = (c.z - 0.25) / (TOP - 0.25); v.co.z = 0.2 + t * (TOP + SHIFT - 0.2)
    else:                                           # камни, обод, низ стоек
        v.co.z = c.z * 0.8
bm.to_mesh(ob.data); bm.free()

# поворот: перекладина слева направо, носик вправо; круг 1,4 × 1,4
ob.data.transform(Matrix.Rotation(math.radians(-90), 4, 'Z'))
P = [v.co for v in ob.data.vertices]
lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
ob.data.transform(Matrix.Diagonal((1.4 / (hi.x - lo.x), 1.4 / (hi.y - lo.y), 1, 1)) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0))))

# треугольники
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
if n > 3900:
    m = ob.modifiers.new('dec', 'DECIMATE'); m.ratio = 3900 / n; m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier='dec')

ob.name = ob.data.name = 'Body'
root = bpy.data.objects.new('campfire', None); bpy.context.scene.collection.objects.link(root); ob.parent = root
for name, z in (('fire', FLOOR), ('light', 0.35)):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = (0, 0, z)
P = [v.co for v in ob.data.vertices]
size = [max(p[i] for p in P) - min(p[i] for p in P) for i in range(3)]
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
print('CAMPFIRE', [round(s, 3) for s in size], 'tris', sum(len(p.vertices) - 2 for p in ob.data.polygons), 'shift', round(SHIFT, 3))

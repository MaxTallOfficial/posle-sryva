"""Столб у верстака: электрощиток опущен с ~2,7–4,0 м на высоту груди (замечание: «герой не дотянется»).
art/source/lib/brun.sh art/source/tripo/yard_pole_box.py ВХОД ВЫХОД
ВХОД — yard_pole.glb после close_gap.py. Перед −y, ось столба x 0,345, y −0,16, радиус ~0,27.

1. Щиток с хомутами — всё, что в зоне 2,63–4,05 м выступает из ствола (дальше 0,305 от оси или впереди y −0,44), —
   перенесён вниз: середина на 1,35 м, по высоте ×0,72 (был 1,3 м — в полтора раза выше, чем «на четверть больше
   настоящего»). Ширина и вынос не меняются, хомуты по-прежнему охватывают ствол.
2. Где щиток висел, ствол с обрывками хомутов вырезан и заменён кольцом ствола с высоты 0,3–1,8 м (там чистое дерево,
   подкос далеко сзади), на 1 % толще, чтобы края заплаты ложились поверх старых кусков без щелей.
3. Точки: `use` — земля перед щитком, `panel` — дверца щитка, `lamp` — низ плафона фонаря, `radio_src` — раструб рупора,
   `mast_light` — огонёк на макушке антенны.
"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
ob.data.transform(ob.matrix_world); ob.parent = None; ob.matrix_world = Matrix()
for o in list(bpy.context.scene.objects):
    if o is not ob: bpy.data.objects.remove(o)

AX, AY = 0.345, -0.16
ZA, ZB = 2.63, 4.05
NEW_C, SZ = 1.35, 0.72
rad = lambda c: math.hypot(c.x - AX, c.y - AY)
bm = bmesh.new(); bm.from_mesh(ob.data)
def is_box(f):
    c = f.calc_center_median()
    return ZA < c.z < ZB and c.x > -0.05 and (rad(c) > 0.305 or c.y < -0.44)
box = [f for f in bm.faces if is_box(f)]
bv = {v for f in box for v in f.verts}
z0 = min(v.co.z for v in bv); z1 = max(v.co.z for v in bv); zc = (z0 + z1) / 2
print('box faces', len(box), 'z', round(z0, 3), round(z1, 3))
# заплата: кольцо чистого ствола с 0,3 м (подкос там далеко сзади) — собрать до переноса щитка
boxset = set(box)
SRC0 = 0.30; DZ = (z0 - 0.06) - SRC0; H = (z1 - z0) + 0.12
src = [f for f in bm.faces if SRC0 < f.calc_center_median().z < SRC0 + H and rad(f.calc_center_median()) < 0.30]
# старое место: весь ствол и обрывки щитка в зоне — долой
old = [f for f in bm.faces if f not in boxset and z0 < f.calc_center_median().z < z1 and rad(f.calc_center_median()) < 0.32
       and f.calc_center_median().x > -0.05]
d = bmesh.ops.duplicate(bm, geom=src); nv = [e for e in d['geom'] if isinstance(e, bmesh.types.BMVert)]
for v in nv:
    v.co.z += DZ; v.co.x = AX + (v.co.x - AX) * 1.01; v.co.y = AY + (v.co.y - AY) * 1.01
# щиток с хомутами уезжает целиком: общие вершины отрываем
r = bmesh.ops.split(bm, geom=box, use_only_faces=True); moved = {e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)}
for v in moved: v.co.z = NEW_C + (v.co.z - zc) * SZ
bmesh.ops.delete(bm, geom=old, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
print('patch faces', len(src), 'removed', len(old), 'patch z', round(SRC0 + DZ, 2), round(SRC0 + H + DZ, 2),
      'new box z', round(NEW_C + (z0 - zc) * SZ, 2), round(NEW_C + (z1 - zc) * SZ, 2))
bm.to_mesh(ob.data); bm.free()

# точки
W = [v.co for v in ob.data.vertices]
yb = min(c.y for c in W if NEW_C - 0.4 < c.z < NEW_C + 0.4 and c.x > 0)
top = max(W, key=lambda c: c.z)
horn = [c for c in W if c.x > 0.85 and 4.9 < c.z < 6.3]; hx = max(c.x for c in horn)
mouth = [c for c in horn if c.x > hx - 0.08]
lampv = [c for c in W if c.x < -0.8 and 4.0 < c.z < 4.9]
P = {'use': (AX, -1.4, 0.0), 'panel': (AX, yb - 0.02, NEW_C),
     'lamp': (sum(c.x for c in lampv) / len(lampv), sum(c.y for c in lampv) / len(lampv), min(c.z for c in lampv)),
     'radio_src': (hx, sum(c.y for c in mouth) / len(mouth), sum(c.z for c in mouth) / len(mouth)),
     'mast_light': tuple(top)}
root = bpy.data.objects.new('yard_pole', None); bpy.context.scene.collection.objects.link(root)
ob.parent = root; ob.name = ob.data.name = 'Body'
for n, loc in P.items():
    e = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = loc
    print('POINT', n, [round(x, 2) for x in loc])
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
print('POLE tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))

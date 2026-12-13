"""Каменщик, уровень 1 (worker_mason_1): гнездо батареи с боковой рамы перенесено на середину спины.

Короб снят с рамы (участок трубы под ним построен заново) и построен заново, открытым верхом вверх, поперёк спины — на новой
поперечине между задними стойками, на двух скобах; BatterySlot — в нём. Вход и выход — export (и копия в concept);
повторный запуск ничего не меняет.
brun.sh worker_mason_1_slot_fix.py
"""
import os, sys, math, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worker2_kit import *
from split_kit import load, cut, take, cap, set_body, UVSource
from worker_kit import merge_into, bbox, slot_box
from fix_kit import finish
import bpy, bmesh
from mathutils import Matrix, Vector as V

ART = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ident = 'worker_mason_1'
out = f'{ART}/export/{ident}.glb'
root, body, bm = load(out, ident)
slot = bpy.data.objects['BatterySlot']
if abs(slot.matrix_world.translation.x) < 0.05:
    print('SKIP: гнездо уже на середине'); sys.exit(0)
src = UVSource(bm); pipe_uv = src.at((-0.39, 0.30, 0.48))

Z0 = 0.503
inside = lambda c: -0.50 < c.x < -0.31 and 0.14 < c.y < 0.558 and Z0 - 1e-4 < c.z < 0.712
cut(bm, V((0, 0, Z0)), V((0, 0, 1)), lambda c: -0.52 < c.x < -0.29 and 0.12 < c.y < 0.57 and abs(c.z - Z0) < 0.1)
box = take(bm, lambda c, f: inside(c) and c.z > Z0)
lo, hi = bbox(box); print('BOX', len(box.faces), [round(v, 3) for v in lo], [round(v, 3) for v in hi])
left = [f for f in bm.faces if all(-0.50 < v.co.x < -0.31 and 0.14 < v.co.y < 0.558 and 0.492 < v.co.z < 0.505 for v in f.verts)]
print('LEFT', len(left))                                           # остатки дна короба на трубе
bmesh.ops.delete(bm, geom=left, context='FACES')
add_cyl(bm, V((-0.357, 0.36, 0.463)), 'y', 0.041, 0.45, pipe_uv, 10)          # труба боковой рамы на этом месте
box.free()

# короб заново (снятый был мятым): открыт сверху, цвет труб рамы, внутри тёмное
bl, bh = V((-0.19, 0.665, 0.495)), V((0.19, 0.81, 0.665))
new_box = slot_box(bm, bl, bh, 0.018, '+z', pipe_uv, src.at((-0.45, 0.20, 0.06)))
merge_into(bm, new_box); new_box.free()
for x in (-0.155, 0.155):
    for z in (0.53, 0.63): add_cyl(bm, V((x, bh.y + 0.002, z)), 'y', 0.012, 0.01, pipe_uv, 6)
add_cyl(bm, V((0.005, 0.632, 0.468)), 'x', 0.036, 0.87, pipe_uv, 10)          # поперечина между задними стойками
for x in (-0.14, 0.14):
    add_box(bm, (x - 0.025, 0.62, 0.488), (x + 0.025, bh.y - 0.02, bl.z + 0.006), pipe_uv)

set_body(body, bm)
tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
total = sum(tris(o) for o in bpy.data.objects if o.type == 'MESH')
if total > 9990:                                                  # бюджет 10к: чуть проредить тело
    md = body.modifiers.new('dec', 'DECIMATE'); md.ratio = 1 - (total - 9990) / tris(body)
    bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier=md.name)
slot.location = slot.location + (V((0, (bl.y + bh.y) / 2, bh.z - 0.05)) - slot.matrix_world.translation)
bpy.context.view_layer.update()
print('SLOT', [round(v, 3) for v in slot.matrix_world.translation])
finish(out)
shutil.copy(out, f'{ART}/concept/tripo/{ident}/{ident}.glb')
print('TRIS', sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons))

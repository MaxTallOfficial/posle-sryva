"""stonecutter_3 — приёмка 2026-12-12: серые плиты на поддоне (запрет), поддон не там.

Плиты удалены; пустой поддон повёрнут на 90° и переставлен вправо, перед башней (там же точка out_pallet).
Повторный запуск ничего не меняет. Цепочка: finish.py stonecutter_3 → stonecutter_3_fix.py →
export_stations.py stonecutter_3.
art/source/lib/brun.sh art/source/tripo/stonecutter_3_fix.py [IN.glb OUT.glb]"""
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix

F = '/Users/maxtall/Farm/art/concept/tripo/stonecutter_3/stonecutter_3.glb'
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SRC, OUT = (a[0], a[1]) if a else (F, F)
AT = Vector((1.61, -0.66, 0.0))       # новый центр поддона: правее передней ножки стола (x 1,12), перед башней

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]
mw = o.matrix_world.copy()
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw)

par = {}
def find(x):
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x
key = lambda v: (round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3))
for v in bm.verts:
    par[key(v)] = key(v)
for e in bm.edges:
    par[find(key(e.verts[0]))] = find(key(e.verts[1]))
parts = {}
for v in bm.verts:
    parts.setdefault(find(key(v)), []).append(v)

pallet, slabs = [], []
for vs in parts.values():
    lo = [min(v.co[i] for v in vs) for i in range(3)]; hi = [max(v.co[i] for v in vs) for i in range(3)]
    if lo[0] < -0.6 or hi[0] > 0.85 or hi[1] > -0.42 or lo[1] < -1.4:
        continue
    if hi[2] < 0.25:
        pallet.append(vs)
    elif lo[2] > 0.18 and hi[2] < 0.5 and hi[0] - lo[0] > 0.8:
        slabs.append(vs)
if not slabs:
    print('SKIP уже применено'); sys.exit()
print('PALLET kuskov', len(pallet), 'SLABS', len(slabs))

# верхние доски под плитами запечены тёмными: все заменяются копиями задней, чистой
def cy(vs):
    return (min(v.co.y for v in vs) + max(v.co.y for v in vs)) / 2
boards = sorted((vs for vs in pallet if min(v.co.z for v in vs) >= 0.155), key=cy)
donor = boards[-1]
faces = list({f for v in donor for f in v.link_faces})
rest = [vs for vs in pallet if min(v.co.z for v in vs) < 0.155]
tops = [donor]
for old in boards[:-1]:
    dup = bmesh.ops.duplicate(bm, geom=faces)['geom']
    new = [e for e in dup if isinstance(e, bmesh.types.BMVert)]
    for v in new:
        v.co.y += cy(old) - cy(donor)
    tops.append(new)
bmesh.ops.delete(bm, geom=[v for vs in boards[:-1] for v in vs], context='VERTS')
print('BOARDS', len(boards))

pv = [v for vs in rest + tops for v in vs]
c = Vector(((min(v.co.x for v in pv) + max(v.co.x for v in pv)) / 2, (min(v.co.y for v in pv) + max(v.co.y for v in pv)) / 2, 0))
M = Matrix.Translation(AT) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Translation(-c)
for v in pv:
    v.co = M @ v.co
bmesh.ops.delete(bm, geom=[v for vs in slabs for v in vs], context='VERTS')
lo = [min(v.co[i] for v in pv) for i in range(3)]; hi = [max(v.co[i] for v in pv) for i in range(3)]
print('PALLET x', round(lo[0], 2), round(hi[0], 2), 'y', round(lo[1], 2), round(hi[1], 2))
bm.transform(mw.inverted()); bm.to_mesh(o.data); bm.free()
print('TRIS', sum(len(p.vertices) - 2 for p in o.data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')

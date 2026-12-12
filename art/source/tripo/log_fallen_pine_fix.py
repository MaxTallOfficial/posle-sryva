"""log_fallen_pine — приёмка 2026-12-12: ствол сжат поперёк до 0,5 м, сучки укорочены, края сварены и закрыты,
добавлены точки hit_l и hit_r. Берёт art/concept/tripo/log_fallen_pine/log_fallen_pine.glb (не меняет его).
art/source/lib/brun.sh art/source/tripo/log_fallen_pine_fix.py   → art/export/log_fallen_pine.glb"""
import bpy, bmesh, math, os
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SRC = f'{ROOT}/concept/tripo/log_fallen_pine/log_fallen_pine.glb'
OUT = f'{ROOT}/export/log_fallen_pine.glb'
D = 0.5                                    # диаметр ствола
KNOT, KNOTX = 0.75, 0.6                    # доля длины сучка и его ширины вдоль ствола

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ob = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
root = bpy.data.objects['log_fallen_pine']
mw = ob.matrix_world.copy()
ob.data.transform(mw)
ob.matrix_world.identity()
bm = bmesh.new()
bm.from_mesh(ob.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)

pc = lambda a, q: sorted(a)[int(q * (len(a) - 1))]
mid = [v.co for v in bm.verts if abs(v.co.x) < 2.2]
yc = (pc([c.y for c in mid], 0.05) + pc([c.y for c in mid], 0.95)) / 2
zc = (pc([c.z for c in mid], 0.01) + pc([c.z for c in mid], 0.90)) / 2
rad = lambda c: math.hypot(c.y - yc, c.z - zc)
RT = pc([rad(c) for c in mid], 0.5)
print('TRUNK centre', round(yc, 3), round(zc, 3), 'R', round(RT, 3))

# сучки: связные куски, выступающие за ствол, укорачиваются и сужаются вдоль ствола
knot = {v for v in bm.verts if rad(v.co) > RT * 1.18 and abs(v.co.x) < 2.2}
seen, knotv = set(), set()
for v0 in sorted(knot, key=lambda v: v.index):
    if v0 in seen:
        continue
    seen.add(v0)
    stack, grp = [v0], []
    while stack:
        v = stack.pop()
        grp.append(v)
        for e in v.link_edges:
            w = e.other_vert(v)
            if w in knot and w not in seen:
                seen.add(w)
                stack.append(w)
    top = max(rad(v.co) for v in grp)
    print('KNOT verts', len(grp), 'x %.2f %.2f' % (min(v.co.x for v in grp), max(v.co.x for v in grp)), 'top/R', round(top / RT, 2))
    if top > RT * 1.3 and max(v.co.x for v in grp) - min(v.co.x for v in grp) < 0.6:    # сучок, а не бугор коры или мха
        knotv.update(grp)
        xc = sum(v.co.x for v in grp) / len(grp)
        for v in grp:
            v.co.x = xc + (v.co.x - xc) * KNOTX
for v in bm.verts:
    c = v.co
    r = rad(c)
    if r < 1e-6:
        continue
    r1 = RT * 1.18 + (r - RT * 1.18) * KNOT if v in knotv else r      # кору и мох не плющим
    s = r1 / r * (D / 2) / RT
    c.y, c.z = (c.y - yc) * s, (c.z - zc) * s + D / 2
low = min(v.co.z for v in bm.verts)
for v in bm.verts:
    v.co.z -= low

# открытые края: от каждого — стенка внутрь, до оси ствола (снаружи не видна, сквозь щель виден не просвет, а кора).
# Крышки holes_fill здесь не годятся: большие кривые контуры давали клинья поверх мха и коры.
uv = bm.loops.layers.uv.active
axis_z = D / 2 - low
before = [e for e in bm.edges if e.is_boundary]
inner = {}
def on_axis(v):
    if v not in inner:
        inner[v] = bm.verts.new((v.co.x, 0.0, axis_z))
    return inner[v]
for e in before:
    l = e.link_loops[0]
    a, b = l.vert, l.link_loop_next.vert
    ua, ub = l[uv].uv.copy(), l.link_loop_next[uv].uv.copy()
    f = bm.faces.new((b, a, on_axis(a), on_axis(b)))
    f.material_index = l.face.material_index
    for lp, t in zip(f.loops, (ub, ua, ua, ub)):
        lp[uv].uv = t
    f.smooth = False
bm.normal_update()
bmesh.ops.triangulate(bm, faces=bm.faces[:])
print('OPEN edges', len(before), 'closed by inner walls', 'TRIS', len(bm.faces))
bm.to_mesh(ob.data)
bm.free()
ob.data.update()

# точки удара на передней грани (−Y): 1,6 и 3,4 м от левого конца, высота 0,35 м
xs = [v.co.x for v in ob.data.vertices]
x0, hi = min(xs), max(v.co.z for v in ob.data.vertices)
def empty(name, loc):
    e = bpy.data.objects.get(name) or bpy.data.objects.new(name, None)
    if e.name not in bpy.context.scene.collection.all_objects:
        bpy.context.scene.collection.objects.link(e)
    e.parent = root
    e.matrix_parent_inverse.identity()
    e.location = loc


empty('hit', (0.0, 0.0, D / 2))
empty('hit_l', (x0 + 1.6, -D / 2, 0.35))
empty('hit_r', (x0 + 3.4, -D / 2, 0.35))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')
print('EXPORTED', OUT, 'SIZE', [round(max(v.co[i] for v in ob.data.vertices) - min(v.co[i] for v in ob.data.vertices), 3) for i in range(3)])

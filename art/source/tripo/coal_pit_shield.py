"""Угольная яма: правый щит стоял на правом переднем углу. Перенос щита рвёт сетку (под ним нет камней), поэтому
правая сторона (y > 0, перед модели +x) заменена зеркальной копией левой: там щит стоит за левой отдушиной, угол свободен.
Задняя часть (x < XKEEP) родная — там два задних щита. Просьба сессии «Промпт для 3D турнтейбла станции», 2026-12-09.
art/source/lib/brun.sh art/source/tripo/coal_pit_shield.py [XKEEP]"""
import bpy, bmesh, sys
G = '/Users/maxtall/Farm/art/concept/tripo/coal_pit/coal_pit.glb'
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
XKEEP = float(a[0]) if a else -0.55   # задние щиты доходят до x −0,74: разрез правее них
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=G)
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]; mw = o.matrix_world.copy()
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw); uv = bm.loops.layers.uv.active
# разрез по y = 0 (только перед XKEEP) и по x = XKEEP (только справа)
g = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, 0), plane_no=(0, 1, 0), dist=1e-5)
g = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=g, plane_co=(XKEEP, 0, 0), plane_no=(1, 0, 0), dist=1e-5)
c = lambda f: f.calc_center_median()
right = [f for f in bm.faces if c(f).y > 0 and c(f).x > XKEEP]
left = [f for f in bm.faces if c(f).y < 0 and c(f).x > XKEEP]
bmesh.ops.delete(bm, geom=right, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
vmap = {}
for f in left:
    for v in f.verts:
        if v not in vmap:
            vmap[v] = bm.verts.new((v.co.x, -v.co.y, v.co.z))
made = 0
for f in left:
    try:
        nf = bm.faces.new([vmap[v] for v in reversed(f.verts)], f)
    except ValueError:
        continue
    for l, ol in zip(nf.loops, reversed(f.loops)):
        l[uv].uv = ol[uv].uv.copy()
    made += 1
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0008)
# шов на x = XKEEP (y > 0): родная задняя часть и зеркальная копия режутся одной плоскостью, но вершины разреза
# не совпадают (купол несимметричен) — сшить открытые края вдоль шва
seam = [v for v in bm.verts if abs(v.co.x - XKEEP) < 0.004 and v.co.y > -0.01 and any(len(e.link_faces) == 1 for e in v.link_edges)]
bmesh.ops.remove_doubles(bm, verts=seam, dist=0.045)
print('SEAM verts', len(seam), 'open left', sum(1 for v in bm.verts if abs(v.co.x - XKEEP) < 0.004 and v.co.y > -0.01 and any(len(e.link_faces) == 1 for e in v.link_edges)))
print('MIRROR right', len(right), 'left', len(left), 'made', made, 'tris', sum(len(f.verts) - 2 for f in bm.faces))
bm.transform(mw.inverted()); bm.to_mesh(o.data); bm.free()
bpy.ops.export_scene.gltf(filepath=G, export_format='GLB', export_yup=True, export_image_format='AUTO')

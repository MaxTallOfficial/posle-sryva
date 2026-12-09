"""Плавильня 3: правки после Tripo (просьба из сессии «Промпт для 3D турнтейбла станции», 2026-12-09).
1. Загиб рельсов кончается снаружи края котла: всё, что ближе R_CUT к оси котла выше крышки, срезается, срез закрывается.
2. Газоотвод разъёмный: разрез по фланцу у трубы (плоскость x = DUCT_X), обе стороны закрыты.
art/source/lib/brun.sh art/source/tripo/smelter3_fix.py"""
import bpy, bmesh, math
from mathutils import Vector

F = '/Users/maxtall/Farm/art/concept/tripo/smelter_3/smelter_3.glb'
C = Vector((0.0, 0.66))          # ось котла (по фланцу крышки: x −1,07…1,08, y −0,47…1,78)
R_CUT = 1.10 + 0.15              # край крышки + зазор 15 см
DUCT_X = -1.18                   # плоскость фланца у трубы

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=F)
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]
mw = o.matrix_world.copy(); inv = mw.inverted()
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw)
uv = bm.loops.layers.uv.active


def cap(edges):
    """Закрыть каждую замкнутую петлю этих рёбер веером от центра; UV — от соседней старой грани."""
    left = set(edges); made = 0
    while left:
        e = left.pop(); loop = [e.verts[0], e.verts[1]]
        while True:
            nxt = [x for x in loop[-1].link_edges if x in left]
            if not nxt: break
            left.discard(nxt[0]); w = nxt[0].other_vert(loop[-1])
            if w is loop[0]: break
            loop.append(w)
        if len(loop) < 3 or loop[0] not in [x.other_vert(loop[-1]) for x in loop[-1].link_edges]: continue
        c = bm.verts.new(sum((v.co for v in loop), Vector()) / len(loop))
        for i in range(len(loop)):
            a, b = loop[i], loop[(i + 1) % len(loop)]
            try: f = bm.faces.new((b, a, c))
            except ValueError: continue
            made += 1
            for l in f.loops:
                src = l.vert if l.vert is not c else a
                old = [x for x in src.link_loops if x.face is not f]
                if old: l[uv].uv = old[0][uv].uv.copy()
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if c in f.verts]) if made else None
    return made


# 1. рельсы: конец загиба (вершины рельсов ближе R_CUT к оси) прижат к цилиндру R_CUT — торец ровно в 15 см от края.
# Зажим тяги электрода на крышке (y > 0.2) и сама крышка (r < 1.11) не трогаются.
n = 0
for v in bm.verts:
    d = v.co.xy - C
    if v.co.x > 0.85 and v.co.y < 0.2 and v.co.z > 2.36 and 1.11 < d.length < R_CUT:
        v.co.xy = C + d.normalized() * R_CUT; n += 1
print('RAIL moved', n)

# 2. газоотвод
reg = [f for f in bm.faces if all(-1.45 < v.co.x < -0.9 and 0.45 < v.co.y < 1.35 and 2.3 < v.co.z < 3.0 for v in f.verts)]
geom = list({v for f in reg for v in f.verts}) + list({e for f in reg for e in f.edges}) + reg
r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(DUCT_X, 0, 0), plane_no=(1, 0, 0), dist=1e-5)
cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
bmesh.ops.split_edges(bm, edges=cut)
bnd = [e for e in bm.edges if e.is_boundary and all(abs(v.co.x - DUCT_X) < 1e-4 and 0.45 < v.co.y < 1.35 and 2.3 < v.co.z < 3.0 for v in e.verts)]
print('DUCT cut edges', len(cut), 'caps', cap(bnd))

bm.transform(inv); bm.to_mesh(o.data); bm.free()
print('TRIS', sum(len(p.vertices) - 2 for p in o.data.polygons))
bpy.ops.export_scene.gltf(filepath=F, export_format='GLB', export_yup=True, export_image_format='AUTO')

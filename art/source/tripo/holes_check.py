"""Проверка модели на просвет: открытые края, односторонние материалы, перевёрнутые грани, мелкие осколки.

brun.sh holes_check.py A.glb [B.glb …] → строка на модель: HOLES id tris=… open_edges=… loops=… big_loops=… single_sided=… flipped=… specks=…
- open_edges — рёбра с одной гранью (дыры и обрезы); loops — их петли; big_loops — петли длиннее 0,15 м (видимые дыры);
- single_sided — материалы с отсечением задних граней (сквозь тонкую оболочку и перевёрнутую грань виден фон);
- flipped — доля граней, у которых нормаль смотрит внутрь (луч из центра грани по нормали упирается в свою же сетку чаще, чем наружу);
- specks — острова меньше 12 граней.
"""
import bpy, bmesh, sys, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

for path in sys.argv[sys.argv.index('--') + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
    bm = bmesh.new(); single = set(); tris = 0
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world)
        me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); bm.from_mesh(me)
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
        for m in o.data.materials:
            if m and m.use_backface_culling: single.add(m.name[:24])
    bm.edges.ensure_lookup_table()
    open_e = [e for e in bm.edges if len(e.link_faces) == 1]
    # петли открытых краёв
    seen = set(); loops = []
    for e in open_e:
        if e in seen: continue
        st = [e]; seen.add(e); L = 0.0
        while st:
            x = st.pop(); L += x.calc_length()
            for v in x.verts:
                for e2 in v.link_edges:
                    if e2 not in seen and len(e2.link_faces) == 1: seen.add(e2); st.append(e2)
        loops.append(L)
    # перевёрнутые грани: луч наружу по нормали должен уйти в пустоту или в чужую оболочку
    bm.faces.ensure_lookup_table(); tree = BVHTree.FromBMesh(bm)
    import random; random.seed(1)
    fs = random.sample(list(bm.faces), min(3000, len(bm.faces)))
    inside = 0; tested = 0
    for f in fs:
        c = f.calc_center_median(); n = f.normal
        if n.length < 0.5: continue
        tested += 1
        hits_out = 0
        for d in (n, (n + Vector((0.3, 0.2, 0.1))).normalized(), (n + Vector((-0.2, 0.3, -0.1))).normalized()):
            p = c + n * 1e-4; k = 0
            for _ in range(20):
                h = tree.ray_cast(p, d, 50)
                if h[0] is None: break
                k += 1; p = h[0] + d * 1e-4
            hits_out += k % 2
        if hits_out >= 2: inside += 1
    # острова
    seenv = set(); specks = 0
    for f in bm.faces:
        if f in seenv: continue
        st = [f]; seenv.add(f); n = 0
        while st:
            x = st.pop(); n += 1
            for e in x.edges:
                for g in e.link_faces:
                    if g not in seenv: seenv.add(g); st.append(g)
        if n < 12: specks += 1
    big = sorted((round(l, 2) for l in loops if l > 0.15), reverse=True)
    print(f'HOLES {os.path.basename(os.path.dirname(path))}/{os.path.basename(path)} tris={tris} open_edges={len(open_e)} loops={len(loops)} '
          f'big_loops={len(big)} {big[:8]} single_sided={sorted(single)} flipped={inside}/{tested} specks={specks}')
    bm.free()

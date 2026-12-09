"""Плавильня 2: мерцание текстуры на обвязке (вопрос пользователя 2026-12-09 «у шнура сверху дрожит текстура при вращении»).
art/source/lib/brun.sh art/source/tripo/smelter2_flat.py ВХОД ВЫХОД
Tripo оставил плоские кольца нулевой толщины на поясах печи (z 0,7…3,0), часть — двойные в одной плоскости:
две грани в одном месте дают мерцание (z-fighting). Верх верхней медной трубы (плоское кольцо, z 1,190) лежит в 3 мм от низа пояса над ней
(плоское кольцо 48 вершин, z 1,193): две грани почти в одной плоскости мерцают. Низ пояса закрыт трубой — он удаляется."""
import bpy, bmesh, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]; M = o.matrix_world
bm = bmesh.new(); bm.from_mesh(o.data); seen = set(); kill = []
for v in bm.verts:
    if v in seen: continue
    st = [v]; isl = []; seen.add(v)
    while st:
        x = st.pop(); isl.append(x)
        for e in x.link_edges:
            w = e.other_vert(x)
            if w not in seen: seen.add(w); st.append(w)
    zs = [(M @ x.co).z for x in isl]
    if len(isl) == 48 and max(zs) - min(zs) < 0.005 and 1.192 < min(zs) < 1.196:
        kill += isl; print('FLAT z %.3f n %d' % (min(zs), len(isl)))
bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

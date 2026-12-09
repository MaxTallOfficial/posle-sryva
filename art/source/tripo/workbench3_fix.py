"""Верстак 3: правки по замечанию пользователя 2026-12-09 («убрать лишние торчащие куски стены слева и справа от стола (металлические)
и продлить стол до стены внутри, а то там пустота под навесом»). art/source/lib/brun.sh art/source/tripo/workbench3_fix.py ВХОД ВЫХОД
- слева и справа перед стойками стенок (y ≈ −0,15) Tripo добавил вторые стойки (y ≈ −0,65) и косые связи между ними; на картинке
  стойки только по концам стенок — куски сетки целиком снаружи стола по x (левее −1,2, правее 1,315) с центром впереди стоек (y < −0,30), узкие (не крыша), удалены;
- столешница (плита z 0,743…0,75, x −0,53…1,31, y −0,77…0) дотянута задним краем до стены (y 0,745); столешница опирается на стену."""
import bpy, bmesh, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]; M = ob.matrix_world; Mi = M.inverted()
bm = bmesh.new(); bm.from_mesh(ob.data)
def cen(f): return M @ f.calc_center_median()
# куски сетки (до сварки) целиком: кусок лишний, если весь снаружи стола по x и его центр впереди стоек стенок, ниже крыши;
# по граням нельзя — справа нога стола стоит вплотную к стойке, и срез по граням вскрывал её подставку
bm.faces.ensure_lookup_table(); seen = set(); kill = []
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; seen.add(f.index); fs = []
    while st:
        x = st.pop(); fs.append(x)
        for e in x.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); st.append(g)
    ps = [M @ v.co for g in fs for v in g.verts]; xs = [p.x for p in ps]
    cy = sum(p.y for p in ps) / len(ps); zt = max(p.z for p in ps)
    zs = [p.z for p in ps]; tall = max(zs) - min(zs) > 1.0   # высокий лист стойки: справа его внутренняя грань на 1,31, вровень с краем стола
    if (max(xs) < -1.2 or min(xs) > 1.315 or (tall and min(xs) > 1.30 and max(zs) < 2.26)) and cy < -0.30 and max(xs) - min(xs) < 0.4: kill += fs   # узкий кусок, не крыша
bmesh.ops.delete(bm, geom=kill, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
print('side pieces removed', len(kill))
WALL = 0.745; n = 0
for v in bm.verts:
    w = M @ v.co
    if -0.56 < w.x < 1.34 and abs(w.y) < 0.02 and 0.735 < w.z < 0.755:
        v.co = Mi @ Vector((w.x, WALL + (w.y - 0.0), w.z)); n += 1
print('top back edge verts moved', n)
bm.to_mesh(ob.data); ob.data.update()
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

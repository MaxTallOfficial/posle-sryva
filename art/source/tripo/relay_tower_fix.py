"""Ретранслятор (relay_tower): маяк — отдельный узел beacon; на двух задних гранях мачты достроены X-раскосы.

Что было не так (2026-12-10, сразу после Tripo и finish.py; сетка без дыр — после слияния вершин швов UV ни одного
открытого края, ноги и раскосы целые по всей высоте, обрывов нет):
- по записи X-раскосы на всех трёх гранях, а у Tripo X только на передней грани; на двух задних гранях — одни
  горизонтальные распорки (z ≈ 3,06 / 4,60 / 6,03 / 7,47), раскосов нет;
- маяк (по записи крутится при взломе — узел beacon) — одной сеткой с мачтой.
Лишних деталей по замечанию fix_ru в модели нет: рупоров ровно два (на передних ногах на ~6 м, раструбами влево и
вправо — как в записи), прожекторов три (передний под передней антенной, два по бокам под задними), белый ящик у
подножия один — это терминал из записи (на нём экран, у него точка use), поэтому его не трогал.
Замеры (сечения по высоте): оси ног FL x = −2,092 + 0,178·z, y = −1,260 + 0,124·z; FR x = 2,227 − 0,193·z,
y = −1,224 + 0,118·z; B x = 0,040, y = 1,864 − 0,134·z. Кольцо маяка с болтами от z ≈ 11,05 (r 0,6–0,69), купол от 11,5 (r 0,46).
Что сделано:
- маяк: купол Tripo (выше z 11,42) не круглый и смещён — при вращении прыгал бы по шву с кольцом; снят, срез
  закрыт плоско (цвет с соседних вершин); купол построен заново телом вращения (24 сегмента, r 0,555, от 11,36
  внутри кольца до 12,0) — узел beacon, начало координат на оси кольца внизу купола (крутится вокруг Z);
  текстура — купол из concept.png (relay_tower_dome.png, проекция спереди);
- на гранях FR–B и B–FL по 4 пролёта X-раскосов (1,4–3,06, 3,06–4,60, 4,60–6,03, 6,03–7,47 м): брус 18 × 8 см,
  концы в осях ног, вынесен наружу на 6 см, как раскосы передней грани; текстура — сталь ноги с ржавчиной из
  concept.png (атлас relay_tower_tex.png).
Точка use — перед экраном терминала (finish.json).
brun.sh relay_tower_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
H = os.path.dirname(os.path.abspath(__file__))
CONCEPT = os.path.abspath(H + '/../../concept/tripo/relay_tower/concept.png'); TEX = H + '/relay_tower_tex.png'
LEG = {'FL': ((-2.092, 0.178), (-1.260, 0.1238)), 'FR': ((2.227, -0.1934), (-1.224, 0.1183)), 'B': ((0.040, 0.0006), (1.864, -0.134))}
L = lambda n, z: Vector((LEG[n][0][0] + LEG[n][0][1] * z, LEG[n][1][0] + LEG[n][1][1] * z, z))
ZB = 11.42                                                     # низ купола маяка над кольцом
DOME = [(11.36, 0.555), (11.48, 0.55), (11.58, 0.525), (11.68, 0.49), (11.77, 0.445), (11.85, 0.385), (11.91, 0.315), (11.96, 0.22), (11.99, 0.12), (12.0, 0.0)]
BAYS = [(1.4, 3.06), (3.06, 4.60), (4.60, 6.03), (6.03, 7.47)]

# --- атлас: левая передняя нога из concept.png (800-px разметка), выпрямлена в полосу
bpy.ops.wm.read_factory_settings(use_empty=True)
ci = bpy.data.images.load(CONCEPT); Wc, Hc = ci.size; cpx = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, Wc, 4)[::-1]
k = Wc / 800; out = np.zeros((512, 64, 4), np.float32)
for r in range(512):                         # нога идёт наклонно: от (316,440) до (281,690)
    t = r / 511; cx_ = (316 + (281 - 316) * t) * k; cy_ = (440 + (690 - 440) * t) * k
    xs = (cx_ + np.linspace(-11, -2, 64) * k).astype(int); out[r] = cpx[int(cy_), xs]
out[..., :3] *= 1.0; out[..., 3] = 1
ti = bpy.data.images.new('relay_tower_tex', 64, 512); ti.pixels[:] = out[::-1].ravel(); ti.filepath_raw = TEX; ti.file_format = 'PNG'; ti.save()

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['relay_tower']; body = bpy.data.objects['Body']; orig = body.data.materials[0]
steel = bpy.data.materials.new('relay_steel'); steel.use_backface_culling = False
b = [n for n in steel.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
t = steel.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX)
steel.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.7; b.inputs['Metallic'].default_value = 0.0

bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)
# купол маяка из concept.png: x 372–430, y 8–48 (800-px разметка) → relay_tower_dome.png
ci = bpy.data.images.load(CONCEPT); Wc, Hc = ci.size; cpx = np.array(ci.pixels[:], dtype=np.float32).reshape(Hc, Wc, 4)[::-1]
k = Wc / 800; cr = cpx[int(8 * k):int(48 * k), int(372 * k):int(430 * k)]
ys = np.linspace(0, cr.shape[0] - 1, 128).astype(int); xs = np.linspace(0, cr.shape[1] - 1, 128).astype(int)
di = bpy.data.images.new('relay_tower_dome', 128, 128); di.pixels[:] = cr[ys][:, xs][::-1].ravel()
di.filepath_raw = H + '/relay_tower_dome.png'; di.file_format = 'PNG'; di.save()
red = bpy.data.materials.new('beacon_glass'); red.use_backface_culling = False
rb = [n for n in red.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
rt_ = red.node_tree.nodes.new('ShaderNodeTexImage'); rt_.image = di
red.node_tree.links.new(rt_.outputs['Color'], rb.inputs['Base Color']); rb.inputs['Roughness'].default_value = 0.3
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
uvl = bm.loops.layers.uv.active

# --- маяк
near = lambda c: (Vector((c.x, c.y)) - Vector((0.04, -0.05))).length < 0.75 and c.z > ZB - 0.25
g = [f for f in bm.faces if near(f.calc_center_median())]
ed = {e for f in g for e in f.edges}; vs = {v for e in ed for v in e.verts}
bmesh.ops.bisect_plane(bm, geom=list(vs) + list(ed) + g, dist=1e-5, plane_co=(0, 0, ZB), plane_no=(0, 0, 1))
top = [f for f in bm.faces if near(f.calc_center_median()) and f.calc_center_median().z > ZB]
bm.faces.index_update(); keep = {f.index for f in top}
D = bm.copy(); D.faces.ensure_lookup_table()
bmesh.ops.delete(D, geom=[f for f in D.faces if f.index not in keep], context='FACES')
bmesh.ops.delete(D, geom=[v for v in D.verts if not v.link_faces], context='VERTS')
bmesh.ops.delete(bm, geom=top, context='FACES')
P = [v.co for v in D.verts if v.co.z < ZB + 0.05]; BC = Vector(((min(p.x for p in P) + max(p.x for p in P)) / 2, (min(p.y for p in P) + max(p.y for p in P)) / 2, DOME[0][0]))
print('BEACON centre', [round(x, 3) for x in BC])
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')


def loops_of(B):
    open_e = {e for e in B.edges if len(e.link_faces) == 1}; outl = []
    while open_e:
        e = open_e.pop(); f = e.link_faces[0]
        lp = [l for l in f.loops if l.edge == e][0]; start, cur = lp.vert, lp.link_loop_next.vert; ring = [start]
        while cur is not start:
            ring.append(cur)
            nx = [x for x in cur.link_edges if x in open_e]
            if not nx: break
            x = nx[0]; open_e.discard(x); cur = x.other_vert(cur)
        outl.append(ring)
    return outl


def cap_all(B, lay):
    n = 0
    for r in loops_of(B):
        if len(r) < 3: continue
        f = B.faces.new(r); n += 1
        for l in f.loops:
            nb = [x for x in l.vert.link_loops if x.face is not f]
            if nb: l[lay].uv = nb[0][lay].uv
        bmesh.ops.triangulate(B, faces=[f], quad_method='BEAUTY', ngon_method='BEAUTY')
    return n


print('CAPS body', cap_all(bm, uvl)); D.free()
# купол заново телом вращения вокруг центра кольца: Tripo-купол не круглый, при вращении маяка прыгал бы по шву
SEG = 24; DB = bmesh.new(); duv = DB.loops.layers.uv.new('UVMap')
RG = [[DB.verts.new((BC.x + r * math.cos(2 * math.pi * i / SEG), BC.y + r * math.sin(2 * math.pi * i / SEG), z)) for i in range(SEG)] if r > 0
      else [DB.verts.new((BC.x, BC.y, z))] for z, r in DOME]
def duv_of(v):     # проекция спереди на вырезку купола из concept.png
    return (0.5 + 0.48 * (v.co.x - BC.x) / 0.555, 0.02 + 0.96 * (v.co.z - DOME[0][0]) / (DOME[-1][0] - DOME[0][0]))
for a_, b_ in zip(RG, RG[1:]):
    for i in range(SEG):
        j = (i + 1) % SEG
        q = (a_[i], a_[j], b_[j], b_[i]) if len(b_) > 1 else (a_[i], a_[j], b_[0])
        f = DB.faces.new(q); f.smooth = True
        for l in f.loops: l[duv].uv = duv_of(l.vert)
f = DB.faces.new(RG[0][::-1])
for l in f.loops: l[duv].uv = duv_of(l.vert)
bmesh.ops.recalc_face_normals(DB, faces=DB.faces)
D = DB

# --- X-раскосы задних граней
cen = lambda z: (L('FL', z) + L('FR', z) + L('B', z)) / 3
new = []


def beam(p, q, out_n):
    d = (q - p).normalized(); w = out_n.cross(d).normalized()          # w — в плоскости грани поперёк бруса
    p = p + out_n * 0.06; q = q + out_n * 0.06
    c = [(sw * 0.09, sn * 0.04) for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    A = [bm.verts.new(p + w * a_ + out_n * b_) for a_, b_ in c]; B_ = [bm.verts.new(q + w * a_ + out_n * b_) for a_, b_ in c]
    ln = (q - p).length
    for i in range(4):
        j = (i + 1) % 4; f = bm.faces.new((A[i], A[j], B_[j], B_[i])); f.material_index = 1; new.append(f)
        for l, (u, v) in zip(f.loops, ((0.1 + 0.2 * i, 0), (0.3 + 0.2 * i, 0), (0.3 + 0.2 * i, ln / 4), (0.1 + 0.2 * i, ln / 4))):
            l[uvl].uv = (u, v)
    for R in (A[::-1], B_):
        f = bm.faces.new(R); f.material_index = 1; new.append(f)
        for l, (u, v) in zip(f.loops, ((0.4, 0.4), (0.6, 0.4), (0.6, 0.45), (0.4, 0.45))): l[uvl].uv = (u, v)


for A_, B_n in (('FR', 'B'), ('B', 'FL')):
    for z0, z1 in BAYS:
        zm = (z0 + z1) / 2; m = (L(A_, zm) + L(B_n, zm)) / 2; d = L(B_n, zm) - L(A_, zm)
        n = Vector((d.y, -d.x, 0)).normalized()
        if n.dot(m - cen(zm)) < 0: n = -n
        beam(L(A_, z0), L(B_n, z1), n); beam(L(B_n, z0), L(A_, z1), n)
bmesh.ops.recalc_face_normals(bm, faces=new)
print('BEAMS', len(new) // 6)

bm.transform(body.matrix_world.inverted()); bm.to_mesh(body.data); bm.free(); body.data.materials.append(steel)
bmesh.ops.translate(D, vec=-BC, verts=D.verts)
me = bpy.data.meshes.new('beacon'); D.to_mesh(me); D.free(); me.materials.append(red)
o = bpy.data.objects.new('beacon', me); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = BC

for m in bpy.data.materials: m.use_backface_culling = False
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print('TRIS', {o.name: tri(o) for o in bpy.data.objects if o.type == 'MESH'}, sum(tri(o) for o in bpy.data.objects if o.type == 'MESH'))
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')

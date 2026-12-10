"""Тайник (loot_stash): доска с камнем — отдельный узел board, крышка бидона — отдельный узел lid, горло полое.

Что было не так (2026-12-10, сразу после Tripo): доска с камнем висела над бидоном с просветом ~3 см (виден насквозь
спереди и сбоку); бидон, доска и камень — одна сетка, крышки как детали нет, горло сплошное — открыть тайник нечем.
Что сделано:
- сетка Tripo разделена по высоте: всё ниже 0,218 м — бидон (Body), выше — доска с камнем (узел board, камень едет
  вместе с доской, как в записи);
- верх горла Tripo (обод и глухая крышка выше 0,176 м) снят; горло построено заново: наружная стенка чуть шире старой (горло Tripo: стенка 0,09–0,17 м)
  (рваный срез Tripo спрятан внутри), плоский обод, внутренняя стенка вниз до 0,06 м и тёмное дно — открытый тайник
  смотрит в тёмную пустоту;
- крышка (узел lid) заново: диск чуть шире горла с бортиком, начало координат в центре низа крышки — снимается вверх;
- доска с камнем опущена на крышку и на 8 мм «села» в неё (низ доски неровный — без этого сбоку щёлка), начало координат узла board — центр низа доски;
- новые детали в текстуре ржавой жести, вырезанной из concept.png (loot_stash_tex.png: слева жесть, справа она же
  затемнённая — внутренность горла).
Точки use и loot остаются как в finish.json.
brun.sh loot_stash_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, math, os
from mathutils import Vector
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
H = os.path.dirname(os.path.abspath(__file__))
CONCEPT = os.path.abspath(H + '/../../concept/tripo/loot_stash/concept.png'); TEX = H + '/loot_stash_tex.png'
ZCAN, ZCUT, SEG = 0.218, 0.176, 20

# --- атлас: жесть с плеча бидона в concept.png (1254 px), справа — она же ×0.22 (numpy: PIL в Blender нет)
bpy.ops.wm.read_factory_settings(use_empty=True)
ci = bpy.data.images.load(CONCEPT); W, Hh = ci.size; px = np.array(ci.pixels[:], dtype=np.float32).reshape(Hh, W, 4)[::-1]
k = W / 900; crop = px[int(615 * k):int(668 * k), int(240 * k):int(600 * k)]
ys = np.linspace(0, crop.shape[0] - 1, 64).astype(int); xs = np.linspace(0, crop.shape[1] - 1, 256).astype(int)
crop = crop[ys][:, xs]; dark = crop.copy(); dark[..., :3] *= 0.22
at = np.concatenate([crop, dark], axis=1)[::-1]; ti = bpy.data.images.new('loot_stash_tex', 512, 64)
ti.pixels[:] = at.ravel(); ti.filepath_raw = TEX; ti.file_format = 'PNG'; ti.save()

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['loot_stash']; body = bpy.data.objects['Body']
bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)

# --- доска с камнем → отдельная сетка
up = [f for f in bm.faces if f.calc_center_median().z >= ZCAN]
bb = bm.copy()
bmesh.ops.delete(bb, geom=[f for f in bb.faces if f.calc_center_median().z < ZCAN], context='FACES')
bmesh.ops.delete(bm, geom=up, context='FACES')
# горло: радиус и центр по стенке 0,10–0,165 м
nv = [v for v in bm.verts if 0.165 < v.co.z < ZCUT]
cx = (min(v.co.x for v in nv) + max(v.co.x for v in nv)) / 2; cy = (min(v.co.y for v in nv) + max(v.co.y for v in nv)) / 2
rn = sorted((Vector((v.co.x - cx, v.co.y - cy)).length for v in nv))[int(len(nv) * 0.9)]
print('NECK', round(cx, 3), round(cy, 3), round(rn, 3))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v.co.z for v in f.verts) > ZCUT], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

def ring(B, r, z):
    return [B.verts.new((cx + r * math.cos(2 * math.pi * i / SEG), cy + r * math.sin(2 * math.pi * i / SEG), z)) for i in range(SEG)]

def band(B, uv, r1, z1, r2, z2, u0, v0, v1, mi=1):
    """полоса между двумя кольцами; u0 — левая (0) или тёмная (0.5) половина атласа"""
    A, C = ring(B, r1, z1), ring(B, r2, z2)
    for i in range(SEG):
        j = (i + 1) % SEG; f = B.faces.new((A[i], A[j], C[j], C[i])); f.material_index = mi; f.smooth = abs(z1 - z2) > 0.01
        for l, (uu, vv) in zip(f.loops, ((i, v0), (i + 1, v0), (i + 1, v1), (i, v1))):
            l[uv].uv = (u0 + 0.48 * uu / SEG + 0.01, vv)
    return A, C

def cap(B, uv, r, z, u0, mi=1, flip=False):
    vs = ring(B, r, z); f = B.faces.new(list(reversed(vs)) if flip else vs); f.material_index = mi
    for l in f.loops:
        p = l.vert.co; l[uv].uv = (u0 + 0.25 + 0.2 * (p.x - cx) / r, 0.5 + 0.45 * (p.y - cy) / r)

# --- горло заново (материал 1 — жесть)
uvb = bm.loops.layers.uv.active
ro, ri = rn + 0.006, rn - 0.016
band(bm, uvb, ro, ZCUT - 0.03, ro, 0.185, 0.0, 0.1, 0.9)      # наружная стенка
band(bm, uvb, ro, 0.185, ri, 0.185, 0.0, 0.05, 0.2)           # обод
band(bm, uvb, ri, 0.185, ri, 0.06, 0.5, 0.9, 0.1)             # внутренняя стенка, тёмная
cap(bm, uvb, ri, 0.06, 0.5)                                    # тёмное дно

# --- крышка
lb = bmesh.new(); uvl = lb.loops.layers.uv.new('UVMap')
rl = ro + 0.012; z0, z1 = 0.185, 0.21
band(lb, uvl, rl, z0, rl, z1 - 0.006, 0.0, 0.1, 0.6, 0)
band(lb, uvl, rl, z1 - 0.006, rl - 0.01, z1, 0.0, 0.6, 0.8, 0)
cap(lb, uvl, rl - 0.01, z1, 0.0, 0)
cap(lb, uvl, rl, z0, 0.0, 0, flip=True)
bmesh.ops.recalc_face_normals(lb, faces=lb.faces)

# --- доска опускается на крышку
under = [v.co.z for v in bb.verts if Vector((v.co.x - cx, v.co.y - cy)).length < rl and v.co.z < 0.27]
dz = min(under) - z1 + 0.008   # доска на 8 мм «садится» на крышку: низ у неё неровный, иначе сбоку щёлка
bmesh.ops.translate(bb, vec=(0, 0, -dz), verts=bb.verts)
blo = Vector([min(v.co[i] for v in bb.verts) for i in range(3)]); bhi = Vector([max(v.co[i] for v in bb.verts) for i in range(3)])
borg = Vector(((blo.x + bhi.x) / 2, (blo.y + bhi.y) / 2, blo.z))
bmesh.ops.translate(bb, vec=-borg, verts=bb.verts)
lorg = Vector((cx, cy, z0)); bmesh.ops.translate(lb, vec=-lorg, verts=lb.verts)
print('BOARD dz', round(dz, 3), 'origin', [round(x, 3) for x in borg])

# --- материал жести
tin = bpy.data.materials.new('stash_tin'); tin.use_backface_culling = False
b = [n for n in tin.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
t = tin.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX)
tin.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.8; b.inputs['Metallic'].default_value = 0.3
orig = body.data.materials[0]

bm.transform(body.matrix_world.inverted()); bm.to_mesh(body.data); bm.free()
if len(body.data.materials) < 2: body.data.materials.append(tin)

def obj(name, B, mats, loc):
    me = bpy.data.meshes.new(name); B.to_mesh(me); B.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = loc
    return o

obj('board', bb, [orig], borg)
obj('lid', lb, [tin], lorg)
for m in bpy.data.materials: m.use_backface_culling = False
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print('TRIS', {o.name: tri(o) for o in bpy.data.objects if o.type == 'MESH'}, sum(tri(o) for o in bpy.data.objects if o.type == 'MESH'))
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')

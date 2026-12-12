"""scrap_truckcab и scrap_truckcab_s2 (приёмка 2026-12-12): задняя стенка построена заново плоской с одним малым
окном (окна в скошенных стенках закрыты), фары — тёмные круглые дыры, жалюзи капота убраны (ступень 0),
решётка пола заменена сплошным листом (s2), габарит 2,4×2,2×2,2. brun.sh scrap_truckcab_fix.py IN OUT"""
import os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from scrap_kit import *
from loot_kit import sample
from dump_kit import raster, bleed
import bmesh

body, out = load()
s2 = body.parent.name == 'scrap_truckcab_s2'
me = body.data
I = body.parent.name


def matched(ident, name, rect, tile, target, k=1.0):
    """Кусок картинки, подогнанный по средней яркости и тону под соседнюю грань модели."""
    a = concept(ident)
    h, w = a.shape[:2]
    c = a[int(rect[1] * h):int(rect[3] * h), int(rect[0] * w):int(rect[2] * w), :3]
    med = np.median(c.reshape(-1, 3), 0)
    return mat(ident, name, rect, tile, gain=np.array(target) / med * k)


side_y = 0.64 if s2 else 0.61
wall_col = sample(body, lambda c, n: abs(n.y) > 0.9 and abs(c.y) > side_y - 0.06 and -0.64 < c.x < -0.45
                  and 0.45 < c.z < 1.45)
wall = matched(I, 'rearwall', (0.667, 0.70, 0.898, 0.815) if not s2 else (0.67, 0.70, 0.85, 0.815),
               (1.25, 0.62), wall_col)
dark = flat('scrap_hole', (0.055, 0.04, 0.03))

# дырка у стойки (сырая сетка) и гребень задней стенки, выступающий из-под крыши
bm = bmesh.new()
bm.from_mesh(me)
cap(bm)
x_back = -0.832 if not s2 else -0.834
for v in bm.verts:
    if v.co.x < x_back and abs(v.co.y) < side_y and 0.29 < v.co.z < 1.52:
        v.co.x = x_back
bm.to_mesh(me)
bm.free()

# проём заднего окна в старой стенке
WY, Z0, Z1 = 0.215, 1.19, 1.43
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1)
bmesh.ops.scale(bm, vec=(0.46, 2 * WY + 0.03, Z1 - Z0 + 0.03), verts=bm.verts)
bm.transform(Matrix.Translation((-0.75, 0, (Z0 + Z1) / 2)))
cutter = obj('cutter', bm, [wall])
md = body.modifiers.new('cut', 'BOOLEAN')
md.operation, md.solver, md.object = 'DIFFERENCE', 'EXACT', cutter
bpy.context.view_layer.objects.active = body
bpy.ops.object.modifier_apply(modifier='cut')
bpy.data.objects.remove(cutter)
me = body.data

# фары: бугры заровнять, поставить тёмный круг в ободе
nose = 1.082 if s2 else 1.108
lamps = [(-0.278, 0.752), (0.303, 0.752)]
bm = bmesh.new()
bm.from_mesh(me)
for v in bm.verts:
    if v.co.x > nose - 0.09 and any((v.co.y - y) ** 2 + (v.co.z - z) ** 2 < 0.125 ** 2 for y, z in lamps):
        v.co.x = min(v.co.x, nose) if not s2 else (nose if v.co.x > nose - 0.05 else v.co.x)
bm.to_mesh(me)
bm.free()

if not s2:                                                      # жалюзи капота: заровнять и закрасить
    def hood_y(x):
        return 0.524 - 0.12 * (x - 0.30)

    bm = bmesh.new()
    bm.from_mesh(me)

    def in_louvre(v, m=0.0):
        return 0.385 - m < v.co.x < 0.80 + m and 0.615 - m < v.co.z < 0.885 + m and \
            hood_y(v.co.x) - 0.07 < abs(v.co.y) < hood_y(v.co.x) + 0.045
    def side(f):
        c = f.calc_center_median()
        return 0.34 < c.x < 0.84 and 0.55 < c.z < 0.95 and hood_y(c.x) - 0.09 < abs(c.y) < hood_y(c.x) + 0.06
    for co, no in (((0.40, 0, 0), (1, 0, 0)), ((0.79, 0, 0), (1, 0, 0)), ((0, 0, 0.63), (0, 0, 1)),
                   ((0, 0, 0.878), (0, 0, 1))):
        faces = [f for f in bm.faces if side(f)]
        geom = list({e for f in faces for e in f.edges}) + faces + list({v for f in faces for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, dist=1e-4)
    hit_v = [v for v in bm.verts if in_louvre(v)]
    for v in hit_v:
        v.co.y = math.copysign(hood_y(v.co.x), v.co.y)
    bm.to_mesh(me)
    bm.free()
    img = next(n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
    hood_col = sample(body, lambda c, n: abs(c.y) > 0.44 and abs(c.y) < 0.54 and abs(n.y) > 0.8
                      and 0.35 < c.x < 0.9 and 0.9 < c.z < 1.0)
    # перекрасить сами пиксели карты: накладной материал давал заметный прямоугольник
    ids, pos = raster(body, img.size)
    me.calc_loop_triangles()
    tri = {t.index for t in me.loop_triangles
           if all(0.398 < me.vertices[i].co.x < 0.792 and 0.628 < me.vertices[i].co.z < 0.88
                  and abs(abs(me.vertices[i].co.y) - hood_y(me.vertices[i].co.x)) < 0.03 for i in t.vertices)}
    m = bleed(np.isin(ids, list(tri)), ids >= 0)
    px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(img.size[1], img.size[0], 4)
    x, z = pos[..., 0][m], pos[..., 2][m]
    wave = 0.07 * np.sin(17 * x + 3 * z) * np.sin(13 * z - 5 * x) + 0.04 * np.sin(41 * x + 29 * z)
    old = px[m, :3]
    px[m, :3] = np.clip(np.array(hood_col) * (1 + wave[:, None]), 0, 1) * 0.88 + old.mean(0) * 0.12
    img.pixels.foreach_set(px.ravel())
    img.pack()
    print('OPEN louvre tris', len(tri), 'pixels', int(m.sum()))

parts = [body]
# задняя стенка: плоская, с малым окном посередине
back = -0.868 if s2 else -0.855
front = -0.60
half = side_y + 0.002
zb, zt = 0.235, 1.55 if s2 else 1.54
bm = bmesh.new()
outer = [(-half, zb), (half, zb), (half, zt), (-half, zt)]
inner = [(-WY, Z0), (WY, Z0), (WY, Z1), (-WY, Z1)]
ov = [[bm.verts.new((x, y, z)) for y, z in outer] for x in (back, front)]
iv = [[bm.verts.new((x, y, z)) for y, z in inner] for x in (back, front)]
for i in range(4):
    j = (i + 1) % 4
    bm.faces.new((ov[0][i], iv[0][i], iv[0][j], ov[0][j]))
    bm.faces.new((ov[1][i], ov[1][j], iv[1][j], iv[1][i]))
    bm.faces.new((ov[0][i], ov[0][j], ov[1][j], ov[1][i]))
    bm.faces.new((iv[0][i], iv[1][i], iv[1][j], iv[0][j]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
edges = [e for e in bm.edges if e.calc_face_angle(0) > 1.0]
bmesh.ops.bevel(bm, geom=edges, offset=0.014, offset_type='OFFSET', segments=1, profile=0.5, affect='EDGES',
                clamp_overlap=True)
bm.normal_update()
box_uv(bm, bm.faces, wall['tile'], long=1, shift=(0.1, 0.2))
parts.append(obj('rear_wall', bm, [wall]))
trim = matched(I, 'trim', (0.667, 0.70, 0.898, 0.815) if not s2 else (0.67, 0.70, 0.85, 0.815), (1.25, 0.62),
               wall_col, 0.78)
parts.append(box('sill', (0.03, 2 * half + 0.006, 0.085), (back, 0, zb + 0.05), trim, bevel=0, long=1))

for y, z in lamps:
    parts.append(tube('lamp_rim', (nose - 0.02, y, z), (nose + 0.024, y, z), 0.108, trim, wall=0.028, n=8,
                      inside=dark))
    parts.append(tube('lamp_hole', (nose - 0.02, y, z), (nose + 0.006, y, z), 0.083, dark, wall=0, n=8))

if s2:                                                          # сплошной пол вместо решётки
    floor_col = sample(body, lambda c, n: n.z > 0.9 and -0.6 < c.x < 0.3 and abs(c.y) < 0.45 and 0.25 < c.z < 0.34)
    floor = matched('scrap_car_s4', 'floor_tc', (0.285, 0.21, 0.36, 0.252), (0.7, 0.45), floor_col, 1.1)
    parts.append(box('floor', (1.08, 1.17, 0.055), (-0.14, 0, 0.318), floor, bevel=0, long=0))

if not s2:                                                      # у s2 полигонов хватает и так
    dm = bmesh.new()                                               # плоские участки (после вдавливания и заливки) — без лишних граней
    dm.from_mesh(body.data)
    bmesh.ops.dissolve_limit(dm, angle_limit=math.radians(3.5), verts=dm.verts, edges=dm.edges, delimit={'UV', 'MATERIAL', 'SHARP'})
    bmesh.ops.triangulate(dm, faces=dm.faces)
    bmesh.ops.delete(dm, geom=[f for f in dm.faces if any(len(e.link_faces) == 1 for e in f.edges)
                            and any(len(e.link_faces) > 2 for e in f.edges)], context='FACES_ONLY')   # лепесток после растворения
    dm.to_mesh(body.data)
    dm.free()
o = assemble(parts, smooth=body)
print('OPEN', open_edges(o))
bpy.context.view_layer.update()
co = coords(o)
dy, dz = co[:, 1].max() - co[:, 1].min(), co[:, 2].max() - co[:, 2].min()
k = Matrix.Diagonal((1, 2.2 / dy, 2.2 / dz, 1))
o.data.transform(k)
point('hit', (-0.1, -side_y * 2.2 / dy - 0.01, 1.0))
export(out)

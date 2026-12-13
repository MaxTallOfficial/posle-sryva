"""Детектор, тир 1: на тыле диска зеркальная копия катушки — срезана, тыл закрыт гладкой железной крышкой
(фактура с картинки). Провод остаётся по передней стороне стебля: там он приходит в переднюю катушку.
art/source/lib/brun.sh art/source/tripo/att_detector_1_fix.py
Значок: вещь в инвентаре кладётся тылом вверх, поэтому скрипт пишет во временную папку копию, повёрнутую на 180°:
art/source/lib/brun.sh art/source/lib/icon_render.py "$TMPDIR/att_detector_1.glb" out=art/export/icons"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *
from batch1_kit import Tex, fixn
from fix_kit import uvr

CZ, R = 0.631, 0.238

root, body, bm, mat = start('att_detector_1')
ring = lambda c: math.hypot(c.x, c.z - CZ) < 0.236 and c.y > 0.012
gone = [f for f in bm.faces if ring(f.calc_center_median())]
print('COIL faces', len(gone))
bmesh.ops.delete(bm, geom=gone, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

tx = Tex('att_detector_1')
tx.img('iron', 256, 256, [(520, 290), (720, 290), (720, 480), (520, 480)], k=1.2)
m2, Rm = tx.build(rough=0.6, width=256)
body.data.materials.append(m2)

lid = bmesh.new()
lay = lid.loops.layers.uv.new('UVMap')
N = 32
#         радиус    глубина y
RINGS = [(R, 0.002), (R, 0.040), (R - 0.012, 0.049), (0.055, 0.050), (0.045, 0.058), (0.0, 0.058)]
V_ = []
for r, y in RINGS:
    if r == 0:
        V_.append([lid.verts.new((0, y, CZ))])
    else:
        V_.append([lid.verts.new((r * math.cos(2 * math.pi * i / N), y, CZ + r * math.sin(2 * math.pi * i / N))) for i in range(N)])
faces = []
for a, b in zip(V_, V_[1:]):
    for i in range(N):
        j = (i + 1) % N
        faces.append(lid.faces.new((a[i], a[j], b[0]) if len(b) == 1 else (a[i], a[j], b[j], b[i])))
for f in faces:
    f.material_index = 1
    f.smooth = False
    for l in f.loops:
        co = l.vert.co
        l[lay].uv = uvr(Rm, 'iron', 0.5 + co.x * 2.0, 0.5 - (co.z - CZ) * 2.0 + co.y * 0.8)
bmesh.ops.recalc_face_normals(lid, faces=lid.faces[:])
if sum((f.normal.y for f in lid.faces)) < 0:
    bmesh.ops.reverse_faces(lid, faces=lid.faces[:])
set_body(body, bm)
me = bpy.data.meshes.new('_lid')
lid.to_mesh(me)
lid.free()
full = bmesh.new()
full.from_mesh(body.data)
me.transform(body.matrix_world.inverted())
full.from_mesh(me)
full.to_mesh(body.data)
full.free()
done('att_detector_1')
Rz = Matrix.Rotation(math.pi, 4, 'Z')                    # только для копии под значок (поворот корня значки сбрасывают)
for o in bpy.data.objects:
    if o.parent:
        o.location = Rz @ o.location
        if o.type == 'MESH':
            o.data.transform(Rz)
bpy.ops.export_scene.gltf(filepath=os.path.join(tempfile.gettempdir(), 'att_detector_1.glb'), export_format='GLB')

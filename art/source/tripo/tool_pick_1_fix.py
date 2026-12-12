"""tool_pick_1 — приёмка 2026-12-12: головка 0,8 м при 0,5; хомута охрой под втулкой не видно.
Оба плеча головки укорочены (втулка и ручка не тронуты), под втулкой — узкий восьмигранный хомут,
текстура хомута вырезана из concept.png. art/source/lib/brun.sh art/source/tripo/tool_pick_1_fix.py"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N

KEY, TOTAL, RS = 'tool_pick_1', 0.5, 0.045      # ширина головки по записи; полуширина втулки
o = N.load(KEY)
body = o['Body']
M = body.matrix_world
head = [M @ v.co for v in body.data.vertices if (M @ v.co).z > 0.25]
ymin, ymax = min(p.y for p in head), max(p.y for p in head)
k = (TOTAL - 2 * RS) / (-ymin - RS + ymax - RS)


def shorten(p):
    if p.z > 0.25 and abs(p.y) > RS:
        p.y = math.copysign(RS + (abs(p.y) - RS) * k, p.y)
    return p


for ob in o.values():
    N.deform(ob, shorten)

# радиус ручки и низ втулки — лучами сбоку
bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)
tree = BVHTree.FromBMesh(bm)


def side(z, d):
    hit = tree.ray_cast(Vector((0, 0, z)) - Vector(d) * 1.0, Vector(d))
    return (hit[0].xy.length if hit[0] else 0.0)


def rad(z):
    return max(side(z, d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)))


rh = sorted(rad(0.1 + i * 0.01) for i in range(12))[6]
z = 0.22
while z < 0.45 and rad(z) < rh * 1.35:
    z += 0.004
bm.free()
print('PICK k', round(k, 3), 'haft r', round(rh, 4), 'socket z', round(z, 3))

img = bpy.data.images.load(f'{N.ROOT}/concept/tripo/{KEY}/concept.png')
W, H = img.size
x0, x1, y0, y1 = 1052, 1260, 365, 460            # латунный поясок на картинке (пиксели сверху)
crop = bpy.data.images.new('tool_pick_1_band', x1 - x0, y1 - y0, alpha=True)
src = list(img.pixels)
px = []
for row in range(H - y1, H - y0):
    px += src[(row * W + x0) * 4:(row * W + x1) * 4]
crop.pixels = px
crop.pack()
mat = bpy.data.materials.new('pick_band'); mat.use_nodes = True
bsdf = mat.node_tree.nodes['Principled BSDF']
tn = mat.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = crop
mat.node_tree.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.6

SEG, RO, HB = 8, rh * 1.22, 0.034
top, bot = z - 0.002, z - 0.002 - HB
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
prof = [(rh * 0.9, bot), (RO, bot), (RO, top), (rh * 0.9, top)]
rings = [[bm.verts.new((r * math.cos((i + 0.5) * math.tau / SEG), r * math.sin((i + 0.5) * math.tau / SEG), h))
          for i in range(SEG)] for r, h in prof]
for a in range(4):
    b = (a + 1) % 4
    for i in range(SEG):
        j = (i + 1) % SEG
        f = bm.faces.new((rings[a][i], rings[a][j], rings[b][j], rings[b][i]))
        u0, u1 = i / SEG, (i + 1) / SEG
        for l, c in zip(f.loops, ((u0, 0), (u1, 0), (u1, 1), (u0, 1))):
            l[uv].uv = c
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
me = bpy.data.meshes.new('band'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
band = bpy.data.objects.new('band', me); bpy.context.scene.collection.objects.link(band)
bpy.ops.object.select_all(action='DESELECT')
band.select_set(True); body.select_set(True); bpy.context.view_layer.objects.active = body
band.data.uv_layers[0].name = body.data.uv_layers[0].name
bpy.ops.object.join()
N.save(KEY)

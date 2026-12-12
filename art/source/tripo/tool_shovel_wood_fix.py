"""tool_shovel_wood — приёмка 2026-12-12: доска и Т-ручка 0,37 м при 0,22; 7,3 тыс. треугольников при 4000.
Всё дальше 3 см от оси черенка сжато поперёк (черенок круглый, как был); сетки сварены и прорежены
(проволочная обмотка узла поломки — сильнее всех). art/source/lib/brun.sh art/source/tripo/tool_shovel_wood_fix.py"""
import bpy, bmesh, sys, os, math
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N

KEY, WIDTH, R, BUDGET = 'tool_shovel_wood', 0.22, 0.03, 3980
o = N.load(KEY)
ms = [ob for ob in o.values() if ob.type == 'MESH']
half = max(abs((ob.matrix_world @ v.co).x) for ob in ms for v in ob.data.vertices if (ob.matrix_world @ v.co).z < 0.06)
k = (WIDTH / 2 - R) / (half - R)


def narrow(p):
    if abs(p.x) > R:
        p.x = math.copysign(R + (abs(p.x) - R) * k, p.x)
    return p


for ob in o.values():
    N.deform(ob, narrow)

for ob in ms:
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bm.to_mesh(ob.data); bm.free()
print('SHOVEL k', round(k, 3), 'open before', {ob.name: N.welded_open(ob) for ob in ms})


def thin(ob, ratio):
    md = ob.modifiers.new('thin', 'DECIMATE'); md.ratio = ratio; md.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier='thin')


body = o['Body']
for ob in ms:
    if ob is not body:
        thin(ob, 0.25)
rest = sum(N.tris(ob) for ob in ms if ob is not body)
if N.tris(body) + rest > BUDGET:
    thin(body, (BUDGET - rest) / N.tris(body))
N.save(KEY)

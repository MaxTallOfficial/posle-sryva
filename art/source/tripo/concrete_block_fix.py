"""Бетонный блок (concrete_block): глубина 0,8 и высота 0,6, четыре прута заново (торчат на 1/5 длины),
бетон светлее, точка hit на верху у переднего края.
Вход art/concept/tripo/concrete_block/concrete_block.glb (finish.py); повторяемо.
Запуск: art/source/lib/brun.sh art/source/tripo/concrete_block_fix.py
"""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N
from machine_kit import Part, join
from station_parts import steel, add_object
from concrete_tone import lighten

K = 'concrete_block'
loaded = N.load(K)
body = loaded['Body']
body.data.transform(body.matrix_world)
body.matrix_world = Matrix()

img = next(n for n in body.data.materials[0].node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage').image
W, H = img.size
px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)
bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
uv = bm.loops.layers.uv.active


def rusty(f):
    u = sum((l[uv].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
    r, g, b = px[min(int(u.y % 1 * H), H - 1), min(int(u.x % 1 * W), W - 1), :3]
    return r > 1.4 * g


seed = [f.calc_center_median() for f in bm.faces if f.calc_center_median().x > 0.36 and rusty(f)]
ys, zs = np.median([abs(p.y) for p in seed]), np.median([p.z for p in seed])
ends = {}
for sy in (-1, 1):
    for top in (False, True):
        g = [p for p in seed if (p.y > 0) == (sy > 0) and (p.z > zs) == top]
        tip = [p for p in g if p.x > max(q.x for q in g) - 0.06]
        root = [p for p in g if p.x < min(q.x for q in g) + 0.08]
        ends[(sy, top)] = (Vector(np.mean([tuple(p) for p in root], 0)), Vector(np.mean([tuple(p) for p in tip], 0)))


def on_bar(c):
    for root, tip in ends.values():
        t = (c.x - root.x) / (tip.x - root.x)
        axis = root.lerp(tip, t)
        if c.x > root.x - 0.015 and math.hypot(c.y - axis.y, c.z - axis.z) < 0.082:
            return True
    return False


bars = [f for f in bm.faces if on_bar(f.calc_center_median()) or f.calc_center_median().x > 0.66]
bmesh.ops.delete(bm, geom=bars, context='FACES')
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
xs = [v.co.x for v in bm.verts]
x0, x1 = min(xs), max(xs)

# длина 1,6: бетон 1,28, прутья дальше; глубина 0,8, высота 0,6
ys_ = max(abs(v.co.y) for v in bm.verts)
zh = max(v.co.z for v in bm.verts)
ky, kz, kx = 0.4 / ys_, 0.6 / zh, 1.28 / (x1 - x0)
move = lambda p: Vector((-0.8 + (p[0] - x0) * kx, p[1] * ky, p[2] * kz))
for v in bm.verts:
    v.co = move(v.co)
bm.to_mesh(body.data)
bm.free()
# нормали Tripo после растяжения врут (белые складки на верху): грани с изломом по углу
bpy.context.view_layer.objects.active = body
bpy.ops.mesh.customdata_custom_splitnormals_clear()
body.data.shade_smooth()
body.data.set_sharp_from_angle(angle=math.radians(35))
bpy.context.view_layer.update()
lighten(body, list(range(len(body.data.polygons))))

rust = steel('rebar_rust', (0.62, 0.35, 0.19))
dark = steel('rebar_cut', (0.72, 0.45, 0.26))
p = Part()
for (sy, top), (root, tip) in ends.items():
    a, b = move(root), move(tip)
    q = body.ray_cast(Vector((1.5, a.y, a.z)), Vector((-1, 0, 0)))
    face = q[1].x if q[0] and q[1].x > 0.1 else 0.36
    drop = 0.035 if top else 0.015
    end = Vector((0.8, b.y, b.z - drop))
    path = [Vector((face - 0.12, a.y, a.z)), Vector((face + 0.02, a.y, a.z)),
            Vector(((face + 0.8) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2)), end]
    p.tube(path, 0.04, rust, 8, 3)
    d = (end - path[-2]).normalized()
    p.cyl(end - d * 0.012, end + d * 0.004, 0.043, dark, 8)
made = []
p.build(made, f'{K}.bars')
join(made, body, made[0])

root = bpy.data.objects[K]
e = bpy.data.objects.new('hit', None)
bpy.context.scene.collection.objects.link(e)
e.parent = root
q = body.ray_cast(Vector((0.0, -0.34, 2)), Vector((0, 0, -1)))
e.location = (0.0, -0.34, q[1].z if q[0] else 0.6)
body.name = 'Body'
N.save(K)

"""Вывеска химлаборатории: колбу сплющили по Y (0,14 -> 0,035), рваные цепи заменены звеньями-тороидами
на левом и правом конце горлышка, всё в узле sign с осью через верхние концы цепей.
art/source/lib/brun.sh art/source/tripo/sign_chemlab_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *
from batch1_kit import Tex, fixn
from fix_kit import uvr

RIM, TOP = 0.512, 0.85

root, body, bm, mat = start('sign_chemlab')
uvname = bm.loops.layers.uv.active.name
cut(bm, (0, 0, RIM), (0, 0, 1))
old = take(bm, lambda c, f: c.z > RIM)
old.free()
cap(bm, name='rim')
lo, hi = bounds(bm)
thick = hi.y - lo.y
set_body(body, bm)
scale_all(sy=0.035 / thick)
print('PLATE thick', round(thick, 3), '->', 0.035)

tx = Tex('sign_chemlab')
tx.solid('iron', (0.46, 0.37, 0.31), noise=0.12, seed=5)
m2, R = tx.build(rough=0.55, width=128)

new = bmesh.new()
lay = new.loops.layers.uv.new(uvname)
RW, HALF_W, HALF_L = 0.0085, 0.023, 0.037          # проволока, полуширина и полудлина звена по наружному краю


def link(cx, cz, turned, sides=4):
    a, b = HALF_W - RW, HALF_L - HALF_W             # радиус дуги и половина прямого участка по оси проволоки
    path = []                                       # шестигранное звено: бюджет вывески 1000 треугольников
    for u, w, nu, nw in ((1, 1, 0.9, 0.45), (0, 1, 0, 1), (-1, 1, -0.9, 0.45), (-1, -1, -0.9, -0.45), (0, -1, 0, -1),
                         (1, -1, 0.9, -0.45)):
        path.append((a * u, w * (b if u else b + a), nu, nw))
    rings = []
    for u, w, nu, nw in path:
        ring = []
        for s in range(sides):
            f = 2 * math.pi * s / sides
            du, dw, dv = math.cos(f) * nu * RW, math.cos(f) * nw * RW, math.sin(f) * RW
            x, y = ((dv, u + du) if turned else (u + du, dv))
            ring.append(new.verts.new((cx + x, y, cz + w + dw)))
        rings.append(ring)
    for i, r in enumerate(rings):
        q = rings[(i + 1) % len(rings)]
        for s in range(sides):
            f = new.faces.new((r[s], r[(s + 1) % sides], q[(s + 1) % sides], q[s]))
            for k, l in enumerate(f.loops):
                l[lay].uv = uvr(R, 'iron', (s + (k in (1, 2))) / sides, ((i + (k > 1)) % 7) / 7)


N = 7
z0, z1 = RIM - 0.028 + HALF_L, TOP - HALF_L
for x in (-0.128, 0.127):
    for i in range(N):
        link(x, z0 + (z1 - z0) * i / (N - 1), i % 2 != (N - 1) % 2)
bmesh.ops.recalc_face_normals(new, faces=new.faces[:])
for f in new.faces:
    f.smooth = True
me = bpy.data.meshes.new('chains')
new.to_mesh(me)
new.free()
me.materials.append(m2)
chains = bpy.data.objects.new('chains', me)
bpy.context.scene.collection.objects.link(chains)
bpy.ops.object.select_all(action='DESELECT')
chains.select_set(True)
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
bpy.context.view_layer.update()
delta = Vector((0, 0, TOP - 0.01)) - body.matrix_world.translation
body.data.transform(Matrix.Translation(-delta))
body.location += delta
body.name = 'sign'
body.data.name = 'sign'
done('sign_chemlab')

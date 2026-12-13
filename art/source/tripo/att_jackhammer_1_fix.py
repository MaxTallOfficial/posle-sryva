"""Отбойник, тир 1: пика из Tripo согнута крюком — выброшена и построена заново прямой (восьмигранный пруток,
плоское светлое жало от заточки), узел Chisel; корпус толще (XY x1,2); фактура пики с картинки.
art/source/lib/brun.sh art/source/tripo/att_jackhammer_1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *
from batch1_kit import Tex, fixn
from fix_kit import uvr

root, body, bm, mat = start('att_jackhammer_1')
A = axis_at(bm, 0.55)
ax, ay = A.x, A.y
print('AXIS', round(ax, 3), round(ay, 3))
cut(bm, (0, 0, 0.592), (0, 0, 1), lambda c: math.hypot(c.x - ax, c.y - ay) < 0.12)
top = take(bm, lambda c, f: c.z > 0.592)
top.free()
cap(bm, name='body')
set_body(body, bm)
K = 1.2
scale_all(K, K, 1.0)
ax, ay = ax * K, ay * K

tx = Tex('att_jackhammer_1')
tx.img('rod', 64, 128, [(560, 300), (680, 300), (680, 460), (560, 460)])
tx.img('blade', 128, 128, [(560, 90), (690, 90), (680, 240), (570, 240)])
tx.solid('tip', (0.74, 0.72, 0.68), noise=0.05, seed=2)
m2, R = tx.build(rough=0.55, width=256)


def ring(b, z, hx, hy):
    c = 0.42
    P = [(hx, -hy * c), (hx, hy * c), (hx * c, hy), (-hx * c, hy), (-hx, hy * c), (-hx, -hy * c), (-hx * c, -hy), (hx * c, -hy)]
    return [b.verts.new((ax + x, ay + y, z)) for x, y in P]


new = bmesh.new()
new.loops.layers.uv.new('UVMap')
#            z     полуширина X  Y
PROFILE = [(0.55, 0.050, 0.050), (0.60, 0.064, 0.064), (0.615, 0.056, 0.056), (0.74, 0.054, 0.054),
           (0.79, 0.070, 0.047), (0.845, 0.083, 0.038), (0.915, 0.082, 0.033), (0.932, 0.078, 0.027), (0.95, 0.072, 0.017)]
rings = [ring(new, *p) for p in PROFILE]
groups = {'rod': [], 'blade': [], 'tip': []}
for k, (a, b) in enumerate(zip(rings, rings[1:])):
    name = 'rod' if k < 3 else 'blade' if k < 6 else 'tip'
    for i in range(8):
        groups[name].append(new.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i])))
groups['tip'].append(new.faces.new(rings[-1]))
groups['rod'].append(new.faces.new(list(reversed(rings[0]))))
fixn(new)
lay = new.loops.layers.uv.active
SPAN = {'rod': (0.55, 0.79), 'blade': (0.74, 0.92), 'tip': (0.915, 0.95)}
for name, faces in groups.items():
    z0, z1 = SPAN[name]
    for f in faces:
        n = f.normal
        for l in f.loops:
            co = l.vert.co
            s = 0.5 + ((co.x - ax) if abs(n.y) > abs(n.x) else (co.y - ay)) * 5.5
            t = (z1 - co.z) / (z1 - z0)
            l[lay].uv = uvr(R, name, min(max(s, 0.02), 0.98), min(max(t, 0.02), 0.98))
ob = node(new, 'Chisel', [m2], root, (ax, ay, 0.592))
bpy.context.view_layer.update()
empty('Tip', ob, Vector((ax, ay, 0.95)))
done('att_jackhammer_1')

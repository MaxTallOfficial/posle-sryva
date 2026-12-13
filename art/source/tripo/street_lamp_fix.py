"""Уличный фонарь: под плафон добавлен светлый матовый диск узлом lamp (приёмка 56; вылет 3,1 м — в записи).
art/source/lib/brun.sh art/source/tripo/street_lamp_fix.py"""
import os, sys, math
import bpy, bmesh
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('street_lamp')
P = [v.co for v in body.data.vertices if v.co.x > 0.7 and 3.4 < v.co.z < 4.8]
x0, x1 = min(p.x for p in P), max(p.x for p in P)
y0, y1 = min(p.y for p in P), max(p.y for p in P)
z0 = min(p.z for p in P)
r = min(x1 - x0, y1 - y0) / 2
C = V((x0 + x1) / 2, (y0 + y1) / 2, z0)
print('SHADE', [round(v, 3) for v in C], 'r', round(r, 3))
bm = bmesh.new()
segs = 20
R = [[bm.verts.new((C.x + math.cos(2 * math.pi * k / segs) * r * a, C.y + math.sin(2 * math.pi * k / segs) * r * a, C.z + h)) for k in range(segs)]
     for a, h in ((0.74, 0.05), (0.72, -0.005), (0.55, -0.04), (0.28, -0.062))]
for a, b in zip(R, R[1:]):
    for k in range(segs):
        bm.faces.new((a[k], b[k], b[(k + 1) % segs], a[(k + 1) % segs]))
tip = bm.verts.new((C.x, C.y, C.z - 0.07))
for k in range(segs):
    bm.faces.new((R[-1][k], tip, R[-1][(k + 1) % segs]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
for f in bm.faces:
    f.smooth = True
m = bpy.data.materials.new('LampGlass')
b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
b.inputs['Base Color'].default_value = (0.82, 0.8, 0.66, 1)
b.inputs['Roughness'].default_value = 0.55
b.inputs['Emission Color'].default_value = (0.9, 0.85, 0.62, 1)
b.inputs['Emission Strength'].default_value = 0.15
node(bm, 'lamp', [m], root, C)
end('street_lamp', body)

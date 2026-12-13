"""deco_path_lamp: фара 0,236 вместо 0,3 — увеличена (труба не толще), вынос трубы укорочен, высота 1,0;
фара со стеклом — узел lamp. art/source/lib/brun.sh art/source/tripo/deco_path_lamp_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

ID = 'deco_path_lamp'
root, body, bm, mat = start(ID)
J = Vector((0, -0.012, 0.89))                                   # стык фары с трубой
head = split(bm, lambda c: c.y < J.y and c.z > 0.74, [(J, (0, 1, 0), lambda c: c.z > 0.74)], 'lamp')
capall({'head': head, 'pipe': bm})
K = 0.3 / (max(v.co.x for v in head.verts) - min(v.co.x for v in head.verts))
for v in head.verts:
    v.co = J + (v.co - J) * K
drop = max(v.co.z for v in head.verts) - 1.0
for v in head.verts:
    v.co.z -= drop
for v in bm.verts:
    c = v.co
    if c.y > 0.09:
        c.y -= 0.05
    elif c.y > J.y:
        c.y = J.y + (c.y - J.y) * (0.09 - 0.05 - J.y) / (0.09 - J.y)
    c.z -= drop * min(1.0, max(0.0, (c.z - 0.3) / 0.45))
ys = [v.co.y for b in (bm, head) for v in b.verts]
dy = -(min(ys) + max(ys)) / 2
for b in (bm, head):
    for v in b.verts:
        v.co.y += dy
set_body(body, bm)
node(head, 'lamp', [mat], root, (0, J.y + dy, J.z - drop))
bpy.context.view_layer.update()
Q = [(o.matrix_world @ v.co).y for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices]
scale_all(sy=0.35 / (max(Q) - min(Q)))
done(ID)

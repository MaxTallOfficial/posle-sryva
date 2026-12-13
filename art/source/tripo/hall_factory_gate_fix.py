"""hall_factory_gate: у сырой модели полосы только спереди, створка слита с рамой, толщина 0,535 вместо 0,4.
Рама 3 × 0,4 × 3 со скошенными верхними углами и створка построены заново; краска — с сырой модели, полосы
на обеих сторонах. Створка — узел leaf: зазор 5 см у стоек и сверху, утоплена на 5 см, ось у левой стойки по
задней кромке (открывается внутрь, +90° вокруг вертикали).
art/source/lib/brun.sh art/source/tripo/hall_factory_gate_fix.py"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_kit import *
from batch3_blast import axis_uv, merge
from fix13_kit import extrude_profile, bevel

ID = 'hall_factory_gate'
S = Src(ID)
leaf = S.bake((-1.07, -2, 2.66), (1.02, -2, 2.66), (1.02, -2, 0.03), (-1.07, -2, 0.03), (0, 1, 0), 768, 960)
post = S.bake((-1.43, -2, 2.6), (-1.17, -2, 2.6), (-1.17, -2, 0.08), (-1.43, -2, 0.08), (0, 1, 0), 128, 1024)
top = S.bake((-1.2, -2, 2.98), (1.1, -2, 2.98), (1.1, -2, 2.76), (-1.2, -2, 2.76), (0, 1, 0), 1024, 96)
S.clear()
A = Atlas(2048)
A.put('leaf', (0, 0, 768, 960), leaf)
A.put('leafB', (768, 0, 1536, 960), leaf[:, ::-1])
frame = np.concatenate([post, post[:, ::-1], post, post[:, ::-1]], axis=1)
A.put('frame', (0, 976, 1024, 2000), frame)
A.put('fedge', (1040, 976, 1552, 1488), np.clip(top[:, 256:768].repeat(5, axis=0) * 1.22, 0, 1))
A.put('ledge', (1040, 1504, 1552, 2016), np.clip(leaf[40:240, 100:300] * 1.2, 0, 1))
mat = atlas_mat(ID, A, 0.75)

F = extrude_profile([(-1.5, 0.0), (-1.5, 2.83), (-1.33, 3.0), (1.33, 3.0), (1.5, 2.83), (1.5, 0.0), (1.15, 0.0),
                     (1.15, 2.7), (-1.15, 2.7), (-1.15, 0.0)], 1, -0.2, 0.2)
bevel(F, 0.035, 30)
bmesh.ops.recalc_face_normals(F, faces=F.faces[:])
F.normal_update()
if not F.loops.layers.uv:
    F.loops.layers.uv.new('UVMap')
B = newbm()
axis_uv(A, F, F.faces, 'frame', 'fedge', 3.1)
merge(B, F)

LX, Z0, Z1, T = 1.10, 0.008, 2.65, 0.15
L = newbm()
faces = list(cbox(L, (-LX, -T, Z0), (LX, T, Z1), 0.02))
L.normal_update()
for f in faces:
    n = f.normal
    for loop in f.loops:
        p = loop.vert.co
        s, t = (p.x + LX) / (2 * LX), (Z1 - p.z) / (Z1 - Z0)
        if n.y < -0.9:
            uv = A.uv('leaf', s, t)
        elif n.y > 0.9:
            uv = A.uv('leafB', 1 - s, t)
        else:
            uv = A.uv('ledge', (p.y + T) / (2 * T), t)
        loop[L.loops.layers.uv.active].uv = uv
part(B, 'Body', mat, S.root)
part(L, 'leaf', mat, S.root, (-LX, T, 0))
save(ID)

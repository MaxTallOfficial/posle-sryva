"""Тайник-сундук: крышка отдельным узлом lid (петли сзади), внутри тёмная полость, глубина ×0,83, точки use и loot (приёмка 56).
art/source/lib/brun.sh art/source/tripo/chest_secret_fix.py"""
import os, sys, math
import bpy, bmesh
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body, bm, mat = start('chest_secret')
body.data.materials.append(dark_mat())
Z = 0.415
cut(bm, (0, 0, Z), (0, 0, 1), lambda c: abs(c.z - Z) < 0.1)
lid = split(bm, lambda c: c.z > Z, name='lid')
extrude_close(bm, [(0.86, (0, 0, 0.002)), (0.95, (0, 0, -0.22))], 1, name='body', min_ring=20)
extrude_close(lid, [(0.86, (0, 0, -0.002)), (0.8, (0, 0, 0.12))], 1, name='lid', min_ring=20)
back = max(v.co.y for v in lid.verts if v.co.z < Z + 0.03)
set_body(body, bm)
node(lid, 'lid', [mat, dark_mat()], root, V(0, back, Z))
put(root, 'loot', V(0, 0, 0.75))
scale_all(sy=0.83)
put(root, 'use', V(0, -0.77, 0))
done('chest_secret')

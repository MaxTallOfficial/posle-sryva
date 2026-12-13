"""Сельский дом: дверь крыльца отдельным узлом door (петли слева), точки use и smoke (приёмка 56: принят, обычный шаг).
art/source/lib/brun.sh art/source/tripo/house_village_fix.py"""
import os, sys, math
import bpy, bmesh
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body, bm, mat = start('house_village')
body.data.materials.append(dark_mat())
door = door_cut(bm, (1.79, 2.50, 0.40, 2.14), (0.9, 1.25), 'door')
top = max(v.co.z for v in bm.verts)
chim = [v.co for v in bm.verts if v.co.z > top - 0.06]
set_body(body, bm)
node(door, 'door', [mat], root, V(1.80, 1.08, 0.40))
put(root, 'use', V(2.15, 0.45, 0))
put(root, 'smoke', V((min(p.x for p in chim) + max(p.x for p in chim)) / 2, (min(p.y for p in chim) + max(p.y for p in chim)) / 2, top + 0.05))
done('house_village')

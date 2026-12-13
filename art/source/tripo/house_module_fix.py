"""Модульный дом: дверь отдельным узлом door (петли слева), высота ×0,83, точка use (приёмка 56).
art/source/lib/brun.sh art/source/tripo/house_module_fix.py"""
import os, sys, math
import bpy, bmesh
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body, bm, mat = start('house_module')
body.data.materials.append(dark_mat())
door = door_cut(bm, (-0.50, 0.545, 0.43, 2.43), (-1.80, -1.50), 'door', depth=0.16, thick=0.07)
set_body(body, bm)
node(door, 'door', [mat], root, V(-0.50, -1.60, 0.43))
put(root, 'use', V(0.02, -2.8, 0))
scale_all(sz=0.83)
done('house_module')

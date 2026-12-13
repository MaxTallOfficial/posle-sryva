"""Погреб: дверь отдельным узлом door (петли слева), точка use (приёмка 56: принят, обычный шаг).
art/source/lib/brun.sh art/source/tripo/cellar_village_fix.py"""
import os, sys, math
import bpy, bmesh
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body, bm, mat = start('cellar_village')
body.data.materials.append(dark_mat())
door = door_cut(bm, (-0.305, 0.525, 0.0, 1.31), (-1.46, -1.17), 'door', depth=0.16)
set_body(body, bm)
node(door, 'door', [mat], root, V(-0.305, -1.30, 0))
put(root, 'use', V(0.11, -1.95, 0))
done('cellar_village')

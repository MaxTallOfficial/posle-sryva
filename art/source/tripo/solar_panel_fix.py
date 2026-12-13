"""Солнечная панель: лампа-шар отделена узлом lamp; Y ×1,27, Z ×0,87 (приёмка 56).
art/source/lib/brun.sh art/source/tripo/solar_panel_fix.py"""
import os, sys, math
import bpy, bmesh
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body, bm, mat = start('solar_panel')
lamp = bsplit(bm, (0.6, 0.15, 1.258), (0.95, 0.6, 1.45), 'z', 'lamp')
capall({'body': bm, 'lamp': lamp})
lo, hi = bounds(lamp)
set_body(body, bm)
node(lamp, 'lamp', [mat], root, V((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
scale_all(sy=1.27, sz=0.87)
done('solar_panel')

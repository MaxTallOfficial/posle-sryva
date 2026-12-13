"""Лён спелый: плоская карточка -> две накрест, ширина 0,35 м, в пределах бюджета (приёмка 56).
art/source/lib/brun.sh art/source/tripo/crop_flax_ripe_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

import math
import bpy, bmesh
from mathutils import Matrix
root, body = whole('crop_flax_ripe')
lo, hi = dims(body)
stretch(body, 0.35 / (hi.x - lo.x), 1, 1)
me = body.data
md = body.modifiers.new('dec', 'DECIMATE'); md.ratio = 0.64; md.use_collapse_triangulate = True
with bpy.context.temp_override(object=body, active_object=body):
    bpy.ops.object.modifier_apply(modifier='dec')
bm = bmesh.new(); bm.from_mesh(me)
dup = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))['geom']
bmesh.ops.rotate(bm, verts=[v for v in dup if isinstance(v, bmesh.types.BMVert)], cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Z'))
bm.to_mesh(me); bm.free()
end('crop_flax_ripe', body)

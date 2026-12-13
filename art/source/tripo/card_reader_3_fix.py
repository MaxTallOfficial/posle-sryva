"""card_reader_3: у сырого ящика Т-образная щель продублирована на спине, глубина 0,28 вместо 0,2.
Построен заново 0,4 × 0,2 × 0,6: спина плоская, спереди стальная Т-накладка с тёмной щелью, точки card_slot
и use. art/source/lib/brun.sh art/source/tripo/card_reader_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_readers import *

ID = 'card_reader_3'
root, C = begin(ID)
A = body_atlas(C, ((820, 320), (955, 196), (820, 1140), (955, 1018)), 1.15)
A.put('metal', (512, 256, 896, 320), rect(C, (432, 386), (636, 420), (432, 412), (636, 446), 384, 64))
A.put('dark', (512, 384, 640, 640), rect(C, (472, 500), (528, 508), (472, 780), (528, 790), 128, 256) * 0.8)
mat = atlas_mat(ID, A, 0.55, 0.15)

BH, SH, ZT, ZB, ZS, W = 0.105, 0.062, 0.50, 0.37, 0.12, 0.025


def tee(bh, sh, zt, zb, zs, c):
    """контур буквы Т (x, z) против часовой со скосами c"""
    right = [(sh - c, zs), (sh, zs + c), (sh, zb), (bh - c, zb), (bh, zb + c), (bh, zt - c), (bh - c, zt)]
    return right + [(-x, z) for x, z in reversed(right)]


OUT = tee(BH, SH, ZT, ZB, ZS, 0.018)
IN = tee(BH - W, SH - W, ZT - W, ZB + W, ZS + W, 0.008)
assert len(OUT) == len(IN)

bm = newbm()
body(bm, A)

fr = newbm()
YF, YB = -0.1, BY0 + 0.002
rings = {}
for key, pts, y in (('of', OUT, YF), ('if', IN, YF), ('ob', OUT, YB), ('ib', IN, YB)):
    rings[key] = [fr.verts.new((x, y, z)) for x, z in pts]
n = len(OUT)
for i in range(n):
    j = (i + 1) % n
    for a, b in (('of', 'ob'), ('ib', 'if'), ('if', 'of'), ('ob', 'ib')):   # борта, перед, зад
        fr.faces.new((rings[a][i], rings[a][j], rings[b][j], rings[b][i]))
bmesh.ops.recalc_face_normals(fr, faces=fr.faces[:])
fr.normal_update()
A.proj(fr, fr.faces, 'metal', lambda p: ((p.x + BH) / (2 * BH), (ZT - p.z) / (ZT - ZS)))
dk = newbm()
face = dk.faces.new([dk.verts.new((x, BY0 - 0.002, z)) for x, z in IN])
dk.normal_update()
if face.normal.y > 0:
    face.normal_flip()
A.proj(dk, [face], 'dark', lambda p: ((p.x + BH) / (2 * BH), (ZT - p.z) / (ZT - ZS)))
for src in (fr, dk):
    me = bpy.data.meshes.new('_t')
    src.to_mesh(me)
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
finish_reader(ID, root, bm, mat, 0.34)

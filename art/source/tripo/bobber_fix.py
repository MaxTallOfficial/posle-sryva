"""Поплавок bobber: перо белое с обеих сторон, точка line — где леска привязана к пробке.

Что было не так (2026-12-10, сразу после Tripo и finish.py): сетка цельная и чистая (1964 тр., без дыр), пробка,
перо, нить и гайка на месте; но изнанка пера в текстуре Tripo тёмно-серая — сзади и сбоку перо читается серым,
а по записи перо белое (акцент карточки удочки — белое перо на воде).
Что сделано:
- маска островов текстуры по UV граней пера (выше верха пробки, z > 0,104), отдельно лицо (нормаль к −Y) и изнанка
  (к +Y); пиксели изнанки, которых нет в лице, подтянуты поканально к медиане лица; текстура bobber_base.jpg;
- точка line — середина верха пробки у основания пера (туда игра ведёт леску от tip удочки).
brun.sh bobber_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import *

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
BASE = H + '/bobber_base.jpg'; ZF = 0.104

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['bobber']; body = bpy.data.objects['Body']; orig = body.data.materials[0]
me = body.data; uv = me.uv_layers.active.data; M = body.matrix_world
img = [n for n in orig.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
Wd, Ht = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(Ht, Wd, 4)


def raster(polys):
    m = np.zeros((Ht, Wd), bool)
    for p in polys:
        P = np.array([(uv[li].uv.x * Wd, uv[li].uv.y * Ht) for li in p.loop_indices])
        for i in range(1, len(P) - 1):
            A, B, C = P[0], P[i], P[i + 1]
            x0, x1 = int(max(min(A[0], B[0], C[0]) - 1, 0)), int(min(max(A[0], B[0], C[0]) + 2, Wd))
            y0, y1 = int(max(min(A[1], B[1], C[1]) - 1, 0)), int(min(max(A[1], B[1], C[1]) + 2, Ht))
            if x1 <= x0 or y1 <= y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            d = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
            if abs(d) < 1e-9: continue
            l1 = ((B[1] - C[1]) * (gx - C[0]) + (C[0] - B[0]) * (gy - C[1])) / d
            l2 = ((C[1] - A[1]) * (gx - C[0]) + (A[0] - C[0]) * (gy - C[1])) / d
            m[y0:y1, x0:x1] |= (l1 >= -0.02) & (l2 >= -0.02) & (1 - l1 - l2 >= -0.02)
    return m


fe = [p for p in me.polygons if (M @ p.center).z > ZF]
front = raster([p for p in fe if (M.to_3x3() @ p.normal).y < -0.2])
back = raster([p for p in fe if (M.to_3x3() @ p.normal).y > 0.2]) & ~front
rgb = px[..., :3]
mf, mb = np.median(rgb[front], 0), np.median(rgb[back], 0)
gain = mf / np.maximum(mb, 1e-3)
print('FEATHER front', mf.round(3), 'back', mb.round(3), 'gain', gain.round(2), 'px', int(back.sum()))
rgb[back] = np.clip(rgb[back] * gain, 0, 1); px[..., :3] = rgb
ni = bpy.data.images.new('bobber_base', Wd, Ht); ni.pixels[:] = px.ravel()
ni.filepath_raw = BASE; ni.file_format = 'JPEG'; ni.save()
ni2 = bpy.data.images.load(BASE)
for n in orig.node_tree.nodes:
    if n.bl_idname == 'ShaderNodeTexImage': n.image = ni2

# точка line: середина верха пробки (кольцо вершин чуть ниже ZF)
Q = [M @ v.co for v in me.vertices if 0.09 < (M @ v.co).z < 0.1]
c = Vector(((min(q.x for q in Q) + max(q.x for q in Q)) / 2, (min(q.y for q in Q) + max(q.y for q in Q)) / 2,
            max((M @ v.co).z for v in me.vertices if (M @ v.co).z < 0.103)))
point('line', root, c)
finish(OUT)

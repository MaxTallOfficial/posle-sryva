"""Верстак 5: ниша за клеткой Фарадея — рваные осколки на месте снятой правой трети стола.
art/source/lib/brun.sh art/source/tripo/workbench5_nook.py ВХОД ВЫХОД   (после workbench5_cage_tex.py)

Было: workbench5_cage.py снял правую треть стола только спереди (y < −0,12); задняя кромка стола, куски
задних стенок ящиков и внутренней тумбы (x 0,65…1,22, y −0,6…0,08, z 0…0,79) остались висеть рваными осколками между
торцом стола, правым столбом (внутренняя грань x ≈ 1,27) и нижней полкой (низ z 0,91) — в изометрии сквозь клетку «каша».
Плюс лоскуты, торчащие из перенесённого торца стола вправо за ножкой (часть их — в узле vise).
Сделано:
1. Осколки ниши, осколки у правого столба (x 1,15…1,275) и лоскуты торца (Body и vise) удалены.
2. Задняя стенка ниши — подложка y 0,03, x 0,63…1,235, z 0…0,80 (UV — самый ровный тёмно-серый кусок родного атласа
   среди граней снятой стенки, пятно 12 px — ровный цвет).
3. Торец стола позади ножки — глухая стенка тумбы x 0,648, y −0,57…0,02, z 0…0,62 (у стены до 0,80, там порван торец
   столешницы), UV — ровный кусок тёмной стали самой ножки.
Узлы и точки не трогаются. Задняя наружная стенка (y 0,97) не задета — проверено видом сзади.
"""
import bpy, bmesh, sys
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
ob = bpy.data.objects['Body']; M = ob.matrix_world.copy(); Mi = M.inverted()
bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active
cen = {f: M @ f.calc_center_median() for f in bm.faces}
N3 = M.to_3x3()

BX, BY, BZ = (0.645, 1.215), (-0.6, 0.08), (-0.01, 0.79)
def inside(w): return BX[0] < w.x < BX[1] and BY[0] < w.y < BY[1] and BZ[0] < w.z < BZ[1]
kill = [f for f in bm.faces if inside(cen[f]) or all(inside(M @ v.co) for v in f.verts)]
# осколки у правого столба: внутренняя грань столба — x ≈ 1,27, всё, что торчит левее неё ниже полки
def post_shard(c): return 1.15 < c.x < 1.275 and -0.5 < c.y < 0.08 and -0.01 < c.z < 0.78
kill += [f for f in bm.faces if f not in kill and post_shard(cen[f])]
# лоскуты, торчащие из торца стола вправо (x > 0,655) позади ножки
def flap(f, c, MM): return (c.x < 0.70 and -0.75 < c.y < 0.08 and c.z < 0.79 and any((MM @ v.co).x > 0.655 for v in f.verts)) or \
    (0.58 < c.x < 0.70 and -0.56 < c.y < 0.08 and -0.01 < c.z < 0.60)
kill += [f for f in bm.faces if f not in kill and flap(f, cen[f], M)]
# UV подложки: самый ровный тёмно-серый кусок атласа среди граней задней стенки этой ниши
img = [n.image for n in ob.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE'][0]
IW, IH = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(IH, IW, 4)[..., :3]
best = None
for f in kill:
    if (N3 @ f.normal).normalized().y > -0.8: continue
    uv = sum((Vector(l[uvl].uv) for l in f.loops), Vector((0, 0))) / len(f.loops)
    x, y = int(uv.x * IW) % IW, int(uv.y * IH) % IH
    win = px[max(0, y - 24):y + 24, max(0, x - 24):x + 24]
    if win.size == 0: continue
    lum, sd = float(win.mean()), float(win.std())
    if 0.08 < lum < 0.4 and (best is None or sd < best[0]): best = (sd, lum, uv.copy())
assert best, 'нет ровного куска стенки'
yw = 0.02; mi = kill[0].material_index
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
D = 12 / IW                                     # пятно 12 px на всю подложку — ровный цвет с лёгкой живостью

X0, X1, Z0, Z1, NX, NZ = 0.63, 1.235, 0.0, 0.80, 2, 2
yb = yw + 0.01
grid = [[bm.verts.new(Mi @ Vector((X0 + (X1 - X0) * i / NX, yb, Z0 + (Z1 - Z0) * j / NZ))) for j in range(NZ + 1)] for i in range(NX + 1)]
for i in range(NX):
    for j in range(NZ):
        vs = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]   # нормаль к −y (вперёд)
        f = bm.faces.new(vs); f.material_index = mi; f.smooth = False
        for l in f.loops:
            w = M @ l.vert.co; l[uvl].uv = (best[2].x + D * ((w.x - X0) / (X1 - X0) - 0.5), best[2].y + D * ((w.z - Z0) / (Z1 - Z0) - 0.5))
# торец стола позади ножки: глухая стенка тумбы x = 0,648, y −0,57…0,02, z 0…0,62 (у стены до 0,80), лицом вправо (+x);
# UV — ровный кусок тёмной стали самой ножки (грань ножки лицом +x)
vs0 = bpy.data.objects['vise']; MV0 = vs0.matrix_world; leg = None
for p in vs0.data.polygons:
    c = MV0 @ p.center; n = (MV0.to_3x3() @ p.normal).normalized()
    if n.x > 0.8 and 0.55 < c.x < 0.66 and 0.15 < c.z < 0.55 and c.y < -0.55:
        uv = sum((Vector(vs0.data.uv_layers.active.data[li].uv) for li in p.loop_indices), Vector((0, 0))) / p.loop_total
        x, y = int(uv.x * IW) % IW, int(uv.y * IH) % IH; win = px[max(0, y - 16):y + 16, max(0, x - 16):x + 16]
        if win.size and (leg is None or win.std() < leg[0]): leg = (float(win.std()), float(win.mean()), uv.copy())
assert leg, 'нет грани ножки'
EX = 0.648
for EY0, EY1, EZ1 in ((-0.57, -0.15, 0.62), (-0.15, 0.02, 0.80)):     # у стены — до верха столешницы, там её торец порван
    ev = [[bm.verts.new(Mi @ Vector((EX, EY0 + (EY1 - EY0) * i / 2, EZ1 * j / 2))) for j in range(3)] for i in range(3)]
    for i in range(2):
        for j in range(2):
            f = bm.faces.new([ev[i][j], ev[i + 1][j], ev[i + 1][j + 1], ev[i][j + 1]]); f.material_index = mi; f.smooth = False   # y×z → +x
            for l in f.loops:
                w = M @ l.vert.co; l[uvl].uv = (leg[2].x + D * ((w.y + 0.57) / 0.59 - 0.5), leg[2].y + D * (w.z / 0.8 - 0.5))
bm.normal_update()
bm.to_mesh(ob.data); bm.free(); ob.data.update()
print('WB5NOOK leg patch sd/lum', round(leg[0], 3), round(leg[1], 3))
# те же лоскуты в узле vise (в него при разделении попал и торец стола)
vs = bpy.data.objects['vise']; MV = vs.matrix_world.copy(); vb = bmesh.new(); vb.from_mesh(vs.data)
vk = [f for f in vb.faces if flap(f, MV @ f.calc_center_median(), MV)]
bmesh.ops.delete(vb, geom=vk, context='FACES'); vb.to_mesh(vs.data); vb.free(); vs.data.update()
print('WB5NOOK vise flaps', len(vk))
for m in bpy.data.materials: m.use_backface_culling = False
tri = sum(len(p.vertices) - 2 for o in bpy.context.scene.objects if o.type == 'MESH' for p in o.data.polygons)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
print('WB5NOOK killed', len(kill), 'patch sd/lum', round(best[0], 3), round(best[1], 3), 'uv', tuple(round(v, 4) for v in best[2]), 'total tris', tri)

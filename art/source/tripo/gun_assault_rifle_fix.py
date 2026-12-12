"""Штурмовая винтовка-булпап gun_assault_rifle: 0,95 м, дуло к −Y, правый бок (окно выброса) к −X.
d = y − y_min — от дула. Ось ствола x −0,0085, z 0,265.
Узел mag (магазин позади рукояти, вынимается вниз; начало — середина верхнего торца).
Точки: grip_r (начало координат), grip_l, muzzle, eject, stow; точка mag — начало узла mag.

Что было (2026-12-12, Tripo по картинке, после finish.py rot 180, длина 0,95): торец ствола торчит из кожуха на 8,6 см
и толщиной 4,7 см; на кожухе два ряда по три прорези с каждого бока (верхний сквозной, нижний до ствола) и мушка
(d 9–13); на коробке горб d 57–64; на правом боку два паза — окно выброса над магазином (d 64–76) и второй над рукоятью
(d 38–50); магазин 16 см вниз; ширина 0,146 (кожух 13 см, коробка 10 см).
ТЗ (fix_ru «После картинки»): магазин укоротить до 10 см вниз (узел mag); торец ствола 4 см из кожуха; заделать второй
паз над рукоятью, окно выброса одно над магазином; срезать мушку на кожухе и выступ на коробке; по три прорези на боку.
Что сделано:
- нижний ряд прорезей кожуха с обоих боков и паз над рукоятью вырезаны и залатаны заподлицо, латка — цвет своего бока
  (медиана соседнего участка) в свободной клетке атласа;
- мушка срезана по верх кожуха, горб коробки — по верх коробки, срезы закрыты;
- торец ствола: d 0–8,6 сжат в 0–4, толщина ×0,6 (2,8 см); кожух растянут до d 4–36 (по записи);
- магазин отделён по низу шахты (z 0,155) и сжат по высоте: низ на z 0,06 (10 см под шахтой), донце сохранено;
- ширина: кожух ×0,7, коробка ×0,85 к оси (запись 0,08).
brun.sh finish.py gun_assault_rifle → brun.sh gun_assault_rifle_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, check_open
from tools8a_kit import decimate_to, nodes_out, bbox, section, tex_image, tex_pixels
from paint_kit import texels
from fix_kit import finish
from guns6_kit import close, FreeAtlas

ID = 'gun_assault_rifle'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
Y0 = min(v.co.y for v in bm.verts)
D = lambda c: c.y - Y0
Yd = lambda d: d + Y0
XB, ZB = -0.0085, 0.265
uvl = bm.loops.layers.uv.active

# ================================================================ цвета боков для латок
img = tex_image(mat); px0 = tex_pixels(img); H, W = px0.shape[:2]
def med(sel):
    ys, xs, P, N = texels(bm, [f for f in bm.faces if sel(f.calc_center_median(), f.normal)], W, H)
    return np.median(px0[ys, xs, :3], 0)
COL = {'body': med(lambda c, n: 0.52 < D(c) < 0.62 and 0.26 < c.z < 0.31 and n.x < -0.8),
       'shr_r': med(lambda c, n: 0.11 < D(c) < 0.33 and 0.222 < c.z < 0.255 and n.x < -0.8),
       'shr_l': med(lambda c, n: 0.11 < D(c) < 0.33 and 0.222 < c.z < 0.255 and n.x > 0.8)}
print('COL', {k: v.round(3) for k, v in COL.items()})
AT = FreeAtlas(mat, [bm])
for k, v in COL.items(): AT.alloc(k, 1, 1); AT.fill(k, v)
AT.save(mat, ID)

# ================================================================ прорези и паз — вырезать и залатать заподлицо
def plug(d0, d1, z0, z1, xs, cell):
    box = lambda c: d0 < D(c) < d1 and z0 < c.z < z1 and xs(c.x)
    near = lambda c: d0 - 0.01 < D(c) < d1 + 0.01 and z0 - 0.01 < c.z < z1 + 0.01 and xs(c.x)
    for co, no in (((0, Yd(d0), 0), (0, 1, 0)), ((0, Yd(d1), 0), (0, 1, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))):
        cut(bm, co, no, near)
    dead = [f for f in bm.faces if box(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    E = [e for e in bm.edges if len(e.link_faces) == 1 and near((e.verts[0].co + e.verts[1].co) / 2)]
    new = bmesh.ops.holes_fill(bm, edges=E, sides=0)['faces']
    new = bmesh.ops.triangulate(bm, faces=new)['faces'] if new else []
    for f in new:
        for l in f.loops: l[uvl].uv = AT.uv(cell, 0.5, 0.5)
    print('PLUG', cell, 'd', d0, d1, 'removed', len(dead), 'patch', len(new))
plug(0.373, 0.509, 0.278, 0.316, lambda x: x < -0.02, 'body')         # паз над рукоятью
plug(0.110, 0.325, 0.260, 0.280, lambda x: x < XB - 0.034, 'shr_r')   # нижний ряд прорезей, правый бок
plug(0.110, 0.325, 0.260, 0.280, lambda x: x > XB + 0.034, 'shr_l')   # нижний ряд прорезей, левый бок

# ================================================================ мушка и горб — срезать
for zc, d0, d1 in ((0.3400, 0.085, 0.140), (0.3315, 0.565, 0.645)):
    cut(bm, (0, 0, zc), (0, 0, 1), lambda c: d0 - 0.005 < D(c) < d1 + 0.005 and abs(c.z - zc) < 0.03)
    old = take(bm, lambda c, f: d0 < D(c) < d1 and c.z > zc + 0.0003)
    lo, hi = bbox(old); print('BUMP removed', len(old.faces), 'd', round(lo.y - Y0, 3), round(hi.y - Y0, 3), 'z', round(lo.z, 3), round(hi.z, 3)); old.free()

# ================================================================ магазин — отдельно
ZM = 0.155
cut(bm, (0, 0, ZM), (0, 0, 1), lambda c: 0.60 < D(c) < 0.80 and abs(c.z - ZM) < 0.03)
mag = take(bm, lambda c, f: 0.60 < D(c) < 0.80 and c.z < ZM)
ml, mh = bbox(mag); print('MAG d', round(ml.y - Y0, 3), round(mh.y - Y0, 3), 'z', round(ml.z, 3), round(mh.z, 3))
close(bm, 'Body'); close(mag, 'mag')
mz0 = ml.z
for v in mag.verts:   # донце (нижние 2,5 см) поднять целиком, тело магазина сжать
    v.co.z = float(np.interp(v.co.z, [mz0, mz0 + 0.025, ZM], [0.06, 0.085, ZM]))

# ================================================================ ствол короче и тоньше, кожух до 4 см
for v in bm.verts:
    if D(v.co) < 0.088:
        v.co.x = XB + (v.co.x - XB) * 0.6; v.co.z = ZB + (v.co.z - ZB) * 0.6
for b in (bm, mag):
    for v in b.verts:
        v.co.y = Yd(float(np.interp(D(v.co), [0, 0.086, 0.355, 1.0], [0, 0.040, 0.360, 1.0])))

# ================================================================ уже: кожух ×0,7, коробка ×0,85
for b in (bm, mag):
    for v in b.verts:
        s = float(np.interp(D(v.co), [0.35, 0.37], [0.70, 0.85]))
        if D(v.co) < 0.035: s = 1.0
        v.co.x = XB + (v.co.x - XB) * s

for b in (bm, mag):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
check_open('Body', bm); check_open('mag', mag)

# ================================================================ точки, узлы, выгрузка
gc, gs = section(bm, 0.12, lambda p: 0.42 < D(p) < 0.60)
print('GRIP section z 0.12 d', round(gc.y - Y0, 3), 'x', round(gc.x, 3), 'size', [round(x, 3) for x in gs])
ml, mh = bbox(mag); mag_top = Vector(((ml.x + mh.x) / 2, (ml.y + mh.y) / 2, mh.z))
pts = {'grip_r': Vector((gc.x, gc.y, 0.12)),
       'grip_l': Vector((XB, Yd(0.20), 0.195)),          # под кожухом
       'muzzle': Vector((XB, Y0, ZB)),
       'eject': Vector((XB - 0.04, Yd(0.70), 0.29)),      # окно выброса справа над магазином
       'stow': Vector((XB, Yd(0.50), 0.26))}
print('PTS', {k: [round(x, 3) for x in v] for k, v in pts.items()})
nodes_out(root, {'Body': (bm, Vector((0, 0, 0))), 'mag': (mag, mag_top)}, pts, 'grip_r', [mat])
decimate_to(8000)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
PP = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(max(p[i] for p in PP) - min(p[i] for p in PP), 4) for i in range(3)])
finish(OUT)

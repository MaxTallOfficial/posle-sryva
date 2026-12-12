"""Самодельный пистолет-пулемёт gun_smg_homemade: 0,95 м, дуло к −Y, правый бок (блок управления, провода) к −X,
магазин торчит из левого бока к +X. d = y − y_min — от дула. Ось ствола x −0,1675, z 0,266.
Узел mag (магазин, вынимается влево по +X; начало — середина внутреннего торца у муфты).
Точки: grip_r (начало координат), grip_l, muzzle, eject, stow; точка mag — начало узла mag.

Что было (2026-12-12, Tripo по картинке, 8592 тр., после finish.py rot 180, длина 0,95): на правом боку четыре
провода — жёлтый и синий от серво к блоку управления, лишняя жёлтая петля из коробки за блок (d 57–61) и лишний синий
от блока к накладке (d 46–51); рукоять буро-серая; ширина с магазином 0,47 (магазин 25 см от муфты).
ТЗ (fix_ru «После картинки»): убрать два лишних провода, оставить по одному жёлтому и синему от серво к блоку;
рукоять в тёмную сталь, как магазин.
Что сделано:
- лишние провода срезаны вместе с боком коробки под ними (участки d 57,2–60,6 × z 21,2–27 и d 44,9–50,3 × z 21,1–23,8),
  дыры залатаны; латка — цвет бока коробки (медиана соседнего участка: низ и труба своим цветом) в свободной клетке атласа;
- рукоять (d 0,555–0,67 ниже z 0,19): цвет — медиана магазина, светотень рукояти сохранена;
- магазин отделён по x −0,015 (край муфты), срезы закрыты.
brun.sh finish.py gun_smg_homemade → brun.sh gun_smg_homemade_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, check_open
from tools8a_kit import decimate_to, nodes_out, bbox, section, tex_image, tex_pixels
from paint_kit import texels, smooth
from fix_kit import finish
from guns6_kit import close, lum, FreeAtlas
from tools8a_kit import save_tex
import tempfile

ID = 'gun_smg_homemade'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
Y0 = min(v.co.y for v in bm.verts)
D = lambda c: c.y - Y0
Yd = lambda d: d + Y0
XA, ZA = -0.1675, 0.266

# ================================================================ лишние провода: срезать и залатать бок
img = tex_image(mat); px0 = tex_pixels(img); H, W = px0.shape[:2]
def med(sel):
    ys, xs, P, N = texels(bm, [f for f in bm.faces if sel(f.calc_center_median())], W, H)
    return np.median(px0[ys, xs, :3], 0)
side_lo = med(lambda c: 0.60 < D(c) < 0.65 and 0.20 < c.z < 0.235 and c.x < -0.195)
side_hi = med(lambda c: 0.60 < D(c) < 0.65 and 0.245 < c.z < 0.30 and c.x < -0.195)
magc = med(lambda c: c.x > 0.0)
print('SIDE colour low', side_lo.round(3), 'high', side_hi.round(3), 'mag', magc.round(3))
ZONES = [(0.572, 0.606, 0.212, 0.270), (0.449, 0.503, 0.211, 0.238)]
inz = lambda c: c.x < -0.195 and any(d0 < D(c) < d1 and z0 < c.z < z1 for d0, d1, z0, z1 in ZONES)
for d0, d1, z0, z1 in ZONES:                      # ровные края латки
    for co, no in (((0, Yd(d0), 0), (0, 1, 0)), ((0, Yd(d1), 0), (0, 1, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))):
        cut(bm, co, no, lambda c: c.x < -0.19 and d0 - 0.01 < D(c) < d1 + 0.01 and z0 - 0.01 < c.z < z1 + 0.01)
dead = [f for f in bm.faces if inz(f.calc_center_median())]
bmesh.ops.delete(bm, geom=dead, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
print('WIRES removed faces', len(dead))
AT = FreeAtlas(mat, [bm])
AT.alloc('side', 1, 2)
AT.put('side', np.concatenate([np.tile(side_hi, (32, 32, 1)), np.tile(side_lo, (32, 32, 1))], 0))
E = [e for e in bm.edges if len(e.link_faces) == 1]
patch = bmesh.ops.holes_fill(bm, edges=E, sides=0)['faces']
patch = bmesh.ops.triangulate(bm, faces=patch)['faces']
uvl = bm.loops.layers.uv.active
for f in patch:
    for l in f.loops: l[uvl].uv = AT.uv('side', 0.5, 0.25 if l.vert.co.z > 0.241 else 0.75)
print('WIRES patch faces', len(patch), 'open left', sum(1 for e in bm.edges if len(e.link_faces) == 1))
# рукоять → тёмная сталь магазина
px = AT.px
GRIP = lambda c: 0.555 < D(c) < 0.67 and c.z < 0.19
ys, xs, P, N = texels(bm, [f for f in bm.faces if GRIP(f.calc_center_median())], W, H)
c = px[ys, xs, :3]; L_ = lum(c); m = float(np.median(L_))
print('GRIP was', np.median(c, 0).round(3))
px[ys, xs, :3] = np.clip(magc[None] * (L_ / m)[:, None], 0, 1)
AT.save(mat, ID)

# ================================================================ магазин → узел mag
XC = -0.015
cut(bm, (XC, 0, 0), (1, 0, 0), lambda c: abs(c.x - XC) < 0.03 and 0.33 < D(c) < 0.48)
mag = take(bm, lambda c, f: c.x > XC and 0.33 < D(c) < 0.48)
ml, mh = bbox(mag)
print('MAG d', round(ml.y - Y0, 3), round(mh.y - Y0, 3), 'x', round(ml.x, 3), round(mh.x, 3), 'z', round(ml.z, 3), round(mh.z, 3))
close(bm, 'Body'); close(mag, 'mag')
for b in (bm, mag):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
check_open('Body', bm); check_open('mag', mag)

# ================================================================ точки, выгрузка
gc, gs = section(bm, 0.10, lambda p: 0.55 < D(p) < 0.70)
print('GRIP section z 0.10 d', round(gc.y - Y0, 3), 'x', round(gc.x, 3), 'size', [round(x, 3) for x in gs])
mag_in = Vector((ml.x, (ml.y + mh.y) / 2, (ml.z + mh.z) / 2))
pts = {'grip_r': Vector((gc.x, gc.y, 0.10)),
       'grip_l': Vector((XA, Yd(0.22), 0.225)),          # под кожухом
       'muzzle': Vector((XA, Y0, ZA)),
       'eject': Vector((-0.212, Yd(0.40), 0.29)),
       'stow': Vector((XA, Yd(0.50), 0.25))}
print('PTS', {k: [round(x, 3) for x in v] for k, v in pts.items()})
nodes_out(root, {'Body': (bm, Vector((0, 0, 0))), 'mag': (mag, mag_in)}, pts, 'grip_r', [mat])
decimate_to(8000)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
PP = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(max(p[i] for p in PP) - min(p[i] for p in PP), 4) for i in range(3)])
finish(OUT)

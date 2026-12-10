"""Мостки (pier): сваи и перила вытянуты до высот записи, в банке — земля и черви, точка fish_spot на дальнем конце.

Что было не так (2026-12-10, сразу после Tripo и finish.py): сетка цельная, открытых краёв нет; сваи — ровно
четыре пары (y ≈ −2,3 / −0,65 / 0,65 / 2,25), на каждой паре поперечина, перила слева на четырёх столбиках, ведро
справа посередине, банка за ним — всё по записи. Но при длине 5 м (size_m) модель низкая: настил на 1,05 м,
сваи под ним ~1 м, перила на 0,66 м над настилом, всего 1,71 м; по записи (note) настил вровень с берегом, вода
на 1 м ниже, сваи 1,45 м вниз, перила 0,95 м вверх — всего 2,4 м. Банка пустая, а по Каталогу она «с червями».
Что сделано:
- высоты по записи без растяжения настила, поперечин, ведра и банки: всё ниже низа поперечин (z < 0,60) растянуто
  по высоте ×1,667, всё выше поднято на 0,40 м — настил теперь на 1,46 м (0,61 высоты); у перил (x < −0,45, выше
  настила) растянут только отрезок столбиков между настилом и брусом перил (1,07…1,50 м) ×1,674, брус и верх
  столбиков подняты — перила на 0,95 м над настилом; высота модели 2,40 м;
- в банке: земля (диск чуть ниже кромки) и четыре червя дугами из земли, Ø 3 см (вещь крупнее настоящей,
  как и ведро) — узел worms; текстуры — вырезки червя и земли из concept.png наживки res_worms (атлас
  pier_worms_tex.png);
- точка fish_spot — на дальнем (заднем, +Y) конце настила посередине ширины, на досках; повёрнута на 180°:
  её −Y (перед героя, как у всех моделей) смотрит на воду, в +Y.
Ширина 1,48 м вместо 2 м записи — так нарисовано на картинке (несостыковка, не растягивал).
brun.sh pier_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import *

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
TEX = H + '/pier_worms_tex.png'
Z1, K1 = 0.60, 1.0 / 0.60          # ниже низа поперечин: растянуть до +0,40 на Z1
DZ = 0.40
ZD, ZR, XR = 1.07, 1.50, -0.45     # верх настила, низ бруса перил, перила левее XR
KR = (ZR - ZD + 0.29) / (ZR - ZD)

bpy.ops.wm.read_factory_settings(use_empty=True)
R = build_atlas('res_worms', (256, 256), {'worm': ((0, 0, 128, 256), (558, 400, 622, 478), 1.15),
                                          'soil': ((128, 0, 256, 256), (330, 560, 450, 640), 0.9)}, TEX)
bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['pier']; body = bpy.data.objects['Body']; me = body.data

# --- банка до сдвига: вершины справа за ведром, выше настила
V = np.array([v.co[:] for v in me.vertices])
cm = (V[:, 0] > 0.3) & (V[:, 1] > 0.0) & (V[:, 1] < 0.45) & (V[:, 2] > ZD + 0.06)
can = V[cm]; ctop = can[:, 2].max(); rim = can[can[:, 2] > ctop - 0.03]
cc = (rim[:, :2].min(0) + rim[:, :2].max(0)) / 2; crad = (rim[:, 0].max() - rim[:, 0].min() + rim[:, 1].max() - rim[:, 1].min()) / 4
print('CAN', cc.round(3), round(ctop, 3), round(crad, 3), len(can))

# --- высоты
for v in me.vertices:
    z = v.co.z
    if z < Z1: v.co.z = z * (Z1 + DZ) / Z1
    elif v.co.x < XR and z > ZD:
        v.co.z = ZD + DZ + (min(z, ZR) - ZD) * KR + max(z - ZR, 0.0)
    else: v.co.z = z + DZ
me.update()
V = np.array([v.co[:] for v in me.vertices]); print('HEIGHT', round(V[:, 2].max(), 3))

# --- земля и черви в банке
ctop += DZ; soil_z = ctop - 0.03; rs = crad * 0.82
bm = bmesh.new(); random_ = np.random.RandomState(4)
ring = [bm.verts.new((cc[0] + rs * math.cos(2 * math.pi * k / 16), cc[1] + rs * math.sin(2 * math.pi * k / 16),
                      soil_z + 0.004 * math.sin(3 * k))) for k in range(16)]
mid = bm.verts.new((cc[0], cc[1], soil_z + 0.008)); sf = []
for k in range(16): sf.append(bm.faces.new((mid, ring[k], ring[(k + 1) % 16])))
uv_planar(bm, sf, R, 'soil', 2.2 * rs, origin=(cc[0], cc[1], 0), tile=False)
lay = bm.loops.layers.uv.active
WR = 0.015                                   # радиус червя
for j, (ang, h, span) in enumerate(((0.3, 0.06, 0.6), (2.0, 0.08, 0.55), (3.6, 0.055, 0.65), (5.0, 0.07, 0.5))):
    c0 = Vector((cc[0] + 0.45 * rs * math.cos(ang), cc[1] + 0.45 * rs * math.sin(ang), soil_z - 0.01))
    d = Vector((math.cos(ang + 1.3), math.sin(ang + 1.3), 0)) * span * rs
    pts = [c0 - d * 0.5, c0 - d * 0.45 + Vector((0, 0, h * 0.6)), c0 + Vector((0, 0, h)), c0 + d * 0.4 + Vector((0, 0, h * 0.7)),
           c0 + d * 0.55 + Vector((0, 0, h * 0.25))]
    path = catmull(pts, 2)
    n = len(path); rf = lambda i: WR * (0.55 + 0.45 * math.sin(math.pi * min(max(i / (n - 1), 0.08), 0.92)))
    side, cap, L, rings = tube(bm, path, WR, 6, True, rf)
    idx = {v: (i, k) for i, r in enumerate(rings) for k, v in enumerate(r)}
    for f in side + cap:
        ks = [idx[l.vert][1] for l in f.loops]
        for l in f.loops:
            i, k = idx[l.vert]
            if k == 0 and max(ks) == 5: k = 6
            l[lay].uv = uvr(R, 'worm', k / 6, (L[i] / L[-1]) if f in side else 0.5)
    tri(bm, cap)
mat = tex_mat('pier_worms', TEX, rough=0.5)
worms = to_object(bm, 'worms', [mat], root, (cc[0], cc[1], soil_z))

# --- fish_spot: дальний конец настила посередине, перед героя (−Y) к воде
deck = V[(V[:, 2] > ZD + DZ - 0.15) & (V[:, 2] < ZD + DZ + 0.03) & (V[:, 0] > XR + 0.1)]
ytop = V[(V[:, 2] > ZD + DZ - 0.15) & (V[:, 2] < ZD + DZ + 0.03)][:, 1].max()
xs = V[(V[:, 2] > ZD + DZ - 0.15) & (V[:, 2] < ZD + DZ + 0.03)][:, 0]; xm = (xs.min() + xs.max()) / 2
zt = float(np.percentile(deck[deck[:, 1] > ytop - 0.6][:, 2], 95))
fs = point('fish_spot', root, (xm, ytop - 0.35, zt)); fs.rotation_euler = (0, 0, math.pi)
finish(OUT)

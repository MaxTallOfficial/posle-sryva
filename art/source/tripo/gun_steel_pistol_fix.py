"""Стальной пистолет gun_steel_pistol: 26 × 18 × 5 см, ствол к −Y, правый бок (окно выброса) к −X.
Узлы slide (затвор, откатывается назад по +Y), mag (пятка магазина, выходит вниз вдоль рукояти);
точки grip_r (начало координат), muzzle, eject, stow; точки slide и mag — начала одноимённых узлов.

Что было (2026-12-11, Tripo по мультивиду, 7798 тр., после finish.py rot 90, длина 0,26):
- сетка цельная, без дыр; 4 болта (по 2 на боку), окно выброса только справа (y −0,024…0,019, z 0,150–0,170),
  мушка медная, целик тёмный; рукоять тёмная металлическая с насечкой; кривизны по ширине нет
  (сечения симметричны и ровны по длине), но ширина 4,7 см при 5 по записи;
- затвор и рама слиты в одну оболочку (шов на z ≈ 0,1375), пятка магазина — тоже.
Что сделано:
- ширина ×1,068 → 5,0 см (по X, без изменения длины и высоты);
- текстура: весь металл обесцвечен (серый, без ржавых пятен), целик перекрашен в медь мушки с сохранением светотени;
- затвор отрезан плоскостью z 0,1375 (вместе с мушкой и целиком), пятка магазина — плоскостью по стыку
  с рукоятью (наклон 7,4°); срезы закрыты заплатами цвета соседнего металла;
- упрощение до 8000 тр. внутри скрипта (сетка сварена, швы UV не рвутся).
brun.sh finish.py gun_steel_pistol → brun.sh gun_steel_pistol_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from split_kit import UVSource, check_open
from fix_kit import finish

ID = 'gun_steel_pistol'
TRIPO = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo')
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
check_open('welded', bm)

# --- ширина -----------------------------------------------------------------------------------------------------------
lo, hi = bbox(bm); kx = 0.05 / (hi.x - lo.x)
for v in bm.verts: v.co.x *= kx
lo, hi = bbox(bm); print('SIZE', [round(x, 4) for x in hi - lo])

# --- текстура: серый металл, медный целик ------------------------------------------------------------------------------
img = tex_image(mat); TW, TH = img.size; px = tex_pixels(img).copy(); src = px.copy()
ZS = 0.1745                                                     # выше верха затвора — только мушка и целик
front = [f for f in bm.faces if f.calc_center_median().z > ZS and f.calc_center_median().y < -0.08]
rear = [f for f in bm.faces if f.calc_center_median().z > ZS and f.calc_center_median().y > 0.05]
print('SIGHTS faces', len(front), len(rear))
mf, mr = raster(bm, front, TW, TH), raster(bm, rear, TW, TH)
lum = px[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
px[..., :3] = lum[..., None] + (px[..., :3] - lum[..., None]) * 0.12    # почти серый
px[mf, :3] = src[mf, :3]                                        # мушка как была
cu = src[mf, :3].mean(0); lf = lum[mf].mean(); lr = lum[mr].mean()
px[mr, :3] = np.clip(cu[None, :] * (lum[mr] / max(lr, 1e-3))[:, None], 0, 1)   # медь с тенями целика
print('COPPER', [round(float(x), 3) for x in cu], 'lum front/rear', round(float(lf), 3), round(float(lr), 3))
save_tex(mat, px, f'{TRIPO}/{ID}/{ID}_tex.jpg')

# --- узлы -------------------------------------------------------------------------------------------------------------
uvs = UVSource(bm)
ZC, YR = 0.1375, 0.113                                          # шов затвор/рама; зад затвора y 0,111
cut(bm, (0, 0, ZC), (0, 0, 1), lambda c: c.y < YR)
slide = take(bm, lambda c, f: c.z > ZC and c.y < YR)
cap(slide, uvs, Vector((-0.02, 0.05, 0.141)), 'slide')
cap(bm, uvs, Vector((-0.02, 0.05, 0.133)), 'frame')
MP, MN = Vector((0, 0.054, 0.0115)), Vector((0, -0.129, 1)).normalized()   # стык пятки и рукояти
cut(bm, MP, MN, lambda c: c.z < 0.035 and c.y > 0.03)
mag = take(bm, lambda c, f: c.z < 0.035 and c.y > 0.03 and (c - MP).dot(MN) < 0)
cap(mag, uvs, Vector((-0.01, 0.08, 0.008)), 'mag')
cap(bm, uvs, Vector((-0.015, 0.08, 0.02)), 'grip')
for n, b in (('slide', slide), ('mag', mag), ('Body', bm)): check_open(n, b)

# --- точки ------------------------------------------------------------------------------------------------------------
cg, sg = section(bm, 0.06, lambda p: p.y > 0.03)
ymin = min(v.co.y for v in slide.verts)
M = [v.co for v in slide.verts if v.co.y < ymin + 0.004]
zm = (min(p.z for p in M) + max(p.z for p in M)) / 2
slo, shi = bbox(slide); mlo, mhi = bbox(mag)
pts = {'grip_r': Vector((0, cg.y, 0.06)), 'muzzle': Vector((0, ymin, zm)),
       'eject': Vector((lo.x, -0.002, 0.160)), 'stow': Vector((0, 0.0, 0.11))}
print('POINTS', {k: [round(x, 4) for x in v] for k, v in pts.items()}, 'grip', [round(x, 4) for x in sg])
parts = {'Body': (bm, Vector((0, 0, 0))),
         'slide': (slide, Vector((0, (slo.y + shi.y) / 2, ZC))),
         'mag': (mag, Vector((0, (mlo.y + mhi.y) / 2, mhi.z)))}
nodes_out(root, parts, pts, 'grip_r', [mat])
decimate_to(8000)
finish(OUT)

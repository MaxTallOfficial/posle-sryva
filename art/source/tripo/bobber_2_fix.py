"""Поплавок bobber_2: тело 4 см в ширину, граница цветов посередине высоты тела, антенна 0,5 см; точка line.

Что было не так (2026-12-11, после Tripo и finish.py, fix_ru «После картинки»):
- Tripo повторил пропорции картинки: при высоте 20 см тело 6,1 см в ширину (по записи 4), антенна ~0,9 см
  (по записи 0,5) и стоит со сдвигом 3 мм от оси;
- тело кончается на 15,3 см (по записи 16), граница белого и оранжевого на 8,1 см.
- Сетка цельная, без дыр и обрывков; частей не пропало.
Что сделано (плавная деформация по высоте, tools8a_kit.warp; текстура едет вместе с гранями):
- тело по X и Y ×0,656 (6,1 → 4 см); по высоте граница остаётся на 8 см, верх тела 15,3 → 16 см;
- антенна 16–20 см, по X и Y до 0,5 см, поставлена на ось тела;
- граница цветов: сетка разрезана плоскостью z 8 см; в текстуре пиксели под гранями ниже среза — белые, выше —
  оранжевые (цвет — медиана верных пикселей, светотень — яркость пикселя к медиане его прежнего цвета, ×0,5); текстура bobber_2_base.jpg. У Tripo сзади и слева оранжевое спускалось почти до низа;
- точка line — низ тела (леска привязывается к нижнему концу); начало — низ по центру.
brun.sh finish.py bobber_2 → brun.sh bobber_2_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
H_DIR = os.path.dirname(os.path.abspath(__file__)); ZB = 0.08
root, body, bm = load(SRC, 'bobber_2'); mat = body.data.materials[0]

lo, hi = bbox(bm); print('IN', [round(x, 4) for x in lo], [round(x, 4) for x in hi])
c_ant, s_ant = section(bm, 0.18); print('ANT', [round(x, 4) for x in c_ant], [round(x, 4) for x in s_ant])
c_body, s_body = section(bm, 0.085); print('BODY', [round(x, 4) for x in c_body], [round(x, 4) for x in s_body])
K = 0.04 / max(s_body.x, s_body.y)
KA = 0.005 / max(s_ant.x, s_ant.y)
dx, dy = -(c_ant.x - c_body.x) * KA, -(c_ant.y - c_body.y) * KA     # антенна на ось
warp(bm, [(0.0, 0.0, K, K), (0.081, 0.080, K, K), (0.1500, 0.1585, K, K),
          (0.1535, 0.1610, KA, KA, dx, dy), (0.2, 0.2, KA, KA, dx, dy)], (c_body.x, c_body.y))
# --- граница цветов: ровно на 8 см со всех сторон (сзади и сбоку у Tripo оранжевое спускалось почти до низа)
cut(bm, (0, 0, ZB), (0, 0, 1))
img = tex_image(mat); px = tex_pixels(img); H, W = px.shape[:2]
mb = raster(bm, [f for f in bm.faces if f.calc_center_median().z < ZB], W, H)
ma = raster(bm, [f for f in bm.faces if f.calc_center_median().z > ZB], W, H)
rgb = px[..., :3]; sat = (rgb.max(-1) - rgb.min(-1)) / np.maximum(rgb.max(-1), 1e-4); lum = rgb.mean(-1)
wok, ook = mb & ~ma & (sat < 0.25), ma & ~mb & (sat > 0.5)
Wm, Om = np.median(rgb[wok], 0), np.median(rgb[ook], 0); Lw, Lo = np.median(lum[wok]), np.median(lum[ook])
fb, fa = mb & ~ma, ma & ~mb                   # вся нижняя половина — белая, вся верхняя — оранжевая
def paint(m, ref):                            # цвет ref, светотень — яркость пикселя к медиане его прежнего цвета (×0,5)
    Lc = np.where(sat[m] > 0.3, Lo, Lw); k = 1 + 0.5 * (lum[m] / Lc - 1)
    return np.clip(ref[None] * k[:, None], 0, 1)
print('COLOR white', Wm.round(3), 'orange', Om.round(3), 'below', int(fb.sum()), 'above', int(fa.sum()))
rgb[fb] = paint(fb, Wm); rgb[fa] = paint(fa, Om)
px[..., :3] = rgb; save_tex(mat, px, H_DIR + '/bobber_2_base.jpg')
lo, hi = bbox(bm); print('OUT', [round(x, 4) for x in lo], [round(x, 4) for x in hi])
for z in (0.04, 0.08, 0.12, 0.155, 0.18):
    c, s = section(bm, z); print('SEC', z, [round(x, 4) for x in s])
pts = {'line': Vector((c_body.x, c_body.y, lo.z))}
nodes_out(root, {'Body': (bm, Vector((c_body.x, c_body.y, 0)))}, pts, None, [mat])
decimate_to(2000)                                   # бюджет; decimate.py по .glb рвёт сетку по швам UV
finish(OUT)

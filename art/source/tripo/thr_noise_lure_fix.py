"""Шумовая приманка thr_noise_lure: шайба детектора 18 см, батарея стоит крышкой вверх, две ленты; высота 0,11 м.

Что было не так (2026-12-12, после Tripo и finish.py, fix_ru «После картинки»):
- высота 9,7 см (по записи 11): батарея ниже эталона (23 : 9 : 18) — короб ~4 см под крышкой;
- дно шайбы целиком тёмно-бурое (~0,2): ленты под дном не видны, пластик снизу как грязь;
- пластик бежево-розовый (0,88 0,80 0,73), по fix_ru — тёпло-белый;
- нет знака корпорации (decals: кольцо с дугой).
Что сделано (сетка одна и та же, текстура едет с гранями; tools8a_kit.warp, paint_kit.texels):
- корпус батареи вытянут по высоте между верхом шайбы и крышкой (×1,32), крышка и клеммы сдвинуты без
  искажения — общая высота 0,11;
- дно выровнено в плоскость z 0 (у Tripo волнистое, тени треугольниками); острова UV дна у Tripo перекрываются — дно получило свою плоскую развёртку в пустом квадрате атласа
  (224 px) и роспись: две полосы ленты по тем же X, что ленты на верхе шайбы у переднего края (найдены по тёмным
  текселям), — полосы замкнуты под дном; остальное дно — тёпло-белый пластик, темнее верха (у земли);
- пластик шайбы (светлые тексели ниже верха шайбы, без синего LED и тёмной ленты) ×(1,06 1,11 1,12) — тёпло-белый;
- знак корпорации краской в атласе: кольцо Ø15 мм с дугой-«крышей» сзади, справа от правой ленты ближе к переду;
- точки: grip_r — край обода справа на середине высоты шайбы, led — середина синей линзы, fx_rings — центр
  верха шайбы; начало координат — середина дна (вещь лежит на земле).
brun.sh finish.py thr_noise_lure → brun.sh thr_noise_lure_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from paint_kit import texels, smooth, lum
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
import tempfile; TEX = os.path.join(tempfile.gettempdir(), 'thr_noise_lure_tex.jpg')
root, body, bm = load(SRC, 'thr_noise_lure'); mat = body.data.materials[0]
lo, hi = bbox(bm); ZD = 0.046; ZC = 0.087
warp(bm, [(0.0, 0.0, 1, 1), (ZD, ZD, 1, 1), (ZC, ZC + 0.11 - hi.z, 1, 1), (hi.z, 0.11, 1, 1)])
bm.normal_update()

img = tex_image(mat); px = tex_pixels(img).copy(); H, W = px.shape[:2]
F = list(bm.faces)
# ленты по тёмным текселям верха шайбы у переднего края (на ободе мешают тёмные прорези)
ys, xs, P, N = texels(bm, [f for f in F if f.normal.z > 0.6 and -0.082 < f.calc_center_median().y < -0.062
                            and f.calc_center_median().z < ZD + 0.003], W, H)
dark = lum(px[ys, xs]) < 0.3; X = P[dark, 0]
bands = [(np.percentile(X[X < 0], 3), np.percentile(X[X < 0], 97)), (np.percentile(X[X > 0], 3), np.percentile(X[X > 0], 97))]
print('BANDS', [[round(x, 4) for x in b] for b in bands])

# дно: у Tripo острова UV дна перекрываются (полосы по ним ломаются зубцами) — дно получает свою плоскую развёртку
# в пустом квадрате атласа и роспись по положению
BOT = [f for f in F if f.calc_center_median().z < 0.01 and (f.normal.z < -0.5 or (f.normal.z < 0.2 and f.calc_center_median().z < 0.004))]
print('BOTTOM z', round(max(v.co.z for f in BOT for v in f.verts if v.co.xy.length < 0.084), 4))
for v in {v for f in BOT for v in f.verts}:                 # дно Tripo волнистое (тени треугольниками) — в плоскость
    if v.co.xy.length < 0.084 and v.co.z < 0.008: v.co.z = 0.0
for f in BOT: f.smooth = not all(v.co.z == 0.0 for v in f.verts)   # плоское дно — ровная тень, без пятен от обода
bm.normal_update()
busy = raster(bm, [f for f in F if f not in set(BOT)], W, H)
S = 224; sat = np.pad(busy.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
best = None
for y0 in range(4, H - S - 4, 8):
    for x0 in range(4, W - S - 4, 8):
        if sat[y0 + S, x0 + S] - sat[y0, x0 + S] - sat[y0 + S, x0] + sat[y0, x0] == 0: best = (x0, y0); break
    if best: break
if not best: sys.exit('нет пустого квадрата в атласе')
x0, y0 = best; R = 0.0905; uvl = bm.loops.layers.uv.active
for f in BOT:
    for l in f.loops: l[uvl].uv = ((x0 + 2 + (l.vert.co.x + R) / (2 * R) * (S - 4)) / W, (y0 + 2 + (l.vert.co.y + R) / (2 * R) * (S - 4)) / H)
gy, gx = np.mgrid[0:S, 0:S]; X = (gx - 2) / (S - 4) * 2 * R - R; Y = (gy - 2) / (S - 4) * 2 * R - R
t = np.zeros_like(X)
for b0, b1 in bands: t = np.maximum(t, smooth(-0.0012, 0.0012, X - b0) * smooth(-0.0012, 0.0012, b1 - X))
r = np.hypot(X, Y); var = 1 + 0.05 * np.sin(X * 90 + 1.3) * np.sin(Y * 70 + 0.4) + 0.03 * np.sin((X + Y) * 160)
plastic = np.array([0.70, 0.67, 0.61]) * (0.84 + 0.16 * (r / R).clip(0, 1))[..., None]
tape = np.array([0.20, 0.20, 0.21]) * (1 + 0.08 * np.sin(Y * 220 + X * 30))[..., None]
px[y0:y0 + S, x0:x0 + S, :3] = ((plastic * (1 - t[..., None]) + tape * t[..., None]) * var[..., None]).clip(0, 1)
px[y0:y0 + S, x0:x0 + S, 3] = 1
print('BOTTOM square', best, S)

# тёпло-белый пластик
ys, xs, P, N = texels(bm, [f for f in F if f not in set(BOT) and f.calc_center_median().z < ZD + 0.002], W, H)
c = px[ys, xs, :3]; L = lum(c)
w = smooth(0.33, 0.48, L) * (c[:, 2] - c[:, 0] < 0.03) * (c[:, 0] - c[:, 2] < 0.25)
k = np.array([1.06, 1.11, 1.12])
px[ys, xs, :3] = (c * (1 + (k - 1) * w[:, None])).clip(0, 1)
blue = (c[:, 2] - c[:, 0] > 0.12) & (N[:, 2] > 0.3)
LED = Vector(P[blue].mean(0)) if blue.any() else Vector((0, -0.06, ZD))
print('LED', [round(x, 4) for x in LED], int(blue.sum()))

# знак корпорации: кольцо с дугой-«крышей»
CL = np.array([0.052, -0.035]); top = (N[:, 2] > 0.8)
d = np.hypot(P[:, 0] - CL[0], P[:, 1] - CL[1]); ang = np.degrees(np.arctan2(P[:, 0] - CL[0], P[:, 1] - CL[1]))
ring = smooth(0.0014, 0.0009, np.abs(d - 0.0065))
arc = smooth(0.0012, 0.0008, np.abs(d - 0.0105)) * smooth(62, 52, np.abs(ang))
m = np.maximum(ring, arc) * top * 0.85
c = px[ys, xs, :3]; ink = np.array([0.36, 0.37, 0.40]) * (lum(c) / 0.85).clip(0.7, 1.1)[:, None]
px[ys, xs, :3] = c * (1 - m[:, None]) + ink * m[:, None]
print('LOGO texels', int((m > 0.4).sum()))
save_tex(mat, px, TEX)

pts = {'grip_r': Vector((0.09, 0.0, 0.022)), 'led': LED, 'fx_rings': Vector((0.0, 0.0, ZD))}
nodes_out(root, {'Body': (bm, Vector((0, 0, 0)))}, pts, None, [mat])
me = bpy.data.objects['Body'].data                    # нормали Tripo свои (custom) — у плоского дна ставим (0, 0, -1)
CN = [Vector(c.vector) for c in me.corner_normals]
for p in me.polygons:
    if not p.use_smooth:
        for li in p.loop_indices: CN[li] = Vector((0, 0, -1))
me.normals_split_custom_set(CN)
finish(OUT)

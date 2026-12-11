"""Титановый топор tool_axe_3: паракорд 8 витков 3–30 см, полотно с вылетом 24 см и остриём на 76 см, трубка 5 см,
гильза 6,5 см, трубка матовый графит; узлы поломки head, haft_a, haft_b; точки grip_r, grip_l, blade, stow.

Что было (2026-12-11, после Tripo и finish.py, fix_ru «После картинки»): 0,367 × 0,135 × 0,9 м; паракорд 9 витков
6,9–30,6 см; трубка 7,1 × 7,8 см, гильза ~11 см; полотно от гильзы до конца 28,8 см, остриё на ~0,67 м;
трубка с сине-фиолетовым отливом, как полотно; сетка цельная — ломать нечем.
Что сделано:
- один виток паракорда вырезан (между тёмными бороздками на 19,6 и 22,0 см, по рисунку текстуры), верх опущен,
  срезы закрыты; затем по высоте: низ трубки 0–6,9 → 0–3 см, паракорд → 3–30 см (8 витков), выше — сдвиг;
- трубка с паракордом по X ×0,7 и Y ×0,64 вокруг оси: трубка ~5 см; гильза по X и Y ×0,6 (~6,5 см), крышка цела;
- полотно: от края гильзы по X ×0,85 (вылет ~24 см), по Y ×0,6; конец острия поднят до 0,76 м плавным сдвигом
  вверх, растущим к острию (квадратично от гильзы);
- трубка перекрашена в матовый графит (насыщенность пикселей под гранями трубки ×0,12, разброс яркости ×0,45 —
  нарисованные блики гаснут; паракорд не тронут);
- сетка разрезана под гильзой (только у трубки) и трубка пополам над паракордом; срезы закрыты;
- точки: grip_r — середина трубки (начало координат), grip_l — середина паракорда, blade — середина внешней дуги,
  stow — 0,6 длины; узлы head (шарнир — низ гильзы на оси), haft_a и haft_b (шарнир — место разлома на оси).
brun.sh finish.py tool_axe_3 → brun.sh tool_axe_3_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from axe7a_kit import wood_recolor
from fix_kit import finish, TRIPO

ID = 'tool_axe_3'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
L = 0.9
ca, sa = section(bm, 0.5); AX = Vector((ca.x, ca.y, 0)); RT = max(sa.x, sa.y) / 2
print('AXIS', [round(x, 4) for x in ca], [round(x, 4) for x in sa])
near = lambda c: (Vector((c.x, c.y, 0)) - AX).length < 0.07

# ---------------------------------------------------------------- один виток паракорда долой
G0, G1 = 0.196, 0.220; H = G1 - G0
split_z(bm, G0, near); split_z(bm, G1, near)
band = take(bm, lambda c, f: G0 < c.z < G1 and near(c)); band.free()
for v in bm.verts:
    if v.co.z > G1 - 1e-6: v.co.z -= H
cap(bm, name='cord gap')

# ---------------------------------------------------------------- гильза, полотно, трубка
lo, hi = bbox(bm); XT = max(bm.verts, key=lambda v: v.co.x).co.copy()
ZS = 0.735 - H                                       # низ гильзы (после выреза витка всё выше 0,22 опущено на H)
cs, ss = section(bm, 0.86 - H, lambda p: p.x < AX.x + 0.07)
XE = AX.x + 0.055                                    # край гильзы со стороны полотна (гильза ~11 см)
print('TIP', [round(x, 4) for x in XT], 'sleeve sec', [round(x, 4) for x in ss], 'XE', round(XE, 4))
def xmap(x):
    if x <= XE: return AX.x + (x - AX.x) * 0.6
    return AX.x + (XE - AX.x) * 0.6 + (x - XE) * 0.85
for v in bm.verts:
    p = v.co
    if p.x > XE + 0.002 or p.z >= ZS + 0.01:        # гильза и полотно
        k = 1.0
    elif p.z <= ZS - 0.01: k = 0.0                   # трубка
    else: k = (p.z - (ZS - 0.01)) / 0.02
    xh = xmap(p.x); yh = AX.y + (p.y - AX.y) * 0.6
    xt = AX.x + (p.x - AX.x) * 0.7; yt = AX.y + (p.y - AX.y) * 0.64
    v.co.x = xt + (xh - xt) * k; v.co.y = yt + (yh - yt) * k
# высота: низ 0–6,9 → 0–3 см, паракорд → 3–30, выше — сдвиг до 0,9
warp(bm, [(0.0, 0.0, 1, 1), (0.069, 0.03, 1, 1), (0.306 - H, 0.30, 1, 1), (L - H, L, 1, 1)], AX)
# остриё вверх до 0,76
XT2 = max(bm.verts, key=lambda v: v.co.x).co.copy(); XE2 = xmap(XE)
DZ = 0.76 - XT2.z; print('TIP after', [round(x, 4) for x in XT2], 'raise', round(DZ, 4))
for v in bm.verts:
    if v.co.x > XE2:
        t = (v.co.x - XE2) / (XT2.x - XE2); v.co.z += DZ * t * t

# ---------------------------------------------------------------- узлы
HB = 0.30 + (ZS - (0.306 - H)) * (L - 0.30) / (L - 0.306) - 0.005   # низ гильзы после сдвига по высоте
ZB = 0.45
split_z(bm, HB, lambda c: (Vector((c.x, c.y, 0)) - AX).length < 0.04); split_z(bm, ZB)
head = take(bm, lambda c, f: c.z > HB or c.x > XE2 + 0.003)
haft_a = take(bm, lambda c, f: c.z > ZB)
haft_b = bm
for n, b in (('head', head), ('haft_a', haft_a), ('haft_b', haft_b)): cap(b, name=n)

# ---------------------------------------------------------------- трубка: матовый графит
img = tex_image(mat); TW, TH = img.size; px = tex_pixels(img).copy()
m = raster(haft_a, list(haft_a.faces), TW, TH) | raster(haft_b, list(haft_b.faces), TW, TH)
rgb = px[..., :3]; tube = m & ~((rgb[..., 0] > rgb[..., 2] + 0.12) & (rgb[..., 0] > 0.25))   # паракорд — оранжевый
W_ = rgb[tube]; print('TUBE texels', len(W_), 'mean before', W_.mean(0).round(3))
wood_recolor(px, tube, sat=0.12, target=(0.24, 0.24, 0.25), k=0.5)
T = px[..., :3][tube]; Tm = T.mean(0); T = Tm + (T - Tm) * 0.45     # нарисованные блики и отлив — в полтона: матовая
px[..., :3][tube] = np.clip(T, 0, 1)
im = save_tex(mat, px, f'{TRIPO}/{ID}/{ID}_tex.jpg'); im.pack(); os.remove(f'{TRIPO}/{ID}/{ID}_tex.jpg')

for z in (0.02, 0.1, 0.25, 0.6):
    c, s = section(haft_b if z < ZB else haft_a, z); print('HAFT', z, [round(x, 4) for x in s] if s else None)
lo, hi = bbox(head); print('HEAD', [round(x, 4) for x in lo], [round(x, 4) for x in hi])
c, s = section(head, 0.85, lambda p: p.x < AX.x + 0.05); print('SLEEVE 0.85', [round(x, 4) for x in s])
# середина внешней дуги: точка полотна с наибольшим x + z на середине вылета
Bv = max((v.co for v in head.verts if v.co.x > XE2 + 0.08), key=lambda p: p.z + 0.3 * p.x)
pts = {'grip_r': Vector((AX.x, AX.y, 0.45 * L)), 'grip_l': Vector((AX.x, AX.y, 0.165)), 'blade': Bv.copy(),
       'stow': Vector((AX.x, AX.y, 0.6 * L))}
print('PTS', {n: [round(x, 3) for x in p] for n, p in pts.items()})
nodes_out(root, {'head': (head, Vector((AX.x, AX.y, HB))), 'haft_a': (haft_a, Vector((AX.x, AX.y, ZB))),
                 'haft_b': (haft_b, Vector((AX.x, AX.y, ZB)))}, pts, 'grip_r', [mat])
decimate_to(4000)
finish(OUT)

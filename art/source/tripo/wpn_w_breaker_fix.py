"""Тяжёлый пробойник wpn_w_breaker: 1,5 м стоймя по Z, низ z 0. Подвижных узлов нет.
Точки: grip_r (начало координат, нижняя обмотка), grip_l (верхняя обмотка), tip (верхнее остриё), stow.

Что было (2026-12-12, Tripo по картинке, после finish.py rot 0, высота 1,5): вещь сплющена по глубине картинки —
по X вдвое толще, чем по Y (древко 11×5 см, ширина 0,223); верхний наконечник 117–150, основание 12,6 см;
нижний 0–10, основание 9 см; на древке рыжие точки.
ТЗ (fix_ru «После картинки»): наконечники укоротить: верхний 125–150 см от низа, нижний 0–12,5 см; основание каждого
6 см при древке 5 см; рыжие точки с древка убрать.
Что сделано:
- X ×0,46 к оси — древко круглое 5 см, ширина по записи;
- верхний наконечник: основание сужено до 6 см, по высоте сжат в 125–150 (древко дотянуто);
- нижний наконечник: основание 6 см, длина как была (0–10,5);
- рыжие точки на голом древке закрашены медианой древка.
brun.sh finish.py wpn_w_breaker → brun.sh wpn_w_breaker_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, check_open
from tools8a_kit import decimate_to, nodes_out, tex_image, tex_pixels, save_tex
from paint_kit import texels
from fix_kit import finish
import tempfile

ID = 'wpn_w_breaker'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
SH = [v.co for v in bm.verts if 0.45 < v.co.z < 0.60]
XC = (min(c.x for c in SH) + max(c.x for c in SH)) / 2; YC = (min(c.y for c in SH) + max(c.y for c in SH)) / 2
print('AXIS', round(XC, 4), round(YC, 4))

# ================================================================ рыжие точки на голом древке (до правки формы — по старым зонам)
img = tex_image(mat); px = tex_pixels(img).copy(); H, W = px.shape[:2]
BARE = lambda c: (0.43 < c.z < 0.61) or (0.87 < c.z < 1.14)
ys, xs, P, N = texels(bm, [f for f in bm.faces if BARE(f.calc_center_median())], W, H)
c = px[ys, xs, :3]; m = np.median(c, 0)
chroma = c[:, 0] - c[:, 2]; bad = chroma > (m[0] - m[2]) + 0.035
px[ys[bad], xs[bad], :3] = m
print('DOTS shaft median', m.round(3), 'repainted', int(bad.sum()), 'of', len(ys))
save_tex(mat, px, os.path.join(tempfile.gettempdir(), f'{ID}_tex.jpg'))

# ================================================================ толщина: X к оси
for v in bm.verts: v.co.x = XC + (v.co.x - XC) * 0.46

# ================================================================ наконечники: основание 6 см
def narrow(sel, name):
    V = [v for v in bm.verts if sel(v.co)]
    mx = max(abs(v.co.x - XC) for v in V); my = max(abs(v.co.y - YC) for v in V)
    for v in V:
        v.co.x = XC + (v.co.x - XC) * 0.03 / mx; v.co.y = YC + (v.co.y - YC) * 0.03 / my
    print('TIP', name, 'was', round(2 * mx, 3), round(2 * my, 3))
narrow(lambda c: c.z > 1.17, "top")
narrow(lambda c: c.z < 0.098, "bottom")
# верхний наконечник 117–150 → 125–150
for v in bm.verts:
    if v.co.z > 1.17: v.co.z = float(np.interp(v.co.z, [1.17, 1.50], [1.245, 1.50]))

bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
check_open('Body', bm)

# ================================================================ точки, выгрузка
pts = {'grip_r': Vector((XC, YC, 0.27)),
       'grip_l': Vector((XC, YC, 0.75)),
       'tip': Vector((XC, YC, max(v.co.z for v in bm.verts))),
       'stow': Vector((XC, YC, 0.75))}
print('PTS', {k: [round(x, 3) for x in v] for k, v in pts.items()})
nodes_out(root, {'Body': (bm, Vector((0, 0, 0)))}, pts, 'grip_r', [mat])
decimate_to(8000)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
PP = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(max(p[i] for p in PP) - min(p[i] for p in PP), 4) for i in range(3)])
finish(OUT)

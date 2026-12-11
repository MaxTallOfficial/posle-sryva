"""Лесной топор tool_axe_2: топорище и обмотка 5 см, голова 6 см толщиной, дерево приглушено, клеймо на полотне;
узлы поломки head, haft_a, haft_b; точки grip_r, grip_l, blade, stow.

Что было (2026-12-11, после Tripo и finish.py, fix_ru «После картинки»): 0,255 × 0,152 × 0,8 м; топорище 8,1 × 6,5 см,
обмотка 9,5 см (по записи — сузить до 5); голова со щеками 9,2 см толщиной, с болтами 15 (по записи 6);
дерево ярко-оранжевое; клейма нет; сетка цельная — ломать нечем.
Что сделано:
- сетка разрезана под щеками (z 0,596, только у топорища) и топорище пополам (z 0,42, над обмоткой);
  срезы закрыты плоскими гранями цвета соседней поверхности (split_kit.cap);
- топорище с обмоткой по X и Y ×0,6 вокруг своей оси: дерево 4,9 × 3,9 см, обмотка ~5,7 см;
- голова по Y ×0,64: щёки 6 см, болты выступают по 1,5 см; ширина 24,8 см не тронута;
- дерево топорища: насыщенность −25 %, среднее к #966B49 (перекраска пикселей атласа под гранями топорища);
- клеймо кузнеца (вдавленный треугольник с наковальней, без букв) — в текстуре полотна с обеих сторон;
- точки: grip_r — середина топорища (начало координат), grip_l — низ обмотки, blade — середина лезвия,
  stow — 0,6 длины; узлы head (шарнир — низ щёк на оси), haft_a и haft_b (шарнир — место разлома на оси).
brun.sh finish.py tool_axe_2 → brun.sh tool_axe_2_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from axe7a_kit import wood_recolor, stamp, hit
from fix_kit import finish, TRIPO

ID = 'tool_axe_2'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
L = 0.8; HB = 0.596; ZB = 0.42
ca, sa = section(bm, 0.45); AX = Vector((ca.x, ca.y, 0)); RH = max(sa.x, sa.y) / 2 + 0.012
print('AXIS', [round(x, 4) for x in ca], [round(x, 4) for x in sa])
near = lambda c: (Vector((c.x, c.y, 0)) - AX).length < RH + 0.02
split_z(bm, HB, near); split_z(bm, ZB)
head = take(bm, lambda c, f: c.z > HB)
haft_a = take(bm, lambda c, f: c.z > ZB)
haft_b = bm
for n, b in (('head', head), ('haft_a', haft_a), ('haft_b', haft_b)): cap(b, name=n)

# ---------------------------------------------------------------- текстура: дерево и клеймо
img = tex_image(mat); TW, TH = img.size; px = tex_pixels(img).copy()
m = raster(haft_a, list(haft_a.faces), TW, TH) | raster(haft_b, list(haft_b.faces), TW, TH)
rgb = px[..., :3]; wood = m & (rgb[..., 0] > rgb[..., 2] + 0.08) & (rgb[..., 0] >= rgb[..., 1])
print('WOOD texels', wood_recolor(px, wood))

# ---------------------------------------------------------------- пропорции
for v in head.verts: v.co.y = AX.y + (v.co.y - AX.y) * 0.64
K = 0.6
for b in (haft_a, haft_b):
    for v in b.verts: v.co.x = AX.x + (v.co.x - AX.x) * K; v.co.y = AX.y + (v.co.y - AX.y) * K
for z in (0.1, 0.3, 0.5):
    c, s = section(haft_b if z < ZB else haft_a, z); print('HAFT', z, [round(x, 4) for x in s])
lo, hi = bbox(head); print('HEAD', [round(x, 4) for x in lo], [round(x, 4) for x in hi])
c, s = section(head, 0.69); print('HEAD sec 0.69', [round(x, 4) for x in s])

pts = {'grip_r': Vector((AX.x, AX.y, 0.45 * L)), 'grip_l': Vector((AX.x, AX.y, 0.08)),
       'blade': Vector((hi.x - 0.01, AX.y, 0.69)), 'stow': Vector((AX.x, AX.y, 0.6 * L))}
print('PTS', {n: [round(x, 3) for x in p] for n, p in pts.items()})
O = pts['grip_r'].copy()
objs = nodes_out(root, {'head': (head, Vector((AX.x, AX.y, HB))), 'haft_a': (haft_a, Vector((AX.x, AX.y, ZB))),
                 'haft_b': (haft_b, Vector((AX.x, AX.y, ZB)))}, pts, 'grip_r', [mat])
decimate_to(4000)
# клеймо — по уже упрощённой сетке: после упрощения треугольники берут из текстуры другие тексели
from axe7a_kit import obj_bm
hb = obj_bm(objs['head'])
for sgn in (-1, 1):                                   # полотно: середина вылета, чуть выше середины щёк
    p, n = hit(hb, (0.065 - O.x, sgn * 0.5, 0.695 - O.z), (0, -sgn, 0))
    print('STAMP', sgn, [round(x, 4) for x in p] if p else None, stamp(px, hb, p, n) if p else 0)
im = save_tex(mat, px, f'{TRIPO}/{ID}/{ID}_tex.jpg'); im.pack(); os.remove(f'{TRIPO}/{ID}/{ID}_tex.jpg')
finish(OUT)

"""Кирка tool_pick_2: сплошная передняя щека с нижним болтом на ней, брус 50 см, топорище и обмотка 5–5,5 см,
дерево приглушено к #966B49, клеймо кузнеца на светлой стали; узлы head, haft_a, haft_b; точки grip_r, grip_l, tip, stow.

Что было (2026-12-11, после Tripo и finish.py, fix_ru «После картинки»): 0,635 × 0,166 × 0,9 м; передняя щека — две
полосы по бокам с вырезом над топорищем (x −5,5…+1,5 см, z 0,66–0,77), нижний болт на дереве; брус 62,5 см;
топорище 9 × 7,7 см; дерево рыжее; сетка цельная.
Что сделано:
- вырез закрыт пластиной (коробка с фаской 4 мм) вровень с щекой и с её наклоном; UV пластины — с боковых полос щеки
  (вся — с полоски 3 см середины левой щеки: один остров UV, иначе после упрощения UV тянутся через атлас), т. е. та же тёмная сталь с картинки;
- нижний болт: копия верхнего (грани с UV) опущена на 11 см, на пластину; старый болт остался под пластиной;
- брус сжат по X к оси топорища вне щёк (|dx| > 6,5 см) до 50 см во всю ширину; щёки, остриё и долото — формой целы;
- топорище ниже щёк по X ×0,58 и Y ×0,68, обмотка (до 0,31 м) по X ×0,5 и Y ×0,56 (переход 0,65–0,664 м, сразу под щеками): ~5,3 см;
- дерево: насыщенность ×0,75 и сдвиг к #966B49 (бирюза обмотки не тронута);
- клеймо кузнеца (треугольник с наковальней, 18 мм) на светлой стали бруса с обеих сторон, со стороны острия;
- разрез под щеками (у топорища) и топорища пополам; срезы закрыты.
brun.sh finish.py tool_pick_2 → brun.sh tool_pick_2_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from axe7a_kit import wood_recolor, stamp, hit, obj_bm
from split_kit import UVSource
from fix_kit import finish, TRIPO, cbox

ID = 'tool_pick_2'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
L = 0.9; HB = 0.655; ZB = 0.42
ca, sa = section(bm, 0.45); AX = Vector((ca.x, ca.y, 0)); RH = max(sa.x, sa.y) / 2
print('AXIS', [round(x, 4) for x in ca], [round(x, 4) for x in sa])
near = lambda c: (Vector((c.x, c.y, 0)) - AX).length < RH + 0.02
split_z(bm, HB, near); split_z(bm, ZB)
head = take(bm, lambda c, f: c.z > HB)
haft_a = take(bm, lambda c, f: c.z > ZB)
haft_b = bm
for n, b in (('head', head), ('haft_a', haft_a), ('haft_b', haft_b)): cap(b, name=n)

# ---------------------------------------------------------------- текстура: дерево
img = tex_image(mat); TW, TH = img.size; px = tex_pixels(img).copy()
m = raster(haft_a, list(haft_a.faces), TW, TH) | raster(haft_b, list(haft_b.faces), TW, TH)
rgb = px[..., :3]; wood = m & (rgb[..., 0] > rgb[..., 2] + 0.08) & (rgb[..., 0] >= rgb[..., 1])
print('WOOD texels', wood_recolor(px, wood))

# ---------------------------------------------------------------- пластина на вырез и нижний болт
uvs = UVSource(head); tree = BVHTree.FromBMesh(head); uvl = head.loops.layers.uv.active
def front(x, z):
    h = tree.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)), 3); return h[0]
yf = lambda x: -0.0555 - 0.11 * (x + 0.02) - 0.002          # передняя плоскость щеки (наклон по X)
X0, X1, Z0, Z1, YB = -0.054, 0.016, 0.66, 0.772, -0.03
bolt = [f for f in head.faces if (lambda c: -0.045 < c.x < 0.003 and 0.805 < c.z < 0.86 and c.y < yf(c.x) - 0.002)(f.calc_center_median())]
print('BOLT faces', len(bolt))
old = set(head.faces)
cbox(head, (X0, -0.06, Z0), (X1, YB, Z1), 0.004)
plate = [f for f in head.faces if f not in old]
for f in plate:
    for v in f.verts:
        if v.co.y < (YB - 0.06) / 2: v.co.y = yf(v.co.x) + (0 if v.co.y < -0.06 + 0.001 else 0.004)
pe = list({e for f in plate for e in f.edges})
bmesh.ops.subdivide_edges(head, edges=pe, cuts=5, use_grid_fill=True)
plate = [f for f in head.faces if f not in old]
for f in plate:
    for l in f.loops:
        x, z = l.vert.co.x, l.vert.co.z
        xs = -0.065; z = 0.70 + (z - Z0) * 0.3              # вся пластина — с узкой полосы левой щеки (один остров UV)
        p = front(xs, min(max(z, 0.665), 0.80)) or Vector((xs, yf(xs), z))
        l[uvl].uv = uvs.at(p)
r = bmesh.ops.duplicate(head, geom=bolt)
DZ = 0.715 - 0.828
for v in [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.z += DZ; v.co.y -= 0.002
print('PLATE faces', len(plate))

# ---------------------------------------------------------------- брус 50 см, топорище 5,3 см
XC, HW = AX.x, 0.065
lo, hi = bbox(head, lambda p: p.z > 0.76); kl = (0.25 - HW) / (XC - lo.x - HW); kr = (0.25 - HW) / (hi.x - XC - HW)
print('BAR', round(lo.x, 4), round(hi.x, 4), 'k', round(kl, 3), round(kr, 3))
for v in head.verts:
    d = v.co.x - XC
    if abs(d) > HW: v.co.x = XC + (HW + (abs(d) - HW) * (kr if d > 0 else kl)) * (1 if d > 0 else -1)
for b in (haft_a, haft_b, head):
    for v in b.verts:
        if v.co.z > 0.665 or (b is head and (Vector((v.co.x, v.co.y, 0)) - AX).length > RH + 0.01): continue
        t = min(max((0.664 - v.co.z) / 0.014, 0), 1); w = min(max((v.co.z - 0.29) / 0.04, 0), 1)     # обмотка (до 0,31 м) толще дерева
        kx = 1 - (0.50 - 0.08 * w) * t; ky = 1 - (0.44 - 0.12 * w) * t
        v.co.x = AX.x + (v.co.x - AX.x) * kx; v.co.y = AX.y + (v.co.y - AX.y) * ky
for z in (0.1, 0.3, 0.5, 0.64):
    c, s = section(haft_b if z < ZB else haft_a, z); print('HAFT', z, [round(x, 4) for x in s])
lo, hi = bbox(head); print('HEAD', [round(x, 4) for x in lo], [round(x, 4) for x in hi])
TIP = max(head.verts, key=lambda v: v.co.x).co.copy()

pts = {'grip_r': Vector((AX.x, AX.y, 0.45 * L)), 'grip_l': Vector((AX.x, AX.y, 0.14)), 'tip': TIP,
       'stow': Vector((AX.x, AX.y, 0.6 * L))}
print('PTS', {n: [round(x, 3) for x in p] for n, p in pts.items()})
O = pts['grip_r'].copy()
objs = nodes_out(root, {'head': (head, Vector((AX.x, AX.y, HB))), 'haft_a': (haft_a, Vector((AX.x, AX.y, ZB))),
                        'haft_b': (haft_b, Vector((AX.x, AX.y, ZB)))}, pts, 'grip_r', [mat])
decimate_to(4000)
# клеймо — по упрощённой сетке, на светлой стали бруса со стороны острия
hb = obj_bm(objs['head'])
for sgn in (-1, 1):
    p, n = hit(hb, (XC + 0.12 - O.x, sgn * 0.5, 0.815 - O.z), (0, -sgn, 0))
    print('STAMP', sgn, [round(x, 4) for x in p] if p else None, stamp(px, hb, p, n) if p else 0)
im = save_tex(mat, px, f'{TRIPO}/{ID}/{ID}_tex.jpg'); im.pack(); os.remove(f'{TRIPO}/{ID}/{ID}_tex.jpg')
finish(OUT)

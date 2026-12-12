"""Титановый молот wpn_ti_hammer: 110 см, голова-короб 35 × 20 × 20 см на 90–110 см; узлы поломки haft_a, haft_b.

Что было не так (2026-12-12, после Tripo и finish.py, fix_ru «После картинки»):
- Tripo повторил пропорции картинки: при длине 110 см голова 50 × 32,7 × 26,5 см (по записи 35 × 20 × 20),
  голая труба между обмоткой и головой 40 см — молот короткий для такой головы;
- сетка цельная (одна оболочка, без дыр), рукоять не разделена — ломать нечем.
Что сделано (tools8a_kit.warp — плавная деформация по высоте, текстура едет с гранями):
- всё ×0,70 (голова 35 см в ширину, обмотка и труба в той же доле, как на картинке): обмотка 2–30 см;
- голая труба вытянута по высоте ×2,1 (28 → 60 см) — голова встала на 90 см, верх 110 см;
- голова по Y ещё ×0,9 (20 см), по высоте до 20 см; толщина трубы не менялась (6,4 см, на картинке так же
  толсто относительно головы);
- бойки (крайние 6 см головы с каждой стороны) затемнены ×0,82 относительно короба;
- сетка разрезана под головой (Body — голова с гнездом) и посередине голой трубы (haft_a — верх трубы,
  haft_b — низ с обмоткой), срезы закрыты;
- точки: grip_r — верх обмотки (правая рука, начало координат), grip_l — низ обмотки, head — середина правого
  бойка (удар вправо), stow — 0,6 длины.
brun.sh finish.py wpn_ti_hammer → brun.sh wpn_ti_hammer_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, tempfile
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from split_kit import take, cap
from paint_kit import texels
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
TEX = os.path.join(tempfile.gettempdir(), 'wpn_ti_hammer_tex.jpg')
root, body, bm = load(SRC, 'wpn_ti_hammer'); mat = body.data.materials[0]
K = 0.70; CT, TT, HB0 = 0.43, 0.84, 0.86          # верх обмотки, верх голой трубы, низ головы (старые высоты)
ZC, ZH = CT * K, 0.905                             # верх обмотки и низ гнезда головы после правки
keys = [(0.0, 0.0, K, K), (CT, ZC, K, K), (TT, ZH, K, K), (HB0, ZH + 0.012, K, K * 0.9), (1.1, 1.1, K, K * 0.9)]
warp(bm, keys); bm.normal_update()
lo, hi = bbox(bm); print('OUT', [round(x, 4) for x in lo], [round(x, 4) for x in hi], [round(x, 4) for x in hi - lo])
for z in (0.1, 0.3, 0.5, 0.7, 0.88, 0.9, 0.91, 0.92, 1.0):
    c, s = section(bm, z); print('SEC', z, [round(x, 4) for x in c], [round(x, 4) for x in s])
ca, sa = section(bm, 0.6); AX = Vector((ca.x, ca.y, 0)); RH = max(sa.x, sa.y) / 2
hl, hh = bbox(bm, lambda p: p.z > ZH + 0.02); HC = (hl + hh) / 2
print('AXIS', [round(x, 4) for x in AX], 'R', round(RH, 4), 'HEAD', [round(x, 4) for x in hl], [round(x, 4) for x in hh])

# бойки темнее короба
img = tex_image(mat); px = tex_pixels(img).copy(); H, W = px.shape[:2]
ys, xs, P, N = texels(bm, [f for f in bm.faces if f.calc_center_median().z > ZH + 0.005], W, H)
m = np.abs(P[:, 0] - HC.x) > (hh.x - hl.x) / 2 - 0.06
px[ys[m], xs[m], :3] *= 0.82
save_tex(mat, px, TEX); print('FACES texels', int(m.sum()))

# узлы поломки
HB, ZB = ZH - 0.004, 0.60
near = lambda c: (Vector((c.x, c.y, 0)) - AX).length < RH + 0.02
from split_kit import cut                           # грани трубы после растяжки длиннее 12 см — окно реза шире, чем в split_z
cut(bm, (0, 0, HB), (0, 0, 1), lambda c: near(c) and abs(c.z - HB) < 0.2); cut(bm, (0, 0, ZB), (0, 0, 1), lambda c: abs(c.z - ZB) < 0.2)
head = take(bm, lambda c, f: c.z > HB)
haft_a = take(bm, lambda c, f: c.z > ZB)
haft_b = bm
for n, b in (('Body', head), ('haft_a', haft_a), ('haft_b', haft_b)):
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-4)  # рез даёт почти совпадающие вершины — заплата их не берёт
    cap(b, name=n)

pts = {'grip_r': Vector((AX.x, AX.y, 0.27)), 'grip_l': Vector((AX.x, AX.y, 0.05)),
       'head': Vector((hh.x, HC.y, HC.z)), 'stow': Vector((AX.x, AX.y, 0.66))}
print('PTS', {n: [round(x, 3) for x in p] for n, p in pts.items()})
nodes_out(root, {'Body': (head, Vector((AX.x, AX.y, HB))), 'haft_a': (haft_a, Vector((AX.x, AX.y, ZB))),
                 'haft_b': (haft_b, Vector((AX.x, AX.y, ZB)))}, pts, 'grip_r', [mat])
decimate_to(4000)                                   # бюджет; decimate.py по .glb рвёт сетку по швам UV
finish(OUT)

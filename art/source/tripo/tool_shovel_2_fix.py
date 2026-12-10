"""Штыковая лопата tool_shovel_2: D-ручка 13 × 14 см с открытым окном, ткань 14–24 см, черенок ~4,7 см;
узлы поломки head, haft_a, haft_b; точки grip_r, grip_l, blade, step, stow.

Что было не так (2026-12-11, после Tripo и finish.py, fix_ru «После картинки»):
- Tripo повторил пропорции картинки: при длине 1,3 м D-ручка 24 см в ширину и 20 см в высоту (по записи 13 × 14),
  ткань 20–36 см (по записи 14–24), черенок 7,2 × 8,2 см (по записи 4,5), полотно 29,4 см (по записи 26),
  по Y вся лопата 19 см (size_m 10);
- сетка цельная (одна оболочка, без дыр), голову от черенка не отделить — ломать нечем.
Что сделано (плавная деформация по высоте, tools8a_kit.warp; текстура едет вместе с гранями):
- D-ручка 0–20 → 0–14 см, по X ×0,54 (13 см), по Y ×0,45; окно осталось открытым;
- ткань 20–36 → 14–24 см, по X ×0,63, по Y ×0,55; черенок 37–79 → 24–80 см, по X ×0,65, по Y ×0,58 (~4,7 см);
- втулка 79–92,5 → 80–94 см, по X ×0,55, по Y ×0,5; полотно 92,5–130 → 94–130 см, по X ×0,885 (26 см), по Y ×0,6;
- сетка разрезана по низу втулки (z 0,80, только у черенка) и черенок пополам (z 0,52); срезы закрыты
  плоскими гранями цвета соседней поверхности; узлы: head — полотно с втулкой (шарнир — низ втулки на оси),
  haft_a и haft_b (шарнир — место разлома на оси);
- точки: grip_r — перекладина D-ручки (начало координат), grip_l — середина черенка, blade — острие,
  step — правое плечо полотна у втулки (нога давит на плечо), stow — середина длины.
brun.sh finish.py tool_shovel_2 → brun.sh tool_shovel_2_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'tool_shovel_2'); mat = body.data.materials[0]
ca, sa = section(bm, 0.6); AX = Vector((ca.x, ca.y, 0)); print('AXIS', [round(x, 4) for x in ca], [round(x, 4) for x in sa])
e = 0.003
keys = [(0.0, 0.0, 0.544, 0.45), (0.20 - e, 0.14 - e, 0.544, 0.45), (0.20 + e, 0.14 + e, 0.63, 0.55),
        (0.365 - e, 0.24 - e, 0.63, 0.55), (0.365 + e, 0.24 + e, 0.65, 0.58),
        (0.79 - e, 0.80 - e, 0.65, 0.58), (0.79 + e, 0.80 + e, 0.55, 0.5),
        (0.925 - e, 0.94 - e, 0.55, 0.5), (0.925 + e, 0.94 + e, 0.885, 0.6), (1.3, 1.3, 0.885, 0.6)]
warp(bm, keys, AX)
lo, hi = bbox(bm); print('OUT', [round(x, 4) for x in lo], [round(x, 4) for x in hi], [round(x, 4) for x in hi - lo])
for z in (0.02, 0.07, 0.12, 0.19, 0.5, 0.85, 0.95, 1.1):
    c, s = section(bm, z); print('SEC', z, [round(x, 4) for x in c], [round(x, 4) for x in s])
HB, ZB = 0.80, 0.52
RH = 0.04
near = lambda c: (Vector((c.x, c.y, 0)) - AX).length < RH
split_z(bm, HB, near); split_z(bm, ZB)
head = take(bm, lambda c, f: c.z > HB)
haft_a = take(bm, lambda c, f: c.z > ZB)
haft_b = bm
for n, b in (('head', head), ('haft_a', haft_a), ('haft_b', haft_b)): cap(b, name=n)
T = max(head.verts, key=lambda v: v.co.z).co.copy()
cs, ss = section(head, 0.95)
pts = {'grip_r': Vector((AX.x, AX.y, 0.02)), 'grip_l': Vector((AX.x, AX.y, ZB)), 'blade': T,
       'step': Vector((AX.x + 0.085, cs.y, 0.94)), 'stow': Vector((AX.x, AX.y, 0.65))}
print('PTS', {n: [round(x, 3) for x in p] for n, p in pts.items()})
nodes_out(root, {'head': (head, Vector((AX.x, AX.y, HB))), 'haft_a': (haft_a, Vector((AX.x, AX.y, ZB))),
                 'haft_b': (haft_b, Vector((AX.x, AX.y, ZB)))}, pts, 'grip_r', [mat])
decimate_to(4000)                                   # бюджет; decimate.py по .glb рвёт сетку по швам UV
finish(OUT)

"""Титановая кирка tool_pick_3: голова 55 см, рукоять-трубка ~4,8 см, узкое долото; узлы поломки head, haft_a, haft_b.

Что было не так (2026-12-11, после Tripo и finish.py, fix_ru «После картинки»):
- Tripo повторил пропорции картинки: при длине 95 см голова 81 см в ширину (по записи 55), рукоять 8,2 см
  (по записи 4–5, ≈1/20 длины), торец долота ~10 см в высоту (по записи 4);
- голова 16 см в толщину по Y (по записи и size_m 6 см) — догадка Tripo по виду спереди;
- сетка цельная (одна оболочка, без дыр), голову от рукояти не отделить — ломать нечем.
Что сделано:
- сетка разрезана по низу головы (z 0,80, только у рукояти), рукоять — пополам (z 0,40, над паракордом);
  срезы закрыты плоскими гранями цвета соседней поверхности (split_kit.cap);
- голова: по X ×0,68 вокруг середины головы (как в fix_ru; трубка, как и на картинке, чуть левее середины),
  по Y ×0,45 (16 → 7 см); долото: от 15 см до конца плавно сжато по высоте к своей середине до ×0,42 —
  торец ~4,5 см;
- рукоять с паракордом по X и Y ×0,58 вокруг своей оси: трубка ~4,8 см, паракорд ~6,7 см;
- точки: grip_r — середина рукояти (начало координат), grip_l — низ паракорда, tip — острие конуса, stow —
  0,6 длины; узлы head (шарнир — низ головы на оси), haft_a и haft_b (шарнир — место разлома на оси).
brun.sh finish.py tool_pick_3 → brun.sh tool_pick_3_fix.py IN.glb OUT.glb → brun.sh decimate.py OUT OUT 4000
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'tool_pick_3'); mat = body.data.materials[0]
L = 0.95; HB = 0.80; ZB = 0.40
ca, sa = section(bm, 0.6); AX = Vector((ca.x, ca.y, 0)); RH = max(sa.x, sa.y) / 2
print('AXIS', [round(x, 4) for x in ca], [round(x, 4) for x in sa])
near = lambda c: (Vector((c.x, c.y, 0)) - AX).length < RH + 0.02
split_z(bm, HB, near); split_z(bm, ZB)
head = take(bm, lambda c, f: c.z > HB)
haft_a = take(bm, lambda c, f: c.z > ZB)
haft_b = bm
for n, b in (('head', head), ('haft_a', haft_a), ('haft_b', haft_b)): cap(b, name=n)

# голова
lo, hi = bbox(head); HC = (lo.x + hi.x) / 2
print('HEAD', [round(x, 4) for x in lo], [round(x, 4) for x in hi])
KX, KY = 0.55 / (hi.x - lo.x), 0.45
XL0 = HC - 0.15 * (hi.x - lo.x) / 0.55              # откуда начинается долото (15 см от середины в новой голове)
# середина торца долота по высоте
E = [v.co for v in head.verts if v.co.x < lo.x + 0.01]; ZC = (min(p.z for p in E) + max(p.z for p in E)) / 2
print('CHISEL end z', round(min(p.z for p in E), 4), round(max(p.z for p in E), 4))
KZ = 0.045 / (max(p.z for p in E) - min(p.z for p in E))
for v in head.verts:
    p = v.co
    t = min(max((XL0 - p.x) / (XL0 - lo.x), 0.0), 1.0) if p.x < XL0 else 0.0
    sz = 1 + (KZ - 1) * (t * t * (3 - 2 * t))
    v.co = Vector((HC + (p.x - HC) * KX, AX.y + (p.y - AX.y) * KY, ZC + (p.z - ZC) * sz if t > 0 else p.z))
# рукоять
KH = 0.048 / (2 * RH)
for b in (haft_a, haft_b):
    for v in b.verts: v.co.x = AX.x + (v.co.x - AX.x) * KH; v.co.y = AX.y + (v.co.y - AX.y) * KH
lo, hi = bbox(head); print('HEAD2', [round(x, 4) for x in lo], [round(x, 4) for x in hi], [round(x, 4) for x in hi - lo])
E = [v.co for v in head.verts if v.co.x < lo.x + 0.005]; print('CHISEL2', round(max(p.z for p in E) - min(p.z for p in E), 4))
for z in (0.05, 0.2, 0.6):
    c, s = section(haft_b if z < ZB else haft_a, z); print('HAFT', z, [round(x, 4) for x in s])
T = max(head.verts, key=lambda v: v.co.x).co.copy()
pts = {'grip_r': Vector((AX.x, AX.y, 0.45 * L)), 'grip_l': Vector((AX.x, AX.y, 0.1 * L)), 'tip': T,
       'stow': Vector((AX.x, AX.y, 0.6 * L))}
print('PTS', {n: [round(x, 3) for x in p] for n, p in pts.items()})
nodes_out(root, {'head': (head, Vector((AX.x, AX.y, HB))), 'haft_a': (haft_a, Vector((AX.x, AX.y, ZB))),
                 'haft_b': (haft_b, Vector((AX.x, AX.y, ZB)))}, pts, 'grip_r', [mat])
decimate_to(4000)                                   # бюджет; decimate.py по .glb рвёт сетку по швам UV
finish(OUT)

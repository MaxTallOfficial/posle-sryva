"""Стальной клинок wpn_steel_blade: клинок 63 × 10 см, рукоять 19 × 4 см, гарда 14 × 5 × 3 см; точки grip_r, blade, stow.

Что было не так (2026-12-11, после Tripo и finish.py, fix_ru «После картинки»):
- Tripo повторил пропорции картинки: при длине 85 см клинок 51 см (по записи 63) и 13,6 см в ширину (по записи
  10), рукоять 27 см (по записи 19) и 8,4 см в ширину (по записи 4), гарда 19 × 6 см (по записи 14 × 3);
- по толщине (Y) всё раздуто: клинок 11 см (две плиты с прорезью посередине), гарда 19,6 см, рукоять 10 см —
  у size_m по Y 5 см (гарда);
- сетка цельная (одна оболочка, без дыр); клинок, гарда с двумя болтами, рукоять из двух пластин с двумя
  болтами и тканью на месте.
Что сделано (плавная деформация по высоте, tools8a_kit.warp; текстура едет вместе с гранями):
- рукоять 0–19 см: по X ×0,48 (4 см), по Y ×0,32 (~3,3 см с болтами и тканью);
- гарда 19–22 см: по X ×0,72 (14 см), по Y ×0,26 (5 см), по высоте до 3 см;
- клинок 22–85 см: по высоте ×1,23 (63 см), по X ×0,735 (10 см), по Y ×0,17 (~1,9 см, прорезь посередине
  осталась неглубокой бороздой), скос обуха сверху слева сохранён (~14 см);
- точки: grip_r — середина рукояти (начало координат), blade — середина режущей кромки справа, stow —
  середина длины.
brun.sh finish.py wpn_steel_blade → brun.sh wpn_steel_blade_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'wpn_steel_blade'); mat = body.data.materials[0]
G = [v.co for v in bm.verts if abs(v.co.x) > 0.078]                       # гарда шире клинка
GB, GT = min(p.z for p in G), max(p.z for p in G)
cg, sg = section(bm, (GB + GT) / 2); cbl, sbl = section(bm, 0.55); cr, sr = section(bm, 0.03)
print('GUARD z', round(GB, 4), round(GT, 4), 'size', [round(x, 3) for x in sg], 'BLADE', [round(x, 3) for x in sbl], 'GRIP', [round(x, 3) for x in sr])
C = (cbl.x, cbl.y)
gx, gy = 0.04 / sr.x, 0.32
ux, uy = 0.14 / sg.x, 0.05 / sg.y
bx, by = 0.10 / sbl.x, 0.019 / sbl.y
e = 0.002
keys = [(0.0, 0.0, gx, gy), (GB - e, 0.19 - e * 0.7, gx, gy), (GB + e, 0.19 + e * 0.5, ux, uy),
        (GT - e, 0.22 - e * 0.5, ux, uy), (GT + e, 0.22 + e, bx, by), (0.85, 0.85, bx, by)]
warp(bm, keys, C)
bmesh.ops.translate(bm, vec=Vector((-C[0], -C[1], 0)), verts=bm.verts)
lo, hi = bbox(bm); print('OUT', [round(x, 4) for x in lo], [round(x, 4) for x in hi], [round(x, 4) for x in hi - lo])
for z in (0.03, 0.1, 0.205, 0.4, 0.7, 0.8):
    c, s = section(bm, z); print('SEC', z, [round(x, 4) for x in s])
ZM = (0.22 + 0.70) / 2
E = [v.co for v in bm.verts if abs(v.co.z - ZM) < 0.03]
xr = max(p.x for p in E)
pts = {'grip_r': Vector((0, 0, 0.095)), 'blade': Vector((xr, 0, ZM)), 'stow': Vector((0, 0, 0.425))}
nodes_out(root, {'Body': (bm, Vector((0, 0, 0)))}, pts, 'grip_r', [mat])
finish(OUT)

"""Плазменный резак tool_cutter_2p: ширина и толщина по записи, точки grip_r, grip_l, nozzle, battery, stow.

Что было не так (2026-12-11, после Tripo и finish.py, fix_ru «После картинки»):
- Tripo повторил пропорции картинки: при высоте 50 см ширина с рукоятью 31 см (по записи 20), корпус-труба
  7,7 см (по записи 5), рукоять толще записи;
- сетка цельная, без дыр и обрывков; ствол, сопло, синева, рукоять, курок и обрезок кабеля на месте.
Что сделано:
- вся модель по X и Y ×0,64 вокруг оси корпуса (одинаково по обеим осям, чтобы труба осталась круглой):
  31 → 20 см в ширину, корпус ~4,9 см; высота 50 см та же. Толщина по Y выходит ~5,4 см, а не 7 из size_m:
  size_m по Y больше самой толстой детали (корпус 5 см по записи) — не раздувал;
- точки: grip_r — середина рукояти (начало координат), grip_l — середина обрезка кабеля (левая рука держит
  кабель), nozzle — отверстие сопла на верху, battery — срез кабеля (туда игра ведёт питание; батареи на
  резаке по записи нет), stow — середина корпуса.
brun.sh finish.py tool_cutter_2p → brun.sh tool_cutter_2p_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'tool_cutter_2p'); mat = body.data.materials[0]

cb, sb = section(bm, 0.30); print('BODY', [round(x, 4) for x in cb], [round(x, 4) for x in sb])
K = 0.20 / 0.313
warp(bm, [(0.0, 0.0, K, K), (0.5, 0.5, K, K)], (cb.x, cb.y))
bmesh.ops.translate(bm, vec=Vector((-cb.x, -cb.y, 0)), verts=bm.verts)          # ось корпуса — x = y = 0
lo, hi = bbox(bm); print('OUT', [round(x, 4) for x in lo], [round(x, 4) for x in hi], [round(x, 4) for x in hi - lo])
R = sb.x * K / 2                                                                    # радиус корпуса
# профиль рукояти и кабеля вдоль X (правее корпуса): сечение по YZ
for x in [R + 0.005 * i for i in range(0, 30)]:
    P = [v.co for v in bm.verts if abs(v.co.x - x) < 0.0025]
    if P: print('XS', round(x, 3), 'z', round(min(p.z for p in P), 3), round(max(p.z for p in P), 3), 'y', round(max(p.y for p in P) - min(p.y for p in P), 3))
CABLE = float(os.environ.get('CABLE_X', '0.12'))                                  # где кончается рукоять (см. XS)
def cen(sel):
    P = [v.co for v in bm.verts if sel(v.co)]
    l = Vector([min(p[i] for p in P) for i in range(3)]); h = Vector([max(p[i] for p in P) for i in range(3)])
    return (l + h) / 2
pts = {}
pts['grip_r'] = cen(lambda p: R + 0.012 < p.x < CABLE - 0.01 and p.z < 0.09)
pts['grip_l'] = cen(lambda p: CABLE + 0.01 < p.x < hi.x - 0.01)
E = [v.co for v in bm.verts if v.co.x > hi.x - 0.002]
pts['battery'] = sum(E, Vector()) / len(E)
pts['nozzle'] = Vector((0, 0, hi.z))
pts['stow'] = Vector((0, 0, 0.25))
print('PTS', {n: [round(x, 3) for x in p] for n, p in pts.items()})
nodes_out(root, {'Body': (bm, Vector((0, 0, 0)))}, pts, 'grip_r', [mat])
finish(OUT)

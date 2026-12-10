"""Лопата тир 2+ tool_shovel_2p: полотно сведено к острию, подножка 25 × 2,5 см, черенок 5 см × 67 см и D-ручка 12 см
из матовой тёмной резины; узлы поломки head, haft_a, haft_b; точки grip_r, grip_l, blade, step, stow.

Что было не так (2026-12-11, после Tripo и finish.py, fix_ru «После картинки»):
- подножка 35 × 32 см и 6,7 см толщиной (по записи — по ширине полотна 25 см и 2–2,5 см);
- полотно 32 см шириной и 13 см толщиной, бока вертикальные до 1,01 м, острие только в верхних 19 см (по записи бока
  сходятся к острию на длине 37 см);
- черенок 8,4 см и 48 см длиной (по записи 5 и 67), спиральная обмотка; D-ручка 25,7 см (по записи 12 см);
- сетка цельная, голову от черенка не отделить.
Что сделано:
- черенок и D-ручка удалены и построены заново: черенок — цилиндр Ø 5 см от 13 до 80 см (67 см), муфта Ø 6 см,
  D-ручка — труба Ø 2,6 см шириной 12 см с открытым окном 6,8 см; текстура — тёмная резина, вырезанная с шейки
  D-ручки на concept.png (без спирали), притемнена, материал матовый (tool_shovel_2p_rubber.png);
- подножка 71–78 → 80–82,5 см, по X ×0,714 (25 см), по Y ×0,3;
- полотно 78–120 → 82,5–120 см (37,5 см), полуширина по высоте пересчитана по сечению сетки Tripo в прямую
  12,5 см → 0 (бока прямо к острию), по Y ×0,3 (~4 см с фасками);
- узлы: head — полотно с подножкой (шарнир — низ подножки на оси), haft_a — верх черенка, haft_b — низ черенка
  с муфтой и D-ручкой (шарнир — разлом на 46,5 см);
- точки: grip_r — перекладина D-ручки (начало координат), grip_l — середина черенка, blade — острие, step — верх
  подножки справа от полотна, stow — 60 см.
brun.sh finish.py tool_shovel_2p → brun.sh tool_shovel_2p_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from fix_kit import build_atlas, tube, cyl, catmull, wire_uv_tube, tex_mat, finish

H = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'tool_shovel_2p'); mat = body.data.materials[0]
ca, sa = section(bm, 0.5); bmesh.ops.translate(bm, vec=Vector((-ca.x, -ca.y, 0)), verts=bm.verts)
print('AXIS', [round(x, 4) for x in ca], [round(x, 4) for x in sa])

# --- голова: отрезать черенок под подножкой --------------------------------------------------------------------------
ZC, SB, ST, TIP = 0.705, 0.713, 0.78, 1.2           # рез, низ и верх подножки, острие (старые z)
split_z(bm, ZC, lambda c: Vector((c.x, c.y, 0)).length < 0.08)
head = take(bm, lambda c, f: c.z > ZC); bm.free()
cap(head, name='head')
prof = []                                            # старая полуширина полотна по высоте
for i in range(60):
    z = ST + 0.004 + (TIP - 0.002 - ST - 0.004) * i / 59
    c, s = section(head, z, lambda p: abs(p.y) < 0.075)
    if s: prof.append((z, max(abs(c.x - s.x / 2), abs(c.x + s.x / 2))))
def w_old(z):
    if z <= prof[0][0]: return prof[0][1]
    for (z0, w0), (z1, w1) in zip(prof, prof[1:]):
        if z0 <= z <= z1: return w0 + (w1 - w0) * (z - z0) / (z1 - z0)
    return prof[-1][1]
NB, NS, NT = 0.80, 0.825, 1.2                       # новые z: низ подножки, верх подножки, острие
SX, SY = 0.714, 0.3
for v in head.verts:
    x, y, z = v.co
    if z <= ST:
        z1 = NB + (z - SB) * (NS - NB) / (ST - SB); sx = SX
    else:
        z1 = NS + (z - ST) * (NT - NS) / (TIP - ST)
        wn = 0.125 * max(NT - z1, 0.0) / (NT - NS)
        sb = wn / max(w_old(z), 0.01); t = min((z - ST) / 0.02, 1.0)
        sx = SX + (sb - SX) * t
    v.co = Vector((x * sx, y * SY, z1))

# --- резина: черенок, муфта, D-ручка ---------------------------------------------------------------------------------
rects = build_atlas('tool_shovel_2p', (256, 256), {'rub': ((0, 0, 256, 256), (600, 1012, 644, 1056), 0.72)},
                    H + '/tool_shovel_2p_rubber.png')
rub = tex_mat('rubber', H + '/tool_shovel_2p_rubber.png', rough=0.95)
def rubber(b, parts):
    uvl = b.loops.layers.uv.active or b.loops.layers.uv.new('UVMap')
    for side, capf, L, rings, wrap in parts:
        F = side + capf
        for f in F: f.material_index = 1
        wire_uv_tube(b, F, rings, L, rects, 'rub', wrap)
uvn = head.loops.layers.uv.active.name
ZG, ZS0 = 0.465, 0.13
hb = bmesh.new(); hb.loops.layers.uv.new(uvn)
ha = bmesh.new(); ha.loops.layers.uv.new(uvn)
P = []
P.append((*cyl(ha, (0, 0, ZG), (0, 0, NB + 0.004), 0.025, 16), 3.0))
P2 = [(*cyl(hb, (0, 0, ZS0), (0, 0, ZG), 0.025, 16), 3.0), (*cyl(hb, (0, 0, 0.112), (0, 0, 0.148), 0.030, 16), 1.0)]
R = 0.013; HW = 0.06 - R
half = [(0, 0, 0.13), (-0.018, 0, 0.12), (-0.036, 0, 0.098), (-HW, 0, 0.068), (-HW, 0, 0.032), (-HW + 0.007, 0, R + 0.003), (-0.024, 0, R), (0, 0, R)]
path = half + [(-p[0], 0, p[2]) for p in reversed(half[:-1])]
path = catmull(path, 4)
P2.append((*tube(hb, path, R, 12), 1.0))
rubber(ha, P); rubber(hb, P2)

T = max(head.verts, key=lambda v: v.co.z).co.copy()
pts = {'grip_r': Vector((0, 0, R)), 'grip_l': Vector((0, 0, ZG)), 'blade': T,
       'step': Vector((0.09, 0, NS)), 'stow': Vector((0, 0, 0.6))}
lo, hi = Vector((9, 9, 9)), Vector((-9, -9, -9))
for b in (head, ha, hb):
    for v in b.verts:
        for i in range(3): lo[i] = min(lo[i], v.co[i]); hi[i] = max(hi[i], v.co[i])
print('OUT', [round(x, 4) for x in lo], [round(x, 4) for x in hi], [round(x, 4) for x in hi - lo])
for z in (0.79, 0.81, 0.85, 1.0, 1.1):
    c, s = section(head, z); print('SEC', z, [round(x, 4) for x in s] if s else None)
nodes_out(root, {'head': (head, Vector((0, 0, NB))), 'haft_a': (ha, Vector((0, 0, ZG))),
                 'haft_b': (hb, Vector((0, 0, ZG)))}, pts, 'grip_r', [mat, rub])
finish(OUT)

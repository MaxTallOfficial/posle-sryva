"""Бур для камня (att_rockdrill_1): подвижный узел Bit, точки Stub (начало модели, торец хвостовика) и Tip (на Bit).

Что было не так (2026-12-11, после Tripo и finish.py; перёд = −Y):
- сетка цельная (одна замкнутая оболочка; дыр, просвета, пропавших частей нет), бур не отделён — крутить нечем;
- размеры по картинке: хвостовик 0–0,15, воротник 0,15–0,33, бур 0,33–1,0 (по записи 0–0,10, 0,10–0,25, 0,25–1,0);
  ширина 0,25 против 0,3 — не тянул, в отчёте.
Что сделано:
- бур со спиралью и долотом отрезан плоскостью z = ZC по верху сварного шва воротника, срез закрыт с обеих сторон;
- начало Bit — на оси воротника (середина сечения воротника), вращение вокруг Z узла;
- Tip — середина верхнего торца долота.
brun.sh finish.py att_rockdrill_1 → brun.sh att_rockdrill_1_fix.py IN.glb OUT.glb → brun.sh decimate.py OUT.glb OUT.glb 4000
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, empty, set_body, check_open, cap, cut, take
from worker_kit import bbox, strays
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'att_rockdrill_1'); mat = body.data.materials[0]
ZC = 0.338
# ось — середина сечения воротника
cut(bm, (0, 0, 0.25), (0, 0, 1))
V = [v.co for v in bm.verts if abs(v.co.z - 0.25) < 1e-5]
AX = Vector(((min(p.x for p in V) + max(p.x for p in V)) / 2, (min(p.y for p in V) + max(p.y for p in V)) / 2, ZC))
cut(bm, (0, 0, ZC), (0, 0, 1))
bit = take(bm, lambda c, f: c.z > ZC)
P = {'body': bm, 'Bit': bit}; strays(P)
for n, b in P.items(): cap(b, name=n)
check_open('body', bm); check_open('Bit', bit)
l, h = bbox(bit); T = [v.co for v in bit.verts if v.co.z > h.z - 0.012]
TIP = sum(T, Vector()) / len(T)
set_body(body, bm)
ob = node(bit, 'Bit', [mat], root, AX)
empty('Tip', ob, TIP)
print('PIVOT Bit', [round(x, 3) for x in AX], 'Tip', [round(x, 3) for x in TIP])
finish(OUT)

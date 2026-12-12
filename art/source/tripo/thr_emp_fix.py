"""ЭМИ-граната thr_emp: медное кольцо Ø20 × 10 см на высоте 12–32 см, ручка-банка 6 × 12 см; узлы pin, lever.

Что было не так (2026-12-12, после Tripo и finish.py, fix_ru «После картинки»):
- ручка-банка 14,3 см при высоте 32 (по записи 12), 6,8 см в толщину (по записи 6); кольцо 18,6 см в ширину
  (по записи 20) и 17,5 см в высоту — низ кольца на 14,5 см вместо 12;
- скоба, чека и кольцо чеки срослись с банкой в одну сетку — снять их в игре нечем;
- банка в рыжих пятнах ржавчины (по записи тёмный чугун без ржавчины), медь яркая.
Что сделано (tools8a_kit.warp — плавная деформация по высоте, текстура едет с гранями; split_kit.take/cap):
- ручка 0–14,3 см → 0–12 см, по X и Y ×0,88 вокруг оси банки (6 см); скоба и чека едут вместе с ней;
- кольцо 14,5–32 см → 12–32 см, по X ×1,07 (20 см), по Y ×0,96 (10 см);
- головка чеки с кольцом отделена в узел pin (стержень между воротником и скобой остаётся в банке — иначе
  дыра в воротнике), срезы закрыты; скоба Tripo после отделения рваная — построена заново
  полосой 2 × 0,45 см на её месте (низ прижат к банке, верх загнут под кольцо), UV — маленькое пятно
  банки рядом (тёмный чугун); узел lever; шарнир lever —
  верхний конец под кольцом (скоба отлетает поворотом вокруг него), pin — головка чеки справа;
- банка: рыжие тексели обесцвечены к тёмному чугуну и притемнены; медь кольца: насыщенность −18 %, яркость −6 %;
- точки: grip_r — середина ручки, pin — начало узла pin (головка чеки; пустышка с тем же именем дала бы pin.001), core_glow — середина кристалла, fx_wave — середина кольца;
  начало координат — середина низа банки (граната стоит, как на картинке).
brun.sh finish.py thr_emp → brun.sh thr_emp_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, tempfile
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools8a_kit import *
from split_kit import take, cap
from paint_kit import texels, smooth, lum
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
TEX = os.path.join(tempfile.gettempdir(), 'thr_emp_tex.jpg')
root, body, bm = load(SRC, 'thr_emp'); mat = body.data.materials[0]
ZH, ZR = 0.143, 0.147                                   # верх ручки, низ кольца (по сечениям)
ca, sa = section(bm, 0.06, lambda p: p.x < 0.03); AX = Vector((ca.x, ca.y, 0))
lo, hi = bbox(bm, lambda p: p.z > ZR + 0.01)
RC = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0))
print('AXIS', [round(x, 4) for x in AX], 'RING', [round(x, 4) for x in lo], [round(x, 4) for x in hi])

# текстура: до деформации (выбор по старым высотам)
img = tex_image(mat); px = tex_pixels(img).copy(); H, W = px.shape[:2]
F = list(bm.faces)
ys, xs, P, N = texels(bm, [f for f in F if f.calc_center_median().z < ZH and (f.calc_center_median() - AX).xy.length < 0.0375], W, H)
c = px[ys, xs, :3]; L = lum(c); rust = smooth(0.03, 0.10, c[:, 0] - c[:, 2])
iron = np.array([1.06, 1.0, 0.92])[None] * np.minimum(L, np.median(L) * 1.1)[:, None] * 0.92
px[ys, xs, :3] = (c * (1 - rust[:, None]) + iron * rust[:, None]).clip(0, 1)
print('CAN texels', len(ys), 'rust', round(float(rust.mean()), 3))
ys, xs, P, N = texels(bm, [f for f in F if f.calc_center_median().z > ZR], W, H)
c = px[ys, xs, :3]; L = lum(c)[:, None]; cu = smooth(0.12, 0.2, c[:, 0] - c[:, 2])[:, None]
px[ys, xs, :3] = (c * (1 - cu) + (L + (c - L) * 0.82) * 0.94 * cu).clip(0, 1)
save_tex(mat, px, TEX)

# скоба и чека
acc = lambda c: c.z < 0.153 and c.x > 0.0373 and c.y < 0.003                 # банка R 3,3 см, воротник 3,5 — дальше только скоба и чека
is_pin = lambda c: 0.088 < c.z < 0.137 and c.x > 0.0535      # скоба — полоса x 0,045…0,052; снаружи — головка и кольцо
stub = lambda c: 0.112 < c.z < 0.137 and c.x < 0.0445          # стержень чеки между воротником и скобой — остаётся в банке
pin = take(bm, lambda c, f: acc(c) and is_pin(c))
lever = take(bm, lambda c, f: acc(c) and not stub(c))
for b in (pin, lever):                                  # клочки на срезе (1–4 грани) — убрать
    bmesh.ops.delete(b, geom=[f for I in islands(b) if len(I) < 5 for f in I], context='FACES')
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
def close_rest(b, name):
    """что cap не закрыл (петли с общей вершиной) — holes_fill; UV новой грани — от соседней грани у той же вершины"""
    uvl = b.loops.layers.uv.active
    E = [e for e in b.edges if len(e.link_faces) == 1]
    new = bmesh.ops.holes_fill(b, edges=E, sides=0)['faces'] if E else []
    new = bmesh.ops.triangulate(b, faces=new)['faces'] if new else []
    for f in new:
        for l in f.loops:
            o = [x for x in l.vert.link_loops if x.face not in new]
            if o: l[uvl].uv = o[0][uvl].uv
    print('FILL', name, 'open', len(E), 'faces', len(new), 'left', sum(1 for e in b.edges if len(e.link_faces) == 1))
for n, b in (('pin', pin), ('lever', lever), ('Body', bm)):
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-4)  # почти совпадающие вершины на срезе — заплата их не берёт
    cap(b, name=n); close_rest(b, n)
    bmesh.ops.dissolve_degenerate(b, edges=b.edges[:], dist=1e-5)   # нулевые треугольники заплат
print('ISL pin', [len(i) for i in islands(pin)], 'lever', [len(i) for i in islands(lever)], 'body', [len(i) for i in islands(bm)][:6])

Z0, Z1 = 0.1185, 0.122                                  # верх ручки и низ кольца после правки
kh = 0.06 / (2 * 0.0332); kx = 0.20 / (hi.x - lo.x); ky = 0.10 / (hi.y - lo.y); kz = Z0 / ZH
for b in (bm, pin, lever):
    for v in b.verts:
        p = v.co
        if p.z <= ZH: v.co = Vector((AX.x + (p.x - AX.x) * kh, AX.y + (p.y - AX.y) * kh, p.z * kz))
        elif p.z >= ZR: v.co = Vector((RC.x + (p.x - RC.x) * kx, RC.y + (p.y - RC.y) * ky, Z1 + (p.z - ZR) * (0.32 - Z1) / (hi.z - ZR)))
        else:
            t = (p.z - ZH) / (ZR - ZH); s = smooth(0, 1, np.array(t)).item()
            A = Vector((AX.x + (p.x - AX.x) * kh, AX.y + (p.y - AX.y) * kh, 0))
            B = Vector((RC.x + (p.x - RC.x) * kx, RC.y + (p.y - RC.y) * ky, 0))
            v.co = A.lerp(B, s); v.co.z = Z0 + (Z1 - Z0) * t
lo2, hi2 = bbox(bm); print('OUT', [round(x, 4) for x in lo2], [round(x, 4) for x in hi2])
for z in (0.06, 0.2, 0.25):
    c_, s_ = section(bm, z); print('SEC', z, [round(x, 4) for x in s_])
# скоба Tripo рваная (после отделения 15 открытых рёбер) — строим заново полосой 2 × 0,4 см по её же месту,
# UV — маленькое пятно банки у скобы (тёмный чугун; ближайшие точки по вершинам дают полосы через острова)
from split_kit import UVSource
ll, lh = bbox(lever)
M = [v.co for v in lever.verts if 0.03 < v.co.z < 0.10]
YC = (min(p.y for p in M) + max(p.y for p in M)) / 2; XC = float(np.median([p.x for p in M]))
RB = [v.co for v in bm.verts if v.co.z > Z0 and abs(v.co.x - 0.031) < 0.006 and abs(v.co.y - YC) < 0.012]
ZT = min(p.z for p in RB) if RB else 0.128
print('LEVER old', [round(x, 4) for x in ll], [round(x, 4) for x in lh], 'XC', round(XC, 4), 'YC', round(YC, 4), 'ring bottom', round(ZT, 4))
can = bm.copy(); bmesh.ops.delete(can, geom=[f for f in can.faces if f.calc_center_median().z > 0.105], context='FACES')
src = UVSource(can); can.free(); lever.free(); U0 = src.at((XC, YC, 0.06))   # одно пятно чугуна, ±5 px
lever = bmesh.new(); uvl = lever.loops.layers.uv.new('UVMap')
path = [(XC - 0.004, 0.010), (XC - 0.001, 0.016), (XC, 0.024), (XC, 0.100), (XC - 0.002, 0.113),
        (XC - 0.008, 0.1205), (0.029, ZT + 0.003)]
T2, WD = 0.0045, 0.020
rings = []
for i, (x, z) in enumerate(path):
    a = Vector((path[min(i + 1, len(path) - 1)][0] - path[max(i - 1, 0)][0], 0, path[min(i + 1, len(path) - 1)][1] - path[max(i - 1, 0)][1])).normalized()
    n = Vector((a.z, 0, -a.x))                              # наружу (+x) для вертикального участка
    c = Vector((x, YC, z)); rings.append([lever.verts.new(c + n * sx * T2 / 2 + Vector((0, sy * WD / 2, 0)))
                                          for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
for r0, r1 in zip(rings, rings[1:]):
    for k in range(4): lever.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
lever.faces.new(list(reversed(rings[0]))); lever.faces.new(rings[-1])
bmesh.ops.recalc_face_normals(lever, faces=lever.faces[:])
for f in lever.faces:
    for l in f.loops: l[uvl].uv = (U0[0] + (l.vert.co.z - 0.06) * 0.04, U0[1] + (l.vert.co.y - YC) * 0.04)
pl, ph = bbox(pin); ll, lh = bbox(lever)
print('PIN', [round(x, 4) for x in pl], [round(x, 4) for x in ph], 'LEVER', [round(x, 4) for x in ll], [round(x, 4) for x in lh])

# головка чеки: самая правая точка чеки на её верхней высоте (стержень), шарнир скобы — её верх
PH = [v.co for v in pin.verts if v.co.z > ph.z - 0.012]
pin_head = Vector((max(p.x for p in PH), sum(p.y for p in PH) / len(PH), sum(p.z for p in PH) / len(PH)))
LT = [v.co for v in lever.verts if v.co.z > lh.z - 0.006]
lever_top = Vector((sum(p.x for p in LT) / len(LT), sum(p.y for p in LT) / len(LT), lh.z))
ring_c = Vector((RC.x, RC.y, 0.22))
pts = {'grip_r': Vector((AX.x, AX.y, 0.06)), 'core_glow': ring_c, 'fx_wave': ring_c.copy()}   # точка pin — начало узла pin
print('PTS', {n: [round(x, 3) for x in p] for n, p in pts.items()}, 'lever_top', [round(x, 3) for x in lever_top])
nodes_out(root, {'Body': (bm, Vector((0, 0, 0))), 'lever': (lever, lever_top), 'pin': (pin, pin_head)}, pts, None, [mat])
finish(OUT)

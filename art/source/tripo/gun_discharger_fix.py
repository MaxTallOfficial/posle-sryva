"""Разрядный карабин gun_discharger: 1,0 × 0,18 × 0,32 м, дуло (вилка) к −Y, правый бок к −X. d = y + 0,5 — от дула.
Узел cell (кассета ячеек, вынимается вниз; начало узла — середина верха кассеты). Точки: grip_r (начало координат),
grip_l, muzzle, fx_arc, stow; точка cell — начало узла cell.

Что было (2026-12-12, Tripo по картинке, 7728 тр., после finish.py rot 180, длина 1,0): одна цельная оболочка без дыр;
ближний конденсатор на правом боку коробки (центр x −0,061, z 0,227), дальний — на левом боку, но задран вверх
(z 0,205–0,285, выше верха коробки 0,279) — на картинке он лежит поверх коробки; рыжий налёт на стали; изоляторы
кремовые; рамка приклада — трубы 2,9–3,2 см.
ТЗ (fix_ru «После картинки»): дальний конденсатор опустить на дальний бок, зеркально ближнему, на той же высоте;
убрать рыжий налёт; рамка приклада до 3 см; изоляторы — белый фарфор.
Что сделано:
- дальний конденсатор срезан плоскостью x = 0,0445 (дальняя стенка коробки), срез закрыт; на его место — зеркальная
  копия ближнего (срезанного по x = −0,0445) с той же текстурой: оба на z 0,183–0,270;
- рамка приклада (d 0,76–0,965) раздута по нормалям на 1,5 мм с каждой стороны: трубы 3,2–3,5 см (было 2,9–3,2);
- текстура: рыжина (r − b) на всём, кроме медной обмотки, сведена к тёмно-серой стали той же яркости; изоляторы
  (выше ствола, d 0,19–0,40) — нейтральный белый фарфор, тени и скол сохранены;
- сетка сведена до 7950 тр. (decimate_to до выгрузки, ×0,92);
- кассета (под коробкой, d 0,39–0,565, ниже z 0,162) отделена узлом cell, оба среза закрыты.
brun.sh finish.py gun_discharger → brun.sh gun_discharger_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, tempfile
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, cap, mirror
from tools8a_kit import decimate_to, nodes_out, islands, bbox, section, tex_image, tex_pixels, save_tex
from paint_kit import texels, smooth, lum
from fix_kit import finish

ID = 'gun_discharger'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
TEX = os.path.join(tempfile.gettempdir(), f'{ID}_tex.jpg')
root, bm_body, bm = load(SRC, ID); mat = bm_body.data.materials[0]
D = lambda c: c.y + 0.5                                   # расстояние от дула
AXX, AXZ = 0.0045, 0.2245                                  # ось ствола (по сечениям)


def close(b, name):
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-4)
    cap(b, name=name)
    uvl = b.loops.layers.uv.active
    E = [e for e in b.edges if len(e.link_faces) == 1]
    new = bmesh.ops.holes_fill(b, edges=E, sides=0)['faces'] if E else []
    new = bmesh.ops.triangulate(b, faces=new)['faces'] if new else []
    for f in new:
        for l in f.loops:
            o = [x for x in l.vert.link_loops if x.face not in new]
            if o: l[uvl].uv = o[0][uvl].uv
    bmesh.ops.dissolve_degenerate(b, edges=b.edges[:], dist=1e-5)
    print('CLOSE', name, 'left open', sum(1 for e in b.edges if len(e.link_faces) == 1))


# ================================================================ дальний конденсатор → зеркало ближнего
CAN = lambda c: 0.39 < D(c) < 0.66 and c.z > 0.175
XC = 0.0445
cut(bm, (XC, 0, 0), (1, 0, 0), lambda c: CAN(c) and abs(c.x - XC) < 0.03)
cut(bm, (-XC, 0, 0), (1, 0, 0), lambda c: CAN(c) and abs(c.x + XC) < 0.03)
old = take(bm, lambda c, f: CAN(c) and c.x > XC); lo, hi = bbox(old); old.free()
print('FAR old', [round(x, 3) for x in lo], [round(x, 3) for x in hi])
near = take(bm, lambda c, f: CAN(c) and c.x < -XC); lo, hi = bbox(near)
print('NEAR', [round(x, 3) for x in lo], [round(x, 3) for x in hi])
far = near.copy(); mirror(far, (0, 0, 0), 0)
me = bpy.data.meshes.new('tmp')
for b in (near, far):
    b.to_mesh(me); bm.from_mesh(me); b.free()
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)   # сшить обратно по срезам
close(bm, 'Body cans')

# ================================================================ рамка приклада толще
n = 0
for v in bm.verts:
    d = D(v.co)
    if 0.755 < d < 0.97 and v.co.z > 0.05:
        k = smooth(0.755, 0.775, np.array(d)).item() * (1 - smooth(0.955, 0.968, np.array(d)).item())
        if k > 0: v.co += v.normal * 0.0015 * k; n += 1
print('STOCK inflated verts', n)
for d in (0.78, 0.84, 0.90):
    cs = [e for e in bm.edges if (e.verts[0].co.y + 0.5 - d) * (e.verts[1].co.y + 0.5 - d) < 0]
    Q = [p.lerp(q, (d - 0.5 - p.y) / (q.y - p.y)) for p, q in ((e.verts[0].co, e.verts[1].co) for e in cs)]
    print('STOCK d', d, 'x', round(max(q.x for q in Q) - min(q.x for q in Q), 4))

# ================================================================ текстура
img = tex_image(mat); px = tex_pixels(img).copy(); H, W = px.shape[:2]
F = list(bm.faces)
INS = lambda c: 0.19 < D(c) < 0.40 and c.z > 0.273
ys, xs, P, N = texels(bm, [f for f in F if not INS(f.calc_center_median())], W, H)
d_ = P[:, 1] + 0.5; r_ = np.hypot(P[:, 0] - AXX, P[:, 2] - AXZ)
coil = (d_ > 0.095) & (d_ < 0.21) & (r_ > 0.041)
c = px[ys, xs, :3]; L = lum(c)
rust = smooth(0.025, 0.09, c[:, 0] - c[:, 2]) * (~coil) * (1 - smooth(0.55, 0.7, L))
steel = np.array([0.97, 1.0, 1.04])[None] * (L * 0.95)[:, None]
px[ys, xs, :3] = (c * (1 - rust[:, None]) + steel * rust[:, None]).clip(0, 1)
print('RUST texels', len(ys), 'share', round(float((rust > 0.5).mean()), 3))
ys, xs, P, N = texels(bm, [f for f in F if INS(f.calc_center_median())], W, H)
c = px[ys, xs, :3]; L = lum(c); por = smooth(0.30, 0.42, L)
med = float(np.median(L[por > 0.5])) if (por > 0.5).any() else 0.7
g = np.clip(0.90 + (L - med) * 0.9, 0, 1)
white = g[:, None] * np.array([1.0, 0.995, 0.975])[None]
px[ys, xs, :3] = (c * (1 - por[:, None]) + white * por[:, None]).clip(0, 1)
print('INSULATORS texels', len(ys), 'porcelain', round(float((por > 0.5).mean()), 3), 'median was', round(med, 3))
save_tex(mat, px, TEX)

# ================================================================ кассета → узел cell
ZC = 0.162
CAS = lambda c: 0.39 < D(c) < 0.565
cut(bm, (0, 0, ZC), (0, 0, 1), lambda c: CAS(c) and abs(c.z - ZC) < 0.04)
cell = take(bm, lambda c, f: CAS(c) and c.z < ZC)
print('CELL islands', sorted((len(i) for i in islands(cell)), reverse=True)[:6])
close(cell, 'cell'); close(bm, 'Body')
cl, ch = bbox(cell)
print('CELL box d', round(cl.y + 0.5, 3), round(ch.y + 0.5, 3), 'x', round(cl.x, 3), round(ch.x, 3), 'z', round(cl.z, 3), round(ch.z, 3))
cell_top = Vector(((cl.x + ch.x) / 2, (cl.y + ch.y) / 2, ch.z))

# ================================================================ точки
gc, gs = section(bm, 0.12, lambda p: 0.62 < D(p) < 0.78)          # рукоять
grip_r = Vector((gc.x, gc.y, 0.12))
pts = {'grip_r': grip_r,
       'grip_l': Vector((AXX, 0.32 - 0.5, AXZ - 0.045)),          # под стволом между обмоткой и коробкой
       'muzzle': Vector((AXX, -0.5, AXZ)),
       'fx_arc': Vector((AXX, -0.5 + 0.02, AXZ)),                 # между электродами вилки
       'stow': Vector((0.0, 0.55 - 0.5, 0.22))}
print('PTS', {k: [round(x, 3) for x in v] for k, v in pts.items()}, 'grip size', [round(x, 3) for x in gs])
for b in (bm, cell):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
nodes_out(root, {'Body': (bm, Vector((0, 0, 0))), 'cell': (cell, cell_top)}, pts, 'grip_r', [mat])
decimate_to(7950)   # срезы, заплаты и копия конденсатора дали ~8600
ms = [o for o in bpy.data.objects if o.type == 'MESH']
PP = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(max(p[i] for p in PP) - min(p[i] for p in PP), 4) for i in range(3)])
finish(OUT)

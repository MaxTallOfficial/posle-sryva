"""Титановая снайперская винтовка gun_ti_sniper: 1,55 м, дуло к −Y, правый бок (рукоять затвора) к −X.
d = y − y_min — от дула. Ось ствола x 0, z 0,32.
Узел bolt (рукоять затвора; начало — корень рукояти у коробки). Точки: grip_r (начало координат), grip_l, muzzle,
eject, stow; точка bolt — начало узла bolt.

Что было (2026-12-12, Tripo по картинке, после finish.py rot 180, длина 1,55): прицел 68,5–117 над рукоятью затвора
(105,5–109,5); цевьё-шасси под стволом d 59–79 (коробка 79–106); выступ магазина перед скобой (d 99–101, до z 0,15);
опора приклада на 145,5.
ТЗ (fix_ru «После картинки»): прицел 33 см на 70–103, рукоять затвора на 107 свободна; цевьё срезать по переднему
краю коробки (85), ствол открыт 16–85; убрать выступ магазина перед скобой; приклад 112–155, опора на 142.
Что сделано:
- прицел сжат по длине в 70–103 (×0,68), обе опоры перенесены целиком без сжатия, планка на коробке не тронута;
- ствол d 18,6–78,2 построен заново цилиндром Ø4 см (у Tripo сросся с цевьём), цвет — медианы верха и бока старого ствола;
- цевьё срезано плоскостью под стволом (z 0,2985) от d 0,55 до переднего края коробки 0,79, срезы закрыты;
- выступ магазина срезан (d 98,5–100,6, ниже z 0,188);
- рукоять затвора отделена узлом bolt по боку коробки (x −0,040).
Не сделано (мелочь, по слову координатора): опора остаётся на 145,5 вместо 142; приклад остаётся ~115–155 (переходник у коробки), удлинение требует сдвига рукояти — по записи коробка
85–112, у модели 79–106 + рукоять 110–124.
brun.sh finish.py gun_ti_sniper → brun.sh gun_ti_sniper_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, check_open
from tools8a_kit import decimate_to, nodes_out, bbox, section
from fix_kit import finish
from guns6_kit import close, islands_of, FreeAtlas, newbm, loft, ring_y
from tools8a_kit import tex_image, tex_pixels
from paint_kit import texels

ID = 'gun_ti_sniper'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
Y0 = min(v.co.y for v in bm.verts)
D = lambda c: c.y - Y0
Yd = lambda d: d + Y0

def chop(plane_co, plane_no, near, kill, name):
    cut(bm, plane_co, plane_no, near)
    old = take(bm, lambda c, f: kill(c))
    if old.faces:
        lo, hi = bbox(old); print('CHOP', name, len(old.faces), 'd', round(lo.y - Y0, 3), round(hi.y - Y0, 3), 'z', round(lo.z, 3), round(hi.z, 3))
    else: print('CHOP', name, 0)
    old.free()

# ================================================================ цевьё под стволом
chop((0, 0, 0.2985), (0, 0, 1), lambda c: 0.54 < D(c) < 0.80 and abs(c.z - 0.2985) < 0.03, lambda c: False, 'forend-plane')
cut(bm, (0, Yd(0.79), 0), (0, 1, 0), lambda c: abs(D(c) - 0.79) < 0.02 and c.z < 0.2985)
chop((0, 0, 0), (0, 0, 1), lambda c: False, lambda c: 0.54 < D(c) < 0.79 and c.z < 0.2985, 'forend')
# носок цевья выше плоскости — всё, что дальше 2,25 см от оси ствола
# носок цевья по бокам и под стволом: ниже оси и дальше 2,6 см от неё (ствол r ≤ 2,2 см, ось x 0,004 z 0,322)
tip = lambda c: 0.18 < D(c) < 0.785 and c.z < 0.318 and ((c.x - 0.004) ** 2 + (c.z - 0.322) ** 2) ** 0.5 > 0.026
chop((0, 0, 0), (0, 0, 1), lambda c: False, tip, 'forend-tip')
# ================================================================ ствол 18,6–78,2 — заново цилиндром (у Tripo сросся с цевьём)
XB, ZB, RB = 0.004, 0.322, 0.020
rad = lambda c: ((c.x - XB) ** 2 + (c.z - ZB) ** 2) ** 0.5
img = tex_image(mat); px0 = tex_pixels(img); H, W = px0.shape[:2]
def med(sel):
    ys, xs, P, N = texels(bm, [f for f in bm.faces if sel(f.calc_center_median(), f.normal)], W, H)
    return np.median(px0[ys, xs, :3], 0)
b_top = med(lambda c, n: 0.20 < D(c) < 0.45 and rad(c) < 0.03 and n.z > 0.8)
b_side = med(lambda c, n: 0.20 < D(c) < 0.45 and rad(c) < 0.03 and n.x < -0.8)
print('BARREL colour top', b_top.round(3), 'side', b_side.round(3))
for dc in (0.186, 0.782):
    cut(bm, (0, Yd(dc), 0), (0, 1, 0), lambda c: abs(D(c) - dc) < 0.02 and rad(c) < 0.04)
chop((0, 0, 0), (0, 0, 1), lambda c: False, lambda c: 0.186 < D(c) < 0.782 and (rad(c) < 0.035 or (D(c) < 0.40 and rad(c) < 0.07)), 'barrel')
# ================================================================ выступ магазина перед скобой
cut(bm, (0, 0, 0.188), (0, 0, 1), lambda c: 0.975 < D(c) < 1.02 and abs(c.z - 0.188) < 0.02)
cut(bm, (0, Yd(1.006), 0), (0, 1, 0), lambda c: abs(D(c) - 1.006) < 0.01 and c.z < 0.20)
chop((0, 0, 0), (0, 0, 1), lambda c: False, lambda c: 0.975 < D(c) < 1.006 and c.z < 0.188, 'mag-stub')

# ================================================================ рукоять затвора — узел bolt
XS = -0.040
cut(bm, (XS, 0, 0), (1, 0, 0), lambda c: 1.045 < D(c) < 1.105 and 0.22 < c.z < 0.295 and abs(c.x - XS) < 0.02)
bolt = take(bm, lambda c, f: 1.045 < D(c) < 1.105 and 0.22 < c.z < 0.295 and c.x < XS)
bl, bh = bbox(bolt); print('BOLT d', round(bl.y - Y0, 3), round(bh.y - Y0, 3), 'x', round(bl.x, 3), round(bh.x, 3), 'z', round(bl.z, 3), round(bh.z, 3))
close(bm, 'Body'); close(bolt, 'bolt')
for _ in range(5):   # обрывки старого ствола внутри нового: грани на открытых рёбрах у оси
    oe = [e for e in bm.edges if len(e.link_faces) == 1 and 0.20 < D((e.verts[0].co + e.verts[1].co) / 2) < 0.765 and 0.30 < (e.verts[0].co.z + e.verts[1].co.z) / 2 < 0.345]
    if not oe: break
    bmesh.ops.delete(bm, geom=list({f for e in oe for f in e.link_faces}), context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
print('OPENAT', sorted({(round(D((e.verts[0].co + e.verts[1].co) / 2), 3), round((e.verts[0].co.z + e.verts[1].co.z) / 2, 3)) for e in bm.edges if len(e.link_faces) == 1}))

AT = FreeAtlas(mat, [bm, bolt])
AT.alloc('barrel', 1, 2)
ang = np.linspace(0, 1, 64)[:, None]                                  # 0 — верх, 0,5 — низ
lit = np.clip(np.cos(ang * 2 * np.pi) * 0.5 + 0.5, 0, 1)
bc = np.maximum(b_top, b_side)
tile = bc[None] * (0.6 + 0.4 * lit) + bc[None] * 0.35 * np.clip(np.cos(ang * 2 * np.pi), 0, 1) ** 6
AT.put('barrel', np.repeat(np.clip(tile, 0, 1)[:, None, :], 32, 1))
AT.save(mat, ID)
NB = 24
S = newbm()
loft(S, [ring_y(Yd, d, XB, ZB, RB, RB, NB) for d in (0.180, 0.48, 0.790)],
     lambda co, i, k: AT.uv('barrel', 0.5, k / NB), caps=True, cap_uv=lambda co: AT.uv('barrel', 0.5, 0.5))
me = bpy.data.meshes.new('b'); S.to_mesh(me); bm.from_mesh(me); S.free()

# ================================================================ прицел 70–103
MW = [(0.805, 0.895), (0.965, 1.040)]            # опоры — целиком
sc = lambda d: float(np.interp(d, [0.685, 1.172], [0.700, 1.030]))
def scope_v(c):
    d = D(c)
    return 0.66 < d < 1.18 and c.z > (0.352 if d < 0.78 else 0.369)
nm = ns = 0
for v in bm.verts:
    d = D(v.co)
    w = next(((w0, w1) for w0, w1 in MW if w0 < d < w1 and v.co.z > 0.352), None)
    if w:
        m = (w[0] + w[1]) / 2; v.co.y = Yd(d + sc(m) - m); nm += 1
    elif scope_v(v.co):
        v.co.y = Yd(sc(d)); ns += 1
print('SCOPE verts', ns, 'mounts', nm, 'mount shift', [round(sc((w0 + w1) / 2) - (w0 + w1) / 2, 3) for w0, w1 in MW])

for b in (bm, bolt):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
check_open('Body', bm); check_open('bolt', bolt)

# ================================================================ точки, узлы, выгрузка
gc, gs = section(bm, 0.13, lambda p: 1.08 < D(p) < 1.30)
print('GRIP section z 0.13 d', round(gc.y - Y0, 3), 'x', round(gc.x, 3), 'size', [round(x, 3) for x in gs])
piv = Vector((XS + 0.003, (bl.y + bh.y) / 2, (bl.z + bh.z) / 2))
pts = {'grip_r': Vector((gc.x, gc.y, 0.13)),
       'grip_l': Vector((0.0, Yd(0.72), 0.29)),          # под стволом перед коробкой
       'muzzle': Vector((0.0, Y0, 0.32)),
       'eject': Vector((-0.04, Yd(0.96), 0.32)),
       'stow': Vector((0.0, Yd(0.90), 0.25))}
print('PTS', {k: [round(x, 3) for x in v] for k, v in pts.items()})
nodes_out(root, {'Body': (bm, Vector((0, 0, 0))), 'bolt': (bolt, piv)}, pts, 'grip_r', [mat])
decimate_to(8000)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
PP = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(max(p[i] for p in PP) - min(p[i] for p in PP), 4) for i in range(3)])
finish(OUT)

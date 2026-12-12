"""Армейская винтовка gun_army_rifle: 1,3 м, дуло к −Y, правый бок (окно выброса) к −X; d = y + 0,65 — от дула.
Узлы mag (магазин, выходит вниз; начало — середина верха) и bipod (сошки; начало — шарнир на 35 см).
Точки: grip_r (начало координат), grip_l, muzzle, eject, stow; точки mag и bipod — начала узлов mag и bipod.

Что было (2026-12-12, Tripo по картинке, 7362 тр., после finish.py rot 180, длина 1,3): прицел-труба с кольцами,
барабанами и планкой на d 54–108, верх 0,397; белая «камера» — только колпак на конце трубы; сошки висят на 6 см
ниже цевья (крепление 40–47, ступни 18,5); магазин 72–83, скоба 83–92, рукоять 91–104; приклад 100–130.
ТЗ (fix_ru «После картинки»): прицел снять целиком с кольцами, барабанами и планкой; новый на коробке 68–90 см:
короткий корпус из гладкого белого пластика шире коробки, спереди большая круглая чёрная линза с холодным бликом,
рваный край сзади; сошки прижать к стволу (шарнир 35, ступни 15); приклад удлинить до 98–130.
Что сделано:
- всё выше верха коробки (z 0,262) на d 66–91,5 и всё выше 0,28 на d 50–112 снято (труба, кольца, барабаны, планка),
  срез закрыт;
- по длине: 0–60 без изменений, 60–100 сжато в 60–98, приклад 100–130 растянут в 98–130;
- новый прицел (строится здесь): белый корпус 10 × 7,2 см (коробка 7 см) на d 68–90, рваный задний край с толщиной
  стенки, внутри тёмный модуль камеры; спереди линза Ø 6,2 см с картинки (чёрная, холодный голубой блик) в белом
  лице корпуса; текстура корпуса — белый пластик с картинки без контура и без нарисованной светотени;
- сошки (старые ноги Tripo) сжаты по длине ×0,8, подняты на 6,6 см и сдвинуты к оси на 1,5 см: ступни на 15, шарнир 35,
  ноги вплотную под стволом по бокам (ширина по ступням 9 см);
- новые куски текстуры — в свободных клетках атласа Tripo (новой карты нет).
brun.sh finish.py gun_army_rifle → brun.sh gun_army_rifle_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, check_open
from tools8a_kit import decimate_to, nodes_out, bbox, section
from fix_kit import finish
from b6_kit import concept, rect, crop, blur
from guns6_kit import FreeAtlas, loft, ring_y, close, remap, clean, lum, newbm

ID = 'gun_army_rifle'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
Y0 = min(v.co.y for v in bm.verts)
D = lambda c: c.y - Y0
Yd = lambda d: d + Y0
print('MUZZLE y', round(Y0, 4))

# ================================================================ старый прицел долой
ZR = 0.262
cut(bm, (0, 0, ZR), (0, 0, 1), lambda c: 0.66 < D(c) < 0.915 and 0.25 < c.z < 0.30 and abs(c.x) < 0.045)
old = take(bm, lambda c, f: (0.66 < D(c) < 0.915 and c.z > ZR + 0.0005) or (0.50 < D(c) < 1.12 and c.z > 0.28))
lo, hi = bbox(old); print('SCOPE removed', len(old.faces), 'faces d', round(lo.y - Y0, 3), round(hi.y - Y0, 3), 'z', round(lo.z, 3), round(hi.z, 3)); old.free()

# ================================================================ сошки и магазин — отдельно
cut(bm, (0, 0, 0.176), (0, 0, 1), lambda c: 0.39 < D(c) < 0.49 and abs(c.z - 0.176) < 0.03)
bip = take(bm, lambda c, f: 0.15 < D(c) < 0.49 and c.z < 0.176)
lo, hi = bbox(bip); print('BIPOD d', round(lo.y - Y0, 3), round(hi.y - Y0, 3), 'x', round(lo.x, 3), round(hi.x, 3), 'z', round(lo.z, 3), round(hi.z, 3))
ZM = 0.148
cut(bm, (0, 0, ZM), (0, 0, 1), lambda c: 0.70 < D(c) < 0.835 and abs(c.z - ZM) < 0.03)
mag = take(bm, lambda c, f: 0.705 < D(c) < 0.832 and c.z < ZM)
lo, hi = bbox(mag); print('MAG d', round(lo.y - Y0, 3), round(hi.y - Y0, 3), 'x', round(lo.x, 3), round(hi.x, 3), 'z', round(lo.z, 3), round(hi.z, 3))
for b, n in ((bm, 'Body'), (bip, 'bipod'), (mag, 'mag')): close(b, n)

AT = FreeAtlas(mat, [bm, bip, mag])

# ================================================================ по длине: приклад 98–130
KEYS = [(-1, -1), (0.60, 0.60), (1.00, 0.98), (1.30, 1.30), (2, 2)]
for b in (bm, mag):
    remap(b, [(Yd(p), Yd(q)) for p, q in KEYS])

# ================================================================ сошки к стволу: ступни 15, шарнир 35
lo, hi = bbox(bip); F0 = lo.y - Y0; K = 0.8
for v in bip.verts:
    v.co.y = Yd(0.15 + (v.co.y - Y0 - F0) * K); v.co.z += 0.066
    ax_ = abs(v.co.x); v.co.x = math.copysign(ax_ - 0.015 if ax_ >= 0.03 else ax_ * 0.5, v.co.x)   # ноги к стволу
lo, hi = bbox(bip); print('BIPOD new d', round(lo.y - Y0, 3), round(hi.y - Y0, 3), 'z', round(lo.z, 3), round(hi.z, 3))

# ================================================================ текстура: куски с картинки
C = concept(ID)
W0 = crop(C, 925, 772, 1000, 835, 300, 252)
W0 = clean(W0, (lum(W0) > 0.55) & (np.abs(W0[..., 0] - W0[..., 2]) < 0.16))
base = np.median(W0.reshape(-1, 3), 0); det = W0 - blur(W0, 24)               # без нарисованной светотени
WHITE = np.clip(base + blur(det, 2) * 0.35, 0, 1); WHITE = np.concatenate([WHITE, WHITE[:, ::-1]], 1)   # зеркальный повтор без шва
print('WHITE base', base.round(3))
LENS = rect(C, (1014, 770), (1110, 770), (1014, 914), (1110, 914), 256, 256)
yy, xx = np.mgrid[0:256, 0:256]; rr = np.hypot(xx - 127.5, yy - 127.5) / 128
LENS[rr > 0.97] = LENS[(rr > 0.88) & (rr < 0.94)].mean(0)                     # угол куска — тёмный обод
AT.alloc('white', 8, 4); AT.put('white', WHITE)
AT.alloc('lens', 4, 4); AT.put('lens', LENS)
AT.alloc('inner', 1, 1); AT.fill('inner', base * 0.42)
AT.alloc('dark', 1, 1); AT.fill('dark', (0.055, 0.058, 0.064))
AT.alloc('core', 2, 2); AT.put('core', np.clip(crop(C, 1030, 845, 1060, 905, 64, 64) * 0.7, 0, 1))
AT.save(mat, ID)

# ================================================================ новый прицел: корпус камеры на 68–90
S = newbm()
XC, ZC, RX, RZ, N = 0.0, ZR + 0.036 - 0.007, 0.050, 0.036, 32
DF, DB = 0.680, 0.878                       # лицо и начало рваного края
JAG = [0.0, 0.7, 0.25, 1.0, 0.45, 0.85, 0.1, 0.6, 0.95, 0.3, 0.75, 0.05, 0.55, 0.9, 0.2, 0.65,
       0.0, 0.8, 0.35, 1.0, 0.5, 0.15, 0.7, 0.9, 0.3, 0.6, 0.05, 0.85, 0.4, 0.95, 0.2, 0.55]
rear = lambda k: DB + 0.022 * JAG[k % N]
uw = lambda co, i, k: AT.uv('white', (co.y - Yd(DF)) / 0.22, k / N)
ring = lambda d, sc, th=0.0: ring_y(Yd, d, XC, ZC, RX * sc - th, RZ * sc - th, N, pw=3.0)
outer = [ring(DF, 0.93), ring(DF + 0.006, 1.0), ring(0.80, 1.0)]
R_ = ring(0.80, 1.0); outer.append([Vector((p.x, Yd(rear(k)), p.z)) for k, p in enumerate(R_)])
TH = 0.004
inner_rear = [Vector((p.x, Yd(rear(k)), p.z)) for k, p in enumerate(ring(0.80, 1.0, TH))]
inner_front = ring(0.70, 1.0, TH)
rings = outer + [inner_rear, inner_front]
def uv_shell(co, i, k):
    if i <= 3: return uw(co, i, k)
    return AT.uv('inner', 0.5, 0.5)
F, Cp, R = loft(S, rings, uv_shell, caps=False)
uvl = S.loops.layers.uv.active
ngon = S.faces.new(R[-1])                                            # дно полости (за модулем камеры)
for l in ngon.loops: l[uvl].uv = AT.uv('inner', 0.5, 0.5)
# лицо: кольцо от края корпуса до линзы, трубка линзы, линза
RL = 0.031
circ = [Vector((XC + RL * math.sin(2 * math.pi * k / N), Yd(DF), ZC + RL * math.cos(2 * math.pi * k / N))) for k in range(N)]
circ2 = [Vector((p.x, Yd(DF + 0.004), p.z)) for p in circ]
cv = [S.verts.new(p) for p in circ]; cv2 = [S.verts.new(p) for p in circ2]
ov = R[0]
for k in range(N):
    j = (k + 1) % N
    f = S.faces.new((cv[k], cv[j], ov[j], ov[k]))
    for l in f.loops: l[uvl].uv = AT.uv('white', 0.02, (l.vert.co.z - ZC + RZ) / (2 * RZ) * 0.3 + 0.35)
    f = S.faces.new((cv2[k], cv2[j], cv[j], cv[k]))
    for l in f.loops: l[uvl].uv = AT.uv('dark', 0.5, 0.5)
lens = S.faces.new(cv2)
for l in lens.loops:
    c = l.vert.co; l[uvl].uv = AT.uv('lens', (c.x - XC) / (2 * RL) + 0.5, (ZC - c.z) / (2 * RL) + 0.5)
bmesh.ops.recalc_face_normals(S, faces=S.faces[:])
# проверка направления: лицо корпуса должно смотреть к дулу (−Y)
if lens.normal.y > 0: bmesh.ops.reverse_faces(S, faces=S.faces[:])
print('LENS normal', [round(x, 2) for x in lens.normal])
# модуль камеры внутри
RC = 0.024
cr = lambda d: [Vector((XC + RC * math.sin(2 * math.pi * k / 16), Yd(d), ZC + RC * math.cos(2 * math.pi * k / 16))) for k in range(16)]
loft(S, [cr(0.70), cr(0.885)], lambda co, i, k: AT.uv('core', k / 16, i), caps=True, cap_uv=lambda co: AT.uv('core', 0.5, 0.5))
check_open('scope', S)
me = bpy.data.meshes.new('s'); S.to_mesh(me); bm.from_mesh(me); S.free()

# ================================================================ точки, узлы, выгрузка
for b in (bm, bip, mag):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
check_open('Body', bm); check_open('bipod', bip); check_open('mag', mag)
gc, gs = section(bm, 0.10, lambda p: 0.88 < D(p) < 1.08)
print('GRIP section z 0.10 d', round(gc.y - Y0, 3), 'size', [round(x, 3) for x in gs])
ml, mh = bbox(mag); mag_top = Vector(((ml.x + mh.x) / 2, (ml.y + mh.y) / 2, mh.z))
bl, bh = bbox(bip); hinge = Vector((0.0, Yd(0.35), bh.z))
pts = {'grip_r': Vector((gc.x, gc.y, 0.10)),
       'grip_l': Vector((0.0, Yd(0.55), 0.20)),
       'muzzle': Vector((0.0, Y0, 0.243)),
       'eject': Vector((-0.036, Yd(0.72), 0.25)),
       'stow': Vector((0.0, Yd(0.70), 0.20))}
print('PTS', {k: [round(x, 3) for x in v] for k, v in pts.items()})
nodes_out(root, {'Body': (bm, Vector((0, 0, 0))), 'mag': (mag, mag_top), 'bipod': (bip, hinge)}, pts, 'grip_r', [mat])
decimate_to(8000)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
PP = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(max(p[i] for p in PP) - min(p[i] for p in PP), 4) for i in range(3)])
finish(OUT)

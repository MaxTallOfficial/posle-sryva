"""Рельсотрон gun_railgun: 1,5 м, дуло (концы рельсов) к −Y, правый бок к −X. d = y − y_min — от дула.
Ось рельсов x 0, z 0,335. Узлы: cell (кассета ячеек, вынимается вниз; начало — середина верха), ring_1…ring_8
(кольца для свечения, ring_1 — у дула на 5 см, ring_8 — на 75 см; начало — центр кольца).
Точки: grip_r (начало координат), grip_l (левая рука на обойме кассеты), muzzle, stow; точки cell и ring_* — начала узлов.

Что было (2026-12-12, Tripo по картинке, после finish.py rot 180, длина 1,5): рельсы стоят один над другим (z 26–30 и
37–41), длина 60 см, 7 колец, золотая скоба на торце коробки; задняя часть (коробка 60–85, кассета 63–85, оливковый
блок 85–108, рукоять 103–118, приклад 115–150) — вся раскладка сдвинута на 20 см к дулу; высота 0,46.
ТЗ (fix_ru «После картинки»): ствол собрать заново (рельсы и кольца Tripo удалить): два сплошных квадратных бруска
2,5×4 см рядом на одной высоте, щель 2,5 см насквозь до дула, длина от дула 80 см; восемь серебряных колец Ø12 см,
узлы ring_1…ring_8, через 10 см от 5 до 75 см от дула, вокруг обоих рельсов с зазором; по золотому контакту на внешней
стороне каждого рельса на 78–82 см; сверху щель видна по всей длине. Узел cell.
Что сделано:
- всё перед коробкой (d < 0,602: рельсы, кольца, передняя часть скобы) удалено; остаток золотой скобы на правом боку
  коробки перекрашен в цвет бока (светотень сохранена) — золота только два контакта;
- задняя часть целиком ×0,78 к точке (приклад 150, ось рельсов): коробка с 79,8 — место под рельсы 0–80, кассета
  81–98, высота ~0,36;
- рельсы: два бруска 2,5×4 см, x ±0,025 (щель 2,5 см), z 0,315–0,355, от дула до 0,83 (конец в коробке);
- кольца: 8 штук Ø12 см (внутри Ø9,6, зазор до углов рельсов ~5 мм), толщина 2 см, на 5…75 см;
- контакты: золотые плашки на внешних боках рельсов 78–82 см;
- цвета новых частей — медианы старых рельсов, колец (×1,6 — серебро) и скобы, в свободных клетках атласа.
brun.sh finish.py gun_railgun → brun.sh gun_railgun_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, cut, take, check_open
from tools8a_kit import nodes_out, bbox, section, tex_image, tex_pixels
from paint_kit import texels
from fix_kit import finish
from guns6_kit import close, FreeAtlas, newbm, loft, ring_y, lum
from tools8a_kit import save_tex
import tempfile

ID = 'gun_railgun'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, ID); mat = body.data.materials[0]
Y0 = min(v.co.y for v in bm.verts)
D = lambda c: c.y - Y0
Yd = lambda d: d + Y0
ZA = 0.335
uvl = bm.loops.layers.uv.active

# ================================================================ цвета старых частей
img = tex_image(mat); px0 = tex_pixels(img); H, W = px0.shape[:2]
def tex(sel):
    ys, xs, P, N = texels(bm, [f for f in bm.faces if sel(f.calc_center_median(), f.normal)], W, H)
    return px0[ys, xs, :3]
rail_c = np.median(tex(lambda c, n: 0.05 < D(c) < 0.55 and abs(c.x) < 0.03 and n.x < -0.8), 0)
ring_c = np.median(tex(lambda c, n: 0.05 < D(c) < 0.55 and abs(c.x) > 0.07 and abs(n.x) > 0.8), 0)
g = tex(lambda c, n: 0.555 < D(c) < 0.70 and 0.29 < c.z < 0.39 and c.x < -0.03)
gold_c = np.median(g[(g[:, 0] - g[:, 2]) > 0.12], 0)
print('COL rail', rail_c.round(3), 'ring', ring_c.round(3), 'gold', gold_c.round(3))
def face_rgb(f):
    u = sum((l[uvl].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
    return px0[min(H - 1, max(0, int((1 - u.y) * H))), min(W - 1, max(0, int(u.x * W))), :3]

# ================================================================ старый ствол долой, скоба долой
DF = 0.602
cut(bm, (0, Yd(DF), 0), (0, 1, 0), lambda c: abs(D(c) - DF) < 0.03)
old = take(bm, lambda c, f: D(c) < DF)
print('BARREL removed', len(old.faces)); old.free()
# скоба на правом боку коробки (d 0,602–0,675, выступает за бок) — перекрасить в цвет бока, светотень сохранить
body_c = np.median(tex(lambda c, n: 0.70 < D(c) < 0.80 and 0.30 < c.z < 0.38 and n.x < -0.8), 0)
BR = [f for f in bm.faces if DF - 0.01 < D(f.calc_center_median()) < 0.675 and 0.28 < f.calc_center_median().z < 0.40
      and f.calc_center_median().x < -0.060]
ys, xs, P, N = texels(bm, BR, W, H)
px1 = px0.copy(); L = lum(px1[ys, xs, :3]); px1[ys, xs, :3] = np.clip(body_c[None] * (L / np.median(L))[:, None], 0, 1)
save_tex(mat, px1, os.path.join(tempfile.gettempdir(), f'{ID}_tex.jpg'))
print('GOLD bracket repainted faces', len(BR), 'texels', len(ys))

# ================================================================ кассета — узел cell
ZC = 0.19
cut(bm, (0, 0, ZC), (0, 0, 1), lambda c: 0.61 < D(c) < 0.88 and abs(c.z - ZC) < 0.03)
cell = take(bm, lambda c, f: 0.61 < D(c) < 0.88 and c.z < ZC)
cl, ch = bbox(cell); print('CELL d', round(cl.y - Y0, 3), round(ch.y - Y0, 3), 'z', round(cl.z, 3), round(ch.z, 3))
close(bm, 'Body'); close(cell, 'cell')


# ================================================================ задняя часть ×0,78 к прикладу
K = 0.78; PV = Vector((0.0, Yd(1.50), ZA))
for b in (bm, cell):
    for v in b.verts: v.co = PV + (v.co - PV) * K
print('BODY front d', round(min(D(v.co) for v in bm.verts), 3))

# ================================================================ атлас
AT = FreeAtlas(mat, [bm, cell])
ang = np.linspace(0, 1, 64)[:, None]
def band(c, hi=0.35, lo=0.6):
    lit = np.cos(ang * 2 * np.pi) * 0.5 + 0.5
    return np.repeat(np.clip(c[None] * (lo + (1 - lo) * lit) + c[None] * hi * lit ** 6, 0, 1)[:, None, :], 32, 1)
AT.alloc('rail', 1, 2); AT.put('rail', band(rail_c * 1.3, 0.35))
AT.alloc('ring', 1, 2); AT.put('ring', band(np.clip(ring_c * 1.6, 0, 1), 0.15, 0.78))
AT.alloc('gold', 1, 1); AT.fill('gold', gold_c)
AT.save(mat, ID)

def box(b, x0, x1, d0, d1, z0, z1, cellname):
    """брусок; развёртка: верх светлее (по нормали)"""
    S = newbm()
    r0 = [Vector((x0, Yd(d0), z1)), Vector((x1, Yd(d0), z1)), Vector((x1, Yd(d0), z0)), Vector((x0, Yd(d0), z0))]
    r1 = [Vector((p.x, Yd(d1), p.z)) for p in r0]
    t = {0: 0.02, 1: 0.25, 2: 0.5, 3: 0.75, 4: 0.98}
    loft(S, [r0, r1], lambda co, i, k: AT.uv(cellname, 0.5, t[k] * 0.5 + (0.0 if co.z > (z0 + z1) / 2 else 0.25)),
         caps=True, cap_uv=lambda co: AT.uv(cellname, 0.5, 0.3))
    me = bpy.data.meshes.new('x'); S.to_mesh(me); b.from_mesh(me); S.free()

# ================================================================ рельсы и контакты
RW, RH, GAP = 0.025, 0.04, 0.025
XR = GAP / 2 + RW / 2
for sx in (-1, 1):
    box(bm, sx * XR - RW / 2, sx * XR + RW / 2, 0.0, 0.83, ZA - RH / 2, ZA + RH / 2, 'rail')
    xo = sx * (XR + RW / 2)
    box(bm, min(xo, xo + sx * 0.006), max(xo, xo + sx * 0.006), 0.78, 0.82, ZA - 0.014, ZA + 0.014, 'gold')

# ================================================================ кольца
RO, RI, TW, NR = 0.06, 0.048, 0.02, 32
rings = {}
for i in range(8):
    dc = 0.05 + 0.10 * i
    S = newbm()
    R = [ring_y(Yd, dc - TW / 2, 0.0, ZA, RI, RI, NR), ring_y(Yd, dc - TW / 2, 0.0, ZA, RO, RO, NR),
         ring_y(Yd, dc + TW / 2, 0.0, ZA, RO, RO, NR), ring_y(Yd, dc + TW / 2, 0.0, ZA, RI, RI, NR),
         ring_y(Yd, dc - TW / 2, 0.0, ZA, RI, RI, NR)]
    loft(S, R, lambda co, ii, k: AT.uv('ring', 0.5, (0.5 - 0.5 * math.cos(2 * math.pi * k / NR)) * 0.5 + (0.0 if ii in (1, 2) else 0.25)), caps=False)
    bmesh.ops.remove_doubles(S, verts=S.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(S, faces=S.faces[:])
    bmesh.ops.triangulate(S, faces=S.faces[:])
    rings[f'ring_{i + 1}'] = (S, Vector((0.0, Yd(dc), ZA)))

for b in (bm, cell):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
check_open('Body', bm); check_open('cell', cell); check_open('ring_1', rings['ring_1'][0])

# ================================================================ точки, узлы, выгрузка
gc, gs = section(bm, 0.14, lambda p: 0.95 < D(p) < 1.20)
print('GRIP section z 0.14 d', round(gc.y - Y0, 3), 'x', round(gc.x, 3), 'size', [round(x, 3) for x in gs])
cl, ch = bbox(cell); cell_top = Vector(((cl.x + ch.x) / 2, (cl.y + ch.y) / 2, ch.z))
print('CELL now d', round(cl.y - Y0, 3), round(ch.y - Y0, 3), 'z', round(cl.z, 3), round(ch.z, 3))
pts = {'grip_r': Vector((gc.x, gc.y, 0.14)),
       'grip_l': Vector((0.0, (cl.y + ch.y) / 2, (cl.z + ch.z) / 2)),
       'muzzle': Vector((0.0, Y0, ZA)),
       'stow': Vector((0.0, Yd(0.95), 0.30))}
print('PTS', {k: [round(x, 3) for x in v] for k, v in pts.items()})
parts = {'Body': (bm, Vector((0, 0, 0))), 'cell': (cell, cell_top)}
parts.update(rings)
nodes_out(root, parts, pts, 'grip_r', [mat])
# упрощать только Tripo-части (кольца и рельсы — свои, лёгкие)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
fixed = sum(tri(o) for o in ms if o.name.startswith('ring_'))
tr = [o for o in ms if not o.name.startswith('ring_')]
tot = sum(tri(o) for o in tr)
if tot + fixed > 8000:
    r = (8000 - fixed) / tot * 0.995
    for o in tr:
        md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = r; md.use_collapse_triangulate = True
        with bpy.context.temp_override(object=o, active_object=o):
            bpy.ops.object.modifier_apply(modifier='dec')
print('TRIS', {o.name: tri(o) for o in ms if not o.name.startswith('ring_')}, 'rings', fixed, 'total', sum(tri(o) for o in ms))
PP = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(max(p[i] for p in PP) - min(p[i] for p in PP), 4) for i in range(3)])
finish(OUT)

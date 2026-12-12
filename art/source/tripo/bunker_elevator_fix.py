"""Грузовой лифт бункера (bunker_elevator): кабина 3,0 × 3,0 × 3,0 м без крыши.

Что было (2026-12-12, Tripo по одной изометрии, 8612 тр., после finish.py rot −90, высота 3,0): 2,5 × 2,6 × 3,0 — Tripo
«запёк» изометрию: кабина сужается кверху, стены завалены внутрь, внутри вздутия; блок стоит над балкой на 0,5 м,
колесо поперёк балки; створки, стойки и кабина — одна сетка (4118 вершин); две дверные петли на левой стойке.
ТЗ (fix_ru): блок повернуть на 90° (ось спереди назад, колесо вдоль балки) и опустить в паз балки — верх балки 3,0 м
высшая точка; масштаб по низу пола и верху балки; створки — узлы gate_l / gate_r от своих стоек; петли убрать;
два тонких направляющих рельса по заднему углу стен, кабина идёт по ним.

Что сделано: всё построено заново по записи (сетка Tripo кривая насквозь, выправлять нечего), текстура — с картинки
concept.png: куски граней выпрямлены по 4 углам (b6_kit.rect) и разложены по атласу 2048.
x — слева направо, y — спереди назад, z — вверх, начало — центр низа пола.
- пол 3,0 × 2,92 × 0,2 (сзади 8 см отданы рельсам), полоса спереди и рифлёный верх — с картинки;
- стены зад / лево / право 0,06 до 2,7 с ободом, стойки 0,2 × 0,2 спереди до 2,7 с наголовниками и болтами;
- балка 0,3 × 0,28 на ободах стен посередине глубины (2,7–3,0), в центре паз 0,72 × 0,14 со щеками до 2,52;
  блок Ø 0,54 с ручьём в пазу, ось спереди назад на 2,70, верх колеса 2,97 (узел pulley, крутится вокруг Y);
- направляющая створок 2,4–2,5 от стойки до стойки; створки: по 3 × 3 ромба из толстых косых полос в два слоя,
  заклёпки на узлах, стойки створок, по две подвески на направляющей (узлы gate_l, gate_r; начало — на своей стойке,
  складывание — сжатие по X к началу узла);
- пульт 0,16 × 0,34 на передней грани правой стойки, центр 1,3, две бледные кнопки одна над другой;
- рельсы: два тавра по задним углам (x ±1,30, y 1,43–1,50, 0–3,0 м), неподвижный узел rails; на кабине по два
  башмака на каждый рельс. Канат не строим (запрет картинки; ТЗ просит только рельсы).
Узлы: rails (стоит), cabin (ходит по Z) → gate_l, gate_r, pulley. Точки: use (перед пультом), spawn (центр пола, в cabin).
brun.sh finish.py bunker_elevator → brun.sh bunker_elevator_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, node, empty, check_open
from fix_kit import cbox, box
from b6_kit import TRIPO, concept, rect, crop, blur, Atlas, newbm, axis_of, outward, tri_count

ID = 'bunker_elevator'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

# ================================================================ атлас с картинки (углы кусков в пикселях concept.png)
def tile(p, W, H, nx, ny):
    """кусок p зеркальной плиткой nx × ny → W × H"""
    a = np.concatenate([p, p[:, ::-1]], 1); a = np.concatenate([a, a[::-1]], 0)
    big = np.tile(a, ((ny + 1) // 2, (nx + 1) // 2, 1))[:ny * p.shape[0], :nx * p.shape[1]]
    return crop(big, 0, 0, big.shape[1], big.shape[0], W, H)

WALL = rect(C, (890, 434), (1080, 256), (890, 1028), (1080, 852), 800, 1000)        # правая стена снаружи, столбец 0 — перед
g = np.linspace(0.62, 0.40, WALL.shape[0])[:, None, None]
WALL_IN = blur(WALL, 6) * g                                                          # тёмная кабина внутри, книзу темнее
FP = rect(C, (643, 1017), (696, 1026), (643, 1040), (696, 1049), 96, 48)
FP = FP - blur(FP, 12) + FP.reshape(-1, 3).mean(0)                                  # без перепада света: плитка без «одеяла»
FLOOR = tile(FP, 512, 512, 14, 28)
STRIPE = rect(C, (156, 993), (834, 1104), (158, 1029), (834, 1141), 1600, 96)
POST = crop(C, 166, 392, 211, 900, 128, 512)
CAP = crop(C, 160, 304, 244, 388, 128, 128)
BEAM = rect(C, (326, 189), (574, 216), (326, 228), (574, 255), 1024, 128)
BAR = crop(C, 511, 452, 522, 980, 32, 512)
RAIL = rect(C, (236, 359), (338, 377), (236, 383), (338, 401), 512, 64)
BOX = crop(C, 788, 638, 858, 776, 128, 256)
BTN = crop(C, 798, 671, 829, 702, 64, 64)
WHEEL = crop(C, 612, 101, 712, 199, 256, 256)

A = Atlas(2048)
A.put('wall', (0, 0, 1024, 1024), WALL)
A.put('wall_in', (1024, 0, 2048, 1024), WALL_IN)
A.put('floor', (0, 1024, 512, 1536), FLOOR)
A.put('post', (512, 1024, 640, 1536), POST)
A.put('cap', (640, 1024, 768, 1152), CAP)
A.put('bar', (768, 1024, 800, 1536), BAR)
A.put('box', (800, 1024, 928, 1280), BOX)
A.put('btn', (928, 1024, 992, 1088), BTN)
A.put('beam', (1024, 1024, 2048, 1152), BEAM)
A.put('rail', (1024, 1152, 2048, 1216), RAIL)
A.put('wheel', (1024, 1216, 1280, 1472), WHEEL)
A.fill('dark', (1280, 1216, 1344, 1280), (0.10, 0.09, 0.085))
A.put('stripe', (0, 1536, 1600, 1632), STRIPE)


# ================================================================ построители
def tb(B, lo, hi, ch, mp, plain=False):
    """коробка с фаской; mp — имя куска или {ось: имя}; куски растянуты на грань"""
    lo, hi = Vector(lo), Vector(hi); d = hi - lo
    F = box(B, lo, hi) if plain or ch <= 0 else cbox(B, lo, hi, ch)
    F = outward(B, F)
    for f in F:
        ax = axis_of(f); nm = mp.get(ax, mp.get('*')) if isinstance(mp, dict) else mp
        if ax[0] == 'x': fn = lambda p: ((p.y - lo.y) / d.y, (hi.z - p.z) / d.z)
        elif ax[0] == 'y': fn = lambda p: ((p.x - lo.x) / d.x, (hi.z - p.z) / d.z)
        else: fn = lambda p: ((p.x - lo.x) / d.x, (p.y - lo.y) / d.y)
        A.proj(B, [f], nm, fn)
    return F


def spot(B, faces, nm, s=0.5, t=0.5):
    uvl = B.loops.layers.uv.active; u = A.uv(nm, s, t)
    for f in faces:
        for l in f.loops: l[uvl].uv = u


def bar(B, p0, p1, w, y0, y1, nm='bar', ext=0.0):
    """полоса в плоскости XZ от p0 до p1 (x, z), ширина w, толщина y0…y1, фаска; UV вдоль куска nm"""
    p0, p1 = Vector((p0[0], 0, p0[1])), Vector((p1[0], 0, p1[1]))
    u = (p1 - p0).normalized(); p0 -= u * ext; p1 += u * ext; L = (p1 - p0).length
    s = Vector((u.z, 0, -u.x)); c = min(w, y1 - y0) * 0.28; ym = (y0 + y1) / 2; hw, hd = w / 2, (y1 - y0) / 2
    prof = [(-hw + c, -hd), (hw - c, -hd), (hw, -hd + c), (hw, hd - c), (hw - c, hd), (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c)]
    per = [0.0]
    for i in range(1, 9): per.append(per[-1] + math.dist(prof[i - 1], prof[i % 8]))
    R = [[B.verts.new(p + s * a + Vector((0, ym + b, 0))) for a, b in prof] for p in (p0, p1)]
    uvl = B.loops.layers.uv.active; F = []
    for k in range(8):
        f = B.faces.new((R[0][k], R[0][(k + 1) % 8], R[1][(k + 1) % 8], R[1][k])); F.append(f)
        for l, (ss, tt) in zip(f.loops, ((per[k], 0), (per[k + 1], 0), (per[k + 1], 1), (per[k], 1))):
            l[uvl].uv = A.uv(nm, ss / per[-1], 1 - tt)
    for r in (list(reversed(R[0])), R[1]):
        f = B.faces.new(r); F.append(f); spot(B, [f], nm)
    return outward(B, F)


def cyl(B, c, r, axis, a0, a1, n, nm, fn=None):
    """цилиндр вдоль оси axis (0/1/2) от a0 до a1 через точку c; UV плоско по fn или в точку куска"""
    c = Vector(c); i, j = [k for k in range(3) if k != axis]
    def P(ang, av):
        q = Vector(c); q[axis] = av; q[i] += r * math.cos(ang); q[j] += r * math.sin(ang); return q
    R = [[B.verts.new(P(2 * math.pi * k / n, av)) for k in range(n)] for av in (a0, a1)]
    F = [B.faces.new((R[0][k], R[0][(k + 1) % n], R[1][(k + 1) % n], R[1][k])) for k in range(n)]
    F += [B.faces.new(list(reversed(R[0]))), B.faces.new(R[1])]
    F = outward(B, F)
    if fn: A.proj(B, F, nm, fn)
    else: spot(B, F, nm, 0.5, 0.35)
    return F


# ================================================================ размеры
XP0, XP1 = 1.28, 1.48            # стойки по |x|
YP0, YP1 = -1.40, -1.20          # стойки по y
ZF, ZW, ZB = 0.20, 2.70, 3.00    # верх пола, верх стен, верх балки
XW0, XW1 = 1.38, 1.44            # боковые стены по |x| (изнутри, снаружи)
YB0, YB1 = 1.36, 1.42            # задняя стена
YG0, YG1 = -1.345, -1.265        # створки по y
ZG0, ZG1 = 0.22, 2.38            # стойки створок
PC = Vector((0, 0, 2.70)); RW = 0.27   # ось блока и радиус колеса
XR = 1.30                        # рельсы по |x|
SL = 0.36                        # полудлина паза

cab = newbm()
# ---------------------------------------------------------------- пол
tb(cab, (-1.5, -1.5, 0), (1.5, YB1, ZF), 0.025, {'y-': 'stripe', 'z+': 'floor', '*': 'beam'})
# ---------------------------------------------------------------- стены, ободы, углы
for sx in (-1, 1):
    lo, hi = (sx * XW1, YP1 - 0.02, ZF), (sx * XW0, YB1, ZW - 0.06)
    lo, hi = tuple(min(p, q) for p, q in zip(lo, hi)), tuple(max(p, q) for p, q in zip(lo, hi))
    tb(cab, lo, hi, 0.0, {('x-' if sx < 0 else 'x+'): 'wall', ('x+' if sx < 0 else 'x-'): 'wall_in', '*': 'beam'}, plain=True)
    lo, hi = (sx * (XW1 + 0.02), YP1 - 0.02, ZW - 0.08), (sx * (XW0 - 0.02), YB1 + 0.02, ZW)
    tb(cab, tuple(min(p, q) for p, q in zip(lo, hi)), tuple(max(p, q) for p, q in zip(lo, hi)), 0.012, 'beam')
    lo, hi = (sx * (XW1 + 0.02), YB0 - 0.02, ZF), (sx * (XW0 - 0.04), YB1 + 0.02, ZW - 0.08)
    tb(cab, tuple(min(p, q) for p, q in zip(lo, hi)), tuple(max(p, q) for p, q in zip(lo, hi)), 0.012, 'post')
tb(cab, (-XW0, YB0, ZF), (XW0, YB1, ZW - 0.06), 0.0, {'y+': 'wall', 'y-': 'wall_in', '*': 'beam'}, plain=True)
tb(cab, (-XW0 + 0.02, YB0 - 0.02, ZW - 0.08), (XW0 - 0.02, YB1 + 0.02, ZW), 0.012, 'beam')
# ---------------------------------------------------------------- стойки с наголовниками и болтами
for sx in (-1, 1):
    x0, x1 = sorted((sx * XP0, sx * XP1))
    tb(cab, (x0 + 0.01, YP0 + 0.01, ZF + 0.12), (x1 - 0.01, YP1 - 0.01, ZW - 0.12), 0.02, 'post')
    for z0, z1 in ((ZF, ZF + 0.14), (ZW - 0.14, ZW)):
        tb(cab, (x0, YP0, z0), (x1, YP1, z1), 0.025, {'y-': 'cap', '*': 'beam'})
        cyl(cab, ((x0 + x1) / 2, 0, (z0 + z1) / 2), 0.032, 1, YP0 - 0.018, YP0 + 0.002, 8, 'bar')
# ---------------------------------------------------------------- направляющая створок
tb(cab, (-XP0 - 0.01, -1.37, 2.40), (XP0 + 0.01, -1.27, 2.50), 0.015, 'rail')
# ---------------------------------------------------------------- балка с пазом, щёки, ось
for sx in (-1, 1):
    x0, x1 = sorted((sx * SL, sx * (XW1 + 0.02)))
    tb(cab, (x0, -0.14, ZW), (x1, 0.14, ZB), 0.025, 'beam')
for y0, y1 in ((-0.14, -0.07), (0.07, 0.14)):
    tb(cab, (-SL, y0, 2.52), (SL, y1, ZB), 0.018, 'beam')
cyl(cab, PC, 0.05, 1, -0.19, 0.19, 12, 'bar')
for y0, y1 in ((-0.20, -0.14), (0.14, 0.20)):
    cyl(cab, PC, 0.075, 1, y0, y1, 6, 'bar')
# тёмное дно паза между щеками на уровне низа балки не ставим: паз сквозной, через него идёт канат
# ---------------------------------------------------------------- пульт с двумя кнопками
BX0, BX1, BZ0, BZ1, BY = 1.30, 1.46, 1.13, 1.47, -1.47
tb(cab, (BX0, BY, BZ0), (BX1, YP0 + 0.005, BZ1), 0.015, {'y-': 'box', '*': 'beam'})
for z in (1.37, 1.23):
    cyl(cab, ((BX0 + BX1) / 2, 0, z), 0.046, 1, BY - 0.025, BY + 0.002, 16, 'btn',
        lambda p, z=z: ((p.x - (BX0 + BX1) / 2) / 0.1 + 0.5, (z - p.z) / 0.1 + 0.5))
# ---------------------------------------------------------------- башмаки на рельсы (кабина)
for sx in (-1, 1):
    for z0 in (0.26, 2.40):
        xc = sx * XR
        tb(cab, (xc - 0.06, YB1, z0), (xc + 0.06, YB1 + 0.02, z0 + 0.2), 0.0, 'beam', plain=True)
        for dx in (-0.045, 0.025):
            tb(cab, (xc + dx, YB1 + 0.02, z0), (xc + dx + 0.02, 1.468, z0 + 0.2), 0.0, 'beam', plain=True)

# ---------------------------------------------------------------- блок (узел pulley)
pul = newbm()
prof = [(0.052, -0.06), (0.10, -0.06), (0.10, -0.035), (0.20, -0.035), (0.20, -0.05), (RW, -0.05), (RW, -0.028),
        (0.225, -0.010), (0.225, 0.010), (RW, 0.028), (RW, 0.05), (0.20, 0.05), (0.20, 0.035), (0.10, 0.035), (0.10, 0.06), (0.052, 0.06)]
NS = 28
Rg = [[pul.verts.new((PC.x + r * math.cos(2 * math.pi * k / NS), y, PC.z + r * math.sin(2 * math.pi * k / NS))) for (r, y) in prof] for k in range(NS)]
PF = []
for k in range(NS):
    for i in range(len(prof)):
        PF.append(pul.faces.new((Rg[k][i], Rg[k][(i + 1) % len(prof)], Rg[(k + 1) % NS][(i + 1) % len(prof)], Rg[(k + 1) % NS][i])))
PF = outward(pul, PF)
A.proj(pul, PF, 'wheel', lambda p: ((p.x - PC.x) / (2 * RW) + 0.5, (PC.z - p.z) / (2 * RW) + 0.5))

# ---------------------------------------------------------------- створки
def leaf(sx):
    B = newbm()
    xo, xi = sx * XP0, sx * 0.005                       # у стойки, у середины
    xo2, xi2 = xo - sx * 0.05, xi + sx * 0.05           # внутренние края стоек створки
    for xa, xb in ((xo, xo2), (xi2, xi)):
        tb(B, (min(xa, xb), YG0, ZG0), (max(xa, xb), YG1, ZG1), 0.012, 'bar')
    LX0, LX1 = min(xo2, xi2), max(xo2, xi2); LZ0, LZ1 = 0.26, 2.34
    hx, hz = (LX1 - LX0) / 6, (LZ1 - LZ0) / 6
    N = lambda i, j: (LX0 + i * hx, LZ0 + j * hz)
    yA, yB = (-1.335, -1.303), (-1.307, -1.275)
    for c in range(-4, 5, 2):                           # «/»: i − j = c
        j0, j1 = max(0, -c), min(6, 6 - c)
        bar(B, N(j0 + c, j0), N(j1 + c, j1), 0.055, *yA, ext=0.02)
    for c in range(2, 11, 2):                           # «\»: i + j = c
        j0, j1 = max(0, c - 6), min(6, c)
        bar(B, N(c - j0, j0), N(c - j1, j1), 0.055, *yB, ext=0.02)
    for i in range(7):
        for j in range(7):
            if (i + j) % 2: continue
            x, z = N(i, j); cyl(B, (x, 0, z), 0.022, 1, -1.352, -1.333, 6, 'bar')
    for xc in (xo - sx * 0.05, xi + sx * 0.08):         # подвески на направляющей
        tb(B, (xc - 0.05, -1.395, 2.34), (xc + 0.05, -1.37, 2.545), 0.008, 'bar')
        tb(B, (xc - 0.04, -1.372, 2.34), (xc + 0.04, -1.30, 2.395), 0.008, 'bar')
        tb(B, (xc - 0.05, -1.395, 2.505), (xc + 0.05, -1.245, 2.545), 0.008, 'bar')
        tb(B, (xc - 0.05, -1.27, 2.44), (xc + 0.05, -1.245, 2.545), 0.006, 'bar')
        cyl(B, (xc, 0, 2.45), 0.02, 1, -1.41, -1.393, 6, 'bar')
    return B

gl, gr = leaf(-1), leaf(1)

# ---------------------------------------------------------------- рельсы (неподвижны)
rl = newbm()
for sx in (-1, 1):
    xc = sx * XR
    tb(rl, (xc - 0.06, 1.47, 0), (xc + 0.06, 1.50, ZB - 0.02), 0.008, 'rail')
    tb(rl, (xc - 0.014, 1.425, 0), (xc + 0.014, 1.472, ZB - 0.02), 0.006, 'rail')

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')

# ================================================================ узлы и выгрузка
for o in list(bpy.data.objects):
    if o is not root: bpy.data.objects.remove(o)
root.location = (0, 0, 0)
parts = {}
for nm, b in (('rails', rl), ('cabin', cab), ('gate_l', gl), ('gate_r', gr), ('pulley', pul)):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'); check_open(nm, b)
node(rl, 'rails', [mat], root, Vector((0, 0, 0)))
cabin = node(cab, 'cabin', [mat], root, Vector((0, 0, 0)))
node(gl, 'gate_l', [mat], cabin, Vector((-XP0, (YG0 + YG1) / 2, ZF)))
node(gr, 'gate_r', [mat], cabin, Vector((XP0, (YG0 + YG1) / 2, ZF)))
node(pul, 'pulley', [mat], cabin, PC)
empty('use', root, Vector((1.0, -2.1, 0)))
empty('spawn', cabin, Vector((0, 0, ZF)))
for m in bpy.data.materials: m.use_backface_culling = False
bpy.context.view_layer.update()
ms = [o for o in bpy.data.objects if o.type == 'MESH']
print('TRIS', {o.name: tri_count(o) for o in ms}, sum(tri_count(o) for o in ms))
P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(min(p[i] for p in P), 3) for i in range(3)], [round(max(p[i] for p in P), 3) for i in range(3)])
print('NODES', {o.name: (o.parent.name if o.parent else None, [round(x, 3) for x in o.matrix_world.translation]) for o in bpy.data.objects})
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')
print('EXPORTED', OUT)

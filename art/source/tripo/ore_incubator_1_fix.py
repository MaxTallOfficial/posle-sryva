"""Инкубатор руды ore_incubator_1: собран заново из простых тел, фактура кладки и ванн — с картинки (concept.png);
плёнка — отдельный узел film с полупрозрачным материалом; точки use, bubble, ready, cell_1, cell_2, crystal_1, crystal_2.

Что было (2026-12-11, после Tripo и finish.py, fix_ru «После картинки» и «Итог правок по ревью»): 5,0 × 4,47 × 3,56 м
одной непрозрачной сеткой: плёнка, дуги, валик, кладка, ванны, шины и штанги слиты; шины посередине без раздельного
цвета, провода прямые, изоляторов нет; две стойки посередине торцов; валик высоко.
Что сделано (всё заново, сетка Tripo не используется):
- короб 5,0 × 4,0 × 0,7 м, кладка — выпрямленные передняя и правая грани короба с картинки;
- две ванны (ячейки) 1,95 × 3,0 м, глубина 0,45 м, борт 0,05 м над коробом, внутри — тёмная сталь с картинки;
- две штанги на ванну (поперёк, на скобах по бортам), на каждой одна светлая нейтральная затравка-кристалл на проволоке;
- в каждой ванне у внутреннего борта тёмная пластина-анод;
- шины на плоской верхушке средней стенки (0,7 м), вдоль глубины: левая — светлая медь, правая — тёмная медь
  с белой полосой по верху;
- провода: от левой шины по одному к каждой из 4 штанг; от пластины каждой ванны — к правой шине; провода к штангам
  правой ванны и от пластины левой ванны идут дугой над соседней шиной, на пересечении — чёрная трубка-изолятор;
- каркас — только 5 дуг (стоек в торцах нет), высота 2,8 м; плёнка по дугам и торцам, спереди скатана в валик
  на 1,75 м, от валика до верха — сплошная; плёнка — материал film (альфа 0,35);
- точки: cell_1/2 — середины ванн на уровне борта, crystal_1/2 — затравки ближних штанг.
brun.sh finish.py ore_incubator_1 → brun.sh ore_incubator_1_fix.py IN.glb OUT.glb (IN — ради корня и материала)
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b6_kit import *
from fix_kit import cbox, cyl, tube, box
from split_kit import load, node, empty, check_open

ID = 'ore_incubator_1'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

XW, YD, ZB = 2.5, 2.0, 0.70                                    # короб
BX0, BX1, BY, BZ0, BR = 0.35, 2.30, 1.5, 0.25, 0.05            # ванны: |x| от BX0 до BX1, |y| < BY, дно, борт
RZ, RY = ZB + BR + 0.07, (-0.6, 0.6)                           # штанги
AH, AY, ATOP = 2.45, 1.95, 2.8                                  # дуги: x, полуглубина, верх
AX5 = [-2.4, -1.2, 0.0, 1.2, 2.4]
ZROLL = 1.75

def T(r):
    if not isinstance(r, tuple): return r
    out = list(r[0])
    for c in (r[1] or []): out += c if isinstance(c, list) else [c]
    return out

# ---------------------------------------------------------------- фактуры
FR = rect(C, (93, 793), (857, 929), (97, 914), (857, 1064), 2048, 280)      # кладка спереди
SD = rect(C, (857, 929), (1157, 736), (857, 1064), (1157, 857), 1024, 260)  # кладка справа
TUB = blur(crop(C, 214, 743, 400, 800, 512, 256), 8) * 0.9          # тёмная сталь ванны без бликов
A = Atlas(2048)
A.put('front', (0, 0, 2048, 280), FR)
A.put('side', (0, 280, 1024, 540), SD)
A.put('top', (1024, 280, 2048, 540), FR[20:120] * 1.05)
A.put('tub', (0, 540, 512, 796), TUB)
A.put('rim', (512, 540, 1024, 796), TUB * 1.5)
for i, (nm, rgb) in enumerate([('cu_l', (0.78, 0.50, 0.30)), ('cu_d', (0.42, 0.24, 0.15)), ('stripe', (0.92, 0.91, 0.88)),
                               ('steel', (0.46, 0.44, 0.42)), ('wire', (0.13, 0.12, 0.12)), ('ins', (0.05, 0.05, 0.05)),
                               ('quartz', (0.88, 0.90, 0.92)), ('plate', (0.20, 0.19, 0.19)), ('roll', (0.82, 0.81, 0.78))]):
    A.fill(nm, (1024 + i * 40, 540, 1024 + i * 40 + 32, 572), rgb)
flat = lambda p: (0.5, 0.5)

B = newbm()
def add(faces, nm, fn=flat): A.proj(B, faces, nm, fn)

# ---------------------------------------------------------------- короб с двумя выемками под ванны
sxf = lambda p: (p.x + XW) / (2 * XW)
tzf = lambda p: (ZB - p.z) / ZB
def q(P, nm, fn):
    f = B.faces.new([B.verts.new(Vector(p)) for p in P]); A.proj(B, [f], nm, fn); return f
q([(-XW, -YD, 0), (XW, -YD, 0), (XW, -YD, ZB), (-XW, -YD, ZB)], 'front', lambda p: (sxf(p), tzf(p)))
q([(XW, YD, 0), (-XW, YD, 0), (-XW, YD, ZB), (XW, YD, ZB)], 'front', lambda p: (1 - sxf(p), tzf(p)))
q([(XW, -YD, 0), (XW, YD, 0), (XW, YD, ZB), (XW, -YD, ZB)], 'side', lambda p: ((p.y + YD) / (2 * YD), tzf(p)))
q([(-XW, YD, 0), (-XW, -YD, 0), (-XW, -YD, ZB), (-XW, YD, ZB)], 'side', lambda p: ((YD - p.y) / (2 * YD), tzf(p)))
q([(-XW, YD, 0), (XW, YD, 0), (XW, -YD, 0), (-XW, -YD, 0)], 'top', flat)
topfn = lambda p: ((p.x + XW) / (2 * XW), (p.y + YD) / (2 * YD))
XS = [-XW, -BX1, -BX0, BX0, BX1, XW]; YS = [-YD, -BY, BY, YD]
for i in range(5):
    for j in range(3):
        if i in (1, 3) and j == 1: continue                     # выемки ванн
        x0, x1, y0, y1 = XS[i], XS[i + 1], YS[j], YS[j + 1]
        q([(x0, y0, ZB), (x1, y0, ZB), (x1, y1, ZB), (x0, y1, ZB)], 'top', topfn)
# ванны: стенки выемки (сталь), дно, борт над коробом
cells = []
for s in (-1, 1):
    x0, x1 = sorted((s * BX0, s * BX1)); cells.append(((x0 + x1) / 2, 0))
    P = [(x0, -BY), (x1, -BY), (x1, BY), (x0, BY)]
    q([(x0, -BY, BZ0), (x0, BY, BZ0), (x1, BY, BZ0), (x1, -BY, BZ0)][::-1], 'tub', lambda p: ((p.x + XW) / 5 % 1, (p.y + BY) / (2 * BY)))
    for k in range(4):
        (ax_, ay_), (bx_, by_) = P[k], P[(k + 1) % 4]
        q([(bx_, by_, BZ0), (ax_, ay_, BZ0), (ax_, ay_, ZB + BR), (bx_, by_, ZB + BR)], 'tub',
          lambda p: ((p.x + p.y + 4.5) / 9, (ZB + BR - p.z) / (ZB + BR - BZ0)))
        # борт: тонкая полка наружу на 0,05 и вниз до короба
        o = 0.05; ex, ey = (ax_ - (x0 + x1) / 2), (ay_ - 0)
        A_ = Vector((ax_ + math.copysign(o, ax_ - (x0 + x1) / 2), ay_ + math.copysign(o, ay_), 0))
        B_ = Vector((bx_ + math.copysign(o, bx_ - (x0 + x1) / 2), by_ + math.copysign(o, by_), 0))
        q([(ax_, ay_, ZB + BR), (bx_, by_, ZB + BR), (B_.x, B_.y, ZB + BR), (A_.x, A_.y, ZB + BR)][::-1], 'rim', flat)
        q([(A_.x, A_.y, ZB + BR), (B_.x, B_.y, ZB + BR), (B_.x, B_.y, ZB), (A_.x, A_.y, ZB)][::-1], 'rim', flat)
    # пластина-анод у внутреннего борта
    px_ = s * (BX0 + 0.08)
    add(cbox(B, (px_ - 0.012, -1.1, BZ0 + 0.1), (px_ + 0.012, 1.1, ZB + 0.02), 0.004), 'plate')
    for ty in (-0.8, 0.8):
        tx0, tx1 = sorted((px_, s * (BX0 - 0.03)))                # ушко пластины на борту
        add(cbox(B, (tx0, ty - 0.05, ZB + BR), (tx1, ty + 0.05, ZB + BR + 0.012), 0.003), 'plate')
    # штанги поперёк ванны, скобы, затравки
    for ry in RY:
        add(T(cyl(B, (x0 - 0.03, ry, RZ), (x1 + 0.03, ry, RZ), 0.025, 8)), 'steel')
        for ex in (x0 - 0.03, x1 + 0.03):
            add(cbox(B, (ex - 0.03, ry - 0.04, ZB + BR), (ex + 0.03, ry + 0.04, RZ + 0.03), 0.006), 'steel')
        cx = (x0 + x1) / 2
        add(T(cyl(B, (cx, ry, RZ), (cx, ry, RZ - 0.18), 0.004, 4)), 'steel')
        add(T(cyl(B, (cx, ry, RZ - 0.18), (cx, ry, RZ - 0.26), 0.035, 6, 0.0001)), 'quartz')
        add(T(cyl(B, (cx, ry, RZ - 0.18), (cx, ry, RZ - 0.14), 0.035, 6, 0.0001)), 'quartz')
# шины на средней стенке
for bx, nm in ((-0.17, 'cu_l'), (0.17, 'cu_d')):
    for by in (-1.4, 0.0, 1.4):
        add(cbox(B, (bx - 0.07, by - 0.06, ZB), (bx + 0.07, by + 0.06, ZB + 0.04), 0.008), 'steel')
    add(cbox(B, (bx - 0.06, -1.6, ZB + 0.04), (bx + 0.06, 1.6, ZB + 0.08), 0.008), nm)
add(cbox(B, (0.17 - 0.018, -1.58, ZB + 0.08), (0.17 + 0.018, 1.58, ZB + 0.085), 0.002), 'stripe')
# провода и изоляторы
BUSZ = ZB + 0.08
def wire(p0, p1, over=None):
    p0, p1 = Vector(p0), Vector(p1); P = []
    hz = 0.22 if over is not None else 0.06
    for k in range(13):
        t = k / 12; p = p0.lerp(p1, t); p.z += hz * math.sin(math.pi * t); P.append(p)
    add(T(tube(B, P, 0.012, 6)), 'wire')
    if over is not None:
        k = min(range(13), key=lambda i: abs(P[i].x - over)); c = P[k]; d = (P[min(k + 1, 12)] - P[max(k - 1, 0)]).normalized()
        add(T(cyl(B, c - d * 0.09, c + d * 0.09, 0.024, 8)), 'ins')
for s in (-1, 1):
    for ry in RY:
        end = (s * (BX0 - 0.03), ry, RZ)
        wire((-0.17, ry, BUSZ), end, over=0.17 if s > 0 else None)
    pl = (s * (BX0 + 0.08 - 0.06 * 0), 0.0, ZB + 0.02)
    wire(pl, (0.17, 0.0, BUSZ), over=-0.17 if s < 0 else None)

# ---------------------------------------------------------------- дуги
def prof(t, grow=0.0):
    c, s_ = math.cos(t), math.sin(t)
    y = -(AY + grow) * math.copysign(abs(c) ** 0.8, c); z = ZB + (ATOP - ZB + grow) * (abs(s_) ** 0.8)
    return y, z
for x in AX5:
    P = [Vector((x, *prof(math.pi * k / 24))) for k in range(25)]
    add(T(tube(B, P, 0.04, 6)), 'steel')
    for yy in (-AY, AY):
        add(cbox(B, (x - 0.07, yy - 0.07, ZB), (x + 0.07, yy + 0.07, ZB + 0.1), 0.01), 'steel')
# валик плёнки
TR = math.asin(((ZROLL - ZB) / (ATOP - ZB)) ** 1.25)
ry_, rz_ = prof(TR, 0.12)
add(T(cyl(B, (-2.47, ry_, rz_), (2.47, ry_, rz_), 0.1, 10)), 'roll')
bmesh.ops.remove_doubles(B, verts=B.verts, dist=1e-5)

# ---------------------------------------------------------------- плёнка (отдельный узел, свой материал)
film = bpy.data.materials.new('film'); film.use_nodes = True
bs = film.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (0.90, 0.92, 0.92, 1)
bs.inputs['Alpha'].default_value = 0.35; bs.inputs['Roughness'].default_value = 0.9
try: film.surface_render_method = 'BLENDED'
except Exception: film.blend_method = 'BLEND'
FB = newbm(); uvf = FB.loops.layers.uv.active
TS = [TR + (math.pi - TR) * k / 28 for k in range(29)]
XF = [-2.42 + 4.84 * k / 8 for k in range(9)]
G = [[FB.verts.new((x, *prof(t, 0.05))) for t in TS] for x in XF]
for i in range(8):
    for j in range(28):
        f = FB.faces.new([G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]])
        for l in f.loops: l[uvf].uv = (0.5, 0.5)
for x in (-2.42, 2.42):                                           # торцы целиком по дуге
    R = [FB.verts.new((x, *prof(math.pi * k / 24, 0.05))) for k in range(25)]
    f = FB.faces.new(R if x > 0 else R[::-1])
    for l in f.loops: l[uvf].uv = (0.5, 0.5)

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
pts = {'use': (0, -YD - 0.8, 0), 'bubble': (0, 0, ATOP + 0.5), 'ready': (-1.8, -YD - 0.8, 0),
       'cell_1': (cells[0][0], 0, ZB + BR), 'cell_2': (cells[1][0], 0, ZB + BR),
       'crystal_1': (cells[0][0], RY[0], RZ - 0.22), 'crystal_2': (cells[1][0], RY[0], RZ - 0.22)}

for o in list(bpy.data.objects):
    if o is not root: bpy.data.objects.remove(o)
root.location = (0, 0, 0)
for nm, b, mm in (('Body', B, mat), ('film', FB, film)):
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    check_open(nm, b); node(b, nm, [mm], root, Vector((0, 0, 0)))
for nm, p in pts.items(): empty(nm, root, Vector(p))
for m in bpy.data.materials: m.use_backface_culling = False
bpy.context.view_layer.update()
ms = [o for o in bpy.data.objects if o.type == 'MESH']
print('TRIS', {o.name: tri_count(o) for o in ms}, sum(tri_count(o) for o in ms))
P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('BOX', [round(min(p[i] for p in P), 3) for i in range(3)], [round(max(p[i] for p in P), 3) for i in range(3)])
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')
print('EXPORTED', OUT)

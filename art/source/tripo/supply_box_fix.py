"""Ларь снабжения supply_box: собран заново из простых тел, фактуры — с картинки (concept.png), фонарь — копия фонаря
worker_post; узлы lid (крышка, ось по линии петель, в файле −100°) и lid_chain; точки use, bat_1…6.

Что было (2026-12-11, после Tripo и finish.py, fix_ru «После картинки»): 0,71 × 0,65 × 0,9 м вместе с крышкой и
шестом; ларь ниже нужного, железные уголки с заклёпками на рёбрах, лоток с 6 ячейками общий с корпусом, крышка и цепь
слиты с корпусом, фонарь с заклёпками и шишечкой, дерево ярко-оранжевое.
Что сделано (всё заново, сетка Tripo не используется):
- ларь 1,0 × 0,65 м, с ножками 0,9 м; ножки 0,12 × 0,12 × 0,18 м; стенки 4,5 см; бока гладкие (без уголков):
  фактура досок — выпрямленный кусок передней стенки с картинки между железными уголками, растянут по ширине;
- лоток на 0,1 м ниже кромки (0,80 м), 6 гнёзд 2 × 3, каждое 0,28 × 0,11 м, глубиной 0,12 м — под bat_lead
  (0,23 × 0,09 × 0,21: стоя, верх батареи 0,89 м, крышка закрывается);
- крышка 1,0 × 0,65 × 0,05 м из досок картинки (внутренняя сторона), ось по линии петель у заднего края (0,325; 0,90);
  в файле открыта на −100° (откинута на 10° назад за вертикаль); две петли;
- цепь — узел lid_chain: 10 звеньев (кольца, звенья через одно повёрнуты на 90°) от правой стенки к крышке;
- шест 8 см на левом боку у заднего угла (сбоку от крышки), две железные скобы к боку; фонарь — копия фонаря
  worker_post (грани выше 0,865 м, ×0,8), его фактура перенесена в общий атлас — одна текстура, один материал;
- дерево (доски, ножки, шест): насыщенность ×0,8, середина к #BB8960, тени тянутся к #886348.
brun.sh finish.py supply_box → brun.sh supply_box_fix.py IN.glb OUT.glb (IN нужен только ради корня и материала)
"""
import bpy, bmesh, sys, os, math, subprocess
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b6_kit import *
from fix_kit import cbox, cyl, tube, box
from split_kit import load, node, empty, check_open
from tools8a_kit import tex_image, tex_pixels

ID = 'supply_box'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
HERE = os.path.dirname(os.path.abspath(__file__))
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

XW, YD, ZL, ZT, WT = 0.5, 0.325, 0.18, 0.90, 0.045            # полуширина, полуглубина, ножки, кромка, стенка
ZTR, ZP = 0.80, 0.68                                             # лоток, дно гнёзд
LT = 0.05                                                        # толщина крышки

# ---------------------------------------------------------------- фонарь worker_post (сетка + фактура)
WP = f'{HERE}/../../concept/tripo/worker_post/worker_post.glb'
with open(WP, 'rb') as f: head = f.read(64)
if head.startswith(b'version https://git-lfs'):                 # модель выгружена на GitHub — достаём во временный файл
    tmp = '/tmp/_wp_supply_box.glb'
    with open(WP, 'rb') as src, open(tmp, 'wb') as dst:
        subprocess.run(['git', 'lfs', 'smudge'], stdin=src, stdout=dst, cwd=HERE, check=True)
    WP = tmp
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=WP)
wpo = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'][0]
wimg = tex_image(wpo.data.materials[0]); WPX = tex_pixels(wimg)[::-1, :, :3].copy()   # строки сверху вниз
LB = bmesh.new(); LB.from_mesh(wpo.data); LB.transform(wpo.matrix_world)
for f in [f for f in LB.faces if f.calc_center_median().z < 0.865]: LB.faces.remove(f)
for v in [v for v in LB.verts if not v.link_faces]: LB.verts.remove(v)
luv = LB.loops.layers.uv.active
U = np.array([l[luv].uv[:] for f in LB.faces for l in f.loops])
u0, v0 = U.min(0); u1, v1 = U.max(0); print('LAMP uv box', U.min(0).round(3), U.max(0).round(3), 'faces', len(LB.faces))
for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o)

# ---------------------------------------------------------------- фактуры с картинки
def wood(a):
    g = a.mean(2, keepdims=True); a = g + (a - g) * 0.8
    return np.clip(a + (np.array((0xBB, 0x89, 0x60), np.float32) / 255 - a.reshape(-1, 3).mean(0)) * 0.6, 0, 1)
PL = wood(rect(C, (293, 764), (714, 807), (293, 980), (714, 1023), 900, 450))          # доски передней стенки
LI = wood(rect(C, (479, 271), (936, 331), (429, 564), (914, 643), 900, 560))            # доски крышки изнутри
LEG = wood(crop(C, 264, 1000, 324, 1062, 100, 100))
POST = wood(crop(C, 318, 320, 352, 560, 60, 400))
MET = crop(C, 475, 560, 545, 610, 120, 90)
A = Atlas(2048)
A.put('pl', (0, 0, 1024, 512), PL)
A.put('li', (0, 512, 1024, 1152), LI)
A.put('rim', (0, 1152, 1024, 1216), PL[:40])
A.put('in', (0, 1216, 1024, 1472), PL * 0.62)
A.put('tray', (0, 1472, 1024, 1728), PL * 0.82)
A.put('pk', (0, 1728, 1024, 1984), PL * 0.5)
A.put('leg', (1024, 0, 1280, 256), LEG)
A.put('post', (1280, 0, 1408, 768), POST)
A.put('met', (1408, 0, 1664, 192), MET)
A.fill('chain', (1664, 0, 1696, 32), np.median(MET.reshape(-1, 3), 0) * 0.8)
H_, W_ = WPX.shape[:2]
LAMPR = (1024, 1024, 2048, 2048)                                 # кусок атласа под фонарь
A.put('lamp', LAMPR, WPX[int((1 - v1) * H_):int(math.ceil((1 - v0) * H_)), int(u0 * W_):int(math.ceil(u1 * W_))])

sx = lambda p: (p.x + XW) / (2 * XW)
sy = lambda p: (p.y + YD) / (2 * YD)
tz = lambda p: (ZT - p.z) / (ZT - ZL)

def wall_uv(f, c, ax):
    if c.z > ZT - 0.001 and ax == 'z+': return 'rim', (lambda p: (sx(p), 0.5))
    if ax in ('y-', 'y+'):
        inner = abs(c.y) < YD - 0.01
        return ('in' if inner else 'pl'), (lambda p: (sx(p), tz(p)))
    if ax in ('x-', 'x+'):
        inner = abs(c.x) < XW - 0.01
        return ('in' if inner else 'pl'), (lambda p: (sy(p), tz(p)))
    return 'in', (lambda p: (sx(p), sy(p)))

def T(r):
    """tube/cyl → список граней"""
    if not isinstance(r, tuple): return r
    out = list(r[0])
    for c in (r[1] or []): out += c if isinstance(c, list) else [c]
    return out

def paint(B, faces, fn):
    for f in faces:
        nm, g = fn(f, f.calc_center_median(), axis_of(f)); A.proj(B, [f], nm, g)

def quad(B, P, nm, fn):
    f = B.faces.new([B.verts.new(p) for p in P]); A.proj(B, [f], nm, fn); return f

B = newbm()
# ---------------------------------------------------------------- корпус: наружные стенки, кромка, внутренние стенки
xi, yi = XW - WT, YD - WT
o = [(-XW, -YD), (XW, -YD), (XW, YD), (-XW, YD)]; n = [(-xi, -yi), (xi, -yi), (xi, yi), (-xi, yi)]
F = []
for i in range(4):
    (ax_, ay_), (bx_, by_) = o[i], o[(i + 1) % 4]
    F.append(B.faces.new([B.verts.new(p) for p in ((ax_, ay_, ZL), (bx_, by_, ZL), (bx_, by_, ZT), (ax_, ay_, ZT))]))
    (cx_, cy_), (dx_, dy_) = n[i], n[(i + 1) % 4]
    F.append(B.faces.new([B.verts.new(p) for p in ((ax_, ay_, ZT), (bx_, by_, ZT), (dx_, dy_, ZT), (cx_, cy_, ZT))]))
    F.append(B.faces.new([B.verts.new(p) for p in ((dx_, dy_, ZTR), (cx_, cy_, ZTR), (cx_, cy_, ZT), (dx_, dy_, ZT))]))
F.append(B.faces.new([B.verts.new((x, y, ZL)) for x, y in reversed(o)]))
paint(B, F, wall_uv)
# лоток: сетка верха 0,80 с 6 гнёздами
CW, CD, DV = 0.28, 0.11, (2 * xi - 3 * 0.28) / 4
XS = [-xi]
for k in range(3): XS += [XS[-1] + DV, XS[-1] + DV + CW]
XS.append(xi)
YS = [-yi, -0.015 - CD, -0.015, 0.015, 0.015 + CD, yi]
cells = []
trayfn = lambda p: (sx(p), sy(p))
for i in range(len(XS) - 1):
    for j in range(len(YS) - 1):
        x0, x1, y0, y1 = XS[i], XS[i + 1], YS[j], YS[j + 1]
        if i in (1, 3, 5) and j in (1, 3):                       # гнездо
            cells.append(((x0 + x1) / 2, (y0 + y1) / 2))
            quad(B, [(x0, y0, ZP), (x1, y0, ZP), (x1, y1, ZP), (x0, y1, ZP)], 'pk', trayfn)
            for (pa, pb) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
                quad(B, [(pb[0], pb[1], ZP), (pa[0], pa[1], ZP), (pa[0], pa[1], ZTR), (pb[0], pb[1], ZTR)], 'pk',
                     lambda p: ((p.x + p.y + 1) % 1, (ZTR - p.z) / 0.3))
        else:
            quad(B, [(x0, y0, ZTR), (x1, y0, ZTR), (x1, y1, ZTR), (x0, y1, ZTR)], 'tray', trayfn)
# ножки
for sx_ in (-1, 1):
    for sy_ in (-1, 1):
        x, y = sx_ * (XW - 0.08), sy_ * (YD - 0.08)
        A.proj(B, cbox(B, (x - 0.06, y - 0.06, 0), (x + 0.06, y + 0.06, ZL + 0.01), 0.008), 'leg',
               lambda p: (((p.x + p.y) * 4) % 1, 1 - p.z / (ZL + 0.01)))
# петли на задней стенке (изнутри у кромки) и ствол петли
for hx in (-0.27, 0.27):
    A.proj(B, cbox(B, (hx - 0.05, yi - 0.006, ZT - 0.07), (hx + 0.05, yi, ZT - 0.005), 0.002), 'met',
           lambda p: ((p.x + 0.4) % 1, (ZT - p.z) / 0.07))
    A.proj(B, T(cyl(B, (hx - 0.05, YD - 0.02, ZT + 0.01), (hx + 0.05, YD - 0.02, ZT + 0.01), 0.012, 6)), 'met',
           lambda p: ((p.x + 0.4) % 1, 0.5))
# шест и скобы
PX, PY, PR = -XW - 0.055, YD - 0.09, 0.04
A.proj(B, T(cyl(B, (PX, PY, 0), (PX, PY, 1.2), PR, 8)), 'post', lambda p: ((math.atan2(p.y - PY, p.x - PX) / math.pi + 1) % 1, 1 - p.z / 1.2))
for zb in (0.36, 0.74):
    A.proj(B, T(cyl(B, (PX, PY, zb - 0.025), (PX, PY, zb + 0.025), PR + 0.008, 8)), 'met', lambda p: (0.5, 0.5))
    A.proj(B, cbox(B, (PX + PR - 0.004, PY - 0.03, zb - 0.02), (-XW + 0.002, PY + 0.03, zb + 0.02), 0.004), 'met', lambda p: (0.5, 0.5))
# фонарь: копия с worker_post, ×0,8, низ на верх шеста
uvl = B.loops.layers.uv.active
lz = min(v.co.z for v in LB.verts); lc = Vector((sum(v.co.x for v in LB.verts), sum(v.co.y for v in LB.verts), 0)) / len(LB.verts)
vm = {}
for v in LB.verts:
    q = (v.co - Vector((lc.x, lc.y, lz))) * 0.8 + Vector((PX, PY, 1.19)); vm[v] = B.verts.new(q)
for f in LB.faces:
    try: g = B.faces.new([vm[l.vert] for l in f.loops])
    except ValueError: continue
    for l, ls in zip(g.loops, f.loops):
        s = (ls[luv].uv[0] - u0) / (u1 - u0); t = (v1 - ls[luv].uv[1]) / (v1 - v0); l[uvl].uv = A.uv('lamp', s, t, 0)
LTOP = max(v.co.z for v in vm.values())

bmesh.ops.remove_doubles(B, verts=B.verts, dist=1e-5)
# ---------------------------------------------------------------- крышка (закрытая, в координатах мира)
LD = newbm()
lf = cbox(LD, (-XW, -YD, ZT), (XW, YD, ZT + LT), 0.006)
for f in lf:
    c = f.calc_center_median(); ax = axis_of(f)
    if ax in ('z-', 'z+'): A.proj(LD, [f], 'li', lambda p: (sx(p), sy(p)))
    else: A.proj(LD, [f], 'rim', lambda p: (sx(p) if abs(p.y) > YD - 0.01 else sy(p), 0.5))
HP = Vector((0, YD, ZT))                                         # ось петель

# ---------------------------------------------------------------- цепь (в открытом положении)
ANG = math.radians(-100)
R = Matrix.Rotation(ANG, 4, 'X')
P0 = Vector((xi - 0.03, -0.06, ZT - 0.01)); P1 = HP + R @ (Vector((xi - 0.03, -0.30, ZT)) - HP)
CH = newbm(); NL = 10
for k in range(NL):
    c = P0.lerp(P1, (k + 0.5) / NL); d = (P1 - P0).normalized()
    side = Vector((1, 0, 0)) if k % 2 == 0 else d.cross(Vector((1, 0, 0))).normalized()
    ring = [c + d * (0.026 * math.cos(t)) + side * (0.012 * math.sin(t)) for t in [i * 2 * math.pi / 6 for i in range(7)]]
    A.proj(CH, T(tube(CH, ring, 0.0045, 4, False)), 'chain', lambda p: (0.5, 0.5))
bmesh.ops.remove_doubles(CH, verts=CH.verts, dist=1e-5)

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')

pts = {'use': (0, -YD - 0.55, 0)}
for k, (cx, cy) in enumerate(sorted(cells, key=lambda c: (-c[1], c[0]))): pts[f'bat_{k + 1}'] = (cx, cy, ZP)
print('CELLS', [(round(x, 3), round(y, 3)) for x, y in cells], 'lamp top', round(LTOP, 3))

# ---------------------------------------------------------------- сборка (как b6_kit.build, но крышка повёрнута)
for o in list(bpy.data.objects):
    if o is not root: bpy.data.objects.remove(o)
root.location = (0, 0, 0)
for nm, (b, piv) in {'Body': (B, (0, 0, 0)), 'lid': (LD, HP), 'lid_chain': (CH, P0)}.items():
    bmesh.ops.triangulate(b, faces=b.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY')
    check_open(nm, b); node(b, nm, [mat], root, Vector(piv))
bpy.data.objects['lid'].rotation_euler.x = ANG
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

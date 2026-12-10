"""Ночной охотник (night_hunter): подвижные узлы HeadPivot, Leg_L/Leg_R → Knee_* → Foot_*; решётка с кабелями — на спине.

Что было не так (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- сетка цельная (одна замкнутая оболочка, дыр нет), ни голова, ни ноги не отделены — анимировать нечем;
- решётка с кабелями стоит на обоих боках (правом и левом), на спине её нет; по записи — одна, посередине спины.
- колени уже гнутся назад, как у страуса, носки стоп вперёд — как в записи.
Что сделано:
- решётка левого бока (ниже 1,47 м её край закрывает мотор бедра — эту полосу не берём) скопирована на спину:
  повёрнута лицом назад, глубина ниши ×0,6, дно ниши — у поверхности спины, края ниши опущены стенками-юбкой до
  корпуса (выходит короб с решёткой и кабелями посередине спины);
- обе боковые решётки закрыты гладкими панелями цвета боковины, грани старых решёток под панелями удалены;
- ноги отрезаны от корпуса: вертикальной плоскостью по зазору между боком корпуса и мотором бедра (мотор разрезан
  поперёк своей оси — при повороте срез не виден) и горизонтальной плоскостью по низу корпуса изнутри;
  ноги разрезаны в колене (плоскость через ось колена по биссектрисе угла бедро/голень) и над стопой;
  в колено вставлена ось-втулка; узлы Leg_* → Knee_* → Foot_*, начала — на осях бедра, колена, голеностопа;
- голова отрезана поперёк шеи (z = 2,01), HeadPivot — центр шеи (поворот вокруг вертикали — сканирование).
Подвижные узлы: Leg_*/Knee_*/Foot_* — ось X; HeadPivot — ось Z (и X для кивка).
brun.sh night_hunter_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import *
from fix_kit import tube, cbox, finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'night_hunter'); mat = body.data.materials[0]
src = UVSource(bm)
tree0 = BVHTree.FromBMesh(bm)
# тон гладкой боковины — типичный (30-й перцентиль яркости) с гладкой боковины перед решёткой
import numpy as np
img = [n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
IW, IH = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(IH, IW, 4)
def tone(sx):
    c = []
    for y in np.linspace(-0.22, -0.12, 6):
        for z in np.linspace(1.5, 1.88, 8):
            uv = src.at((sx * 0.215, y, z)); r, g, b = px[min(int(uv[1] % 1 * IH), IH - 1), min(int(uv[0] % 1 * IW), IW - 1), :3]
            c.append((0.3 * r + 0.6 * g + 0.1 * b, uv))
    c.sort(key=lambda t: t[0]); return c[len(c) * 3 // 10][1]
inbox = lambda c, x0, x1, y0, y1, z0, z1: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1

# ---------------------------------------------------------------- решётка левого бока → копия
GY0, GY1, GZ0, GZ1 = -0.095, 0.222, 1.47, 1.925
G = bm.copy()
for co, no in (((0, GY0, 0), (0, 1, 0)), ((0, GY1, 0), (0, 1, 0)), ((0, 0, GZ0), (0, 0, 1)), ((0, 0, GZ1), (0, 0, 1))):
    cut(G, co, no, lambda c: c.x < -0.06 and GY0 - 0.04 < c.y < GY1 + 0.04 and GZ0 - 0.04 < c.z < GZ1 + 0.04)
take(G, lambda c, f: not (c.x < -0.06 and GY0 < c.y < GY1 and GZ0 < c.z < GZ1)).free()
gx = [v.co.x for v in G.verts]; XRIM, XFLOOR = min(gx), max(gx)
print('GRILLE faces', len(G.faces), 'x rim', round(XRIM, 3), 'floor', round(XFLOOR, 3))

# ---------------------------------------------------------------- ноги
# имя, знак, XS, Zu, стопа, бедро (y, z), колено (y, z)
LEGS = [('R', 1, 0.218, 1.235, (0.2, -0.2, 0.05), (-0.125, 1.37), (0.265, 0.835)),
        ('L', -1, -0.212, 1.235, (-0.2, -0.2, 0.05), (-0.035, 1.395), (0.23, 0.83))]
ZA = 0.14
legs = {}
for nm, sx, XS, ZU, foot, (hy, hz), (ky, kz) in LEGS:
    out = (lambda sx, XS: (lambda c: sx * (c.x - XS) > 0))(sx, XS)
    y0, y1 = -0.3, 0.3
    cut(bm, (XS, 0, 0), (1, 0, 0), lambda c: y0 <= c.y <= y1 and ZU - 0.03 <= c.z <= 1.55 and abs(c.x - XS) < 0.06)
    cut(bm, (0, 0, ZU), (0, 0, 1), lambda c: y0 <= c.y <= y1 and abs(c.z - ZU) < 0.07 and not out(c) and sx * c.x > 0.0)
    bv = on_plane((XS, 0, 0), (1, 0, 0)); bh = on_plane((0, 0, ZU), (0, 0, 1))
    def bar(e, bv=bv, bh=bh, out=out, ZU=ZU):
        m = (e.verts[0].co + e.verts[1].co) / 2
        if not (y0 - 0.01 <= m.y <= y1 + 0.01): return False
        return (bv(e) and m.z >= ZU - 0.032) or (bh(e) and not out(m))
    ids = flood(bm, foot, bar); print('LEG', nm, 'faces', len(ids), 'of', len(bm.faces))
    assert len(ids) < 3000, f'нога {nm} не отделилась'
    D = take(bm, lambda c, f: f.index in ids)
    cap(D, name='leg' + nm)
    xs = [v.co.x for v in D.verts if v.co.z < 1.1]; XC = (min(xs) + max(xs)) / 2
    sh = [v.co for v in D.verts if abs(v.co.z - ZA) < 0.012]
    A = Vector((XC, (min(p.y for p in sh) + max(p.y for p in sh)) / 2, ZA))
    H = Vector((XC, hy, hz)); K = Vector((XC, ky, kz))
    u = Vector((0, H.y - K.y, H.z - K.z)).normalized(); l = Vector((0, A.y - K.y, A.z - K.z)).normalized()
    n = (u - l).normalized()
    cut(D, K, n, lambda c: (c - K).length < 0.16)
    cut(D, (0, 0, ZA), (0, 0, 1), lambda c: c.z < ZA + 0.05)
    F = take(D, lambda c, f: c.z < ZA)
    T = take(D, lambda c, f: (c - K).dot(n) > 0)
    S = D
    for b, s in ((F, 'foot'), (T, 'thigh'), (S, 'shin')): cap(b, name=s + nm)
    kx = [v.co.x for v in S.verts if (v.co - K).length < 0.07]
    ul = T.loops.layers.uv.active; uk = src.at(((min(kx) + max(kx)) / 2, K.y - 0.03, K.z - 0.12))
    sd, cp, _, _ = tube(T, [Vector((min(kx) + 0.01, K.y, K.z)), Vector((max(kx) - 0.01, K.y, K.z))], 0.035, 16)
    for f in sd + cp:
        for lp in f.loops: lp[ul].uv = uk
    bmesh.ops.triangulate(T, faces=cp)
    legs[nm] = (T, S, F, H, K, A)
    print('JOINTS', nm, 'hip', [round(x, 3) for x in H], 'knee', [round(x, 3) for x in K], 'ankle', [round(x, 3) for x in A])

# ---------------------------------------------------------------- голова
ZN = 2.01
cut(bm, (0, 0, ZN), (0, 0, 1), lambda c: abs(c.x) < 0.15 and abs(c.y) < 0.2 and abs(c.z - ZN) < 0.05)
head = take(bm, lambda c, f: c.z > ZN)
print('HEAD faces', len(head.faces))
cap(head, name='head')
ring = [v.co for v in head.verts if abs(v.co.z - ZN) < 1e-4]
HP = Vector(((min(p.x for p in ring) + max(p.x for p in ring)) / 2, (min(p.y for p in ring) + max(p.y for p in ring)) / 2, ZN))

# ---------------------------------------------------------------- решётка на спину, панели на боках
uvl = bm.loops.layers.uv.active
cap(bm, name='body'); check_open('body', bm)
tree = BVHTree.FromBMesh(bm)
YB = max(tree.ray_cast(Vector((x, 2, z)), Vector((0, -1, 0)))[0].y for x in (-0.15, 0, 0.15) for z in (GZ0 + 0.01, (GZ0 + GZ1) / 2, GZ1 - 0.01))
YC = (GY0 + GY1) / 2; DEP = 0.6
# левый бок: нормаль −X → +Y (поворот −90° вокруг Z): x' = y − YC, глубина (XFLOOR − x) → y' = YB + 0,005 + (XFLOOR − x)·DEP
for v in G.verts:
    x, y = v.co.x, v.co.y
    v.co.x = y - YC; v.co.y = YB + 0.005 + (XFLOOR - x) * DEP
# юбка: открытый край опускаем до корпуса
gl = G.loops.layers.uv.active; UW = tone(-1)
edges = [e for e in G.edges if len(e.link_faces) == 1]
ex = bmesh.ops.extrude_edge_only(G, edges=edges)
nv = [v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)]
for v in nv: v.co.y = YB - 0.03
for f in [f for f in ex['geom'] if isinstance(f, bmesh.types.BMFace)]:
    for lp in f.loops: lp[gl].uv = UW
print('BACK y', round(YB, 3), 'grille x', round(min(v.co.x for v in G.verts), 3), round(max(v.co.x for v in G.verts), 3),
      'y', round(min(v.co.y for v in G.verts), 3), round(max(v.co.y for v in G.verts), 3))
gme = bpy.data.meshes.new('g'); G.to_mesh(gme); G.free(); bm.from_mesh(gme)
# панели на боках
for sx in (1, -1):
    pts = [v.co for v in bm.verts if sx * v.co.x > 0.12 and GY0 < v.co.y < GY1 and GZ0 < v.co.z < GZ1]
    xr = max(sx * p.x for p in pts) + 0.004
    US = tone(sx)
    # старая решётка под панелью не видна — убираем её грани (целиком внутри панели), экономим треугольники
    inp = lambda p: 0.125 < sx * p.x < xr - 0.002 and GY0 - 0.004 < p.y < GY1 + 0.004 and 1.372 < p.z < GZ1 + 0.002
    hid = [f for f in bm.faces if all(inp(v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=hid, context='FACES'); print('HIDDEN', sx, len(hid))
    F_ = cbox(bm, (0.12 if sx > 0 else -xr, GY0 - 0.006, 1.37), (xr if sx > 0 else -0.12, GY1 + 0.006, GZ1 + 0.004), 0.01)
    for f in F_:
        for lp in f.loops: lp[uvl].uv = US
    print('PANEL', sx, 'x', round(xr, 3))
set_body(body, bm)

# ---------------------------------------------------------------- узлы
node(head, 'HeadPivot', [mat], root, HP)
for nm, (T, S, F, H, K, A) in legs.items():
    oT = node(T, 'Leg_' + nm, [mat], root, H)
    oS = node(S, 'Knee_' + nm, [mat], oT, K)
    node(F, 'Foot_' + nm, [mat], oS, A)
print('HEADPIVOT', [round(x, 3) for x in HP])
finish(OUT)

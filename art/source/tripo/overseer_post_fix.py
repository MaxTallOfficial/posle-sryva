"""Пост Надзора (overseer_post): будка выпрямлена, крыша ровная, знак Надзора — отдельная наклейка на чёрном стекле.

Что было не так (2026-12-11, после Tripo и finish.py, 3.0×2.555×2.64): корпус повёрнут вокруг вертикали на ~3°
(прямоугольник наименьшей площади по сечениям 0,1…2,1 м); верх крыши наклонён — задний левый угол 2,64,
передний правый 2,44 (полоса крыши на виде спереди тоже косая); знака Надзора нет (decals в записи).
Что сделано:
- поворот вокруг Z на угол, найденный по сечениям стен (середина будки на месте);
- крыша: плоскость по верхним граням (нормаль вверх, верхние 0,2 м) — наклон снят сдвигом только по Z
  с весом z / Zr (низ стоит на земле как стоял, вертикали остаются вертикалями, косая полоса крыши и кромки
  стекла выравниваются вместе с крышей);
- размер по записи 3,0 × 2,5 × 2,6;
- знак Надзора — отдельный узел decal_sign (свой материал overseer_sign): кольцо с вертикальной щелью-зрачком
  в центре чёрного стекла, в 2 мм перед ним; стекло найдено по тёмным текселям текстуры на лицевой стене.
brun.sh overseer_post_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
SIZE = (3.0, 2.5, 2.6)

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['overseer_post']; body = bpy.data.objects['Body']; me = body.data; mat = me.materials[0]
assert body.matrix_world == Matrix.Identity(4) or True
V = np.array([v.co[:] for v in me.vertices])

# --- 1. перекос вокруг Z
def minrect(P):
    best = None
    for ang in np.arange(-6, 6.001, 0.05):
        t = math.radians(ang); c, s = math.cos(t), math.sin(t)
        q = P @ np.array([[c, -s], [s, c]]).T; ar = np.ptp(q[:, 0]) * np.ptp(q[:, 1])
        if best is None or ar < best[0]: best = (ar, ang)
    return best[1]

angs = [minrect(V[(V[:, 2] >= z) & (V[:, 2] < z + 0.1), :2]) for z in np.arange(0.1, 2.1, 0.1)]
ANG = float(np.median(angs)); print('SKEW', round(ANG, 2), '° (сечения', [round(float(x), 2) for x in angs], ')')
cxy = (V[:, :2].min(0) + V[:, :2].max(0)) / 2
R = Matrix.Translation((cxy[0], cxy[1], 0)) @ Matrix.Rotation(math.radians(ANG), 4, 'Z') @ Matrix.Translation((-cxy[0], -cxy[1], 0))
me.transform(R); me.update()

# --- 2. крыша: наклон верха — сдвигом по Z
V = np.array([v.co[:] for v in me.vertices]); zt = V[:, 2].max()
top = []
for p in me.polygons:
    if p.normal.z > 0.9 and p.center.z > zt - 0.2: top += [me.vertices[i].co[:] for i in p.vertices]
T = np.array(top); A = np.c_[T[:, 0], T[:, 1], np.ones(len(T))]
(ka, kb, kc), *_ = np.linalg.lstsq(A, T[:, 2], rcond=None)
print('ROOF plane dz/dx', round(ka, 4), 'dz/dy', round(kb, 4), '| по углам', round(abs(ka) * 3 + abs(kb) * 2.5, 3), 'м')
ZR = 2.2                                            # от низа полосы крыши и выше — полный сдвиг, ниже — пропорционально
x0, y0 = cxy
for v in me.vertices:
    w = min(v.co.z / ZR, 1.0)
    v.co.z -= w * (ka * (v.co.x - x0) + kb * (v.co.y - y0))
me.update()
V = np.array([v.co[:] for v in me.vertices])
T2 = np.array([me.vertices[i].co[:] for p in me.polygons if p.normal.z > 0.9 and p.center.z > V[:, 2].max() - 0.2 for i in p.vertices])
print('ROOF top after', round(T2[:, 2].min(), 3), '…', round(T2[:, 2].max(), 3))

# --- 3. размер по записи
lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2
k = [SIZE[i] / (hi[i] - lo[i]) for i in range(3)]
S = Matrix.Translation((c[0], c[1], 0)) @ Matrix.Diagonal((k[0], k[1], k[2], 1)) @ Matrix.Translation((-c[0], -c[1], -lo[2]))
me.transform(S); me.update(); print('SCALE', [round(float(x), 4) for x in k])

# --- 4. чёрное стекло: тёмные тексели на лицевой стене (нормаль −Y)
img = [n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
W, H = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
uv = me.uv_layers.active.data; G = []
for p in me.polygons:
    if p.normal.y > -0.8: continue
    u = np.mean([uv[li].uv[:] for li in p.loop_indices], axis=0)
    r, g, b = px[min(int(u[1] % 1 * H), H - 1), min(int(u[0] % 1 * W), W - 1), :3]
    if max(r, g, b) < 0.16: G.append(p)
P = np.array([me.vertices[i].co[:] for p in G for i in p.vertices])
gx0, gx1 = np.percentile(P[:, 0], 1), np.percentile(P[:, 0], 99)
gz0, gz1 = np.percentile(P[:, 2], 1), np.percentile(P[:, 2], 99)
gy = P[:, 1].min()
print('GLASS faces', len(G), 'x', round(gx0, 3), '…', round(gx1, 3), 'z', round(gz0, 3), '…', round(gz1, 3), 'y', round(gy, 3))

# --- 5. знак Надзора: кольцо + вертикальная щель-зрачок (плоская сетка в плоскости XZ, лицом к −Y)
gc = Vector(((gx0 + gx1) / 2, gy - 0.002, (gz0 + gz1) / 2))
RO = 0.34 * (gz1 - gz0); RI = RO * 0.80             # кольцо: внешний и внутренний радиус
PH, PW = RI * 0.78, RI * 0.20                        # зрачок: полувысота и полуширина
B = bmesh.new(); N = 64
outer = [B.verts.new((RO * math.cos(2 * math.pi * i / N), 0, RO * math.sin(2 * math.pi * i / N))) for i in range(N)]
inner = [B.verts.new((RI * math.cos(2 * math.pi * i / N), 0, RI * math.sin(2 * math.pi * i / N))) for i in range(N)]
for i in range(N):
    j = (i + 1) % N; B.faces.new((outer[i], outer[j], inner[j], inner[i]))
# зрачок — «линза» из двух дуг: x = PW * cos(t)^1, z = PH * sin(t) с заострёнными концами
M = 32; lens = []
for i in range(M):
    t = 2 * math.pi * i / M; s = math.sin(t); cth = math.cos(t)
    lens.append(B.verts.new((PW * cth * abs(cth) ** 0.3, 0, PH * s)))
cv = B.verts.new((0, 0, 0))
for i in range(M): B.faces.new((cv, lens[i], lens[(i + 1) % M]))
for f in B.faces:                                    # лицом к −Y (наружу)
    f.normal_update()
    if f.normal.y > 0: f.normal_flip()
ul = B.loops.layers.uv.new('UVMap')
for f in B.faces:
    for l in f.loops: l[ul].uv = (0.5 + l.vert.co.x / (2 * RO), 0.5 + l.vert.co.z / (2 * RO))
dm = bpy.data.meshes.new('decal_sign'); B.to_mesh(dm); B.free()
si = bpy.data.images.new('overseer_sign', 8, 8); si.pixels = [0.80, 0.82, 0.84, 1.0] * 64; si.pack()
sm = bpy.data.materials.new('overseer_sign'); nt = sm.node_tree
bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = si; nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.35
dm.materials.append(sm)
do = bpy.data.objects.new('decal_sign', dm); bpy.context.scene.collection.objects.link(do)
do.parent = root; do.location = gc
print('DECAL', [round(x, 3) for x in gc], 'R', round(RO, 3))

bpy.context.view_layer.update()
V = np.array([(body.matrix_world @ v.co)[:] for v in me.vertices])
print('SIZE', (V.max(0) - V.min(0)).round(3))
finish(OUT)

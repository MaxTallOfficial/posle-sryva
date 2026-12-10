"""Верстак 4: замечания пользователя 2026-12-10
«В центре какой-то летающий предмет. На доске странные контуры вокруг инструментов, как будто тени металла.
Лупа не прозрачная. Стекло двери шкафчика выполнено не как стекло, оно почему-то внутри шкафчика.»

Что было не так (workbench_4.glb после finish.py, правок в Blender не было):
- висящий в воздухе осколок Tripo 7 см (два острова, x −0,20…−0,13, y 0,17…0,22, z 1,59…1,70) — в 25 см перед щитом,
  над серединой стола; на картинке его нет;
- щит с инструментами: вокруг каждого инструмента рваный «ореол» — бугор сетки на 0,5–1 см перед щитом (щит y ≈ 0,4585,
  ореол 0,447…0,457) с нарисованной светлой кромкой и тёмной тенью;
- лупа: стекло — два плоских слоя той же непрозрачной текстуры (серо-белые) внутри оправы;
- шкафчик: «стекло» Tripo сделал двумя косыми бликами-пластинами внутри шкафчика (y 0,23…0,38, у задней стенки),
  а в раме дверцы (лицо рамы y 0,168, проём x −1,21…−0,632, z 1,092…1,598) — пусто.

Что сделано:
- осколок снят;
- щит: старое поле щита внутри бортика (x −0,476…0,884, z 0,852…1,734) с ореолами, кожухами инструментов и тылом
  скрутки снято; инструменты оставлены своими лицами (всё ближе y 0,4515, в полосе инструментов — только по маске:
  глубина ближе 0,449 по карте глубин 2 мм спереди), скрутка отмычек с ремешками и угловые болты — целиком родные;
  открытые края инструментов вытянуты ровными боками назад до поля; новое поле — ровная плита 3 мм (y 0,4545…0,4575,
  края на 12 мм под бортиком) со своим материалом workbench4_board и картинкой 2048×1344: светлый матовый дюраль
  (цвет — медиана родного щита) и вокруг каждого из восьми инструментов ровный плоский тёмный силуэт (+10 мм, скруглённый);
  атлас Tripo не тронут;
- лупа: плоские грани линзы (нормаль ≈ (−0,48; −0,28; 0,83), в пределах 2 см от её плоскости, r < 0,22) переведены
  на отдельный материал glass — прозрачный (BLEND, alpha 0,16), лёгкий голубовато-серый оттенок, двусторонний;
  оправа и рычаги — родные;
- шкафчик: блики-пластины внутри (x −1,19…−0,65, z 1,42…1,59, y 0,20…0,383) сняты, в раме дверцы — стеклянная
  панель 4 мм (y 0,1695…0,1735, x −1,215…−0,627, z 1,088…1,602), тот же материал glass;
- до этого скрипта — decimate.py до 11 200 треугольников; после скрипта 11 952 (бюджет 12 000).

art/source/lib/brun.sh art/source/tripo/decimate.py workbench_4.glb DEC.glb 11200
art/source/lib/brun.sh art/source/tripo/workbench4_glass_board.py DEC.glb workbench_4.glb
"""
import bpy, bmesh, sys
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = bpy.data.objects['Body']; me = ob.data
MAT = me.materials[0]; MAT.use_backface_culling = False
img = [n.image for n in MAT.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0]

# ---------- 1. осколок в воздухе ----------
bm = bmesh.new(); bm.from_mesh(me)
def islands(b):
    seen = set(); out = []
    for v in b.verts:
        if v in seen: continue
        st = [v]; comp = []; seen.add(v)
        while st:
            u = st.pop(); comp.append(u)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w not in seen: seen.add(w); st.append(w)
        out.append(comp)
    return out
junk = [c for c in islands(bm) if all(-0.26 < v.co.x < -0.08 and 0.12 < v.co.y < 0.27 and 1.52 < v.co.z < 1.78 for v in c)]
jf = list({f for c in junk for v in c for f in v.link_faces})
print('FLOATING islands', len(junk), 'faces', len(jf))
bmesh.ops.delete(bm, geom=list({v for c in junk for v in c}), context='VERTS')

# ---------- 2. блики-пластины внутри шкафчика ----------
def inside_streak(f):
    c = f.calc_center_median()
    return -1.19 < c.x < -0.65 and 1.42 < c.z < 1.59 and 0.20 < c.y < 0.383
sf = [f for f in bm.faces if inside_streak(f)]
print('CABINET streak faces', len(sf))
bmesh.ops.delete(bm, geom=sf, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

# ---------- 3. материал стекла ----------
glass = bpy.data.materials.new('glass'); glass.use_nodes = True
bs = glass.node_tree.nodes['Principled BSDF']
bs.inputs['Base Color'].default_value = (0.74, 0.87, 0.94, 1); bs.inputs['Alpha'].default_value = 0.16
bs.inputs['Roughness'].default_value = 0.05; bs.inputs['Metallic'].default_value = 0.0
glass.surface_render_method = 'BLENDED'; glass.use_backface_culling = False
me.materials.append(glass); MI_G = len(me.materials) - 1

# лупа: плоские грани линзы
N = Vector((-0.48, -0.28, 0.83)).normalized()
cand = [f for f in bm.faces if abs(f.normal.dot(N)) > 0.95 and all(0.5 < v.co.x < 1.1 and -0.8 < v.co.y < -0.25 and 1.05 < v.co.z < 1.5 for v in f.verts)]
disc = [f for f in cand if all(abs((v.co - Vector((0.826, -0.482, 1.318))).dot(N)) < 0.02 for v in f.verts)]
c0 = sum((f.calc_center_median() * f.calc_area() for f in disc), Vector()) / sum(f.calc_area() for f in disc)
def rr(p): d = p - c0; return (d - N * d.dot(N)).length
disc = [f for f in disc if all(rr(v.co) < 0.22 for v in f.verts)]
for f in disc: f.material_index = MI_G
print('LENS c', tuple(round(t, 3) for t in c0), 'faces', len(disc), 'rmax', round(max(rr(v.co) for f in disc for v in f.verts), 3))

# шкафчик: стеклянная панель в раме дверцы
def box(lo, hi, mi):
    lo, hi = Vector(lo), Vector(hi); r = bmesh.ops.create_cube(bm, size=1); vv = r['verts']
    bmesh.ops.scale(bm, vec=hi - lo, verts=vv); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=vv)
    for f in {f for v in vv for f in v.link_faces}: f.material_index = mi
    return vv
gv = box((-1.215, 0.1695, 1.088), (-0.627, 0.1735, 1.602), MI_G)
# UV стекла — в угол атласа не нужен (свой материал без текстуры), но слой UV есть: ставим 0
uvl = bm.loops.layers.uv.active
for f in {f for v in gv for f in v.link_faces}:
    for l in f.loops: l[uvl].uv = (0.0, 0.0)

# ---------- 4. щит: карта глубин спереди ----------
X0, X1, Z0, Z1, R = -0.6, 1.0, 0.85, 1.95, 0.002
WD, HD = int((X1 - X0) / R), int((Z1 - Z0) / R)
D = np.full((HD, WD), 9.0)
bm.faces.ensure_lookup_table()
tris = bm.calc_loop_triangles()
def raster(p, cb):
    xs = (p[:, 0] - X0) / R; zs = (p[:, 2] - Z0) / R
    i0, i1 = int(max(0, np.floor(xs.min()))), int(min(WD - 1, np.ceil(xs.max()))); j0, j1 = int(max(0, np.floor(zs.min()))), int(min(HD - 1, np.ceil(zs.max())))
    if i1 < i0 or j1 < j0: return
    gx, gz = np.meshgrid(np.arange(i0, i1 + 1) + 0.5, np.arange(j0, j1 + 1) + 0.5)
    den = (zs[1] - zs[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (zs[0] - zs[2])
    if abs(den) < 1e-12: return
    l0 = ((zs[1] - zs[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gz - zs[2])) / den
    l1 = ((zs[2] - zs[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gz - zs[2])) / den
    m = (l0 >= -1e-6) & (l1 >= -1e-6) & (1 - l0 - l1 >= -1e-6)
    cb(j0, j1, i0, i1, m, l0, l1)
for t in tris:
    p = np.array([l.vert.co[:] for l in t])
    if p[:, 1].min() > 0.6 or p[:, 1].max() < 0.3: continue
    def cb(j0, j1, i0, i1, m, l0, l1, p=p):
        y = l0 * p[0, 1] + l1 * p[1, 1] + (1 - l0 - l1) * p[2, 1]
        sub = D[j0:j1 + 1, i0:i1 + 1]; sub[m] = np.minimum(sub[m], y[m])
    raster(p, cb)

TOOL_T = 0.449                       # ближе — инструмент
FX0, FX1, FZ0, FZ1 = -0.488, 0.896, 0.840, 1.746   # поле щита, края на 12 мм под бортиком (бортик y ≈ 0,449, старое поле 0,455…0,461)
PY = 0.4545                          # новое ровное поле щита
gx = X0 + (np.arange(WD) + 0.5) * R; gz = Z0 + (np.arange(HD) + 0.5) * R
GX, GZ = np.meshgrid(gx, gz)
def in_zone(x, z):                   # полоса инструментов с контурами (без скрутки отмычек и угловых болтов)
    roll = (x > -0.20) & (x < 0.57) & (z < 1.275)
    bolts = ((x < -0.43) & (z > 1.675)) | ((x > 0.83) & (z > 1.66))
    return (x > -0.47) & (x < 0.875) & (z > 1.195) & (z < 1.715) & ~roll & ~bolts
ZONE = in_zone(GX, GZ)
TOOL = (D < TOOL_T) & ZONE
def dil(m, n):
    m = m.copy()
    for k in range(n):
        s = m.copy()
        s[1:] |= m[:-1]; s[:-1] |= m[1:]; s[:, 1:] |= m[:, :-1]; s[:, :-1] |= m[:, 1:]
        if k % 2:   # чередуем крест и квадрат — круглее
            s[1:, 1:] |= m[:-1, :-1]; s[:-1, :-1] |= m[1:, 1:]; s[1:, :-1] |= m[:-1, 1:]; s[:-1, 1:] |= m[1:, :-1]
        m = s
    return m
def blur(f, n):
    f = f.astype(np.float32)
    for _ in range(n):
        g = f.copy(); g[1:-1, 1:-1] = (f[1:-1, 1:-1] * 4 + f[:-2, 1:-1] + f[2:, 1:-1] + f[1:-1, :-2] + f[1:-1, 2:]) / 8; f = g
    return f
SIL = blur(dil(TOOL, 5), 3)
SIL = np.clip((SIL - 0.5) * 3.0 + 0.5, 0, 1) * ZONE
TOOLD = dil(TOOL, 1)
print('PANEL tool px', int(TOOL.sum()), 'sil px', int((SIL > 0.5).sum()))
def samp(A, x, z):
    fx = (np.asarray(x) - X0) / R - 0.5; fz = (np.asarray(z) - Z0) / R - 0.5
    i = np.clip(np.floor(fx).astype(int), 0, WD - 2); j = np.clip(np.floor(fz).astype(int), 0, HD - 2)
    tx = np.clip(fx - i, 0, 1); tz = np.clip(fz - j, 0, 1)
    return (A[j, i] * (1 - tx) * (1 - tz) + A[j, i + 1] * tx * (1 - tz) + A[j + 1, i] * (1 - tx) * tz + A[j + 1, i + 1] * tx * tz)

# старое поле щита с ореолами и кожухами инструментов — снять; инструменты (их лица ближе 0,4515) оставить
def in_rect(v, m=0.006): return FX0 + m < v.co.x < FX1 - m and FZ0 + m < v.co.z < FZ1 - m and 0.40 < v.co.y < 0.475
def keep(f):
    if any(v.co.y >= 0.4515 for v in f.verts): return False
    c = f.calc_center_median()
    if not in_zone(c.x, c.z):        # вне полосы — только угловые болты; осколки ореолов у бортика снять
        return (c.x < FX0 + 0.06 or c.x > FX1 - 0.06) and (c.z < FZ0 + 0.06 or c.z > FZ1 - 0.07)
    return samp(TOOLD.astype(np.float32), c.x, c.z) > 0.5
def in_roll(f):                     # скрутка отмычек с ремешками — целиком родная
    c = f.calc_center_median(); return -0.30 < c.x < 0.64 and c.z < 1.285
def behind(f):                      # закрыто новым полем: старое поле, тыл скрутки, кусок стены за щитом
    return all(FX0 + 0.006 < v.co.x < FX1 - 0.006 and FZ0 + 0.006 < v.co.z < FZ1 - 0.006 and PY + 0.0003 < v.co.y < 0.50 for v in f.verts)
dead = [f for f in bm.faces if f.material_index == 0 and (behind(f) or (all(in_rect(v) for v in f.verts) and not (in_roll(f) or keep(f))))]
print('PANEL old field faces removed', len(dead))
bmesh.ops.delete(bm, geom=dead, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# у оставшихся инструментов открытые края — ровные бока до поля
back = {}
def bv(v):
    if v not in back: back[v] = bm.verts.new((v.co.x, PY + 0.0006, v.co.z))
    return back[v]
nside = 0
for e in [e for e in bm.edges if len(e.link_faces) == 1]:
    a_, b_ = e.verts
    if not (in_rect(a_, -0.01) and in_rect(b_, -0.01)) or a_.co.y > PY - 0.0005 or b_.co.y > PY - 0.0005: continue
    f = e.link_faces[0]; l = next(l for l in f.loops if l.edge == e)   # в грани: l.vert → next.vert
    va, vb = l.vert, l.link_loop_next.vert; ua, ub = l[uvl].uv.copy(), l.link_loop_next[uvl].uv.copy()
    try: nf = bm.faces.new((vb, va, bv(va), bv(vb)))
    except ValueError: continue
    nf.material_index = f.material_index; nf.smooth = f.smooth
    for lo, uv in zip(nf.loops, (ub, ua, ua, ub)): lo[uvl].uv = uv
    nside += 1
print('PANEL tool sides', nside)

# новое ровное поле: свой материал и своя картинка — светлый дюраль и тёмные силуэты инструментов
TW, TH = 2048, 1344
board_img = bpy.data.images.new('workbench4_board', TW, TH, alpha=False)
u = (np.arange(TW) + 0.5) / TW; v = (np.arange(TH) + 0.5) / TH
UX, VZ = np.meshgrid(FX0 + u * (FX1 - FX0), FZ0 + v * (FZ1 - FZ0))
S = samp(SIL, UX, VZ).astype(np.float32)
S = np.clip((S - 0.5) * 2.2 + 0.5, 0, 1)
C = np.array([0.70, 0.645, 0.60], np.float32); DARK = np.array([0.29, 0.30, 0.32], np.float32)
rng = np.random.default_rng(4)
nz = rng.normal(0, 1, (TH // 16 + 2, TW // 16 + 2)).astype(np.float32)
nz = np.kron(nz, np.ones((16, 16), np.float32))[:TH, :TW]
for _ in range(6): nz = (nz + np.roll(nz, 4, 0) + np.roll(nz, -4, 0) + np.roll(nz, 4, 1) + np.roll(nz, -4, 1)) / 5
shade = 1 + 0.025 * nz / (np.abs(nz).max() + 1e-6) + 0.03 * (VZ - 1.3)
col = C[None, None, :] * shade[..., None] * (1 - S[..., None]) + DARK[None, None, :] * S[..., None]
PXB = np.concatenate([np.clip(col, 0, 1).astype(np.float32), np.ones((TH, TW, 1), np.float32)], axis=2)
board_img.pixels.foreach_set(PXB.ravel()); board_img.pack()
bmat = bpy.data.materials.new('workbench4_board'); bmat.use_nodes = True; bmat.use_backface_culling = False
tn = bmat.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = board_img
bb = bmat.node_tree.nodes['Principled BSDF']; bmat.node_tree.links.new(tn.outputs['Color'], bb.inputs['Base Color'])
bb.inputs['Roughness'].default_value = 0.9; bb.inputs['Metallic'].default_value = 0.0
me.materials.append(bmat); MI_B = len(me.materials) - 1
# поле — тонкая плита 3 мм (замкнутая): лицо с картинкой, торцы и тыл — тем же материалом по краю картинки
bv_ = box((FX0, PY, FZ0), (FX1, PY + 0.003, FZ1), MI_B)
for f in {f for v in bv_ for f in v.link_faces}:
    f.smooth = False
    for lo in f.loops:
        lo[uvl].uv = ((lo.vert.co.x - FX0) / (FX1 - FX0), (lo.vert.co.z - FZ0) / (FZ1 - FZ0))
qf = min({f for v in bv_ for f in v.link_faces}, key=lambda f: f.calc_center_median().y)
print('BOARD normal', tuple(round(t, 2) for t in qf.normal))

bm.to_mesh(me); bm.free()
for m_ in bpy.data.materials: m_.use_backface_culling = False
print('TRIS', sum(len(p.vertices) - 2 for p in me.polygons))
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

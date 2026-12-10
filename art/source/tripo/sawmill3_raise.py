"""Лесопилка 3: крыша наклонена вниз к задней стороне, циклон поднят до 4,5 м по трубе (заказ сессии картинок, вариант «а»).

Сетка Tripo — россыпь осколков, поэтому всё двигается непрерывным полем по высоте, без разрывов:
- крыша, фермы и верх стоек: сдвиг D(y) = +0,85 м у переднего края (y −1,13) … −0,20 м у заднего (y 1,02):
  верх крыши спереди 2,05 → 2,90 м, сзади 2,62 → 2,42 м. Под крышей полоса растяжения: спереди (y < −0,74,
  там только стойки и ферма) и в столбцах стоек (x < −1,57 и 0,53…1,12, с подкосами и балками) z 0,80–1,62 —
  стойки вытягиваются равномерно; в середине z 1,79–1,85 (над мотором 1,77);
  сзади z 1,30–1,85.
- старый воздуховод снят (от выхода на кожухе x 0,11, y −0,06 выше z 1,52 и стояк у правой балки), с ним кусок
  правой продольной балки y −0,45…0,55 — балка построена заново по наклону крыши.
- циклон (осколки с x > 1,05, кроме стойки 0,93–1,28 и патрубка воздуховода): +1,24 м выше z 0,78, ноги
  растянуты в полосе 0,62–0,78; бетонные блоки и бочка (до 0,60) на месте. Верх трубы 3,26 → 4,50 м.
- старый патрубок в циклон снят; новый воздуховод r 0,15 от выхода на кожухе вверх, под балкой вбок
  за край крыши (z 1,75), вверх по передней стороне циклона и в бок его конуса у широкого верха (z 3,36). От носика конуса до бочки —
  спускная труба r 0,07.
brun.sh sawmill3_raise.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
ob = bpy.data.objects['Body']; root = ob.parent; M = ob.matrix_world; Mi = M.inverted()

def ramp(t, a0, a1):
    return 0.0 if t <= a0 else 1.0 if t >= a1 else (t - a0) / (a1 - a0)
def lerp(p, q, t): return p + (q - p) * t
Y0, Y1 = -1.13, 1.02
def D(y): return lerp(0.85, -0.20, min(1, max(0, (y - Y0) / (Y1 - Y0))))
def u(y): return 1.98 + (y - Y0) * 0.219
def band(x, y):
    c = ramp(x, 0.50, 0.56) * (1 - ramp(x, 1.10, 1.14)) + (1 - ramp(x, -1.60, -1.54))   # столбцы стоек
    f0, f1 = band0(y)
    return lerp(f0, 0.80, c), lerp(f1, 1.62, c)
def band0(y):
    if y < -0.75: return 0.80, 1.62
    if y < -0.71: t = ramp(y, -0.75, -0.71); return lerp(0.80, 1.79, t), lerp(1.62, 1.85, t)
    if y < 0.5: return 1.79, 1.85
    t = ramp(y, 0.5, 0.6); return lerp(1.79, 1.30, t), 1.85
def zone(x, y):
    sx = ramp(x, -0.28, -0.2) * (1 - ramp(x, 0.97, 1.05)); sy = ramp(y, -0.55, -0.45) * (1 - ramp(y, 0.78, 0.88))
    return sx * sy

bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
seen = set(); isl = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; seen.add(v.index); comp = []
    while st:
        p = st.pop(); comp.append(p)
        for e in p.link_edges:
            q = e.other_vert(p)
            if q.index not in seen: seen.add(q.index); st.append(q)
    isl.append(comp)
cyc, stub = set(), []
for comp in isl:
    W = [M @ p.co for p in comp]
    lo = [min(w[k] for w in W) for k in range(3)]; hi = [max(w[k] for w in W) for k in range(3)]
    if lo[0] > 1.05 and hi[2] > 0.62:
        if hi[1] < 0.5 and lo[2] > 1.9 and hi[0] < 1.46 and lo[0] < 1.08: stub += comp; continue   # патрубок воздуховода
        cyc.update(comp)
print('cyclone verts', len(cyc), 'stub verts', len(stub))
def old_duct(c):
    if -0.12 < c.x < 0.42 and -0.42 < c.y < 0.25 and 1.44 < c.z < 2.0: return True   # обрывки у выхода на кожухе
    if not (-0.45 < c.y < 0.55): return False
    if -0.12 < c.x < 0.76 and 1.52 < c.z < u(c.y) - 0.05: return True
    return 0.70 < c.x < 1.08 and 1.45 < c.z < u(c.y) + 0.08
dead = [f for f in bm.faces if old_duct(M @ f.calc_center_median())]
print('old duct faces', len(dead))
bmesh.ops.delete(bm, geom=dead, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.verts.ensure_lookup_table()
for p in bm.verts:
    w = M @ p.co
    if p in cyc:
        w.z += 1.24 * ramp(w.z, 0.62, 0.78)
    else:
        b0, b1 = band(w.x, w.y)
        wt = ramp(w.z, b0, b1)
        w.z += D(w.y) * wt
    p.co = Mi @ w
bmesh.ops.delete(bm, geom=list(set(stub)), context='VERTS')
bm.to_mesh(ob.data); bm.free()

# центр носика конуса (до подъёма z 0,78–0,86) и бочки
Wv = [M @ v.co for v in ob.data.vertices]
tip = [w for w in Wv if 2.02 < w.z < 2.10 and math.hypot(w.x - 1.62, w.y - 0.67) < 0.2]
tc = Vector((sum(w.x for w in tip) / len(tip), sum(w.y for w in tip) / len(tip), min(w.z for w in tip)))
print('tip', [round(t, 3) for t in tc], len(tip))

def mat(name, rgb, metal, rough):
    m = bpy.data.materials.new(name); b = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    return m
bm = bmesh.new()

def catmull(pts, n):
    P = [Vector(p) for p in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out

def tube(path, r, sides, mi, caps=True):
    rings = []; up = Vector((0, 0, 1))
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        a1 = d.cross(up if abs(d.dot(up)) < 0.9 else Vector((1, 0, 0))).normalized(); a2 = d.cross(a1)
        rings.append([bm.verts.new(p + (a1 * math.cos(2 * math.pi * k / sides) + a2 * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
    for i in range(len(rings) - 1):
        for k in range(sides):
            j = (k + 1) % sides; bm.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k])).material_index = mi
    if caps:
        bm.faces.new(list(reversed(rings[0]))).material_index = mi; bm.faces.new(rings[-1]).material_index = mi

def box(lo, hi, mi):
    lo, hi = Vector(lo), Vector(hi); r = bmesh.ops.create_cube(bm, size=1); vv = r['verts']
    bmesh.ops.scale(bm, vec=hi - lo, verts=vv); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=vv)
    for f in {f for v in vv for f in v.link_faces}: f.material_index = mi

steel = mat('duct_steel', (0.60, 0.53, 0.46), 0.3, 0.5)
DUCT = [(0.11, -0.06, 1.40), (0.11, -0.06, 1.60), (0.22, -0.06, 1.75), (0.5, -0.06, 1.76), (1.0, -0.06, 1.76),
        (1.30, -0.05, 1.80), (1.42, -0.05, 1.98), (1.42, -0.05, 3.08), (1.42, 0.02, 3.30), (1.43, 0.20, 3.36), (1.47, 0.52, 3.36)]
path = catmull(DUCT, 8)
tube([Vector(p) for p in path], 0.15, 16, 0)
for i in (3 * len(path) // 5, 4 * len(path) // 5):     # хомуты на стыках
    d = (Vector(path[i + 1]) - Vector(path[i - 1])).normalized() * 0.03
    tube([Vector(path[i]) - d, Vector(path[i]) + d], 0.168, 16, 0)
for i in (len(path) // 5, 2 * len(path) // 5):
    d = (Vector(path[i + 1]) - Vector(path[i - 1])).normalized() * 0.03
    tube([Vector(path[i]) - d, Vector(path[i]) + d], 0.168, 16, 0)
tube([Vector((0.11, -0.06, 1.40)), Vector((0.11, -0.06, 1.52))], 0.205, 18, 0)   # фланец на выходе кожуха
# правая продольная балка на месте снятого куска, по наклону крыши
def bv(x, y, dz): return bm.verts.new((x, y, u(y) + dz + D(y)))
ya, yb = -0.47, 0.57
q = [bv(0.79, ya, -0.13), bv(1.01, ya, -0.13), bv(1.01, yb, -0.13), bv(0.79, yb, -0.13),
     bv(0.79, ya, 0.04), bv(1.01, ya, 0.04), bv(1.01, yb, 0.04), bv(0.79, yb, 0.04)]
for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
    bm.faces.new([q[i] for i in f]).material_index = 1
tube([Vector((tc.x, tc.y, tc.z + 0.05)), Vector((tc.x, tc.y, 0.66))], 0.07, 12, 0)   # спуск в бочку
tube([Vector((tc.x, tc.y, 0.70)), Vector((tc.x, tc.y, 0.64))], 0.085, 12, 0)
me = bpy.data.meshes.new('duct'); bm.to_mesh(me); bm.free(); me.materials.append(steel); me.materials.append(mat('beam_steel', (0.56, 0.48, 0.41), 0.25, 0.6))
for f in me.polygons: f.use_smooth = f.material_index == 0
o = bpy.data.objects.new('duct', me); bpy.context.scene.collection.objects.link(o); o.parent = root
Wv = [M @ v.co for v in ob.data.vertices]
print('SAW3 height', round(max(w.z for w in Wv), 3), 'roof front', round(max(w.z for w in Wv if w.y < -1.0 and w.x < 1.0), 3),
      'roof back', round(max(w.z for w in Wv if w.y > 0.95 and w.x < 1.0), 3))
for o_ in bpy.data.objects: o_.select_set(True)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')

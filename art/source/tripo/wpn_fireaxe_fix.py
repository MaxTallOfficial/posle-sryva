"""Пожарный топор wpn_fireaxe: пропорции по записи, топорище в охре, узлы поломки head, haft_a, haft_b.

Что было не так (2026-12-10, сразу после Tripo и finish.py):
- Tripo повторил пропорции картинки, а не записи: при длине 1,05 м голова 0,54 м в ширину (по записи 0,36) и 0,13 м
  в толщину (по записи 0,06), топорище 10 × 9 см (по записи овал 4,5 см, «чуть толще для игры»);
- топорище тёмно-коричневое (в текстуре sRGB 0,57/0,36/0,14), а на картинке и в записи — охра (0,76/0,47/0,10);
- одна сетка: голову и топорище не разломать (узлы поломки head, haft_a, haft_b по «Каталогу»).
Замеры (finish-модель, низ 0): низ проушины z 0,891, верх 1,05, нижний угол лезвия свисает до z 0,825.
Что сделано:
- сетка разрезана по низу проушины (z 0,891, только у топорища) — голова отдельно; топорище разрезано пополам
  (z 0,45 от длины, между первой и второй полосой) — haft_a (верх, в проушине) и haft_b (низ);
- голова сжата: ширина и высота ×0,628, толщина ×0,504 (опора — низ проушины на оси топорища); топорище по
  сечению ×0,53; затем всё ×1,06 — длина 1,05 м, голова 0,36 × 0,07 м, топорище ~5,4 × 5 см;
- срезы закрыты плоскими гранями: низ проушины — железо головы, торцы топорища — дерево (вырезки concept.png,
  атлас wpn_fireaxe_tex.png);
- охра: в текстуре Tripo только острова топорища (по UV граней ниже проушины) и только цветные пиксели
  (белые полосы не трогаются) — поканально к цвету картинки (×1,34 / ×1,31 / ×0,73); текстура wpn_fireaxe_base.jpg;
- узлы: head — начало в низу проушины на оси; haft_a и haft_b — начало в месте разлома на оси.
Точки (как в finish.json, от grip_r): grip_r 0,5 длины, grip_l 0,06, stow 0,6, blade — середина режущей кромки.
brun.sh wpn_fireaxe_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import *

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
TEX = H + '/wpn_fireaxe_tex.png'; BASE = H + '/wpn_fireaxe_base.jpg'
L = 1.05; HB = 0.891; W0 = 0.541; H0 = L - HB
T = (L - 0.36 * H0 / W0) / HB; S = 0.36 / (T * W0)      # общий масштаб, масштаб головы
KX = 0.07 / (0.131 * T); KH = 0.53; ZBRK = 0.45 * HB      # толщина головы, сечение топорища, разлом
GAIN = np.array([0.76 / 0.57, 0.47 / 0.36, 0.10 / 0.14])

bpy.ops.wm.read_factory_settings(use_empty=True)
R = build_atlas('wpn_fireaxe', (512, 256), {
    'iron': ((0, 0, 256, 256), (590, 50, 650, 160), 1.0),
    'wood': ((256, 0, 512, 256), (595, 1180, 655, 1215), 1.0),
}, TEX)

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['wpn_fireaxe']; body = bpy.data.objects['Body']; orig = body.data.materials[0]
for o in list(bpy.data.objects):
    if o.type == 'EMPTY' and o is not root: bpy.data.objects.remove(o)
parts = tex_mat('fireaxe_parts', TEX, 0.7, 0.1)

bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(Matrix.Translation((0, 0, L / 2)) @ body.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
uvl = bm.loops.layers.uv.active
C = lambda f: f.calc_center_median()
HV = [v.co for v in bm.verts if 0.3 < v.co.z < 0.8]
AX = Vector(((min(p.x for p in HV) + max(p.x for p in HV)) / 2, (min(p.y for p in HV) + max(p.y for p in HV)) / 2, 0))
print('AXIS', [round(x, 4) for x in AX])

def cut(z, faces):
    ed = {e for f in faces for e in f.edges}; vs = {v for e in ed for v in e.verts}
    bmesh.ops.bisect_plane(bm, geom=list(vs) + list(ed) + list(faces), dist=1e-5, plane_co=(0, 0, z), plane_no=(0, 0, 1))
near = lambda c: abs(c.y - AX.y) < 0.06 and abs(c.x - AX.x) < 0.08
cut(HB, [f for f in bm.faces if near(C(f)) and HB - 0.05 < C(f).z < HB + 0.05])
cut(ZBRK, [f for f in bm.faces if abs(C(f).z - ZBRK) < 0.05])
is_head = lambda c: c.z > HB or (abs(c.y - AX.y) > 0.052 and c.z > 0.7)
grp = {'head': [], 'haft_a': [], 'haft_b': []}
for f in bm.faces:
    c = C(f); grp['head' if is_head(c) else ('haft_a' if c.z > ZBRK else 'haft_b')].append(f)
print('GROUPS', {k: len(v) for k, v in grp.items()})

# --- охра: маска островов топорища в текстуре
img = [n for n in orig.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
Wd, Ht = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(Ht, Wd, 4)
mask = np.zeros((Ht, Wd), bool)
for f in grp['haft_a'] + grp['haft_b']:
    P = np.array([(l[uvl].uv.x * Wd, l[uvl].uv.y * Ht) for l in f.loops])
    for i in range(1, len(P) - 1):
        A, B, Cc = P[0], P[i], P[i + 1]
        x0, x1 = int(max(min(A[0], B[0], Cc[0]) - 1, 0)), int(min(max(A[0], B[0], Cc[0]) + 2, Wd))
        y0, y1 = int(max(min(A[1], B[1], Cc[1]) - 1, 0)), int(min(max(A[1], B[1], Cc[1]) + 2, Ht))
        if x1 <= x0 or y1 <= y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        d = (B[1] - Cc[1]) * (A[0] - Cc[0]) + (Cc[0] - B[0]) * (A[1] - Cc[1])
        if abs(d) < 1e-9: continue
        l1 = ((B[1] - Cc[1]) * (gx - Cc[0]) + (Cc[0] - B[0]) * (gy - Cc[1])) / d
        l2 = ((Cc[1] - A[1]) * (gx - Cc[0]) + (A[0] - Cc[0]) * (gy - Cc[1])) / d
        ins = (l1 >= -0.02) & (l2 >= -0.02) & (1 - l1 - l2 >= -0.02)
        mask[y0:y1, x0:x1] |= ins
rgb = px[..., :3]; mx = rgb.max(-1); mn = rgb.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-4)
sel = mask & (sat > 0.35)
rgb[sel] = np.clip(rgb[sel] * GAIN, 0, 1); px[..., :3] = rgb
print('OCHRE px', int(sel.sum()), 'of mask', int(mask.sum()))
ni = bpy.data.images.new('wpn_fireaxe_base', Wd, Ht); ni.pixels[:] = px.ravel()
ni.filepath_raw = BASE; ni.file_format = 'JPEG'; ni.save()
ni2 = bpy.data.images.load(BASE)
for n in orig.node_tree.nodes:
    if n.bl_idname == 'ShaderNodeTexImage': n.image = ni2

# --- куски
def piece(faces):
    keep = set(faces); D = bm.copy(); bm.faces.index_update(); D.faces.ensure_lookup_table()
    idx = {f.index for f in keep}
    bmesh.ops.delete(D, geom=[f for f in D.faces if f.index not in idx], context='FACES')
    bmesh.ops.delete(D, geom=[v for v in D.verts if not v.link_faces], context='VERTS')
    return D
bm.faces.index_update()
D = {k: piece(v) for k, v in grp.items()}
bm.free()

def close(name, B, z, down, tex):
    loops = open_loops(B); on = [r for r in loops if all(abs(v.co.z - z) < 2e-4 for v in r)]
    print('  ', name, 'loops', [len(r) for r in loops], 'on plane', [len(r) for r in on])
    cp = cap_loops(B, on, lambda c: Vector((0, 0, -1 if down else 1)))
    for f in cp: f.material_index = 1
    uv_planar(B, cp, R, tex, 0.06)
    return cp
close('head', D['head'], HB, True, 'iron')
close('haft_a', D['haft_a'], HB, False, 'wood'); close('haft_a', D['haft_a'], ZBRK, True, 'wood')
close('haft_b', D['haft_b'], ZBRK, False, 'wood')

# --- пропорции: голова (опора — низ проушины на оси), сечение топорища, затем всё ×T
PV = Vector((AX.x, AX.y, HB))
for v in D['head'].verts:
    d = v.co - PV; v.co = PV + Vector((d.x * KX, d.y * S, d.z * S))
for k in ('haft_a', 'haft_b'):
    for v in D[k].verts: v.co.x = AX.x + (v.co.x - AX.x) * KH; v.co.y = AX.y + (v.co.y - AX.y) * KH
M = Matrix.Scale(T, 4) @ Matrix.Translation((-AX.x, -AX.y, 0))
for B in D.values(): B.transform(M)
hb, zb = HB * T, ZBRK * T
P = [v.co for B in D.values() for v in B.verts]
lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
print('SIZE', [round(x, 3) for x in hi - lo], 'z', round(lo.z, 4), round(hi.z, 4))
# --- точки (до сдвига начала в grip_r)
def sec(z):
    Q = [v.co for k in ('haft_a', 'haft_b') for v in D[k].verts if abs(v.co.z - z) < 0.01]
    return Vector(((min(q.x for q in Q) + max(q.x for q in Q)) / 2, (min(q.y for q in Q) + max(q.y for q in Q)) / 2, z))
pts = {'grip_r': sec(0.5 * L), 'grip_l': sec(0.06 * L), 'stow': sec(0.6 * L)}
E = [v.co for v in D['head'].verts if v.co.y < lo.y + 0.006]
pts['blade'] = Vector((sum(e.x for e in E) / len(E), lo.y, sum(e.z for e in E) / len(E)))
O = pts['grip_r'].copy()
locs = {'head': Vector((0, 0, hb)), 'haft_a': Vector((0, 0, zb)), 'haft_b': Vector((0, 0, zb))}
body.parent = None; bpy.data.objects.remove(body)
for k, B in D.items():
    bmesh.ops.translate(B, vec=-O, verts=B.verts)
    to_object(B, k, [orig, parts], root, locs[k] - O)
for n, p in pts.items(): point(n, root, p - O)
finish(OUT)

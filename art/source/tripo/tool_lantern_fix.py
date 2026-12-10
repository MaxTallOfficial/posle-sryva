"""Фонарь tool_lantern: выпрямлен, сзади — эталон bat_lead без ремешка, клипса на проставке вровень с батареей.

Что было не так (2026-12-10, сразу после Tripo и finish.py):
- Tripo сделал вещь так, как она лежит на картинке в изометрии: корпус повёрнут на 12° / 16° (стекло смотрело
  вверх-вбок, низ косой) — на груди фонарь светил бы в сторону; стекло смотрело в −X (rot в finish.json 0, не −90);
- батарея Tripo — узкий высокий брусок 7 × 5 × 13 см во всю высоту корпуса справа сзади, не эталон bat_lead
  (по записи — эталон 12 × 4,5 × 8 см на нижней половине зада, по центру);
- клипса — тонкий крючок выше корпуса, торчит над вещью; по записи — плоская пластина 4 см над батареей на
  проставке, зад вровень с задом батареи, зазор 1 см под лямку;
- провод от клеммы уходил в верх корпуса и торчал над ним петлёй; корпус по глубине 13 см (по записи 9,5).
Что сделано:
- поворот по минимуму объёма габарита (X 12°, Y 16°, Z −0,5°), ширина 0,18 м, низ на 0;
- снято всё за задней стенкой корпуса (y > 0,012 после поворота: батарея, клипса, витки, провода) и петля провода
  над верхом корпуса; задний срез закрыт плоской стенкой в краске корпуса (вырезка concept.png);
- корпус сжат по глубине ×0,8 (стекло круглое — сжатие только вдоль оси света);
- батарея — эталон bat_lead_low ×0,53 (0,12 × 0,047 × 0,10 м), по центру на нижней половине зада, клеммами вверх;
- два коротких провода от клемм в заднюю стенку; четыре витка проволоки вокруг батареи, концы уходят в отверстия
  задней стенки по бокам батареи (вокруг «зада корпуса», как в записи, виток пройти не может — корпус сплошной);
- втулка провода на верху корпуса срезана по своей верхней плоскости и закрыта (обрубок провода снят);
- клипса: проставка 4 × 3,6 × 6 см над батареей, U-пластина 4 см — внутренняя и наружная полки, зазор 8 мм под лямку,
  зад наружной полки вровень с задом батареи;
- текстуры новых деталей — вырезки из concept.png (корпус, клипса, провод, витки): атлас tool_lantern_tex.png.
Точки: light — центр стекла спереди, strap — в зазоре клипсы.
brun.sh tool_lantern_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import *

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
TEX = H + '/tool_lantern_tex.png'
YC = 0.012                 # срез за задней стенкой (после поворота)
KY = 0.8                   # сжатие корпуса по глубине
K = 0.53                   # масштаб эталона батареи

bpy.ops.wm.read_factory_settings(use_empty=True)
R = build_atlas('tool_lantern', (512, 512), {
    'house': ((0, 0, 256, 256), (705, 520, 790, 800), 1.0),
    'clip': ((256, 0, 512, 256), (820, 110, 900, 270), 1.0),
    'wire': ((0, 256, 256, 384), (800, 349, 850, 360), 1.0),
    'tie': ((256, 256, 512, 384), (705, 520, 790, 800), 0.8),
    'dark': ((0, 384, 256, 512), (705, 520, 790, 800), 0.5),
}, TEX)

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['tool_lantern']; body = bpy.data.objects['Body']
for o in list(bpy.data.objects):
    if o.type == 'EMPTY' and o is not root: bpy.data.objects.remove(o)
parts = tex_mat('lantern_parts', TEX, 0.75, 0.1)

bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)
bm.transform(Euler((math.radians(12), math.radians(16), math.radians(-0.5))).to_matrix().to_4x4())
lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)]); hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
bm.transform(Matrix.Scale(0.18 / (hi.x - lo.x), 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
g = list(bm.verts) + list(bm.edges) + list(bm.faces)
bmesh.ops.bisect_plane(bm, geom=g, dist=1e-5, plane_co=(0, YC, 0), plane_no=(0, 1, 0))
C = lambda f: f.calc_center_median()
# втулка провода на верху: срезать по своей верхней плоскости (выше — обрубок провода)
ZH = max(v.co.z for v in bm.verts if abs(v.co.x) < 0.05 and -0.07 < v.co.y < -0.045)
ZGR = ZH - 0.0012
reg = [f for f in bm.faces if 0.005 < C(f).x < 0.07 and -0.035 < C(f).y < 0.015 and C(f).z > ZH - 0.01]
ed = {e for f in reg for e in f.edges}; vs = {v for e in ed for v in e.verts}
bmesh.ops.bisect_plane(bm, geom=list(vs) + list(ed) + reg, dist=1e-5, plane_co=(0, 0, ZGR), plane_no=(0, 0, 1))
print('ZH', round(ZH, 4))
kill = [f for f in bm.faces if C(f).y > YC or (max(v.co.z for v in f.verts) > ZGR + 0.0003 and 0.005 < C(f).x < 0.07 and -0.035 < C(f).y < 0.015)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
seen = set(); small = []
for f in bm.faces:
    if f in seen: continue
    st = [f]; seen.add(f); comp = []
    while st:
        q = st.pop(); comp.append(q)
        for e in q.edges:
            for h in e.link_faces:
                if h not in seen: seen.add(h); st.append(h)
    if len(comp) < 80: small += comp
print('KILL', len(kill), 'SMALL', len(small)); bmesh.ops.delete(bm, geom=small, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
loops = open_loops(bm)
print('LOOPS', sorted((len(r), round(sum(v.co.y for v in r) / len(r), 3), round(sum(v.co.z for v in r) / len(r), 3)) for r in loops))
back = [r for r in loops if all(abs(v.co.y - YC) < 1e-4 for v in r)]
topc = [r for r in loops if all(abs(v.co.z - ZGR) < 1e-4 for v in r)]
capt = cap_loops(bm, topc, lambda c: Vector((0, 0, 1)))
for f in capt: f.material_index = 1
uv_planar(bm, capt, R, 'dark', 0.05)
loops = [r for r in loops if r not in topc]
other = [r for r in loops if r not in back]
capb = cap_loops(bm, back, lambda c: Vector((0, 1, 0)))
for f in capb: f.material_index = 1
uv_planar(bm, capb, R, 'house', 0.2)
# прочие петли (верх, где был провод): веер из середины
fan = []
for r in other:
    c = sum((v.co for v in r), Vector()) / len(r); cv = bm.verts.new(c)
    for i in range(len(r)):
        f = bm.faces.new((r[i - 1], r[i], cv)); f.material_index = 1; f.normal_update()
        if f.normal.dot(c - Vector((0, -0.05, 0.09))) < 0: f.normal_flip()
        fan.append(f)
uv_planar(bm, fan, R, 'house', 0.2)
for v in bm.verts: v.co.y = YC + (v.co.y - YC) * KY
YB = YC                                                                    # зад корпуса

# --- батарея: эталон ×0,53, по центру на нижней половине зада
BW, BD = 0.225 * K, 0.088 * K
BY = YB + BD / 2 + 0.0005
TZ, TX, TY = 0.1925 * K, 0.082 * K, BY - 0.002 * K
nb = bmesh.new(); nb.loops.layers.uv.new('UVMap')
# провода от клемм в заднюю стенку
for sx in (-1, 1):
    path = catmull([(sx * TX, TY, TZ - 0.003), (sx * TX, TY, TZ + 0.012), (sx * TX * 0.85, TY - 0.006, TZ + 0.026),
                    (sx * TX * 0.75, YB + 0.004, TZ + 0.030), (sx * TX * 0.75, YB - 0.006, TZ + 0.030)], 2)
    s, cp, L, rings = tube(nb, path, 0.0036, 6); wire_uv_tube(nb, s + cp, rings, L, R, 'wire')
# четыре витка: вокруг батареи, концы уходят в бока корпуса
XH = 0.0905
for k in range(4):
    z = 0.026 + 0.012 * k; r = 0.0022
    bx, by = BW / 2 + r + 0.0006, YB + BD + r + 0.0012
    pts = [(-bx - 0.014, YB - 0.006, z), (-bx - 0.012, YB + 0.002, z), (-bx - 0.002, YB + 0.006, z),
           (-bx, by - 0.008, z), (-bx + 0.006, by, z), (bx - 0.006, by, z), (bx, by - 0.008, z),
           (bx + 0.002, YB + 0.006, z), (bx + 0.012, YB + 0.002, z), (bx + 0.014, YB - 0.006, z)]
    path = catmull(pts, 1)
    s, cp, L, rings = tube(nb, path, r, 5); wire_uv_tube(nb, s + cp, rings, L, R, 'tie', wrap=4.0)
# клипса: проставка над батареей, U-пластина
CW = 0.02; Y1 = YB + BD - 0.0115
sp = box(nb, (-CW, YB - 0.004, 0.112), (CW, Y1, 0.172))
inner = box(nb, (-CW, Y1, 0.112), (CW, Y1 + 0.0022, 0.176))
bend = box(nb, (-CW, Y1, 0.1738), (CW, Y1 + 0.0118, 0.1782))
outer = box(nb, (-CW, Y1 + 0.0096, 0.118), (CW, Y1 + 0.0118, 0.176))
uv_planar(nb, sp, R, 'dark', 0.05); uv_planar(nb, inner + bend + outer, R, 'clip', 0.07)
bmesh.ops.recalc_face_normals(nb, faces=nb.faces)
for f in nb.faces: f.material_index = 1
mev = bpy.data.meshes.new('t'); nb.to_mesh(mev); nb.free(); bm.from_mesh(mev); bpy.data.meshes.remove(mev)
bm.to_mesh(body.data); bm.free(); body.data.materials.append(parts)
bat = import_battery(K, (0.0, BY, 0.0), root)
# --- по центру габарита, низ на 0
bpy.context.view_layer.update()
P = [o.matrix_world @ v.co for o in (body, bat) for v in o.data.vertices]
lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
sh = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
body.data.transform(Matrix.Translation(-sh)); bat.location -= sh
print('SIZE', [round(x, 3) for x in hi - lo])
# --- точки: light — центр стекла спереди, strap — в зазоре клипсы
G = [v.co for v in body.data.vertices if v.co.y < lo.y - sh.y + 0.03]
gl = Vector([min(p[i] for p in G) for i in range(3)]); gh = Vector([max(p[i] for p in G) for i in range(3)])
point('light', root, ((gl.x + gh.x) / 2, gl.y, (gl.z + gh.z) / 2))
point('strap', root, (0.0, Y1 + 0.006 - sh.y, 0.15))
finish(OUT)

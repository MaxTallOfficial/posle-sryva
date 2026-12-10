"""Болгарка tool_cutter_1: диск плоскостью вперёд на оси из передней грани редуктора, кожух на нижней половине,
батарея — эталон bat_lead без ремешка, отдельные узлы disc и battery.

Что было не так (2026-12-10, сразу после Tripo и finish.py; fix_ru записи):
- редуктор Tripo повёрнут на ~30° вокруг вертикали, диск сидит справа от него и слит с ним в одну сетку, ось диска
  выходит из правой грани редуктора — по записи ось из передней грани, диск плоскостью вперёд перед редуктором;
- кожух слит с диском и мотором; диск не отдельный узел — крутить нечем;
- батарея Tripo — своя коробка (0,205 × 0,145 м, скошенные углы), не эталон bat_lead; хомут только на трубе, к
  батарее не крепится; батарея не отдельный узел.
Замеры (finish-модель, начало — grip_r на трубе, 24,75 см над низом): верх крышки батареи z −0,105, труба x ±0,034,
мотор x −0,059…0,053, y −0,060…0,045, верх кольца мотора z 0,155, редуктор и диск выше, кожух спускается до z 0,10
перед мотором и справа; провода — дуги |x| 0,037…0,088 от клемм до трубы над хомутом (z −0,10…−0,05).
Что сделано:
- сетка разрезана плоскостями z −0,101 (крышка батареи) и z 0,157 (верх кольца мотора); снято всё ниже (батарея),
  всё выше (редуктор, диск, кожух), низ кожуха перед мотором, провода с клеммами; срезы закрыты плоскими гранями;
- редуктор заново: коробка 8 × 9,2 × 10,5 см с фаской ровно по осям инструмента, бобышка сверху, 4 болта спереди;
- ось Ø16 мм из передней грани редуктора вперёд, на ней диск Ø15 см (центр 47 см над низом, плоскостью вперёд,
  в 2,2 см перед редуктором), шайба и шестигранная гайка — узел disc, начало на оси в плоскости диска, крутится
  вокруг своей Y;
- кожух — жестяная дуга r 8,8 см на нижней половине диска: передняя стенка-полумесяц, обод и задняя кромка
  (1,5 см от диска), верхняя половина диска голая;
- батарея — модель эталона bat_lead_low (bat_lead без ремешка, клеммами вверх) ×0,85: 0,19 × 0,075 × 0,164 м,
  узел battery, начало — низ по центру; под трубой по центру;
- два провода трубками от клемм эталона в трубу над хомутом, на входе — втулки-сальники (закрывают место старых проводов); две стальные полосы от хомута вниз по переду и заду
  батареи — хомут держит батарею (мелочь, поправлена здесь);
- текстуры новых деталей — вырезки из concept.png: диск, кожух, грань редуктора, гайка, труба, провод
  (атлас tool_cutter_1_tex.png); батарея — запечённая с эталона.
Точки: grip_r — труба (начало), grip_l — середина боковой ручки, stow — как в finish.json; disc и battery — сами узлы.
brun.sh tool_cutter_1_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import *

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
TEX = H + '/tool_cutter_1_tex.png'
ZB, ZG = -0.101, 0.157                 # крышка батареи, верх кольца мотора
BOT = -0.2475                          # низ батареи
CX, CY = -0.003, -0.008                # ось мотора
K = 0.85                               # масштаб эталона батареи
YG0, YG1 = -0.066, 0.026               # редуктор спереди-сзади
DC = Vector((CX, -0.088, 0.2225))      # центр диска
RD, RG = 0.075, 0.088                  # радиус диска, кожуха

bpy.ops.wm.read_factory_settings(use_empty=True)
R = build_atlas('tool_cutter_1', (1024, 512), {
    'disc': ((0, 0, 512, 512), (617, 20, 890, 340), 1.0),
    'guard': ((512, 0, 768, 256), (625, 215, 890, 345), 1.0),
    'gear': ((768, 0, 1024, 256), (568, 160, 591, 255), 1.0),
    'nut': ((512, 256, 640, 384), (745, 155, 810, 212), 1.0),
    'pipe': ((640, 256, 768, 512), (570, 680, 615, 790), 1.0),
    'wire': ((768, 256, 1024, 384), (497, 795, 515, 808), 1.0),
    'cap': ((768, 384, 896, 512), (570, 680, 615, 790), 0.55),
    'clamp': ((896, 384, 1024, 512), (600, 812, 680, 868), 1.0),
}, TEX)

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['tool_cutter_1']; body = bpy.data.objects['Body']; orig = body.data.materials[0]
parts = tex_mat('cutter_parts', TEX, 0.75, 0.1)

bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
for z in (ZB, ZG):
    g = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=g, dist=1e-5, plane_co=(0, 0, z), plane_no=(0, 0, 1))
C = lambda f: f.calc_center_median()
kill = set()
for f in bm.faces:
    c = C(f)
    if c.z < ZB: kill.add(f)                                                          # батарея
    elif c.z > ZG and c.x > -0.075: kill.add(f)                                       # редуктор, диск, кожух
    elif 0.09 < c.z < ZG and c.x > -0.06 and (c.x > 0.056 or c.y < -0.063): kill.add(f)   # низ кожуха
    elif ZB < c.z < -0.035 and abs(c.x) > 0.045: kill.add(f)                          # провода, клеммы
    elif ZB < c.z < -0.035 and any(abs(v.co.x) > 0.046 for v in f.verts): kill.add(f)  # иглы от проводов к хомуту
# провода: дорастить по связности до места входа в трубу
for _ in range(6):
    add = {g for f in kill for e in f.edges for g in e.link_faces if g not in kill
           and ZB < C(g).z < -0.035 and abs(C(g).x) > 0.036 and not (abs(C(g).x) < 0.05 and C(g).z < -0.058)}
    if not add: break
    kill |= add
print('KILL', len(kill))
bmesh.ops.delete(bm, geom=list(kill), context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# мелкие оторванные острова (остатки проводов, кожуха)
seen = set(); small = []
for f in bm.faces:
    if f in seen: continue
    st = [f]; seen.add(f); comp = []
    while st:
        g = st.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h not in seen: seen.add(h); st.append(h)
    if len(comp) < 60: small += comp
print('SMALL', len(small)); bmesh.ops.delete(bm, geom=small, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

loops = open_loops(bm)
print('LOOPS', sorted((len(r), round(sum(v.co.z for v in r) / len(r), 3)) for r in loops))
# места, где провода входили в трубу: веер из середины петли (без игл от плоской грани), там же конец нового провода
ENTRY = {}
for r in list(loops):
    c = sum((v.co for v in r), Vector()) / len(r)
    if ZB + 0.005 < c.z < ZG - 0.005 and abs(c.x) > 0.02 and len(r) > 6:
        print('ENTRY', [round(x, 4) for x in c], [(round(min(v.co[i] for v in r), 3), round(max(v.co[i] for v in r), 3)) for i in range(3)])
        cv = bm.verts.new(c); fan = [bm.faces.new((r[i - 1], r[i], cv)) for i in range(len(r))]
        for f in fan:
            f.material_index = 1; f.normal_update()
            if f.normal.dot(Vector((c.x - CX, c.y - CY, 0))) < 0: f.normal_flip()
        uv_planar(bm, fan, R, 'cap', 0.12); loops.remove(r); ENTRY[1 if c.x > 0 else -1] = c
loops = open_loops(bm)
def want(c):
    if abs(c.z - ZB) < 0.002: return Vector((0, 0, -1))
    if abs(c.z - ZG) < 0.002: return Vector((0, 0, 1))
    return Vector((c.x - CX, c.y - CY, 0))
caps = cap_loops(bm, loops, want)
for f in caps: f.material_index = 1
uv_planar(bm, caps, R, 'cap', 0.12)

# --- новые детали корпуса
nb = bmesh.new(); nb.loops.layers.uv.new('UVMap')
gb = cbox(nb, (CX - 0.040, YG0, ZG - 0.003), (CX + 0.040, YG1, 0.262), 0.006)
def gear_uv(co, f):
    n = f.normal
    if abs(n.z) > 0.7: return ((co.x - CX + 0.04) / 0.08, (co.y - YG0) / (YG1 - YG0))
    if abs(n.y) >= abs(n.x): return ((co.x - CX + 0.04) / 0.08, (0.262 - co.z) / 0.108)
    return ((co.y - YG0) / (YG1 - YG0), (0.262 - co.z) / 0.108)
for f in gb: f.normal_update()
uv_fn(nb, gb, R, 'gear', gear_uv)
s, cp, L, _ = cyl(nb, (CX, (YG0 + YG1) / 2, 0.262), (CX, (YG0 + YG1) / 2, 0.270), 0.014, 10)
uv_planar(nb, s + cp, R, 'nut', 0.03, origin=(CX, (YG0 + YG1) / 2, 0.262), tile=False)
for bx in (-0.028, 0.028):                                                                # болты на передней грани
    for bz in (0.172, 0.248):
        s, cp, L, _ = cyl(nb, (CX + bx, YG0 + 0.002, bz), (CX + bx, YG0 - 0.004, bz), 0.0055, 6)
        uv_planar(nb, s + cp, R, 'nut', 0.014, origin=(CX + bx, YG0, bz), tile=False)
# кожух: передняя стенка-полумесяц, обод, задняя кромка
YF0, YF1 = DC.y - 0.0165, DC.y - 0.0150
YB0, YB1 = DC.y + 0.0150, DC.y + 0.0165
gd = []
gd += arc_band(nb, DC, 0.030, RG + 0.0012, YF0, YF1, math.pi, 2 * math.pi, 24)
gd += arc_band(nb, DC, RG, RG + 0.0015, YF0, YB1, math.pi - 0.06, 2 * math.pi + 0.06, 24)
gd += arc_band(nb, DC, 0.062, RG + 0.0012, YB0, YB1, math.pi, 2 * math.pi, 24)
def guard_uv(co, f):
    d = co - DC; r = math.hypot(d.x, d.z)
    if abs(f.normal.y) > 0.7: return (0.5 + d.x / (2 * RG), -d.z / RG)                   # стенки: проекция спереди
    ang = math.atan2(d.z, d.x) % (2 * math.pi)
    return (0.15 + 0.7 * (ang - math.pi) / math.pi, 0.4 + 0.2 * (co.y - YF0) / (YB1 - YF0))   # обод: полоса посередине вырезки
for f in gd: f.normal_update()
uv_fn(nb, gd, R, 'guard', guard_uv)
# стальные полосы хомута вниз по переду и заду батареи
by = 0.088 * K / 2 + 0.0012
st = box(nb, (-0.011, -by - 0.002, BOT + 0.11), (0.011, -by, -0.066)) + box(nb, (-0.011, by, BOT + 0.11), (0.011, by + 0.002, -0.066))
uv_planar(nb, st, R, 'clamp', 0.05)
# провода от клемм эталона в трубу над хомутом
tz = BOT + 0.1925 * K; tx = 0.082 * K; ty = -0.002 * K
wires = []
for sx in (-1, 1):
    e = ENTRY.get(sx, Vector((sx * 0.038, ty, -0.06))); ein = Vector((e.x * 0.6, e.y * 0.6, e.z))
    path = catmull([(sx * tx, ty, tz - 0.004), (sx * tx, ty, tz + 0.012), (sx * (tx - 0.006), (ty + e.y) / 2, e.z + 0.006),
                    (e.x + sx * 0.010, e.y, e.z + 0.001), ein], 4)
    g0 = Vector((e.x * 0.85, e.y * 0.85, e.z)); g1 = Vector((e.x + sx * 0.008, e.y, e.z))     # втулка-сальник на входе
    gs, gc, gL, _ = cyl(nb, g0, g1, 0.0125, 8, 0.0095); uv_planar(nb, gs + gc, R, 'clamp', 0.05)
    s, cp, L, rings = tube(nb, path, 0.0048, 6)
    wire_uv_tube(nb, s + cp, rings, L, R, 'wire')
    wires += s + cp
bmesh.ops.recalc_face_normals(nb, faces=nb.faces)
for f in nb.faces: f.material_index = 1
mev = bpy.data.meshes.new('t'); nb.to_mesh(mev); nb.free(); bm.from_mesh(mev); bpy.data.meshes.remove(mev)
bm.to_mesh(body.data); bm.free(); body.data.materials.append(parts)

# --- диск: узел disc на оси (ось вдоль Y)
db = bmesh.new(); db.loops.layers.uv.new('UVMap')
s, cp, L, _ = cyl(db, DC + Vector((0, -0.002, 0)), DC + Vector((0, 0.002, 0)), RD, 40)
def disc_uv(co, f):
    d = co - DC
    if abs(f.normal.y) > 0.7: return (0.5 + d.x / (2 * RD), 0.5 - abs(d.z) / (2 * RD))   # верхняя половина вырезки
    ang = math.atan2(d.z, d.x); return (0.5 + 0.4 * math.cos(ang), 0.1)               # кромка — край диска
for f in s + cp: f.normal_update()
uv_fn(db, s + cp, R, 'disc', disc_uv)
ax = []
for (y0, y1, r, n) in ((YG0 + 0.004, DC.y + 0.002, 0.008, 10), (DC.y - 0.002, DC.y - 0.0045, 0.019, 12), (DC.y - 0.0045, DC.y - 0.0125, 0.012, 6)):
    s, cp, L, _ = cyl(db, (DC.x, y0, DC.z), (DC.x, y1, DC.z), r, n); ax += s + cp
uv_planar(db, ax, R, 'nut', 0.04, origin=DC, tile=False)
bmesh.ops.recalc_face_normals(db, faces=db.faces)
disc = to_object(db, 'disc', [parts], root, DC)

# --- батарея: эталон, низ по центру под трубой
bat = import_battery(K, (0.0, 0.0, BOT), root)

# --- точки
P = [body.matrix_world @ v.co for v in body.data.vertices if v.co.x < -0.095 and 0.05 < v.co.z < ZG]
lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
point('grip_l', root, ((lo.x - 0.075) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2))
print('HANDLE', [round(x, 3) for x in lo], [round(x, 3) for x in hi])
finish(OUT)

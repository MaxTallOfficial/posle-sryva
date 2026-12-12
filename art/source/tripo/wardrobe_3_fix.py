"""Гардероб, ур. 3 (wardrobe_3): створки door_l / door_r (серый шкафчик), door_l2 / door_r2 (синий), вешалки с одеждой
и ботинки перенесены из wardrobe_2 (fix_ru), манекен и лампа — узлы; точки use, mirror, rail, rack_1, rack_2, bubble.

Что было (2026-12-11, после finish.py): одна сетка; на штанге пять пустых вешалок, ботинок нет, а по записи одежда
(куртка, брюки, плащ, свитер) и ботинки остаются с уровня 2.
Замеры (лучи спереди по finish-модели):
- серый: лицо y = −0,205 у x = −0,865 (низ), поворот 5,5°, верх наклонён вперёд 2,3°; левая створка x −0,865…−0,61,
  z 0,26…1,30; правая: ось петли (−0,28; −0,18), угол свободной кромки (−0,46; −0,41), z 0,285…1,295, ширина 0,29;
- синий: лицо y = −0,164 у x = −0,245, поворот 1,4°, наклон 2,3°; створки x −0,245…0,0…0,225, z 0,26…1,31;
- штанга: ось z 1,293, y ≈ −0,165, свободна x 0,44…0,98; пустые вешалки x 0,445…0,975, низ 1,03;
- лампа x −0,23…−0,06, z 1,43…1,70 под балкой; манекен x 1,14…1,46, подставка (плита) до z 0,215.
Что сделано:
- створки — как в wardrobe_1/2 (полость, закрытая геометрия + поворот узла, ось петли без пересечений хода);
- пустые вешалки сняты (крючки на штанге остались); из finish-модели wardrobe_2 взяты вешалки с одеждой (рез под
  штангой) и ботинки (рез над полом), текстура wardrobe_2 вторым материалом (1024²); вешалки сжаты вдоль штанги ×0,6
  (штанга уровня 3 короче: 0,54 м против 0,88), высота и глубина вещей как на уровне 2; узел hangers — начало на оси
  штанги; ботинки — неподвижный узел boots на полу под штангой, место подобрано без пересечения с одеждой;
- манекен отрезан над плитой подставки — узел mannequin, начало на оси стойки; лампа отрезана под балкой — узел lamp,
  начало вверху (точка подвеса).
Точки: use — 0,6 м перед шкафчиками; mirror — на внутренней стороне door_r; rail — ось штанги; rack_1/rack_2 — по
контурам стволов на щите; bubble — над навесом. Точки door_l/door_r/mannequin — начала одноимённых узлов.
brun.sh wardrobe_3_fix.py IN.glb OUT.glb WARDROBE_2.glb  (wardrobe_2 — после finish.py или после wardrobe_2_fix.py)
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, UVSource, cut, cap, check_open, set_body, node, take
from fix_kit import point, finish
from wardrobe_kit import (purge_openings, Frame, door_closed, door_ajar, door_pair, hangers, door_node, mirror_point, settle_door, trim_body,
                          ring_center, bbox, decimate_to, scale_height, swing_hits, _bvh_body)

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT, W2 = a[0], a[1], a[2]
root, body, bm = load(SRC, 'wardrobe_3'); mat = body.data.materials[0]; src = UVSource(bm)
DARK = (-0.52, 0.21, 0.9)
FRONT = 0.07                                   # лицо створок Tripo уходит за 1,5 см — берём слой 7 см

# ---------------------------------------------------------------- створки
F = Frame((-0.865, -0.205, 0), 5.5, -2.3)
Z0, Z1 = 0.26, 1.30
DL = door_closed(bm, F, 0.0, 0.256, Z0, Z1, src, (-0.75, -0.24, 0.9), DARK, depth=0.38, front=0.045, purge=True)
ZA0, ZA1 = 0.285, 1.295
DR, pivR, angR, WR = door_ajar(bm, F, (-0.28, -0.18), (-0.46, -0.41), ZA0, ZA1, src, 'r',
                              edge=0.256 + 0.006)   # свободная кромка закрытой — в 6 мм от левой створки
FB = Frame((-0.245, -0.164, 0), 1.4, -2.3)
ZB0, ZB1 = 0.26, 1.31
DL2, DR2 = door_pair(bm, FB, 0.01, 0.245, 0.47, ZB0, ZB1, src, (0.0, -0.18, 0.9), DARK, depth=0.38, front=FRONT, purge=True)

# ---------------------------------------------------------------- пустые вешалки — долой
E = hangers(bm, (0.43, 0.995, -0.6, 0.3, 0.9), 1.262, name='empty'); E.free()

# ---------------------------------------------------------------- лампа и манекен
inl = lambda c: -0.26 < c.x < -0.03 and -0.6 < c.y < 0.4
ZL = 1.70
cut(bm, (0, 0, ZL), (0, 0, 1), lambda c: inl(c) and abs(c.z - ZL) < 0.06)
LP = take(bm, lambda c, f: inl(c) and 1.40 < c.z < ZL); pivL = ring_center(LP, ZL); cap(LP, name='lamp'); cap(bm, name='lamp-hole')
print('LAMP', len(LP.faces), [round(x, 3) for x in pivL])
inm = lambda c: 1.13 < c.x < 1.47 and -0.5 < c.y < 0.5
ZM = 0.215
cut(bm, (0, 0, ZM), (0, 0, 1), lambda c: inm(c) and abs(c.z - ZM) < 0.06)
MN = take(bm, lambda c, f: inm(c) and c.z > ZM); pivM = ring_center(MN, ZM)
# огрызок шеи (полая трубка над плечами) — долой: рез по линии плеч, крышка — пологий купол
ZN = 1.232
cut(MN, (0, 0, ZN), (0, 0, 1), lambda c: c.z > ZN - 0.05); take(MN, lambda c, f: c.z > ZN).free()
cap(MN, name='mannequin')
neck = [f for f in MN.faces if all(abs(v.co.z - ZN) < 1e-4 for v in f.verts) and f.calc_area() > 0.002]
for f in bmesh.ops.poke(MN, faces=neck)['verts']: f.co.z += 0.012
cap(bm, name='mann-hole')
print('MANNEQUIN', len(MN.faces), [round(x, 3) for x in pivM])

cap(bm, name='body'); purge_openings(bm); check_open('body', bm)
RAIL3 = Vector((0.71, -0.165, 1.293))

# ---------------------------------------------------------------- перенос из wardrobe_2
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=W2)                      # finish-модель wardrobe_2 или уже исправленная (узел hangers)
new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
w2 = [o for o in new if o.type == 'MESH' and o.name.startswith('Body')][0]
h2 = [o for o in new if o.type == 'MESH' and o.name.startswith('hangers')]
mat2 = w2.data.materials[0]; mat2.name = 'wardrobe_2_clothes'
img2 = [n for n in mat2.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
img2.scale(1024, 1024); img2.pack()


def world_bm(o):
    B = bmesh.new(); B.from_mesh(o.data); B.transform(o.matrix_world)
    bmesh.ops.remove_doubles(B, verts=B.verts, dist=1e-5); return B


b2 = world_bm(w2)
if h2:
    H = world_bm(h2[0]); print('HANGERS из узла wardrobe_2', len(H.faces))
else:
    inb = lambda c: 0.36 < c.z < 1.255 and -0.4 < c.y < 0.5
    cut(b2, (0.425, 0, 0), (1, 0, 0), lambda c: inb(c) and abs(c.x - 0.425) < 0.05)
    H = hangers(b2, (0.425, 1.30, -0.4, 0.5, 0.36), 1.255)
# ботинки на ур. 2: x 0.86…1.22, y −0.12…0.30, пол ~0.09 — режем чуть выше пола, чтобы не утащить доски
inbt = lambda c: 0.84 < c.x < 1.24 and -0.15 < c.y < 0.33
cut(b2, (0, 0, 0.112), (0, 0, 1), lambda c: inbt(c) and c.z < 0.16)
BT = take(b2, lambda c, f: inbt(c) and 0.112 < c.z < 0.36 and all(inbt(v.co) for v in f.verts)); b2.free()
# в рез попадают и бугры досок пола — оставляем только крупные куски (два ботинка)
BT.faces.ensure_lookup_table(); seen = set(); isl = []
for f in BT.faces:
    if f.index in seen: continue
    st, cur = [f], []
    seen.add(f.index)
    while st:
        g = st.pop(); cur.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    isl.append(cur)
isl.sort(key=len, reverse=True); print('BOOTS islands', [len(i) for i in isl][:8])
keep = {f.index for i in isl if len(i) >= 0.2 * len(isl[0]) for f in i}
bmesh.ops.delete(BT, geom=[f for f in BT.faces if f.index not in keep], context='FACES')
bmesh.ops.delete(BT, geom=[v for v in BT.verts if not v.link_faces], context='VERTS')
cap(BT, name='boots')
for o in new: bpy.data.objects.remove(o)
RAIL2 = Vector((0.86, 0.095, 1.30))
lo, hi = bbox(H); cx = (lo.x + hi.x) / 2; K = 0.6
for v in H.verts:
    v.co.x = cx + (v.co.x - cx) * K
bmesh.ops.translate(H, vec=Vector((RAIL3.x - cx, RAIL3.y - RAIL2.y, RAIL3.z - RAIL2.z)), verts=H.verts)
lo, hi = bbox(H); print('HANGERS w3', [round(x, 3) for x in lo], [round(x, 3) for x in hi])

# ботинки: пол уровня 3 — луч вниз; место — без пересечения с одеждой и корпусом
set_body(body, bm)
bv = BVHTree.FromPolygons([body.matrix_world @ v.co for v in body.data.vertices], [p.vertices[:] for p in body.data.polygons])
hv = BVHTree.FromBMesh(H)
blo, bhi = bbox(BT); bc = Vector(((blo.x + bhi.x) / 2, (blo.y + bhi.y) / 2, blo.z))
dy_rel = bc.y - RAIL2.y
best, bn = None, None
for x in (0.62, 0.58, 0.66, 0.55, 0.70, 0.52, 0.74, 0.50, 0.78):
    for dy in (0.0, -0.04, -0.08, -0.12, 0.04):
        tgt = Vector((x, RAIL3.y + dy_rel + dy, 0))
        h = bv.ray_cast(Vector((tgt.x, tgt.y, 1.0)), Vector((0, 0, -1)))
        if h[0] is None or h[0].z > 0.3: continue
        T = bmesh.new(); tmp = bpy.data.meshes.new('t'); BT.to_mesh(tmp); T.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        bmesh.ops.translate(T, vec=Vector((tgt.x - bc.x, tgt.y - bc.y, h[0].z - bc.z + 0.03)), verts=T.verts)
        t = BVHTree.FromBMesh(T); n1 = len(t.overlap(hv)); n2 = len(t.overlap(bv)); T.free()
        print('  boots try', round(x, 2), round(tgt.y, 3), 'floor', round(h[0].z, 3), 'hit clothes', n1, 'body', n2)
        sc = n1 + 1000 * n2                                   # корпус — нельзя; полы плаща над ботинками — как на ур. 2
        if bn is None or sc < bn: best, bn = (tgt, h[0].z), sc
        if sc == 0: break
    if bn == 0: break
if best is None: raise SystemExit('ботинкам нет места')
bmesh.ops.translate(BT, vec=Vector((best[0].x - bc.x, best[0].y - bc.y, best[1] - bc.z)), verts=BT.verts)
print('BOOTS at', [round(x, 3) for x in best[0]], 'floor', round(best[1], 3))

# ---------------------------------------------------------------- узлы
oL = door_node(DL, 'door_l', F.wld((0.0, 0, Z0)), mat, root)
oR = door_node(DR, 'door_r', pivR, mat, root, angR)
oL2 = door_node(DL2, 'door_l2', FB.wld((0.01, 0, ZB0)), mat, root)
oR2 = door_node(DR2, 'door_r2', FB.wld((0.47, 0, ZB0)), mat, root)
node(H, 'hangers', [mat2], root, RAIL3); print('PIVOT hangers', list(RAIL3))
blo, bhi = bbox(BT); node(BT, 'boots', [mat2], root, ((blo.x + bhi.x) / 2, (blo.y + bhi.y) / 2, blo.z))
node(MN, 'mannequin', [mat], root, pivM); node(LP, 'lamp', [mat], root, pivL)
settle_door(body, oL, -1, F, -1); settle_door(body, oR, 1, F, 1)
settle_door(body, oL2, -1, FB, -1); settle_door(body, oR2, 1, FB, 1)

point('use', root, (-0.32, -0.80, 0))
mirror_point(oR, F, 'r', WR, ZA1 - ZA0)
point('rail', root, RAIL3)
point('rack_1', root, (-1.23, -0.26, 0.76)); point('rack_2', root, (-1.11, -0.26, 0.76))
point('bubble', root, (0, 0.0, 2.035 + 0.3))
scale_height(root, 2.4)                       # высота по записи 2,4 м (было 2,035), ширина и глубина как есть
for d in (oL, oR, oL2, oR2):
    print('SWING after height', d.name, swing_hits(_bvh_body(body), d, -1 if d.name.startswith('door_l') else 1, angles=range(5, 101, 5)) or 'чисто')
decimate_to(bpy.data.objects['hangers'], 1300); decimate_to(bpy.data.objects['boots'], 500)
trim_body(body)                               # остаток бюджета 15000 — корпусу
oR.rotation_euler = (0, 0, 0)  # в файле дверцы закрыты, открывает игра (close_default.py)
finish(OUT)

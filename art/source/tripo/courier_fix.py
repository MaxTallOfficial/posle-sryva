"""Робот-курьер (courier): подвижные узлы Wheel_FL/FR/RL/RR, Arm_L/Arm_R, Lid; руки висят прямо вниз с зазором; крышка
на петле по левой кромке приподнята правой кромкой; решётка на спине.

Что было не так (2026-12-10, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- сетка цельная (одна замкнутая оболочка, дыр нет), ни колёса, ни руки, ни крышка не отделены — анимировать нечем;
- руки на круглых плечах в боковых гранях, но обе висят наискосок вперёд (кисти у передней кромки), у левой медные
  пластины смотрят вперёд, а не внутрь (у правой — внутрь, как в записи); зазор пластин до корпуса ~1 см (по записи 5 см);
- крышка поднята задней кромкой (по записи — на петле по левой кромке, правая кромка поднята на 0,1 м);
- колёса вросли верхом в бампер (сверху у шины нет поверхности — при вращении был бы виден срез);
- решётки на спине нет (в записи: «one dark grille in the middle of the back»).
Что сделано:
- правая рука отрезана от корпуса плоскостью x = 0,408 (кольцо-гнездо плеча остаётся на корпусе); звено ниже диска
  плеча сдвинуто назад плавно по высоте — пластины (не поворачиваясь) висят прямо под плечом; рука отодвинута наружу на 2,5 см (зазор пластин ~3,5 см); между
  гнездом и диском плеча — ось-втулка; левая рука Tripo удалена, вместо неё — зеркальная копия правой (пластины
  смотрят внутрь), плечо — в гнезде левой руки Tripo;
- колёса Tripo срезаны ниже бампера (z < 0,205) и построены заново цилиндрами с фаской по замерам старых;
  резина шины — один тон с низа старой шины, бок — тон старой ступицы, на внешнем боку выпуклый диск ступицы;
- крышка отрезана плоскостью под её нижней гранью; узел Lid — начало на оси петли (левая кромка, у шарниров), локальная
  ось Y узла идёт вдоль петли; поворот вокруг локальной Y на −8,7° поднимает правую кромку на 0,1 м (так и выгружено);
- от левой руки Tripo на корпусе остались срез гнезда (закрашен графитом) и медь у переднего угла (перекрашена в
  пластик боковины);
- решётка на спине: графитовая рамка, чёрное поле, шесть графитовых планок (цвета — с бампера и экрана атласа).
Сетка упрощена до 10000 треугольников внутри скрипта (tools8a_kit.decimate_to).
Подвижные узлы: Wheel_* — ось X, Arm_* — ось X через центр плеча, Lid — локальная ось Y.
brun.sh courier_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import *
from fix_kit import tube, cbox, finish
from tools8a_kit import decimate_to

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'courier'); mat = body.data.materials[0]
src = UVSource(bm)
inbox = lambda c, x0, x1, y0, y1, z0, z1: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1

# ---------------------------------------------------------------- руки
XR, XL = 0.408, -0.384
cut(bm, (XR, 0, 0), (1, 0, 0), lambda c: inbox(c, 0.3, 0.6, -0.27, 0.04, 0.9, 1.22))
cut(bm, (XL, 0, 0), (1, 0, 0), lambda c: inbox(c, -0.6, -0.3, -0.46, -0.03, 0.775, 1.22))   # левая рука Tripo касается корпуса у локтя — режем по всей высоте
XP = -0.366       # пластины левой руки Tripo упираются в передний угол корпуса — отрезаем их по зазору
cut(bm, (XP, 0, 0), (1, 0, 0), lambda c: inbox(c, -0.6, -0.3, -0.46, -0.2, 0.45, 0.775))
bar = lambda e: any(on_plane((x, 0, 0), (1, 0, 0))(e) for x in (XR, XL, XP))
armR_i = flood(bm, (0.49, -0.26, 0.62), bar); print('ARM faces R', len(armR_i), 'of', len(bm.faces))
assert len(armR_i) < 2500, 'правая рука не отделилась'
armR = take(bm, lambda c, f: f.index in armR_i)
armL_i = flood(bm, (-0.47, -0.33, 0.62), bar); print('ARM faces L', len(armL_i), 'of', len(bm.faces))
assert len(armL_i) < 2500, 'левая рука не отделилась'
take(bm, lambda c, f: f.index in armL_i).free()        # левая рука Tripo — вместо неё зеркальная правая
cap(armR, name='armR')
V = [v.co for v in armR.verts]
sh = [p for p in V if p.z > 0.95 and p.x > 0.46]
SR = Vector((XR, (min(p.y for p in sh) + max(p.y for p in sh)) / 2, (min(p.z for p in sh) + max(p.z for p in sh)) / 2))
pl = [p for p in V if p.z < 0.75]; PC = Vector((0, (min(p.y for p in pl) + max(p.y for p in pl)) / 2, (min(p.z for p in pl) + max(p.z for p in pl)) / 2))
# рука висит прямо: звено ниже диска плеча сдвигаем по y, пластины целиком встают под плечо (не поворачиваются)
ZD, ZP = SR.z - 0.08, 0.74
DY = SR.y - PC.y
for v in armR.verts:
    w = min(max((ZD - v.co.z) / (ZD - ZP), 0.0), 1.0); v.co.y += DY * (w * w * (3 - 2 * w))
print('SHOULDER R', [round(x, 3) for x in SR], 'plates', [round(x, 3) for x in PC], 'shift', round(DY, 3))
OUTW = 0.025
bmesh.ops.translate(armR, vec=Vector((OUTW, 0, 0)), verts=armR.verts)
# ось-втулка от гнезда до диска плеча
uvl = armR.loops.layers.uv.active
side, capf, L, rings = tube(armR, [Vector((XR - 0.02, SR.y, SR.z)), Vector((XR + OUTW + 0.01, SR.y, SR.z))], 0.05, 16)
uvg = src.at((0.49, SR.y, SR.z - 0.075))
for f in side + capf:
    for l in f.loops: l[uvl].uv = uvg
bmesh.ops.triangulate(armR, faces=capf)
# левая — зеркальная копия; плечо в гнезде левой руки Tripo (y −0,19), корпус слева на 5 мм шире
armL = armR.copy(); mirror(armL, (0, 0, 0), 0)
SL = Vector((-(XR + OUTW + 0.007), -0.19, SR.z))
bmesh.ops.translate(armL, vec=Vector((-0.007, SL.y - SR.y, 0)), verts=armL.verts)

# ---------------------------------------------------------------- колёса
ZW = 0.205
wheels = {}
for nm, sx, sy in (('Wheel_FL', -1, -1), ('Wheel_FR', 1, -1), ('Wheel_RL', -1, 1), ('Wheel_RR', 1, 1)):
    P = [v.co.copy() for v in bm.verts if v.co.z < ZW - 0.01 and sx * v.co.x > 0.15 and sy * v.co.y > 0.1]
    lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
    r = (hi.y - lo.y) / 2; C = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + r))
    wheels[nm] = (C, r, lo.x, hi.x); print('WHEEL', nm, [round(x, 3) for x in C], 'r', round(r, 3), 'x', round(lo.x, 3), round(hi.x, 3))
    box = (lambda lo_, hi_: (lambda c: inbox(c, lo_.x - 0.02, hi_.x + 0.02, lo_.y - 0.03, hi_.y + 0.03, -1, 0.26)))(lo, hi)
    cut(bm, (0, 0, ZW), (0, 0, 1), box)
    take(bm, (lambda b: (lambda c, f: b(c) and c.z < ZW))(box)).free()

# ---------------------------------------------------------------- крышка
K = 0.157; ZT0 = 1.635                                   # верх крышки: z = 1,635 + 0,157·y
PL0 = Vector((0, 0, ZT0 - 0.066)); PLN = Vector((0, -K, 1)).normalized()
lidreg = lambda c: inbox(c, -0.5, 0.5, -0.5, 0.5, 1.4, 2.0)
above = lambda c: (c - PL0).dot(PLN) > 0
cut(bm, (0.355, 0, 0), (1, 0, 0), lambda c: lidreg(c) and (c - PL0).dot(PLN) > -0.03)
cut(bm, (-0.358, 0, 0), (1, 0, 0), lambda c: lidreg(c) and (c - PL0).dot(PLN) > -0.03)
cut(bm, PL0, PLN, lambda c: lidreg(c) and -0.36 < c.x < 0.357)
lid = take(bm, lambda c, f: lidreg(c) and -0.358 < c.x < 0.355 and above(c))
print('LID faces', len(lid.faces))
cap(lid, name='lid')
lv = [v.co for v in lid.verts]
HX = min(p.x for p in lv) + 0.025                       # ось петли — по центру шарниров у левой кромки
HP = Vector((HX, 0, ZT0 + 0.005)); HD = Vector((0, 1, K)).normalized()
xr = max(p.x for p in lv); OPEN = math.asin(0.1 / (xr - HX))
print('LID hinge', [round(x, 3) for x in HP], 'right edge', round(xr, 3), 'open', round(math.degrees(OPEN), 1))

# ---------------------------------------------------------------- решётка на спине
from mathutils.bvhtree import BVHTree
tree = BVHTree.FromBMesh(bm)
yb = tree.ray_cast(Vector((0, 2, 0.95)), Vector((0, -1, 0)))[0].y
print('BACK y', round(yb, 3))
uvl = bm.loops.layers.uv.active
UG = src.at((0.0, -0.47, 0.30)); UK = src.at((0.0, -0.45, 1.30))
def paint(F, uv):
    for f in F:
        for l in f.loops: l[uvl].uv = uv
paint(cbox(bm, (-0.18, yb - 0.03, 0.73), (0.18, yb + 0.022, 1.17), 0.012), UG)
paint(cbox(bm, (-0.15, yb, 0.76), (0.15, yb + 0.03, 1.14), 0.004), UK)
for i in range(6):
    z = 0.79 + i * 0.064; paint(cbox(bm, (-0.15, yb + 0.02, z - 0.016), (0.15, yb + 0.046, z + 0.016), 0.006), UG)

# ---------------------------------------------------------------- заплаты корпуса, узлы
capped = cap(bm, name='body'); check_open('body', bm)
uvl = bm.loops.layers.uv.active
UR = src.at((-0.45, -0.19, SR.z - 0.095))           # графит гнезда плеча
for f in capped:
    c = f.calc_center_median()
    if c.x < XL + 0.01 and c.z > 0.775:
        for l in f.loops: l[uvl].uv = UR
# медь пластин левой руки Tripo осталась на переднем углу корпуса — перекрашиваем в пластик боковины
img = [n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
import numpy as np
IW, IH = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(IH, IW, 4)
UB = src.at((-0.375, -0.31, 0.43)); nrc = 0
for f in bm.faces:
    c = f.calc_center_median()
    if not (c.x < -0.28 and c.y < -0.26 and 0.44 < c.z < 0.78): continue
    u = f.loops[0][uvl].uv; r_, g_, b_ = px[min(int(u[1] % 1 * IH), IH - 1), min(int(u[0] % 1 * IW), IW - 1), :3]
    if r_ - b_ > 0.18 and r_ > g_ + 0.08:
        for l in f.loops: l[uvl].uv = UB
        nrc += 1
print('RECOLOR copper faces', nrc)
set_body(body, bm)
for nm, (C, r, x0, x1) in wheels.items():
    W = bmesh.new(); W.loops.layers.uv.new('UVMap'); wl = W.loops.layers.uv.active
    rr = [r * 0.86, r, r, r * 0.86]
    side, capf, L, rings = tube(W, [Vector((x0, C.y, C.z)), Vector((x0 + 0.014, C.y, C.z)), Vector((x1 - 0.014, C.y, C.z)), Vector((x1, C.y, C.z))], r, 24, True, lambda i: rr[i])
    UT = src.at((C.x, C.y, C.z - r - 0.01))                  # резина — с низа старой шины
    for f in side:
        for l in f.loops: l[wl].uv = UT
    UH = src.at((x1 if C.x > 0 else x0, C.y, C.z))           # бок колеса — тон центра старой ступицы
    for f in capf:
        for l in f.loops: l[wl].uv = UH
    # ступица: выпуклый диск на внешнем боку, тон — металл с края старой ступицы
    xo, sg = (x1, 1) if C.x > 0 else (x0, -1)
    hs, hc, _, _ = tube(W, [Vector((xo - sg * 0.005, C.y, C.z)), Vector((xo + sg * 0.012, C.y, C.z))], r * 0.42, 16)
    UM = src.at((xo, C.y, C.z + r * 0.3))
    for f in hs + hc:
        for l in f.loops: l[wl].uv = UM
    capf = capf + hc
    bmesh.ops.triangulate(W, faces=capf)
    node(W, nm, [mat], root, C)
oR = node(armR, 'Arm_R', [mat], root, SR + Vector((OUTW, 0, 0)))
oL = node(armL, 'Arm_L', [mat], root, SL)
# крышка: начало на оси петли, локальная Y вдоль петли; в выгрузке приоткрыта (правая кромка +0,1 м)
base = Matrix.Rotation(math.atan(K), 4, 'X')
bmesh.ops.transform(lid, matrix=base.inverted() @ Matrix.Translation(-HP), verts=lid.verts)
me = bpy.data.meshes.new('Lid'); lid.to_mesh(me); lid.free(); me.materials.append(mat)
oLid = bpy.data.objects.new('Lid', me); bpy.context.scene.collection.objects.link(oLid); oLid.parent = root
oLid.matrix_world = Matrix.Translation(HP) @ base @ Matrix.Rotation(-OPEN, 4, 'Y')
bpy.context.view_layer.update()
P = [oLid.matrix_world @ v.co for v in me.vertices]
print('LID right edge rise', round(max(p.z for p in P if p.x > xr - 0.03) - max(p.z for p in P if p.x < HX + 0.05), 3))
decimate_to(10000)   # лимит записи; упрощаем до выгрузки, пока швы UV сварены (decimate.py по .glb рвёт сетку)
finish(OUT)

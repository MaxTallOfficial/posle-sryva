"""Чистильщик (cleaner): три ноги вместо четырёх, подвижные узлы Leg_FL/FR/B → Knee_*, Brush_L/R, Searchlight.

Что было не так (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- на картинке и в модели четыре ноги (две передние по углам, две задние ближе к середине), по записи — три: передняя
  правая, передняя левая и одна задняя по центру (fix_ru);
- сетка цельная (передняя левая нога — отдельная оболочка, остальное одним куском): ни ноги, ни щётки, ни прожектор
  не отделены — шагать и вращать нечем;
- щётки касаются друг друга кончиками щетины (при вращении прошли бы друг сквозь друга).
Что сделано:
- обе задние ноги срезаны по низу корпуса (z = 2,24) и удалены, срез закрыт; передняя правая нога Tripo срезана
  у корпуса (x = 1,17) и удалена; вместо неё — зеркальная копия передней левой (она чище, отдельная оболочка);
- передняя левая нога разрезана в колене (плоскость по биссектрисе бедро/голень через ось колена), цилиндр через
  колено разрезан той же плоскостью (корпус цилиндра — с бедром, шток — с голенью), в колено вставлена ось-втулка;
- задняя нога по центру — копия передней левой, отражённая вперёд-назад (стопа и колено смотрят назад, как у
  удалённых задних ног), бедро на оси x = 0 под задней частью корпуса (y = 1,6), стопа под задним концом;
- щётки срезаны по валу (z = 1,75) и разделены плоскостью x = 0; каждая сжата в плане на 6 % к своей оси — между
  щетиной зазор ~3 см; узлы Brush_L (x < 0) и Brush_R, начало на оси вала, вращение вокруг Z;
- прожектор (кольцо с креплениями и стекло) срезан по лицу корпуса (y = −2,55), узел Searchlight, начало в центре
  кольца.
Подвижные узлы: Leg_* — ось X через центр бедра, Knee_* — ось X через колено (вложены в Leg_*).
brun.sh cleaner_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import *
from fix_kit import tube, finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'cleaner'); mat = body.data.materials[0]
src = UVSource(bm)
inbox = lambda c, x0, x1, y0, y1, z0, z1: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1


def bbox(B):
    P = [v.co for v in B.verts]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


def show(nm, B):
    lo, hi = bbox(B); print('PART', nm, len(B.faces), [round(x, 2) for x in lo], [round(x, 2) for x in hi])


# ---------------------------------------------------------------- задние ноги — удалить
ZB = 2.24


def mid(e): return (e.verts[0].co + e.verts[1].co) / 2


for sx in (1, -1):
    reg = (lambda sx: (lambda c: 0.1 <= sx * c.x <= 1.55 and 0.3 <= c.y <= 3.0 and ZB - 0.08 <= c.z <= ZB + 0.08))(sx)
    cut(bm, (0, 0, ZB), (0, 0, 1), reg)
    # заливка от стопы только внутри коробки ноги под плоскостью реза
    bar = (lambda sx: (lambda e: not (0.1 <= sx * mid(e).x <= 1.55 and 0.3 <= mid(e).y <= 3.0 and mid(e).z < ZB - 1e-5)))(sx)
    ids = flood(bm, (sx * 0.9, 2.2, 0.05), bar)
    print('BACK LEG', sx, 'faces', len(ids), 'of', len(bm.faces))
    assert len(ids) < 5000, 'задняя нога не отделилась'
    D = take(bm, lambda c, f: f.index in ids); show('back%+d' % sx, D); D.free()

# ---------------------------------------------------------------- передняя правая — удалить (вместо неё зеркальная левая)
XF = 1.17
cut(bm, (XF, 0, 0), (1, 0, 0), lambda c: inbox(c, XF - 0.08, XF + 0.08, -3.0, -1.3, 1.5, 2.8))
barF = lambda e: not (mid(e).x > XF + 1e-5 and -3.0 <= mid(e).y <= -1.3 and mid(e).z <= 2.8)
ids = flood(bm, (1.6, -2.2, 0.05), barF)
print('FR LEG faces', len(ids), 'of', len(bm.faces))
assert len(ids) < 5000, 'передняя правая нога не отделилась'
D = take(bm, lambda c, f: f.index in ids); show('FR', D); D.free()

# ---------------------------------------------------------------- передняя левая — отдельная оболочка
ids = flood(bm, (-1.6, -2.4, 0.05), lambda e: False)
print('FL LEG faces', len(ids))
assert len(ids) < 5000
FL = take(bm, lambda c, f: f.index in ids); show('FL', FL)
lo, hi = bbox(FL); XC = (lo.x + hi.x) / 2
H = Vector((XC, -1.98, 2.20)); K = Vector((XC, -2.72, 1.22)); A = Vector((XC, -2.30, 0.50))
u = (H - K).normalized(); l = (A - K).normalized(); n = (u - l).normalized()
cut(FL, K, n, lambda c: (c - K).length < 0.9)
SH = take(FL, lambda c, f: (c - K).dot(n) < 0)          # голень со стопой и штоком цилиндра
TH = FL                                                   # бедро с диском и корпусом цилиндра
cap(TH, name='thighFL'); cap(SH, name='shinFL')
show('thigh', TH); show('shin', SH)
# ось-втулка колена
kx = [v.co.x for v in SH.verts if (v.co - K).length < 0.35]
ul = TH.loops.layers.uv.active; uk = src.at((lo.x, K.y, K.z))
sd, cp, _, _ = tube(TH, [Vector((min(kx) + 0.02, K.y, K.z)), Vector((max(kx) - 0.02, K.y, K.z))], 0.13, 16)
for f in sd + cp:
    for lp in f.loops: lp[ul].uv = uk
bmesh.ops.triangulate(TH, faces=cp)

# ---------------------------------------------------------------- щётки
ZS = 1.75
brushes = {}
cut(bm, (0, 0, ZS), (0, 0, 1), lambda c: inbox(c, -0.95, 0.95, -2.35, -1.6, ZS - 0.1, ZS + 0.1) and abs(abs(c.x) - 0.6) < 0.3)
cut(bm, (0, 0, 0), (1, 0, 0), lambda c: inbox(c, -0.15, 0.15, -2.7, -1.3, 0.5, 1.45))
for nm, sx in (('Brush_L', -1), ('Brush_R', 1)):
    barB = (lambda sx: (lambda e: not (1e-5 < sx * mid(e).x <= 1.4 and -2.75 <= mid(e).y <= -1.3 and mid(e).z < ZS - 1e-5)))(sx)
    ids = flood(bm, (sx * 0.6, -1.98, 0.78), barB)
    print(nm, 'faces', len(ids), 'of', len(bm.faces))
    assert len(ids) < 4000, nm + ' не отделилась'
    B = take(bm, lambda c, f: f.index in ids); cap(B, name=nm)
    ring = [v.co for v in B.verts if abs(v.co.z - ZS) < 1e-4]
    C = Vector(((min(p.x for p in ring) + max(p.x for p in ring)) / 2, (min(p.y for p in ring) + max(p.y for p in ring)) / 2, ZS))
    for v in B.verts:                                    # в плане к оси на 6 %: щетина не касается соседней щётки
        v.co.x = C.x + (v.co.x - C.x) * 0.94; v.co.y = C.y + (v.co.y - C.y) * 0.94
    show(nm, B); brushes[nm] = (B, C)

# ---------------------------------------------------------------- прожектор
YE = -2.55
cut(bm, (0, YE, 0), (0, 1, 0), lambda c: inbox(c, -0.9, 0.9, YE - 0.08, YE + 0.08, 2.1, 3.85))
ids = flood(bm, (0, -2.88, 2.95), lambda e: not (mid(e).y < YE - 1e-5 and abs(mid(e).x) <= 0.95 and 2.05 <= mid(e).z <= 3.9))
print('SEARCHLIGHT faces', len(ids), 'of', len(bm.faces))
assert len(ids) < 4000, 'прожектор не отделился'
SL = take(bm, lambda c, f: f.index in ids); cap(SL, name='searchlight'); show('searchlight', SL)
ring = [v.co for v in SL.verts if abs(v.co.y - YE) < 1e-4]
SC = Vector(((min(p.x for p in ring) + max(p.x for p in ring)) / 2, YE, (min(p.z for p in ring) + max(p.z for p in ring)) / 2))

# ---------------------------------------------------------------- корпус: заплаты
cap(bm, name='body'); check_open('body', bm)
set_body(body, bm)
dm = body.modifiers.new('trim', 'DECIMATE'); dm.ratio = 0.96         # бюджет 30000: заплаты и оси добавили ~250
bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier=dm.name)


# ---------------------------------------------------------------- узлы ног
def leg(nm, T, S, Hh, Kk):
    oT = node(T, 'Leg_' + nm, [mat], root, Hh)
    node(S, 'Knee_' + nm, [mat], oT, Kk)
    print('JOINTS', nm, 'hip', [round(x, 3) for x in Hh], 'knee', [round(x, 3) for x in Kk])


TR, SR = TH.copy(), SH.copy()
for B in (TR, SR): mirror(B, (0, 0, 0), 0)                      # передняя правая — зеркало левой
TB, SB = TH.copy(), SH.copy()
HB = Vector((0.0, 1.6, H.z))
for B in (TB, SB):
    mirror(B, (0, H.y, 0), 1)                                    # колено и стопа — назад
    bmesh.ops.translate(B, vec=HB - Vector((XC, H.y, H.z)), verts=B.verts)
KB = Vector((0.0, HB.y - (K.y - H.y), K.z))
leg('FL', TH, SH, H, K)
leg('FR', TR, SR, Vector((-H.x, H.y, H.z)), Vector((-K.x, K.y, K.z)))
leg('B', TB, SB, HB, KB)
for nm, (B, C) in brushes.items(): node(B, nm, [mat], root, C); print('PIVOT', nm, [round(x, 3) for x in C])
node(SL, 'Searchlight', [mat], root, SC); print('PIVOT Searchlight', [round(x, 3) for x in SC])
finish(OUT)

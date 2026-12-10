"""Надзиратель (boss_warden): подвижные узлы Shield (рука со щитом), HeadPivot, Siren, Plates.

Что было (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- сетка цельная, одна замкнутая оболочка, дыр и просвета нет, все части на месте;
- рукоять-скоба на обороте щита уже есть (П-образная труба на середине высоты), кисть сомкнута на ней — fix_ru выполнен
  генерацией; щит и держащая рука — на ЛЕВОЙ стороне (−X), кулак — на правой, как на картинке; запись говорит
  «щит справа, правая рука на рукояти» — расхождение записи с картинкой, модель оставлена по картинке;
- люк с тремя катушками открыт вверх на крыше ранца, а не на спине (как на картинке).
Что сделано:
- рука со щитом отрезана от корпуса вертикальной плоскостью x = −0,47 у плеча (наплечник уходит с рукой);
  щит, рукоять, кисть, предплечье и плечо — один узел Shield, начало — центр среза плеча (назад, удар, таран);
- голова отрезана поперёк шеи (z = 2,60) и позади (y = 0,20) от ворота ранца — HeadPivot, начало — центр шеи;
- сирена срезана по крыше ранца (z = 2,82) — Siren, начало — центр основания;
- корпус и рука со щитом слегка прорежены (Decimate ×0,93 и ×0,9) — в бюджет 20 000;
- нагрудная плита отрезана плоскостью y = −0,30 — Plates (отваливается во второй фазе), под ней графитовая
  заплата (тон графита корпуса).
brun.sh boss_warden_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import *
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'boss_warden'); mat = body.data.materials[0]
src = UVSource(bm)
inbox = lambda c, x0, x1, y0, y1, z0, z1: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1
UDARK = src.at((0.05, 0.62, 1.95))                     # графит спины корпуса


def part(name, planes, seed, limit):
    """срезать плоскостями (co, no, sel), залить от seed до плоскостей, вынуть кусок и закрыть срезы"""
    bars = []
    for co, no, sel in planes:
        cut(bm, co, no, sel); bars.append((on_plane(co, no), sel))
    bar = lambda e: any(op(e) and sel((e.verts[0].co + e.verts[1].co) / 2) for op, sel in bars)
    ids = flood(bm, seed, bar); print('PART', name, 'faces', len(ids), 'of', len(bm.faces))
    assert len(ids) < limit, f'{name} не отделился'
    D = take(bm, lambda c, f: f.index in ids)
    cap(D, name=name)
    return D


def ring_center(B, axis, k):
    i = 'xyz'.index(axis)
    r = [v.co for v in B.verts if abs(v.co[i] - k) < 1e-4]
    c = Vector([(min(p[j] for p in r) + max(p[j] for p in r)) / 2 for j in range(3)]); c[i] = k
    return c


# ---------------------------------------------------------------- рука со щитом
XS = -0.47
SH = part('shield', [((XS, 0, 0), (1, 0, 0), lambda c: -0.55 < c.x < -0.4 and -0.35 < c.y < 0.65 and 1.75 < c.z < 2.7)],
          (-0.6, -0.85, 1.0), 8000)
SP = ring_center(SH, 'x', XS)

# ---------------------------------------------------------------- голова
ZN, YN = 2.60, 0.20
HD = part('head', [((0, 0, ZN), (0, 0, 1), lambda c: -0.38 < c.x < 0.28 and -0.47 < c.y < YN + 0.05 and ZN - 0.15 < c.z < ZN + 0.15),
                   ((0, YN, 0), (0, 1, 0), lambda c: -0.38 < c.x < 0.28 and YN - 0.1 < c.y < YN + 0.1 and c.z > ZN)],
          (-0.05, -0.1, 2.97), 3000)
r = [v.co for v in HD.verts if abs(v.co.z - ZN) < 1e-4]
HP = Vector(((min(p.x for p in r) + max(p.x for p in r)) / 2, (min(p.y for p in r) + max(p.y for p in r)) / 2, ZN))

# ---------------------------------------------------------------- сирена
ZS = 2.82
SR = part('siren', [((0, 0, ZS), (0, 0, 1), lambda c: inbox(c, 0.05, 0.42, 0.48, 0.86, 2.7, 2.95))], (0.22, 0.65, 2.99), 1500)
SRP = ring_center(SR, 'z', ZS)

# ---------------------------------------------------------------- нагрудная плита
YP = -0.30
PL = part('plates', [((0, YP, 0), (0, 1, 0), lambda c: inbox(c, -0.6, 0.55, YP - 0.15, YP + 0.15, 1.65, 2.65))],
          (0.2, -0.39, 2.2), 2500)
PP = Vector([(min(v.co[i] for v in PL.verts) + max(v.co[i] for v in PL.verts)) / 2 for i in range(3)]); PP.y = YP

# ---------------------------------------------------------------- корпус: заплаты срезов
capped = cap(bm, name='body'); check_open('body', bm)
uvl = bm.loops.layers.uv.active
for f in capped:                                      # под плитой и на срезах — графит корпуса
    for l in f.loops: l[uvl].uv = UDARK


def dec(B, ratio):
    """схлопывание рёбер (Decimate Collapse) — оболочка остаётся замкнутой, UV сохраняются"""
    me = bpy.data.meshes.new('d'); B.to_mesh(me); B.free()
    o = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get(); out = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o); R = bmesh.new(); R.from_mesh(out); return R


bm = dec(bm, 0.93); SH = dec(SH, 0.9)                 # в бюджет 20 000
check_open('body dec', bm)
set_body(body, bm)

node(SH, 'Shield', [mat], root, SP)
node(HD, 'HeadPivot', [mat], root, HP)
node(SR, 'Siren', [mat], root, SRP)
node(PL, 'Plates', [mat], root, PP)
for n, p in (('shield', SP), ('head', HP), ('siren', SRP), ('plates', PP)): print('PIVOT', n, [round(x, 3) for x in p])
finish(OUT)

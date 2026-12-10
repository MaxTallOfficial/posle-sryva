"""Сторожевой пёс (guard_dog): подвижные узлы HeadPivot → Jaw; Leg_FL/FR/RL/RR → Knee_* → Foot_*; задние колени
гнутся вперёд (передние — назад).

Что было не так (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- сетка цельная (одна замкнутая оболочка, дыр нет), ни голова, ни челюсть, ни лапы не отделены — анимировать нечем;
- задние лапы согнуты так же, как передние (колено смотрит назад), а по записи задние колени гнутся вперёд.
Что сделано:
- каждая лапа отрезана от корпуса: вертикальной плоскостью по зазору между боком корпуса и мотором бедра (мотор
  разрезан поперёк своей оси — при повороте срез не виден) и горизонтальной плоскостью по низу корпуса с внутренней
  стороны; лапа — заливкой от стопы до этих срезов;
- лапа разрезана в колене (плоскость через ось колена по биссектрисе угла бедро/голень) и над стопой (z = 0,085);
  в колено вставлена ось-втулка, чтобы при сгибе не было щели; узлы Leg_* (бедро) → Knee_* (голень) → Foot_* (стопа),
  начала — на осях мотора бедра, колена и голеностопа;
- задние лапы целиком отражены вперёд-назад относительно оси бедра: колено смотрит вперёд; верх старого бедра,
  оставшийся на корпусе позади мотора, прижат к низу корпуса;
- голова с шеей отрезана поперёк шеи у корпуса (HeadPivot — центр среза); нижняя челюсть отрезана по щели пасти и
  позади — у диска шарнира (Jaw — ось диска, вложена в голову).
Подвижные узлы: все суставы вращаются вокруг оси X своего узла.
brun.sh guard_dog_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import *
from fix_kit import tube, finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'guard_dog'); mat = body.data.materials[0]
src = UVSource(bm)
inbox = lambda c, x0, x1, y0, y1, z0, z1: x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1

# ---------------------------------------------------------------- лапы
# имя, знак x, XS (зазор корпус/мотор), Zu (низ корпуса), y-диапазон, стопа, бедро (y, z), колено (y, z), задняя
LEGS = [('FR', 1, 0.13, 0.50, (-0.44, -0.08), (0.165, -0.27, 0.03), (-0.255, 0.595), (-0.165, 0.325), False),
        ('FL', -1, -0.19, 0.50, (-0.44, -0.08), (-0.21, -0.33, 0.03), (-0.27, 0.60), (-0.225, 0.33), False),
        ('RR', 1, 0.165, 0.555, (0.28, 0.72), (0.215, 0.51, 0.03), (0.405, 0.655), (0.585, 0.345), True),
        ('RL', -1, -0.195, 0.555, (0.28, 0.72), (-0.19, 0.52, 0.03), (0.455, 0.655), (0.605, 0.345), True)]
ZA = 0.085
legs = {}
for nm, sx, XS, ZU, (y0, y1), foot, (hy, hz), (ky, kz), rear in LEGS:
    out = (lambda sx, XS: (lambda c: sx * (c.x - XS) > 0))(sx, XS)
    cut(bm, (XS, 0, 0), (1, 0, 0), lambda c: y0 <= c.y <= y1 and ZU - 0.03 <= c.z <= 0.82 and abs(c.x - XS) < 0.06)
    cut(bm, (0, 0, ZU), (0, 0, 1), lambda c: y0 <= c.y <= y1 and abs(c.z - ZU) < 0.07 and not out(c) and sx * c.x > -0.02)
    bv = on_plane((XS, 0, 0), (1, 0, 0)); bh = on_plane((0, 0, ZU), (0, 0, 1))
    def bar(e, bv=bv, bh=bh):
        m = (e.verts[0].co + e.verts[1].co) / 2
        if not (y0 - 0.01 <= m.y <= y1 + 0.01): return False
        return (bv(e) and m.z >= ZU - 0.012) or (bh(e) and not out(m))
    ids = flood(bm, foot, bar); print('LEG', nm, 'faces', len(ids), 'of', len(bm.faces))
    assert len(ids) < 2500, f'лапа {nm} не отделилась'
    D = take(bm, lambda c, f: f.index in ids)
    cap(D, src, None, 'leg' + nm)
    if rear:   # верх бедра Tripo с внутренней стороны (позади мотора, ниже корпуса) остался на корпусе — после отражения
               # лапы торчал бы шипом; прижимаем его к низу корпуса
        ZS = ZU + 0.025; n_ = 0
        for v in bm.verts:
            if sx * v.co.x > 0.09 and hy + 0.02 < v.co.y < y1 and v.co.z < ZS: v.co.z = ZS; n_ += 1
        print('STUB', nm, n_)
    xs = [v.co.x for v in D.verts]; XC = (min(xs) + max(xs)) / 2
    sh = [v.co for v in D.verts if abs(v.co.z - ZA) < 0.012]
    A = Vector((XC, (min(p.y for p in sh) + max(p.y for p in sh)) / 2, ZA))
    H = Vector((XC, hy, hz)); K = Vector((XC, ky, kz))
    if rear:                                              # колено — вперёд
        mirror(D, (0, hy, 0), 1); K.y = 2 * hy - K.y; A.y = 2 * hy - A.y
    u = Vector((0, H.y - K.y, H.z - K.z)).normalized(); l = Vector((0, A.y - K.y, A.z - K.z)).normalized()
    n = (u - l).normalized()
    cut(D, K, n, lambda c: (c - K).length < 0.13)
    cut(D, (0, 0, ZA), (0, 0, 1), lambda c: c.z < ZA + 0.04)
    F = take(D, lambda c, f: c.z < ZA)
    T = take(D, lambda c, f: (c - K).dot(n) > 0)
    S = D
    for b, s in ((F, 'foot'), (T, 'thigh'), (S, 'shin')): cap(b, name=s + nm)
    # ось-втулка колена (закрывает щель при сгибе), тон — с диска колена
    kx = [v.co.x for v in S.verts if (v.co - K).length < 0.05]
    ky0 = K.y if not rear else 2 * hy - K.y                    # колено до отражения — для тона с исходной поверхности
    rk = 0.024; ul = T.loops.layers.uv.active; uk = src.at(((min(kx) + max(kx)) / 2, ky0, K.z - 0.07))
    sd, cp, _, _ = tube(T, [Vector((min(kx) + 0.008, K.y, K.z)), Vector((max(kx) - 0.008, K.y, K.z))], rk, 16)
    for f in sd + cp:
        for lp in f.loops: lp[ul].uv = uk
    bmesh.ops.triangulate(T, faces=cp)
    legs[nm] = (T, S, F, H, K, A)
    print('JOINTS', nm, 'hip', [round(x, 3) for x in H], 'knee', [round(x, 3) for x in K], 'ankle', [round(x, 3) for x in A])

# ---------------------------------------------------------------- голова и челюсть
P0 = Vector((0, -0.29, 0.77)); N = Vector((0, -0.37, 0.93)).normalized()
hreg = lambda c: abs(c.x) < 0.15 and -0.75 < c.y < -0.18 and c.z > 0.66
cut(bm, P0, N, lambda c: abs(c.x) < 0.1 and -0.38 < c.y < -0.18 and 0.66 < c.z < 0.88 and abs((c - P0).dot(N)) < 0.05)
head = take(bm, lambda c, f: hreg(c) and (c - P0).dot(N) > 0)
print('HEAD faces', len(head.faces))
cap(head, name='head')
ring = [v.co for v in head.verts if abs((v.co - P0).dot(N)) < 1e-4]
HP = sum(ring, Vector()) / len(ring)
S1 = Vector((0, -0.65, 0.775)); S2 = Vector((0, -0.46, 0.803)); dS = (S2 - S1).normalized(); NJ = Vector((0, -dS.z, dS.y))
YB = -0.445
cut(head, S1, NJ, lambda c: c.y < YB + 0.01 and 0.68 < c.z < 0.86)
cut(head, (0, YB, 0), (0, 1, 0), lambda c: abs(c.y - YB) < 0.03 and (c - S1).dot(NJ) < 0.01 and c.z > 0.68)
jaw = take(head, lambda c, f: c.y < YB and (c - S1).dot(NJ) < 0)
print('JAW faces', len(jaw.faces))
cap(jaw, name='jaw'); cap(head, name='head2')
hx = [v.co.x for v in head.verts]; JP = Vector(((min(hx) + max(hx)) / 2, -0.425, 0.815))

# ---------------------------------------------------------------- корпус, узлы
cap(bm, name='body'); check_open('body', bm)
set_body(body, bm)
oH = node(head, 'HeadPivot', [mat], root, HP)
node(jaw, 'Jaw', [mat], oH, JP)
for nm, (T, S, F, H, K, A) in legs.items():
    oT = node(T, 'Leg_' + nm, [mat], root, H)
    oS = node(S, 'Knee_' + nm, [mat], oT, K)
    node(F, 'Foot_' + nm, [mat], oS, A)
print('HEADPIVOT', [round(x, 3) for x in HP], 'JAW', [round(x, 3) for x in JP])
finish(OUT)

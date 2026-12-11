"""Ночной охотник (night_hunter): подвижные узлы HeadPivot, Leg_L/Leg_R → Knee_* → Foot_*; решётки с кабелями — на обоих
боках, как у Tripo и на картинке (запись следует модели, решение 2026-12-11).

Что было не так (2026-12-11, после Tripo и finish.py; правое = +X, справа от зрителя, смотрящего на перёд; перёд = −Y):
- сетка цельная (одна замкнутая оболочка, дыр нет), ни голова, ни ноги не отделены — анимировать нечем;
- колени уже гнутся назад, как у страуса, носки стоп вперёд — как в записи; силуэт как в записи: узкий высокий корпус
  0,46 м, визор 0,64 м — шире корпуса, высота 2,4 м.
Первая правка (2026-12-11) переносила решётку на спину коробом и закрывала бока панелями — корпус становился шире и
глуше, а запись теперь следует модели. 2026-12-12 переписано: бока не трогаем, короба на спине нет.
Что сделано:
- ноги отрезаны от корпуса: вертикальной плоскостью по зазору между боком корпуса и мотором бедра (мотор разрезан
  поперёк своей оси — при повороте срез не виден) и горизонтальной плоскостью по низу корпуса изнутри;
  ноги разрезаны в колене (плоскость через ось колена по биссектрисе угла бедро/голень) и над стопой;
  в колено вставлена ось-втулка; узлы Leg_* → Knee_* → Foot_*, начала — на осях бедра, колена, голеностопа;
- голова отрезана поперёк шеи (z = 2,01), HeadPivot — центр шеи (поворот вокруг вертикали — сканирование);
- сетка упрощена до лимита записи (10000 треугольников) внутри скрипта, пока швы UV сварены (tools8a_kit.decimate_to).
Подвижные узлы: Leg_*/Knee_*/Foot_* — ось X; HeadPivot — ось Z (и X для кивка).
brun.sh night_hunter_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import *
from fix_kit import tube, finish
from tools8a_kit import decimate_to

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'night_hunter'); mat = body.data.materials[0]
src = UVSource(bm)

# ---------------------------------------------------------------- ноги
# имя, знак, XS, Zu, стопа, бедро (y, z), колено (y, z)
LEGS = [('R', 1, 0.218, 1.235, (0.2, -0.2, 0.05), (-0.125, 1.37), (0.265, 0.835)),
        ('L', -1, -0.212, 1.235, (-0.2, -0.2, 0.05), (-0.035, 1.395), (0.23, 0.83))]
ZA = 0.14
legs = {}
for nm, sx, XS, ZU, foot, (hy, hz), (ky, kz) in LEGS:
    out = (lambda sx, XS: (lambda c: sx * (c.x - XS) > 0))(sx, XS)
    y0, y1 = -0.3, 0.3
    cut(bm, (XS, 0, 0), (1, 0, 0), lambda c: y0 <= c.y <= y1 and ZU - 0.03 <= c.z <= 1.55 and abs(c.x - XS) < 0.06)
    cut(bm, (0, 0, ZU), (0, 0, 1), lambda c: y0 <= c.y <= y1 and abs(c.z - ZU) < 0.07 and not out(c) and sx * c.x > 0.0)
    bv = on_plane((XS, 0, 0), (1, 0, 0)); bh = on_plane((0, 0, ZU), (0, 0, 1))
    def bar(e, bv=bv, bh=bh, out=out, ZU=ZU):
        m = (e.verts[0].co + e.verts[1].co) / 2
        if not (y0 - 0.01 <= m.y <= y1 + 0.01): return False
        return (bv(e) and m.z >= ZU - 0.032) or (bh(e) and not out(m))
    ids = flood(bm, foot, bar); print('LEG', nm, 'faces', len(ids), 'of', len(bm.faces))
    assert len(ids) < 3000, f'нога {nm} не отделилась'
    D = take(bm, lambda c, f: f.index in ids)
    cap(D, name='leg' + nm)
    xs = [v.co.x for v in D.verts if v.co.z < 1.1]; XC = (min(xs) + max(xs)) / 2
    sh = [v.co for v in D.verts if abs(v.co.z - ZA) < 0.012]
    A = Vector((XC, (min(p.y for p in sh) + max(p.y for p in sh)) / 2, ZA))
    H = Vector((XC, hy, hz)); K = Vector((XC, ky, kz))
    u = Vector((0, H.y - K.y, H.z - K.z)).normalized(); l = Vector((0, A.y - K.y, A.z - K.z)).normalized()
    n = (u - l).normalized()
    cut(D, K, n, lambda c: (c - K).length < 0.16)
    cut(D, (0, 0, ZA), (0, 0, 1), lambda c: c.z < ZA + 0.05)
    F = take(D, lambda c, f: c.z < ZA)
    T = take(D, lambda c, f: (c - K).dot(n) > 0)
    S = D
    for b, s in ((F, 'foot'), (T, 'thigh'), (S, 'shin')): cap(b, name=s + nm)
    kx = [v.co.x for v in S.verts if (v.co - K).length < 0.07]
    ul = T.loops.layers.uv.active; uk = src.at(((min(kx) + max(kx)) / 2, K.y - 0.03, K.z - 0.12))
    sd, cp, _, _ = tube(T, [Vector((min(kx) + 0.01, K.y, K.z)), Vector((max(kx) - 0.01, K.y, K.z))], 0.035, 16)
    for f in sd + cp:
        for lp in f.loops: lp[ul].uv = uk
    bmesh.ops.triangulate(T, faces=cp)
    legs[nm] = (T, S, F, H, K, A)
    print('JOINTS', nm, 'hip', [round(x, 3) for x in H], 'knee', [round(x, 3) for x in K], 'ankle', [round(x, 3) for x in A])

# ---------------------------------------------------------------- голова
ZN = 2.01
cut(bm, (0, 0, ZN), (0, 0, 1), lambda c: abs(c.x) < 0.15 and abs(c.y) < 0.2 and abs(c.z - ZN) < 0.05)
head = take(bm, lambda c, f: c.z > ZN)
print('HEAD faces', len(head.faces))
cap(head, name='head')
ring = [v.co for v in head.verts if abs(v.co.z - ZN) < 1e-4]
HP = Vector(((min(p.x for p in ring) + max(p.x for p in ring)) / 2, (min(p.y for p in ring) + max(p.y for p in ring)) / 2, ZN))

cap(bm, name='body'); check_open('body', bm)
set_body(body, bm)

# ---------------------------------------------------------------- узлы
node(head, 'HeadPivot', [mat], root, HP)
for nm, (T, S, F, H, K, A) in legs.items():
    oT = node(T, 'Leg_' + nm, [mat], root, H)
    oS = node(S, 'Knee_' + nm, [mat], oT, K)
    node(F, 'Foot_' + nm, [mat], oS, A)
print('HEADPIVOT', [round(x, 3) for x in HP])
decimate_to(10000)
finish(OUT)

"""bunker_alarm — тревожный маячок с сиреной на стену, 0,3 × 0,35 × 0,45 м.

Что было: у Tripo 0,22 × 0,30 × 0,45 (уже и мельче записи), маячок слит с корпусом, раструб сирены
изнутри светлый, как снаружи. ТЗ (fix_ru): внутреннюю поверхность раструба затемнить; узел beacon
(свечение крутится при тревоге).

Что сделано: маячок построен заново по записи. Плита 0,3 × 0,04 × 0,45 у стены (зад на y +0,175) с
четырьмя болтами; вверху колпак-полусфера Ø0,17 — узел beacon (начало в центре колпака, ось вращения
по Y), вокруг — опорное кольцо и клетка (кольцо и две дуги с бобышкой); внизу сирена: фланец с
болтами, горло и раструб до y −0,175 (итого глубина 0,35), губа и рассекатель внутри; внутренняя
поверхность раструба тёмная.
Текстура — с картинки: плита собрана из чистого участка плиты (без колпака и сирены), колпак,
металл клетки, болты и раструб снаружи — со своих мест картинки, изнутри раструб — тёмный тон.

Запуск: brun.sh bunker_alarm_fix.py IN.glb OUT.glb (IN — выход finish.py)
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load
from fix_kit import cbox, tube
from b6_kit import TRIPO, concept, rect, crop, Atlas, newbm, axis_of, outward, build

ID = 'bunker_alarm'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

W, H = 0.3, 0.45
PY0, PY1 = 0.135, 0.175                  # плита: перед, зад (у стены)
BZ, BR = 0.31, 0.085                     # колпак: высота центра, радиус
BY = 0.11                                # плоскость основания колпака
HZ = 0.115                               # ось сирены

# ---------------------------------------------------------------- текстура с картинки
FR = rect(C, (380, 145), (912, 240), (378, 995), (912, 1095), 300, 450)       # плита спереди, 1000 пикс/м
clean = FR[150:330, 252:292]                                                   # чистая плита справа
clean = clean - clean.mean(0, keepdims=True) + clean.mean((0, 1), keepdims=True)  # без вертикальных полос
row = np.concatenate([clean, clean[:, ::-1]] * 4, 1)
plate = np.concatenate([row, row[::-1], row], 0)
A = Atlas(1024)
A.put('plate', (0, 0, 512, 768), plate)
A.put('edge', (520, 0, 584, 256), crop(FR, 270, 120, 296, 380, 26, 260))
A.put('red', (600, 0, 856, 256), crop(C, 522, 548, 585, 640, 63, 92))
A.put('metal', (870, 0, 934, 256), crop(C, 420, 800, 440, 860, 20, 60))
A.put('bolt', (940, 0, 1004, 64), crop(C, 388, 184, 432, 238, 44, 54))
A.put('horn', (520, 270, 776, 398), crop(C, 405, 790, 475, 850, 70, 60))
A.put('dark', (790, 270, 918, 398), crop(C, 520, 860, 560, 900, 40, 40) * 0.25 + 0.02)


def lathe(bm, c, prof, n, names, closed=False):
    """тело вращения вокруг оси Y через c=(x, z): prof — [(r, y)], r=0 — полюс; names[i] — кусок атласа для отрезка i"""
    rings = []
    for r, y in prof:
        if r < 1e-6: rings.append([bm.verts.new((c[0], y, c[1]))] * n)
        else: rings.append([bm.verts.new((c[0] + r * math.sin(2 * math.pi * k / n), y, c[1] + r * math.cos(2 * math.pi * k / n))) for k in range(n)])
    F, segs = [], list(range(len(prof) - 1)) + ([len(prof) - 1] if closed else [])
    uvl = bm.loops.layers.uv.active
    for i in segs:
        a, b = rings[i], rings[(i + 1) % len(prof)]
        for k in range(n):
            q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]
            q = [v for j, v in enumerate(q) if v not in q[:j]]
            if len(q) < 3: continue
            f = bm.faces.new(q); F.append(f)
            for l in f.loops:
                ang = math.atan2(l.vert.co.x - c[0], l.vert.co.z - c[1])
                t = (i + (0.0 if l.vert in a and l.vert not in b else 1.0)) / max(len(segs), 1)
                l[uvl].uv = A.uv(names[i], abs(ang) / math.pi, t)
    return outward(bm, F)


def boxuv(bm, faces, name, c, s):
    c = Vector(c)
    for f in faces:
        ax = axis_of(f)[0]; i, j = {'x': (1, 2), 'y': (0, 2), 'z': (0, 1)}[ax]
        A.proj(bm, [f], name, lambda p: (0.5 + (p[i] - c[i]) / s, 0.5 - (p[j] - c[j]) / s))


B = newbm()
for f in outward(B, cbox(B, (-W / 2, PY0, 0), (W / 2, PY1, H), 0.012)):
    ax = axis_of(f)
    if ax == 'y-': A.proj(B, [f], 'plate', lambda p: ((p.x + W / 2) / W, (H - p.z) / H))
    else: A.proj(B, [f], 'edge', lambda p: (0.5, (H - p.z) / H))
for bx, bz in ((-0.12, 0.03), (0.12, 0.03), (-0.12, 0.42), (0.12, 0.42)):            # болты плиты
    lathe(B, (bx, bz), [(0, PY0 + 0.002), (0.016, PY0 + 0.002), (0.013, PY0 - 0.013), (0, PY0 - 0.013)], 5, ['bolt'] * 3)

# маячок: опорное кольцо, клетка (кольцо, две дуги, бобышка) — корпус; колпак — beacon
lathe(B, (0, BZ), [(0, PY0 + 0.002), (0.105, PY0 + 0.002), (0.105, BY), (0, BY)], 12, ['metal'] * 3)
lathe(B, (0, BZ), [(0.1, BY + 0.004), (0.112, BY - 0.008), (0.088, BY - 0.008)], 10, ['metal'] * 3, closed=True)
for ang in (0.0, math.pi / 2):
    pts = []
    for k in range(7):
        t = math.pi * k / 6; rr = BR + 0.012
        d = Vector((math.cos(t), 0, 0)) if ang == 0 else Vector((0, 0, math.cos(t)))
        pts.append(Vector((0, BY - rr * math.sin(t), BZ)) + d * rr)
    s, cp, _, _ = tube(B, pts, 0.008, 4, True, lambda i: 0.008)
    boxuv(B, outward(B, s + cp), 'metal', (0, BY - 0.05, BZ), 0.25)
lathe(B, (0, BZ), [(0, BY - BR - 0.004), (0.022, BY - BR - 0.004), (0.022, BY - BR - 0.026), (0, BY - BR - 0.026)], 8, ['metal'] * 3)

Bc = newbm()
prof = [(BR * math.cos(math.pi / 2 * k / 4), BY - BR * math.sin(math.pi / 2 * k / 4)) for k in range(5)]
lathe(Bc, (0, BZ), [(0, BY)] + prof, 12, ['red'] * 5)

# сирена: фланец, горло, раструб (снаружи металл, внутри тёмный), губа, рассекатель
lathe(B, (0, HZ), [(0, PY0 + 0.002), (0.078, PY0 + 0.002), (0.078, PY0 - 0.018), (0, PY0 - 0.018)], 10, ['horn'] * 3)
for k in range(4):
    t = math.pi / 4 + k * math.pi / 2
    lathe(B, (0.06 * math.sin(t), HZ + 0.06 * math.cos(t)), [(0, PY0 - 0.016), (0.011, PY0 - 0.016), (0.011, PY0 - 0.028), (0, PY0 - 0.028)], 5, ['bolt'] * 3)
HP = [(0, PY0 - 0.016), (0.042, PY0 - 0.016), (0.04, 0.03), (0.062, -0.08), (0.088, -0.165), (0.088, -0.175),
      (0.074, -0.175), (0.05, -0.08), (0.03, 0.02), (0, 0.02)]
lathe(B, (0, HZ), HP, 10, ['horn', 'horn', 'horn', 'horn', 'horn', 'horn', 'dark', 'dark', 'dark'])
lathe(B, (0, HZ), [(0, 0.021), (0.026, 0.021), (0.022, -0.06), (0.012, -0.085), (0, -0.088)], 6, ['dark', 'horn', 'horn', 'horn'])

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
build(root, mat, {'Body': (B, (0, 0, 0)), 'beacon': (Bc, (0, BY, BZ))}, {}, OUT)

"""bunker_lamp — настенная лампа с двумя трубками, 1,3 × 0,25 × 0,3 м.

Что было: у Tripo лампа почти плоская плиткой, трубки слиты с корпусом.
ТЗ (fix_ru): глубина по записи — корпус 0,1 м, трубки перед ним, всего 0,25 м; не плоская плитка;
масштаб равномерный по длине 1,3 м, высота около 0,3; узлы tube_1, tube_2 (свечение).

Что сделано: лампа построена заново по виду спереди (797 пикс/м, высота корпуса вышла 0,307 м).
Корпус 1,3 × 0,1 × 0,307 у стены (зад на y +0,125), два патрона-шестигранника выносят трубки
вперёд, трубки Ø0,076 — узлы tube_1 (верхняя) и tube_2 (нижняя), три скобы-хомута охватывают обе
трубки, перед скоб — на y −0,125, итого 0,25 м.
Текстура — с картинки: перед корпуса собран из открытых полос корпуса (без трубок), трубки — по
срезу трубки, патроны и скобы — со своих мест картинки.

Запуск: brun.sh bunker_lamp_fix.py IN.glb OUT.glb (IN — выход finish.py)
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load
from fix_kit import cbox, tube
from b6_kit import TRIPO, concept, crop, Atlas, newbm, axis_of, outward, build

ID = 'bunker_lamp'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

K = 797.0
X = lambda px: (px - 630) / K
Zp = lambda py: (755 - py) / K
W, H = 1.3, Zp(510)
PY0, PY1 = 0.025, 0.125                  # корпус: перед, зад (у стены)
TY, TR = -0.072, 0.038                   # ось трубок, радиус
TZ = (Zp(605), Zp(688))
SY = -0.113                              # средняя линия скобы спереди

# ---------------------------------------------------------------- текстура с картинки
strip = C[516:574, 112:1148].copy()                                          # открытый корпус над трубками
for c in (118, 498, 878): strip[:, c:c + 42] = strip[:, c - 60:c - 18]         # без верхушек скоб
plate = np.concatenate([C[512:516, 112:1148], strip, strip[::-1], strip, strip[::-1], C[736:755, 112:1148]], 0)
TUBE = crop(C, 330, 575, 520, 636, 512, 128)                                  # трубка: длина × обхват сверху вниз; зад — зеркально по углу
SOCK = crop(C, 135, 578, 212, 735, 96, 192)
STRAP = crop(C, 612, 600, 645, 625, 32, 32)
STRAPL = crop(C, 615, 500, 642, 770, 32, 256)

A = Atlas(2048)
A.put('plate', (0, 0, 2048, 512), plate)
A.put('edge', (0, 520, 1024, 584), crop(C, 300, 516, 600, 540, 600, 24))
A.put('tube', (0, 600, 1024, 728), TUBE)
A.put('sock', (1040, 600, 1136, 792), SOCK)
A.put('strap', (1150, 600, 1182, 856), STRAPL)

B = newbm()
for f in outward(B, cbox(B, (-W / 2, PY0, 0), (W / 2, PY1, H), 0.01)):
    ax = axis_of(f)
    if ax == 'y-': A.proj(B, [f], 'plate', lambda p: ((p.x + W / 2) / W, (H - p.z) / H))
    elif ax == 'y+': A.proj(B, [f], 'edge', lambda p: ((W / 2 - p.x) / W, (H - p.z) / H))
    elif ax[0] == 'x': A.proj(B, [f], 'edge', lambda p: ((p.y - PY0) / 0.1, (H - p.z) / H))
    else: A.proj(B, [f], 'edge', lambda p: ((p.x + W / 2) / W, (p.y - PY0) / 0.1))

# патроны — шестигранник в виде спереди (коробка с большой фаской)
for xa, xb in ((X(135), X(212)), (X(1046), X(1122))):
    F = outward(B, cbox(B, (xa, TY - 0.045, Zp(735)), (xb, PY0 + 0.001, Zp(578)), 0.022))
    A.proj(B, F, 'sock', lambda p, xa=xa, xb=xb: ((p.x - xa) / (xb - xa), (Zp(578) - p.z) / (Zp(578) - Zp(735))))
    # штырьки к трубкам
    for tz in TZ:
        x0, x1 = (xb, xb + 0.022) if xa < 0 else (xa - 0.022, xa)
        s, cp, _, _ = tube(B, [Vector((x0, TY, tz)), Vector((x1, TY, tz))], 0.024, 8, True, lambda i: 0.024)
        A.proj(B, outward(B, s + cp), 'sock', lambda p: (0.5, 0.5))

# скобы-хомуты: охватывают обе трубки спереди, концы в корпусе
for sx in (X(250), X(628), X(1008)):
    z0, z1 = 0.014, H - 0.014
    path = [Vector((sx, PY0 + 0.012, z1)), Vector((sx, SY + 0.03, z1)), Vector((sx, SY, z1 - 0.03)),
            Vector((sx, SY, z0 + 0.03)), Vector((sx, SY + 0.03, z0)), Vector((sx, PY0 + 0.012, z0))]
    s, cp, _, _ = tube(B, path, 0.012, 6, True, lambda i: 0.012)
    F = outward(B, s + cp)
    A.proj(B, F, 'strap', lambda p, sx=sx: (0.5 + (p.x - sx) / 0.03, min(max((H - p.z) / H, 0), 1)))

# трубки — отдельные узлы
parts = {'Body': (B, (0, 0, 0))}
x0, x1 = X(212) + 0.022, X(1046) - 0.022
for i, tz in enumerate(TZ):
    T = newbm()
    s, cp, _, _ = tube(T, [Vector((x0, TY, tz)), Vector((x1, TY, tz))], TR, 14, True, lambda i: TR)
    F = outward(T, s + cp)
    A.proj(T, F, 'tube', lambda p, tz=tz: ((p.x - x0) / (x1 - x0) * 0.98 + 0.01,
                                           (abs(math.atan2(-(p.y - TY), p.z - tz)) / math.pi * 0.5) if abs(p.y - TY) + abs(p.z - tz) > 1e-6 else 0.25))
    parts[f'tube_{i + 1}'] = (T, (0.0, TY, tz))

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
build(root, mat, parts, {}, OUT)

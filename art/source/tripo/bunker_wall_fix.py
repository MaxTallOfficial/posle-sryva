"""bunker_wall — плита стены бункера 3,0 × 0,4 × 3,0 м.

Что было: у Tripo плита 3,0 × 0,76 × 3,44 (толще и выше записи), жёлтая полоса около 0,12 м и не на месте,
задняя сторона вздута. ТЗ (fix_ru): полоса на переде от 1,5 до 1,65 м от низа, по всей ширине, заподлицо
с плиткой; раскладка — нижняя часть в плитке 6 × 3, четыре плитки справа внизу выпали.

Что сделано: плита построена заново по записи. Тело — бетон с фаской (перед на 0,02 м глубже плитки),
плитка 0,48 × 0,48 × 0,02 сеткой 6 × 3 без четырёх нижних правых, полоса 3,0 × 0,15 × 0,02 на 1,5–1,65
заподлицо с плиткой. Текстура — с картинки: перед, верх и бок выпрямлены по углам граней концепта,
каждая плитка взята из своей клетки, зад — бетон верхней части зеркально.

Запуск: brun.sh bunker_wall_fix.py IN.glb OUT.glb (IN — выход finish.py)
"""
import bpy, bmesh, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load
from fix_kit import cbox
from b6_kit import TRIPO, concept, rect, crop, Atlas, newbm, axis_of, outward, build

ID = 'bunker_wall'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

W, D, H = 3.0, 0.4, 3.0
Y0, YS, Y1 = -0.2, -0.18, 0.2           # перед плитки, перед бетона, зад
S0, S1 = 1.5, 1.65                      # полоса
T = 0.5; GAP = 0.01                     # шаг плитки и шов
FALLEN = {(4, 1), (5, 1), (4, 2), (5, 2)}  # (столбец, ряд сверху) — выпавшие

# ---------------------------------------------------------------- текстура с картинки
FR = rect(C, (198, 128), (976, 332), (197, 1008), (970, 1197), 1200, 1200)    # перед 3 × 3 м, 400 пикс/м
TOP = rect(C, (300, 65), (1058, 275), (198, 128), (976, 332), 1200, 160)     # верх, строка 0 — зад
SIDE = rect(C, (976, 332), (1058, 275), (970, 1197), (1060, 1140), 160, 1200)  # бок, столбец 0 — перед

F = np.zeros((1024, 1024, 3), np.float32); k = 1024 / H
zr = lambda z: int(round((H - z) * k))
F[:zr(S1)] = crop(FR, 0, 0, 1200, 532, 1024, zr(S1))                         # бетон выше полосы
band = crop(FR, 0, 562, 1200, 594, 1024, zr(S0) - zr(S1))                    # полоса без краёв картинки
g = np.linspace(1.12, 0.86, band.shape[0])[:, None, None]; band = band * g   # блик сверху, тень снизу
F[zr(S1):zr(S0)] = band
CX = [0, 194, 388, 582, 776, 978, 1196]; RY = [606, 804, 1000, 1200]           # клетки плитки на картинке (×2)
for c in range(6):
    for r in range(3):
        if (c, r) in FALLEN: continue
        x0, x1 = int(c * T * k), int((c + 1) * T * k); y0, y1 = zr(S0 - r * T), zr(S0 - (r + 1) * T)
        F[y0:y1, x0:x1] = crop(FR, CX[c], RY[r], CX[c + 1], RY[r + 1], x1 - x0, y1 - y0)
x0, y0 = int(4 * T * k), zr(S0 - T)
F[y0:, x0:] = crop(FR, 776, 800, 1196, 1200, 1024 - x0, 1024 - y0)            # где плитка выпала
F = np.clip(F, 0, 1)

A = Atlas(2048)
A.put('front', (0, 0, 1024, 1024), F)
A.put('back', (1024, 0, 2048, 1024), F[:zr(S1) - 8, ::-1])
A.put('top', (0, 1040, 1024, 1176), TOP)
A.put('side', (1040, 1040, 1176, 2040), SIDE)
A.fill('bottom', (1200, 1040, 1264, 1104), (0.30, 0.28, 0.26))

fr = lambda p: ((p.x + W / 2) / W, (H - p.z) / H)
PROJ = {'y-': ('front', fr), 'y+': ('back', lambda p: ((W / 2 - p.x) / W, (H - p.z) / H)),
        'z+': ('top', lambda p: ((p.x + W / 2) / W, (Y1 - p.y) / D)), 'z-': ('bottom', lambda p: (0.5, 0.5)),
        'x+': ('side', lambda p: ((p.y - Y0) / D, (H - p.z) / H)), 'x-': ('side', lambda p: ((p.y - Y0) / D, (H - p.z) / H))}

# ---------------------------------------------------------------- геометрия
B = newbm()
for f in outward(B, cbox(B, (-W / 2, YS, 0), (W / 2, Y1, H), 0.015)):
    nm, fn = PROJ[axis_of(f)]; A.proj(B, [f], nm, fn)
FT = outward(B, cbox(B, (-W / 2, Y0, S0), (W / 2, YS + 0.001, S1), 0.005))              # полоса заподлицо с плиткой
for c in range(6):
    for r in range(3):
        if (c, r) in FALLEN: continue
        xa = -W / 2 + c * T + GAP / 2; za = S0 - (r + 1) * T + GAP / 2
        FT += outward(B, cbox(B, (xa, Y0, za), (xa + T - GAP, YS + 0.001, za + T - GAP), 0.006))
A.proj(B, FT, 'front', fr)

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
build(root, mat, {'Body': (B, (0, 0, 0))}, {}, OUT)

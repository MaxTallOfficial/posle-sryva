"""bunker_lockers — шкафчики на четверых, 1,6 × 0,5 × 1,9 м.

Что было: у Tripo корпус 0,76 в глубину вместо 0,5, дверцы волнистые и слиты с корпусом, ножки высокие.
ТЗ (fix_ru): ножки 0,1 м, корпус опустить на столько же; дверцы — четыре отдельных узла, ось по левой кромке.

Что сделано: шкаф построен заново по записи. Ножки 0,09 × 0,09 × 0,1 по углам, корпус с фаской
на 0,1–1,9 м, четыре дверцы door_1…door_4 толщиной 0,013 перед корпусом, начало каждой на левой
передней кромке; на дверцах объёмные ручка и рамка для номера, решётка и полоса — рисунком.
Текстура — с картинки: перед выпрямлен по углам целиком, и дверцы, ручки, рамки лежат ровно на своих
местах рисунка; верх и бок выпрямлены со своих граней, зад — бок.

Запуск: brun.sh bunker_lockers_fix.py IN.glb OUT.glb (IN — выход finish.py)
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load
from fix_kit import cbox
from b6_kit import TRIPO, concept, rect, crop, Atlas, newbm, axis_of, outward, build

ID = 'bunker_lockers'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

W, D, Z0, Z1 = 1.6, 0.5, 0.1, 1.9
YB, YD, YH = -0.215, -0.228, -0.25       # перед корпуса, перед дверцы, перед ручки
PX = 400.0                               # пикс/м на выпрямленном переде (640 × 720)
X = lambda px: -W / 2 + px / PX
Zp = lambda py: Z1 - py / PX
DOORS = [(18, 162), (172, 317), (328, 472), (482, 627)]
DZ0, DZ1 = Zp(710), Zp(22)
HANDLE = [(125, 152), (280, 308), (437, 462), (592, 620)]; HZ = (Zp(405), Zp(315))
PLATE = [(50, 127), (205, 282), (360, 437), (515, 592)]; PZ = (Zp(230), Zp(185))

# ---------------------------------------------------------------- текстура с картинки
FR = rect(C, (187, 182), (960, 282), (187, 987), (955, 1068), 1280, 1440)    # перед, 800 пикс/м
SIDE = rect(C, (960, 282), (1065, 197), (955, 1068), (1065, 1035), 224, 800)
TOP = rect(C, (292, 97), (1065, 197), (187, 182), (960, 282), 1024, 320)
LEG = crop(C, 190, 995, 222, 1040, 64, 96)

A = Atlas(2048)
A.put('front', (0, 0, 1280, 1440), FR)
A.put('side', (1300, 0, 1524, 800), SIDE)
A.put('back', (1540, 0, 2040, 800), SIDE[:760, 40:184][:, ::-1])
A.put('top', (0, 1460, 1024, 1780), TOP[24:-24, 40:-60])          # без фона по углам
A.put('leg', (1300, 820, 1364, 916), LEG)
A.fill('bottom', (1380, 820, 1444, 884), (0.16, 0.16, 0.15))

front = lambda p: ((p.x + W / 2) / W, (Z1 - p.z) / (Z1 - Z0))
PROJ = {'y-': ('front', front), 'y+': ('back', lambda p: ((W / 2 - p.x) / W, (Z1 - p.z) / (Z1 - Z0))),
        'z+': ('top', lambda p: ((p.x + W / 2) / W, (D / 2 - p.y) / D)), 'z-': ('bottom', lambda p: (0.5, 0.5)),
        'x+': ('side', lambda p: ((p.y + D / 2) / D, (Z1 - p.z) / (Z1 - Z0))),
        'x-': ('side', lambda p: ((D / 2 - p.y) / D, (Z1 - p.z) / (Z1 - Z0)))}


def by_axis(bm, faces):
    for f in faces:
        nm, fn = PROJ[axis_of(f)]; A.proj(bm, [f], nm, fn)


def onfront(bm, faces):
    """всё, что на переде (дверца, ручка, рамка), — по рисунку переда, бока граней тоже"""
    A.proj(bm, faces, 'front', front)


B = newbm()
by_axis(B, outward(B, cbox(B, (-W / 2, YB, Z0), (W / 2, D / 2, Z1), 0.012)))
for sx in (-1, 1):
    for sy in (-1, 1):
        cx, cy = sx * (W / 2 - 0.065), sy * (D / 2 - 0.065)
        F = outward(B, cbox(B, (cx - 0.045, cy - 0.045, 0), (cx + 0.045, cy + 0.045, Z0 + 0.01), 0.008))
        A.proj(B, F, 'leg', lambda p, cx=cx, cy=cy: (0.5 + (p.x - cx + p.y - cy) / 0.18, (Z0 - p.z) / Z0 * 0.9))

parts = {'Body': (B, (0, 0, 0))}
for i, (xa, xb) in enumerate(DOORS):
    Dm = newbm()
    F = outward(Dm, cbox(Dm, (X(xa), YD, DZ0), (X(xb), YB + 0.001, DZ1), 0.004))
    ha, hb = HANDLE[i]
    F += outward(Dm, cbox(Dm, (X(ha), YH, HZ[0]), (X(hb), YD + 0.001, HZ[1]), 0.008))
    pa, pb = PLATE[i]
    F += outward(Dm, cbox(Dm, (X(pa), YD - 0.008, PZ[0]), (X(pb), YD + 0.001, PZ[1]), 0.003))
    onfront(Dm, F)
    parts[f'door_{i + 1}'] = (Dm, (X(xa), YD, DZ0))

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
build(root, mat, parts, {'use': (0.0, -0.75, 0.0)}, OUT)

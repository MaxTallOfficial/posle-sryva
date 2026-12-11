"""token_terminal — автомат жетонов 1,2 × 0,9 × 2,1 м.

Что было: у Tripo пропорции не по записи (0,94 в глубину, 2,36 в высоту при ширине 1,2), заслонка
лотка слита с корпусом. ТЗ (fix_ru): заслонку лотка отделить узлом, ось по верхней кромке, поворот внутрь.

Что сделано: автомат построен заново по записи. Тёмный цоколь 0,14 м, светлый корпус со скруглёнными
рёбрами, экран, зелёная монетница с прорезью, лоток в тёмной рамке. В передней стенке под лотком
вырезан проём с нишей 0,42 м вглубь (заслонка проходит до 90°), заслонка — узел flap с началом на верхней кромке (ось по X),
две петли над ней на корпусе. Точки use, screen, out.
Текстура — с картинки: перед выпрямлен по углам, экран, монетница, рамка и заслонка лежат на своих
местах рисунка; бок, верх и зад — чистый светлый участок переда (бок на картинке в тени), цоколь — с цоколя.

Запуск: brun.sh token_terminal_fix.py IN.glb OUT.glb (IN — выход finish.py)
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load
from fix_kit import cbox, box, tube
from b6_kit import TRIPO, concept, rect, crop, Atlas, newbm, axis_of, outward, build

ID = 'token_terminal'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)

BW, BY0, BY1, PZ, H = 0.57, -0.41, 0.43, 0.14, 2.1     # корпус: полуширина, перед, зад, верх цоколя, высота
X = lambda px: -BW + px / 412.3                          # выпрямленный перед 480 × 840: x 0..470 ↔ ±0.57
Zp = lambda py: H - (py - 65) / 382.7                    # строки 65..815 ↔ 2.1..0.14 (выше — верхняя фаска)

# ---------------------------------------------------------------- текстура с картинки
FR = rect(C, (326, 150), (768, 248), (326, 1000), (768, 1085), 960, 1680)       # ×2
A = Atlas(2048)
A.put('front', (0, 0, 960, 1680), FR[:, :940])
A.put('cream', (1360, 0, 1700, 900), FR[1000:1200, 640:880])            # светлый пластик с переда (бок картинки в тени)
A.fill('plinth', (1360, 920, 1700, 1000), np.median(C[1075:1095, 450:650].reshape(-1, 3), 0))
A.fill('cavity', (1720, 0, 1784, 64), (0.06, 0.06, 0.06))

fr = lambda p: ((p.x + BW) * 412.3 / 940 * 2, (130 + (H - p.z) * 765.4) / 1680)     # в долях куска front (960 → 940 обрезано)
PROJ = {'y-': ('front', fr), 'y+': ('cream', lambda p: ((BW - p.x) / (2 * BW), (H - p.z) / H)),
        'z+': ('cream', lambda p: ((p.x + BW) / (2 * BW), (BY1 - p.y) / (BY1 - BY0))),
        'z-': ('cavity', lambda p: (0.5, 0.5)),
        'x+': ('cream', lambda p: ((p.y - BY0) / (BY1 - BY0), (H - p.z) / H)),
        'x-': ('cream', lambda p: ((BY1 - p.y) / (BY1 - BY0), (H - p.z) / H))}


def by_axis(bm, faces):
    for f in faces:
        nm, fn = PROJ[axis_of(f)]; A.proj(bm, [f], nm, fn)


B = newbm()
# цоколь
F = outward(B, cbox(B, (-0.6, -0.45, 0), (0.6, 0.45, PZ + 0.01), 0.02))
A.proj(B, F, 'plinth', lambda p: ((p.x + 0.6) / 1.2 if abs(p.y) < 0.44 else (p.y + 0.45) / 0.9, (PZ - p.z) / PZ))

# корпус с проёмом лотка в передней стенке и нишей за ним
OX0, OX1, OZ0, OZ1 = X(50), X(420), Zp(800), Zp(650)
CAV = 0.42
body_f = outward(B, cbox(B, (-BW, BY0, PZ), (BW, BY1, H), 0.06))
fq = max((f for f in body_f if f.normal.y < -0.99), key=lambda f: f.calc_area())
ov = sorted(fq.verts, key=lambda v: math.atan2(v.co.z - 1.0, v.co.x))
bmesh.ops.delete(B, geom=[fq], context='FACES_ONLY')
iv = [B.verts.new(Vector((ox, BY0, oz))) for ox, oz in ((OX0, OZ0), (OX1, OZ0), (OX1, OZ1), (OX0, OZ1))]
iv = sorted(iv, key=lambda v: math.atan2(v.co.z - (OZ0 + OZ1) / 2, v.co.x - (OX0 + OX1) / 2))
ov = sorted(ov, key=lambda v: math.atan2(v.co.z - (OZ0 + OZ1) / 2, v.co.x - (OX0 + OX1) / 2))
bv = [B.verts.new(v.co + Vector((0, CAV, 0))) for v in iv]
RING, CF = [], []
for i in range(4):
    j = (i + 1) % 4
    RING.append(B.faces.new((ov[i], ov[j], iv[j], iv[i])))
    CF.append(B.faces.new((iv[i], iv[j], bv[j], bv[i])))
CF.append(B.faces.new(bv[::-1]))
body_f = [f for f in body_f if f.is_valid] + RING + CF
bmesh.ops.recalc_face_normals(B, faces=body_f)
by_axis(B, [f for f in body_f if f not in CF])
A.proj(B, CF, 'cavity', lambda p: (0.5, 0.5))

# экран, монетница, рамка лотка, петли — по рисунку переда
FT = outward(B, cbox(B, (X(30), BY0 - 0.008, Zp(424)), (X(440), BY0 + 0.001, Zp(102)), 0.006))
s, cp, _, _ = tube(B, [Vector((X(228), BY0 + 0.001, Zp(524))), Vector((X(228), BY0 - 0.035, Zp(524)))], 80 / 412.3, 28, True, lambda i: 80 / 412.3 if i == 0 else 72 / 412.3)
FT += outward(B, s + cp)
RW = 0.035
for lo, hi in (((X(36), BY0 - 0.025, OZ0 - RW), (X(432), BY0 + 0.001, OZ0)), ((X(36), BY0 - 0.025, OZ1), (X(432), BY0 + 0.001, OZ1 + RW)),
               ((X(36), BY0 - 0.025, OZ0), (OX0, BY0 + 0.001, OZ1)), ((OX1, BY0 - 0.025, OZ0), (X(432), BY0 + 0.001, OZ1))):
    FT += outward(B, cbox(B, lo, hi, 0.006))
for hx in (X(102), X(365)):
    s, cp, _, _ = tube(B, [Vector((hx - 0.06, BY0 - 0.02, OZ1 + 0.005)), Vector((hx + 0.06, BY0 - 0.02, OZ1 + 0.005))], 0.018, 10, True, lambda i: 0.018)
    FT += outward(B, s + cp)
A.proj(B, FT, 'front', fr)

# заслонка: в проёме, ось по верхней кромке
Fl = newbm(); FG = 0.006
F = outward(Fl, cbox(Fl, (OX0 + FG, BY0 - 0.005, OZ0 + FG), (OX1 - FG, BY0 + 0.012, OZ1 - FG), 0.004))
A.proj(Fl, F, 'front', fr)

A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
PTS = {'use': (0.0, -0.95, 0.0), 'screen': (X(234), BY0 - 0.01, Zp(262)), 'out': (X(234), BY0 - 0.05, (OZ0 + OZ1) / 2)}
build(root, mat, {'Body': (B, (0, 0, 0)), 'flap': (Fl, (0.0, BY0 + 0.004, OZ1 - FG))}, PTS, OUT)

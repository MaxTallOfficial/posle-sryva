"""crop_corn_ripe: листья были в одной плоскости. Нижняя и верхняя пары повёрнуты на 90° вокруг стебля вперёд и назад
(початок спереди открыт), добавлен 8-й лист сзади; куст 0,65 × 0,65 м (стягиваются только листья, стебель не тоньше).
art/source/lib/brun.sh art/source/tripo/crop_corn_ripe_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b4_kit import *

ID = 'crop_corn_ripe'
AXIS, CORE = (-0.008, 0.02), (-0.008, 0.02, 0.068)
root, body = load(ID)
leaf = lambda n, p, x, z0, z1: branch(body, [p], core=CORE, name=n, within=lambda q: z0 < q[2] < z1 and q[0] * x > 0)
L1, R1 = leaf('L1', (-0.41, 0, 0.35), -1, 0.2, 0.71), leaf('R1', (0.36, 0, 0.33), 1, 0.2, 0.645)
L3, R4 = leaf('L3', (-0.37, 0, 1.38), -1, 1.31, 1.6), leaf('R4', (0.33, 0, 1.46), 1, 1.32, 1.6)
R2 = leaf('R2', (0.46, 0, 0.66), 1, 0.6, 0.975)
for m, deg in ((L1, 90), (R1, 90), (L3, -90), (R4, -90)):
    turn(body, m, AXIS, deg, 0.062, 0.17)
extra = piece(body, R2, around((*AXIS, 0.78), 100, 0.9, 0.04), 'leaf8', root)
join(body, [extra])
fit_radial(body, AXIS, 0.068, 0.65, 0.65)
export(ID)

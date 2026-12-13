"""wild_moonflower: был сплющен. Верхняя правая ветка с дисками повёрнута вперёд, нижняя левая — назад (90° вокруг стебля):
ветки смотрят вперёд, вправо, назад и влево; куст 0,45 × 0,45 м.
art/source/lib/brun.sh art/source/tripo/wild_moonflower_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b4_kit import *

ID = 'wild_moonflower'
AXIS, CORE = (0.007, 0.044), (0.007, 0.044, 0.025)
root, body = load(ID)
UR = branch(body, [(0.17, 0, 0.66)], core=CORE, name='UR', within=lambda p: 0.55 < p[2] < 0.735 and p[0] > 0.012)
LL = branch(body, [(-0.14, 0, 0.36)], core=CORE, name='LL', within=lambda p: 0.27 < p[2] < 0.54 and p[0] < 0.0)
turn(body, UR, AXIS, -90, 0.022, 0.06)
turn(body, LL, AXIS, -90, 0.022, 0.06)
fit_radial(body, AXIS, 0.025, 0.45, 0.45)
export(ID)

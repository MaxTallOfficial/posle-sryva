"""Сторожка: дверь отдельным узлом door (петли слева; в покое приоткрыта, как в модели: закрыта при повороте +26° вокруг Z), точка use (приёмка 56: принят, обычный шаг).
art/source/lib/brun.sh art/source/tripo/hut_watchman_fix.py"""
import os, sys, math
import bpy, bmesh
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body, bm, mat = start('hut_watchman')
ym = lambda x: -1.145 - (x + 0.76) * 0.49
inbox = lambda c: -0.81 < c.x < 0.03 and c.z < 1.76 and abs(c.y - ym(c.x)) < 0.125
near = lambda c: -0.9 < c.x < 0.1 and c.z < 1.85 and abs(c.y - ym(c.x)) < 0.14
cut(bm, (-0.81, 0, 0), (1, 0, 0), lambda c: near(c) and c.x < -0.7)
cut(bm, (0, 0, 1.76), (0, 0, 1), lambda c: near(c) and c.z > 1.6)
door = split(bm, inbox, name='door')
capall({'body': bm, 'door': door})
set_body(body, bm)
node(door, 'door', [mat], root, V(-0.79, -1.14, 0))
put(root, 'use', V(-0.4, -2.15, 0))
done('hut_watchman')

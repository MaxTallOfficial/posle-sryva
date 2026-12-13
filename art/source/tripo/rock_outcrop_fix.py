"""Выход скалы: сетка к size_m записи (была глубже, чем шире), точка hit на передней нижней ступени, 0,5 м.
art/source/lib/brun.sh art/source/tripo/rock_outcrop_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

root, body, bm, mat = start('rock_outcrop')
bm.free()
fit_all(body, (2.7, 2.2, 1.9))
bpy.context.view_layer.update()
p, _ = surface(0.0, 0.5)
empty('hit', root, p)
print('HIT', [round(v, 3) for v in p])
done('rock_outcrop')

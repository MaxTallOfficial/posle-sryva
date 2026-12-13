"""Постамент трофея: 1,5×1,5×0,6, точки use и trophy (центр верха). Сетка без разреза.
art/source/lib/brun.sh art/source/tripo/trophy_plinth_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p6_kit import *

root, body, mat = prep6('trophy_plinth', straight=False)
top = max(ray(body, (x, y, 5), (0, 0, -1)).z for x in (-0.12, 0, 0.12) for y in (-0.12, 0, 0.12))
points(root, use=(0, -1.25, 0), trophy=(0, 0, top))
print('TROPHY', round(top, 3))
done('trophy_plinth')

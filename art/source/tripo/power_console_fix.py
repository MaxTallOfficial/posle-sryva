"""Пульт энергоблока: глубина к записи 1,0 м (была 1,15).
art/source/lib/brun.sh art/source/tripo/power_console_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

root, body, bm, mat = start('power_console')
lo, hi = bounds(bm)
bm.free()
scale_all(sy=1.0 / (hi.y - lo.y))
done('power_console')

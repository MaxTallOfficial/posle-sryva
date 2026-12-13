"""crop_mutant_2_ripe: только размер: розетка 0,65 × 0,65 м, высота не меняется.
art/source/lib/brun.sh art/source/tripo/crop_mutant_2_ripe_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b4_kit import *

ID = 'crop_mutant_2_ripe'
root, body = load(ID)
lo, hi = bounds()
scale_all(0.65 / (hi.x - lo.x), 0.65 / (hi.y - lo.y), 1)
export(ID)

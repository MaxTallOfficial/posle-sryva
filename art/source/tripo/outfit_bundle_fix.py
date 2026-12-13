"""outfit_bundle: только размер: 0,30 × 0,24 × 0,12 м.
art/source/lib/brun.sh art/source/tripo/outfit_bundle_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b4_kit import *

ID = 'outfit_bundle'
root, body = load(ID)
lo, hi = bounds()
scale_all(0.3 / (hi.x - lo.x), 0.24 / (hi.y - lo.y), 0.12 / (hi.z - lo.z))
export(ID)

"""Сеть, тир 2: ширина к записи 0,65 (была на 17 % шире).
art/source/lib/brun.sh art/source/tripo/att_net_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

root, body, bm, mat = start('att_net_2')
lo, hi = bounds(bm)
bm.free()
scale_all(sx=0.65 / (hi.x - lo.x))
done('att_net_2')

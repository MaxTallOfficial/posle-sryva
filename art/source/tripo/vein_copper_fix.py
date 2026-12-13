"""Жила меди: сетка к size_m записи (была выше), точка hit на полосе руды спереди, около 1,1 м.
art/source/lib/brun.sh art/source/tripo/vein_copper_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

ore = lambda c: c[0] - c[2] > 0.27 or c[1] - c[0] > 0.02               # медные сколы и зелень
vein('vein_copper', (2.7, 1.8, 1.6), ore, 0.32)

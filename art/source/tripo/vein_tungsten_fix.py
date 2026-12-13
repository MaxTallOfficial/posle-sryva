"""Жила вольфрама: глубина 1,8 м и высота 1,6 м, hit на тёмной полосе.
art/source/lib/brun.sh art/source/tripo/vein_tungsten_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

vein('vein_tungsten', lambda c: c[0] + c[1] + c[2] < 1.05, -0.2)

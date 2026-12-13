"""Жила кварца: ширина к 2,7 м, hit у основания передних кристаллов.
art/source/lib/brun.sh art/source/tripo/vein_quartz_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

vein('vein_quartz', lambda c: c[0] + c[1] + c[2] > 1.8, 0.0, zs=(1.0, 0.95, 1.05, 0.9, 1.1))

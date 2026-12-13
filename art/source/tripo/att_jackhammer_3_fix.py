"""Отбойный молоток, тир 3: долото (стержень, кольцо, вольфрамовый конус) — узел Chisel; ширину не тянем (size_m поправлен).
art/source/lib/brun.sh art/source/tripo/att_jackhammer_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

split_tool('att_jackhammer_3', 0.556, 'Chisel', down=0.09, rmax=0.08)

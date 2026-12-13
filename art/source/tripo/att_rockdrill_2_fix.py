"""Бур для камня, тир 2: спираль над воротником — узел Bit; поперёк к записи 0,3 (было 0,34).
art/source/lib/brun.sh art/source/tripo/att_rockdrill_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

split_tool('att_rockdrill_2', 0.300, 'Bit', sxy=0.3 / 0.344, axis_z=0.2)

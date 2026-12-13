"""Бур для камня, тир 3: спираль над воротником — узел Bit; ширину не тянем (size_m поправлен).
art/source/lib/brun.sh art/source/tripo/att_rockdrill_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

split_tool('att_rockdrill_3', 0.241, 'Bit', axis_z=0.17)

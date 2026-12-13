"""att_platform_1: грубое железо. art/source/lib/brun.sh art/source/tripo/att_platform_1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_platform import platform
platform('att_platform_1', H=0.25, rail_h=0.07, deck_h=0.05, rail_quad=(330, 1180, 620, 1290),
         stub_quad=(525, 1330, 615, 1415), backing=True)

"""att_platform_2: дюраль. art/source/lib/brun.sh art/source/tripo/att_platform_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_platform import platform
platform('att_platform_2', H=0.45, rail_h=0.07, deck_h=0.05, rail_quad=[(230, 1190), (640, 1390), (640, 1430), (230, 1230)],
         stub_quad=(1300, 1370, 1400, 1440))

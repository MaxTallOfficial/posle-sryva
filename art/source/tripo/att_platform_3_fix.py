"""att_platform_3: титан, плоскости выровнены. art/source/lib/brun.sh art/source/tripo/att_platform_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix13_platform import platform
platform('att_platform_3', H=0.6, rail_h=0.06, deck_h=0.04, rail_quad=(565, 1445, 645, 1510),
         stub_quad=(565, 1445, 645, 1510), flat=True)

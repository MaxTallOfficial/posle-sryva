"""Сломанный мост: X ×1,33, Z ×0,74, точка use перед проломом (приёмка 56).
art/source/lib/brun.sh art/source/tripo/bridge_ravine_broken_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('bridge_ravine_broken')
stretch(body, 1.33, 1, 0.74)
put(root, 'use', V(0, -2.3, top_at(body, 0, -2.3)))
end('bridge_ravine_broken', body)

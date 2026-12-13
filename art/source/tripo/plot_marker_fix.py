"""Межевая метка: точка use перед доской на земле, 0,6 м (приёмка 56; ширина 0,9 — в записи).
art/source/lib/brun.sh art/source/tripo/plot_marker_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('plot_marker')
put(root, 'use', V(0, -0.6, 0))
end('plot_marker', body)

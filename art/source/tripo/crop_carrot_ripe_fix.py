"""Морковь спелая: X и Y ×0,72 (приёмка 56).
art/source/lib/brun.sh art/source/tripo/crop_carrot_ripe_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('crop_carrot_ripe')
stretch(body, 0.72, 0.72, 1)
end('crop_carrot_ripe', body)

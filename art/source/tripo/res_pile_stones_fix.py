"""Куча камней: гранёное затенение, Z ×1,25, Y ×0,86 (приёмка 56).
art/source/lib/brun.sh art/source/tripo/res_pile_stones_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('res_pile_stones')
stretch(body, sy=0.86, sz=1.25)
faceted(body, 30)
end('res_pile_stones', body)

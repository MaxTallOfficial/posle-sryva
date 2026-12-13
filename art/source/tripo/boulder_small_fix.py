"""Малый валун: гранёное затенение, высота ×0,87, точка hit (приёмка 56).
art/source/lib/brun.sh art/source/tripo/boulder_small_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('boulder_small')
stretch(body, sz=0.87)
faceted(body, 30)
put(root, 'hit', V(0.18, -0.17, top_at(body, 0.18, -0.17)))
end('boulder_small', body)

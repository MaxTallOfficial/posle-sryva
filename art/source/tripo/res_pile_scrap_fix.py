"""Куча металлолома: Y ×0,75 (приёмка 56; размер записи [2, 1,3, 0,6]).
art/source/lib/brun.sh art/source/tripo/res_pile_scrap_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('res_pile_scrap')
stretch(body, sy=0.75)
end('res_pile_scrap', body)

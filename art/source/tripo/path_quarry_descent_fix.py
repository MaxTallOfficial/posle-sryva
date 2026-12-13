"""Спуск в карьер: Y ×0,74 (приёмка 56).
art/source/lib/brun.sh art/source/tripo/path_quarry_descent_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('path_quarry_descent')
stretch(body, sy=0.74)
end('path_quarry_descent', body)

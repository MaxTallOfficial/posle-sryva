"""Зарядная колонка: Y ×1,3 (приёмка 56).
art/source/lib/brun.sh art/source/tripo/ev_charger_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('ev_charger')
stretch(body, sy=1.3)
end('ev_charger', body)

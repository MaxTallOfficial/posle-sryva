"""Валун: гранёное затенение по углу 30°, точка hit на нижней правой ступени верха (приёмка 56).
art/source/lib/brun.sh art/source/tripo/boulder_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('boulder')
faceted(body, 30)
put(root, 'hit', V(0.42, -0.38, top_at(body, 0.42, -0.38)))
end('boulder', body)

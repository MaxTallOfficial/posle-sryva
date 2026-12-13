"""Куча хлама А: Y ×0,76 (приёмка 56).
art/source/lib/brun.sh art/source/tripo/deco_rubbish_a_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('deco_rubbish_a')
stretch(body, sy=0.76)
end('deco_rubbish_a', body)

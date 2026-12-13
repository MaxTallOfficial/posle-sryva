"""Полено сосны: Y и Z ×1,18 (приёмка 56).
art/source/lib/brun.sh art/source/tripo/pickup_log_pine_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('pickup_log_pine')
stretch(body, sy=1.18, sz=1.18)
end('pickup_log_pine', body)

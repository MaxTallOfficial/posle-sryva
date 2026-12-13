"""Полено берёзы: диаметр 0,5 (Y и Z растянуты; приёмка 56 и решение дизайна).
art/source/lib/brun.sh art/source/tripo/pickup_log_birch_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('pickup_log_birch')
lo, hi = dims(body)
k = 0.5 / ((hi.y - lo.y + hi.z - lo.z) / 2)
print('K', round(k, 3))
stretch(body, sy=k, sz=k)
end('pickup_log_birch', body)

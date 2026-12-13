"""Сеть, тир 3: приёмка без правок сетки (внутри обруча проверено крупным планом — плёнки нет), выгрузка.
art/source/lib/brun.sh art/source/tripo/att_net_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

root, body, bm, mat = start('att_net_3')
bm.free()
done('att_net_3')

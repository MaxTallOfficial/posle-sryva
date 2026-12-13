"""bunker_entrance_2: вход 2 уровня — жёлтая рамка, клёпаные стенки и задник ниши (batch3_entrance.py).
art/source/lib/brun.sh art/source/tripo/bunker_entrance_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_entrance import build

build('bunker_entrance_2', {
    'wall': ((1030, 515), (1190, 385), (1030, 930), (1190, 795)),
    'roof': ((520, 185), (1170, 255), (230, 322), (975, 400)),
    'frame': ((344, 540), (356, 540), (344, 900), (356, 900)),
}, 2)

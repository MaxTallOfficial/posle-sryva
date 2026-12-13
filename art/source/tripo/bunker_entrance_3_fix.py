"""bunker_entrance_3: вход 3 уровня — стальная рама с заклёпками, коробочка справа убрана (batch3_entrance.py).
art/source/lib/brun.sh art/source/tripo/bunker_entrance_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_entrance import build

build('bunker_entrance_3', {
    'wall': ((1030, 505), (1190, 390), (1030, 900), (1190, 775)),
    'roof': ((500, 185), (1170, 275), (230, 322), (975, 398)),
    'frame': ((370, 560), (382, 560), (370, 870), (382, 870)),
}, 3)

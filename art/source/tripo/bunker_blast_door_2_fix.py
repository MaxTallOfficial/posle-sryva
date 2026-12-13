"""bunker_blast_door_2: гермодверь 2 уровня — ровная рама 3 × 0,8 × 3, жёлтая полоса внизу створки (batch3_blast.py).
art/source/lib/brun.sh art/source/tripo/bunker_blast_door_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_blast import build

build('bunker_blast_door_2', {
    'leaf': ((376, 251), (527, 275), (376, 477), (527, 500)),
    'frame': ((1035, 320), (1115, 270), (1035, 1200), (1115, 1160)),
    'metal': ((297, 420), (333, 427), (297, 590), (333, 597)),
    'stripe': ((240, 1000), (930, 1092), (240, 1065), (930, 1165)),
}, 2)

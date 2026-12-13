"""bunker_blast_door_3: гермодверь 3 уровня — ровная рама 3 × 0,8 × 3, квадратные обоймы тяг (batch3_blast.py).
art/source/lib/brun.sh art/source/tripo/bunker_blast_door_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_blast import build

build('bunker_blast_door_3', {
    'leaf': ((376, 226), (540, 251), (376, 470), (540, 495)),
    'frame': ((1070, 330), (1138, 287), (1070, 1185), (1138, 1145)),
    'metal': ((295, 360), (340, 367), (295, 565), (340, 572)),
}, 3)

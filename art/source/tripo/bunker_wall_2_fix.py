"""bunker_wall_2: сырая плита параллелограммом, 0,58 толщиной и 3,5 высотой, на спине лишнее жёлтое «ухо».
Плита построена заново 3 × 0,4 × 3 с фаской; перед с полосой (выровнена), спина гладкая без полосы.
art/source/lib/brun.sh art/source/tripo/bunker_wall_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_walls import wall

wall('bunker_wall_2', [(-1.27, 3.37), (1.41, 3.39), (1.25, 0.09), (-1.41, 0.09)], 0.75, has_stripe=True)

"""bunker_wall_4: чёрное стекло, сырая плита слегка перекошена и неровная, 0,6 толщиной и 3,38 высотой.
Построена заново ровной 3 × 0,4 × 3 с фаской, блики стекла взяты с сырой модели.
art/source/lib/brun.sh art/source/tripo/bunker_wall_4_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_walls import wall

wall('bunker_wall_4', [(-1.34, 3.25), (1.25, 3.25), (1.33, 0.12), (-1.25, 0.12)], 0.22)

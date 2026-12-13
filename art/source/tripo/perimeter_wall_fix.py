"""perimeter_wall — стена периметра: размер 3 × 0,6 × 5 м."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

root, bm, mat, pts = start('perimeter_wall')
fit_size(bm, (3, 0.6, 5))
tripo_export('perimeter_wall', root, {'Body': (bm, (0, 0, 0))}, [mat], pts, angle=38)

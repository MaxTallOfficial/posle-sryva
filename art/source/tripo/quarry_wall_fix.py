"""quarry_wall — стенка карьера: размер 4,5 × 1,5 × 4 м (глубина ×0,65, высота ×0,87)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

root, bm, mat, pts = start('quarry_wall')
fit_size(bm, (4.5, 1.5, 4))
tripo_export('quarry_wall', root, {'Body': (bm, (0, 0, 0))}, [mat], pts, angle=38)

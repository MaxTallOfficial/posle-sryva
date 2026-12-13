"""hall_hub_wall — стена узлового зала: выпрямлен вздутый верх и бока, размер 3 × 0,3 × 3 м."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

root, bm, mat, pts = start('hall_hub_wall')
rectify(bm, axes=(0, 2), quadratic=(2,), bottom=True)
fit_size(bm, (3, 0.3, 3))
tripo_export('hall_hub_wall', root, {'Body': (bm, (0, 0, 0))}, [mat], pts, angle=38)

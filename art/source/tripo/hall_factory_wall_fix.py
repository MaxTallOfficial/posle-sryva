"""hall_factory_wall — стена цеха 3 × 0,3 × 3 м. У Tripo стена скошена параллелограммом, поэтому построена заново:
брус с фаской, жёлтая полоса 0,3 м с центром на 1,0 м по обеим сторонам и торцам. Фактура — с картинки."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

m = Model('hall_factory_wall')
T = Tex(m.ident)


def banded(w, h, up, band, low):
    """лицо высотой 3 м: полоса на 0,85–1,15 м"""
    a, b = round(h * (3 - 1.15) / 3), round(h * (3 - 0.85) / 3)
    return np.concatenate([T.patch(up, w, a), T.patch(band, w, b - a), T.patch(low, w, h - b)])


T.add('front', 768, 768, banded(768, 768, [(206, 118), (974, 336), (974, 832), (206, 640)],
                                [(206, 662), (974, 858), (974, 926), (206, 736)],
                                [(206, 752), (974, 952), (974, 1180), (206, 980)]))
T.add('side', 96, 768, banded(96, 768, [(998, 330), (1052, 298), (1052, 808), (998, 843)],
                              [(998, 860), (1052, 824), (1052, 888), (998, 927)],
                              [(998, 946), (1052, 910), (1052, 1148), (998, 1184)]))
T.img('top', 768, 80, [(276, 60), (1044, 274), (985, 314), (214, 96)])
m.textures(T)
b = box((-1.5, -0.15, 0), (1.5, 0.15, 3), 0.035)
uv_box(b, m.R, {'front': 'front', 'back': 'front', 'left': 'side', 'right': 'side', 'all': 'top'})
m.add(b)
m.export()

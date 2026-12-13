"""hall_war_wall — ровная оливковая стена 3 × 0,3 × 3 м. У Tripo выпирают рамки с обеих сторон (по записи стена
гладкая), поэтому построена заново: брус с фаской, фактура — гладкая середина панели с картинки."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

m = Model('hall_war_wall')
T = Tex(m.ident)
Q = [(330, 340), (870, 478), (870, 850), (330, 712)]
T.img('face', 768, 768, Q)
T.img('side', 96, 768, [(330, 340), (420, 363), (420, 735), (330, 712)])
T.img('top', 768, 80, [(330, 340), (870, 478), (870, 530), (330, 392)], k=1.18)
m.textures(T)
b = box((-1.5, -0.15, 0), (1.5, 0.15, 3), 0.03)
uv_box(b, m.R, {'front': 'face', 'back': 'face', 'left': 'side', 'right': 'side', 'all': 'top'})
m.add(b)
m.export()

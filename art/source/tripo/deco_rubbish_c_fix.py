"""Шины (deco_rubbish_c): резина всех пяти шин перекрашена из бурой в пыльно-серую, рисунок и свет/тень текстуры
сохранены; насыщенная бурая грязь остаётся приглушённо-бурой.
brun.sh deco_rubbish_c_fix.py IN.glb OUT.glb"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dump_kit import *

o, im, px, out = load()
c = px[..., :3]; hi = c.max(2); sat = (hi - c.min(2)) / (hi + 1e-6)
lum = c @ np.array([0.299, 0.587, 0.114], np.float32)
ids, pos = raster(o, im.size); ref = float(np.median(lum[ids >= 0]))
grey = np.clip(np.array([1.02, 1.0, 0.955]) * (0.39 + (lum - ref) * 0.95)[..., None], 0, 1)   # пыльно-серый, чуть тёплый
w = np.clip((sat - 0.39) / 0.11, 0, 1); w = (w * w * (3 - 2 * w))[..., None]                   # грязь: рыжее и насыщенное
mud = c * 0.85 + grey * 0.15
px[..., :3] = grey * (1 - w) + mud * w
print('PAINT медиана яркости', round(ref, 3), 'доля грязи', round(float(w[ids >= 0].mean()), 3))
save(im, px, out)

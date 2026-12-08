"""Кирка 1: на видах спереди и сзади ставит лезвие тесла ребром (плоское тесло, «Каталог» 3.1).
python3 fix_adze.py ПАПКА_С_ВИДАМИ   (после cut_views.py; правит front.png и back.png)"""
import sys
import numpy as np
from PIL import Image
d = sys.argv[1]
for n, flip, x0, x1 in (('front', False, 225, 862), ('back', True, 235, 858)):
    A = np.asarray(Image.open(f'{d}/{n}.png').convert('RGB')).astype(float).copy()
    if flip: A = A[:, ::-1].copy()
    bg = np.array(A[20, 20]); S = A.copy(); m = np.abs(S[60:620] - bg).sum(2) > 75
    cols = [x for x in range(x0, x1) if m[:, x].sum() > 12]
    e = cols[-1]; ys = np.where(m[:, e])[0] + 60; cE, hE = (ys[0] + ys[-1]) / 2, ys[-1] - ys[0]
    A[60:620, x0 - 12:x1] = bg
    for x in cols:
        ys = np.where(m[:, x])[0] + 60; t = (e - x) / (e - cols[0])          # 0 у втулки, 1 у кромки
        top, h = ys[0] + 2, ys[-1] - ys[0] - 4
        use = h * (1 - .34 * min(1, t * 1.8))                                # низ лопасти со сколами не берём
        H = hE * (1 - t) ** .8 + (150 * min(1, t * 8) * (1 - t) - hE * (1 - t) ** .8) * min(1, t * 8) + 20; H = min(H, 172 + 60 * t)
        c = cE + 95 * t ** 1.7; a, b = int(c - H / 2), int(c + H / 2)
        u = np.linspace(0, 1, b - a); src = top + u * use; i = src.astype(int); f = (src - i)[:, None]
        col = S[i, x] * (1 - f) + S[i + 1, x] * f
        A[a:b, x] = col * np.clip(1.12 - .55 * u ** 2, .5, 1.1)[:, None]     # верх светлее, низ темнее
    if flip: A = A[:, ::-1]
    Image.fromarray(A.clip(0, 255).astype('uint8')).save(f'{d}/{n}.png')

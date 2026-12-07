# Залечивание шва по центру у плиток lib/tiles (после сдвига на полкартинки старый край лёг крестом по середине:
# ступенька яркости до 27/255 у copper_brushed). Общий lib в этом круге не меняется — залеченные копии лежат у моделей.
# Ступенька на линии шва размазывается: разница цвета по обе стороны сглаживается вдоль шва и гасится к ±reach px.
# Запуск (из корня, обычный Python с PIL и numpy):  python3 art/source/assembly_rig_3/heal_tiles.py
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'lib', 'tiles')
TILES = {HERE: ('powder_white', 'zinc_galvanized', 'concrete_poured', 'steel_blued', 'concrete_oily'),
         os.path.join(HERE, '..', 'chemlab'): ('copper_brushed', 'zinc_galvanized', 'concrete_poured')}


def smooth(d, s):
    n = len(d)
    f = np.fft.fftfreq(n)[:, None]
    return np.real(np.fft.ifft(np.fft.fft(d, axis=0) * np.exp(-2 * (np.pi * f * s) ** 2), axis=0))


def heal_row(a, row, reach=150, sig=5.0, k=3):
    """ступенька на границе строк row−1 | row"""
    h = a.shape[0]
    up, dn = a[row - k:row].mean(0), a[row:row + k].mean(0)
    d = dn - up
    out = a.copy()
    for s, w in ((sig, reach * 0.2), (sig * 6, reach)):      # мелкая ступенька — узко, крупная — широко
        dd = smooth(d, s)
        if s == sig:
            dd = dd - smooth(d, sig * 6)
        for i in range(int(w)):
            f = 0.5 * (0.5 + 0.5 * np.cos(np.pi * i / w))
            out[row - 1 - i] += dd * f
            out[row + i] -= dd * f
    return out


for dst, names in TILES.items():
    os.makedirs(os.path.join(dst, 'tiles'), exist_ok=True)
    for n in names:
        a = np.asarray(Image.open(os.path.join(SRC, n + '.png')).convert('RGB')).astype(np.float64)
        a = heal_row(a, a.shape[0] // 2)
        a = heal_row(a.transpose(1, 0, 2), a.shape[1] // 2).transpose(1, 0, 2)
        Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(dst, 'tiles', n + '.png'), optimize=True)
        print('HEALED', n, dst)

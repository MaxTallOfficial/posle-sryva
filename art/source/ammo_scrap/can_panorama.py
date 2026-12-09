"""Развёртка боковой стенки банки с четырёх видов картинки art/concept/tripo/ammo_scrap/concept.png
в цилиндрическую карту (угол × высота) — её build_ammo_scrap.py запекает в цвет игровой банки.
python3 art/source/ammo_scrap/can_panorama.py [overlay.png]   → art/source/ammo_scrap/can_panorama.png"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = f'{HERE}/../../concept/tripo/ammo_scrap/concept.png'
T = 2048
PW, PH = 2048, 512                      # карта: угол 0..2π по ширине, высота банки 0..H по высоте (низ внизу)
# раскладка банки на виде (пиксели вида 2048): центр и полуширина стенки, низ стенки спереди, высота стенки, сдвиг эллипса
VIEWS = [dict(cx=1033, half=482, yb=1850, h=1015, k=92),
         dict(cx=1012, half=477, yb=1850, h=1015, k=92),
         dict(cx=1026, half=482, yb=1826, h=1015, k=92),
         dict(cx=1022, half=478, yb=1822, h=1015, k=92)]
AZ0, STEP = math.radians(-60), math.radians(90)    # азимут лица первого вида (залом спереди) и шаг между видами


def sample(img, x, y):
    x0 = np.clip(np.floor(x).astype(int), 0, img.shape[1] - 2); y0 = np.clip(np.floor(y).astype(int), 0, img.shape[0] - 2)
    fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    a = img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx; b = img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def main():
    im = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
    th = (np.arange(PW) + 0.5) / PW * 2 * math.pi
    zf = 1 - (np.arange(PH) + 0.5) / PH
    TH, Z = np.meshgrid(th, zf)
    acc = np.zeros((PH, PW, 3), np.float32); wsum = np.zeros((PH, PW), np.float32)
    for i, v in enumerate(VIEWS):
        tile = im[(i // 2) * T:(i // 2 + 1) * T, (i % 2) * T:(i % 2 + 1) * T]
        d = (TH - (AZ0 + i * STEP) + math.pi) % (2 * math.pi) - math.pi      # угол от лица вида
        u = -np.sin(d)                                                      # слева направо по виду (против часовой стрелки сверху)
        w = np.clip(np.cos(d), 0, None) ** 3 * (np.abs(d) < math.radians(75))
        x = v['cx'] + u * v['half']
        y = v['yb'] - v['k'] * (1 - np.sqrt(np.clip(1 - u * u, 0, 1))) - Z * v['h']
        acc += sample(tile, x, y) * w[..., None]; wsum += w
    pano = acc / np.maximum(wsum, 1e-6)[..., None]
    Image.fromarray(np.clip(pano, 0, 255).astype(np.uint8)).save(f'{HERE}/can_panorama.png')
    if len(sys.argv) > 1:                                                   # проверка раскладки: контуры стенки на видах
        ov = Image.open(SRC).convert('RGB').resize((1024, 1024)); dr = ImageDraw.Draw(ov); s = 1024 / 4096
        for i, v in enumerate(VIEWS):
            ox, oy = (i % 2) * T, (i // 2) * T
            for zz in (0.0, 0.5, 1.0):
                pts = [((ox + v['cx'] + u * v['half']) * s, (oy + v['yb'] - v['k'] * (1 - math.sqrt(1 - u * u)) - zz * v['h']) * s) for u in np.linspace(-1, 1, 40)]
                dr.line(pts, fill=(255, 0, 0), width=1)
            for u in (-1, 1):
                dr.line([((ox + v['cx'] + u * v['half']) * s, (oy + v['yb'] - v['k']) * s), ((ox + v['cx'] + u * v['half']) * s, (oy + v['yb'] - v['k'] - v['h']) * s)], fill=(255, 0, 0))
        ov.save(sys.argv[1])


main()
